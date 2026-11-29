import copy

from solvia.advisor import short_prompt
from solvia.spot import Abstain, build_spot
from support import synthetic_table
from test_live_contract import open_then_button


def _fold_one_opponent(table):
    seats = {s["avatar"]: str(s["seat"]) for s in table["seats"].values() if isinstance(s, dict)}
    for avatar, player in table["players"].items():
        seat = seats.get(avatar)
        record = next(s for s in table["seats"].values() if s.get("avatar") == avatar)
        if player.get("name") and not record.get("hero") and seat in table["positions"]:
            player["folded"] = True
            return player["name"], table["positions"][seat]
    raise AssertionError("aucun adversaire")


def test_scene_folded_flag_removes_player_from_spot_and_prompt():
    table = copy.deepcopy(open_then_button())
    base = build_spot(table)
    candidates = [o for o in base["opponents"] if not o["folded"]]
    if len(candidates) < 2:
        return
    name, position = _fold_one_opponent(table)
    spot = build_spot(table)
    folded = [o for o in spot["opponents"] if o["name"] == name]
    assert folded and folded[0]["folded"] is True
    assert name not in [o["name"] for o in spot["active_opponents"]]
    assert name not in short_prompt(spot, [])


def test_missing_board_is_a_wait_not_an_incoherence():
    table = copy.deepcopy(open_then_button())
    table["boards"]["normal"] = None
    try:
        build_spot(table)
    except Abstain as exc:
        assert str(exc) == "board incomplet"
    else:
        raise AssertionError("abstention attendue")


def test_stars_hidden_stack_after_a_raise_remains_an_active_opponent():
    table = copy.deepcopy(synthetic_table())
    table.update({
        "source": "pokerstars_cocos",
        "table": "Phoenix €5 | €12,500 Gtd - Tournoi 4048686891 Table 57",
        "hand": "ps-Phoenix-31",
        "hero_folded": False,
        "hero_cards": ["AC", "KS"],
        "confidence": {"hand": "unknown", "hero_cards": "confirmed",
                        "positions": "inferred", "actions": "inferred"},
        "action_history_confirmed": False,
        "action_history": [{"seat": "1", "street": "preflop", "action": "RAISE",
                            "total_bb": "12.4 BB",
                            "confidence": {"action": "inferred", "amount": "confirmed"}}],
        "actions": [],
        "positions": {"1": "UTG", "2": "HJ", "3": "CO", "4": "BTN", "5": "SB", "6": "BB"},
        "pots": [{"amount": "14.6 BB", "complete_amount": "14.6 BB"}],
        "stars_facing": {"call_more": 12.4, "raise_to": 23.8, "can_check": False,
                          "hero_seat": "2", "consistent": True},
        "buttons": [
            {"action_id": "0", "text": "Passer", "visible": True, "enabled": True},
            {"action_id": "3", "text": "Suivre 12,4 BB", "visible": True, "enabled": True},
            {"action_id": "4", "text": "Relancer à 23,8 BB", "visible": True, "enabled": True},
        ],
    })
    names = ["elperlika299", "Marco130862", "paused", "javipork", "Diogonasc707", "le saint23"]
    stacks = [None, "41.5 BB", None, "116.7 BB", "15.9 BB", "10.3 BB"]
    for index, (name, stack) in enumerate(zip(names, stacks)):
        seat_id = str(index + 1)
        seat = table["seats"][f"seat-{index}"]
        seat.update(seat=seat_id, hero=seat_id == "2")
        player = table["players"][f"avatar-{index}"]
        player.update(name=name, stack=stack, folded=False, sit_out=None)
        amount = {"1": "12.4 BB", "5": "0.5 BB", "6": "1 BB"}.get(seat_id, "0 BB")
        table["seat_bets"][seat_id] = {"active": amount != "0 BB", "amount_bb": amount}

    spot = build_spot(table)
    shover = next(item for item in spot["opponents"] if item["name"] == "elperlika299")
    paused = next(item for item in spot["opponents"] if item["name"] == "paused")

    assert shover["status"] == "tapis_masqué_après_action"
    assert shover["stack_bb"] is None and shover["committed_bb"] == 12.4
    assert shover in spot["active_opponents"]
    assert paused["status"] == "pause_stack_masqué"
    assert paused not in spot["active_opponents"]
    assert spot["hero"]["cards"] == ["AC", "KS"]
    assert spot["hero"]["position"] == "HJ"
    assert spot["limits"]["to_call_bb"] == 12.4
    prompt = short_prompt(spot, [])
    assert "elperlika299 reste participant" in prompt
    assert "tapis masqué (résiduel inconnu), mise engagée 12.40 BB" in prompt
    assert "Profondeur parmi les tapis lisibles" in prompt
    assert "effectif individuel inconnu" in prompt
    assert "paused en pause" in prompt


def test_contract_uses_the_sheet_and_raises_for_value():
    from pathlib import Path
    from solvia.game_format import skill_instruction
    line = skill_instruction({"game_format": "cash"})
    assert "fiche Calculs" in line
    assert "Ne le recalcule pas" in line
    assert "calcule toi-même" not in line
    assert "CHAQUE street" in line
    assert "value seulement si moins bien paie réellement" in line
    assert "n'impose pas seule un tapis" in line
    text = (Path(__file__).resolve().parents[1] / "solvia" / "skills" / "nlhe-cashgame-6max"
            / "references" / "contrat.md").read_text(encoding="utf-8")
    assert "fiche Calculs" in text and "SPR ≤ 2" in text
    assert "Calcule-le toi-même" not in text


def _stars_77_on_553(pot="8.5 BB"):
    from support import synthetic_table

    table = copy.deepcopy(synthetic_table())
    table.update({
        "source": "pokerstars_cocos",
        "table": "Academia VII - Hold'em No Limit 0,05 €/0,10 €",
        "hand": "ps-Academia VII-24",
        "hero_folded": False,
        "hero_cards": ["7S", "7H"],
        "boards": {"normal": ["5S", "5D", "3C"], "upper": None, "lower": None},
        "pots": [{"amount": pot, "complete_amount": pot}],
        "action_history_confirmed": False,
        "confidence": {"hand": "unknown", "hero_cards": "confirmed",
                        "positions": "inferred", "actions": "inferred", "board": "confirmed"},
        "action_history": [{"seat": "4", "street": "preflop", "action": "RAISE",
                            "total_bb": "3 BB",
                            "confidence": {"action": "inferred", "amount": "confirmed"}}],
        "actions": [
            {"seat": "5", "street": "flop", "action": "CHECK",
             "confidence": {"action": "inferred"}},
            {"seat": "4", "street": "flop", "action": "BET", "total_bb": "2 BB",
             "confidence": {"action": "inferred", "amount": "confirmed"}},
            {"seat": "6", "street": "flop", "action": "CHECK",
             "confidence": {"action": "inferred"}},
            {"seat": "2", "street": "flop", "action": "CHECK",
             "confidence": {"action": "inferred"}},
            {"seat": "3", "street": "flop", "action": "CHECK",
             "confidence": {"action": "inferred"}},
        ],
        "buttons": [
            {"action_id": "0", "text": "Passer", "visible": True, "enabled": True},
            {"action_id": "3", "text": "Suivre 2 BB", "visible": True, "enabled": True},
            {"action_id": "23", "text": "Relancer à 4 BB", "visible": True, "enabled": True},
        ],
        "stars_facing": {"call_more": 2.0, "facing": 2.0, "can_check": False,
                          "hero_seat": "6", "consistent": True},
    })
    for seat in table["seats"].values():
        seat["hero"] = str(seat["seat"]) == "6"
    for bet in table["seat_bets"].values():
        bet.update(active=False, amount_bb="0 BB")
    table["seat_bets"]["4"] = {"active": True, "amount_bb": "2 BB"}
    return table


def test_stars_exact_preflop_pot_removes_uncontributed_seats_from_77_flop_range():
    from solvia.range_estimate import describe_ranges, range_estimate_line

    spot = build_spot(_stars_77_on_553())

    assert {op["position"] for op in spot["active_opponents"]} == {"BTN"}
    assert set(spot["inferred_postflop_folded"]) == {"CO", "HJ", "SB", "UTG"}
    rows = describe_ranges(spot, [])
    assert {row["position"] for row in rows if row["label"] != "HÉROS BB"} == {"BTN"}
    assert "Ligne : suivi" in range_estimate_line(spot, [])


def test_stars_postflop_pot_with_unexplained_caller_does_not_infer_folds():
    spot = build_spot(_stars_77_on_553("11.5 BB"))

    assert spot["inferred_postflop_folded"] == []
    assert len(spot["active_opponents"]) == 5
