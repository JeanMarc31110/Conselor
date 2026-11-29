import json
import sqlite3

from solvia.stats import lookup_opponents, lookup_population


def _database(tmp_path):
    path = tmp_path / "hud.sqlite3"
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE players (name TEXT, pool_key TEXT, sample_hands INTEGER, "
        "statistics TEXT, data TEXT, PRIMARY KEY (name, pool_key))"
    )
    connection.execute(
        "CREATE TABLE position_stats (name TEXT, pool_key TEXT, context TEXT, "
        "position TEXT, stat_name TEXT, successes INTEGER, opportunities INTEGER)"
    )
    for pool, hands, vpip in (("cash:0.01/0.02", 10, 4), ("cash:0.05/0.1:6max", 30, 9)):
        connection.execute(
            "INSERT INTO players VALUES (?, ?, ?, ?, '{}')",
            ( "Vilain", pool, hands, json.dumps({"vpip": {"successes": vpip, "opportunities": hands}})),
        )
        connection.execute(
            "INSERT INTO position_stats VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("Vilain", pool, "6max/6dealt/BB", "BB", "vpip", vpip, hands),
        )
    connection.commit()
    connection.close()
    return path


def test_opponent_profile_is_reused_until_the_file_changes(tmp_path):
    from solvia.stats import _PROFILE_CACHE, invalidate_population_cache
    path = _database(tmp_path)
    opponent = [{"name": "Vilain", "position": "BB", "folded": False}]
    invalidate_population_cache(path)
    first = lookup_opponents(opponent, "preflop", path)
    cached = len(_PROFILE_CACHE)
    second = lookup_opponents(opponent, "preflop", path)
    assert second == first
    assert len(_PROFILE_CACHE) == cached
    invalidate_population_cache(path)
    assert not any(key[0] == str(path) for key in _PROFILE_CACHE)


def test_pool_key_filters_the_table_limit_and_keeps_every_stake(tmp_path):
    path = _database(tmp_path)
    opponent = [{"name": "Vilain", "position": "BB", "folded": False}]
    mixed = lookup_opponents(opponent, "preflop", path)
    assert mixed[0]["hands"] == 40
    assert mixed[0]["lines"][0] == "vpip 13/40 (BB)"
    nl2 = {"small_blind_eur": 0.01, "big_blind_eur": 0.02, "label": "NL2 (0,01€/0,02€)"}
    selected = lookup_opponents(opponent, "preflop", path, limit=nl2)
    assert selected[0]["hands"] == 10
    assert selected[0]["lines"][0] == "vpip 4/10 (BB)"
    missing = {"small_blind_eur": 5, "big_blind_eur": 10, "label": "NL1000"}
    assert lookup_opponents(opponent, "preflop", path, limit=missing)[0]["hands"] == 0
    population = lookup_population("preflop", path, limit=nl2)
    assert population["positions"]["BB"]["vpip"] == (4, 10)
    assert "NL2" in population["scope"]
