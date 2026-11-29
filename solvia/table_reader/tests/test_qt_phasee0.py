"""Phase E0 regressions using small, unmodified capture excerpts."""
import copy
import json
from pathlib import Path

from qt_scene_reader import QtSceneReader, decode_scene
from qt_action_history import _baseline
from qt_action_history import NativeActionLedger


FIXTURES = Path(__file__).parent / "tests_fixtures" / "phaseE0"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))["payload"]


def test_complete_empty_native_models_establish_empty_history_and_blind_baseline():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    table = decode_scene(snapshot)

    assert table["native_history_valid"] is True
    assert all(not rows for history in table["native_action_history"].values()
               for rows in history["streets"].values())
    assert _baseline(table) is True

    reader = QtSceneReader()
    reader._on_message({"payload": snapshot}, None)
    assert reader._native_actions.states[table["root"]]["baseline"] is True


def test_empty_native_models_accept_three_native_blind_posts_with_confirmed_roles():
    snapshot = fixture("three_blind_posts_empty_models.jsonl")
    table = decode_scene(snapshot)

    assert table["native_history_valid"] is True
    assert table["positions"] == {"8": "BTN", "10": "SB", "1": "BB",
                                   "3": "HJ", "6": "CO"}
    assert _baseline(table) is True


def test_native_reference_labels_preserve_the_captured_call_and_raise_tokens():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    history = next(record for record in snapshot["records"]
                   if record.get("type") == "native_history" and record.get("seat") == "3")
    history["rows"][0]["actions"] = [
        {"index": 0, "label": "{ref:action_call_txt}(2)"}]
    table = decode_scene(snapshot)
    native = table["native_action_history"]["3"]["streets"]["preflop"][0]
    assert native["label"] == "action_call_txt"
    assert native["action"] == "CALL"
    assert native["confidence"] == "confirmed"

    history["rows"][0]["actions"] = [
        {"index": 0, "label": "table_pz_all_in_txt"}]
    table = decode_scene(snapshot)
    native = table["native_action_history"]["3"]["streets"]["preflop"][0]
    assert native["action"] is None
    assert native["confidence"] == "unknown"


def test_zero_card_view_excludes_waiting_seat_but_unknown_view_keeps_positions_unconfirmed():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    table = decode_scene(snapshot)
    assert table["confidence"]["positions"] == "confirmed"
    assert "5" not in table["positions"]
    assert len(table["positions"]) == 5

    unknown = copy.deepcopy(snapshot)
    unknown["records"] = [record for record in unknown["records"]
                           if not (record.get("type") == "seat_cards_view"
                                   and record.get("seat") == "5")]
    table = decode_scene(unknown)
    assert table["confidence"]["positions"] == "unknown"
    assert table["positions"] == {}


def test_native_action_or_posted_blind_proves_participation_without_cards():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    assert snapshot["type"] == "snapshot"

    acted = copy.deepcopy(snapshot)
    history = next(record for record in acted["records"]
                   if record.get("type") == "native_history" and record.get("seat") == "5")
    history["rows"][0]["actions"] = [{"index": 0, "label": "btn_fold_txt"}]
    acted_table = decode_scene(acted)
    assert acted_table["confidence"]["positions"] == "confirmed"
    assert "5" in acted_table["positions"]

    posted = copy.deepcopy(snapshot)
    chips = next(record for record in posted["records"]
                 if record.get("type") == "seat_chips" and record.get("seat") == "5")
    chips["values"].update({"bActive": "true",
                            "sAmountInBB": "0,50<span>&nbsp;</span>{ref:table_amounts_in_bigblind_txt}",
                            "bShowAmountInBB": "true", "bSwitchBBDisplay": "true"})
    posted_table = decode_scene(posted)
    assert posted_table["confidence"]["positions"] == "confirmed"
    assert "5" in posted_table["positions"]


def test_first_observed_hand_keeps_hero_cards_unconfirmed():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    reader = QtSceneReader()
    reader._on_message({"payload": snapshot}, None)
    table = reader.poll()[0]

    assert table["hero_cards"] is None
    assert table["confidence"]["hero_cards"] == "unknown"


def test_long_snapshot_gap_does_not_erase_complete_native_baseline_when_model_is_unchanged():
    snapshot = fixture("empty_native_models_post_blinds.jsonl")
    reader = QtSceneReader()
    reader._on_message({"payload": snapshot}, None)
    later = copy.deepcopy(snapshot)
    later["timestamp"] += 2001
    reader._on_message({"payload": later}, None)

    state = reader._native_actions.states[snapshot["root"]]
    assert state["baseline"] is True
    assert state["invalid"] is False
    assert reader.poll()[0]["action_history_confirmed"] is True


def _call_derivation_state(stack="20 BB", prior_raise=None):
    ledger = NativeActionLedger()
    call = {"sequence": 2, "timestamp": 2, "seat": "1", "player": "Caller",
            "street": "preflop", "index": 0, "label": "action_call_txt", "action": "CALL",
            "total_bb": None,
            "confidence": {"action": "confirmed", "order": "confirmed", "amount": "unknown"}}
    events = []
    if prior_raise is not None:
        events.append({"sequence": 1, "timestamp": 1, "seat": "3", "player": "Raiser",
                       "street": "preflop", "index": 0, "label": "bet_type_raise_short_txt",
                       "action": "RAISE", "total_bb": prior_raise,
                       "confidence": {"action": "confirmed", "order": "confirmed",
                                      "amount": "unknown" if prior_raise == "unknown" else "confirmed"}})
    events.append(call)
    state = {"baseline": True, "invalid": False, "events": events}
    table = {"native_history_valid": True,
             "native_action_history": {"1": {"streets": {"preflop": [
                 {"index": 0, "label": "action_call_txt"}]}}},
             "seats": {"1": {"avatar": "caller"}},
             "players": {"caller": {"stack": stack}},
             "seat_bets": {"1": {"active": True, "amount_bb": "4 BB",
                                   "show_bb": "true", "switch_bb": "true"}}}
    return ledger, state, table, call


def test_call_amount_derives_only_to_confirmed_preflop_max_with_positive_stack():
    ledger, state, table, call = _call_derivation_state(prior_raise=4.0)
    ledger._derive_confirmed_calls(table, state)
    assert call["total_bb"] == 4.0
    assert call["amount_source"] == "derived: call to confirmed street max"
    assert call["confidence"]["amount"] == "confirmed"


def test_postflop_call_derives_to_highest_confirmed_bet_on_that_street():
    ledger, state, table, call = _call_derivation_state(prior_raise=4.0)
    raise_event = state["events"][0]
    raise_event.update(street="flop", total_bb=6.5)
    call.update(street="flop")
    table["native_action_history"]["1"]["streets"] = {
        "flop": [{"index": 0, "label": "action_call_txt"}]}
    table["seat_bets"]["1"]["amount_bb"] = "6,50 BB"
    ledger._derive_confirmed_calls(table, state)
    assert call["total_bb"] == 6.5
    assert call["confidence"]["amount"] == "confirmed"


def test_call_amount_derivation_refuses_all_in_and_unconfirmed_prior_raise():
    _ledger, state, table, call = _call_derivation_state(stack="0 BB", prior_raise=4.0)
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["confidence"]["amount"] == "unknown"

    _ledger, state, table, call = _call_derivation_state(prior_raise="unknown")
    NativeActionLedger._derive_confirmed_calls(table, state)
    assert call["confidence"]["amount"] == "unknown"


def test_native_amount_conflicting_with_derived_call_invalidates_ledger():
    ledger = NativeActionLedger()
    event = {"sequence": 7, "seat": "1", "street": "preflop", "index": 0,
             "total_bb": 4.0, "amount_source": "derived: call to confirmed street max"}
    state = {"identity": ("1047603175", "9125956298"), "invalid": False,
             "invalid_reasons": [], "events": [event]}
    ledger.states["root"] = state
    ledger.amount({"root": "root", "hand": "9125956298", "sequence": 7, "seat": "1",
                   "street": "table_pre_flop_txt", "index": 0,
                   "values": {"sAmountInBB": "5 BB"}}, None)
    assert state["invalid"] is True
    assert "native amount conflicts with derived call amount" in state["invalid_reasons"]

    event["sequence"] = 8
    event["total_bb"] = 4.0
    state["invalid"] = False
    state["invalid_reasons"] = []
    ledger.amount({"root": "root", "hand": "9125956298", "sequence": 8, "seat": "1",
                   "street": "table_pre_flop_txt", "index": 0,
                   "values": {"sAmountInBB": "unknown"}}, None)
    assert state["invalid"] is True

    event["sequence"] = 9
    state["invalid"] = False
    state["invalid_reasons"] = []
    ledger.amount({"root": "root", "hand": "9125956298", "sequence": 9, "seat": "1",
                   "street": "table_pre_flop_txt", "index": 0,
                   "values": {"sAmountInBB": "4 BB"}}, None)
    assert event["amount_source"] == "derived: call to confirmed street max"
