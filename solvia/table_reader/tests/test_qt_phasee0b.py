"""Phase E0b regressions for native amounts and conservative call derivation."""
from qt_action_history import NativeActionLedger
from qt_native_history import EVENT_SOURCE, MODEL_SOURCE
from qt_scene_probe import SOURCE


def _pending_snapshot_matches(pending, scene):
    hands = [r["label"][4:] for r in scene["records"] if r.get("type") == "header"
             and r.get("label", "").startswith("ID: ")]
    views = [r for r in scene["records"] if r.get("type") == "board_view" and r.get("shown") is True]
    histories = [r for r in scene["records"] if r.get("type") == "native_history"
                 and r.get("seat") == pending["seat"]]
    chips = [r for r in scene["records"] if r.get("type") == "seat_chips"
             and r.get("seat") == pending["seat"] and r.get("object") == pending["chip_object"]]
    if len(hands) != 1 or hands[0] != pending["hand"] or len(views) != 1:
        return None
    board_street = {"0":"table_pre_flop_txt", "3":"table_flop_txt", "4":"table_turn_txt", "5":"table_river_txt"}
    if board_street.get(views[0].get("count")) != pending["street"]:
        return None
    rounds = [r for r in histories[0]["rows"] if r.get("street") == pending["street"]] if len(histories) == 1 else []
    if len(rounds) != 1 or len(rounds[0]["actions"]) != pending["index"] + 1:
        return None
    if rounds[0]["actions"][pending["index"]].get("label") != pending["label"] or len(chips) != 1:
        return None
    values = chips[0].get("values", {})
    if any(values.get(k) != "true" for k in ("bActive", "bShowAmountInBB", "bSwitchBBDisplay")):
        return None
    initial = pending.get("initial_values", {})
    changed = (initial.get("bActive") != "true" or initial.get("sAmountInBB") != values.get("sAmountInBB")
               or pending.get("row_amount") == values.get("sAmountInBB"))
    if not changed:
        return None
    return values.get("sAmountInBB") if values.get("sAmountInBB") else None


def _table():
    return {
        "root": "root", "table_id": "1047603175", "hand": "hand-1",
        "table": "table-1", "boards": {"normal": []},
        "native_history_valid": True,
        "native_action_history": {"1": {"player": "Caller", "streets": {
            "preflop": [{"index": 0, "label": "action_call_txt",
                         "action": "CALL", "confidence": "confirmed"}],
            "flop": [], "turn": [], "river": []}}},
        "positions": {"1": "BTN"},
        "seat_bets": {"1": {"active": True, "amount_bb": "4 BB",
                              "show_bb": "true", "switch_bb": "true"}},
    }


def _insert(amount=None):
    row = {"index": 0, "label": "action_call_txt"}
    if amount is not None:
        row["amount"] = amount
    return {"type": "native_action_insert", "sequence": 1, "timestamp": 1,
            "owner": {"root": "root", "table": "table-1", "seat": "1",
                      "player": "Caller", "street": "table_pre_flop_txt"},
            "first": 0, "last": 0, "rows": [row]}


def _call_state(stack, current_bet):
    ledger = NativeActionLedger()
    call = {"sequence": 2, "seat": "1", "street": "preflop", "index": 0,
            "label": "action_call_txt", "action": "CALL", "total_bb": None,
            "confidence": {"amount": "unknown"}}
    state = {"baseline": True, "invalid": False,
             "events": [{"sequence": 1, "street": "preflop", "action": "RAISE",
                         "confidence": {"amount": "confirmed"}, "total_bb": 4.0}, call]}
    table = {"native_history_valid": True,
             "native_action_history": {"1": {"streets": {"preflop": [
                 {"index": 0, "label": "action_call_txt"}]}}},
             "seats": {"1": {"avatar": "caller"}},
             "players": {"caller": {"stack": stack}},
             "seat_bets": {"1": {"active": True, "amount_bb": current_bet,
                                   "show_bb": "true", "switch_bb": "true"}}}
    return ledger, state, table, call


def test_insert_amount_confirms_native_amount_and_later_conflict_invalidates():
    ledger, table = NativeActionLedger(), _table()
    ledger.insert(_insert("4 BB"), table)
    state = ledger.states["root"]
    event = state["events"][0]
    assert event["total_bb"] == 4.0
    assert event["confidence"]["amount"] == "confirmed"
    assert event["amount_source"] == "native"

    ledger.amount({"root": "root", "table": "table-1", "hand": "hand-1",
                   "sequence": 1, "seat": "1", "street": "table_pre_flop_txt",
                   "index": 0, "values": {"sAmountInBB": "5 BB",
                                             "bActive": "true",
                                             "bShowAmountInBB": "true",
                                             "bSwitchBBDisplay": "true"}}, table)
    assert state["invalid"] is True
    assert "conflicting native action amounts" in state["invalid_reasons"]


def test_insert_without_amount_keeps_unknown_amount_behavior():
    ledger, table = NativeActionLedger(), _table()
    ledger.insert(_insert(), table)
    event = ledger.states["root"]["events"][0]
    assert event["total_bb"] is None
    assert event["confidence"]["amount"] == "unknown"
    assert "amount_source" not in event


def test_probe_keeps_pending_across_snapshots_and_reads_later_chip_scene():
    assert "amountRole.writeS32(258)" in MODEL_SOURCE
    assert "item.amount=amountBytes" in MODEL_SOURCE
    assert "native_action_insert" in EVENT_SOURCE
    assert "amountRole.writeS32(258)" in SOURCE
    assert "historyPendingTimeoutMs=10000" in EVENT_SOURCE
    assert "now-value.createdAt>historyPendingTimeoutMs" in EVENT_SOURCE
    assert "hand&&hand!==value.hand" in EVENT_SOURCE
    assert "street&&street!==value.street" in EVENT_SOURCE
    assert "value.seat===owner.seat" in EVENT_SOURCE
    assert "initial.sAmountInBB!==current.sAmountInBB" in EVENT_SOURCE
    assert "pending.rowAmount&&pending.rowAmount===current.sAmountInBB" in EVENT_SOURCE
    assert "observeHistorySnapshot(root,scene)" in SOURCE
    assert "historyPending.delete(key)" in EVENT_SOURCE
    expiry = EVENT_SOURCE.split("function expireHistoryPending", 1)[1].split("\n", 1)[0]
    assert "historyPending.delete(key)" in expiry
    assert "value.createdAt" in expiry and "value.hand" in expiry and "value.street" in expiry
    assert "expireHistoryPending(root)" not in SOURCE


def test_offline_pending_rule_waits_for_matching_active_snapshot():
    pending = {"hand": "h1", "street": "table_turn_txt", "seat": "2", "index": 0,
               "label": "action_bet_txt", "chip_object": "chips-2",
               "initial_values": {"bActive":"false", "sAmountInBB":"30 BB"}}
    def scene(hand="h1", board="4", active="false", count=1, label="action_bet_txt"):
        return {"records": [
            {"type":"header", "label":f"ID: {hand}"},
            {"type":"board_view", "count":board, "shown":True},
            {"type":"native_history", "seat":"2", "rows":[{"street":"table_turn_txt", "actions":[{"label":label}] * count}]},
            {"type":"seat_chips", "seat":"2", "object":"chips-2", "values":{
                "sAmountInBB":"30 BB", "bActive":active, "bShowAmountInBB":"true", "bSwitchBBDisplay":"true"}},
        ]}
    assert _pending_snapshot_matches(pending, scene(active="false")) is None
    assert _pending_snapshot_matches(pending, scene(active="true")) == "30 BB"
    assert _pending_snapshot_matches(pending, scene(hand="h2", active="true")) is None
    assert _pending_snapshot_matches(pending, scene(board="3", active="true")) is None
    assert _pending_snapshot_matches(pending, scene(active="true", count=2)) is None
    stale = dict(pending, initial_values={"bActive":"true", "sAmountInBB":"30 BB"})
    assert _pending_snapshot_matches(stale, scene(active="true")) is None


def test_derived_call_rejects_zero_stack_and_pre_action_short_stack_snapshot():
    _ledger, state, table, call = _call_state("0 BB", "4 BB")
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["confidence"]["amount"] == "unknown"
    assert call.get("total_bb") is None

    # This is a pre-action snapshot: the caller has only 2 BB left and its
    # visible street contribution is still below the confirmed 4 BB maximum.
    _ledger, state, table, call = _call_state("2 BB", "0,50 BB")
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["confidence"]["amount"] == "unknown"
    assert call.get("total_bb") is None


def test_derived_call_accepts_positive_stack_after_native_bet_reaches_max():
    _ledger, state, table, call = _call_state("20 BB", "4 BB")
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["total_bb"] == 4.0
    assert call["amount_source"] == "derived: call to confirmed street max"
    assert call["confidence"]["amount"] == "confirmed"

    # A pre-action snapshot can also support the derivation when the visible
    # stack covers the full amount to call.
    _ledger, state, table, call = _call_state("10 BB", "0,50 BB")
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["total_bb"] == 4.0
    assert call["confidence"]["amount"] == "confirmed"
