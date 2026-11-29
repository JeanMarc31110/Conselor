"""Pool HUD tournoi, séparé de la base HUD cash.

La base HUD existante (``hud_db``) est construite à partir de
``History/Data/Tables`` : uniquement des tables cash « Holdem NL x€/y€ ».
Les historiques de tournoi PMU sont rangés à part, dans
``History/Data/Tournaments``. Ce module les lit en lecture seule et écrit une
base SQLite distincte avec le même schéma (``players`` et ``position_stats``)
pour que ``stats.py`` la lise sans traitement spécial.

Les compteurs suivent les définitions publiées dans le rapport de la base cash
(metadata.report.stat_definitions). Une main incohérente (mises qui ne
correspondent pas au résumé du joueur, action inconnue) est écartée, jamais
corrigée. Le fichier final est écrit à côté puis remplacé de façon atomique.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .game_format import tournament_context_from_title
from .rooms import absolute_path, load_config, room_relative

_ROOT = Path(__file__).resolve().parents[1]
LOG = logging.getLogger("solvia.tournament_hud")
RULE_VERSION = "tournament-hud-v2"
# Un XML modifié depuis moins de QUIET_SECONDS est peut-être encore en écriture.
QUIET_SECONDS = 2.0
MAX_FILE_BYTES = 16 * 1024 * 1024
POOL_SCOPE = "base HUD tournoi PMU, tous tournois confondus"
STREETS = {1: "preflop", 2: "flop", 3: "turn", 4: "river"}
# Même convention que la base cash : en heads-up le donneur est noté SB.
POSITION_LABELS = {
    2: ["SB", "BB"],
    3: ["BTN", "SB", "BB"],
    4: ["BTN", "SB", "BB", "CO"],
    5: ["BTN", "SB", "BB", "HJ", "CO"],
    6: ["BTN", "SB", "BB", "UTG", "HJ", "CO"],
}
for _seat_count in range(7, 11):
    _early = ["UTG", *(f"UTG+{index}" for index in range(1, _seat_count - 5))]
    POSITION_LABELS[_seat_count] = ["BTN", "SB", "BB", *_early, "HJ", "CO"]
STEAL_POSITIONS = {"CO", "BTN", "SB"}


def resolve_tournament_history_dir():
    configured = os.environ.get("SOLVIA_PMU_TOURNAMENT_HISTORY")
    if configured:
        return Path(configured)
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    return local / "PMU Poker" / "data" / "Itemisaest" / "History" / "Data" / "Tournaments"


def resolve_tournament_hud_db():
    """SOLVIA_HUD_DB_TOURNAMENT, puis la room, puis data/pmu/hud_mtt.sqlite3."""
    env = os.environ.get("SOLVIA_HUD_DB_TOURNAMENT")
    if env:
        path = Path(env)
        return path if path.is_absolute() else _ROOT / path
    chosen = room_relative("hud_db_tournament")
    if chosen:
        return absolute_path(chosen)
    relative = "data/pmu/hud_mtt.sqlite3"
    payload = load_config()
    if isinstance(payload.get("hud_db_tournament"), str) and payload["hud_db_tournament"].strip():
        relative = payload["hud_db_tournament"]
    path = Path(relative)
    return path if path.is_absolute() else _ROOT / path


def resolve_jackpot_hud_db():
    """SOLVIA_HUD_DB_JACKPOT, puis la room, puis data/pmu/hud_jackpot.sqlite3."""
    env = os.environ.get("SOLVIA_HUD_DB_JACKPOT")
    if env:
        path = Path(env)
        return path if path.is_absolute() else _ROOT / path
    chosen = room_relative("hud_db_jackpot")
    if chosen:
        return absolute_path(chosen)
    relative = "data/pmu/hud_jackpot.sqlite3"
    payload = load_config()
    if isinstance(payload.get("hud_db_jackpot"), str) and payload["hud_db_jackpot"].strip():
        relative = payload["hud_db_jackpot"]
    path = Path(relative)
    return path if path.is_absolute() else _ROOT / path


def auto_update_enabled():
    """SOLVIA_TOURNAMENT_HUD_AUTO, puis tournament_hud_auto_update de solvia.json; activé par défaut."""
    raw = os.environ.get("SOLVIA_TOURNAMENT_HUD_AUTO")
    if raw is None:
        try:
            payload = json.loads((_ROOT / "solvia.json").read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            payload = None
        raw = payload.get("tournament_hud_auto_update", True) if isinstance(payload, dict) else True
    if isinstance(raw, bool):
        return raw
    return str(raw).strip().lower() not in ("0", "false", "non", "no", "off", "")


class HandRejected(ValueError):
    pass


def _chips(text):
    if not isinstance(text, str) or not text.strip():
        raise HandRejected("missing_amount")
    cleaned = (text.replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
               .replace("€", "").replace("?", ""))
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise HandRejected("invalid_amount") from exc
    if value < 0:
        raise HandRejected("negative_amount")
    return value


def _positions(players, blinds):
    """Positions validées par l'anneau du donneur ET les blindes réellement postées."""
    dealers = [name for name, item in players.items() if item["dealer"]]
    count = len(players)
    if len(dealers) != 1 or count not in POSITION_LABELS:
        return {name: "unknown" for name in players}
    order = sorted(players, key=lambda name: players[name]["seat"])
    offset = order.index(dealers[0])
    order = order[offset:] + order[:offset]
    expected_small = order[0] if count == 2 else order[1]
    expected_big = order[1] if count == 2 else order[2]
    if blinds.get("1") != [expected_small] or not blinds.get("2") or blinds["2"][0] != expected_big:
        return {name: "unknown" for name in players}
    return dict(zip(order, POSITION_LABELS[count]))


class _Counts:
    def __init__(self):
        self.overall = defaultdict(lambda: [0, 0])
        self.positional = defaultdict(lambda: [0, 0])
        self.hands = Counter()
        self.contexts = {}

    def add(self, name, stat, success, context, position):
        self.overall[(name, stat)][0] += int(bool(success))
        self.overall[(name, stat)][1] += 1
        key = (name, context, position, stat)
        self.positional[key][0] += int(bool(success))
        self.positional[key][1] += 1


def _normalize_actions(game, players):
    """Actions en mises totales par street. 23 = total de la street; 3/5/7 = incréments."""
    blinds = defaultdict(list)
    contributed = defaultdict(Decimal)
    streets = {}
    rounds = {}
    for node in game.findall("round"):
        try:
            rounds[int(node.get("no", ""))] = node
        except ValueError:
            raise HandRejected("invalid_round")
    blind_round = rounds.get(0)
    preflop_committed = defaultdict(Decimal)
    big_blind = Decimal(0)
    if blind_round is not None:
        for action in blind_round.findall("action"):
            name, kind = action.get("player"), action.get("type")
            if name not in players:
                raise HandRejected("blind_player_absent")
            amount = _chips(action.get("sum"))
            contributed[name] += amount
            blinds[kind].append(name)
            if kind in ("1", "2"):
                preflop_committed[name] += amount
                if kind == "2":
                    big_blind = max(big_blind, amount)
            elif kind != "15":  # 15 = ante, hors niveau de mise
                raise HandRejected(f"unknown_blind_action_{kind}")
    for number in sorted(key for key in rounds if key in STREETS):
        street = STREETS[number]
        committed = preflop_committed if street == "preflop" else defaultdict(Decimal)
        level = big_blind if street == "preflop" else Decimal(0)
        decisions = []
        for action in rounds[number].findall("action"):
            name, kind = action.get("player"), action.get("type")
            if name not in players:
                raise HandRejected("action_player_absent")
            amount = _chips(action.get("sum") or "0")
            if kind == "0":
                verb = "fold"
            elif kind == "4":
                if committed[name] != level:
                    raise HandRejected("check_facing_bet")
                verb = "check"
            elif kind in ("3", "5", "7", "23"):
                total = amount if kind == "23" else committed[name] + amount
                added = total - committed[name]
                if added <= 0 and kind != "3":
                    raise HandRejected("non_positive_aggression")
                contributed[name] += added
                if total > level:
                    verb = "bet" if level == 0 else "raise"
                    level = total
                else:
                    verb = "call"
                committed[name] = total
            else:
                raise HandRejected(f"unknown_action_{kind}")
            facing = level > committed[name] if verb == "fold" else None
            decisions.append({"player": name, "verb": verb, "facing": facing})
        streets[street] = decisions
    for name, item in players.items():
        if contributed[name] != item["bet"]:
            raise HandRejected("summary_bet_mismatch")
    return streets, blinds


def _count_preflop(decisions, positions, ctx, counts):
    raises = 0
    raisers = []
    voluntary_before = False
    callers_after_raise = 0
    limpers = []
    seen = set()
    faced_one = set()
    faced_two = set()
    steal_rfi = None
    limp_pending = set()
    for item in decisions:
        name, verb = item["player"], item["verb"]
        position = positions[name]
        add = lambda stat, success: counts.add(name, stat, success, ctx[name], position)
        first = name not in seen
        seen.add(name)
        if first:
            if raises == 0 and not voluntary_before and not limpers:
                add("rfi", verb == "raise")
                if position in STEAL_POSITIONS:
                    add("steal", verb == "raise")
            if raises == 0 and position not in ("BB", "unknown"):
                add("limp", verb == "call")
            if raises == 0 and limpers:
                add("isolation_raise", verb == "raise")
            if raises == 1:
                add("cold_call", verb == "call")
                if callers_after_raise >= 1:
                    add("squeeze", verb == "raise")
                if steal_rfi is not None and position in ("SB", "BB") and callers_after_raise == 0:
                    add("fold_to_steal", verb == "fold")
        elif name in limp_pending and raises >= 1:
            limp_pending.discard(name)
            add("limp_fold", verb == "fold")
            add("limp_raise", verb == "raise")
        if raises == 1 and name not in faced_one and (not raisers or raisers[-1] != name):
            faced_one.add(name)
            add("three_bet", verb == "raise")
        if raises == 2 and name not in faced_two and raisers[-1] != name:
            faced_two.add(name)
            add("four_bet", verb == "raise")
            if raisers and raisers[0] == name:
                add("fold_to_three_bet", verb == "fold")
        if raises == 3 and len(raisers) >= 2 and raisers[1] == name and raisers[-1] != name:
            add("fold_to_four_bet", verb == "fold")
        if verb == "raise":
            if raises == 0 and not voluntary_before and not limpers and position in STEAL_POSITIONS:
                steal_rfi = name
            raises += 1
            raisers.append(name)
            callers_after_raise = 0
            voluntary_before = True
        elif verb == "call":
            voluntary_before = True
            if raises == 0:
                limpers.append(name)
                limp_pending.add(name)
            else:
                callers_after_raise += 1
    return raisers[-1] if raisers else None


def _count_postflop(street, decisions, positions, ctx, counts, previous_aggressor,
                    previous_had_aggression, alive):
    bet_made = False
    raised = False
    cbet_by = None
    acted = set()
    checked = set()
    responded = set()
    last_aggressor = None
    aggressor_alive = previous_aggressor in alive
    for item in decisions:
        name, verb = item["player"], item["verb"]
        position = positions[name]
        add = lambda stat, success: counts.add(name, stat, success, ctx[name], position)
        facing = bet_made
        first = name not in acted
        if facing:
            add(f"{street}_raise", verb == "raise")
            add(f"{street}_call", verb == "call")
            add(f"{street}_fold", verb == "fold")
            if name in checked and first is False and f"cr:{name}" not in responded:
                responded.add(f"cr:{name}")
                add(f"{street}_check_raise", verb == "raise")
            if cbet_by is not None and not raised and name != cbet_by and name not in responded:
                responded.add(name)
                add(f"fold_to_{street}_cbet", verb == "fold")
        else:
            add(f"{street}_bet", verb == "bet")
            if first and name == previous_aggressor:
                add(f"{street}_cbet", verb == "bet")
            if (first and aggressor_alive and previous_aggressor is not None
                    and name != previous_aggressor and previous_aggressor not in acted):
                add(f"{street}_donk", verb == "bet")
            if first and street in ("turn", "river") and not previous_had_aggression:
                add(f"{street}_probe", verb == "bet")
        if verb != "fold":
            add(f"{street}_aggression_frequency", verb in ("bet", "raise"))
        if verb == "check":
            checked.add(name)
        if verb == "bet":
            bet_made = True
            last_aggressor = name
            if first and name == previous_aggressor:
                cbet_by = name
        elif verb == "raise":
            bet_made = True
            raised = True
            last_aggressor = name
        elif verb == "fold":
            alive.discard(name)
        acted.add(name)
    return last_aggressor


def _count_hand(game, general, counts):
    players = {}
    for node in game.findall("./general/players/player"):
        name = node.get("name")
        if not name or name in players:
            raise HandRejected("duplicate_or_missing_player")
        try:
            seat = int(node.get("seat"))
        except (TypeError, ValueError) as exc:
            raise HandRejected("invalid_seat") from exc
        players[name] = {"seat": seat, "dealer": node.get("dealer") == "1",
                         "bet": _chips(node.get("bet")), "win": _chips(node.get("win") or "0")}
    if len(players) < 2:
        raise HandRejected("invalid_players")
    streets, blinds = _normalize_actions(game, players)
    if "preflop" not in streets:
        raise HandRejected("missing_preflop")
    positions = _positions(players, blinds)
    size = (general.findtext("tablesize") or "?").strip() or "?"
    ctx = {name: f"{size}max/{len(players)}dealt/{positions[name]}" for name in players}

    preflop = streets["preflop"]
    for name in players:
        own = [item["verb"] for item in preflop if item["player"] == name]
        counts.add(name, "vpip", any(v in ("call", "raise", "bet") for v in own), ctx[name], positions[name])
        counts.add(name, "pfr", "raise" in own, ctx[name], positions[name])
        counts.hands[name] += 1
    aggressor = _count_preflop(preflop, positions, ctx, counts)
    alive = set(players) - {item["player"] for item in preflop if item["verb"] == "fold"}
    flop_seen = set(alive) if "flop" in streets and len(alive) >= 2 else set()
    had_aggression = aggressor is not None
    for street in ("flop", "turn", "river"):
        if street not in streets:
            break
        last = _count_postflop(street, streets[street], positions, ctx, counts, aggressor,
                               had_aggression, alive)
        had_aggression = last is not None
        aggressor = last
    showdown = "river" in streets and len(alive) >= 2
    for name in flop_seen:
        won = players[name]["win"] > 0
        counts.add(name, "wtsd", showdown and name in alive, ctx[name], positions[name])
        counts.add(name, "wwsf", won, ctx[name], positions[name])
        if showdown and name in alive:
            counts.add(name, "wsd", won, ctx[name], positions[name])



class FileNotReady(Exception):
    """XML illisible ou en cours d'écriture : on réessaiera au tick suivant."""


def _file_header(root):
    general = root.find("general")
    if general is None or not general.findtext("tournamentcode"):
        return None, "not_a_tournament_file"
    if not (general.findtext("gametype") or "").startswith("Holdem NL"):
        return None, "unsupported_game_type"
    return general, None


def _count_file(root, owned_elsewhere=frozenset()):
    """Compteurs d'un XML. Les mains déjà comptées dans un autre fichier sont ignorées."""
    general, refusal = _file_header(root)
    result = {"counts": _Counts(), "hands": [], "excluded": Counter(), "refusal": refusal,
              "tournament": None, "structure": None}
    if general is None:
        return result
    name = (general.findtext("tournamentname") or "").strip()
    result["tournament"] = name or "?"
    result["structure"] = tournament_context_from_title(name)["structure"]
    seen = set()
    for game in root.findall("game"):
        code = game.get("gamecode")
        if not code or code in seen or code in owned_elsewhere:
            result["excluded"]["duplicate_or_missing_hand_id"] += 1
            continue
        seen.add(code)
        staged = _Counts()
        try:
            _count_hand(game, general, staged)
        except HandRejected as exc:
            result["excluded"][str(exc)] += 1
            continue
        _merge(result["counts"], staged)
        result["hands"].append(code)
    return result


def _merge(target, staged):
    for key, value in staged.overall.items():
        target.overall[key][0] += value[0]
        target.overall[key][1] += value[1]
    for key, value in staged.positional.items():
        target.positional[key][0] += value[0]
        target.positional[key][1] += value[1]
    target.hands.update(staged.hands)


def collect(history_dir=None):
    """Lit les XML de tournoi et retourne (counts, report) en mémoire. Lecture seule."""
    history_dir = Path(history_dir) if history_dir else resolve_tournament_history_dir()
    counts = _Counts()
    report = {"history_path": str(history_dir), "source_files": 0, "unique_hands": 0,
              "accepted_hands": 0, "excluded": Counter(), "players": 0}
    owned = set()
    for path in sorted(history_dir.glob("*.xml")) if history_dir.is_dir() else []:
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError):
            report["excluded"]["unreadable_xml_file"] += 1
            continue
        result = _count_file(root, owned)
        if result["refusal"]:
            report["excluded"][result["refusal"]] += 1
            continue
        report["source_files"] += 1
        report["accepted_hands"] += len(result["hands"])
        report["excluded"].update(result["excluded"])
        owned.update(result["hands"])
        _merge(counts, result["counts"])
    report["unique_hands"] = report["accepted_hands"] + sum(
        v for k, v in report["excluded"].items()
        if k not in ("unreadable_xml_file", "not_a_tournament_file", "unsupported_game_type",
                     "duplicate_or_missing_hand_id"))
    report["players"] = len(counts.hands)
    report["excluded"] = dict(report["excluded"])
    return counts, report


# --- base incrémentale ------------------------------------------------------

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
    "CREATE TABLE IF NOT EXISTS sources (path TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, "
    "accepted_hands INTEGER);"
    "CREATE TABLE IF NOT EXISTS players (name TEXT PRIMARY KEY, sample_hands INTEGER NOT NULL, "
    "statistics TEXT NOT NULL, data TEXT NOT NULL);"
    "CREATE TABLE IF NOT EXISTS position_stats (name TEXT NOT NULL, context TEXT NOT NULL, "
    "position TEXT NOT NULL, stat_name TEXT NOT NULL, successes INTEGER NOT NULL CHECK(successes >= 0), "
    "opportunities INTEGER NOT NULL CHECK(opportunities >= successes), "
    "PRIMARY KEY (name, context, stat_name));"
    "CREATE INDEX IF NOT EXISTS position_stats_by_name ON position_stats(name, position);"
    # Contributions par fichier : un XML modifié remplace exactement ses propres lignes.
    "CREATE TABLE IF NOT EXISTS file_info (path TEXT PRIMARY KEY, tournament TEXT, structure TEXT, "
    "refusal TEXT);"
    "CREATE TABLE IF NOT EXISTS file_hands (gamecode TEXT PRIMARY KEY, path TEXT NOT NULL);"
    "CREATE INDEX IF NOT EXISTS file_hands_by_path ON file_hands(path);"
    "CREATE TABLE IF NOT EXISTS file_player_hands (path TEXT NOT NULL, name TEXT NOT NULL, "
    "hands INTEGER NOT NULL, PRIMARY KEY (path, name));"
    "CREATE TABLE IF NOT EXISTS file_overall (path TEXT NOT NULL, name TEXT NOT NULL, stat TEXT NOT NULL, "
    "successes INTEGER NOT NULL, opportunities INTEGER NOT NULL, PRIMARY KEY (path, name, stat));"
    "CREATE TABLE IF NOT EXISTS file_position (path TEXT NOT NULL, name TEXT NOT NULL, "
    "context TEXT NOT NULL, position TEXT NOT NULL, stat TEXT NOT NULL, successes INTEGER NOT NULL, "
    "opportunities INTEGER NOT NULL, PRIMARY KEY (path, name, context, stat));"
    "CREATE TABLE IF NOT EXISTS file_excluded (path TEXT NOT NULL, reason TEXT NOT NULL, "
    "count INTEGER NOT NULL, PRIMARY KEY (path, reason));"
)
_FILE_TABLES = ("file_hands", "file_player_hands", "file_overall", "file_position", "file_excluded",
                "file_info")


def _has_incremental_schema(connection):
    names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return "file_overall" in names and "file_info" in names


def _read_ready(path, quiet_s, now_ns):
    """Octets d'un XML stable; FileNotReady s'il bouge, est trop récent ou incomplet."""
    try:
        before = path.stat()
    except OSError as exc:
        raise FileNotReady(f"stat: {exc}") from exc
    if quiet_s and now_ns - before.st_mtime_ns < quiet_s * 1e9:
        raise FileNotReady("modifié à l'instant")
    if before.st_size > MAX_FILE_BYTES:
        raise FileNotReady("fichier trop gros")
    try:
        with path.open("rb") as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
        after = path.stat()
    except OSError as exc:
        raise FileNotReady(f"lecture: {exc}") from exc
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise FileNotReady("modifié pendant la lecture")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise FileNotReady(f"XML incomplet: {exc}") from exc
    return root, after.st_size, after.st_mtime_ns


def _delete_file_rows(connection, key):
    for table in _FILE_TABLES:
        connection.execute(f"DELETE FROM {table} WHERE path=?", (key,))


def _store_file(connection, key, result):
    counts = result["counts"]
    connection.execute("INSERT INTO file_info VALUES (?, ?, ?, ?)",
                       (key, result["tournament"], result["structure"], result["refusal"]))
    connection.executemany("INSERT INTO file_hands VALUES (?, ?)", [(code, key) for code in result["hands"]])
    connection.executemany("INSERT INTO file_player_hands VALUES (?, ?, ?)",
                           [(key, name, hands) for name, hands in counts.hands.items()])
    connection.executemany("INSERT INTO file_overall VALUES (?, ?, ?, ?, ?)",
                           [(key, name, stat, v[0], v[1]) for (name, stat), v in counts.overall.items()])
    connection.executemany(
        "INSERT INTO file_position VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(key, name, context, position, stat, v[0], v[1])
         for (name, context, position, stat), v in counts.positional.items()])
    connection.executemany("INSERT INTO file_excluded VALUES (?, ?, ?)",
                           [(key, reason, n) for reason, n in result["excluded"].items()])


def _rebuild_aggregates(connection, history_dir):
    connection.execute("DELETE FROM players")
    connection.execute("DELETE FROM position_stats")
    statistics = defaultdict(dict)
    for name, stat, successes, opportunities in connection.execute(
            "SELECT name, stat, SUM(successes), SUM(opportunities) FROM file_overall GROUP BY name, stat"):
        statistics[name][stat] = {"successes": successes, "opportunities": opportunities,
                                  "percent": _percent(successes, opportunities)}
    hands = connection.execute(
        "SELECT name, SUM(hands) FROM file_player_hands GROUP BY name").fetchall()
    for name, sample in hands:
        stats = statistics.get(name, {})
        data = {"name": name, "sample_hands": sample, "statistics": stats,
                "game_format": "tournoi", "rule_version": RULE_VERSION}
        connection.execute("INSERT INTO players VALUES (?, ?, ?, ?)",
                           (name, sample, json.dumps(stats, ensure_ascii=False),
                            json.dumps(data, ensure_ascii=False)))
    connection.execute(
        "INSERT INTO position_stats SELECT name, context, MIN(position), stat, SUM(successes), "
        "SUM(opportunities) FROM file_position GROUP BY name, context, stat")
    excluded = dict(connection.execute(
        "SELECT reason, SUM(count) FROM file_excluded GROUP BY reason").fetchall())
    accepted = connection.execute("SELECT COUNT(*) FROM file_hands").fetchone()[0]
    files = connection.execute(
        "SELECT COUNT(*) FROM file_info WHERE refusal IS NULL").fetchone()[0]
    report = {
        "schema_version": 2, "rule_version": RULE_VERSION, "source": "hand_history_tournaments",
        "history_path": str(history_dir), "source_files": files, "accepted_hands": accepted,
        "unique_hands": accepted + sum(v for k, v in excluded.items()
                                       if k != "duplicate_or_missing_hand_id"),
        "excluded": excluded, "players": len(hands),
        "tournaments": dict(connection.execute(
            "SELECT i.tournament, COUNT(h.gamecode) FROM file_info i JOIN file_hands h "
            "ON h.path = i.path GROUP BY i.tournament").fetchall()),
        "structures": dict(connection.execute(
            "SELECT i.structure, COUNT(h.gamecode) FROM file_info i JOIN file_hands h "
            "ON h.path = i.path GROUP BY i.structure").fetchall()),
        "scope": POOL_SCOPE,
        "stat_definitions": "identiques au rapport de la base HUD cash (mêmes noms de stats)",
        "position_rule": "Anneau du donneur validé par SB et BB postées; >6 joueurs ou blindes "
                         "incohérentes -> position unknown; heads-up: donneur noté SB.",
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    connection.execute("INSERT OR REPLACE INTO metadata VALUES ('report', ?)",
                       (json.dumps(report, ensure_ascii=False),))
    connection.execute("INSERT OR REPLACE INTO metadata VALUES ('game_format', 'tournoi')")
    return report


def update_tournament_hud(history_dir=None, output=None, *, full=False, quiet_s=QUIET_SECONDS,
                          max_files=None, budget_s=None, now_ns=None):
    """Met à jour le pool tournoi en ne relisant que les XML nouveaux ou modifiés.

    Toutes les écritures d'un passage sont faites dans UNE transaction SQLite :
    un prompt lit l'état d'avant ou celui d'après, jamais un état partiel.
    Les XML incomplets ou en cours d'écriture sont laissés pour le tick suivant.
    Les contributions d'un XML disparu du dossier sont conservées.
    """
    history_dir = Path(history_dir) if history_dir else resolve_tournament_history_dir()
    output = Path(output) if output else resolve_tournament_hud_db()
    summary = {"changed": 0, "pending": [], "unchanged": 0, "updated": False,
               "full": bool(full), "report": None}
    if not history_dir.is_dir():
        summary["pending"].append(f"dossier absent: {history_dir}")
        return summary
    output.parent.mkdir(parents=True, exist_ok=True)
    now_ns = time.time_ns() if now_ns is None else now_ns
    with closing(sqlite3.connect(output, timeout=10)) as connection:
        if output.stat().st_size and not _has_incremental_schema(connection):
            full = True  # base v1 sans contributions par fichier : reconstruction complète
            summary["full"] = True
        known = {}
        if not full and _has_incremental_schema(connection):
            known = {row[0]: (row[1], row[2])
                     for row in connection.execute("SELECT path, size, mtime_ns FROM sources")}
        candidates = []
        for path in sorted(history_dir.glob("*.xml")):
            try:
                stat = path.stat()
            except OSError:
                continue
            key = str(path.resolve())
            if known.get(key) == (stat.st_size, stat.st_mtime_ns):
                summary["unchanged"] += 1
                continue
            candidates.append((stat.st_mtime_ns, key, path))
        candidates.sort()
        started = time.monotonic()
        ready = []
        for _, key, path in candidates:
            if max_files is not None and len(ready) >= max_files:
                break
            if budget_s is not None and time.monotonic() - started >= budget_s:
                break
            try:
                ready.append((key, *_read_ready(path, quiet_s, now_ns)))
            except FileNotReady as exc:
                summary["pending"].append(f"{path.name}: {exc}")
        if not ready and not full:
            return summary
        connection.execute("BEGIN IMMEDIATE")
        try:
            for statement in filter(None, (part.strip() for part in _SCHEMA.split(";"))):
                connection.execute(statement)
            if full:
                for table in _FILE_TABLES + ("sources",):
                    connection.execute(f"DELETE FROM {table}")
            for key, root, size, mtime_ns in ready:
                _delete_file_rows(connection, key)
                owned = {row[0] for row in connection.execute(
                    "SELECT gamecode FROM file_hands WHERE path != ?", (key,))}
                result = _count_file(root, owned)
                _store_file(connection, key, result)
                connection.execute("INSERT OR REPLACE INTO sources VALUES (?, ?, ?, ?)",
                                   (key, size, mtime_ns, len(result["hands"])))
            summary["report"] = _rebuild_aggregates(connection, history_dir)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
    summary["changed"] = len(ready)
    summary["updated"] = True
    return summary


def build_tournament_hud(history_dir=None, output=None):
    """Reconstruction complète manuelle (python -m solvia hud-tournoi)."""
    summary = update_tournament_hud(history_dir, output, full=True, quiet_s=0)
    report = summary["report"] or {"source_files": 0, "unique_hands": 0, "accepted_hands": 0,
                                   "players": 0, "excluded": {}}
    report = dict(report)
    report["pending"] = summary["pending"]
    return report


def _percent(successes, opportunities):
    return round(100.0 * successes / opportunities, 6) if opportunities else None
