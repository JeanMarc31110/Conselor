"""Rattrapage de l'historique PMU et résumé agrégé N/M des observations auto."""
import sqlite3
from pathlib import Path

from solvia import auto_observations as auto
from solvia.advisor import _auto_observation_lines
from solvia.player_notes import get_note, set_note
from solvia.pmu_hand_history import parse_session_xml
from solvia.stats import lookup_opponents

FIXTURE = Path(__file__).parent / "fixtures" / "pmu_history" / "session.xml"
CASH = {"game_format": "cash", "format_source": "xml"}


def _history(tmp_path, data=None, name="session.xml"):
    history = tmp_path / "Tables"
    history.mkdir(exist_ok=True)
    (history / name).write_bytes(data if data is not None else FIXTURE.read_bytes())
    return history


def _opportunities(database):
    with sqlite3.connect(database) as connection:
        return connection.execute(
            "SELECT name, gamecode, rule_id, occurred, hand_started_at, game_format FROM auto_opportunities "
            "ORDER BY gamecode, name, rule_id"
        ).fetchall()


def test_every_observation_has_a_counted_opportunity_and_hits_never_exceed_occasions():
    for game in parse_session_xml(FIXTURE.read_bytes()):
        observations = auto.derive_observations(game)
        opportunities = auto.derive_opportunities(game, observations)
        hits = {(name, rule) for name, rule, occurred in opportunities if occurred}
        assert hits == {(item["name"], item["rule_id"]) for item in observations}
    check_raise = next(game for game in parse_session_xml(FIXTURE.read_bytes())
                       if game["gamecode"] == "g-check-raise")
    # L'ouvreur qui check au flop a eu l'occasion de c-bet sans la prendre : M compte, N non.
    assert ("Raiseur", "preflop_open_flop_cbet", False) in auto.derive_opportunities(check_raise)


def test_scan_stores_dated_opportunities_and_rescan_is_idempotent(tmp_path):
    database = tmp_path / "notes.sqlite3"
    history = _history(tmp_path)
    first = auto.scan_history(history, db_path=database, lookback_hours=36)
    rows = _opportunities(database)
    assert first["observations_inserted"] == 5
    assert ("Raiseur", "g-check-raise", "preflop_open_flop_cbet", 0, "2026-11-09 10:02:00", "unknown") in rows
    assert all(row[4] for row in rows)
    evidence = [item["evidence_json"] for item in auto.list_auto_observations(db_path=database)]
    assert all('"hand_started_at": "2026-11-09 10:0' in item for item in evidence)
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE scan_state SET opp_size=NULL, opp_mtime_ns=NULL")
    # Un ancien processus n'écrit pas l'empreinte des occasions : le fichier est relu, sans doublon.
    again = auto.scan_history(history, db_path=database, lookback_hours=36)
    assert again["files_scanned"] == 1 and again["observations_inserted"] == 0
    assert _opportunities(database) == rows
    assert auto.scan_history(history, db_path=database, lookback_hours=36)["files_scanned"] == 0


def test_anonymous_seat_labels_are_never_stored_or_shown(tmp_path):
    database = tmp_path / "notes.sqlite3"
    data = FIXTURE.read_bytes().replace("Élodie".encode("utf-8"), b"Player 3")
    auto.scan_history(_history(tmp_path, data), db_path=database, lookback_hours=36)
    names = {row[0] for row in _opportunities(database)}
    assert "Player 3" not in names and "Open" in names
    assert auto.list_auto_observations("pmu", "Player 3", db_path=database) == []
    assert auto.summarize_auto_observations("pmu", ["Player 3"], db_path=database) == {}
    legacy = [{"name": "Player 3", "auto_observations": [
        {"room": "pmu", "name": "Player 3", "game_format": "cash", "text": "check-raise flop",
         "observed_at": "2026-11-09T10:00:00+00:00", "gamecode": "1", "rule_id": "flop_check_raise"}]}]
    assert _auto_observation_lines(legacy, CASH) == []


def test_summary_counts_by_rule_with_hand_dates_and_keeps_formats_apart(tmp_path):
    database = tmp_path / "notes.sqlite3"
    auto.scan_history(_history(tmp_path), db_path=database, lookback_hours=36)
    summary = auto.summarize_auto_observations("pmu", ["Raiseur", "Mïro", "Inconnu"], db_path=database)
    assert "Inconnu" not in summary
    entries = {entry["rule_id"]: entry for entry in summary["Raiseur"]["entries"]}
    assert entries["flop_check_raise"]["hits"] == 1
    assert entries["flop_check_raise"]["opportunities"] == 1
    assert entries["preflop_open_flop_cbet"]["hits"] == 0
    assert entries["preflop_open_flop_cbet"]["opportunities"] == 1
    assert entries["flop_check_raise"]["last_hand_at"] == "2026-11-09 10:02:00"
    shown = summary["Mïro"]["shown"]
    assert shown[0]["text"].startswith("call river 3,5 BB; montré AD KD")
    assert shown[0]["hand_started_at"] == "2026-11-09 10:03:00"
    assert auto.summarize_auto_observations("pmu", ["Raiseur"], game_format="cash", db_path=database) == {}


def test_summary_lines_are_aggregated_flag_small_samples_and_stay_bounded():
    many = {"entries": [
        {"game_format": "cash", "rule_id": "preflop_open_flop_cbet", "hits": 386, "opportunities": 862,
         "first_hand_at": "2025-09-22 21:03:54", "last_hand_at": "2026-10-07 20:00:00"},
        {"game_format": "cash", "rule_id": "preflop_3bet_fold_to_4bet", "hits": 1, "opportunities": 1,
         "first_hand_at": "2026-01-01 10:00:00", "last_hand_at": "2026-01-01 10:00:00"},
        {"game_format": "cash", "rule_id": "flop_check_raise", "hits": 2, "opportunities": None},
        {"game_format": "mtt", "rule_id": "flop_check_raise", "hits": 9, "opportunities": 9},
    ], "shown": [{"game_format": "cash", "text": "call river 12 BB; montré AD AH (paire de A)" + "x" * 300,
                  "hand_started_at": "2026-08-08 22:00:00"}]}
    stats = [{"room": "pmu", "name": f"Joueur{index}", "auto_summary": many} for index in range(9)]
    lines = _auto_observation_lines(stats, CASH)
    text = "\n".join(lines)
    assert len(text) <= auto.PROMPT_OBSERVATION_BUDGET_CHARS
    assert all(len(line) <= auto.PROMPT_OBSERVATION_MAX_CHARS_PER_NAME for line in lines[1:])
    assert "N/M" in lines[0] and "certitudes" in lines[0]
    first = lines[1]
    assert first.startswith('- pmu "Joueur0" [mains 2025-09-22→2026-10-07]: ')
    assert "c-bet flop en ouvreur 386/862 (45 %)" in first
    assert "fold au 4-bet après 3-bet 1/1 (échantillon faible)" in first
    assert "check-raise flop vu 2 fois (occasions non comptées)" in first
    assert "9/9" not in text  # autre format
    assert lines[-1].endswith("(budget atteint)")
    assert sum(line.startswith('- pmu "Joueur') for line in lines) < 9


def test_raw_list_is_still_used_without_summary_and_only_for_the_table_format():
    stats = [{"room": "pmu", "name": "A", "auto_observations": [
        {"room": "pmu", "name": "A", "game_format": "cash", "text": "check-raise flop",
         "observed_at": "2026-11-09T10:00:00+00:00", "gamecode": "1", "rule_id": "flop_check_raise"},
        {"room": "pmu", "name": "A", "game_format": "mtt", "text": "check-raise flop",
         "observed_at": "2026-11-09T10:00:00+00:00", "gamecode": "2", "rule_id": "flop_check_raise"}]}]
    lines = _auto_observation_lines(stats, CASH)
    assert len(lines) == 2 and "(1/flop_check_raise)" in lines[1]


def test_lookup_opponents_attaches_summary(tmp_path):
    database = tmp_path / "notes.sqlite3"
    auto.scan_history(_history(tmp_path), db_path=database, lookback_hours=36)
    rows = lookup_opponents([{"name": "Raiseur", "position": "BTN"}], "flop", db_path=None, room="pmu",
                            notes_db_path=database)
    entries = {entry["rule_id"] for entry in rows[0]["auto_summary"]["entries"]}
    assert entries == {"flop_check_raise", "preflop_open_flop_cbet"}


def test_backfill_covers_tables_and_tournaments_backs_up_and_is_idempotent(tmp_path):
    database = tmp_path / "notes.sqlite3"
    set_note("pmu", "Open", "note manuelle", db_path=database)
    tables = _history(tmp_path)
    tournaments = tmp_path / "Tournaments"
    tournaments.mkdir()
    data = FIXTURE.read_bytes().replace(b'gamecode="g-', b'gamecode="t-')
    (tournaments / "t.xml").write_bytes(data)
    (tournaments / "empty.xml").write_bytes(b"")
    backups = tmp_path / "backups"
    first = auto.backfill_history([tables, tournaments], db_path=database, backup_dir=backups, pause_s=0)
    assert first["files_scanned"] == 2 and first["files_skipped"] == 1
    assert first["observations_inserted"] == 10
    assert first["opportunities_inserted"] == len(_opportunities(database)) == 12
    assert first["backup"] and Path(first["backup"]).parent == backups
    with sqlite3.connect(first["backup"]) as connection:
        assert connection.execute("SELECT COUNT(*) FROM player_notes").fetchone()[0] == 1
    second = auto.backfill_history([tables, tournaments], db_path=database, backup_dir=backups, pause_s=0)
    assert second["files_unchanged"] == 2
    assert second["observations_inserted"] == second["opportunities_inserted"] == 0
    assert get_note("pmu", "Open", db_path=database)["note"] == "note manuelle"
