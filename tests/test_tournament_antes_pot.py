"""Le pot préflop d'un tournoi PMU inclut les antes, pas seulement SB+BB."""
import json
from pathlib import Path

import pytest

from solvia.spot import Abstain, build_spot
from support import synthetic_table

LIVE_TITLE = (
    "PPC#198 2000€ - Double KO 1215482140 | NL Hold'em | Niveau 1 | 250/500 | Ante 50     v.26.7.1.25"
)
LIVE_DUMP = Path(r"C:\Users\rigai\AppData\Local\Temp\s1109tour_last_decision.json")


def _markup(value):
    return f"{value}<span>&nbsp;</span>{{ref:table_amounts_in_bigblind_txt}}"


def _ante_table():
    """Même structure que la main 9160023629 : pot 2,10 BB = blinds + 6 antes de 0,10."""
    table = synthetic_table()
    table["hand"] = "9160023629"
    table["table"] = LIVE_TITLE
    table["tournament_info"] = {
        "structure": "mtt",
        "speed": "unknown",
        "payout": "classic",
        "bounty": "ko",
        "title": LIVE_TITLE,
        "ante": 50,
        "ante_unit": None,
        "level": 1,
    }
    table["pots"] = [{
        "amount": _markup("2,10"),
        "complete_amount": "1<span>&nbsp;</span>050",
        "show_bb": True,
    }]
    for seat, position in table["positions"].items():
        if position == "SB":
            table["seat_bets"][seat] = {"active": True, "amount_bb": _markup("0,50")}
        elif position == "BB":
            table["seat_bets"][seat] = {"active": True, "amount_bb": _markup("1")}
        else:
            table["seat_bets"][seat] = {"active": False, "amount_bb": _markup("0,10")}
    return table


def test_preflop_pot_with_antes_is_accepted():
    spot = build_spot(_ante_table())
    assert spot["street"] == "preflop"
    assert spot["pot_bb"] == pytest.approx(2.1)
    assert spot["to_call_bb"] == pytest.approx(1.0)
    assert spot["hero"]["committed_bb"] == pytest.approx(0.0)


def test_preflop_antes_are_explained_by_visible_chips_without_title():
    table = _ante_table()
    table["tournament_info"] = {"ante": None, "ante_unit": None, "title": ""}
    table["table"] = "Table inconnue"
    spot = build_spot(table)
    assert spot["pot_bb"] == pytest.approx(2.1)
    assert spot["to_call_bb"] == pytest.approx(1.0)


def test_preflop_antes_are_explained_by_title_when_chips_already_scooped():
    table = _ante_table()
    for seat, position in table["positions"].items():
        if position in {"SB", "BB"}:
            continue
        table["seat_bets"][seat] = {"active": False, "amount_bb": _markup("0")}
    spot = build_spot(table)
    assert spot["pot_bb"] == pytest.approx(2.1)


def test_cash_preflop_matching_blinds_still_accepted():
    spot = build_spot(synthetic_table())
    assert spot["pot_bb"] == pytest.approx(1.5)


def test_stars_keeps_the_labeled_pot_when_it_covers_the_seat_bets():
    table = synthetic_table()
    table["source"] = "pokerstars_cocos"
    table["confidence"]["board"] = "confirmed"
    table["pots"] = [{"amount": "7.5 BB"}]
    table["stars_facing"] = {"consistent": True, "call_more": 1.0, "can_check": False}
    table["action_history"] = [{
        "street": "preflop", "seat": "6", "action": "RAISE", "total_bb": 1.0,
        "confidence": {"action": "confirmed", "amount": "confirmed"},
    }]
    spot = build_spot(table)
    assert spot["pot_bb"] == pytest.approx(7.5)


def test_cash_preflop_pot_mismatch_still_rejected():
    table = synthetic_table()
    table["pots"] = [{"amount": "3 BB"}]
    with pytest.raises(Abstain, match="pot incohérent avec les mises"):
        build_spot(table)


def test_live_double_ko_decision_no_longer_abstains_on_antes():
    if not LIVE_DUMP.is_file():
        pytest.skip("dump de la décision live absent")
    state = json.loads(LIVE_DUMP.read_text(encoding="utf-8"))["state"]
    spot = build_spot(state)
    assert spot["street"] == "preflop"
    assert spot["pot_bb"] == pytest.approx(2.1)
    assert spot["to_call_bb"] == pytest.approx(1.0)
