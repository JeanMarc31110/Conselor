"""Face a un tapis adverse qui couvre le heros : PMU ne montre que Fold + All-in.

Captures reelles Twister du 2026-11-01 (mains 9149030035 et 9149038077, shove apres open).
"""
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solvia" / "table_reader"))
sys.path.insert(0, str(ROOT / "solvia"))
sys.modules.setdefault("frida", types.ModuleType("frida"))

from qt_scene_reader import QtSceneReader, hero_to_act as qt_hero_to_act  # noqa: E402
from qt_action_history import _hero_to_act as ledger_hero_to_act  # noqa: E402
from solvia import spot as spot_mod  # noqa: E402
from solvia.advisor import parse_decision, _legal_line  # noqa: E402
from solvia.sticker import format_sticker  # noqa: E402
from solvia.orchestrator import render_text, stamp_for_sticker  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "qt_allin_facing_shove.jsonl"


def _replay(hand):
    reader = QtSceneReader()
    table = None
    for line in FIXTURE.read_text(encoding="utf-8").splitlines():
        message = json.loads(line)
        if message["case"] != hand:
            continue
        payload = message["payload"]
        reader._on_message({"type": "send", "payload": payload}, None)
        if payload.get("type") == "snapshot":
            table = reader._latest.get(payload.get("root"))
    return table


CASES = {"9149030035": 9.5, "9149038077": 8.0}


@pytest.mark.parametrize("hand,stack", CASES.items())
def test_fold_allin_only_is_hero_to_act_and_spot_is_fold_or_call_allin(hand, stack):
    table = _replay(hand)
    assert qt_hero_to_act(table) and spot_mod.hero_to_act(table)
    spot = spot_mod.build_spot(table)
    limits = spot["limits"]
    assert limits["call_all_in"] is True
    assert limits["to_call_bb"] == stack
    assert limits["can_fold"] and limits["can_call"]
    assert not limits["can_raise"] and not limits["can_bet"] and not limits["can_check"]
    line = _legal_line(spot)
    assert "UNIQUEMENT fold ou call" in line and "ALL-IN" in line


@pytest.mark.parametrize("answer", [
    '{"action": "call"}', '{"action": "raise", "size_bb": 20}', '{"action": "all-in"}',
    '{"action": "shove"}', '{"action": "bet", "size_bb": 3}'])
def test_any_aggressive_answer_becomes_allin_call_and_is_displayed(answer):
    spot = spot_mod.build_spot(_replay("9149030035"))
    parsed, error = parse_decision(answer, spot["limits"])
    assert error is None
    assert parsed["decision"] == {"action": "call", "size_bb": 9.5, "all_in": True}
    advice = stamp_for_sticker({**parsed, "street": "preflop"}, spot)
    assert format_sticker(advice) == "ALL-IN 9.5 BB"
    assert render_text(advice).startswith("CONSEIL IA [preflop] : ALL-IN 9.5 BB")


def test_fold_answer_displays_fold():
    spot = spot_mod.build_spot(_replay("9149038077"))
    parsed, error = parse_decision('{"action": "fold"}', spot["limits"])
    assert error is None
    assert format_sticker(stamp_for_sticker({**parsed, "street": "preflop"}, spot)) == "FOLD"


def _btn(action_id):
    return {"action_id": action_id, "visible": True, "enabled": True}


@pytest.mark.parametrize("ids,expected", [
    (["0", "7"], True),                 # tapis couvrant : nouveau
    (["0", "3", "7"], True),            # fold/call/all-in : inchange
    (["0", "3", "23"], True),           # inchange
    (["7"], False),                     # pas de fold : ambigu
    (["0"], False),
    (["0", "7", "23"], False),          # combinaison inattendue : on reste prudent
])
def test_hero_to_act_button_sets(ids, expected):
    table = {"hero_folded": False, "buttons": [_btn(i) for i in ids]}
    assert qt_hero_to_act(table) is expected
    assert spot_mod.hero_to_act(table) is expected


def test_visible_pmu_psob_pre_action_controls_do_not_allow_hero_turn():
    table = {"hero_folded": False, "buttons": [], "psob_buttons": [
        {"action_id": "0", "visible": True},
        {"action_id": "3", "visible": True},
    ]}
    assert qt_hero_to_act(table) is False
    assert spot_mod.hero_to_act(table) is False
    assert ledger_hero_to_act(table) is False

    table["psob_buttons"][1]["visible"] = False
    assert qt_hero_to_act(table) is False
    assert spot_mod.hero_to_act(table) is False
    assert ledger_hero_to_act(table) is False

    table["psob_buttons"][1]["visible"] = True
    table["buttons"] = [_btn("3")]
    assert qt_hero_to_act(table) is True
    assert spot_mod.hero_to_act(table) is True
    assert ledger_hero_to_act(table) is True


def test_pmu_psob_pre_action_controls_cannot_create_an_advice_spot():
    from solvia.spot import Abstain

    table = _replay("9149030035")
    table["buttons"] = []
    table["psob_buttons"] = [
        {"action_id": "0", "text_id": "btn_fold_txt", "amount_bb": "0", "visible": True},
        {"action_id": "7", "text_id": "all_in_txt", "amount_bb": "9.5 BB", "visible": True},
    ]

    with pytest.raises(Abstain, match="héros pas à jouer"):
        spot_mod.build_spot(table)


def test_psob_check_does_not_enable_bet_without_a_bet_control():
    from support import synthetic_table

    table = synthetic_table()
    for seat, bet in table["seat_bets"].items():
        bet.update(active=False, amount_bb="0 BB")
    table["pots"] = [{"amount": "0 BB"}]
    table["buttons"] = [_btn("4")]
    table["psob_buttons"] = [
        {"action_id": "5", "text_id": "table_action_bet_new_txt", "amount_bb": "1", "visible": True},
    ]

    spot = spot_mod.build_spot(table)

    assert spot["limits"]["can_check"] is True
    assert spot["limits"]["can_bet"] is False
    assert spot["limits"]["can_raise"] is False


def test_normal_short_raise_spot_has_no_call_all_in():
    limits = spot_mod.raise_bounds("preflop", [], 3.0, 1.0, 20.0)
    assert limits["call_all_in"] is False and limits["to_call_bb"] == 2.0 and limits["can_raise"]
    parsed, _ = parse_decision('{"action": "call"}', limits)
    assert parsed["decision"] == {"action": "call", "size_bb": None}


def test_shove_bigger_than_stack_caps_call_to_stack():
    limits = spot_mod.raise_bounds("preflop", [], 15.0, 0.5, 6.0)
    assert limits["call_all_in"] and limits["to_call_bb"] == 5.5
