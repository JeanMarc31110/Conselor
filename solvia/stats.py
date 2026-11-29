"""Lecture seule des stats HUD, de la population et de la limite de la table."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from .auto_observations import lookup_auto_observations, summarize_auto_observations
from .player_notes import notes_for_family
from .rooms import absolute_path, load_config, room_relative
from .tournament_hud import POOL_SCOPE as TOURNAMENT_POOL_SCOPE, resolve_tournament_hud_db

_ROOT = Path(__file__).resolve().parents[1]


def resolve_hud_db():
    """Chemin de la base HUD cash.

    Priorité : SOLVIA_HUD_DB, puis la room (SOLVIA_SITE), puis ``hud_db``
    dans solvia.json, puis ``data/pmu/hud_cash.sqlite3``.
    """
    env = os.environ.get("SOLVIA_HUD_DB")
    if env:
        return Path(env)
    chosen = room_relative("hud_db")
    if chosen:
        return absolute_path(chosen)
    relative = "data/pmu/hud_cash.sqlite3"
    config_path = _ROOT / "solvia.json"
    if config_path.is_file():
        try:
            payload = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            payload = None
        if isinstance(payload, dict) and isinstance(payload.get("hud_db"), str) and payload["hud_db"]:
            relative = payload["hud_db"]
    path = Path(relative)
    if not path.is_absolute():
        path = _ROOT / path
    return path


DEFAULT_HUD_DB = resolve_hud_db()
DEFAULT_TOURNAMENT_HUD_DB = resolve_tournament_hud_db()

# Pools HUD : la base historique (hud_db) est construite depuis History/Data/Tables,
# donc uniquement des mains cash; les tournois ont leur propre base.
HUD_POOL_CASH = "cash"
HUD_POOL_TOURNAMENT = "tournoi"
_UNCONFIRMED_SCOPE = "base HUD cash, format de table non confirmé"


def hud_pool_for_family(family):
    """cash -> cash, mtt/jackpot -> tournoi, sinon None (format inconnu)."""
    if family == "cash":
        return HUD_POOL_CASH
    if family in ("mtt", "jackpot"):
        return HUD_POOL_TOURNAMENT
    return None


def select_hud_pool(family, cash_db=None, tournament_db=None):
    """Retourne (pool, chemin, scope population) pour la famille de table.

    En tournoi, seule la base tournoi est utilisée, même absente : jamais de
    repli silencieux sur les stats cash. Format inconnu : base cash, étiquetée
    comme non confirmée.
    """
    pool = hud_pool_for_family(family)
    if pool == HUD_POOL_TOURNAMENT:
        return pool, tournament_db, TOURNAMENT_POOL_SCOPE
    if pool == HUD_POOL_CASH:
        return pool, cash_db, _POPULATION_SCOPE
    return "inconnu", cash_db, _UNCONFIRMED_SCOPE


def _db_uri(path):
    """URI SQLite en lecture seule. Les barres restent compatibles avec Windows."""
    return Path(path).resolve().as_posix().replace("?", "%3f") + "?mode=ro"

PREFLOP_STATS = (
    "vpip", "pfr", "rfi", "three_bet", "fold_to_three_bet", "fold_to_steal", "four_bet",
)
STREET_STATS = {
    "flop": ("flop_cbet", "fold_to_flop_cbet", "flop_bet", "flop_fold", "flop_raise",
             "flop_aggression_frequency"),
    "turn": ("turn_cbet", "fold_to_turn_cbet", "turn_bet", "turn_fold", "turn_raise"),
    "river": ("river_cbet", "fold_to_river_cbet", "river_bet", "river_fold", "river_raise"),
}
_BLIND_PAIR = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*€\s*/\s*(\d+(?:[.,]\d+)?)\s*€?"
)
_POPULATION_CACHE = {}
_PROFILE_CACHE = {}


def invalidate_population_cache(db_path=None):
    """Oublie la population et les profils en cache après une mise à jour."""
    if db_path is None:
        _POPULATION_CACHE.clear()
        _PROFILE_CACHE.clear()
        return
    target = str(Path(db_path))
    for key in [key for key in _POPULATION_CACHE if key[0] == target]:
        _POPULATION_CACHE.pop(key, None)
    for key in [key for key in _PROFILE_CACHE if key[0] == target]:
        _PROFILE_CACHE.pop(key, None)
_POPULATION_SCOPE = "base HUD, toutes limites"


def _valid_pair(value):
    if not isinstance(value, dict):
        return None
    successes, opportunities = value.get("successes"), value.get("opportunities")
    if (isinstance(successes, bool) or not isinstance(successes, int)
            or isinstance(opportunities, bool) or not isinstance(opportunities, int)
            or successes < 0 or opportunities < successes or opportunities <= 0):
        return None
    return successes, opportunities


def _table_columns(connection, table):
    try:
        return [row[1] for row in connection.execute(f"PRAGMA table_info({table})")]
    except sqlite3.Error:
        return []


def _canonical_blind(value):
    return f"{float(value):.2f}".rstrip("0").rstrip(".")


def _limit_pool_keys(connection, limit):
    """None lit toute la base. Une liste vide : limite cash connue, absente des clés."""
    if "pool_key" not in _table_columns(connection, "players"):
        return None
    keys = [row[0] for row in connection.execute("SELECT DISTINCT pool_key FROM players")]
    cash = [key for key in keys if isinstance(key, str) and key.startswith("cash:")]
    if not cash or not isinstance(limit, dict):
        return None
    try:
        prefix = "cash:{}/{}".format(
            _canonical_blind(limit["small_blind_eur"]),
            _canonical_blind(limit["big_blind_eur"]),
        )
    except (KeyError, TypeError, ValueError):
        return None
    return [key for key in cash if key == prefix or key.startswith(prefix + ":")]


def _merge_statistics(rows):
    hands = 0
    overall = {}
    seen = False
    for sample, raw in rows:
        try:
            sample = int(sample)
            parsed = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if sample < 0 or not isinstance(parsed, dict):
            continue
        seen = True
        hands += sample
        for stat, value in parsed.items():
            pair = _valid_pair(value)
            if pair is None:
                continue
            current = overall.get(stat, (0, 0))
            overall[stat] = (current[0] + pair[0], current[1] + pair[1])
    if not seen:
        return None
    return hands, overall


def _load_profile(connection, name, pool_keys=None):
    columns = _table_columns(connection, "players")
    sql = "SELECT sample_hands, statistics FROM players WHERE name = ? COLLATE BINARY"
    params = [name]
    if pool_keys is not None and "pool_key" in columns:
        if not pool_keys:
            return None
        sql += " AND pool_key IN (" + ",".join("?" for _ in pool_keys) + ")"
        params.extend(pool_keys)
    try:
        rows = connection.execute(sql, params).fetchall()
    except sqlite3.Error:
        return None
    merged = _merge_statistics(rows)
    if merged is None:
        return None
    hands, overall = merged
    by_position = {}
    pos_sql = (
        "SELECT position, stat_name, SUM(successes), SUM(opportunities) "
        "FROM position_stats WHERE name = ? COLLATE BINARY"
    )
    pos_params = [name]
    if pool_keys is not None and "pool_key" in _table_columns(connection, "position_stats"):
        if not pool_keys:
            return {"hands": hands, "all": overall, "pos": {}}
        pos_sql += " AND pool_key IN (" + ",".join("?" for _ in pool_keys) + ")"
        pos_params.extend(pool_keys)
    pos_sql += " GROUP BY position, stat_name"
    try:
        query = connection.execute(pos_sql, pos_params)
    except sqlite3.Error:
        query = ()
    for position, stat, successes, opportunities in query:
        pair = _valid_pair({"successes": successes, "opportunities": opportunities})
        if pair is not None and isinstance(position, str) and isinstance(stat, str):
            by_position.setdefault(position, {})[stat] = pair
    return {"hands": hands, "all": overall, "pos": by_position}


def _lines(profile, position, street):
    """Compteurs bruts succès/opportunités, sans pourcentage ni jugement d'échantillon."""
    wanted = PREFLOP_STATS if street == "preflop" else STREET_STATS.get(street, ())
    lines = []
    for stat in wanted:
        positional = profile["pos"].get(position, {}).get(stat)
        overall = profile["all"].get(stat)
        if positional is not None:
            lines.append(f"{stat} {positional[0]}/{positional[1]} ({position})")
        if overall is not None and overall != positional:
            lines.append(f"{stat} {overall[0]}/{overall[1]} (toutes positions)")
    return lines


def parse_limit(title):
    """Lit la limite dans le titre de fenêtre, par exemple « 0,05€/0,10€ »."""
    if not isinstance(title, str):
        return None
    match = _BLIND_PAIR.search(title)
    if match is None:
        return None
    small = float(match.group(1).replace(",", "."))
    big = float(match.group(2).replace(",", "."))
    if small <= 0 or big <= small:
        return None
    nl = int(round(big * 100))
    return {
        "small_blind_eur": small,
        "big_blind_eur": big,
        "nl": nl,
        "label": f"NL{nl} ({match.group(1)}€/{match.group(2)}€)",
    }


def format_limit(limit):
    if not limit:
        return "Limite inconnue."
    return f"Limite {limit['label']}."


def _empty_population(street, scope=None):
    return {"street": street, "positions": {}, "all": {}, "scope": scope or _POPULATION_SCOPE}


def lookup_population(street, db_path=DEFAULT_HUD_DB, exclude=(), scope=None, limit=None):
    """Moyenne du champ pour la street.

    Sans clé de limite, toutes les mains de la base sont confondues. Avec une clé
    cash, seule la limite de la table est lue.
    """
    scope = scope or _POPULATION_SCOPE
    path = Path(db_path) if db_path else None
    if path is None or not path.is_file():
        return _empty_population(street, scope)
    wanted = PREFLOP_STATS if street == "preflop" else STREET_STATS.get(street, ())
    if not wanted:
        return _empty_population(street, scope)
    names = tuple(name for name in exclude if isinstance(name, str) and name)
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return _empty_population(street, scope)
    limit_token = None
    if isinstance(limit, dict):
        limit_token = (limit.get("small_blind_eur"), limit.get("big_blind_eur"))
    key = (str(path), stamp, street, names, scope, limit_token)
    cached = _POPULATION_CACHE.get(key)
    if cached is not None:
        return cached
    placeholders = ",".join("?" for _ in wanted)
    sql = (
        "SELECT position, stat_name, SUM(successes), SUM(opportunities) "
        "FROM position_stats "
        f"WHERE stat_name IN ({placeholders}) AND position != 'unknown'"
    )
    params = list(wanted)
    if names:
        sql += " AND name NOT IN (" + ",".join("?" for _ in names) + ")"
        params.extend(names)
    positions = {}
    overall = {}
    try:
        with closing(sqlite3.connect(f"file:{_db_uri(path)}", uri=True)) as connection:
            pool_keys = _limit_pool_keys(connection, limit)
            if pool_keys == []:
                label = limit.get("label") if isinstance(limit, dict) else None
                empty_scope = f"base HUD, {label}, aucune main à cette limite" if label else scope
                result = _empty_population(street, empty_scope)
                _POPULATION_CACHE[key] = result
                return result
            if pool_keys:
                if "pool_key" in _table_columns(connection, "position_stats"):
                    sql += " AND pool_key IN (" + ",".join("?" for _ in pool_keys) + ")"
                    params.extend(pool_keys)
                if isinstance(limit, dict) and limit.get("label"):
                    scope = f"base HUD, {limit['label']}"
            sql += " GROUP BY position, stat_name"
            for position, stat, successes, opportunities in connection.execute(sql, params):
                pair = _valid_pair({"successes": successes, "opportunities": opportunities})
                if pair is None or not isinstance(position, str) or not isinstance(stat, str):
                    continue
                positions.setdefault(position, {})[stat] = pair
                total = overall.get(stat, (0, 0))
                overall[stat] = (total[0] + pair[0], total[1] + pair[1])
    except (OSError, sqlite3.Error):
        return _empty_population(street, scope)
    result = {"street": street, "positions": positions, "all": overall, "scope": scope}
    _POPULATION_CACHE[key] = result
    return result


def format_population(population, positions):
    """Une ligne courte : population des positions encore dans le coup."""
    if not population or not population.get("positions"):
        scope = (population or {}).get("scope") or _POPULATION_SCOPE
        return f"Population indisponible ({scope})."
    street = population.get("street")
    wanted = PREFLOP_STATS if street == "preflop" else STREET_STATS.get(street, ())
    shown = [stat for stat in wanted if stat in {"vpip", "pfr", "three_bet", "flop_cbet",
                                                  "fold_to_flop_cbet", "turn_cbet",
                                                  "fold_to_turn_cbet", "river_cbet",
                                                  "fold_to_river_cbet"}]
    bits = []
    for position in positions:
        cell = population["positions"].get(position) or {}
        parts = []
        for stat in shown:
            pair = cell.get(stat)
            if pair is None:
                continue
            parts.append(f"{stat} {pair[0] / pair[1] * 100:.0f}% (n={pair[1]})")
        if parts:
            bits.append(position + " " + " ".join(parts))
    if not bits:
        return f"Population indisponible ({population['scope']})."
    return "Population " + "; ".join(bits) + f" ({population['scope']})."


def lookup_opponents(opponents, street, db_path=DEFAULT_HUD_DB, room=None,
                     notes_db_path=None, game_format=None, hud_pool=None, limit=None):
    """Retourne les stats HUD et, si room est fourni, les notes Solvia correspondantes.

    `room=None` conserve le comportement historique et ne charge aucune note.
    La base HUD reste ouverte en lecture seule; les notes viennent de leur DB dédiée.
    """
    path = Path(db_path) if db_path else None
    active = [item for item in opponents if not item.get("folded") and item.get("name")]
    if not active:
        return []
    notes_by_name = {}
    auto_by_name = {}
    summary_by_name = {}
    if room is not None:
        try:
            for note_row in notes_for_family(room, game_format, db_path=notes_db_path):
                notes_by_name.setdefault(note_row["name"], []).append(note_row)
            auto_by_name = lookup_auto_observations(
                room, [opponent["name"] for opponent in active],
                game_format=game_format, limit_per_name=8, db_path=notes_db_path,
            )
            summary_by_name = summarize_auto_observations(
                room, [opponent["name"] for opponent in active],
                game_format=game_format, db_path=notes_db_path,
            )
        except (OSError, sqlite3.Error, ValueError):
            notes_by_name = {}
            auto_by_name = {}
            summary_by_name = {}
    if path is None or not path.is_file():
        if room is None and hud_pool is None:
            return []
        return [
            _attach_pool(_attach_note({"name": opponent["name"], "position": opponent["position"],
                                       "hands": 0, "lines": []}, room, notes_by_name, auto_by_name,
                                      game_format, summary_by_name), hud_pool)
            for opponent in active
        ]
    try:
        connection_cm = closing(sqlite3.connect(f"file:{_db_uri(path)}", uri=True))
    except (OSError, sqlite3.Error):
        return []
    rows = []
    try:
        file_stamp = (path.stat().st_mtime_ns, path.stat().st_size)
    except OSError:
        file_stamp = None
    with connection_cm as connection:
        pool_keys = _limit_pool_keys(connection, limit)
        pools = tuple(pool_keys) if isinstance(pool_keys, list) else pool_keys
        for opponent in active:
            cache_key = (str(path), file_stamp, opponent["name"], pools) if file_stamp else None
            if cache_key is not None and cache_key in _PROFILE_CACHE:
                profile = _PROFILE_CACHE[cache_key]
            else:
                try:
                    profile = _load_profile(connection, opponent["name"], pool_keys)
                except (OSError, sqlite3.Error):
                    profile = None
                if cache_key is not None:
                    _PROFILE_CACHE[cache_key] = profile
            if profile is None:
                rows.append(_attach_pool(_attach_note(
                    {"name": opponent["name"], "position": opponent["position"],
                     "hands": 0, "lines": []}, room, notes_by_name, auto_by_name, game_format,
                    summary_by_name,
                ), hud_pool))
                continue
            rows.append(_attach_pool(_attach_note({
                "name": opponent["name"],
                "position": opponent["position"],
                "hands": profile["hands"],
                "lines": _lines(profile, opponent["position"], street),
            }, room, notes_by_name, auto_by_name, game_format, summary_by_name), hud_pool))
    return rows


def _attach_pool(row, hud_pool):
    if hud_pool is not None:
        row["hud_pool"] = hud_pool
    return row


def _attach_note(row, room, notes_by_name, auto_by_name, game_format=None, summary_by_name=None):
    if room is None:
        return row
    notes = notes_by_name.get(row["name"]) or []
    # Note principale (compatibilité) : celle du format exact avant "tous".
    notes = sorted(notes, key=lambda item: (item.get("game_format") == "tous",
                                            item.get("game_format") or ""))
    note = notes[0] if notes else None
    row.update({
        "room": room,
        "note": note["note"] if note else None,
        "note_updated_at": note["updated_at"] if note else None,
        "note_format": note.get("game_format") if note else None,
        "notes": [{"game_format": item.get("game_format"), "note": item["note"],
                   "updated_at": item["updated_at"]} for item in notes],
        "notes_family": game_format,
        "auto_observations": auto_by_name.get(row["name"], []),
        # Agrégat N/M par règle; le prompt le préfère à la liste brute ci-dessus.
        "auto_summary": (summary_by_name or {}).get(row["name"]),
    })
    return row
