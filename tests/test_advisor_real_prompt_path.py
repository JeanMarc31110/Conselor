import json
import re
import time

import pytest

from solvia.advisor import (
    CodexAdvisor,
    RoutedAdvisor,
    _HAND_CHECK,
    _HAND_CHECK_SHA256_12,
    HAND_FACTS_VERSION,
    show_cards,
    short_prompt,
)
from solvia.codex_session import CodexAppSession
from solvia.hand_facts import verify_hand_facts
from solvia.hand_memory import HandMemory


def _planned(prompt):
    """Le faux modèle joue l'action et la taille écrites dans Estimation."""
    match = re.search(
        r"Ligne\s*:\s*(check|fold|suivi|call|mise|relance)(?:\s+(\d+(?:[.,]\d+)?)\s*BB)?",
        prompt or "", re.IGNORECASE,
    )
    if not match:
        return None, None
    action = {
        "check": "check", "fold": "fold", "suivi": "call", "call": "call",
        "mise": "bet", "relance": "raise",
    }[match.group(1).lower()]
    size = float(match.group(2).replace(",", ".")) if match.group(2) else None
    return action, size


def _obey(prompt, fallback):
    action, size = _planned(prompt)
    if action is None:
        action, size = fallback, None
    reason = _reason_for(prompt, action)
    return json.dumps({"action": action, "size_bb": size, "reason": reason}, ensure_ascii=False)


def _reason_for(prompt, action):
    """Le faux modèle cite la ligne Estimation quand elle est dans le prompt."""
    match = re.search(r"largeur (\d+\.\d+)", prompt or "")
    if match and "Estimation :" in (prompt or ""):
        return f"Estimation largeur {match.group(1)} : {action}."
    return "Je call" if action == "call" else "Je check"


MULTIPLICITY_CASES = [
    pytest.param(["KD", "8D"], ["4C", "7D", "8S"], id="Kd8d-pair-eight"),
    pytest.param(["KC", "KH"], ["7C", "7D", "8S", "2H", "3C"], id="KK-two-pairs-K-and-7"),
    pytest.param(["AS", "KC"], ["7C", "7D", "8S", "8H", "2C"], id="AK-two-pairs-8-and-7"),
    pytest.param(["7C", "7D"], ["7H", "7S", "8C", "2H", "3C"], id="77-quads"),
    pytest.param(["AS", "AH"], ["AC", "7C", "7D", "2S", "3H"], id="AA-full-aces-over-sevens"),
]


def make_spot(hand, street, board, active, *, pot=0.0, call=0.0, cards=None):
    opponents = [
        {"position": pos, "name": pos, "stack_bb": 61.0, "committed_bb": call if i == 0 else 0.0,
         "folded": False}
        for i, pos in enumerate(("SB", "CO"))
        if i in active
    ]
    return {
        "hand": hand,
        "street": street,
        "game_format": "cash",
        "hero": {"position": "BTN", "cards": cards or ["AS", "4S"],
                 "stack_bb": 61.0, "committed_bb": 0.0},
        "opponents": opponents,
        "active_opponents": opponents,
        "board": board,
        "pot_bb": pot,
        "actions": [],
        "limits": {
            "to_call_bb": call,
            "can_fold": call > 0,
            "can_check": call == 0,
            "can_call": call > 0,
            "can_bet": call == 0,
            "can_raise": call > 0,
            "min_bet_to_bb": 1.0,
            "min_raise_to_bb": max(1.0, call * 2),
            "max_total_bb": 61.0,
        },
    }


@pytest.mark.parametrize("hero_cards,board", [
    (["AS", "4S"], ["QS", "TC", "2S"]),
    (["AC", "7H"], ["AS", "JD", "3D", "4D", "2S"]),
    (["AS", "KC"], ["AD", "4D", "TD"]),
    (["TS", "7S"], ["2S", "5C", "QS"]),
    (["AS", "9H"], ["TH", "2H", "JH", "QS", "4H"]),
], ids=["A4-flop", "A7-river", "AK-flop", "T7-flop", "A9-river"])
def test_five_logged_error_fixtures_are_raw_and_guarded(hero_cards, board):
    spot = make_spot("logged-case", "river" if len(board) == 5 else "flop", board, [0],
                     pot=45.0 if hero_cards == ["AS", "4S"] else 0.0,
                     call=9.0 if hero_cards == ["AS", "4S"] else 0.0,
                     cards=hero_cards)
    prompt = short_prompt(spot, [])
    assert "cartes " + show_cards(hero_cards) in prompt
    assert "Board: " + show_cards(board) in prompt
    assert _HAND_CHECK in prompt
    if hero_cards == ["AS", "4S"]:
        assert "Pot 45.00 BB" in prompt and "à payer 9.00 BB" in prompt


@pytest.mark.parametrize("hero_cards,board", MULTIPLICITY_CASES)
def test_multiplicity_fixtures_are_raw_and_include_category_instruction(hero_cards, board):
    spot = make_spot("multiplicity-string", "flop" if len(board) == 3 else "river",
                     board, [0], cards=hero_cards)
    prompt = short_prompt(spot, [])

    assert "cartes " + show_cards(hero_cards) in prompt
    assert "Board: " + show_cards(board) in prompt
    assert _HAND_CHECK in prompt
    assert "deux paires seulement si" not in prompt


@pytest.mark.parametrize("hero_cards,board", MULTIPLICITY_CASES)
def test_multiplicity_fixtures_reach_routed_codex_prompt(hero_cards, board):
    captured = []

    def capture(prompt, model=None, timeout=None):
        captured.append(prompt)
        return _obey(prompt, "check")

    routed = RoutedAdvisor(
        CodexAdvisor(model="offline-test", runner=capture, timeout=1),
        CodexAdvisor(model="offline-test", runner=capture, timeout=1),
    )
    spot = make_spot("multiplicity-route", "flop" if len(board) == 3 else "river",
                     board, [0], cards=hero_cards)
    memory = HandMemory()
    memory.observe(spot["hand"])
    advice = routed.advise(spot, [], memory=memory)
    memory.record(spot, advice)

    assert len(captured) == 1
    prompt = captured[0]
    assert "cartes " + show_cards(hero_cards) in prompt
    assert "Board: " + show_cards(board) in prompt
    assert _HAND_CHECK in prompt
    assert "deux paires seulement si" not in prompt


def test_routed_codex_advisor_sends_guarded_current_prompts_through_real_prompt_path(monkeypatch):
    # Keep the preflop _prompt path exercised without running its optional local lookup.
    monkeypatch.setattr("solvia.solver_preflop.timed_hint", lambda spot: (None, 0.0))
    calls = []

    def make_runner(name):
        def capture(prompt, model=None, timeout=None):
            calls.append((name, prompt))
            fallback = "call" if "à payer" in prompt and "à payer 0.00 BB" not in prompt else "check"
            return _obey(prompt, fallback)
        return capture

    luna = CodexAdvisor(model="offline-test", runner=make_runner("luna"), timeout=1)
    sol = CodexAdvisor(model="offline-test", runner=make_runner("sol"), timeout=1)
    routed = RoutedAdvisor(luna, sol)
    memory = HandMemory()
    states = [
        make_spot("A4-hand", "preflop", [], [0, 1]),
        make_spot("A4-hand", "flop", ["QS", "TC", "2S"], [0, 1]),
        make_spot("A4-hand", "flop", ["QS", "TC", "2S"], [0], pot=45.0, call=9.0),
        make_spot("A4-hand", "turn", ["QS", "TC", "2S", "6H"], [0]),
        make_spot("A4-hand", "river", ["QS", "TC", "2S", "6H", "JH"], [0]),
        make_spot("A4-hand", "river", ["QS", "TC", "2S", "6H", "JH"], [0], pot=176.0, call=61.0),
    ]
    for spot in states:
        memory.observe(spot["hand"])
        advice = routed.advise(spot, [], memory=memory)
        memory.record(spot, advice)

    assert [name for name, _ in calls] == ["luna", "sol", "luna", "luna", "luna", "luna"]
    expected_boards = [
        "(aucune carte, préflop)",
        "Q♠ T♣ 2♠",
        "Q♠ T♣ 2♠",
        "Q♠ T♣ 2♠ 6♥",
        "Q♠ T♣ 2♠ 6♥ J♥",
        "Q♠ T♣ 2♠ 6♥ J♥",
    ]
    for index, ((_, prompt), board, spot) in enumerate(zip(calls, expected_boards, states)):
        assert f"Board: {board}" in prompt
        assert "cartes A♠ 4♠" in prompt
        if index == 0:
            assert _HAND_CHECK not in prompt
            assert "Faits vérifiés (code," not in prompt
        else:
            assert _HAND_CHECK in prompt
            expected_facts = verify_hand_facts(spot["hero"]["cards"], spot["board"], spot["street"])["line"]
            assert expected_facts in prompt
            assert prompt.index(f"Board: {board}") < prompt.index(expected_facts)
            assert prompt.index("cartes A♠ 4♠") < prompt.index(expected_facts)
        assert "deux paires seulement si" not in prompt
        if index in (1, 2):
            assert "NOUVELLE MAIN" in prompt
        if index >= 3:
            assert "Depuis le dernier conseil" not in prompt
            assert "Historique:" in prompt


def test_hand_check_hash_reaches_usage_journal_without_starting_codex(tmp_path):
    class FakeSession:
        def __init__(self):
            self.usage_meta = {}
            self.meta_seen = None

        def start(self):
            pass

        def ask(self, prompt, timeout=None):
            self.meta_seen = dict(self.usage_meta)
            return _obey(prompt, "check")

    fake = FakeSession()
    advisor = CodexAdvisor(model="offline-test", session=fake, timeout=1)
    spot = make_spot("hash", "flop", ["QS", "TC", "2S"], [0])
    advice = advisor.advise(spot, [])
    assert advice["decision"]["action"] in ("check", "fold", "call", "bet", "raise")
    assert fake.meta_seen["hand_check_sha256_12"] == _HAND_CHECK_SHA256_12
    assert fake.meta_seen["hand_facts_version"] == HAND_FACTS_VERSION
    assert fake.meta_seen["hand_facts_line"] == verify_hand_facts(
        spot["hero"]["cards"], spot["board"], spot["street"]
    )["line"]

    journal = CodexAppSession(model="offline-test")
    journal.usage_meta = fake.meta_seen
    journal.usage_log = tmp_path / "codex-usage.jsonl"
    journal._usage["turn-test"] = {
        "threadId": "thread-test", "turnId": "turn-test", "tokenUsage": {},
    }
    journal._finish_turn("turn-test", time.monotonic())
    row = json.loads(journal.usage_log.read_text(encoding="utf-8").splitlines()[0])
    assert row["hand_check_sha256_12"] == _HAND_CHECK_SHA256_12
    assert row["hand_facts_version"] == HAND_FACTS_VERSION
    assert row["hand_facts_line"] == fake.meta_seen["hand_facts_line"]


def test_unavailable_facts_do_not_block_or_rewrite_the_single_model_response():
    captured = []

    def capture(prompt, model=None, timeout=None):
        captured.append(prompt)
        return _obey(prompt, "check")

    advisor = CodexAdvisor(model="offline-test", runner=capture, timeout=1)
    spot = make_spot("invalid-cards", "flop", ["QS", "TC", "2S"], [0], cards=["AS", "AS"])
    advice = advisor.advise(spot, [])

    assert len(captured) == 1
    assert "Faits vérifiés (code, prioritaires sur toute raison passée): indisponibles " in captured[0]
    planned, _size = _planned(captured[0])
    assert advice["decision"]["action"] == (planned or "check")
    assert advice["reason"] == _reason_for(captured[0], planned or "check")
