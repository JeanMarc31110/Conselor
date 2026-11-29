"""Preuves des demandes du fil : board, cartes, quota, UTF-8, tables, mémoire, latence."""
import copy
import json
import sys

import pytest

from solvia.advisor import ADVICE_DEADLINE_S, CursorQuotaAdvisor, ModelError, short_prompt
from solvia.decisions import load_advice_payloads
from solvia.orchestrator import Orchestrator, configure_stdio
from solvia.reader_agent import prepare_reader, render_table
from solvia.spot import build_spot
from solvia.sticker import StickerState
from test_solvia import Scripted, _record, flop_for_blind, install_fake_reader, open_then_button


def test_board_is_sent_on_flop_turn_and_river():
    flop = build_spot(flop_for_blind())
    assert "Board: 2♣ 7♦ 9♥" in short_prompt(flop, [])
    turn_table = flop_for_blind()
    turn_table["boards"]["normal"] = ["2C", "7D", "9H", "KS"]
    assert "Board: 2♣ 7♦ 9♥ K♠" in short_prompt(build_spot(turn_table), [])
    river_table = flop_for_blind()
    river_table["boards"]["normal"] = ["2C", "7D", "9H", "KS", "3D"]
    assert "Board: 2♣ 7♦ 9♥ K♠ 3♦" in short_prompt(build_spot(river_table), [])


def test_hero_cards_stay_unconfirmed_until_the_reader_sees_a_change():
    prepare_reader()
    from qt_scene_reader import QtSceneReader

    reader = QtSceneReader()

    def scene(cards, stamp):
        return {
            "root": "win",
            "table_id": "99",
            "hand": "main-1",
            "hero_cards": list(cards),
            "timestamp": stamp,
            "hero_folded": False,
            "confidence": {"hero_cards": "unknown"},
        }

    first = scene(["AS", "KH"], 1)
    reader._remember_hero_cards(first)
    assert first["hero_cards"] is None
    second = scene(["AS", "KH"], 2)
    reader._remember_hero_cards(second)
    assert second["hero_cards"] is None
    third = scene(["AD", "KC"], 3)
    reader._remember_hero_cards(third)
    assert third["hero_cards"] == ["AD", "KC"]
    assert third["confidence"]["hero_cards"] == "confirmed"


def test_configure_stdio_forces_utf8(monkeypatch):
    class Stream:
        def __init__(self):
            self.encoding = None

        def reconfigure(self, **kwargs):
            self.encoding = kwargs.get("encoding")

    out, err = Stream(), Stream()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "platform", "win32")
    codes = []

    class Kernel:
        @staticmethod
        def SetConsoleOutputCP(code):
            codes.append(code)

        @staticmethod
        def SetConsoleCP(code):
            codes.append(code)

    class Windll:
        kernel32 = Kernel

    import ctypes
    monkeypatch.setattr(ctypes, "windll", Windll, raising=False)
    configure_stdio()
    assert out.encoding == "utf-8"
    assert err.encoding == "utf-8"
    assert codes == [65001, 65001]


def test_cli_json_prints_size_bb(tmp_path, monkeypatch, capsys):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")
    monkeypatch.setenv("SOLVIA_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("SOLVIA_API_KEY", "secret-key")
    monkeypatch.setattr(
        "solvia.__main__.OpenAIAdvisor",
        lambda *args, **kwargs: Scripted([{"action": "raise", "size_bb": 9, "reason": "valeur"}]),
    )
    from solvia.__main__ import main

    assert main(["conseil", str(capture), "--json", "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["decision"]["action"] == "raise"
    assert payload["decision"]["size_bb"] == 9
    assert payload["board"] == []


def test_offline_conseil_reads_only_the_last_decisions(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    first = open_then_button()
    second = open_then_button()
    second["timestamp"] = 2
    second["hand"] = "main-2"
    capture = tmp_path / "capture.jsonl"
    capture.write_text(
        json.dumps(_record(first)) + "\n" + json.dumps(_record(second)) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLVIA_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("SOLVIA_API_KEY", "secret-key")
    used = {}

    def factory(*args, **kwargs):
        advisor = Scripted([
            {"action": "fold", "size_bb": None},
            {"action": "fold", "size_bb": None},
        ])
        used["advisor"] = advisor
        return advisor

    monkeypatch.setattr("solvia.__main__.OpenAIAdvisor", factory)
    from solvia.__main__ import main

    assert main(["conseil", str(capture), "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    assert len(used["advisor"].spots) == 1
    assert used["advisor"].spots[0]["hand"] == "main-2"
    used.clear()
    assert main(["conseil", str(capture), "--max", "2", "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    assert [spot["hand"] for spot in used["advisor"].spots] == ["main-1", "main-2"]
    payloads = load_advice_payloads(capture, 1)
    assert len(payloads) == 1
    assert payloads[0]["table"]["hand"] == "main-2"


def test_live_cocos_hero_turn_states_are_loaded_as_model_inputs(tmp_path):
    capture = tmp_path / "hero-turn-states.jsonl"
    states = [
        {"type": "hero_turn_state", "hand": "main-1", "state": {"hand": "main-1"}},
        {"type": "hero_turn_state", "hand": "main-2", "state": {"hand": "main-2"}},
    ]
    capture.write_text("".join(json.dumps(item) + "\n" for item in states), encoding="utf-8")

    payloads = load_advice_payloads(capture, 1)

    assert len(payloads) == 1
    assert payloads[0]["type"] == "hero_turn_state"
    assert payloads[0]["state"]["hand"] == "main-2"


def test_follow_from_the_end_does_not_replay(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")
    from solvia.orchestrator import follow

    advisor = Scripted([{"action": "fold", "size_bb": None}])
    follow(
        capture, advisor, hud_db=str(tmp_path / "absente.sqlite3"),
        follow_mode=True, from_end=True, idle_stop=0.05, on_advice=lambda _item: None,
    )
    assert advisor.spots == []


def test_two_tables_get_two_stickers_and_one_can_close():
    created = []

    def factory():
        advisor = Scripted([
            {"action": "fold", "size_bb": None},
            {"action": "check", "size_bb": None},
        ])
        advisor.closed = 0
        advisor.close = lambda: setattr(advisor, "closed", advisor.closed + 1)
        created.append(advisor)
        return advisor

    orch = Orchestrator(advisor_factory=factory)
    orch.feed({"type": "windows", "open": [
        {"root": "a", "table": "Table A 111111"},
        {"root": "b", "table": "Table B 222222"},
    ]})
    assert set(orch.tables) == {"a", "b"}
    assert set(orch.board.open) == {"Table A 111111", "Table B 222222"}
    table = open_then_button()
    result = orch.feed({"type": "hero_turn_state", "root": "a", "table": "Table A 111111", "state": table})
    orch.feed({"type": "decision", "root": "b", "table": "Table B 222222", "state": table})
    assert created[0].spots and created[1].spots
    assert result["decision"]["action"] == "fold"  # action comes from the scripted model
    closed = orch.feed({"type": "windows", "open": [{"root": "b", "table": "Table B 222222"}]})
    assert "a" not in orch.tables
    assert "Table A 111111" not in orch.board.open
    assert "b" in orch.tables
    assert created[0].closed == 1
    assert created[1].closed == 0
    assert closed[0]["event"] == "table_closed"
    state = StickerState()
    state.update({"decision": {"action": "fold", "size_bb": None},
                  "table_context": {"table": "Table A 111111"}})
    state.update({"decision": {"action": "check", "size_bb": None},
                  "table_context": {"table": "Table B 222222"}})
    windows = [(1, "Table A 111111"), (2, "Table B 222222")]
    rects = {1: (0, 0, 100, 100), 2: (200, 0, 320, 140)}
    assert set(state.layout(windows, rects.get)) == {"Table A 111111", "Table B 222222"}
    state.update(closed[0])
    assert set(state.layout(windows, rects.get)) == {"Table B 222222"}
    again = orch.feed({"type": "decision", "root": "b", "table": "Table B 222222",
                       "state": flop_for_blind()})
    assert again["decision"]["action"] == "check"
    assert "b" in orch.tables


def test_render_table_keeps_unknown_opponent_stack_unknown():
    spot = {
        "street": "flop",
        "hero": {
            "position": "BB", "cards": ["AD", "3S"], "stack_bb": 97.5,
            "committed_bb": 0.0, "name": "Marco130862",
        },
        "board": ["6H", "2C", "QH"],
        "pot_bb": 5.6,
        "actions": [],
        "opponents": [{
            "name": "Loudaw", "position": "HJ", "stack_bb": None,
            "folded": True, "status": "couché_inféré_par_pot_préflop",
        }],
    }

    rendered = render_table(spot)

    assert "HJ Loudaw couché tapis inconnu" in rendered


def test_stars_sticker_matches_aschera_when_the_title_uses_nbsp():
    from solvia.sticker import match_window

    title = (
        "Temps de poker restant\u00a0: 157\u00a0h\u00a010\u00a0m Aschera VIII - "
        "Hold'em No Limit 0,01\u00a0€/0,02\u00a0€ EUR - Connecté en tant que Marco130862"
    )
    table = "Aschera VIII - Hold'em No Limit 0,01 €/0,02 €"
    assert match_window(table, [(853642, title), (99, "PokerStars Lobby")]) == 853642


def test_stars_sticker_anchors_on_table_name_not_cocos_pointer():
    from solvia.sticker import format_sticker, match_window, table_key
    advice = {
        "decision": {"action": "fold", "size_bb": None},
        "source_class": "IA",
        "table_context": {"table": "Endeavour VII", "root": "0x3c0492", "table_id": "0x3c0492"},
    }
    assert table_key(advice) == "Endeavour VII"
    assert format_sticker(advice) == "FOLD"
    title = ("Temps de poker restant: 158h10m Endeavour VII - Hold'em No Limit "
             "0,05€/0,10€ EUR - Connecté en tant que Marco130862")
    assert match_window("Endeavour VII", [(4131748, title), (99, "PokerStars Lobby")]) == 4131748
    state = StickerState()
    state.update(advice)
    shown = state.layout([(4131748, title)], {4131748: (10, 20, 810, 620)}.get)
    assert shown["Endeavour VII"][0] == "FOLD"


def test_multitable_stars_stickers_show_advice_only_and_clear_per_table():
    from solvia.sticker import StickerState, _intersection_area, _sticker_size

    academia = "Academia VII - Hold'em No Limit 0,05 €/0,10 €"
    finsen = "Finsen VIII - Hold'em No Limit 0,05 €/0,10 €"
    windows = [
        (101, "Temps de poker restant : 149 h 50 m " + academia + " EUR - Connecté"),
        (202, "Temps de poker restant : 149 h 50 m " + finsen + " EUR - Connecté"),
        (303, "PokerStars Lobby"),
    ]
    # Simulate stacked PokerStars windows: advice-only stickers still need
    # separate positions when both tables occupy the same screen rectangle.
    rects = {101: (0, 0, 936, 684), 202: (0, 0, 936, 684)}
    state = StickerState()
    state.update({
        "decision": {"action": "fold", "size_bb": None},
        "source_class": "IA",
        "table_context": {"table": academia},
    })
    state.update({
        "decision": {"action": "check", "size_bb": None},
        "source_class": "IA",
        "table_context": {"table": finsen},
    })

    shown = state.layout(windows, rects.get)
    assert set(shown) == {academia, finsen}
    assert shown[academia][0] == "FOLD"
    assert shown[finsen][0] == "CHECK"
    assert all(name not in text for text, _, _ in shown.values()
               for name in ("Academia", "Finsen"))

    boxes = {}
    for table, (text, center_x, top_y) in shown.items():
        width, height = _sticker_size(text)
        boxes[table] = (center_x - width / 2, top_y, center_x + width / 2, top_y + height)
    assert _intersection_area(boxes[academia], boxes[finsen]) == 0

    state.update({
        "event": "hero_done", "decision": None, "reason": "héros a joué",
        "table_context": {"table": academia},
    })
    after_action = state.layout(windows, rects.get)
    assert academia not in after_action
    assert finsen in after_action


def test_sticker_is_remapped_and_raised_without_activating_the_window():
    from solvia.sticker import _raise_sticker

    calls = []

    class PassiveWindow:
        def deiconify(self):
            calls.append("deiconify")

        def lift(self):
            calls.append("lift")

    _raise_sticker(PassiveWindow())
    assert calls == ["deiconify", "lift"]


def test_pokerstars_sticker_position_is_under_the_hero_seat():
    from solvia.sticker import POKERSTARS_POS, StickerState, table_key

    table = "Gotho VIII - Hold'em No Limit 0,02 €/0,05 €"
    title = ("Temps de poker restant : 157 h 24 m " + table
             + " EUR - Connecté en tant que hero")
    advice = {
        "decision": {"action": "fold", "size_bb": None},
        "source_class": "IA",
        "table_context": {"table": table},
    }
    state = StickerState()
    state.update(advice)

    assert POKERSTARS_POS == (0.5, 0.80)
    shown = state.layout([(115541122, title)], lambda _hwnd: (0, 0, 1192, 861))
    assert table_key(advice) == table
    assert shown[table] == ("FOLD", 596, 688)


def test_pmu_sticker_anchor_is_below_hero_seat_and_inside_table():
    from solvia.sticker import DEFAULT_POS, StickerState

    table = "Horsham 854368520 | NL Hold'em | 0,10€/0,25€"
    advice = {
        "decision": {"action": "fold", "size_bb": None},
        "table_context": {"table": table},
    }
    state = StickerState()
    state.update(advice)
    shown = state.layout([(1, table)], lambda _hwnd: (0, 0, 780, 550))
    _text, x, y = shown[table]

    # PMU hero seat occupies roughly y=434..469 in the observed 780x550 window.
    assert DEFAULT_POS[0] == 0.5
    assert 469 < y < 550
    assert x == 390


def test_fold_and_hand_end_clear_the_sticker_the_same_way_on_pmu_and_stars():
    """PMU et PokerStars passent par le même effacement : fold, puis fin de main."""
    from pathlib import Path
    check = {
        "decision": {"action": "check", "size_bb": None},
        "reason": "Paire d’As kicker 6, effectif 95 BB, SPR 8,80 : main moyenne, contrôle du pot sans HUD.",
        "source": "ia", "label": "IA", "model": "auto", "street": "turn", "source_class": "IA",
        "table_context": {
            "table": "Endeavour VII", "root": "0x3c0492", "table_id": "0x3c0492",
            "hwnd": "0x3c0492", "snapshot_ts_ms": 1795667334997,
        },
    }
    log = Path(r"C:\Users\rigai\Desktop\Conselor\logs\sessions"
               r"\20261126-044632-983-pokerstars\sticker.jsonl")
    if log.exists():
        found = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
        real = next(row for row in found if (row.get("table_context") or {}).get("snapshot_ts_ms") == 1795667334997)
        assert real["decision"] == check["decision"]
        assert real["table_context"]["table"] == "Endeavour VII"
    tables = (
        ("0x3c0492", "Endeavour VII", "ps-Endeavour VII-329-369", check),
        ("pmu-root", "Galati 111111 | NL Holdem", "main-pmu", {
            "decision": {"action": "check", "size_bb": None},
            "source_class": "IA",
            "table_context": {"table": "Galati 111111 | NL Holdem", "root": "pmu-root"},
        }),
    )
    for root, title, hand, shown in tables:
        state = StickerState()
        state.update(shown)
        assert state.texts[title] == "CHECK"
        orch = Orchestrator(advisor=None)
        try:
            orch._ensure(root, title)
            folded = orch.feed({"type": "hero_done", "root": root, "hand": hand})
            assert folded["event"] == "hero_done"
            assert folded["reason"] == "héros a joué"
            assert folded["decision"] is None
            assert folded["table_context"]["table"] == title
            state.update(folded)
            assert title not in state.texts
            state.update(shown)
            assert state.texts[title] == "CHECK"
            ended = orch.feed({"type": "hand_end", "root": root, "hand": hand})
            assert ended["event"] == "hand_end"
            assert ended["reason"] == "main terminée"
            assert ended["decision"] is None
            assert ended["table_context"]["table"] == title
            state.update(ended)
            assert title not in state.texts
        finally:
            orch.close_all()


def test_hand_memory_sends_a_delta_then_resets(monkeypatch, capsys):
    # Ce test porte sur la mémoire; le contrat Estimation est vérifié séparément.
    monkeypatch.setattr("solvia.advisor._estimation_line", lambda spot, stats: None)
    prompts = []

    def runner(prompt, model=None, timeout=None):
        prompts.append(prompt)
        reason = ["premier flop", "deuxieme flop", "tour turn", "main suivante"][len(prompts) - 1]
        action = "fold" if len(prompts) == 4 else "check"
        return json.dumps({"action": action, "size_bb": None, "reason": reason})

    advisor = CursorQuotaAdvisor(runner=runner)
    closes = []
    advisor.close = lambda: closes.append(1)
    orch = Orchestrator(advisor)
    flop = flop_for_blind()
    second = copy.deepcopy(flop)
    second["timestamp"] = 4
    second["actions"] = [{"seat": "5", "street": "flop", "action": "CHECK"}]
    turn = copy.deepcopy(second)
    turn["timestamp"] = 5
    turn["boards"]["normal"] = ["2C", "7D", "9H", "KS"]
    turn["actions"] = list(second["actions"]) + [
        {"seat": "5", "street": "turn", "action": "CHECK"},
    ]
    nxt = open_then_button()
    nxt["hand"] = "main-2"
    for table in (flop, second, turn, nxt):
        orch.consider(table, root="fenetre", context={"table": "Galati 111111 | NL"})
    assert "Board: 2♣ 7♦ 9♥" in prompts[0]
    assert "premier flop" not in prompts[0]
    assert "Depuis le dernier conseil" not in prompts[1]
    assert "Historique:" in prompts[1] and "flop" in prompts[1] and "check" in prompts[1]
    assert "Depuis le dernier conseil" not in prompts[2]
    assert "turn" in prompts[2] and "check" in prompts[2]
    assert "Board: 2♣ 7♦ 9♥ K♠" in prompts[2]
    assert "NOUVELLE MAIN" in prompts[3]
    assert "premier flop" not in prompts[3]
    assert "deuxieme flop" not in prompts[3]
    assert closes == []
    assert orch.tables["fenetre"].advisor is advisor
    orch.tables["fenetre"].end_hand()
    assert orch.tables["fenetre"].memory.entries == []
    assert advisor is orch.tables["fenetre"].advisor
    err = capsys.readouterr().err
    assert "TEMPS lecture=" in err
    assert "modèle=" in err
    assert "stats=" in err


def test_exploit_line_changes_the_prompt_when_stats_are_present():
    spot = build_spot(open_then_button())
    bare = short_prompt(spot, [])
    rich = short_prompt(spot, [{
        "position": "UTG", "name": "player-0", "hands": 80,
        "lines": ["vpip 40/80 (UTG)"],
    }])
    assert bare != rich
    assert "Base exploitante NL10/25 PMU" in bare
    assert "Base exploitante NL10/25 PMU" in rich
    assert "vpip 40/80 (UTG)" in rich
    assert "vpip 40/80" not in bare
    assert "Stats: aucune" in bare
    assert "k/n" in rich


def test_skills_are_sent_once_at_preheat(tmp_path, monkeypatch):
    prompts = []

    def runner(prompt, model=None, timeout=None):
        prompts.append(prompt)
        return '{"action":"fold","size_bb":null,"reason":"x"}'

    advisor = CursorQuotaAdvisor(runner=runner)
    advisor.preheat()
    advisor.advise(build_spot(open_then_button()), [])
    advisor.preheat()
    assert len(prompts) == 2
    assert "nlhe-cashgame-6max" in prompts[0]
    assert "profondeurs.md" in prompts[0]
    assert "N'ouvre aucun fichier" in prompts[1]
    assert "profondeurs.md" not in prompts[1]


def test_deadline_returns_no_advice_instead_of_waiting():
    seen = []

    def runner(prompt, model=None, timeout=None):
        seen.append(timeout)
        raise ModelError("délai de l'agent Cursor dépassé")

    advice = CursorQuotaAdvisor(runner=runner).advise(build_spot(open_then_button()), [])
    assert seen == [ADVICE_DEADLINE_S]
    assert advice["decision"] is None
    assert advice["reason"].startswith("pas de conseil")


def test_stale_pot_label_does_not_hide_confirmed_bets():
    table = flop_for_blind()
    table["pots"] = [{"amount": "2 BB"}]
    for seat in table["seat_bets"]:
        table["seat_bets"][seat] = {"active": False, "amount_bb": "0 BB"}
    for item in table["action_history"]:
        if item.get("action") == "CALL":
            item["total_bb"] = "6 BB"
            item["confidence"] = {"action": "confirmed", "amount": "confirmed"}
    spot = build_spot(table)
    assert spot["pot_bb"] == 6
    assert spot["hero"]["committed_bb"] == 0


def test_pot_flicker_does_not_advise_twice_and_partial_board_is_silent():
    advisor = Scripted([
        {"action": "check", "size_bb": None},
        {"action": "check", "size_bb": None},
    ])
    orch = Orchestrator(advisor)
    table = flop_for_blind()
    assert orch.consider(table)["decision"]["action"] == "check"
    again = flop_for_blind()
    again["pots"] = [{"amount": "9 BB"}]
    repeated = orch.consider(again)
    assert repeated is None or repeated.get("refresh") is True
    assert len(advisor.spots) == 1
    partial = flop_for_blind()
    partial["boards"]["normal"] = ["2C", "7D"]
    assert orch.consider(partial) is None
    assert len(advisor.spots) == 1


def test_offline_last_skips_a_trailing_snapshot_where_hero_is_not_acting(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    hero = open_then_button()
    hero["hand"] = "main-hero"
    idle = open_then_button()
    idle["hand"] = "main-idle"
    idle["timestamp"] = 9
    idle["buttons"] = []
    capture = tmp_path / "capture.jsonl"
    capture.write_text(
        "\n".join(json.dumps(_record(table)) for table in (hero, idle)) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLVIA_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("SOLVIA_API_KEY", "secret-key")
    used = {}

    def factory(*_args, **_kwargs):
        advisor = Scripted([{"action": "fold", "size_bb": None}])
        used["advisor"] = advisor
        return advisor

    monkeypatch.setattr("solvia.__main__.OpenAIAdvisor", factory)
    from solvia.__main__ import main

    assert main(["conseil", str(capture), "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    assert [spot["hand"] for spot in used["advisor"].spots] == ["main-hero"]


def test_complete_pot_amount_in_bb_overrides_a_stale_label():
    table = flop_for_blind()
    table["pots"] = [{"amount": "2 BB", "complete_amount": "18 BB"}]
    for seat in table["seat_bets"]:
        table["seat_bets"][seat] = {"active": False, "amount_bb": "0 BB"}
    spot = build_spot(table)
    assert spot["pot_bb"] >= 18


def test_file_read_time_excludes_the_model(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")

    class Slow(Scripted):
        def advise(self, spot, stats, memory=None):
            import time
            time.sleep(0.3)
            return super().advise(spot, stats, memory)

    from solvia.orchestrator import follow
    advisor = Slow([{"action": "fold", "size_bb": None}])
    session = follow(capture, advisor, hud_db=str(tmp_path / "absente.sqlite3"), on_advice=lambda _item: None)
    assert session.count == 1
    assert session.read_ms < 150


def test_acp_trace_records_fs_reads_and_rejects_tools(tmp_path):
    script = tmp_path / "fake_acp.py"
    script.write_text(
        "import json, sys\n"
        "def read():\n"
        "    line = sys.stdin.buffer.readline()\n"
        "    if not line:\n"
        "        return None\n"
        "    return json.loads(line.decode('utf-8'))\n"
        "def write(obj):\n"
        "    sys.stdout.buffer.write((json.dumps(obj) + '\\n').encode('utf-8'))\n"
        "    sys.stdout.buffer.flush()\n"
        "while True:\n"
        "    msg = read()\n"
        "    if msg is None:\n"
        "        break\n"
        "    method, mid = msg.get('method'), msg.get('id')\n"
        "    if method == 'initialize':\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'protocolVersion':1}})\n"
        "    elif method == 'session/new':\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'sessionId':'s1'}})\n"
        "    elif method == 'session/set_mode':\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{}})\n"
        "    elif method == 'session/prompt':\n"
        "        write({'jsonrpc':'2.0','id':700,'method':'fs/read_text_file','params':{'path':'skill.md'}})\n"
        "        reply = read()\n"
        "        assert 'content' in reply['result']\n"
        "        write({'jsonrpc':'2.0','method':'session/update','params':{'update':{'sessionUpdate':'agent_message_chunk','content':{'type':'text','text':'OK'}}}})\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'stopReason':'end_turn'}})\n"
        "    else:\n"
        "        write({'jsonrpc':'2.0','id':mid,'error':{'code':-32601,'message':'unsupported'}})\n",
        encoding="utf-8",
    )
    from solvia.cursor_session import CursorAcpSession
    import sys
    trace = tmp_path / "acp.jsonl"
    session = CursorAcpSession(
        argv=[sys.executable, "-u", str(script)], workspace=tmp_path, timeout=10, trace=trace,
    )
    session.start()
    try:
        assert "OK" in session.ask("spot")
    finally:
        session.close()
    logged = trace.read_text(encoding="utf-8")
    assert "fs/read_text_file" in logged
    assert "stopReason" in logged
    assert '"dir": "out"' in logged
    assert '"dir": "in"' in logged


def test_ping_model_prints_cold_then_warm(monkeypatch, capsys):
    class Fake:
        def open(self):
            return None

        def close(self):
            return None

        def _call(self, text):
            return "OK"

    monkeypatch.setattr("solvia.__main__.CursorQuotaAdvisor", lambda **_kwargs: Fake())
    from solvia.__main__ import main

    assert main(["ping-model"]) == 0
    output = capsys.readouterr().out
    assert "froid:" in output
    assert "chaud:" in output
    assert output.index("froid:") < output.index("chaud:")


def test_ping_model_conseil_sends_a_spot(monkeypatch, capsys):
    prompts = []

    class Fake:
        def preheat(self):
            prompts.append("skill")

        def advise(self, spot, stats, memory=None):
            prompts.append(spot["hero"]["cards"])
            return {"decision": {"action": "fold", "size_bb": None}, "reason": "test"}

        def close(self):
            return None

    monkeypatch.setattr("solvia.__main__.CursorQuotaAdvisor", lambda **_kwargs: Fake())
    from solvia.__main__ import main

    assert main(["ping-model", "--conseil"]) == 0
    output = capsys.readouterr().out
    assert "conseil froid:" in output
    assert "conseil chaud:" in output
    assert prompts[0] == "skill"
    assert prompts[1] == ["AS", "KH"]


def test_same_street_can_produce_two_decisions():
    advisor = Scripted([
        {"action": "check", "size_bb": None},
        {"action": "fold", "size_bb": None},
    ])
    orch = Orchestrator(advisor)
    first = orch.consider(flop_for_blind())
    second_table = flop_for_blind()
    second_table["actions"] = [{"seat": "5", "street": "flop", "action": "BET", "total_bb": "4 BB",
                                "confidence": {"action": "confirmed", "amount": "confirmed"}}]
    second_table["seat_bets"]["5"] = {"active": True, "amount_bb": "4 BB"}
    second_table["pots"] = [{"amount": "6 BB"}]
    second = orch.consider(second_table)
    assert first["street"] == second["street"] == "flop"
    assert [item["decision"]["action"] for item in (first, second)] == ["check", "fold"]
    assert len(orch.tables["table"].memory.entries) == 2
