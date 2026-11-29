"""Offline tests for POKERLIVE_RECOVER_MISSING_ACTIONS. No client, attach or capture writes."""
import pytest
from test_qt_lecteur_20261020 import replay, offline_options, GUARD, BB_CHECK  # noqa: F401

FLAG = "POKERLIVE_RECOVER_MISSING_ACTIONS"
RECOVERED = ("9134320691", "9134328378", "9134335256", "9134341873")
UNCHANGED = ("9133503452", "9133506609", "9133516874", "9133512202", "9133522132",
             "9134322006", "9134325839", "9134329616", "9134336381", "9134339520")


def run(monkeypatch, hand, on, guard=True):
    for flag, value in ((GUARD, guard), (BB_CHECK, True), (FLAG, on)):
        if value:
            monkeypatch.setenv(flag, "1")
        else:
            monkeypatch.delenv(flag, raising=False)
    return list(replay(hand))


def recovered(tables):
    return {(e["timestamp"], e["seat"]) for _, s in tables for e in (s or {}).get("recovered_actions", [])}


@pytest.mark.parametrize("hand", RECOVERED)
def test_chip_transfer_recovers_one_action_and_passes_pot_guard(monkeypatch, hand):
    off = run(monkeypatch, hand, False)
    on = run(monkeypatch, hand, True)
    assert len(recovered(on)) == 1 and not recovered(off)
    assert [t["timestamp"] for t, _ in on] == [t["timestamp"] for t, _ in off]
    for (a, _), (b, _) in zip(off, on):
        if b["action_history_confirmed"]:
            assert "garde-fou" not in b["action_history_status"]
        if a["action_history_confirmed"] and not b["action_history_confirmed"]:
            pytest.fail("recovery must not withdraw a confirmed history")
    assert sum(t["action_history_confirmed"] for t, _ in on) > sum(t["action_history_confirmed"] for t, _ in off)
    for t, _ in on:
        derived = [e for e in t["actions"] if e.get("amount_source") == "derived: unique stack and complete pot transfer"]
        for e in derived:
            assert e["amount_proof"]["timestamp"] < t["timestamp"]


@pytest.mark.parametrize("hand", UNCHANGED)
def test_no_recovery_without_unique_proof(monkeypatch, hand):
    off = run(monkeypatch, hand, False)
    on = run(monkeypatch, hand, True)
    assert not recovered(on)
    assert [t["action_history_confirmed"] for t, _ in on] == [t["action_history_confirmed"] for t, _ in off]


@pytest.mark.parametrize("hand", RECOVERED)
def test_recovery_requires_pot_guard(monkeypatch, hand):
    assert not recovered(run(monkeypatch, hand, True, guard=False))
