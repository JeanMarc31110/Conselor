"""Offline regression replays. No client, attach, process control or capture writes."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import types

import pytest

sys.modules.setdefault("frida", types.ModuleType("frida"))
from qt_action_history import NativeActionLedger, _tokens
from qt_scene_reader import QtSceneReader
from live_advice import _amount_bb
from test_qt_lecteur_20261019 import event, scene

ROOT = Path(__file__).parent
GUARD = "POKERLIVE_HISTORY_POT_GUARD"
BB_CHECK = "POKERLIVE_RECOVER_BB_PREFLOP_CHECK"
EXISTING = ("POKERLIVE_RECONCILE_PENDING_AMOUNTS", "POKERLIVE_RETAIN_FOLDED_PARTICIPANTS",
            "POKERLIVE_RESOLVE_ALLIN_LABEL", "POKERLIVE_RECOVER_MISSING_CHECKS")
BAD_PREFLOP = ("9134329616", "9134341873", "9134335256", "9134336381",
               "9134339520", "9133512202", "9133522132")


@pytest.fixture(autouse=True)
def offline_options(monkeypatch):
    for flag in EXISTING:
        monkeypatch.setenv(flag, "1")
    for flag in (GUARD, BB_CHECK):
        monkeypatch.delenv(flag, raising=False)
    def forbidden(*args, **kwargs):
        pytest.fail("Frida must never be attached during a replay")
    monkeypatch.setattr(sys.modules["frida"], "attach", forbidden, raising=False)
    monkeypatch.setattr(QtSceneReader, "start", forbidden)


def fixture_path(hand):
    candidates = [ROOT / "tests_fixtures" / f"lecteur_{date}" / f"hand_{hand}.jsonl"
                  for date in ("20261019", "20261020")]
    return next(path for path in candidates if path.exists())


def replay(hand):
    """Remap only insert sequence IDs and their amount links, preserving order."""
    reader, sequences = QtSceneReader(), {}
    for line in fixture_path(hand).read_text(encoding="utf-8").splitlines():
        payload = json.loads(line)
        if payload["type"] in ("native_action_insert", "native_action_amount"):
            original = payload["sequence"]
            if payload["type"] == "native_action_insert":
                sequences.setdefault(original, len(sequences) + 1)
            assert original in sequences
            payload["sequence"] = sequences[original]
        reader._on_message({"type": "send", "payload": payload}, None)
        table = reader._latest.get(payload.get("root"))
        if payload["type"] == "snapshot" and table and table["hand"] == hand:
            yield table, deepcopy(reader._native_actions.states.get(table["root"]))


@pytest.mark.parametrize("hand", BAD_PREFLOP)
def test_all_previously_confirmed_incomplete_preflop_streets_are_vetoed(monkeypatch, hand):
    before = {t["timestamp"]: t for t, _ in replay(hand)
              if t["action_history_confirmed"] and len(t["boards"]["normal"] or []) >= 3}
    assert before
    monkeypatch.setenv(GUARD, "1")
    after = {t["timestamp"]: t for t, _ in replay(hand)}
    for stamp in before:
        assert not after[stamp]["action_history_confirmed"]
        assert "garde-fou pot" in after[stamp]["action_history_status"]
        assert after[stamp]["actions"] == before[stamp]["actions"]
    assert any("preflop non close" in after[stamp]["action_history_status"] for stamp in before)


def test_missing_flop_call_cannot_confirm_turn_or_river(monkeypatch):
    before = {t["timestamp"]: t for t, _ in replay("9134320691")
              if t["action_history_confirmed"] and len(t["boards"]["normal"] or []) >= 4}
    assert before
    monkeypatch.setenv(GUARD, "1")
    after = {t["timestamp"]: t for t, _ in replay("9134320691")}
    assert all(not after[stamp]["action_history_confirmed"] for stamp in before)
    assert all("garde-fou pot" in after[stamp]["action_history_status"] for stamp in before)
    assert any("flop non close" in after[stamp]["action_history_status"] for stamp in before)


def test_missing_call_already_visible_in_live_chips_is_vetoed_on_current_street(monkeypatch):
    targets = {"9134329616": ("preflop", ("1",)), "9134341873": ("preflop", ("3",)),
               "9134335256": ("preflop", ("10", "3")), "9134336381": ("preflop", ("3",)),
               "9134339520": ("preflop", ("10",)), "9133512202": ("preflop", ("10",)),
               "9133522132": ("preflop", ("3",)), "9134320691": ("flop", ("8",))}
    tested = 0
    for hand, (street, seats) in targets.items():
        monkeypatch.delenv(GUARD, raising=False)
        before = []
        for table, state in replay(hand):
            if (not table["action_history_confirmed"]
                    or len(table["boards"]["normal"] or []) != (0 if street == "preflop" else 3)):
                continue
            for seat in seats:
                calls = [e for e in state["events"] if e["seat"] == seat and e["street"] == street]
                chips = table["seat_bets"].get(seat, {})
                amount = _amount_bb(chips.get("amount_bb"))
                if (calls and calls[-1]["action"] == "CALL" and chips.get("active") is True
                        and amount is not None and amount > calls[-1]["total_bb"] + .02):
                    before.append(table["timestamp"])
        monkeypatch.setenv(GUARD, "1")
        after = {t["timestamp"]: t for t, _ in replay(hand)}
        for stamp in before:
            assert not after[stamp]["action_history_confirmed"]
            assert "garde-fou pot" in after[stamp]["action_history_status"]
        tested += len(before)
    assert tested > 0


@pytest.mark.parametrize("hand", ("9134322006", "9134325839"))
def test_real_hero_bb_native_check_is_recovered_last_preflop(monkeypatch, hand):
    missing = ("6", "preflop", 0, "btn_check_txt")
    before = {t["timestamp"]: (t, state) for t, state in replay(hand) if state
              and not state["invalid"] and missing in _tokens(t)
              - {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}}
    assert before
    monkeypatch.setenv(BB_CHECK, "1")
    after = {t["timestamp"]: (t, state) for t, state in replay(hand)}
    recovered, eligible = [], []
    for stamp, (old, old_state) in before.items():
        table, state = after[stamp]
        prefix = [e for e in old_state["events"] if e["street"] == "preflop"]
        if (old["native_history_valid"] and old["confidence"]["positions"] == "confirmed"
                and old_state["baseline"] and old["positions"].get("6") == "BB"
                and {e["seat"] for e in prefix} == set(old["positions"]) - {"6"}
                and len(prefix) == len(old["positions"]) - 1
                and all(e["action"] in ("CALL", "FOLD") and e["confidence"]["action"] == "confirmed"
                        and e["confidence"]["amount"] != "unknown"
                        and (e["action"] == "FOLD" or e["total_bb"] == 1) for e in prefix)):
            eligible.append(stamp)
            derived = [e for e in state["events"] if e["confidence"].get("order") == "derived: BB option check"]
            assert len(derived) == 1
            if all(e["confidence"]["amount"] != "unknown" and e["confidence"]["action"] == "confirmed"
                   for e in old_state["events"]):
                assert table["action_history_confirmed"]
        if not table["action_history_confirmed"]:
            continue
        recovered.append(stamp)
        checks = [e for e in state["events"] if e["street"] == "preflop"]
        assert checks[-1]["seat"] == "6" and checks[-1]["action"] == "CHECK"
        assert checks[-1]["confidence"]["order"] == "derived: BB option check"
        assert all(a["sequence"] < b["sequence"] for a, b in zip(state["events"], state["events"][1:]))
        assert not old["action_history_confirmed"]
    assert recovered and eligible
    monkeypatch.setenv(GUARD, "1")
    both = {t["timestamp"]: t for t, _ in replay(hand)}
    assert any(both[stamp]["action_history_confirmed"] for stamp in recovered)


@pytest.mark.parametrize("hand,count", [("9133503452", 76), ("9133506609", 134), ("9133516874", 90),
                                       ("9134329616", 166), ("9134322006", 54), ("9134325839", 44)])
def test_guard_default_off_preserves_observed_baseline(monkeypatch, hand, count):
    assert not NativeActionLedger().history_pot_guard
    assert not NativeActionLedger().recover_bb_preflop_check
    def forbidden(*args):
        pytest.fail("OFF must not inspect or veto the pot")
    monkeypatch.setattr(NativeActionLedger, "_history_pot_problem", forbidden)
    baseline = [t for t, _ in replay(hand)]
    monkeypatch.setenv(GUARD, "0")
    assert [t for t, _ in replay(hand)] == baseline
    assert sum(t["action_history_confirmed"] for t in baseline) == count


def bb_case(monkeypatch):
    monkeypatch.setenv(BB_CHECK, "1")
    positions = {"1": "BTN", "2": "SB", "6": "BB", "8": "CO"}
    prefix = [event("8", "preflop", "CALL", 1, 1, "CO"),
              event("1", "preflop", "FOLD", 2, position="BTN"),
              event("2", "preflop", "FOLD", 3, position="SB")]
    check = event("6", "preflop", "CHECK", 4, position="BB")
    table = scene(prefix + [check], positions)
    table["seats"] = {s: {"seat": s, "hero": s == "6"} for s in positions}
    ledger = NativeActionLedger()
    state = ledger._state(table)
    state.update(baseline=True, events=deepcopy(prefix), blinds={"2": .5, "6": 1})
    ledger.last_sequence = 3
    return ledger, state, table


def test_bb_check_inserts_without_changing_native_sequence_ids(monkeypatch):
    ledger, state, table = bb_case(monkeypatch)
    ledger.snapshot(table)
    assert table["action_history_confirmed"] and ledger.last_sequence == 3
    assert state["events"][-1]["sequence"] == 3.5


@pytest.mark.parametrize("fault", ["raise", "bet", "call_2", "unknown_amount", "unknown_action",
                                   "missing_other_action", "other_token_missing", "invalid", "not_hero",
                                   "not_bb", "positions_unknown", "not_last", "no_baseline", "invalid_model"])
def test_bb_check_requires_every_proof(monkeypatch, fault):
    ledger, state, table = bb_case(monkeypatch)
    if fault in ("raise", "bet"):
        action = fault.upper()
        replacement = event("8", "preflop", action, 1, 2, "CO")
        state["events"][0] = replacement
        table["native_action_history"]["8"]["streets"]["preflop"][0].update(label=replacement["label"], action=action)
    if fault == "call_2": state["events"][0]["total_bb"] = 2
    if fault == "unknown_amount": state["events"][0]["confidence"]["amount"] = "unknown"
    if fault == "unknown_action": state["events"][0]["confidence"]["action"] = "unknown"
    if fault == "missing_other_action": state["events"].pop()
    if fault == "other_token_missing":
        table["native_action_history"]["1"]["streets"]["flop"] = [{"index": 0, "label": "btn_check_txt"}]
    if fault == "invalid": ledger._mark_invalid(state, "native action sequence gap or duplicate")
    if fault == "not_hero": table["seats"]["6"]["hero"] = False
    if fault == "not_bb": table["positions"]["6"] = "BTN"
    if fault == "positions_unknown": table["confidence"]["positions"] = "unknown"
    if fault == "not_last": table["native_action_history"]["6"]["streets"]["preflop"][0]["index"] = 1
    if fault == "no_baseline": state["baseline"] = False
    if fault == "invalid_model": table["native_history_valid"] = False
    # Test recovery directly so the separate legacy CALL reconciliation cannot
    # fill a deliberately missing amount in this negative case.
    before = deepcopy(state["events"])
    captured = {(e["seat"], e["street"], e["index"], e["label"]) for e in before}
    ledger._recover_bb_option_check(table, state, _tokens(table), captured)
    assert state["events"] == before


def pot_case(monkeypatch, amount="2 BB", board=None, events=None):
    monkeypatch.setenv(GUARD, "1")
    events = events if events is not None else [event("1", "preflop", "CALL", 1, 1, "BTN/SB"),
                                              event("6", "preflop", "CHECK", 2, position="BB")]
    table = scene(events, {"1": "BTN/SB", "6": "BB"}, board)
    table["pots"] = [{"source_class": "CCompletePotData", "amount": amount,
                      "show_bb": "true", "switch_bb": "true"}]
    ledger = NativeActionLedger()
    state = ledger._state(table)
    state.update(baseline=True, events=deepcopy(events), blinds={"1": .5, "6": 1})
    return ledger, state, table


@pytest.mark.parametrize("board", [[], ["AS", "KD", "2C"], ["AS", "KD", "2C", "3D"]])
def test_coherent_pot_and_closed_streets_remain_confirmed(monkeypatch, board):
    ledger, state, table = pot_case(monkeypatch, board=board)
    ledger.snapshot(table)
    assert table["action_history_confirmed"]
    assert not state["invalid"]


def test_native_complete_pot_includes_live_bets_not_added_twice(monkeypatch):
    ledger, _, table = pot_case(monkeypatch)
    table["seat_bets"] = {s: {"active": True, "amount_bb": "1 BB", "show_bb": "true", "switch_bb": "true"}
                          for s in ("1", "6")}
    ledger.snapshot(table)
    assert table["action_history_confirmed"]


@pytest.mark.parametrize("amount,confirmed", [("2.02 BB", True), ("1.98 BB", True),
                                             ("2.021 BB", False), ("1.979 BB", False)])
def test_pot_tolerance_is_002_bb(monkeypatch, amount, confirmed):
    ledger, _, table = pot_case(monkeypatch, amount)
    ledger.snapshot(table)
    assert table["action_history_confirmed"] is confirmed


def test_multiple_pots_and_folded_blind_contributions(monkeypatch):
    events = [event("1", "preflop", "FOLD", 1, position="BTN/SB")]
    ledger, _, table = pot_case(monkeypatch, amount="1 BB", events=events)
    table["pots"].append({**table["pots"][0], "amount": "0.5 BB"})
    ledger.snapshot(table)
    assert table["action_history_confirmed"]


def test_later_fold_does_not_hide_unmatched_previous_street(monkeypatch):
    events = [event("1", "preflop", "CALL", 1, 1, "BTN/SB"),
              event("6", "preflop", "RAISE", 2, 3, "BB"),
              event("6", "flop", "BET", 3, 1, "BB"),
              event("1", "flop", "FOLD", 4, position="BTN/SB")]
    ledger, _, table = pot_case(monkeypatch, "5 BB", ["AS", "KD", "2C"], events)
    ledger.snapshot(table)
    assert not table["action_history_confirmed"]
    assert "preflop non close" in table["action_history_status"]


def test_native_short_allin_is_not_required_to_match_the_big_blind(monkeypatch):
    short = event("1", "preflop", "CALL", 1, .5, "BTN/SB")
    short["label"] = "table_pz_all_in_txt"
    ledger, _, table = pot_case(monkeypatch, "1.5 BB", ["AS", "KD", "2C"], [short])
    ledger.snapshot(table)
    assert table["action_history_confirmed"]


@pytest.mark.parametrize("call,confirmed", [(2, True), (1, False)])
def test_flop_commitments_checked_independently_of_matching_pot(monkeypatch, call, confirmed):
    events = [event("1", "preflop", "CALL", 1, 1, "BTN/SB"),
              event("6", "preflop", "CHECK", 2, position="BB"),
              event("6", "flop", "BET", 3, 2, "BB"),
              event("1", "flop", "CALL", 4, call, "BTN/SB")]
    ledger, _, table = pot_case(monkeypatch, f"{4 + call} BB", ["AS", "KD", "2C", "3D"], events)
    ledger.snapshot(table)
    assert table["action_history_confirmed"] is confirmed


@pytest.mark.parametrize("fault", ["pot_absent", "pot_unknown", "pot_currency", "blinds_unknown",
                                   "live_chips_unknown", "live_chips_mismatch", "backward_amount"])
def test_guard_fails_closed_without_proof(monkeypatch, fault):
    ledger, state, table = pot_case(monkeypatch)
    if fault == "pot_absent": table["pots"] = []
    if fault == "pot_unknown": table["pots"][0]["amount"] = "?"
    if fault == "pot_currency": table["pots"][0]["show_bb"] = "false"
    if fault == "blinds_unknown": state.pop("blinds")
    if fault.startswith("live_chips"):
        table["seat_bets"]["1"] = {"active": True, "amount_bb": "?" if fault.endswith("unknown") else "2 BB",
                                     "show_bb": "true", "switch_bb": "true"}
    if fault == "backward_amount": state["events"][0]["total_bb"] = .25
    ledger.snapshot(table)
    assert not table["action_history_confirmed"] and not state["invalid"]
    assert "garde-fou pot" in table["action_history_status"]
    assert table["confidence"]["actions"] == "unknown"


def test_transient_pot_refusal_does_not_poison_ledger(monkeypatch):
    ledger, state, table = pot_case(monkeypatch, "1.5 BB")
    ledger.snapshot(table)
    assert not table["action_history_confirmed"] and not state["invalid"]
    table["timestamp"] += 1
    table["pots"][0]["amount"] = "2 BB"
    ledger.snapshot(table)
    assert table["action_history_confirmed"]


def test_index_one_insert_and_tokens_are_not_silently_dropped(monkeypatch):
    monkeypatch.delenv(GUARD, raising=False)
    first = event("1", "preflop", "CALL", 1, 1, "BTN/SB")
    second = event("1", "preflop", "CALL", 2, 3, "BTN/SB", index=1)
    table = scene([first, second], {"1": "BTN/SB", "6": "BB"})
    ledger = NativeActionLedger()
    state = ledger._state(table)
    state.update(baseline=True, events=[first])
    ledger.last_sequence = 1
    ledger.insert({"sequence": 2, "timestamp": 15, "first": 1, "last": 1,
                   "owner": {"root": table["root"], "table": table["table"], "seat": "1",
                             "player": "player1", "street": "table_pre_flop_txt"},
                   "rows": [{"index": i, "label": "action_call_txt"} for i in (0, 1)]}, table)
    assert not state["invalid"]
    assert [e["index"] for e in state["events"]] == [0, 1]
    assert ("1", "preflop", 1, "action_call_txt") in _tokens(table)
