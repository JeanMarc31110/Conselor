"""L'historique PokerStars s'ajoute jusqu'à la rivière."""
import json

from cocos_action_ledger import StreetActionLedger


def _table(hand, board, bets, positions, hero, to_call=0.0, can_check=False):
    seats = {}
    for seat in positions:
        seats[f"s{seat}"] = {"seat": int(seat), "hero": str(seat) == str(hero)}
    return {
        "source": "pokerstars_cocos",
        "table": "Endeavour VII",
        "hand": hand,
        "boards": {"normal": list(board)},
        "seat_bets": {str(k): {"amount_bb": v} for k, v in bets.items()},
        "positions": {str(k): v for k, v in positions.items()},
        "seats": seats,
        "stars_facing": {"can_check": can_check, "call_more": to_call, "hero_seat": str(hero)},
    }


def _labels(table):
    rows = list(table.get("action_history") or []) + list(table.get("actions") or [])
    return [(e["street"], e["seat"], e["action"], e.get("total_bb")) for e in rows]


def test_preflop_actions_stay_when_a_later_action_arrives():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    first = _table("ps-Endeavour VII-353-361", [], {"2": 2.0, "5": 1.0}, positions, hero="5", to_call=1.0)
    ledger.observe(first)
    second = _table(
        "ps-Endeavour VII-353-361", [],
        {"2": 2.0, "5": 1.0, "7": 2.0, "9": 2.5},
        positions, hero="5", to_call=1.5,
    )
    ledger.observe(second)
    labels = _labels(second)
    assert ("preflop", "2", "RAISE", 2.0) in labels
    assert ("preflop", "7", "CALL", 2.0) in labels
    assert ("preflop", "9", "RAISE", 2.5) in labels
    assert labels.index(("preflop", "2", "RAISE", 2.0)) < labels.index(("preflop", "9", "RAISE", 2.5))


def test_missing_bet_does_not_fabricate_a_fold_after_a_raise():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    first = _table("ps-Table-10-20", [], {"2": 0.5, "5": 1.0}, positions, hero="5")
    ledger.observe(first)
    after_raise = _table(
        "ps-Table-10-20", [], {"2": 0.5, "5": 1.0, "7": 2.0}, positions,
        hero="5", to_call=1.0,
    )
    ledger.observe(after_raise)
    assert not any(event[2] == "FOLD" for event in _labels(after_raise))


def test_native_fold_removes_unverified_checks_without_inventing_fold_street():
    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "4": "UTG", "9": "BTN"}
    preflop = _table(
        "ps-native-fold", [], {"10": 0.5, "5": 1.0, "4": 2.0}, positions, hero="5",
    )
    ledger.observe(preflop)
    flop = _table(
        "ps-native-fold", ["2C", "9H", "4C"],
        {"10": 0.5, "5": 1.0, "4": 2.0}, positions, hero="5", can_check=True,
    )
    flop["players"] = {"s4": {"folded": True,
                               "folded_source": "pokerstars_native_view_players",
                               "folded_street": None}}
    ledger.observe(flop)

    assert not any(row[:3] == ("flop", "4", "CHECK") for row in _labels(flop))
    assert not any(row[1] == "4" and row[2] == "FOLD" for row in _labels(flop))


def test_forced_blinds_are_not_published_as_voluntary_raises():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    table = _table(
        "ps-Table-10-20", [], {"2": 0.5, "5": 1.0, "7": 2.0},
        positions, hero="5", to_call=1.0,
    )
    ledger.observe(table)
    rows = _labels(table)
    assert ("preflop", "7", "RAISE", 2.0) in rows
    assert not any(row[1] in ("2", "5") and row[2] == "RAISE" for row in rows)


def test_visible_cocos_action_confirms_matching_action_without_confirming_full_history():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    table = _table(
        "ps-visible-action", [], {"2": 0.5, "5": 1.0, "7": 2.0},
        positions, hero="5", to_call=1.0,
    )
    table["visible_action_indicators"] = [{
        "seat": "7", "action": "RAISE", "street": "preflop",
        "label": "Relancer", "source": "cocos_visible_action_indicator",
    }]

    ledger.observe(table)

    raise_event = next(event for event in table["action_history"] if event["seat"] == "7")
    assert raise_event["action"] == "RAISE"
    assert raise_event["confidence"]["action"] == "confirmed"
    assert raise_event["source"] == "cocos_visible_action_indicator"
    assert table["action_history_confirmed"] is False

    later = _table(
        "ps-visible-action", [], {"2": 0.5, "5": 1.0, "7": 2.0},
        positions, hero="5", to_call=1.0,
    )
    ledger.observe(later)
    retained = next(event for event in later["action_history"] if event["seat"] == "7")
    assert retained["confidence"]["action"] == "confirmed"
    assert retained["source"] == "cocos_visible_action_indicator"


def test_visible_cocos_check_is_added_without_fabricating_an_amount_or_full_history():
    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "9": "BTN"}
    table = _table(
        "ps-visible-check", ["AS", "TH", "AD"],
        {"10": 0.0, "5": 0.0, "9": 0.0}, positions, hero="5", can_check=True,
    )
    table["visible_action_indicators"] = [{
        "seat": "9", "action": "CHECK", "street": "flop",
        "label": "Check", "source": "cocos_visible_action_indicator",
    }]

    ledger.observe(table)

    check = next(event for event in table["actions"] if event["seat"] == "9")
    assert check["action"] == "CHECK"
    assert check["street"] == "flop"
    assert check["confidence"]["action"] == "confirmed"
    assert check["source"] == "cocos_visible_action_indicator"
    assert "total_bb" not in check
    assert table["action_history_confirmed"] is False


def test_repeated_visible_cocos_check_does_not_duplicate_the_action():
    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "9": "BTN"}
    indicator = [{
        "seat": "9", "action": "CHECK", "street": "flop",
        "label": "Check", "source": "cocos_visible_action_indicator",
    }]
    first = _table(
        "ps-visible-check-repeat", ["AS", "TH", "AD"],
        {"10": 0.0, "5": 0.0, "9": 0.0}, positions, hero="5", can_check=True,
    )
    first["visible_action_indicators"] = indicator
    ledger.observe(first)
    second = _table(
        "ps-visible-check-repeat", ["AS", "TH", "AD"],
        {"10": 0.0, "5": 0.0, "9": 0.0}, positions, hero="5", can_check=True,
    )
    second["visible_action_indicators"] = indicator

    ledger.observe(second)

    checks = [event for event in second["actions"] if event["seat"] == "9" and event["action"] == "CHECK"]
    assert len(checks) == 1
    assert checks[0]["confidence"]["action"] == "confirmed"


def test_visible_cocos_fold_is_published_as_confirmed_action():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    table = _table(
        "ps-visible-fold", [], {"2": 0.5, "5": 1.0, "7": 2.0},
        positions, hero="5", to_call=1.0,
    )
    table["players"] = {"s7": {
        "folded": True, "folded_source": "cocos_visible_action_indicator",
    }}
    table["visible_action_indicators"] = [{
        "seat": "7", "action": "FOLD", "street": "preflop",
        "label": "Passer", "source": "cocos_visible_action_indicator",
    }]

    ledger.observe(table)

    fold_event = next(event for event in table["action_history"] if event["action"] == "FOLD")
    assert fold_event["seat"] == "7"
    assert fold_event["confidence"]["action"] == "confirmed"
    assert fold_event["source"] == "cocos_visible_action_indicator"
    assert table["action_history_confirmed"] is False


def test_small_blind_completion_to_one_bb_is_recorded_as_a_limp_call():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    posted = _table(
        "ps-Table-limp-bb", [], {"2": 0.5, "5": 1.0}, positions, hero="5",
    )
    ledger.observe(posted)
    completed = _table(
        "ps-Table-limp-bb", [], {"2": 1.0, "5": 1.0}, positions, hero="5", can_check=True,
    )
    ledger.observe(completed)

    rows = _labels(completed)
    assert ("preflop", "2", "CALL", 1.0) in rows
    assert not any(row[1] == "2" and row[2] == "RAISE" for row in rows)


def test_first_player_completing_to_one_bb_is_recorded_as_a_limp_call():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    posted = _table(
        "ps-Table-hj-limp", [], {"2": 0.5, "5": 1.0}, positions, hero="5",
    )
    ledger.observe(posted)
    limped = _table(
        "ps-Table-hj-limp", [], {"2": 0.5, "5": 1.0, "9": 1.0}, positions, hero="5", can_check=True,
    )
    ledger.observe(limped)

    rows = _labels(limped)
    assert ("preflop", "9", "CALL", 1.0) in rows
    assert not any(row[1] == "9" and row[2] == "RAISE" for row in rows)


def test_new_hand_token_clears_the_previous_hand_ledger():
    ledger = StreetActionLedger()
    positions = {"7": "UTG", "9": "HJ", "4": "CO", "10": "BTN", "2": "SB", "5": "BB"}
    old = _table("ps-Table-10-20", [], {"2": 0.5, "5": 1.0, "7": 3.0}, positions, hero="5")
    ledger.observe(old)
    new = _table("ps-Table-10-21", [], {"2": 0.5, "5": 1.0}, positions, hero="5")
    ledger.observe(new)
    assert all(event[1] not in ("7",) or event[0] != "preflop" for event in _labels(new))


def test_a_late_smaller_open_is_placed_before_the_later_reraise():
    """Checklist Kleo : CO à 2,5 BB vu après la relance BB à 6. CO a ouvert."""
    ledger = StreetActionLedger()
    positions = {"4": "BTN", "5": "SB", "7": "BB", "9": "HJ", "2": "CO"}
    blinds = _table("ps-Kleo-338-353", [], {"5": 0.5, "7": 1.0}, positions, hero="4")
    ledger.observe(blinds)
    raised = _table("ps-Kleo-338-353", [], {"5": 0.5, "7": 6.0}, positions, hero="4", to_call=5.0)
    ledger.observe(raised)
    late = _table(
        "ps-Kleo-338-353", [],
        {"5": 0.5, "7": 6.0, "2": 2.5},
        positions, hero="4", to_call=3.5,
    )
    ledger.observe(late)
    labels = _labels(late)
    opened = ("preflop", "2", "RAISE", 2.5)
    reraised = ("preflop", "7", "RAISE", 6.0)
    assert opened in labels
    assert labels.index(opened) < labels.index(reraised)


def test_a_smaller_reread_does_not_erase_the_previous_raise():
    ledger = StreetActionLedger()
    positions = {"7": "BTN", "9": "SB", "10": "BB", "2": "UTG", "4": "HJ", "5": "CO"}
    first = _table("ps-Endeavour VII-348-356", [], {"9": 2.5, "10": 1.0}, positions, hero="5", to_call=2.5)
    ledger.observe(first)
    second = _table("ps-Endeavour VII-348-356", [], {"9": 0.5, "10": 1.0, "2": 1.0}, positions, hero="5", to_call=1.0)
    ledger.observe(second)
    labels = _labels(second)
    assert ("preflop", "9", "RAISE", 2.5) in labels
    assert ("preflop", "2", "CALL", 1.0) in labels


def test_a_check_already_played_is_visible_while_the_flop_is_still_open():
    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "9": "BTN"}
    pre = _table("ps-Endeavour VII-356-361", [], {"10": 0.5, "5": 1.0, "9": 2.5}, positions, hero="5")
    ledger.observe(pre)
    flop = _table(
        "ps-Endeavour VII-356-361", ["2C", "9H", "4C"],
        {"10": 0.5, "5": 1.0, "9": 0.0}, positions, hero="5", can_check=True,
    )
    ledger.observe(flop)
    labels = _labels(flop)
    assert ("flop", "10", "CHECK", None) in labels
    assert not any(row[:3] == ("flop", "5", "CHECK") for row in labels)
    assert not any(row[:3] == ("flop", "9", "CHECK") for row in labels)


def test_a_check_before_the_flop_bet_is_visible_while_the_flop_is_open():
    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "9": "BTN"}
    pre = _table("ps-Endeavour VII-356-361", [], {"10": 0.5, "5": 1.0, "9": 2.5}, positions, hero="9")
    ledger.observe(pre)
    flop = _table(
        "ps-Endeavour VII-356-361", ["2C", "9H", "4C"],
        {"10": 0.0, "5": 3.0, "9": 0.0}, positions, hero="9", to_call=3.0,
    )
    ledger.observe(flop)
    labels = _labels(flop)
    assert len(flop["boards"]["normal"]) == 3
    assert ("flop", "10", "CHECK", None) in labels
    assert ("flop", "5", "BET", 3.0) in labels
    assert not any(row[:3] == ("flop", "9", "CHECK") for row in labels)


def test_checks_before_the_first_bet_are_ordered_before_the_aggressor():
    ledger = StreetActionLedger()
    positions = {"4": "SB", "5": "BB", "9": "HJ", "2": "BTN"}
    table = _table(
        "ps-check-before-bet", ["JH", "2S", "8H"],
        {"9": 10.0}, positions, hero="5", to_call=10.0,
    )
    table["players"] = {
        "s4": {"folded": True, "folded_source": "pokerstars_native_view_players"},
        "s2": {"folded": True, "folded_source": "pokerstars_native_view_players"},
    }

    ledger.observe(table)

    assert [(e["seat"], e["action"]) for e in table["actions"]] == [
        ("5", "CHECK"), ("9", "BET"),
    ]


def test_flop_checks_stay_when_the_turn_cards_do_not_extend_the_flop():
    ledger = StreetActionLedger()
    positions = {"9": "BTN", "10": "SB", "5": "BB", "7": "CO"}
    pre = _table(
        "ps-Endeavour VII-356-361", [],
        {"9": 2.0, "10": 0.5, "5": 1.0, "7": 0.0}, positions, hero="9",
    )
    ledger.observe(pre)
    flop = _table(
        "ps-Endeavour VII-356-361", ["2C", "9H", "4C"],
        {"9": 1.0, "10": 0.5, "5": 1.0}, positions, hero="9", can_check=True,
    )
    ledger.observe(flop)
    turn = _table(
        "ps-Endeavour VII-356-361", ["TC", "4D", "QC", "5S"],
        {"10": 3.0, "5": 1.0}, positions, hero="9", to_call=2.0,
    )
    ledger.observe(turn)
    river = _table(
        "ps-Endeavour VII-356-361", ["TC", "4D", "QC", "5S", "TD"],
        {"10": 4.0, "5": 2.0}, positions, hero="9", to_call=2.0,
    )
    ledger.observe(river)
    labels = _labels(river)
    assert any(row[0] == "flop" and row[2] == "CHECK" for row in labels)
    assert ("turn", "10", "BET", 3.0) in labels
    assert ("river", "10", "BET", 4.0) in labels


def test_history_is_kept_from_preflop_through_the_river():
    ledger = StreetActionLedger()
    positions = {"5": "SB", "10": "BB", "7": "HJ", "9": "CO", "2": "BTN"}
    pre = _table("ps-Endeavour VII-340-342", [], {"5": 0.5, "10": 1.0, "7": 8.5}, positions, hero="5", to_call=8.0)
    ledger.observe(pre)
    flop = _table(
        "ps-Endeavour VII-340-342", ["AD", "7D", "4S"],
        {"5": 3.0, "10": 3.0, "7": 3.0, "9": 3.0, "2": 3.0},
        positions, hero="5", can_check=True,
    )
    ledger.observe(flop)
    turn = _table(
        "ps-Endeavour VII-340-342", ["AD", "7D", "4S", "QH"],
        {"5": 3.0, "10": 3.0, "7": 3.0, "9": 3.0, "2": 3.0},
        positions, hero="5", can_check=True,
    )
    ledger.observe(turn)
    shove = _table(
        "ps-Endeavour VII-340-342", ["AD", "7D", "4S", "QH"],
        {"5": 3.0, "10": 3.0, "7": 81.7, "9": 3.0, "2": 78.7},
        positions, hero="5", to_call=78.7,
    )
    ledger.observe(shove)
    river = _table(
        "ps-Endeavour VII-340-342", ["AD", "7D", "4S", "QH", "3D"],
        {"5": 3.0, "10": 3.0, "7": 81.7, "9": 3.0, "2": 78.7},
        positions, hero="5", can_check=True,
    )
    ledger.observe(river)
    labels = _labels(river)
    assert ("preflop", "7", "RAISE", 8.5) in labels
    assert any(row[0] == "flop" and row[2] == "CHECK" for row in labels)
    assert ("turn", "7", "BET", 81.7) in labels
    assert labels.index(("preflop", "7", "RAISE", 8.5)) < labels.index(("turn", "7", "BET", 81.7))


