import json
from types import SimpleNamespace

import pytest

from solvia import __main__ as entry
from solvia.advisor import (
    _EXPLOIT, CodexAdvisor, ModelError, RoutedAdvisor, is_multiway_postflop,
    is_postflop_or_complex, show_cards,
)
from solvia.hand_facts import verify_hand_facts
from solvia.hand_memory import HandMemory


def _args(*, model=None, effort=None):
    return SimpleNamespace(
        model=model, model_url=None, timeout=1, acp_trace=None,
        backend="codex", effort=effort, no_fast=True,
    )


def _spot(hand, street, board, opponent_count, *, actions=None):
    positions = ("SB", "CO")[:opponent_count]
    opponents = [
        {"position": position, "name": position, "stack_bb": 70.0,
         "committed_bb": 1.0, "folded": False}
        for position in positions
    ]
    return {
        "hand": hand,
        "street": street,
        "game_format": "cash",
        "hero": {"position": "BTN", "cards": ["AS", "4S"],
                 "stack_bb": 80.0, "committed_bb": 0.0},
        "opponents": opponents,
        "active_opponents": opponents,
        "board": list(board),
        "pot_bb": 8.0,
        "actions": list(actions or []),
        "limits": {
            "to_call_bb": 1.0, "can_fold": True, "can_check": False,
            "can_call": True, "can_bet": False, "can_raise": True,
            "min_bet_to_bb": None, "min_raise_to_bb": 2.0,
            "max_total_bb": 80.0,
        },
    }


def _install_runner_factory(monkeypatch, calls, *, failing_models=(), failure_messages=None):
    real_codex_advisor = CodexAdvisor
    failing_models = set(failing_models)
    failure_messages = failure_messages or {}

    def factory(model=None, **kwargs):
        holder = {}

        def capture(prompt, model=None, timeout=None):
            selected_model = holder["advisor"].model
            calls.append((selected_model, prompt))
            if selected_model in failing_models:
                raise ModelError(failure_messages.get(selected_model, "offline runner failure"))
            return json.dumps({"action": "call", "size_bb": None, "reason": "call"})

        advisor = real_codex_advisor(model=model, runner=capture, **kwargs)
        holder["advisor"] = advisor
        return advisor

    monkeypatch.setattr(entry, "CodexAdvisor", factory)


def _clear_codex_overrides(monkeypatch):
    for name in (
        "SOLVIA_BACKEND", "SOLVIA_BASE_URL", "SOLVIA_CODEX_MODEL",
        "SOLVIA_CODEX_EXPERT", "SOLVIA_CODEX_EFFORT",
    ):
        monkeypatch.delenv(name, raising=False)


def test_configured_street_route_uses_make_advisor_and_real_codex_prompt_path(monkeypatch):
    _clear_codex_overrides(monkeypatch)
    monkeypatch.setattr("solvia.advisor._estimation_line", lambda spot, stats: None)
    monkeypatch.setattr("solvia.solver_preflop.timed_hint", lambda spot: (None, 0.0))
    with open("solvia.json", encoding="utf-8") as source:
        config = json.load(source)
    assert config["codex_route"] == "street"
    assert config["codex_model"] == "gpt-6-luna"
    assert config["codex_expert_model"] == "gpt-6.1-sol"
    assert config["codex_effort"] == "low"

    calls = []
    _install_runner_factory(monkeypatch, calls)
    routed = entry.make_advisor(_args())
    assert isinstance(routed, RoutedAdvisor)
    assert routed.primary.model == "gpt-6-luna"
    assert routed.expert.model == "gpt-6.1-sol"
    from solvia.advisor import is_postflop
    assert routed.route is is_postflop
    assert routed.primary.effort == routed.expert.effort == "low"

    memory = HandMemory()
    sequence = [
        _spot("h1", "preflop", [], 1),
        _spot("h1", "flop", ["QS", "TC", "2S"], 1,
              actions=[{"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5}]),
        _spot("h1", "turn", ["QS", "TC", "2S", "6H"], 1,
              actions=[{"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5},
                       {"street": "flop", "position": "BB", "action": "call", "total_to_bb": 1.0}]),
        _spot("h1", "river", ["QS", "TC", "2S", "6H", "JH"], 1),
        _spot("h2", "preflop", [], 2, actions=[
            {"street": "preflop", "position": "SB", "action": "raise", "total_to_bb": 2.5},
            {"street": "preflop", "position": "CO", "action": "call", "total_to_bb": 2.5},
        ]),
        _spot("h2", "flop", ["AC", "6S", "7C"], 2,
              actions=[{"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5}]),
        _spot("h2", "turn", ["AC", "6S", "7C", "2D"], 1,
              actions=[{"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5},
                       {"street": "flop", "position": "CO", "action": "call", "total_to_bb": 1.0}]),
        _spot("h3", "preflop", [], 1),
    ]
    for spot in sequence:
        memory.observe(spot["hand"])
        advice = routed.advise(spot, [], memory=memory)
        memory.record(spot, advice)

    assert [model for model, _ in calls] == [
        "gpt-6-luna", "gpt-6.1-sol", "gpt-6.1-sol", "gpt-6.1-sol",
        "gpt-6-luna", "gpt-6.1-sol", "gpt-6.1-sol", "gpt-6-luna",
    ]
    prompts = [prompt for _, prompt in calls]
    for prompt in prompts:
        assert _EXPLOIT in prompt
        assert "n'invente ni statistiques ni tendances de population" in prompt
    for index, spot in enumerate(sequence):
        if spot["street"] == "preflop":
            assert "Faits vérifiés (code," not in prompts[index]
        else:
            facts_line = verify_hand_facts(
                spot["hero"]["cards"], spot["board"], spot["street"]
            )["line"]
            assert facts_line in prompts[index]
            assert f"Board: {show_cards(spot['board'])}" in prompts[index]

    # Le flop après le préflop luna est un prompt complet FreshHand avec historique brut.
    assert "NOUVELLE MAIN" in prompts[1]
    assert "Conseils déjà donnés" not in prompts[1]
    assert "Historique: preflop BTN raise 2.50 BB" in prompts[1]
    assert "Pot 8.00 BB" in prompts[1]
    assert "cartes A♠ 4♠" in prompts[1] and "tapis 80.00 BB" in prompts[1]
    assert "Depuis le dernier conseil" not in prompts[2]
    assert "Historique: preflop BTN raise 2.50 BB; flop BB call 1.00 BB" in prompts[2]
    assert "Suite de main h1" not in prompts[2]
    # Même en multiway, le préflop reste sur Luna. Le flop ouvre ensuite Sol.
    assert "NOUVELLE MAIN" in prompts[4]
    assert "Conseils déjà donnés" not in prompts[4]
    assert "Depuis le dernier conseil" not in prompts[5]
    assert "NOUVELLE MAIN" in prompts[5]
    assert "Conseils déjà donnés" not in prompts[5]
    assert "Depuis le dernier conseil" not in prompts[6]
    assert "Historique: preflop BTN raise 2.50 BB; flop CO call 1.00 BB" in prompts[6]
    assert "Suite de main h2" not in prompts[6]
    # La nouvelle main repart préflop sur luna et sans delta de la main précédente.
    assert "NOUVELLE MAIN" in prompts[7]
    assert "Suite de main h2" not in prompts[7]
    assert "Conseils déjà donnés" not in prompts[7]


def test_street_route_does_not_fallback_from_transient_postflop_sol_failure(monkeypatch):
    _clear_codex_overrides(monkeypatch)
    monkeypatch.setattr("solvia.advisor._estimation_line", lambda spot, stats: None)
    monkeypatch.setattr("solvia.solver_preflop.timed_hint", lambda spot: (None, 0.0))
    calls = []
    _install_runner_factory(monkeypatch, calls, failing_models={"gpt-6.1-sol"})
    routed = entry.make_advisor(_args())
    memory = HandMemory()

    preflop = _spot("failure-hand", "preflop", [], 1)
    memory.observe(preflop["hand"])
    memory.record(preflop, routed.advise(preflop, [], memory=memory))
    flop = _spot("failure-hand", "flop", ["QS", "TC", "2S"], 1)
    memory.observe(flop["hand"])
    advice = routed.advise(flop, [], memory=memory)

    assert [model for model, _ in calls] == ["gpt-6-luna", "gpt-6.1-sol"]
    assert advice["decision"] is None
    assert "indisponible" in advice["reason"]


def test_unsupported_sol_falls_back_to_luna_and_is_cached_for_later_spots(monkeypatch):
    _clear_codex_overrides(monkeypatch)
    monkeypatch.setattr("solvia.advisor._estimation_line", lambda spot, stats: None)
    monkeypatch.setattr("solvia.solver_preflop.timed_hint", lambda spot: (None, 0.0))
    calls = []
    _install_runner_factory(
        monkeypatch, calls, failing_models={"gpt-6.1-sol"},
        failure_messages={
            "gpt-6.1-sol": "{\"code\":\"model_not_found\",\"message\":\"model is not supported\"}",
        },
    )
    routed = entry.make_advisor(_args())

    flop = _spot("hand-1", "flop", ["QS", "TC", "2S"], 1)
    advice = routed.advise(flop, [], memory=None)
    assert advice["decision"]["action"] == "call"
    assert advice["routed"] == "primary-fallback"
    assert advice["requested_model"] == "gpt-6.1-sol"
    assert advice["fallback_model"] == "gpt-6-luna"

    turn = _spot("hand-2", "turn", ["QS", "TC", "2S", "6H"], 1)
    next_advice = routed.advise(turn, [], memory=None)
    assert next_advice["decision"]["action"] == "call"
    assert next_advice["routed"] == "primary-fallback"
    assert [model for model, _ in calls] == [
        "gpt-6.1-sol", "gpt-6-luna", "gpt-6-luna",
    ]


def test_single_preflop_three_bet_remains_on_luna():
    from solvia.advisor import is_postflop_or_complex

    three_bet = _spot("3bet", "preflop", [], 1, actions=[
        {"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5},
        {"street": "preflop", "position": "SB", "action": "raise", "total_to_bb": 8.0},
    ])
    assert not is_postflop_or_complex(three_bet)


def test_missing_route_setting_keeps_legacy_multiway_dispatch_and_fallback(monkeypatch):
    _clear_codex_overrides(monkeypatch)
    monkeypatch.setattr("solvia.advisor._estimation_line", lambda spot, stats: None)
    monkeypatch.setattr(entry, "_json_setting", lambda key: {
        "codex_expert_model": "legacy-expert",
        # codex_route intentionally absent
    }.get(key))
    calls = []
    _install_runner_factory(monkeypatch, calls, failing_models={"legacy-expert"})
    routed = entry.make_advisor(_args(model="legacy-primary"))

    hu = _spot("legacy", "flop", ["QS", "TC", "2S"], 1)
    mw = _spot("legacy", "flop", ["QS", "TC", "2S"], 2)
    assert routed.route is is_multiway_postflop
    assert routed.fallback_to_primary is True
    assert routed.advise(hu, [], memory=None)["decision"]["action"] == "call"
    fallback = routed.advise(mw, [], memory=None)

    assert fallback["decision"]["action"] == "call"
    assert fallback["routed"] == "primary-fallback"
    assert [model for model, _ in calls] == [
        "legacy-primary", "legacy-expert", "legacy-primary",
    ]


def test_codex_environment_and_cli_overrides_keep_their_existing_scope(monkeypatch):
    calls = []
    _install_runner_factory(monkeypatch, calls)
    monkeypatch.setattr(entry, "_json_setting", lambda key: {
        "codex_expert_model": "config-expert",
        "codex_route": "street",
    }.get(key))
    monkeypatch.setenv("SOLVIA_CODEX_MODEL", "env-primary")
    monkeypatch.setenv("SOLVIA_CODEX_EXPERT", "env-expert")
    monkeypatch.setenv("SOLVIA_CODEX_EFFORT", "medium")
    env_routed = entry.make_advisor(_args())
    assert env_routed.primary.model == "env-primary"
    assert env_routed.expert.model == "env-expert"
    assert env_routed.primary.effort == env_routed.expert.effort == "medium"

    _clear_codex_overrides(monkeypatch)
    cli_routed = entry.make_advisor(_args(model="cli-primary", effort="high"))
    assert cli_routed.primary.model == "cli-primary"
    assert cli_routed.expert.model == "config-expert"
    assert cli_routed.primary.effort == cli_routed.expert.effort == "high"

    monkeypatch.setenv("SOLVIA_CODEX_MODEL", "env-primary")
    monkeypatch.setenv("SOLVIA_CODEX_EXPERT", "env-expert")
    monkeypatch.setenv("SOLVIA_CODEX_EFFORT", "medium")
    combined_routed = entry.make_advisor(_args(model="cli-primary", effort="high"))
    assert combined_routed.primary.model == "cli-primary"
    assert combined_routed.expert.model == "env-expert"
    assert combined_routed.primary.effort == combined_routed.expert.effort == "high"


def test_complex_preflop_routes_to_sol_without_rerouting_standard_heads_up():
    standard = _spot("standard", "preflop", [], 1)
    assert not is_postflop_or_complex(standard)
    assert not is_postflop_or_complex(_spot("not-yet-multiway", "preflop", [], 2))

    multiway = _spot("multiway", "preflop", [], 2, actions=[
        {"street": "preflop", "position": "SB", "action": "raise", "total_to_bb": 2.5},
        {"street": "preflop", "position": "CO", "action": "call", "total_to_bb": 2.5},
    ])
    assert is_postflop_or_complex(multiway)
    assert is_postflop_or_complex(_spot("postflop", "flop", ["AS", "KD", "2C"], 1))

    four_bet = _spot("4bet", "preflop", [], 1, actions=[
        {"street": "preflop", "action": "raise", "total_to_bb": 2.5},
        {"street": "preflop", "action": "raise", "total_to_bb": 8.0},
        {"street": "preflop", "action": "raise", "total_to_bb": 20.0},
    ])
    assert is_postflop_or_complex(four_bet)

    all_in = _spot("allin", "preflop", [], 1)
    all_in["limits"]["call_all_in"] = True
    assert is_postflop_or_complex(all_in)

    tournament_contexts = (
        {"payout": "satellite", "bounty": "none"},
        {"payout": "classic", "bounty": "pko"},
        {"payout": "classic", "bounty": "none", "paid_places": 3,
         "payouts": [50, 30, 20], "stacks": [100, 80, 20]},
    )
    for context in tournament_contexts:
        tournament = _spot("tournament", "preflop", [], 1)
        tournament["tournament"] = context
        assert is_postflop_or_complex(tournament)


def test_missing_model_and_route_settings_use_luna_sol_complex_defaults(monkeypatch):
    _clear_codex_overrides(monkeypatch)
    monkeypatch.setattr(entry, "_json_setting", lambda key: None)
    routed = entry.make_advisor(_args())

    assert isinstance(routed, RoutedAdvisor)
    assert routed.primary.model == "gpt-6-luna"
    assert routed.expert.model == "gpt-6.1-sol"
    assert routed.route is is_postflop_or_complex
    assert routed.fallback_to_primary is True

