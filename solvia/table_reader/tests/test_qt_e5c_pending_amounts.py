"""Phase E5c: pending BET/RAISE amounts reconciled only with a proven chip amount (flag OFF by default)."""
import gzip
import json
import os
from pathlib import Path

from qt_action_history import NativeActionLedger
from qt_scene_reader import QtSceneReader

FIXTURE = Path(__file__).parent / "tests_fixtures" / "e5c_pending_amount_l335.jsonl.gz"
ENV = "POKERLIVE_RECONCILE_PENDING_AMOUNTS"


def _replay(monkeypatch, flag):
    if flag:
        monkeypatch.setenv(ENV, "1")
    else:
        monkeypatch.delenv(ENV, raising=False)
    reader, root = QtSceneReader(), None
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as stream:
        for raw in stream:
            payload = json.loads(raw)["payload"]
            root = payload.get("root") or root
            reader._on_message({"type": "send", "payload": payload}, None)
    return reader._latest[root]


def test_flag_off_by_default_and_real_capture_stays_unconfirmed(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert NativeActionLedger().reconcile_pending is False
    assert _replay(monkeypatch, False)["action_history_confirmed"] is False


def test_real_capture_pending_raise_reconciled_with_flag(monkeypatch):
    assert _replay(monkeypatch, True)["action_history_confirmed"] is True


def _state(first_amount="unknown", first_total=None, later_same_seat=False):
    events = [{"sequence": 1, "seat": "1", "street": "flop", "index": 0, "label": "action_bet_txt",
               "action": "BET", "total_bb": first_total, "confidence": {"amount": first_amount}}]
    if later_same_seat:
        events.append({"sequence": 2, "seat": "1", "street": "flop", "index": 1, "label": "action_raise_txt",
                       "action": "RAISE", "total_bb": None, "confidence": {"amount": "unknown"}})
    return {"baseline": True, "invalid": False, "events": events, "blinds": {}}


def _table(amount="6 BB", active=True, n_actions=1):
    return {"native_history_valid": True, "boards": {"normal": ["As", "Kd", "2c"]},
            "native_action_history": {"1": {"streets": {"flop": [
                {"index": i, "label": "action_bet_txt"} for i in range(n_actions)]}}},
            "seat_bets": {"1": {"active": active, "amount_bb": amount, "show_bb": "true", "switch_bb": "true"}}}


def _run(state, table):
    ledger = NativeActionLedger()
    actual = {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}
    ledger._reconcile_pending_amounts(table, state, actual)
    return state["events"][0]


def test_synthetic_proven_bet_is_reconciled():
    event = _run(_state(), _table())
    assert event["total_bb"] == 6.0 and event["confidence"]["amount"] == "confirmed"


def test_synthetic_refuses_without_proof():
    for table in (_table(active=False), _table(amount=None), _table(amount="0 BB")):
        event = _run(_state(), table)
        assert event["total_bb"] is None and event["confidence"]["amount"] == "unknown"


def test_synthetic_refuses_when_seat_acted_again():
    state = _state(later_same_seat=True)
    event = _run(state, _table(n_actions=2))
    assert event["total_bb"] is None and event["confidence"]["amount"] == "unknown"