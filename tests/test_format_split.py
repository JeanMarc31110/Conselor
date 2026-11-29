"""Séparation cash / tournoi des notes manuelles et des stats HUD."""
import hashlib
import json
import sqlite3

from solvia import player_notes
from solvia.advisor import _manual_note_lines, build_messages, delta_prompt, short_prompt
from solvia.hand_memory import HandMemory
from solvia.reader_agent import ReaderAgent
from solvia.site import SITE_PMU
from solvia.stats import (
    HUD_POOL_TOURNAMENT, format_population, lookup_opponents, lookup_population, select_hud_pool,
)
from solvia.tournament_hud import build_tournament_hud, collect


LEGACY_SCHEMA = (
    "CREATE TABLE player_notes (room TEXT NOT NULL, name TEXT COLLATE BINARY NOT NULL, "
    "note TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY (room, name))"
)


def _legacy_notes_db(path):
    with sqlite3.connect(path) as connection:
        connection.execute(LEGACY_SCHEMA)
        connection.execute("INSERT INTO player_notes VALUES ('pmu', 'Vieux', 'ancienne note', '2026-11-01T10:00:00+00:00')")
        connection.execute("INSERT INTO player_notes VALUES ('pokerstars', 'Vieux', 'autre room', '2026-11-02T10:00:00+00:00')")
        connection.execute("CREATE TABLE auto_observations (id INTEGER PRIMARY KEY, text TEXT)")
        connection.execute("INSERT INTO auto_observations(text) VALUES ('conservée')")


# --- notes : migration ---------------------------------------------------

def test_legacy_notes_migrate_without_loss_and_are_marked_tous(tmp_path):
    database = tmp_path / "notes.sqlite3"
    _legacy_notes_db(database)
    original = hashlib.sha256(database.read_bytes()).hexdigest()

    rows = player_notes.list_notes(db_path=database)

    assert [(r["room"], r["name"], r["game_format"], r["note"]) for r in rows] == [
        ("pmu", "Vieux", "tous", "ancienne note"),
        ("pokerstars", "Vieux", "tous", "autre room"),
    ]
    assert rows[0]["updated_at"] == "2026-11-01T10:00:00+00:00"
    backup = tmp_path / "notes.sqlite3.pre-notes-format.bak"
    assert hashlib.sha256(backup.read_bytes()).hexdigest() == original
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT text FROM auto_observations").fetchone() == ("conservée",)
        schema = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name='player_notes'").fetchone()[0]
    assert "PRIMARY KEY (room, name, game_format)" in schema


def test_notes_migration_is_idempotent(tmp_path):
    database = tmp_path / "notes.sqlite3"
    _legacy_notes_db(database)
    player_notes.list_notes(db_path=database)
    after_first = player_notes.list_notes(db_path=database)
    player_notes.set_note("pmu", "Neuf", "x", db_path=database)
    assert len(player_notes.list_notes(db_path=database)) == len(after_first) + 1
    with sqlite3.connect(database) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "player_notes_format_migration" not in tables


def test_note_formats_are_separate_keys_and_default_is_cash(tmp_path):
    database = tmp_path / "notes.sqlite3"
    cash = player_notes.set_note("pmu", "Joueur", "limp souvent", db_path=database)
    assert cash["game_format"] == "cash"
    player_notes.set_note("pmu", "Joueur", "shove large en fin de tournoi", game_format="tournoi", db_path=database)
    player_notes.set_note("pmu", "Joueur", "tilt après bad beat", game_format="tous", db_path=database)
    assert player_notes.get_note("pmu", "Joueur", db_path=database)["note"] == "limp souvent"
    assert player_notes.get_note("pmu", "Joueur", game_format="mtt", db_path=database)["note"].startswith("shove")
    assert len(player_notes.list_notes("pmu", db_path=database)) == 3
    assert [r["note"] for r in player_notes.list_notes("pmu", game_format="tournoi", db_path=database)] == [
        "shove large en fin de tournoi"]
    assert player_notes.clear_note("pmu", "Joueur", game_format="tournoi", db_path=database)
    assert player_notes.get_note("pmu", "Joueur", db_path=database)["note"] == "limp souvent"
    try:
        player_notes.set_note("pmu", "Joueur", "x", game_format="spin-libre", db_path=database)
    except ValueError:
        pass
    else:
        raise AssertionError("format invalide accepté")


def test_notes_for_family_filters_cash_tournament_and_unknown(tmp_path):
    database = tmp_path / "notes.sqlite3"
    player_notes.set_note("pmu", "J", "cash", db_path=database)
    player_notes.set_note("pmu", "J", "tournoi", game_format="tournoi", db_path=database)
    player_notes.set_note("pmu", "J", "tous", game_format="tous", db_path=database)
    pick = lambda family: sorted(r["note"] for r in player_notes.notes_for_family("pmu", family, db_path=database))
    assert pick("cash") == ["cash", "tous"]
    assert pick("mtt") == ["tournoi", "tous"]
    assert pick("jackpot") == ["tournoi", "tous"]
    assert pick("unknown") == ["cash", "tournoi", "tous"]


def test_notes_cli_format_option(tmp_path, monkeypatch, capsys):
    from solvia.__main__ import main

    monkeypatch.setenv("SOLVIA_NOTES_DB", str(tmp_path / "cli.sqlite3"))
    assert main(["notes", "set", "--room", "pmu", "--name", "J", "--text", "cash note"]) == 0
    assert main(["notes", "set", "--room", "pmu", "--name", "J", "--format", "tournoi",
                 "--text", "tournoi note"]) == 0
    capsys.readouterr()
    assert main(["notes", "get", "--room", "pmu", "--name", "J", "--format", "tournoi"]) == 0
    assert "tournoi note" in capsys.readouterr().out
    assert main(["notes", "list", "--format", "cash"]) == 0
    out = capsys.readouterr().out
    assert "cash note" in out and "tournoi note" not in out


# --- notes : prompt -------------------------------------------------------

def _hud(path, name="Mïro", hands=42, vpip=(12, 42)):
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE players (name TEXT, sample_hands INT, statistics TEXT)")
        connection.execute("CREATE TABLE position_stats (name TEXT, context TEXT, position TEXT, "
                           "stat_name TEXT, successes INT, opportunities INT)")
        connection.execute("INSERT INTO players VALUES (?, ?, ?)",
                           (name, hands, json.dumps({"vpip": {"successes": vpip[0], "opportunities": vpip[1]}})))
        connection.execute("INSERT INTO position_stats VALUES (?, ?, ?, ?, ?, ?)",
                           (name, "6max", "BB", "vpip", vpip[0], vpip[1]))


def _spot(game_format="cash", title="Gorlovka 0,05€/0,10€", source="table", street="preflop"):
    return {
        "hand": "h1", "street": street, "game_format": game_format, "format_source": source,
        "table_title": title,
        "hero": {"position": "BTN", "cards": ["AS", "KH"], "stack_bb": 80.0, "committed_bb": 0.0},
        "opponents": [{"position": "BB", "name": "Mïro", "stack_bb": 80.0, "committed_bb": 1.0,
                       "folded": False}],
        "active_opponents": [{"position": "BB", "name": "Mïro", "folded": False}],
        "board": [], "pot_bb": 1.5, "actions": [],
        "limits": {"to_call_bb": 1.0, "can_fold": True, "can_check": False, "can_call": True,
                   "can_bet": False, "can_raise": True, "min_bet_to_bb": None,
                   "min_raise_to_bb": 2.0, "max_total_bb": 80.0},
    }


def test_prompt_sends_only_current_format_notes_and_labels_them(tmp_path):
    notes = tmp_path / "notes.sqlite3"
    hud = tmp_path / "hud.sqlite3"
    _hud(hud)
    player_notes.set_note(SITE_PMU, "Mïro", "NOTE-CASH", db_path=notes)
    player_notes.set_note(SITE_PMU, "Mïro", "NOTE-TOURNOI", game_format="tournoi", db_path=notes)
    player_notes.set_note(SITE_PMU, "Mïro", "NOTE-TOUS", game_format="tous", db_path=notes)
    opponents = [{"name": "Mïro", "position": "BB", "folded": False}]

    cash = lookup_opponents(opponents, "preflop", hud, room=SITE_PMU, notes_db_path=notes, game_format="cash")
    cash_text = "\n".join(_manual_note_lines(cash))
    assert "NOTE-CASH" in cash_text and "NOTE-TOUS" in cash_text and "NOTE-TOURNOI" not in cash_text
    assert '[' in cash_text and '(cash): "NOTE-CASH"' in cash_text
    assert '(tous formats): "NOTE-TOUS"' in cash_text
    assert cash[0]["note"] == "NOTE-CASH"  # compatibilité : format exact d'abord

    mtt = lookup_opponents(opponents, "preflop", None, room=SITE_PMU, notes_db_path=notes, game_format="mtt",
                           hud_pool=HUD_POOL_TOURNAMENT)
    mtt_text = "\n".join(_manual_note_lines(mtt))
    assert "NOTE-TOURNOI" in mtt_text and "NOTE-TOUS" in mtt_text and "NOTE-CASH" not in mtt_text

    unknown = lookup_opponents(opponents, "preflop", hud, room=SITE_PMU, notes_db_path=notes, game_format="unknown")
    unknown_text = "\n".join(_manual_note_lines(unknown))
    assert all(tag in unknown_text for tag in ("NOTE-CASH", "NOTE-TOURNOI", "NOTE-TOUS"))
    assert "format de table non confirmé" in unknown_text
    assert '(tournoi): "NOTE-TOURNOI"' in unknown_text


# --- stats HUD : pools ----------------------------------------------------

def test_select_hud_pool_never_falls_back_to_cash_for_tournaments(tmp_path):
    cash, tour = tmp_path / "cash.sqlite3", tmp_path / "tour.sqlite3"
    assert select_hud_pool("cash", cash, tour)[:2] == ("cash", cash)
    assert select_hud_pool("mtt", cash, tour)[:2] == ("tournoi", tour)
    assert select_hud_pool("jackpot", cash, None)[:2] == ("tournoi", None)
    pool, path, scope = select_hud_pool("unknown", cash, tour)
    assert (pool, path) == ("inconnu", cash) and "non confirmé" in scope


def test_tournament_prompt_says_stats_unavailable_instead_of_cash_stats(tmp_path):
    hud = tmp_path / "cash.sqlite3"
    _hud(hud)
    opponents = [{"name": "Mïro", "position": "BB", "folded": False}]
    rows = lookup_opponents(opponents, "preflop", None, room=SITE_PMU,
                            notes_db_path=tmp_path / "n.sqlite3", game_format="mtt",
                            hud_pool=HUD_POOL_TOURNAMENT)
    spot = _spot("mtt", "Freeroll MTT 5 000€")
    prompt = short_prompt(spot, rows)
    assert "Stats tournoi indisponibles" in prompt
    assert "vpip 12/42" not in prompt
    full = "\n".join(m["content"] for m in build_messages(spot, rows))
    assert "Stats tournoi indisponibles" in full and "- aucune" not in full
    memory = HandMemory()
    memory.hand_id = "h1"
    memory.entries = [{"street": "preflop", "action": "call", "size_bb": None, "reason": "ok"}]
    assert "Stats tournoi indisponibles" in delta_prompt(spot, rows, memory)


def test_tournament_prompt_uses_tournament_pool_stats(tmp_path):
    tour = tmp_path / "tour.sqlite3"
    _hud(tour, hands=7, vpip=(5, 7))
    rows = lookup_opponents([{"name": "Mïro", "position": "BB", "folded": False},
                             {"name": "Inconnu", "position": "SB", "folded": False}],
                            "preflop", tour, room=SITE_PMU, notes_db_path=tmp_path / "n.sqlite3",
                            game_format="mtt", hud_pool=HUD_POOL_TOURNAMENT)
    prompt = short_prompt(_spot("mtt", "Freeroll MTT"), rows)
    assert "Stats tournoi (base HUD tournoi PMU, séparée du cash): BB Mïro (7 mains): vpip 5/7" in prompt
    assert "sans échantillon tournoi: Inconnu" in prompt


def test_cash_prompt_stats_line_unchanged(tmp_path):
    hud = tmp_path / "cash.sqlite3"
    _hud(hud)
    opponents = [{"name": "Mïro", "position": "BB", "folded": False}]
    legacy = lookup_opponents(opponents, "preflop", hud)
    pooled = lookup_opponents(opponents, "preflop", hud, hud_pool="cash")
    spot = _spot()
    assert short_prompt(spot, pooled) == short_prompt(spot, legacy)
    assert "Stats: BB Mïro (42 mains): vpip 12/42 (BB)" in short_prompt(spot, pooled)
    assert short_prompt(spot, []) .count("Stats: aucune") == 1
    assert build_messages(spot, pooled) == build_messages(spot, legacy)


def test_population_scope_per_pool(tmp_path):
    tour = tmp_path / "tour.sqlite3"
    _hud(tour)
    _, path, scope = select_hud_pool("mtt", None, tour)
    population = lookup_population("preflop", path, scope=scope)
    assert population["scope"] == scope and population["positions"]["BB"]["vpip"] == (12, 42)
    _, missing, scope = select_hud_pool("mtt", tmp_path / "cash.sqlite3", None)
    empty = lookup_population("preflop", missing, scope=scope)
    assert format_population(empty, ["BB"]) == f"Population indisponible ({scope})."
    assert "tournoi" in scope


def test_reader_agent_routes_tournament_tables_to_tournament_pool(monkeypatch, tmp_path):
    import solvia.reader_agent as module

    calls = []
    monkeypatch.setattr(module, "build_spot", lambda _table: _spot("cash", None))
    monkeypatch.setattr(module, "lookup_population", lambda street, path, **kw: calls.append(("pop", path, kw)) or {})
    monkeypatch.setattr(module, "lookup_opponents",
                        lambda opp, street, path, **kw: calls.append(("opp", path, kw)) or [])
    agent = ReaderAgent(hud_db=tmp_path / "cash.sqlite3", tournament_hud_db=tmp_path / "tour.sqlite3")
    agent.site = SITE_PMU
    result = agent.describe({"table": "x"}, {"table": "MTT Freeroll 5 000€ - table 3"})
    assert result["spot"]["hud_pool"] == "tournoi"
    assert calls[0][1] == tmp_path / "tour.sqlite3" and calls[1][1] == tmp_path / "tour.sqlite3"
    assert calls[1][2]["hud_pool"] == "tournoi"
    calls.clear()
    result = agent.describe({"table": "x"}, {"table": "Gorlovka, Holdem NL 0,05€/0,10€"})
    assert result["spot"]["hud_pool"] == "cash" and calls[1][1] == tmp_path / "cash.sqlite3"


def test_reader_agent_custom_cash_db_has_no_implicit_tournament_pool(tmp_path):
    assert ReaderAgent(hud_db=tmp_path / "x.sqlite3").tournament_hud_db is None
    assert ReaderAgent(hud_db=None).tournament_hud_db is None


# --- constructeur du pool tournoi ------------------------------------------

TOURNAMENT_XML = """<?xml version="1.0" encoding="utf-8"?>
<session sessioncode="1">
 <general>
  <gametype>Holdem NL</gametype>
  <tablename>Flash Twister 1€, 1</tablename>
  <nickname>Hero</nickname>
  <tablesize>3</tablesize>
  <tournamentcode>99</tournamentcode>
  <tournamentname>Flash Twister 1€</tournamentname>
 </general>
 <game gamecode="g1">
  <general><startdate>2026-11-01 15:00:00</startdate>
   <players>
    <player bet="60" chips="500" dealer="1" name="Hero" seat="1" win="110"/>
    <player bet="10" chips="500" dealer="0" name="Vil" seat="2" win="0"/>
    <player bet="40" chips="500" dealer="0" name="Bob" seat="3" win="0"/>
   </players>
  </general>
  <round no="0">
   <action no="1" player="Vil" sum="10" type="1"/>
   <action no="2" player="Bob" sum="20" type="2"/>
  </round>
  <round no="1">
   <action no="3" player="Hero" sum="40" type="23"/>
   <action no="4" player="Vil" sum="0" type="0"/>
   <action no="5" player="Bob" sum="20" type="3"/>
  </round>
  <round no="2">
   <cards type="Flop">D10 H9 D7</cards>
   <action no="6" player="Bob" sum="0" type="4"/>
   <action no="7" player="Hero" sum="20" type="5"/>
   <action no="8" player="Bob" sum="0" type="0"/>
  </round>
 </game>
 <game gamecode="g2">
  <general><startdate>2026-11-01 15:01:00</startdate>
   <players>
    <player bet="999" chips="500" dealer="1" name="Hero" seat="1" win="0"/>
    <player bet="10" chips="500" dealer="0" name="Vil" seat="2" win="20"/>
   </players>
  </general>
  <round no="0"><action no="1" player="Vil" sum="10" type="1"/></round>
  <round no="1"><action no="2" player="Hero" sum="0" type="0"/></round>
 </game>
</session>
"""


def test_tournament_builder_counts_stats_and_quarantines_incoherent_hands(tmp_path):
    history = tmp_path / "Tournaments"
    history.mkdir()
    (history / "1.xml").write_text(TOURNAMENT_XML, encoding="utf-8")
    source_hash = hashlib.sha256((history / "1.xml").read_bytes()).hexdigest()
    output = tmp_path / "data" / "hud_tournament.sqlite3"

    report = build_tournament_hud(history, output)

    assert report["accepted_hands"] == 1 and report["unique_hands"] == 2
    assert report["excluded"] == {"summary_bet_mismatch": 1}
    assert report["structures"] == {"jackpot": 1}
    assert hashlib.sha256((history / "1.xml").read_bytes()).hexdigest() == source_hash
    rows = lookup_opponents([{"name": "Hero", "position": "BTN", "folded": False}], "preflop", output)
    text = " ".join(rows[0]["lines"])
    assert rows[0]["hands"] == 1
    assert "vpip 1/1 (BTN)" in text and "pfr 1/1 (BTN)" in text and "rfi 1/1 (BTN)" in text
    flop = lookup_opponents([{"name": "Hero", "position": "BTN", "folded": False},
                             {"name": "Bob", "position": "BB", "folded": False}], "flop", output)
    assert "flop_cbet 1/1 (BTN)" in " ".join(flop[0]["lines"])
    assert "fold_to_flop_cbet 1/1 (BB)" in " ".join(flop[1]["lines"])
    with sqlite3.connect(output) as connection:
        assert connection.execute("SELECT value FROM metadata WHERE key='game_format'").fetchone() == ("tournoi",)
        bob_bb = connection.execute(
            "SELECT successes, opportunities FROM position_stats WHERE name='Bob' AND stat_name='vpip'"
        ).fetchone()
    assert bob_bb == (1, 1)
    assert not (output.parent / (output.name + ".building")).exists()


def test_tournament_builder_ignores_cash_files(tmp_path):
    history = tmp_path / "Tables"
    history.mkdir()
    cash = TOURNAMENT_XML.replace("<tournamentcode>99</tournamentcode>", "")
    (history / "cash.xml").write_text(cash, encoding="utf-8")
    _, report = collect(history)
    assert report["accepted_hands"] == 0
    assert report["excluded"] == {"not_a_tournament_file": 1}
