from copy import deepcopy

from cocos_spot_rebuild import (
    _facing_consistent,
    apply_button_facing,
    others_still_to_act,
    spot_ready_for_stars_advice,
)
from cocos_build_table import stars_hero_to_act


def test_unmatched_call_amount_does_not_invent_a_seat_contribution():
    seat_bets = {
        "1": {"amount_bb": 1.0},
        "2": {"amount_bb": 2.0},
        "6": {"amount_bb": 0.0},
    }
    before = deepcopy(seat_bets)

    rebuilt, facing = apply_button_facing(seat_bets, "6", 3.0)

    assert rebuilt == before
    assert facing == 3.0
    assert not _facing_consistent(rebuilt, "6", 3.0, False)


def test_folded_player_does_not_block_check_when_every_live_player_matched():
    table = {
        "positions": {"1": "SB", "2": "BB", "3": "UTG", "4": "HJ", "5": "CO", "6": "BTN"},
        "boards": {"normal": ["AS", "KD", "2C"]},
        "seats": {
            "seat-5": {"seat": 5, "avatar": "seat-5"},
            "seat-6": {"seat": 6, "avatar": "seat-6", "hero": True},
        },
        "players": {
            "seat-5": {"folded": True, "sit_out": False},
            "seat-6": {"folded": False, "sit_out": False},
        },
        "seat_bets": {
            "1": {"amount_bb": 1.5},
            "2": {"amount_bb": 1.5},
            "3": {"amount_bb": 1.5},
            "4": {"amount_bb": 1.5},
            "5": {"amount_bb": 0.0},
            "6": {"amount_bb": 1.5},
        },
        "stars_facing": {"hero_seat": "6"},
    }

    assert not others_still_to_act(table)


def _preflop_check_table(hero_position, limper=None):
    positions = {"1": "UTG", "2": "HJ", "3": "CO", "4": "BTN", "5": "SB", "6": "BB"}
    hero_seat = next(seat for seat, position in positions.items() if position == hero_position)
    return {
        "source": "pokerstars_cocos",
        "hero_folded": False,
        "confidence": {"hero_cards": "confirmed", "board": "unknown", "positions": "inferred"},
        "hero_cards": ["8S", "4H"],
        "boards": {"normal": [], "upper": None, "lower": None},
        "board_visible_candidates": 0,
        "positions": positions,
        "seats": {f"seat-{seat}": {"seat": int(seat), "hero": seat == hero_seat,
                                     "avatar": f"seat-{seat}"} for seat in positions},
        "players": {f"seat-{seat}": {"folded": False, "sit_out": False,
                                     "stack": "100 BB"} for seat in positions},
        "seat_bets": {seat: {"amount_bb": 1.0 if position == limper else
                                         0.5 if position == "SB" else
                                         1.0 if position == "BB" else 0.0}
                      for seat, position in positions.items()},
        "buttons": [
            {"action_id": "3", "visible": True, "enabled": True, "text": "Check"},
            {"action_id": "4", "visible": True, "enabled": True, "text": "Miser 1 BB"},
        ],
        "stars_facing": {"hero_seat": hero_seat, "can_check": True,
                          "call_more": 0.0, "consistent": True},
        "action_history": [],
    }


def test_bb_can_receive_preflop_advice_after_hj_limp_with_other_seats_folded():
    table = _preflop_check_table("BB", limper="HJ")

    assert not others_still_to_act(table)
    assert stars_hero_to_act(table)
    assert spot_ready_for_stars_advice(table)


def test_early_check_button_still_waits_for_seats_after_utg_preflop():
    table = _preflop_check_table("UTG")

    assert others_still_to_act(table)
    assert not stars_hero_to_act(table)
    assert not spot_ready_for_stars_advice(table)
