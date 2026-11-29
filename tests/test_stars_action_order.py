"""PokerStars preflop context: distinguish passed players from players behind Hero."""

from solvia.spot import _preflop_order_context


def _table(hero_seat):
    return {
        "source": "pokerstars_cocos",
        "hero_folded": False,
        "buttons": [
            {"action_id": "0", "visible": True, "enabled": True},
            {"action_id": "3", "visible": True, "enabled": True},
            {"action_id": "4", "visible": True, "enabled": True},
        ],
    }


def _positions():
    return {"2": "BTN", "4": "SB", "5": "BB", "7": "UTG", "9": "HJ", "10": "CO"}


def test_utg_open_facing_hero_in_bb_does_not_count_passed_seats_as_still_to_act():
    positions = _positions()
    context = _preflop_order_context(
        _table("5"), positions, "5",
        {"2": 0.0, "4": 0.5, "5": 1.0, "7": 2.5, "9": 0.0, "10": 0.0},
        {seat: 100.0 for seat in positions},
        [{"street": "preflop", "action": "raise", "total_to_bb": 2.5, "seat": "7"}],
        set(),
    )

    assert {positions[seat] for seat in context["inferred_folded_seats"]} == {"HJ", "CO", "BTN", "SB"}
    assert context["remaining_to_act_seats"] == []


def test_utg_open_facing_hero_in_hj_keeps_later_positions_to_act():
    positions = _positions()
    context = _preflop_order_context(
        _table("9"), positions, "9",
        {"2": 0.0, "4": 0.0, "5": 0.0, "7": 2.5, "9": 0.0, "10": 0.0},
        {seat: 100.0 for seat in positions},
        [{"street": "preflop", "action": "raise", "total_to_bb": 2.5, "seat": "7"}],
        set(),
    )

    assert context["inferred_folded_seats"] == []
    assert [positions[seat] for seat in context["remaining_to_act_seats"]] == ["CO", "BTN", "SB", "BB"]


def test_btn_open_facing_hero_in_sb_does_not_wrap_folded_seats_after_bb():
    positions = _positions()
    context = _preflop_order_context(
        _table("4"), positions, "4",
        {"2": 2.2, "4": 0.5, "5": 1.0, "7": 0.0, "9": 0.0, "10": 0.0},
        {"2": 62.6, "4": 61.9, "5": 135.7, "7": 89.3, "9": 29.1, "10": 26.5},
        [{"street": "preflop", "action": "raise", "total_to_bb": 2.2, "seat": "2"}],
        set(),
    )

    assert {positions[seat] for seat in context["inferred_folded_seats"]} == {"UTG", "HJ", "CO"}
    assert [positions[seat] for seat in context["remaining_to_act_seats"]] == ["BB"]


def test_limper_before_late_open_is_kept_to_respond_after_blinds():
    positions = _positions()
    context = _preflop_order_context(
        _table("4"), positions, "4",
        {"2": 0.0, "4": 0.5, "5": 1.0, "7": 1.0, "9": 0.0, "10": 2.5},
        {seat: 100.0 for seat in positions},
        [
            {"street": "preflop", "action": "call", "total_to_bb": 1.0, "seat": "7"},
            {"street": "preflop", "action": "raise", "total_to_bb": 2.5, "seat": "10"},
        ],
        set(),
    )

    assert {positions[seat] for seat in context["inferred_folded_seats"]} == {"HJ", "BTN"}
    assert [positions[seat] for seat in context["remaining_to_act_seats"]] == ["BB", "UTG"]


def test_btn_open_sb_99_spot_excludes_previously_folded_seats_and_short_stacks():
    import copy
    from support import synthetic_table
    from solvia.spot import build_spot

    table = copy.deepcopy(synthetic_table())
    table.update({
        "source": "pokerstars_cocos",
        "table": "Phoenix €5 | €12,500 Gtd - Tournoi 4048686891 Table 57",
        "hand": "ps-test-99-sb",
        "hero_folded": False,
        "hero_cards": ["9C", "9D"],
        "boards": {"normal": [], "upper": None, "lower": None},
        "pots": [{"amount": "4.5 BB", "complete_amount": "4.5 BB"}],
        "action_history_confirmed": False,
        "confidence": {"hand": "unknown", "hero_cards": "confirmed",
                        "positions": "inferred", "actions": "inferred", "board": "confirmed"},
        "action_history": [{
            "seat": "4", "street": "preflop", "action": "RAISE", "total_bb": 2.2,
            "confidence": {"action": "inferred", "amount": "confirmed"},
        }],
        "actions": [],
        "positions": {"1": "UTG", "2": "HJ", "3": "CO", "4": "BTN", "5": "SB", "6": "BB"},
        "stars_facing": {"call_more": 1.7, "raise_to": 4.5, "can_check": False,
                          "facing": 1.7, "hero_seat": "5", "consistent": True},
    })
    stacks = {"1": "89.3 BB", "2": "29.1 BB", "3": "26.5 BB",
              "4": "62.6 BB", "5": "61.9 BB", "6": "135.7 BB"}
    for seat in table["seats"].values():
        seat["hero"] = str(seat["seat"]) == "5"
    for avatar, player in table["players"].items():
        seat_id = next(seat["seat"] for seat in table["seats"].values()
                       if seat["avatar"] == avatar)
        player.update(stack=stacks[seat_id], folded=None, sit_out=None)
    for seat, bet in table["seat_bets"].items():
        bet.update(active=False, amount_bb=0.0)
    for seat, amount in {"4": 2.2, "5": 0.5, "6": 1.0}.items():
        table["seat_bets"][seat] = {"active": True, "amount_bb": amount}

    spot = build_spot(table)

    assert spot["hero"]["cards"] == ["9C", "9D"]
    assert {op["position"] for op in spot["active_opponents"]} == {"BTN", "BB"}
    assert {item["position"] for item in spot["preflop_action_context"]["inferred_folded"]} == {
        "UTG", "HJ", "CO",
    }
    assert [item["position"] for item in spot["preflop_action_context"]["remaining_to_act"]] == ["BB"]
    assert min(op["stack_bb"] for op in spot["active_opponents"]) == 62.6


def test_prompt_labels_inferred_folds_and_does_not_claim_players_remain_behind_bb():
    from solvia.advisor import _table_lines

    lines = _table_lines({
        "street": "preflop",
        "hero": {"position": "BB", "cards": ["KH", "QS"], "stack_bb": 106.5,
                 "committed_bb": 1.0, "name": "Hero"},
        "opponents": [{"name": "Cpasdrole", "position": "UTG", "stack_bb": 114.5,
                       "committed_bb": 2.5, "folded": False, "status": "actif_ou_inconnu"}],
        "pot_bb": 4.0,
        "board": [],
        "actions": [{"street": "preflop", "position": "UTG", "action": "raise", "total_to_bb": 2.5}],
        "preflop_action_context": {
            "hero_position": "BB",
            "remaining_to_act": [],
            "inferred_folded": [
                {"position": "HJ", "name": "CepiVV"},
                {"position": "CO", "name": "davinci1962"},
                {"position": "BTN", "name": "yardley146"},
                {"position": "SB", "name": "just2outs"},
            ],
        },
        "reader_warnings": [],
        "buttons": [],
    })

    assert any("personne ne reste à parler après Hero" in line for line in lines)
    assert any("non confirmés par un drapeau Cocos" in line for line in lines)
    assert not any("peuvent encore parler" in line for line in lines)
