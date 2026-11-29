"""Deductions de CALL repetes absents du modele natif PMU (POKERLIVE_INFER_CLOSING_CALLS)."""
from qt_action_history import NativeActionLedger


def BB(v):
    return v + "<span>&nbsp;</span>{ref:table_amounts_in_bigblind_txt}"


def ev(seq, seat, action, total, street="preflop"):
    return {"sequence": seq, "seat": seat, "street": street, "index": 0, "label": "x", "action": action,
            "position": None, "total_bb": total,
            "confidence": {"action": "confirmed", "amount": "confirmed", "order": "confirmed"}}


TABLE = {"positions": {"8": "BTN", "10": "SB", "1": "BB"}, "boards": {"normal": []}, "timestamp": 1,
         "seat_bets": {"8": {"active": True, "amount_bb": BB("25"), "show_bb": "true", "switch_bb": "true"}}}
STATE = {"blinds": {"10": 0.5, "1": 1.0},
         "events": [ev(1, "8", "CALL", 1.0), ev(2, "10", "RAISE", 3.0), ev(3, "1", "RAISE", 25.0)]}


def test_visible_call_equal_to_raise_is_inferred():
    out = NativeActionLedger._infer_visible_calls(None, TABLE, STATE)
    added = out["inferred_visible_calls"]
    assert [(e["seat"], e["action"], e["total_bb"]) for e in added] == [("8", "CALL", 25.0)]
    assert out["events"][-1]["seat"] == "8"


def test_visible_amount_not_a_call_is_not_inferred():
    table = {**TABLE, "seat_bets": {"8": {**TABLE["seat_bets"]["8"], "amount_bb": BB("40")}}}
    assert NativeActionLedger._infer_visible_calls(None, table, STATE) is None


def test_nothing_to_infer_when_matched():
    table = {**TABLE, "seat_bets": {"8": {**TABLE["seat_bets"]["8"], "amount_bb": BB("1")}}}
    assert NativeActionLedger._infer_visible_calls(None, table, STATE) is None