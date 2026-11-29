"""La range postflop est calculée par Conselor. Le modèle lit la ligne."""
import json
import re
import pytest

from solvia.advisor import CursorQuotaAdvisor, parse_decision, short_prompt
from solvia.range_estimate import describe_ranges, range_estimate_line
from solvia.solver_preflop import lookup
from solvia.sticker import format_sticker


def _spot(street, actions):
    boards = {
        "preflop": [],
        "flop": ["2C", "7D", "9H"],
        "turn": ["2C", "7D", "9H", "KS"],
        "river": ["2C", "7D", "9H", "KS", "3D"],
    }
    return {
        "street": street,
        "hand": "test",
        "game_format": "cash",
        "hero": {
            "position": "BB", "name": "hero", "cards": ["AS", "KD"],
            "stack_bb": 100.0, "committed_bb": 0.0,
        },
        "opponents": [{
            "position": "BTN", "name": "vilain", "stack_bb": 100.0,
            "committed_bb": 0.0, "folded": False,
        }],
        "pot_bb": 5.0,
        "board": boards[street],
        "actions": actions,
        "limits": {
            "to_call_bb": 0, "can_check": True, "can_fold": True, "can_call": False,
            "can_bet": True, "can_raise": False, "max_total_bb": 100,
            "min_bet_to_bb": 1.0, "min_raise_to_bb": 2.0,
        },
    }


def _actions():
    return [
        {"street": "preflop", "position": "BTN", "action": "raise", "total_to_bb": 2.5},
        {"street": "preflop", "position": "BB", "action": "call", "total_to_bb": 2.5},
        {"street": "flop", "position": "BB", "action": "check"},
        {"street": "flop", "position": "BTN", "action": "bet", "total_to_bb": 3.0},
    ]


def _four_spade_turn_raise_and_cold_call():
    return {
        "street": "turn",
        "game_format": "cash",
        "hero": {
            "position": "BB", "name": "hero", "cards": ["JC", "8H"],
            "stack_bb": 110.5, "committed_bb": 4.0,
        },
        "opponents": [
            {"position": "SB", "name": "villain-1", "stack_bb": 75.5,
             "committed_bb": 11.0, "folded": False},
            {"position": "CO", "name": "villain-2", "stack_bb": 172.0,
             "committed_bb": 11.0, "folded": False},
        ],
        "pot_bb": 32.0,
        "to_call_bb": 7.0,
        "board": ["JS", "7S", "5S", "4S"],
        "actions": [
            {"street": "preflop", "position": "HJ", "action": "fold", "total_to_bb": 0.0},
            {"street": "preflop", "position": "CO", "action": "call", "total_to_bb": 1.0},
            {"street": "preflop", "position": "BTN", "action": "fold", "total_to_bb": 0.0},
            {"street": "preflop", "position": "SB", "action": "call", "total_to_bb": 1.0},
            {"street": "preflop", "position": "BB", "action": "check", "total_to_bb": 1.0},
            {"street": "flop", "position": "SB", "action": "check"},
            {"street": "flop", "position": "BB", "action": "check"},
            {"street": "flop", "position": "CO", "action": "bet", "total_to_bb": 1.0},
            {"street": "flop", "position": "SB", "action": "call", "total_to_bb": 1.0},
            {"street": "flop", "position": "BB", "action": "call", "total_to_bb": 1.0},
            {"street": "turn", "position": "SB", "action": "check"},
            {"street": "turn", "position": "BB", "action": "bet", "total_to_bb": 4.0},
            {"street": "turn", "position": "CO", "action": "raise", "total_to_bb": 11.0},
            {"street": "turn", "position": "SB", "action": "call", "total_to_bb": 11.0},
        ],
        "limits": {
            "to_call_bb": 7.0, "can_fold": True, "can_call": True,
            "can_check": False, "can_bet": False, "can_raise": False,
        },
    }


def _villain(rows):
    return next(row for row in rows if row["position"] == "BTN")


def test_a_reason_that_copies_the_estimate_is_accepted_and_an_invented_range_is_not():
    spot = _spot("flop", _actions())
    line = range_estimate_line(spot, [])
    width = re.search(r"largeur (\d+\.\d+)", line).group(1)
    planned = re.search(
        r"Ligne\s*:\s*(check|fold|suivi|mise|relance)(?:\s+(\d+(?:[.,]\d+)?)\s*BB)?",
        line, re.IGNORECASE,
    )
    action = {"check": "check", "fold": "fold", "suivi": "call", "mise": "bet", "relance": "raise"}[
        planned.group(1).lower()
    ]
    size = float(planned.group(2)) if planned.group(2) else None
    ok, error = parse_decision(
        json.dumps({"action": action, "size_bb": size, "reason": f"Estimation largeur {width} : {action}."}),
        spot["limits"], line,
    )
    assert error is None and ok["decision"]["action"] == action
    rejected, reason = parse_decision(
        json.dumps({
            "action": "check", "size_bb": None,
            "reason": f"Estimation largeur {width}, range de nuts.",
        }),
        spot["limits"], line,
    )
    assert rejected is None
    assert reason == "range absente de la ligne Estimation"
    ignored, why = parse_decision(
        '{"action":"check","size_bb":null,"reason":"check, main moyenne."}',
        spot["limits"], line,
    )
    assert ignored is None and why == "raison qui ignore la ligne Estimation"


def test_four_spade_turn_reclassifies_completed_draws_before_call_equity():
    spot = _four_spade_turn_raise_and_cold_call()

    flop = dict(spot, street="flop", board=spot["board"][:3],
                actions=[action for action in spot["actions"] if action["street"] != "turn"])
    flop_ranges = {row["position"]: row for row in describe_ranges(flop, [])}

    line = range_estimate_line(spot, [])
    equity = int(re.search(r"équité (\d+) %", line).group(1))
    ranges = describe_ranges(spot, [])
    villains = {row["position"]: row for row in ranges if row["position"] in ("SB", "CO")}

    assert equity < 17.9  # seuil de call: 7 / (32 + 7)
    assert "Ligne : fold" in line
    assert villains["SB"]["percents"][2] < flop_ranges["SB"]["percents"][2]
    assert villains["SB"]["percents"][4] > flop_ranges["SB"]["percents"][4]
    assert all(sum(row["weights"]) == pytest.approx(1.0) for row in villains.values())
    assert "Bayes par combo" in line
    assert "non calibrées" in line


def test_a_second_invented_range_hides_the_advice():
    spot = _spot("flop", _actions())
    calls = {"n": 0}

    def runner(prompt, model=None, timeout=None):
        calls["n"] += 1
        return '{"action":"check","size_bb":null,"reason":"range de nuts, largeur 1.00"}'

    advice = CursorQuotaAdvisor(runner=runner, timeout=5, spare=False).advise(spot, [])
    assert calls["n"] == 2
    assert advice["decision"] is None
    assert advice["reason"].startswith("pas de conseil")
    assert format_sticker(advice) == "PAS DE CONSEIL"


def test_a_dry_board_and_a_drawy_board_do_not_share_the_same_range():
    actions = _actions()[:2]
    dry = _spot("flop", actions)
    dry["board"] = ["Kc", "7d", "2h"]
    draw = _spot("flop", actions)
    draw["board"] = ["Jh", "Th", "9h"]
    paired = _spot("flop", actions)
    paired["board"] = ["Ks", "7d", "7c"]
    dry_row = _villain(describe_ranges(dry, []))
    draw_row = _villain(describe_ranges(draw, []))
    paired_row = _villain(describe_ranges(paired, []))
    assert dry_row["percents"][2] < draw_row["percents"][2]
    assert dry_row["percents"][0] > draw_row["percents"][0]
    assert paired_row["percents"][2] < draw_row["percents"][2]
    assert dry_row["weights"] != draw_row["weights"]
    dry_line = range_estimate_line(dry, [])
    draw_line = range_estimate_line(draw, [])
    assert "texture sec" in dry_line
    assert "texture monotone tirage" in draw_line
    assert "texture pairé" in range_estimate_line(paired, [])
    assert "prior heuristique, non calibré" in dry_line
    assert "prior heuristique, non calibré" in draw_line
    played = _actions()
    dry_bet = _spot("flop", played)
    dry_bet["board"] = ["Kc", "7d", "2h"]
    draw_bet = _spot("flop", played)
    draw_bet["board"] = ["Jh", "Th", "9h"]
    assert _villain(describe_ranges(draw_bet, []))["percents"][2] > _villain(describe_ranges(dry_bet, []))["percents"][2]


def _played(board, cards, actions, limits=None, hero="BB", villain="BTN"):
    spot = _spot("flop", actions)
    spot["board"] = board
    spot["hero"]["cards"] = cards
    spot["hero"]["position"] = hero
    spot["opponents"] = [{
        "position": villain, "name": "vilain", "stack_bb": 100.0,
        "committed_bb": 0.0, "folded": False,
    }]
    if limits:
        spot["limits"] = limits
        spot["to_call_bb"] = limits.get("to_call_bb") or 0
    return spot


def test_the_same_hand_has_a_different_equity_on_ace_high_and_on_low():
    actions = _actions()[:2]
    cards = ["Kd", "Qc"]
    ace = range_estimate_line(_played(["As", "7d", "2c"], cards, actions), [])
    low = range_estimate_line(_played(["8s", "5d", "2c"], cards, actions), [])
    ace_eq = int(re.search(r"équité (\d+)", ace).group(1))
    low_eq = int(re.search(r"équité (\d+)", low).group(1))
    assert low_eq >= ace_eq + 15
    assert "Ligne :" in ace and "Ligne :" in low
    width = re.search(r"largeur (\d+\.\d+)", ace).group(1)
    rejected, why = parse_decision(
        json.dumps({
            "action": "check", "size_bb": None,
            "reason": f"Estimation largeur {width}, équité 99 %.",
        }),
        _played(["As", "7d", "2c"], cards, actions)["limits"], ace,
    )
    assert rejected is None and why == "équité différente de la ligne Estimation"


def test_ace_high_and_low_boards_change_the_opener_and_the_caller():
    actions = _actions()[:2]
    ace = _played(["As", "7d", "2c"], ["Kd", "Qc"], actions)
    low = _played(["8s", "5d", "2c"], ["Kd", "Qc"], actions)
    ace_rows = {row["position"]: row for row in describe_ranges(ace, [])}
    low_rows = {row["position"]: row for row in describe_ranges(low, [])}
    assert ace_rows["BTN"]["percents"][4] >= low_rows["BTN"]["percents"][4] + 8
    assert ace_rows["BB"]["percents"][0] >= low_rows["BB"]["percents"][0] + 8
    ace_line = range_estimate_line(ace, [])
    low_line = range_estimate_line(low, [])
    assert "hauteur as" in ace_line and "overcards 1" in ace_line
    assert "hauteur moyenne" in low_line and "overcards 0" in low_line
    assert "déconnecté" in ace_line and "arc-en-ciel" in ace_line
    two_tone = _played(["Jh", "Th", "9d"], ["7c", "2d"], actions, hero="BTN", villain="BB")
    monotone = _played(["Jh", "Th", "9h"], ["7c", "2d"], actions, hero="BTN", villain="BB")
    tone_draw = next(row["percents"][2] for row in describe_ranges(two_tone, []) if row["position"] == "BTN")
    mono_draw = next(row["percents"][2] for row in describe_ranges(monotone, []) if row["position"] == "BTN")
    assert mono_draw >= tone_draw + 8
    assert "bicolore" in range_estimate_line(two_tone, [])
    assert "monotone" in range_estimate_line(monotone, [])


def test_a_documented_nit_changes_the_range_and_the_line_an_unknown_does_not():
    actions = _actions()[:2] + [
        {"street": "flop", "position": "BTN", "action": "bet", "total_to_bb": 4.0},
    ]
    limits = {
        "to_call_bb": 4, "can_check": False, "can_fold": True, "can_call": True,
        "can_bet": False, "can_raise": True, "min_raise_to_bb": 4, "max_total_bb": 100,
    }
    board = ["9h", "6d", "2c"]
    cards = ["6c", "5d"]
    unknown = _played(board, cards, actions, limits)
    nit = _played(board, cards, actions, limits)
    small = _played(board, cards, actions, limits)
    nit_stats = [{"name": "vilain", "position": "BTN", "lines": ["flop_cbet 8/20 (BTN)"], "note": "nit"}]
    small_stats = [{"name": "vilain", "position": "BTN", "lines": ["flop_cbet 2/4 (BTN)"], "note": "nit"}]
    unknown_row = _villain(describe_ranges(unknown, []))
    nit_row = _villain(describe_ranges(nit, nit_stats))
    small_row = _villain(describe_ranges(small, small_stats))
    assert unknown_row["percents"][0] >= nit_row["percents"][0] + 8
    unknown_eq = int(re.search(r"équité (\d+)", range_estimate_line(unknown, [])).group(1))
    nit_eq = int(re.search(r"équité (\d+)", range_estimate_line(nit, nit_stats)).group(1))
    assert unknown_eq >= nit_eq + 10
    assert nit_row["percents"][4] > unknown_row["percents"][4]
    assert small_row["weights"] == unknown_row["weights"]
    unknown_line = range_estimate_line(unknown, [])
    nit_line = range_estimate_line(nit, nit_stats)
    small_line = range_estimate_line(small, small_stats)
    assert "prior heuristique, non calibré" in unknown_line
    assert "et note" in nit_line
    assert "Ligne : suivi" in unknown_line
    assert "Ligne : fold" in nit_line
    assert "Ligne : suivi" in small_line
    width = re.search(r"largeur (\d+\.\d+)", unknown_line).group(1)
    accepted, error = parse_decision(
        json.dumps({"action": "call", "size_bb": None, "reason": f"Estimation largeur {width} : je paye."}),
        unknown["limits"], unknown_line,
    )
    assert error is None and accepted["decision"]["action"] == "call"
    rejected, why = parse_decision(
        json.dumps({"action": "fold", "size_bb": None, "reason": f"Estimation largeur {width} : je couche."}),
        unknown["limits"], unknown_line,
    )
    assert rejected is None and why == "action hors de la ligne Estimation"


def test_the_flop_prompt_sees_a_check_before_the_street_changes():
    from cocos_action_ledger import StreetActionLedger

    ledger = StreetActionLedger()
    positions = {"10": "SB", "5": "BB", "9": "BTN"}
    pre = {
        "source": "pokerstars_cocos", "table": "Endeavour VII", "hand": "ps-Endeavour VII-356-361",
        "boards": {"normal": []},
        "seat_bets": {"10": {"amount_bb": 0.5}, "5": {"amount_bb": 1.0}, "9": {"amount_bb": 2.5}},
        "positions": positions,
        "seats": {"a": {"seat": 5, "hero": True}, "b": {"seat": 10, "hero": False}, "c": {"seat": 9, "hero": False}},
        "stars_facing": {"can_check": False, "call_more": 1.5, "hero_seat": "5"},
    }
    ledger.observe(pre)
    flop = {
        "source": "pokerstars_cocos", "table": "Endeavour VII", "hand": "ps-Endeavour VII-356-361",
        "boards": {"normal": ["2C", "9H", "4C"]},
        "seat_bets": {"10": {"amount_bb": 0.0}, "5": {"amount_bb": 0.0}, "9": {"amount_bb": 0.0}},
        "positions": positions,
        "seats": pre["seats"],
        "stars_facing": {"can_check": True, "call_more": 0.0, "hero_seat": "5"},
    }
    ledger.observe(flop)
    assert len(flop["boards"]["normal"]) == 3
    actions = [{
        "street": row["street"],
        "position": positions[str(row["seat"])],
        "action": row["action"].lower(),
        "total_to_bb": float(row.get("total_bb") or 0),
    } for row in list(flop.get("action_history") or []) + list(flop.get("actions") or [])]
    spot = _spot("flop", actions)
    spot["board"] = ["2C", "9H", "4C"]
    prompt = short_prompt(spot, [])
    history = next(line for line in prompt.splitlines() if line.startswith("Historique:"))
    assert "flop SB check" in history
    assert "turn " not in history
    assert spot["street"] == "flop" and len(spot["board"]) == 3


def test_preflop_has_no_estimated_range_and_postflop_solver_stays_off():
    assert range_estimate_line(_spot("preflop", _actions()), []) is None
    assert "Estimation :" not in short_prompt(_spot("preflop", _actions()), [])
    assert lookup({"street": "flop", "hero": {"position": "BB", "cards": ["AS", "KD"]}}) is None
    assert lookup({"street": "turn", "hero": {"position": "BB", "cards": ["AS", "KD"]}}) is None
    assert lookup({"street": "river", "hero": {"position": "BB", "cards": ["AS", "KD"]}}) is None


def test_each_postflop_action_narrows_the_mathematical_prior():
    arrival = _villain(describe_ranges(_spot("flop", _actions()[:2]), []))
    after = _villain(describe_ranges(_spot("flop", _actions()), []))
    line = short_prompt(_spot("flop", _actions()), [])
    assert after["width"] < arrival["width"]
    assert line.split("Estimation :", 1)[1]
    assert "heuristique (non solveur, Bayes par combo" in line
    assert "prior heuristique, non calibré" in line
    assert "ne les réinvente pas" in line


def test_stats_and_notes_move_the_range_only_when_the_sample_is_large_enough():
    acted = _spot("flop", _actions())
    base = _villain(describe_ranges(acted, []))
    small = [{"name": "vilain", "position": "BTN", "lines": ["flop_cbet 2/4 (BTN)"], "note": "nit"}]
    large = [{"name": "vilain", "position": "BTN", "lines": ["flop_cbet 20/25 (BTN)"]}]
    noted = [{"name": "vilain", "position": "BTN", "lines": ["flop_cbet 20/25 (BTN)"], "note": "nit"}]
    assert _villain(describe_ranges(acted, small))["weights"] == base["weights"]
    assert "prior heuristique, non calibré" in range_estimate_line(acted, small)
    wider = _villain(describe_ranges(acted, large))
    tighter = _villain(describe_ranges(acted, noted))
    assert wider["weights"][0] > base["weights"][0]
    assert tighter["weights"][0] < wider["weights"][0]
    assert "écart flop_cbet 20/25" in range_estimate_line(acted, large)
    assert "et note" in range_estimate_line(acted, noted)


@pytest.mark.parametrize(
    ("street", "board", "later_actions"),
    [
        ("flop", ["2C", "7D", "9H"], []),
        ("turn", ["2C", "7D", "9H", "KS"], [
            {"street": "turn", "position": "BB", "action": "check"},
            {"street": "turn", "position": "BTN", "action": "bet", "total_to_bb": 4.0},
        ]),
        ("river", ["2C", "7D", "9H", "KS", "3D"], [
            {"street": "turn", "position": "BB", "action": "check"},
            {"street": "turn", "position": "BTN", "action": "bet", "total_to_bb": 4.0},
            {"street": "turn", "position": "BB", "action": "call", "total_to_bb": 4.0},
            {"street": "river", "position": "BB", "action": "check"},
            {"street": "river", "position": "BTN", "action": "bet", "total_to_bb": 6.0},
        ]),
    ],
)
def test_each_postflop_street_puts_current_board_and_range_estimate_in_prompt(
    street, board, later_actions
):
    from solvia.advisor import show_cards

    actions = _actions() + later_actions
    spot = _spot(street, actions)
    spot["board"] = board
    line = range_estimate_line(spot, [])

    prompt = short_prompt(spot, [])

    assert line.startswith("Estimation : heuristique (non solveur,")
    assert "prior heuristique, non calibré" in line
    assert line in prompt
    assert show_cards(board) in prompt
