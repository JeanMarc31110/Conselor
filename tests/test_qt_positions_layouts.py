"""Positions natives : Twister 3 places (capture réelle) et non-régression 6-max."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solvia" / "table_reader"))

from qt_positions import derive_positions, THREE_SEAT_LAYOUT, SIX_SEAT_LAYOUT  # noqa: E402
from qt_scene_reader import decode_scene  # noqa: E402

FIXTURES = [json.loads(line) for line in
            (ROOT / "tests" / "fixtures" / "qt_layout_snapshots.jsonl").read_text(encoding="utf-8").splitlines()]


def _case(kind, size):
    return next(c for c in FIXTURES if c["kind"] == kind and len(c["expected"]) == size)


def test_twister_three_handed_positions_confirmed():
    case = _case("twister", 3)
    table = decode_scene(case["payload"])
    assert table["confidence"]["positions"] == "confirmed"
    assert table["positions"] == case["expected"] == {"10": "BTN", "3": "SB", "6": "BB"}
    assert table["hero_position"] in ("BTN", "SB", "BB")


def test_twister_heads_up_after_bust_is_btn_sb_vs_bb():
    case = _case("twister", 2)
    table = decode_scene(case["payload"])
    assert table["confidence"]["positions"] == "confirmed"
    assert table["positions"] == {"10": "BTN/SB", "3": "BB"}


def test_sixmax_regression_unchanged():
    case = _case("sixmax", 6)
    table = decode_scene(case["payload"])
    assert table["confidence"]["positions"] == "confirmed"
    assert table["positions"] == case["expected"]
    assert set(table["positions"].values()) == {"BTN", "SB", "BB", "UTG", "HJ", "CO"}


def test_three_seat_layout_is_subset_of_six_seat_points():
    assert set(THREE_SEAT_LAYOUT) <= set(SIX_SEAT_LAYOUT) and len(THREE_SEAT_LAYOUT) == 3


def _decoded(kind, size):
    return decode_scene(_case(kind, size)["payload"])


def test_twister_rejects_mixed_layout_max():
    table = _decoded("twister", 3)
    next(s for s in table["seats"].values() if s["seat"] == "6")["layout_max"] = "6"
    derive_positions(table)
    assert table["confidence"]["positions"] == "unknown"


def test_twister_rejects_unknown_seat_point():
    table = _decoded("twister", 3)
    next(s for s in table["seats"].values() if s["seat"] == "6")["position"] = {"x": -68, "y": 202}
    derive_positions(table)
    assert table["confidence"]["positions"] == "unknown"


def test_twister_rejects_two_dealers_and_unknown_marker():
    table = _decoded("twister", 3)
    table["dealers"].append(copy.deepcopy(table["dealers"][0]))
    derive_positions(table)
    assert table["confidence"]["positions"] == "unknown"
    table = _decoded("twister", 3)
    table["dealers"][0]["position"] = {"x": 1, "y": 1}
    derive_positions(table)
    assert table["confidence"]["positions"] == "unknown"


def test_twister_blind_veto_still_applies():
    table = _decoded("twister", 3)
    bets = {s: v for s, v in table["seat_bets"].items() if v.get("active")}
    small = next(s for s, v in bets.items() if v["amount_bb"].startswith("0,5"))
    big = next(s for s in bets if s != small)
    bets[small]["amount_bb"], bets[big]["amount_bb"] = bets[big]["amount_bb"], bets[small]["amount_bb"]
    derive_positions(table)
    assert table["confidence"]["positions"] == "unknown"
