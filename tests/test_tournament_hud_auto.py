"""Mise à jour automatique et incrémentale du pool HUD tournoi."""
import os
import sqlite3
import threading

import pytest

from solvia import auto_observations as auto
from solvia import stats as stats_module
from solvia import tournament_hud as th
from solvia.stats import lookup_population
from test_format_split import TOURNAMENT_XML


def _xml(*codes, tournament="Flash Twister 1€"):
    """Session avec une main valide (g1 du modèle) par gamecode donné."""
    start = TOURNAMENT_XML.index(' <game gamecode="g1">')
    end = TOURNAMENT_XML.index(' <game gamecode="g2">')
    game = TOURNAMENT_XML[start:end]
    body = "".join(game.replace('gamecode="g1"', f'gamecode="{code}"') for code in codes)
    head = TOURNAMENT_XML[:start].replace("Flash Twister 1€", tournament)
    return head + body + "</session>\n"


def _players(db):
    with sqlite3.connect(db) as connection:
        return dict(connection.execute("SELECT name, sample_hands FROM players").fetchall())


def _vpip(db, name):
    with sqlite3.connect(db) as connection:
        return connection.execute(
            "SELECT SUM(successes), SUM(opportunities) FROM position_stats "
            "WHERE name=? AND stat_name='vpip'", (name,)).fetchone()


def _write(path, text, age_s=60):
    path.write_text(text, encoding="utf-8")
    stamp = path.stat().st_mtime - age_s
    os.utime(path, (stamp, stamp))


@pytest.fixture
def history(tmp_path):
    folder = tmp_path / "Tournaments"
    folder.mkdir()
    return folder


def test_incremental_update_only_rereads_changed_files_without_double_counting(history, tmp_path):
    db = tmp_path / "hud_tournament.sqlite3"
    _write(history / "a.xml", _xml("a1", "a2"))
    _write(history / "b.xml", _xml("b1"))

    first = th.update_tournament_hud(history, db)
    assert first["updated"] and first["changed"] == 2
    assert _players(db)["Hero"] == 3 and _vpip(db, "Bob") == (3, 3)

    again = th.update_tournament_hud(history, db)
    assert not again["updated"] and again["changed"] == 0 and again["unchanged"] == 2
    assert _players(db)["Hero"] == 3

    # PMU ajoute une main à la session a.xml : seule a.xml est relue, rien n'est compté deux fois.
    _write(history / "a.xml", _xml("a1", "a2", "a3"), age_s=30)
    third = th.update_tournament_hud(history, db)
    assert third["changed"] == 1 and third["unchanged"] == 1
    assert _players(db)["Hero"] == 4 and _vpip(db, "Bob") == (4, 4)

    # Le résultat incrémental est identique à une reconstruction complète.
    fresh = tmp_path / "fresh.sqlite3"
    th.build_tournament_hud(history, fresh)
    with sqlite3.connect(db) as left, sqlite3.connect(fresh) as right:
        query = "SELECT * FROM position_stats ORDER BY name, context, stat_name"
        assert left.execute(query).fetchall() == right.execute(query).fetchall()
        query = "SELECT name, sample_hands, statistics FROM players ORDER BY name"
        assert left.execute(query).fetchall() == right.execute(query).fetchall()


def test_same_hand_in_two_files_is_counted_once(history, tmp_path):
    db = tmp_path / "hud.sqlite3"
    _write(history / "a.xml", _xml("x1"))
    _write(history / "b.xml", _xml("x1", "x2"))
    th.update_tournament_hud(history, db)
    assert _players(db)["Hero"] == 2
    report = th.update_tournament_hud(history, db, full=True, quiet_s=0)["report"]
    assert report["accepted_hands"] == 2
    assert report["excluded"]["duplicate_or_missing_hand_id"] == 1


def test_incomplete_or_fresh_xml_is_retried_later(history, tmp_path):
    db = tmp_path / "hud.sqlite3"
    _write(history / "a.xml", _xml("a1"))
    complete = _xml("b1", "b2")
    _write(history / "b.xml", complete[: len(complete) // 2])  # PMU en train d'écrire

    first = th.update_tournament_hud(history, db)
    assert first["changed"] == 1
    assert any("b.xml" in item and "incomplet" in item for item in first["pending"])
    assert _players(db)["Hero"] == 1
    with sqlite3.connect(db) as connection:
        assert [row[0].endswith("b.xml") for row in connection.execute("SELECT path FROM sources")] == [False]

    _write(history / "b.xml", complete, age_s=0)  # tout juste écrit : on attend le calme
    second = th.update_tournament_hud(history, db, quiet_s=30)
    assert second["changed"] == 0 and any("instant" in item for item in second["pending"])

    third = th.update_tournament_hud(history, db, quiet_s=0)
    assert third["changed"] == 1 and _players(db)["Hero"] == 3


def test_failed_update_rolls_back_and_keeps_previous_pool(history, tmp_path, monkeypatch):
    db = tmp_path / "hud.sqlite3"
    _write(history / "a.xml", _xml("a1"))
    th.update_tournament_hud(history, db)
    before = _players(db)
    _write(history / "b.xml", _xml("b1"), age_s=30)

    def boom(*_args, **_kwargs):
        raise sqlite3.OperationalError("disque plein")

    monkeypatch.setattr(th, "_rebuild_aggregates", boom)
    with pytest.raises(sqlite3.OperationalError):
        th.update_tournament_hud(history, db)
    assert _players(db) == before
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM sources").fetchone()[0] == 1
    monkeypatch.undo()
    assert th.update_tournament_hud(history, db)["changed"] == 1
    assert _players(db)["Hero"] == 2


def test_v1_database_is_rebuilt_in_place(history, tmp_path):
    db = tmp_path / "hud.sqlite3"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE players (name TEXT PRIMARY KEY, sample_hands INTEGER NOT NULL, "
                           "statistics TEXT NOT NULL, data TEXT NOT NULL)")
        connection.execute("INSERT INTO players VALUES ('Ancien', 99, '{}', '{}')")
        connection.execute("CREATE TABLE position_stats (name TEXT NOT NULL, context TEXT NOT NULL, "
                           "position TEXT NOT NULL, stat_name TEXT NOT NULL, successes INTEGER NOT NULL, "
                           "opportunities INTEGER NOT NULL, PRIMARY KEY (name, context, stat_name))")
        connection.execute("CREATE TABLE sources (path TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, "
                           "accepted_hands INTEGER)")
    _write(history / "a.xml", _xml("a1"))
    result = th.update_tournament_hud(history, db)
    assert result["full"] and "Ancien" not in _players(db) and _players(db)["Hero"] == 1


def test_population_cache_is_invalidated_after_update(history, tmp_path):
    db = tmp_path / "hud.sqlite3"
    _write(history / "a.xml", _xml("a1"))
    th.update_tournament_hud(history, db)
    first = lookup_population("preflop", db)
    assert first["positions"]["BB"]["vpip"] == (1, 1)
    stamp = db.stat().st_mtime_ns
    _write(history / "b.xml", _xml("b1"), age_s=30)
    th.update_tournament_hud(history, db)
    os.utime(db, ns=(stamp, stamp))  # même mtime : seul l'invalidation explicite protège
    assert lookup_population("preflop", db)["positions"]["BB"]["vpip"] == (1, 1)
    stats_module.invalidate_population_cache(db)
    assert lookup_population("preflop", db)["positions"]["BB"]["vpip"] == (2, 2)


def test_service_runs_tournament_update_after_scan_and_survives_errors():
    done = threading.Event()
    calls = []

    def failing():
        calls.append("tournoi")
        done.set()
        raise OSError("XML verrouillé")

    service = auto.AutoObservationService(scanner=lambda: calls.append("scan"), interval_s=30,
                                          tournament_updater=failing)
    service.start()
    try:
        assert done.wait(5)
        for _ in range(100):
            if service.last_tournament_error:
                break
            threading.Event().wait(0.01)
        assert calls[:2] == ["scan", "tournoi"]
        assert "XML verrouillé" in service.last_tournament_error
        assert service._thread.is_alive()
    finally:
        service.close()


def test_injected_scanner_does_not_touch_real_tournament_pool():
    service = auto.AutoObservationService(scanner=lambda: None, interval_s=30)
    assert service._tournament_updater is None


def test_auto_update_can_be_disabled(monkeypatch):
    monkeypatch.setenv("SOLVIA_TOURNAMENT_HUD_AUTO", "0")
    assert th.auto_update_enabled() is False
    assert auto.default_tournament_updater() is None
    monkeypatch.setenv("SOLVIA_TOURNAMENT_HUD_AUTO", "1")
    assert th.auto_update_enabled() is True
    assert callable(auto.default_tournament_updater())


def test_default_tournament_updater_skips_pokerstars_database(monkeypatch):
    monkeypatch.setenv("SOLVIA_SITE", "pokerstars")
    monkeypatch.setenv("SOLVIA_TOURNAMENT_HUD_AUTO", "1")
    assert auto.default_tournament_updater() is None


def test_default_tournament_updater_only_runs_when_pmu_mtt_is_active(monkeypatch):
    monkeypatch.setenv("SOLVIA_SITE", "pmu")
    monkeypatch.setenv("SOLVIA_TOURNAMENT_HUD_AUTO", "1")
    calls = []
    monkeypatch.setattr(
        th, "update_tournament_hud", lambda **_kw: calls.append("update") or {"updated": True},
    )

    updater = auto.default_tournament_updater(should_update=lambda: False)
    assert updater()["skipped"] == "aucune table MTT active"
    assert calls == []

    updater = auto.default_tournament_updater(should_update=lambda: True)
    assert updater() == {"updated": True}
    assert calls == ["update"]


def test_default_updater_invalidates_cache(monkeypatch):
    monkeypatch.setenv("SOLVIA_TOURNAMENT_HUD_AUTO", "1")
    monkeypatch.setattr(th, "update_tournament_hud", lambda **_kw: {"updated": True})
    cleared = []
    monkeypatch.setattr(stats_module, "invalidate_population_cache", lambda *a: cleared.append(a))
    auto.default_tournament_updater()()
    assert cleared == [()]
