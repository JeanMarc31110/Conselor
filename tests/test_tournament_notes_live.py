from decimal import Decimal
from pathlib import Path

from solvia import auto_observations as auto
from solvia.pmu_hand_history import parse_money, parse_session_xml


FIXTURE = Path(__file__).parent / "fixtures" / "pmu_history" / "session.xml"

TOURNAMENT_SPACED_WIN = """<?xml version="1.0" encoding="UTF-8"?>
<session sessioncode="tourney-notes">
  <general>
    <gametype>Holdem NL</gametype>
    <tablename>PPC#198 2000€ - Double KO, 1215481015</tablename>
    <tournamentname>PPC#198 2000€ - Double KO</tournamentname>
  </general>
  <game gamecode="g-mtt-spaced-win">
    <general>
      <startdate>2026-11-09 19:00:30</startdate>
      <players>
        <player name="Open" win="51 775"/>
        <player name="Caller" win="0"/>
      </players>
    </general>
    <round no="0"><action player="Open" type="2" sum="500"/></round>
    <round no="1">
      <cards type="Pocket" player="Open">SA DK</cards>
      <action player="Open" type="23" sum="1250"/>
      <action player="Caller" type="3" sum="1250"/>
    </round>
    <round no="2">
      <cards type="Flop">S2 H4 D6</cards>
      <action player="Open" type="5" sum="1500"/>
      <action player="Caller" type="0" sum="0"/>
    </round>
    <round no="3"><cards type="Turn">C8</cards></round>
    <round no="4"><cards type="River">S3</cards></round>
  </game>
</session>
"""


def test_parse_money_accepts_spaced_chip_amounts():
    assert parse_money("51 775") == Decimal("51775")
    assert parse_money("51\u00a0775") == Decimal("51775")
    assert parse_money("51\u202f775") == Decimal("51775")
    assert parse_money("1 050") == Decimal("1050")
    assert parse_money("350") == Decimal("350")
    assert parse_money("2,10") == Decimal("2.10")
    assert parse_money("2,10€") == Decimal("2.10")
    assert parse_money("0") == Decimal("0")
    assert parse_money("N/A") is None


def test_spaced_tournament_chip_win_marks_hand_complete_as_mtt():
    games = parse_session_xml(TOURNAMENT_SPACED_WIN.encode("utf-8"))
    assert len(games) == 1
    assert games[0]["complete"]
    assert games[0]["game_format"] == "mtt"
    facts = auto.derive_observations(games[0])
    assert any(item["rule_id"] == "preflop_open_flop_cbet" and item["name"] == "Open" for item in facts)
    assert all(item["game_format"] == "mtt" for item in facts)


def test_scan_live_histories_reads_tables_and_tournaments(tmp_path):
    tables = tmp_path / "Tables"
    tourneys = tmp_path / "Tournaments"
    tables.mkdir()
    tourneys.mkdir()
    (tables / "cash.xml").write_bytes(FIXTURE.read_bytes())
    (tourneys / "mtt.xml").write_text(TOURNAMENT_SPACED_WIN, encoding="utf-8")
    database = tmp_path / "notes.sqlite3"
    summary = auto.scan_live_histories(
        history_dirs=[tables, tourneys], db_path=database, lookback_hours=36,
    )
    assert summary["files_scanned"] == 2
    assert summary["games_complete"] >= 6
    rows = auto.list_auto_observations(db_path=database)
    formats = {row["game_format"] for row in rows}
    assert "mtt" in formats
    assert any(row["gamecode"] == "g-mtt-spaced-win" for row in rows)


def test_default_service_scanner_includes_tournament_dir(tmp_path):
    data = tmp_path / "History" / "Data"
    tables = data / "Tables"
    tourneys = data / "Tournaments"
    tables.mkdir(parents=True)
    tourneys.mkdir()
    (tourneys / "mtt.xml").write_text(TOURNAMENT_SPACED_WIN, encoding="utf-8")
    database = tmp_path / "notes.sqlite3"

    def fake_history_dir():
        return tables

    auto.resolve_history_dir = fake_history_dir
    try:
        service = auto.AutoObservationService(db_path=database, tournament_updater=None)
        result = service._scanner()
    finally:
        # restore in case this module stays imported
        import importlib
        importlib.reload(auto)
    assert result["files_scanned"] == 1
    assert result["games_complete"] == 1
    rows = auto.list_auto_observations(db_path=database)
    assert rows and rows[0]["game_format"] == "mtt"


def test_explicit_history_dir_does_not_scan_sibling_tournaments(tmp_path):
    tables = tmp_path / "Tables"
    tourneys = tmp_path / "Tournaments"
    tables.mkdir()
    tourneys.mkdir()
    (tourneys / "mtt.xml").write_text(TOURNAMENT_SPACED_WIN, encoding="utf-8")
    database = tmp_path / "notes.sqlite3"
    service = auto.AutoObservationService(
        history_dir=tables, db_path=database, tournament_updater=None,
    )
    result = service._scanner()
    assert result["files_scanned"] == 0
    assert auto.list_auto_observations(db_path=database) == []


def test_live_ppc198_file_no_longer_drops_spaced_payouts():
    path = (
        Path.home() / "AppData" / "Local" / "PMU Poker" / "data" / "Itemisaest"
        / "History" / "Data" / "Tournaments" / "5899781955.xml"
    )
    if not path.is_file():
        return
    games = parse_session_xml(path.read_bytes())
    assert games
    assert all(game["game_format"] == "mtt" for game in games)
    unfinished = [game for game in games if game["completion_reason"] == "no_payout"]
    for game in unfinished:
        wins = [parse_money(str(data.get("win") or "0")) or Decimal(0)
                for data in game["player_data"].values()]
        assert max(wins) == 0
    assert sum(1 for game in games if game["complete"]) >= 1
