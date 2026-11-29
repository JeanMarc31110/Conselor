import sqlite3
from pathlib import Path

from solvia.advisor import (
    _CASH_EXPLOIT, _EXPLOIT, _FreshHand, _TOURNAMENT_EXPLOIT,
    _UNKNOWN_FORMAT_EXPLOIT, _exploit_for, delta_prompt, prompt_for_turn,
    short_prompt, system_prompt,
)
from solvia.game_format import (
    detect_format, prompt_format, skill_instruction, tournament_context_from_gametype,
    tournament_context_from_title,
)
from solvia.hand_memory import HandMemory
from solvia.pmu_hand_history import parse_session_xml
from solvia import auto_observations as auto


def test_title_and_gametype_dimensions_need_explicit_labels():
    assert detect_format("PMU Cash NLH 0,10€/0,25€") == "cash"
    assert detect_format("PMU MTT Turbo PKO") == "mtt"
    assert detect_format("PMU Twister Hyper") == "jackpot"

    assert tournament_context_from_title("MTT regular classic") == {
        "structure": "mtt", "speed": "regular", "payout": "classic",
        "bounty": "unknown", "unknown": ["bounty"], "ambiguous": [],
    }
    assert tournament_context_from_title("MTT Turbo satellite PKO") == {
        "structure": "mtt", "speed": "turbo", "payout": "satellite",
        "bounty": "pko", "unknown": [], "ambiguous": [],
    }
    assert tournament_context_from_gametype("Jackpot Hyper KO") == {
        "structure": "jackpot", "speed": "hyper", "payout": "classic",
        "bounty": "ko", "unknown": [], "ambiguous": [],
    }
    assert tournament_context_from_gametype("MTT Hyper Mystery Bounty")["bounty"] == "mystery"
    ambiguous_bounty = tournament_context_from_title("MTT KO PKO")
    assert ambiguous_bounty["bounty"] == "bounty_unknown"
    assert "bounty:ko-pko" in ambiguous_bounty["ambiguous"]
    assert "bounty:none-conflict" in tournament_context_from_title("MTT no bounty PKO")["ambiguous"]
    assert "bounty:mystery-ko" in tournament_context_from_title("MTT Mystery KO")["ambiguous"]
    assert tournament_context_from_title("MTT Turbo regular")["speed"] == "unknown"
    assert "speed" in tournament_context_from_title("MTT Turbo regular")["ambiguous"]
    assert tournament_context_from_title("Cash MTT")["structure"] == "unknown"
    assert "structure" in tournament_context_from_title("Cash MTT")["ambiguous"]
    assert tournament_context_from_title("Table 12")["structure"] == "unknown"


def test_pmu_double_ko_window_title_is_mtt_not_cash():
    """Les titres PMU type PPC Double KO ne doivent pas basculer sur Hold'em = cash."""
    from solvia.game_format import resolve_format
    from solvia.stats import parse_limit

    title = (
        "PPC#198 2000€ - Double KO 1215481015 | NL Hold'em | "
        "Niveau 1 | 250/500 | Ante 50     v.26.7.1.25"
    )
    assert detect_format(title) == "mtt"
    assert resolve_format(title) == ("mtt", "table")
    context = tournament_context_from_title(title)
    assert context["structure"] == "mtt"
    assert context["bounty"] == "ko"
    assert context["speed"] == "unknown"
    assert detect_format(
        "Hervey Bay 854361805 | NL Hold'em | 0,10€/0,25€     v.26.7.1.25"
    ) == "cash"
    assert detect_format("STAR REWARDS") == "mtt"
    assert detect_format("STAR REWARDS | NL Hold'em | Niveau 1 | 10/20") == "mtt"
    assert parse_limit(title) is None
    assert parse_limit(
        "Hervey Bay 854361805 | NL Hold'em | 0,10€/0,25€     v.26.7.1.25"
    )["nl"] == 25


def test_exploit_base_is_selected_by_confirmed_prompt_family():
    cash = {"game_format": "cash", "format_source": "table", "table_title": "PMU Cash NLH"}
    mtt = {"game_format": "mtt", "format_source": "table", "table_title": "PMU MTT Turbo PKO"}
    jackpot = {"game_format": "jackpot", "format_source": "table", "table_title": "Twister Hyper"}
    unknown = {"game_format": "cash", "format_source": "defaut", "table_title": "Table 12"}
    assert _EXPLOIT == _CASH_EXPLOIT
    assert "NL10/25" in _exploit_for(cash)
    assert "NL10/25" not in _exploit_for(mtt)
    assert "vols de blindes" not in _exploit_for(mtt).lower()
    assert "Turbo" in _exploit_for(mtt) or "turbo/hyper" in _exploit_for(mtt)
    assert "PKO" in _exploit_for(mtt)
    assert "NL10/25" not in _exploit_for(jackpot)
    assert "NL10/25" not in _exploit_for(unknown)
    assert "contexte ICM inconnu" in _exploit_for(unknown)
    assert prompt_format("cash", "defaut", "Table 12") == "unknown"
    assert "format inconnu" in skill_instruction(unknown)
    assert "Base tournoi" in _TOURNAMENT_EXPLOIT and "Base format inconnu" in _UNKNOWN_FORMAT_EXPLOIT


def test_cash_tournament_and_unknown_prompts_use_matching_auto_rows():
    base = {
        "hand": "h1", "street": "flop",
        "hero": {"position": "BTN", "cards": ["AS", "KH"], "stack_bb": 80, "committed_bb": 0},
        "opponents": [], "active_opponents": [], "board": ["QS", "TC", "2S"],
        "pot_bb": 4, "actions": [], "limits": {},
    }
    rows = [{"name": "R", "auto_observations": [
        {"room": "pmu", "name": "R", "game_format": family,
         "observed_at": f"2026-11-0{i}T00:00:00+00:00", "gamecode": family,
         "rule_id": "rule", "text": f"fait {family}"}
        for i, family in enumerate(("cash", "mtt", "jackpot", "unknown"), 1)
    ]}]
    cases = [
        (dict(base, game_format="cash", format_source="table", table_title="Cash NLH"), "NL10/25", "fait cash"),
        (dict(base, game_format="mtt", format_source="table", table_title="MTT Turbo PKO"), "Base tournoi", "fait mtt"),
        (dict(base, game_format="jackpot", format_source="table", table_title="Twister"), "Base tournoi", "fait jackpot"),
        (dict(base, game_format="cash", format_source="defaut", table_title="Table 12"), "Base format inconnu", "fait unknown"),
    ]
    memory = HandMemory()
    for spot, expected_base, expected_observation in cases:
        prompts = [short_prompt(spot, rows), delta_prompt(spot, rows, memory),
                   system_prompt(spot),
                   prompt_for_turn(spot, rows, _FreshHand())]
        for index, prompt in enumerate(prompts):
            assert expected_base in prompt
            if index != 2:
                assert expected_observation in prompt
                for family in ("cash", "mtt", "jackpot", "unknown"):
                    if f"fait {family}" != expected_observation:
                        assert f"fait {family}" not in prompt
            if expected_base == "NL10/25":
                assert "Contexte format" not in prompt


def test_auto_schema_migration_keeps_manual_and_existing_auto_rows(tmp_path):
    database = tmp_path / "notes.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE player_notes(room TEXT NOT NULL, name TEXT COLLATE BINARY NOT NULL, note TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(room,name))")
        connection.execute("INSERT INTO player_notes VALUES ('pmu','Mïro','note manuelle','2026-11-01')")
        connection.execute("CREATE TABLE auto_observations(room TEXT NOT NULL, name TEXT COLLATE BINARY NOT NULL, gamecode TEXT NOT NULL, rule_id TEXT NOT NULL, text TEXT NOT NULL, observed_at TEXT NOT NULL, source_file TEXT NOT NULL, evidence_json TEXT NOT NULL, rule_version TEXT NOT NULL, PRIMARY KEY(room,name,gamecode,rule_id))")
        connection.execute("INSERT INTO auto_observations VALUES ('pmu','Mïro','g-old','rule','fait cash','2026-11-01','old.xml','{}','v1')")
    auto.ensure_auto_schema(database)
    auto.ensure_auto_schema(database)
    from solvia.player_notes import get_note
    # Note antérieure au format : conservée et marquée "tous".
    assert get_note("pmu", "Mïro", game_format="tous", db_path=database)["note"] == "note manuelle"
    row = auto.list_auto_observations("pmu", "Mïro", game_format="cash", db_path=database)[0]
    assert row["gamecode"] == "g-old" and row["game_format"] == "cash"
    with sqlite3.connect(database) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(auto_observations)")}
        assert {"game_format", "format_tags"} <= columns


def test_tournament_fixture_parser_and_observation_evidence():
    fixture = Path(__file__).parent / "fixtures" / "pmu_history" / "tournament.xml"
    games = parse_session_xml(fixture.read_bytes())
    assert len(games) == 1 and games[0]["complete"]
    game = games[0]
    assert game["gametype"] == "MTT Turbo PKO"
    assert game["game_format"] == "mtt"
    assert game["format_tags"]["speed"] == "turbo"
    assert game["format_tags"]["bounty"] == "pko"
    fact = next(item for item in auto.derive_observations(game)
                if item["rule_id"] == "preflop_3bet_fold_to_4bet")
    assert fact["game_format"] == "mtt"
    assert fact["evidence"]["starting_depth_bb"]["Pko3"] == 80.0

