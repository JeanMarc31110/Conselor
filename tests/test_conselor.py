"""Contrat Conselor : la fiche est calculée, le skill est la stratégie, la room choisit la base."""
from solvia.advisor import short_prompt
from solvia.facts import decision_facts
from solvia.game_format import skill_instruction
from solvia.stars_hand_history import ensure_database, import_text, parse_hands
from solvia.stats import lookup_opponents, resolve_hud_db
from solvia.tournament_hud import resolve_jackpot_hud_db


_HAND = """PokerStars Hand #1:  Hold'em No Limit ($0.01/$0.02 USD) - 2026/01/01 12:00:00 ET
Table 'Test' 6-max Seat #1 is the button
Seat 1: Hero ($2 in chips)
Seat 2: Villain ($2 in chips)
Hero: posts small blind $0.01
Villain: posts big blind $0.02
*** HOLE CARDS ***
Hero: raises $0.04 to $0.06
Villain: calls $0.04
*** FLOP *** [As Kd 2c]
Hero: bets $0.06
Villain: folds
*** SUMMARY ***
"""


def test_aide_memoire_uses_the_sheet():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / "solvia" / "skills" / "nlhe-cashgame-6max"
            / "aide-memoire.md").read_text(encoding="utf-8")
    assert "fiche Calculs" in text
    assert "Ne les recalcule pas" in text
    assert "faire toi-même" not in text
    for name in ("nlhe-cashgame-6max", "nlhe-mtt", "nlhe-jackpot-sng"):
        skill = (Path(__file__).resolve().parents[1] / "solvia" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert "calculs faits par le modèle" not in skill
        assert "fiche Calculs" in skill


def test_skill_instruction_does_not_ask_the_model_to_compute_spr():
    line = skill_instruction({"game_format": "mtt", "format_source": "table"})
    assert "fiche Calculs" in line
    assert "La stratégie vient de ce skill" in line
    assert "Ne le recalcule pas" in line
    assert "calcule toi-même" not in line
    assert "Aucun de ces chiffres n'est fourni" not in line
    assert "SPR" in line


def test_fact_sheet_is_in_the_prompt():
    opponent = {"position": "BB", "name": "Vil", "stack_bb": 30.0,
                "committed_bb": 0.0, "folded": False}
    spot = {
        "hand": "h",
        "street": "flop",
        "game_format": "cash",
        "format_source": "table",
        "hero": {"position": "BTN", "cards": ["AS", "KD"], "stack_bb": 40.0, "committed_bb": 0.0},
        "opponents": [opponent],
        "active_opponents": [opponent],
        "board": ["QH", "7C", "2D"],
        "pot_bb": 10.0,
        "limits": {"to_call_bb": 2.0, "can_fold": True, "can_call": True, "can_check": False,
                   "can_bet": False, "can_raise": True, "min_raise_to_bb": 4.0, "max_total_bb": 30.0},
    }
    sheet = "\n".join(decision_facts(spot))
    assert "SPR 3.00" in sheet
    assert "effectif restant 30.00 BB" in sheet
    assert "Profondeur : 30.00 BB" in sheet
    prompt = short_prompt(spot, [])
    assert "Calculs :" in prompt
    assert "SPR 3.00" in prompt
    assert "nlhe-cashgame-6max" in prompt


def test_room_selects_the_database(monkeypatch):
    monkeypatch.delenv("SOLVIA_HUD_DB", raising=False)
    monkeypatch.delenv("SOLVIA_HUD_DB_JACKPOT", raising=False)
    monkeypatch.setenv("SOLVIA_SITE", "pokerstars")
    assert resolve_hud_db().as_posix().endswith("data/pokerstars/hud_cash.sqlite3")
    assert resolve_jackpot_hud_db().as_posix().endswith("data/pokerstars/hud_jackpot.sqlite3")
    monkeypatch.setenv("SOLVIA_SITE", "pmu")
    assert resolve_hud_db().as_posix().endswith("data/pmu/hud_cash.sqlite3")


def test_stars_history_stays_out_of_the_pmu_database(tmp_path):
    hands = parse_hands(_HAND)
    assert hands and hands[0]["kind"] == "cash"
    stars = tmp_path / "stars.sqlite3"
    pmu = tmp_path / "pmu.sqlite3"
    assert import_text(_HAND, {"cash": stars}) == 1
    opponents = [{"name": "Hero", "position": "BTN", "folded": False}]
    found = lookup_opponents(opponents, "preflop", stars)
    assert found[0]["hands"] == 1
    assert any(line.startswith("vpip 1/1") for line in found[0]["lines"])
    ensure_database(pmu)
    absent = lookup_opponents(opponents, "preflop", pmu)
    assert absent[0]["hands"] == 0
    with open(stars, "rb") as handle:
        assert b"Villain" in handle.read()
    assert not pmu.exists() or b"Hero" not in pmu.read_bytes()


def test_launcher_does_not_change_other_notification_icon_preferences():
    from pathlib import Path

    launcher = Path(__file__).resolve().parents[1] / "lancer_conselor.ps1"
    source = launcher.read_text(encoding="utf-8")
    assert "NotifyIconSettings" not in source
    assert "Set-ItemProperty" not in source
