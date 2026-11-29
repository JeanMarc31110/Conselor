"""Evidence gates for the two opt-in fixes, using real October 19 payloads."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import types

import pytest

try:
    import frida
except ImportError:
    sys.modules["frida"] = types.ModuleType("frida")

from qt_action_history import NativeActionLedger, _tokens
from qt_scene_reader import QtSceneReader, hero_to_act

FIXTURES = Path(__file__).parent / "tests_fixtures" / "lecteur_20261019"
ALLIN = "POKERLIVE_RESOLVE_ALLIN_LABEL"
CHECKS = "POKERLIVE_RECOVER_MISSING_CHECKS"
HANDS = ("9133503452", "9133506609", "9133516874")


@pytest.fixture(autouse=True)
def isolated_options(monkeypatch):
    for flag in (ALLIN, CHECKS, "POKERLIVE_RECONCILE_PENDING_AMOUNTS",
                 "POKERLIVE_RETAIN_FOLDED_PARTICIPANTS"):
        monkeypatch.delenv(flag, raising=False)


def replay(hand, normalize_sequences=False):
    """Never attach. Optional root-local transport IDs isolate the target defect.

    These single-root extracts contain gaps in global insert sequence IDs, so
    raw gaps must still fail closed. Only this second replay maps IDs and amount links;
    all cards, actions, amounts, scene records and timestamps remain untouched.
    """
    reader = QtSceneReader()
    sequences = {}
    for line in (FIXTURES / f"hand_{hand}.jsonl").read_text(encoding="utf-8").splitlines():
        payload = json.loads(line)
        if normalize_sequences and payload["type"] in ("native_action_insert", "native_action_amount"):
            original = payload["sequence"]
            if payload["type"] == "native_action_insert":
                sequences.setdefault(original, len(sequences) + 1)
            assert original in sequences, "amount without an insert in this extract"
            payload["sequence"] = sequences[original]
        reader._on_message({"type": "send", "payload": payload}, None)
        table = reader._latest.get(payload.get("root"))
        if payload["type"] == "snapshot" and table and table["hand"] == hand:
            yield table, deepcopy(reader._native_actions.states.get(table["root"]))


def defect_visible(table, state):
    if table["hand"] == "9133506609":
        return any(e["label"] == "table_pz_all_in_txt" for e in state["events"])
    captured = {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}
    return ("5", "flop", 0, "btn_check_txt") in _tokens(table) - captured


@pytest.mark.parametrize("hand", HANDS)
@pytest.mark.parametrize("enabled", (False, True))
def test_raw_root_extract_keeps_sequence_gap_veto(monkeypatch, hand, enabled):
    if enabled:
        monkeypatch.setenv(ALLIN, "1")
        monkeypatch.setenv(CHECKS, "1")
    refusals = [(table, state) for table, state in replay(hand)
                if hero_to_act(table) and state and state["baseline"] and defect_visible(table, state)]
    assert refusals
    assert all(not table["action_history_confirmed"] for table, _ in refusals)
    assert any("native action sequence gap or duplicate" in state["invalid_reasons"]
               for _, state in refusals)


# Actual refusal timestamps, not merely the final snapshot of each extract.
REFUSAL_STAMPS = {
    "9133503452": 1792429178797,
    "9133506609": 1792429432508,
    "9133516874": 1792429858575,
}


@pytest.mark.parametrize("hand", HANDS)
@pytest.mark.parametrize("enabled", (False, True))
def test_real_root_local_replay_at_hero_refusal(monkeypatch, hand, enabled):
    if enabled:
        monkeypatch.setenv(ALLIN if hand == "9133506609" else CHECKS, "1")
    table, state = next((table, state) for table, state in replay(hand, normalize_sequences=True)
                        if table["timestamp"] == REFUSAL_STAMPS[hand])
    assert hero_to_act(table)
    assert table["action_history_confirmed"] is enabled
    if not enabled:
        assert defect_visible(table, state)
        return
    assert not state["invalid"] and not state["invalid_reasons"]
    events = state["events"]
    if hand == "9133506609":
        hero_raise = next(e for e in events if e["seat"] == "5" and e["action"] == "RAISE")
        allin = next(e for e in events if e["label"] == "table_pz_all_in_txt")
        assert hero_raise["total_bb"] == 2.5
        assert (allin["seat"], allin["street"], allin["action"], allin["total_bb"]) == ("6", "preflop", "RAISE", 3.0)
        assert hero_raise["sequence"] < allin["sequence"]
        assert allin["amount_source"] == "derived: all-in label + later snapshot chips"
    else:
        checks = [e for e in events if e["street"] == "flop"]
        expected = ["3", "5", "8", "10"] if hand == "9133503452" else ["5", "6"]
        assert [e["seat"] for e in checks] == expected
        assert all(e["action"] == "CHECK" for e in checks)
        assert all(a["sequence"] < b["sequence"] for a, b in zip(checks, checks[1:]))
        hero_check = next(e for e in checks if e["seat"] == "5")
        assert hero_check["confidence"]["order"] == "derived: positional order, all-check street"


def test_all_five_real_allin_refusals_resolved_with_option(monkeypatch):
    def refusals():
        return [table for table, state in replay("9133506609", normalize_sequences=True)
                if hero_to_act(table) and defect_visible(table, state)]
    off = refusals()
    monkeypatch.setenv(ALLIN, "1")
    on = refusals()
    assert len(off) == len(on) == 5
    assert [t["timestamp"] for t in off] == [t["timestamp"] for t in on]
    assert all(not t["action_history_confirmed"] for t in off)
    assert all(t["action_history_confirmed"] for t in on)


def test_options_default_off_and_independent(monkeypatch):
    ledger = NativeActionLedger()
    assert not ledger.resolve_allin_labels and not ledger.recover_missing_checks
    monkeypatch.setenv(ALLIN, "1")
    ledger = NativeActionLedger()
    assert ledger.resolve_allin_labels and not ledger.recover_missing_checks
    monkeypatch.delenv(ALLIN)
    monkeypatch.setenv(CHECKS, "1")
    ledger = NativeActionLedger()
    assert not ledger.resolve_allin_labels and ledger.recover_missing_checks


def event(seat, street, action, sequence, amount=None, position=None, index=0):
    labels = {None: "table_pz_all_in_txt", "CHECK": "btn_check_txt", "BET": "action_bet_txt",
              "RAISE": "bet_type_raise_short_txt", "CALL": "action_call_txt", "FOLD": "btn_fold_txt"}
    return {"sequence": sequence, "timestamp": 10, "seat": seat, "player": f"player{seat}",
            "street": street, "index": index, "label": labels[action], "action": action,
            "position": position, "total_bb": amount,
            "confidence": {"action": "unknown" if action is None else "confirmed", "order": "confirmed",
                           "amount": "not_applicable" if action in ("CHECK", "FOLD") else
                           "confirmed" if amount is not None else "unknown"}}


def scene(events, positions=None, board=None):
    histories = {}
    for e in events:
        h = histories.setdefault(e["seat"], {"player": e["player"], "streets": {
            s: [] for s in ("preflop", "flop", "turn", "river")}})
        h["streets"][e["street"]].append({"index": e["index"], "label": e["label"],
                                         "action": e["action"], "confidence": e["confidence"]["action"]})
    return {"root": "root", "table": "table 1 | test", "table_id": "1", "hand": "hand1",
            "timestamp": 20, "native_history_valid": True, "native_action_history": histories,
            "positions": positions or {}, "confidence": {"positions": "confirmed"},
            "boards": {"normal": [] if board is None else board}, "seat_bets": {}}


def prepared(monkeypatch, flag, captured, table, reasons=()):
    monkeypatch.setenv(flag, "1")
    ledger = NativeActionLedger()
    state = ledger._state(table)
    state.update(baseline=True, events=deepcopy(captured), invalid=bool(reasons), invalid_reasons=list(reasons))
    ledger.last_sequence = max((e["sequence"] for e in captured), default=0)
    return ledger, state


@pytest.mark.parametrize("street,prior,amount,expected", [
    ("preflop", 2.5, "3 BB", "RAISE"), ("preflop", 2.5, "2 BB", "CALL"),
    ("preflop", 2.5, "2.5 BB", "CALL"), ("preflop", None, "0.5 BB", "CALL"),
    ("flop", None, "3 BB", "BET"), ("flop", 2.5, "3 BB", "RAISE")])
def test_allin_classification_from_later_chips(monkeypatch, street, prior, amount, expected):
    events = ([event("5", street, "RAISE", 1, prior)] if prior else [])
    events.append(event("6", street, None, 2))
    table = scene(events, board=[] if street == "preflop" else ["AS", "KD", "2C"])
    table["seat_bets"]["6"] = {"active": True, "amount_bb": amount, "show_bb": "true", "switch_bb": "true"}
    ledger, state = prepared(monkeypatch, ALLIN, events, table)
    ledger.snapshot(table)
    resolved = state["events"][-1]
    assert table["action_history_confirmed"]
    assert resolved["action"] == expected
    assert resolved["confidence"]["action"] == resolved["confidence"]["amount"] == "confirmed"
    assert resolved["amount_source"] == "derived: all-in label + later snapshot chips"


@pytest.mark.parametrize("fault", ["inactive", "unreadable", "zero", "show", "switch", "same_stamp",
                                   "older_stamp", "street", "model", "missing_token", "prior_amount",
                                   "prior_unknown", "later_action", "hand", "root", "invalid"])
def test_allin_without_coherent_proof_remains_unknown(monkeypatch, fault):
    events = [event("5", "preflop", "RAISE", 1, 2.5), event("6", "preflop", None, 2)]
    table = scene(events)
    chips = {"active": True, "amount_bb": "3 BB", "show_bb": "true", "switch_bb": "true"}
    table["seat_bets"]["6"] = chips
    ledger, state = prepared(monkeypatch, ALLIN, events, table)
    if fault == "inactive": chips["active"] = False
    if fault == "unreadable": chips["amount_bb"] = "?"
    if fault == "zero": chips["amount_bb"] = "0 BB"
    if fault == "show": chips["show_bb"] = "false"
    if fault == "switch": chips["switch_bb"] = "false"
    if fault == "same_stamp": table["timestamp"] = 10
    if fault == "older_stamp": table["timestamp"] = 9
    if fault == "street": table["boards"]["normal"] = ["AS", "KD", "2C"]
    if fault == "model": table["native_history_valid"] = False
    if fault == "missing_token": table["native_action_history"]["6"]["streets"]["preflop"] = []
    if fault == "prior_amount": state["events"][0].update(total_bb=None, confidence={"action": "confirmed", "amount": "unknown"})
    if fault == "prior_unknown": state["events"][0]["confidence"]["action"] = "unknown"
    if fault == "later_action": table["native_action_history"]["6"]["streets"]["preflop"].append({"index": 1, "label": "btn_check_txt"})
    if fault == "hand": table["hand"] = "another"
    if fault == "root": table["root"] = "another"
    if fault == "invalid": ledger._mark_invalid(state, "native action sequence gap or duplicate")
    ledger.snapshot(table)
    pending = state["events"][-1]
    assert pending["action"] is None and pending["total_bb"] is None
    assert pending["confidence"]["action"] == pending["confidence"]["amount"] == "unknown"


def check_case(monkeypatch, reasons=()):
    positions = {"3": "SB", "5": "BB", "8": "HJ", "10": "CO"}
    before = event("5", "preflop", "CHECK", 1, position="BB")
    checks = [event(seat, "flop", "CHECK", seq, position=positions[seat])
              for seat, seq in (("3", 2), ("5", 3), ("8", 4), ("10", 5))]
    table = scene([before] + checks, positions, ["AS", "KD", "2C", "3H"])
    ledger, state = prepared(monkeypatch, CHECKS, [before, checks[0], checks[2], checks[3]], table, reasons)
    return ledger, state, table


@pytest.mark.parametrize("reasons", [(), ("native insert without decodable scene",)])
def test_missing_check_recovered_in_positional_order(monkeypatch, reasons):
    ledger, state, table = check_case(monkeypatch, reasons)
    ledger.snapshot(table)
    assert table["action_history_confirmed"] and not state["invalid"]
    checks = [e for e in state["events"] if e["street"] == "flop"]
    assert [e["seat"] for e in checks] == ["3", "5", "8", "10"]
    assert [e["sequence"] for e in checks] == [2, 3, 4, 5]
    assert checks[1]["confidence"]["order"] == "derived: positional order, all-check street"
    assert ledger.last_sequence == 5


@pytest.mark.parametrize("fault", ["BET", "RAISE", "CALL", "FOLD", "prior_bet", "incompatible_order",
                                   "other_invalid", "unknown_positions", "duplicate_positions", "lost_token",
                                   "second_check", "preflop", "invalid_model", "same_stamp", "future_stamp"])
def test_missing_checks_refused_outside_exact_case(monkeypatch, fault):
    ledger, state, table = check_case(monkeypatch)
    rows = table["native_action_history"]["5"]["streets"]["flop"]
    if fault in ("BET", "RAISE", "CALL", "FOLD"):
        replacement = event("5", "flop", fault, 3)
        rows[0].update(label=replacement["label"], action=fault)
    if fault == "prior_bet":
        table["native_action_history"]["3"]["streets"]["flop"][0].update(label="action_bet_txt", action="BET")
        state["events"][1].update(label="action_bet_txt", action="BET", total_bb=2)
        state["events"][1]["confidence"]["amount"] = "confirmed"
    if fault == "incompatible_order": state["events"][2]["sequence"], state["events"][3]["sequence"] = 5, 4
    if fault == "other_invalid": ledger._mark_invalid(state, "native action sequence gap or duplicate")
    if fault == "unknown_positions": table["confidence"]["positions"] = "unknown"
    if fault == "duplicate_positions": table["positions"]["5"] = "SB"
    if fault == "lost_token": table["native_action_history"]["3"]["streets"]["flop"] = []
    if fault == "second_check": rows[0]["index"] = 1
    if fault == "preflop":
        row = rows.pop()
        row["index"] = 1
        table["native_action_history"]["5"]["streets"]["preflop"].append(row)
    if fault == "invalid_model": table["native_history_valid"] = False
    if fault == "same_stamp": table["timestamp"] = 10
    if fault == "future_stamp": state["events"][0]["timestamp"] = 21
    before = deepcopy(state["events"])
    ledger.snapshot(table)
    assert not table["action_history_confirmed"]
    assert state["events"] == before


def test_heads_up_button_checks_last(monkeypatch):
    events = [event("5", "flop", "CHECK", 1, position="BB"),
              event("6", "flop", "CHECK", 2, position="BTN/SB")]
    table = scene(events, {"5": "BB", "6": "BTN/SB"}, ["AS", "KD", "2C"])
    ledger, state = prepared(monkeypatch, CHECKS, events[:1], table)
    ledger.snapshot(table)
    assert table["action_history_confirmed"]
    assert [e["seat"] for e in state["events"]] == ["5", "6"]
    assert 1 < state["events"][1]["sequence"] < 2


def test_unresolved_allin_does_not_confirm_a_later_call(monkeypatch):
    events = [event("5", "preflop", "RAISE", 1, 2.5), event("6", "preflop", None, 2),
              event("8", "preflop", "CALL", 3)]
    table = scene(events)
    # Positive stack would otherwise allow the existing CALL derivation.
    table["seats"] = {"8": {"seat": "8", "avatar": "a8"}}
    table["players"] = {"a8": {"stack": "100 BB"}}
    ledger, state = prepared(monkeypatch, ALLIN, events, table)
    ledger.snapshot(table)
    assert not table["action_history_confirmed"]
    assert state["events"][-1]["total_bb"] is None
    table["timestamp"] = 21
    table["seat_bets"]["6"] = {"active": True, "amount_bb": "3 BB", "show_bb": "true", "switch_bb": "true"}
    ledger.snapshot(table)
    assert table["action_history_confirmed"]
    assert state["events"][-1]["total_bb"] == 3


@pytest.mark.parametrize("native_amount", ["3 BB", "4 BB"])
def test_allin_later_native_amount_preserves_source_or_vetoes_conflict(monkeypatch, native_amount):
    events = [event("6", "preflop", None, 1)]
    table = scene(events)
    table["seat_bets"]["6"] = {"active": True, "amount_bb": "3 BB", "show_bb": "true", "switch_bb": "true"}
    ledger, state = prepared(monkeypatch, ALLIN, events, table)
    ledger.snapshot(table)
    assert table["action_history_confirmed"]
    ledger.amount({"root": "root", "table": table["table"], "hand": "hand1", "sequence": 1,
                   "seat": "6", "street": "table_pre_flop_txt", "index": 0,
                   "values": {"sAmountInBB": native_amount, "bActive": "true",
                              "bShowAmountInBB": "true", "bSwitchBBDisplay": "true"}}, table)
    assert state["invalid"] == (native_amount != "3 BB")
    assert state["events"][0]["amount_source"] == "derived: all-in label + later snapshot chips"
