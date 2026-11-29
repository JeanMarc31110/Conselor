"""Faits prudents extraits des historiques terminés PMU, sans modèle.

Le suivi live fait un scan immédiat puis un tick toutes les 45 s. Un tick
parcourt les dossiers Tables (cash) et Tournaments, ouvre au plus 8 fichiers
et travaille au plus 2 s; le premier scan ne prend que les XML modifiées
dans les 36 dernières heures. La fenêtre est réglable par
SOLVIA_AUTO_OBSERVATIONS_LOOKBACK_HOURS ou solvia.json
`auto_observations_lookback_hours`; l'intervalle par
SOLVIA_AUTO_OBSERVATIONS_INTERVAL_S ou `auto_observations_interval_s`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import logging
import os
from pathlib import Path
import queue
import re
import sqlite3
import tempfile
import threading
import time

from .hand_facts import verify_hand_facts
from .player_notes import PROJECT_ROOT, _connect, _ensure_schema, _path, _room
from .pmu_hand_history import HistoryParseError, parse_money, parse_session_xml
from .rooms import current_room
from .site import SITE_PMU, SITE_POKERSTARS

RULE_VERSION = "pmu-auto-v2"
DEFAULT_LOOKBACK_HOURS = 36
DEFAULT_SCAN_INTERVAL_S = 45.0
MAX_FILES_PER_TICK = 8
MAX_SCAN_SECONDS = 2.0
MAX_HISTORY_FILE_BYTES = 16 * 1024 * 1024
PROMPT_OBSERVATION_LIMIT = 8
PROMPT_OBSERVATION_BUDGET_CHARS = 1800
# Résumé agrégé (N fois / M occasions) par adversaire, borné quel que soit l'historique.
PROMPT_OBSERVATION_MAX_RULES_PER_NAME = 4
PROMPT_OBSERVATION_MAX_CHARS_PER_NAME = 340
PROMPT_OBSERVATION_MAX_SHOWN_PER_NAME = 1
LOW_SAMPLE_OPPORTUNITIES = 10
# Libellé et définition des occasions de chaque règle, dans l'ordre d'affichage.
AUTO_RULE_SUMMARY_LABELS = {
    "preflop_open_flop_cbet": "c-bet flop en ouvreur",
    "flop_check_raise": "check-raise flop",
    "preflop_3bet_fold_to_4bet": "fold au 4-bet après 3-bet",
    "river_call_showdown": "call d'une mise river",
}
# Tables anonymes PMU : « Player 3 » est un numéro de siège, pas une identité.
_ANONYMOUS_SEAT = re.compile(r"Player \d+")
TOURNAMENT_HUD_MAX_FILES_PER_TICK = 20
TOURNAMENT_HUD_BUDGET_S = 2.0
LOG = logging.getLogger("solvia.auto_observations")


def _config():
    try:
        payload = json.loads((PROJECT_ROOT / "solvia.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def resolve_history_dir():
    """Historique PMU en XML, source des observations automatiques PMU."""
    configured = os.environ.get("SOLVIA_PMU_HISTORY_DIR")
    if not configured:
        configured = _config().get("pmu_history_dir")
    if isinstance(configured, str) and configured.strip():
        path = Path(configured).expanduser()
        return path if path.is_absolute() else PROJECT_ROOT / path
    local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    return local / "PMU Poker" / "data" / "Itemisaest" / "History" / "Data" / "Tables"


def resolve_lookback_hours():
    raw = os.environ.get("SOLVIA_AUTO_OBSERVATIONS_LOOKBACK_HOURS")
    if raw is None:
        raw = _config().get("auto_observations_lookback_hours", DEFAULT_LOOKBACK_HOURS)
    try:
        value = float(raw)
        return min(168.0, max(1.0, value))
    except (TypeError, ValueError):
        return float(DEFAULT_LOOKBACK_HOURS)


def resolve_scan_interval():
    raw = os.environ.get("SOLVIA_AUTO_OBSERVATIONS_INTERVAL_S")
    if raw is None:
        raw = _config().get("auto_observations_interval_s", DEFAULT_SCAN_INTERVAL_S)
    try:
        value = float(raw)
        return min(3600.0, max(30.0, value))
    except (TypeError, ValueError):
        return DEFAULT_SCAN_INTERVAL_S


def ensure_auto_schema(db_path=None):
    path = _path(db_path)
    # This additive migration backs up any existing non-empty notes DB before its first write.
    _ensure_schema(path)
    connection = _connect(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS auto_observations ("
            "room TEXT NOT NULL, "
            "name TEXT COLLATE BINARY NOT NULL, "
            "gamecode TEXT NOT NULL, "
            "rule_id TEXT NOT NULL, "
            "text TEXT NOT NULL, "
            "observed_at TEXT NOT NULL, "
            "source_file TEXT NOT NULL, "
            "evidence_json TEXT NOT NULL, "
            "rule_version TEXT NOT NULL, "
            "game_format TEXT NOT NULL DEFAULT 'cash', "
            "format_tags TEXT NOT NULL DEFAULT '{}', "
            "PRIMARY KEY (room, name, gamecode, rule_id))"
        )
        columns = {row[1] for row in connection.execute("PRAGMA table_info(auto_observations)")}
        if "game_format" not in columns:
            connection.execute(
                "ALTER TABLE auto_observations ADD COLUMN game_format TEXT NOT NULL DEFAULT 'cash'"
            )
        if "format_tags" not in columns:
            connection.execute(
                "ALTER TABLE auto_observations ADD COLUMN format_tags TEXT NOT NULL DEFAULT '{}'"
            )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS scan_state ("
            "path TEXT PRIMARY KEY, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, "
            "last_gamecode TEXT, updated_at TEXT NOT NULL)"
        )
        state_columns = {row[1] for row in connection.execute("PRAGMA table_info(scan_state)")}
        # Empreinte du dernier passage qui a aussi compté les occasions; un ancien
        # processus ne la met pas à jour, donc le fichier sera relu (idempotent).
        for column in ("opp_size", "opp_mtime_ns"):
            if column not in state_columns:
                connection.execute(f"ALTER TABLE scan_state ADD COLUMN {column} INTEGER")
        # Une ligne par (joueur, main, règle) où la règle pouvait s'observer;
        # occurred=1 si l'observation correspondante a été relevée.
        connection.execute(
            "CREATE TABLE IF NOT EXISTS auto_opportunities ("
            "room TEXT NOT NULL, "
            "name TEXT COLLATE BINARY NOT NULL, "
            "gamecode TEXT NOT NULL, "
            "rule_id TEXT NOT NULL, "
            "occurred INTEGER NOT NULL, "
            "hand_started_at TEXT, "
            "game_format TEXT NOT NULL, "
            "rule_version TEXT NOT NULL, "
            "PRIMARY KEY (room, name, gamecode, rule_id)) WITHOUT ROWID"
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return path


def _action_evidence(*actions):
    return [
        {key: action.get(key) for key in ("round", "street", "player", "type", "action", "sum")}
        for action in actions
    ]


def derive_observations(game):
    """Retourne uniquement les règles versionnées démontrables par actions/cartes observées."""
    if not game.get("complete"):
        return []
    actions = game.get("actions") or []
    players = set(game.get("players") or ())
    by_street = {}
    for action in actions:
        by_street.setdefault(action.get("street"), []).append(action)
    result = []

    def attach_metadata(item):
        evidence = item["evidence"]
        evidence["game_format"] = game.get("game_format", "unknown")
        evidence["format_tags"] = game.get("format_tags") or {}
        big_blind = game.get("big_blind_eur")
        if isinstance(big_blind, Decimal) and big_blind > 0:
            depths = {}
            for name, stack in (game.get("starting_stacks_eur") or {}).items():
                if isinstance(stack, Decimal) and stack >= 0:
                    depths[name] = float((stack / big_blind).quantize(Decimal("0.01")))
            if depths:
                evidence["starting_depth_bb"] = depths
        item["game_format"] = game.get("game_format", "unknown")
        item["format_tags"] = game.get("format_tags") or {}
        return item

    preflop = by_street.get("preflop", [])
    raises = [action for action in preflop if action.get("type") == "23"]
    if len(raises) >= 3:
        three_bettor = raises[1].get("player")
        four_bettor = raises[2].get("player")
        after_fourbet = preflop[preflop.index(raises[2]) + 1:]
        fold = None
        for action in after_fourbet:
            if action.get("type") in {"7", "23"}:
                break
            if action.get("player") == three_bettor and action.get("type") == "0":
                fold = action
                break
        if three_bettor in players and four_bettor != three_bettor and fold is not None:
            result.append(attach_metadata({
                "name": three_bettor,
                "rule_id": "preflop_3bet_fold_to_4bet",
                "text": "3-bet préflop puis fold face au 4-bet",
                "evidence": {"actions": _action_evidence(raises[0], raises[1], raises[2], fold)},
            }))

    flop = by_street.get("flop", [])
    if len(game.get("board") or []) >= 3:
        opener = next((action.get("player") for action in raises if action.get("player") in players), None)
        first_flop_aggression = next(
            (action for action in flop if action.get("type") in {"5", "7", "23"}), None
        )
        if (opener and first_flop_aggression is not None
                and first_flop_aggression.get("player") == opener
                and first_flop_aggression.get("type") == "5"):
            result.append(attach_metadata({
                "name": opener,
                "rule_id": "preflop_open_flop_cbet",
                "text": "open-raise préflop puis c-bet flop",
                "evidence": {"actions": _action_evidence(
                    next(action for action in raises if action.get("player") == opener),
                    first_flop_aggression,
                )},
            }))

        for raise_index, raise_action in enumerate(flop):
            if raise_action.get("type") != "23":
                continue
            raiser = raise_action.get("player")
            prior_bet_index = next(
                (index for index in range(raise_index - 1, -1, -1)
                 if flop[index].get("type") == "5" and flop[index].get("player") != raiser),
                None,
            )
            if prior_bet_index is None:
                continue
            check_index = next(
                (index for index in range(prior_bet_index - 1, -1, -1)
                 if flop[index].get("type") == "4" and flop[index].get("player") == raiser),
                None,
            )
            intervening_aggression = any(
                action.get("type") in {"5", "7", "23"}
                for action in flop[prior_bet_index + 1:raise_index]
            )
            if check_index is not None and not intervening_aggression:
                result.append(attach_metadata({
                    "name": raiser,
                    "rule_id": "flop_check_raise",
                    "text": "check-raise flop",
                    "evidence": {"actions": _action_evidence(
                        flop[check_index], flop[prior_bet_index], raise_action,
                    )},
                }))
                break

    river = by_street.get("river", [])
    big_blind = game.get("big_blind_eur")
    if len(game.get("board") or []) == 5 and isinstance(big_blind, Decimal) and big_blind > 0:
        for call in river:
            if call.get("type") != "3" or call.get("player") not in players:
                continue
            amount_eur = parse_money(call.get("sum"))
            if amount_eur is None:
                continue
            amount_bb = (amount_eur / big_blind).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            amount_text = format(amount_bb.normalize(), "f").replace(".", ",")
            text = f"call river {amount_text} BB"
            shown = list((game.get("pockets") or {}).get(call["player"]) or ())
            cards_text = " ".join(shown)
            evidence = {
                "actions": _action_evidence(call),
                "board": list(game.get("board") or ()),
            }
            if len(shown) == 2:
                text += f"; montré {cards_text}"
                facts = verify_hand_facts(shown, game["board"], "river")
                if facts.get("available"):
                    text += f" ({facts['description']})"
                evidence["shown_cards"] = shown
                if facts.get("available"):
                    evidence["hand_facts"] = {
                        "category": facts["category"],
                        "description": facts["description"],
                        "best_five": facts["best_five"],
                    }
            result.append(attach_metadata({
                "name": call["player"],
                "rule_id": "river_call_showdown",
                "text": text,
                "evidence": evidence,
            }))
    return result


def is_anonymous_seat(name):
    return isinstance(name, str) and _ANONYMOUS_SEAT.fullmatch(name.strip()) is not None


def _opportunity_keys(game):
    """(joueur, règle) pour chaque règle qui pouvait s'observer dans cette main."""
    if not game.get("complete"):
        return set()
    players = set(game.get("players") or ())
    by_street = {}
    for action in game.get("actions") or []:
        by_street.setdefault(action.get("street"), []).append(action)
    aggressive = {"5", "7", "23"}
    found = set()

    preflop = by_street.get("preflop", [])
    raises = [action for action in preflop if action.get("type") == "23"]
    if len(raises) >= 3:
        three_bettor = raises[1].get("player")
        four_bettor = raises[2].get("player")
        if three_bettor in players and four_bettor != three_bettor:
            for action in preflop[preflop.index(raises[2]) + 1:]:
                if action.get("player") == three_bettor:
                    found.add((three_bettor, "preflop_3bet_fold_to_4bet"))
                    break
                if action.get("type") in {"7", "23"}:
                    break

    board = game.get("board") or []
    flop = by_street.get("flop", [])
    if len(board) >= 3:
        opener = next((action.get("player") for action in raises if action.get("player") in players), None)
        if opener:
            for action in flop:
                if action.get("player") == opener:
                    found.add((opener, "preflop_open_flop_cbet"))
                    break
                if action.get("type") in aggressive:
                    break
        for name in players:
            check = next((index for index, action in enumerate(flop)
                          if action.get("player") == name and action.get("type") == "4"), None)
            if check is None:
                continue
            bet = None
            for index in range(check + 1, len(flop)):
                if flop[index].get("type") in aggressive:
                    if flop[index].get("type") == "5" and flop[index].get("player") != name:
                        bet = index
                    break
            if bet is None:
                continue
            for action in flop[bet + 1:]:
                if action.get("player") == name:
                    found.add((name, "flop_check_raise"))
                    break
                if action.get("type") in aggressive:
                    break

    big_blind = game.get("big_blind_eur")
    if len(board) == 5 and isinstance(big_blind, Decimal) and big_blind > 0:
        river = by_street.get("river", [])
        for name in players:
            faced = False
            for action in river:
                if action.get("player") == name:
                    if faced and action.get("type") in {"0", "3", "7", "23"}:
                        found.add((name, "river_call_showdown"))
                        break
                elif action.get("type") in aggressive:
                    faced = True
    return found


def derive_opportunities(game, observations=None):
    """[(joueur, règle, observé)] : M occasions dont N observées, N <= M par construction."""
    if not game.get("complete"):
        return []
    if observations is None:
        observations = derive_observations(game)
    hits = {(item["name"], item["rule_id"]) for item in observations}
    keys = _opportunity_keys(game) | hits
    return [(name, rule_id, (name, rule_id) in hits)
            for name, rule_id in sorted(keys) if not is_anonymous_seat(name)]


def _observed_at():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _commit_file(path, size, mtime_ns, games, db_path, room=SITE_PMU):
    database = ensure_auto_schema(db_path)
    source_file = str(Path(path).resolve())
    observed_at = _observed_at()
    complete_games = [game for game in games if game.get("complete")]
    last_gamecode = complete_games[-1]["gamecode"] if complete_games else None
    records = []
    opportunities = []
    for game in complete_games:
        observations = [item for item in derive_observations(game) if not is_anonymous_seat(item["name"])]
        started = str(game["startdate"]) if game.get("startdate") else None
        for item in observations:
            evidence = dict(item["evidence"])
            if started:
                evidence["hand_started_at"] = started
            records.append((
                room, item["name"], game["gamecode"], item["rule_id"], item["text"],
                observed_at, source_file,
                json.dumps(evidence, ensure_ascii=False, sort_keys=True), RULE_VERSION,
                item["game_format"],
                json.dumps(item["format_tags"], ensure_ascii=False, sort_keys=True),
            ))
        for name, rule_id, occurred in derive_opportunities(game, observations):
            opportunities.append((
                room, name, game["gamecode"], rule_id, int(occurred), started,
                game.get("game_format", "unknown"), RULE_VERSION,
            ))
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        before = connection.total_changes
        connection.executemany(
            "INSERT OR IGNORE INTO auto_observations "
            "(room, name, gamecode, rule_id, text, observed_at, source_file, evidence_json, rule_version, "
            "game_format, format_tags) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            records,
        )
        inserted = connection.total_changes - before
        connection.executemany(
            "INSERT OR IGNORE INTO auto_opportunities "
            "(room, name, gamecode, rule_id, occurred, hand_started_at, game_format, rule_version) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            opportunities,
        )
        connection.execute(
            "INSERT INTO scan_state(path, size, mtime_ns, last_gamecode, updated_at, opp_size, opp_mtime_ns) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(path) DO UPDATE SET size=excluded.size, "
            "mtime_ns=excluded.mtime_ns, last_gamecode=excluded.last_gamecode, updated_at=excluded.updated_at, "
            "opp_size=excluded.opp_size, opp_mtime_ns=excluded.opp_mtime_ns",
            (source_file, size, mtime_ns, last_gamecode, observed_at, size, mtime_ns),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return len(complete_games), inserted, last_gamecode


def _save_skipped_file(path, size, mtime_ns, db_path):
    database = ensure_auto_schema(db_path)
    now = _observed_at()
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "INSERT INTO scan_state(path, size, mtime_ns, last_gamecode, updated_at, opp_size, opp_mtime_ns) "
            "VALUES (?, ?, ?, NULL, ?, ?, ?) ON CONFLICT(path) DO UPDATE SET size=excluded.size, "
            "mtime_ns=excluded.mtime_ns, last_gamecode=NULL, updated_at=excluded.updated_at, "
            "opp_size=excluded.opp_size, opp_mtime_ns=excluded.opp_mtime_ns",
            (str(Path(path).resolve()), size, mtime_ns, now, size, mtime_ns),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def scan_history(history_dir=None, *, db_path=None, lookback_hours=None,
                 max_files=MAX_FILES_PER_TICK, budget_s=MAX_SCAN_SECONDS,
                 room=None):
    """Scanne uniquement les sessions XML PMU, jamais les historiques Stars."""
    selected_room = _room(room or current_room() or SITE_PMU)
    if selected_room != SITE_PMU:
        return {"files_scanned": 0, "files_skipped": 0, "games_complete": 0,
                "observations_inserted": 0,
                "errors": ["scan_history XML réservé à PMU; PokerStars utilise son importeur dédié"]}
    root = Path(history_dir) if history_dir is not None else resolve_history_dir()
    database = ensure_auto_schema(db_path)
    summary = {"files_scanned": 0, "files_skipped": 0, "games_complete": 0,
               "observations_inserted": 0, "errors": []}
    if not root.is_dir():
        return summary
    hours = resolve_lookback_hours() if lookback_hours is None else float(lookback_hours)
    cutoff_ns = time.time_ns() - int(hours * 3600 * 1_000_000_000)
    connection = _connect(database)
    try:
        previous = {
            row[0]: (row[1], row[2], row[3], row[4])
            for row in connection.execute("SELECT path, size, mtime_ns, opp_size, opp_mtime_ns FROM scan_state")
        }
    finally:
        connection.close()
    changed = []
    try:
        candidates = list(root.glob("*.xml"))
    except OSError as exc:
        summary["errors"].append(str(exc))
        return summary
    for path in candidates:
        try:
            stat = path.stat()
        except OSError:
            summary["files_skipped"] += 1
            continue
        if stat.st_mtime_ns < cutoff_ns:
            continue
        key = str(path.resolve())
        stamp = (stat.st_size, stat.st_mtime_ns)
        if previous.get(key) != stamp + stamp:
            changed.append((stat.st_mtime_ns, key, path, stat.st_size))
    changed.sort(key=lambda item: (item[0], item[1]))
    started = time.monotonic()
    for _, key, path, expected_size in changed:
        if summary["files_scanned"] + summary["files_skipped"] >= max_files:
            break
        if time.monotonic() - started >= budget_s:
            break
        try:
            before = path.stat()
            if before.st_size > MAX_HISTORY_FILE_BYTES:
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns):
                    _save_skipped_file(path, after.st_size, after.st_mtime_ns, database)
                    summary["files_skipped"] += 1
                else:
                    summary["files_skipped"] += 1
                continue
            with path.open("rb") as handle:
                data = handle.read(MAX_HISTORY_FILE_BYTES + 1)
            after = path.stat()
        except OSError:
            summary["files_skipped"] += 1
            continue
        if len(data) > MAX_HISTORY_FILE_BYTES:
            _save_skipped_file(path, after.st_size, after.st_mtime_ns, database)
            summary["files_skipped"] += 1
            continue
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            summary["files_skipped"] += 1
            continue
        try:
            games = parse_session_xml(data)
        except HistoryParseError as exc:
            summary["files_skipped"] += 1
            summary["errors"].append(f"{path.name}: {exc}")
            continue
        try:
            complete_count, inserted, _ = _commit_file(
                path, after.st_size, after.st_mtime_ns, games, database, room=SITE_PMU,
            )
        except (OSError, sqlite3.Error) as exc:
            summary["files_skipped"] += 1
            summary["errors"].append(f"{path.name}: {exc}")
            continue
        summary["files_scanned"] += 1
        summary["games_complete"] += complete_count
        summary["observations_inserted"] += inserted
    return summary


def resolve_tournament_history_dir():
    return resolve_history_dir().parent / "Tournaments"


def resolve_live_history_dirs(room=None):
    """Retourne uniquement les dossiers d'historiques de la room demandée."""
    selected_room = _room(room or current_room() or SITE_PMU)
    if selected_room == SITE_POKERSTARS:
        from .stars_hand_history import history_dirs
        return history_dirs()
    tables = resolve_history_dir()
    tourneys = resolve_tournament_history_dir()
    dirs = [tables]
    if tourneys.resolve() != tables.resolve():
        dirs.append(tourneys)
    return dirs


def scan_live_histories(*, db_path=None, lookback_hours=None,
                        history_dirs=None, max_files=MAX_FILES_PER_TICK,
                        budget_s=MAX_SCAN_SECONDS, room=None):
    """Scanne une room : XML PMU vers notes PMU, HH Stars vers HUD Stars."""
    selected_room = _room(room or current_room() or SITE_PMU)
    if selected_room == SITE_POKERSTARS:
        from .stars_hand_history import database_for, import_directory
        imported = 0
        errors = []
        destinations = {kind: database_for(kind) for kind in ("cash", "mtt", "jackpot")}
        for root_dir in history_dirs or resolve_live_history_dirs(selected_room):
            try:
                imported += import_directory(root_dir, destinations=destinations)
            except (OSError, sqlite3.Error, ValueError) as exc:
                errors.append(f"{root_dir}: {exc}")
        return {"files_scanned": 0, "files_skipped": 0, "games_complete": imported,
                "observations_inserted": 0, "errors": errors,
                "room": SITE_POKERSTARS, "destination": "hud_pokerstars"}

    merged = {"files_scanned": 0, "files_skipped": 0, "games_complete": 0,
              "observations_inserted": 0, "errors": [], "room": SITE_PMU,
              "destination": "notes_pmu"}
    remaining_files = max_files
    started = time.monotonic()
    for root_dir in history_dirs or resolve_live_history_dirs(SITE_PMU):
        leftover = budget_s - (time.monotonic() - started)
        if remaining_files <= 0 or leftover <= 0:
            break
        part = scan_history(
            root_dir, db_path=db_path, lookback_hours=lookback_hours,
            max_files=remaining_files, budget_s=leftover, room=SITE_PMU,
        )
        for key in ("files_scanned", "files_skipped", "games_complete", "observations_inserted"):
            merged[key] += part.get(key, 0)
        merged["errors"].extend(part.get("errors") or [])
        remaining_files -= part.get("files_scanned", 0) + part.get("files_skipped", 0)
    return merged


def backup_notes_db(db_path=None, backup_dir=None, label="backfill"):
    """Copie cohérente (API backup SQLite) dans %TEMP% par défaut; None si pas de base."""
    database = _path(db_path)
    if not database.is_file():
        return None
    target_dir = Path(backup_dir) if backup_dir is not None else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = target_dir / f"solvia_player_notes_before_{label}_{stamp}.sqlite3"
    source = sqlite3.connect(database, timeout=10)
    try:
        destination = sqlite3.connect(backup)
        try:
            source.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()
    return backup


def backfill_history(history_dirs=None, *, db_path=None, backup_dir=None, pause_s=0.02, progress=None):
    """Rattrapage complet et idempotent de tout l'historique PMU (tables et tournois).

    Sauvegarde d'abord la base, puis une courte transaction par fichier
    (INSERT OR IGNORE, même clé que le suivi live) avec une pause entre deux
    fichiers pour ne pas bloquer Solvia. Les fichiers déjà traités avec
    occasions et inchangés sont sautés; un fichier en cours d'écriture est
    laissé au suivi live. Les notes manuelles ne sont jamais touchées.
    """
    roots = [Path(item) for item in history_dirs] if history_dirs else [
        resolve_history_dir(), resolve_tournament_history_dir(),
    ]
    database = ensure_auto_schema(db_path)
    summary = {"backup": None, "files_seen": 0, "files_scanned": 0, "files_unchanged": 0,
               "files_skipped": 0, "games_complete": 0, "observations_inserted": 0,
               "opportunities_inserted": 0, "errors": []}
    backup = backup_notes_db(database, backup_dir, "backfill")
    summary["backup"] = str(backup) if backup else None
    connection = _connect(database)
    try:
        previous = {
            row[0]: (row[1], row[2], row[3], row[4])
            for row in connection.execute("SELECT path, size, mtime_ns, opp_size, opp_mtime_ns FROM scan_state")
        }
    finally:
        connection.close()
    paths = []
    for root in roots:
        if root.is_dir():
            paths.extend(sorted(root.glob("*.xml")))
    for index, path in enumerate(paths):
        summary["files_seen"] += 1
        try:
            before = path.stat()
            stamp = (before.st_size, before.st_mtime_ns)
            if previous.get(str(path.resolve())) == stamp + stamp:
                summary["files_unchanged"] += 1
                continue
            if before.st_size > MAX_HISTORY_FILE_BYTES:
                summary["files_skipped"] += 1
                summary["errors"].append(f"{path.name}: trop gros")
                continue
            data = path.read_bytes()
            after = path.stat()
        except OSError as exc:
            summary["files_skipped"] += 1
            summary["errors"].append(f"{path.name}: {exc}")
            continue
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            summary["files_skipped"] += 1
            continue
        try:
            games = parse_session_xml(data)
        except HistoryParseError as exc:
            summary["files_skipped"] += 1
            summary["errors"].append(f"{path.name}: {exc}")
            continue
        try:
            connection = _connect(database)
            try:
                opp_before = connection.execute("SELECT COUNT(*) FROM auto_opportunities").fetchone()[0]
            finally:
                connection.close()
            complete_count, inserted, _ = _commit_file(
                path, after.st_size, after.st_mtime_ns, games, database, room=SITE_PMU,
            )
            connection = _connect(database)
            try:
                opp_after = connection.execute("SELECT COUNT(*) FROM auto_opportunities").fetchone()[0]
            finally:
                connection.close()
        except (OSError, sqlite3.Error) as exc:
            summary["files_skipped"] += 1
            summary["errors"].append(f"{path.name}: {exc}")
            continue
        summary["files_scanned"] += 1
        summary["games_complete"] += complete_count
        summary["observations_inserted"] += inserted
        summary["opportunities_inserted"] += opp_after - opp_before
        if progress is not None:
            progress(index + 1, len(paths), summary)
        if pause_s:
            time.sleep(pause_s)
    return summary


def _format_by_gamecode(source_file, cache):
    """gamecode -> (game_format, format_tags) relu dans la XML source, ou None."""
    if source_file in cache:
        return cache[source_file]
    result = None
    try:
        path = Path(source_file)
        if path.is_file() and path.stat().st_size <= MAX_HISTORY_FILE_BYTES:
            games = parse_session_xml(path.read_bytes())
            result = {game["gamecode"]: (game.get("game_format") or "unknown", game.get("format_tags") or {})
                      for game in games}
    except (OSError, HistoryParseError):
        result = None
    cache[source_file] = result
    return result


def reclassify_unknown_formats(db_path=None, *, backup_dir=None, target_formats=("cash",)):
    """Migration idempotente : les observations auto enregistrées en format
    « unknown » (bug de lecture du gametype au niveau session/general) sont
    reclassées d'après leur XML source réelle, seulement si celle-ci donne un
    format de target_formats. Les notes manuelles ne sont jamais touchées.
    Sauvegarde SQLite (dans %TEMP% par défaut) avant toute écriture.
    """
    database = _path(db_path)
    summary = {"candidates": 0, "reclassified": 0, "by_format": {}, "unresolved": 0, "backup": None}
    if not database.is_file():
        return summary
    connection = _connect(database)
    try:
        try:
            rows = connection.execute(
                "SELECT room, name, gamecode, rule_id, source_file, evidence_json FROM auto_observations "
                "WHERE game_format='unknown'"
            ).fetchall()
        except sqlite3.OperationalError:
            return summary
    finally:
        connection.close()
    summary["candidates"] = len(rows)
    cache, updates = {}, []
    for room, name, gamecode, rule_id, source_file, evidence_json in rows:
        formats = _format_by_gamecode(source_file, cache)
        found = formats.get(gamecode) if formats else None
        if not found or found[0] not in target_formats:
            summary["unresolved"] += 1
            continue
        game_format, tags = found
        try:
            evidence = json.loads(evidence_json)
        except (TypeError, ValueError):
            evidence = None
        if isinstance(evidence, dict):
            evidence["game_format"] = game_format
            evidence["format_tags"] = tags
            evidence_json = json.dumps(evidence, ensure_ascii=False, sort_keys=True)
        updates.append((game_format, json.dumps(tags, ensure_ascii=False, sort_keys=True), evidence_json,
                        room, name, gamecode, rule_id))
        summary["by_format"][game_format] = summary["by_format"].get(game_format, 0) + 1
    if not updates:
        return summary
    target_dir = Path(backup_dir) if backup_dir is not None else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = target_dir / f"solvia_player_notes_before_reclassify_{stamp}.sqlite3"
    source = sqlite3.connect(database)
    try:
        destination = sqlite3.connect(backup)
        try:
            source.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()
    summary["backup"] = str(backup)
    connection = _connect(database)
    try:
        connection.execute("BEGIN IMMEDIATE")
        before = connection.total_changes
        connection.executemany(
            "UPDATE auto_observations SET game_format=?, format_tags=?, evidence_json=? "
            "WHERE room=? AND name=? COLLATE BINARY AND gamecode=? AND rule_id=? AND game_format='unknown'",
            updates,
        )
        summary["reclassified"] = connection.total_changes - before
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return summary


def list_auto_observations(room=None, name=None, *, game_format=None, limit=100, db_path=None):
    selected_room = _room(room) if room is not None else None
    selected_name = name.strip() if isinstance(name, str) else name
    database = _path(db_path)
    if not database.is_file() or is_anonymous_seat(selected_name):
        return []
    sql = (
        "SELECT room, name, gamecode, rule_id, text, observed_at, source_file, "
        "evidence_json, rule_version, game_format, format_tags FROM auto_observations"
    )
    clauses, params = [], []
    if selected_room is not None:
        clauses.append("room=?")
        params.append(selected_room)
    if selected_name is not None:
        clauses.append("name=? COLLATE BINARY")
        params.append(selected_name)
    if game_format is not None:
        clauses.append("game_format=?")
        params.append(game_format)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY observed_at DESC, gamecode DESC, name COLLATE BINARY LIMIT ?"
    params.append(max(0, int(limit)))
    # Prompt lookup and the CLI listing are read-only; only the scanner migrates.
    connection = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return [dict(zip(("room", "name", "gamecode", "rule_id", "text", "observed_at",
                          "source_file", "evidence_json", "rule_version", "game_format", "format_tags"), row))
                for row in connection.execute(sql, params)]
    except sqlite3.OperationalError as exc:
        message = str(exc).lower()
        if "no such table: auto_observations" in message or "no such column: game_format" in message:
            return []
        raise
    finally:
        connection.close()


def lookup_auto_observations(room, names, *, game_format=None, limit_per_name=8, db_path=None):
    selected_room = _room(room)
    result = {}
    for name in names:
        if isinstance(name, str) and name:
            result[name] = list_auto_observations(
                selected_room, name, game_format=game_format,
                limit=limit_per_name, db_path=db_path,
            )
    return result


def _read_only(database):
    return sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)


def summarize_auto_observations(room, names, *, game_format=None, db_path=None,
                                shown_per_name=PROMPT_OBSERVATION_MAX_SHOWN_PER_NAME):
    """Agrégat par joueur et règle : N fois observé sur M occasions, dates des mains.

    Lecture seule, une requête GROUP BY par joueur : la taille du résultat ne
    dépend pas du volume d'historique. Les sièges anonymes sont ignorés.
    """
    selected_room = _room(room)
    database = _path(db_path)
    wanted = [name for name in dict.fromkeys(names or ())
              if isinstance(name, str) and name and not is_anonymous_seat(name)]
    result = {}
    if not wanted or not database.is_file():
        return result
    connection = _read_only(database)
    try:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "auto_observations" not in tables:
            return result
        has_opportunities = "auto_opportunities" in tables
        format_clause = " AND game_format=?" if game_format is not None else ""
        for name in wanted:
            params = [selected_room, name] + ([game_format] if game_format is not None else [])
            entries = {}
            if has_opportunities:
                for fmt, rule_id, total, hits, first, last, last_hit in connection.execute(
                    "SELECT game_format, rule_id, COUNT(*), SUM(occurred), MIN(hand_started_at), "
                    "MAX(hand_started_at), MAX(CASE WHEN occurred=1 THEN hand_started_at END) "
                    "FROM auto_opportunities WHERE room=? AND name=? COLLATE BINARY" + format_clause +
                    " GROUP BY game_format, rule_id", params,
                ):
                    entries[(fmt, rule_id)] = {
                        "game_format": fmt, "rule_id": rule_id, "hits": int(hits or 0),
                        "opportunities": int(total), "first_hand_at": first, "last_hand_at": last,
                        "last_hit_at": last_hit,
                    }
            for fmt, rule_id, hits, last_seen in connection.execute(
                "SELECT game_format, rule_id, COUNT(*), MAX(observed_at) FROM auto_observations "
                "WHERE room=? AND name=? COLLATE BINARY" + format_clause + " GROUP BY game_format, rule_id",
                params,
            ):
                # Observations sans occasions comptées (anciennes lignes) : N seul, sans M inventé.
                entries.setdefault((fmt, rule_id), {
                    "game_format": fmt, "rule_id": rule_id, "hits": int(hits), "opportunities": None,
                    "first_hand_at": None, "last_hand_at": None, "last_hit_at": None,
                    "last_observed_at": last_seen,
                })
            shown = []
            if shown_per_name > 0:
                if has_opportunities:
                    sql = (
                        "SELECT a.game_format, a.text, a.gamecode, o.hand_started_at, a.observed_at "
                        "FROM auto_observations a LEFT JOIN auto_opportunities o ON o.room=a.room "
                        "AND o.name=a.name AND o.gamecode=a.gamecode AND o.rule_id=a.rule_id "
                    )
                else:
                    sql = ("SELECT a.game_format, a.text, a.gamecode, NULL, a.observed_at "
                           "FROM auto_observations a ")
                sql += ("WHERE a.room=? AND a.name=? COLLATE BINARY AND a.rule_id='river_call_showdown' "
                        "AND a.text LIKE '%montré%'" + format_clause.replace("game_format", "a.game_format") +
                        " ORDER BY a.game_format, CAST(a.gamecode AS INTEGER) DESC")
                per_format = {}
                for fmt, text, gamecode, started, observed in connection.execute(sql, params):
                    if per_format.get(fmt, 0) >= shown_per_name:
                        continue
                    per_format[fmt] = per_format.get(fmt, 0) + 1
                    shown.append({"game_format": fmt, "text": text, "gamecode": gamecode,
                                  "hand_started_at": started, "observed_at": observed})
            if entries or shown:
                result[name] = {"entries": list(entries.values()), "shown": shown}
    except sqlite3.OperationalError as exc:
        if "no such column" in str(exc).lower():
            return {}
        raise
    finally:
        connection.close()
    return result


def default_tournament_updater(should_update=None):
    """Mise à jour du pool HUD tournoi PMU, jamais sur la base PokerStars.

    Si should_update est fourni, l'actualisation attend une table MTT active
    explicitement détectée.
    """
    from .rooms import current_room
    if current_room() == "pokerstars":
        return None
    from .tournament_hud import auto_update_enabled, update_tournament_hud
    if not auto_update_enabled():
        return None

    def run():
        if should_update is not None and not should_update():
            return {"updated": False, "skipped": "aucune table MTT active"}
        from .stats import invalidate_population_cache
        result = update_tournament_hud(max_files=TOURNAMENT_HUD_MAX_FILES_PER_TICK,
                                       budget_s=TOURNAMENT_HUD_BUDGET_S)
        if result.get("updated"):
            invalidate_population_cache()
        return result
    return run


class AutoObservationService:
    """Un worker daemon à file bornée; les scans ne bloquent jamais le conseil.

    Au même tick (45 s et fin de main), le scan des notes parcourt les
    historiques cash et tournoi, et il met aussi à jour le pool HUD tournoi,
    sauf si tournament_hud_auto_update vaut false. Avec un scanner injecté
    (tests), la mise à jour tournoi n'est active que si elle est fournie.
    """

    def __init__(self, *, history_dir=None, db_path=None, interval_s=None,
                 lookback_hours=None, scanner=None, tournament_updater="default",
                 tournament_update_allowed=None):
        self.history_dir = Path(history_dir) if history_dir is not None else resolve_history_dir()
        self.db_path = _path(db_path)
        self.interval_s = resolve_scan_interval() if interval_s is None else max(0.01, interval_s)
        self.lookback_hours = resolve_lookback_hours() if lookback_hours is None else lookback_hours
        self._scanner_is_default = scanner is None
        self.last_reclassify = None
        if scanner is not None:
            self._scanner = scanner
        elif history_dir is not None:
            self._scanner = lambda: scan_history(
                self.history_dir, db_path=self.db_path, lookback_hours=self.lookback_hours,
            )
        else:
            self._scanner = lambda: scan_live_histories(
                db_path=self.db_path, lookback_hours=self.lookback_hours,
            )
        if tournament_updater == "default":
            tournament_updater = (
                default_tournament_updater(should_update=tournament_update_allowed)
                if scanner is None else None
            )
        self._tournament_updater = tournament_updater
        self._queue = queue.Queue(maxsize=1)
        self._stop = threading.Event()
        self._thread = None
        self.last_result = None
        self.last_error = None
        self.last_tournament_result = None
        self.last_tournament_error = None

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="solvia-room-history-import", daemon=True,
        )
        self._thread.start()
        self.request_scan()

    def request_scan(self):
        if self._stop.is_set():
            return False
        try:
            self._queue.put_nowait(True)
            return True
        except queue.Full:
            return False

    def _run(self):
        if self._scanner_is_default:
            try:  # rattrapage unique des observations restées en format inconnu
                self.last_reclassify = reclassify_unknown_formats(self.db_path)
            except Exception as exc:  # jamais fatal pour le conseil
                self.last_reclassify = {"error": f"{type(exc).__name__}: {exc}"}
                LOG.warning("reclassement des formats en échec: %s", self.last_reclassify["error"])
        while not self._stop.is_set():
            try:
                self._queue.get(timeout=self.interval_s)
            except queue.Empty:
                pass
            if self._stop.is_set():
                break
            try:
                self.last_result = self._scanner()
                self.last_error = None
            except Exception as exc:  # worker survives a transient file/SQLite error
                self.last_error = f"{type(exc).__name__}: {exc}"
            if self._tournament_updater is not None and not self._stop.is_set():
                try:
                    self.last_tournament_result = self._tournament_updater()
                    self.last_tournament_error = None
                except Exception as exc:  # jamais fatal : on réessaie au tick suivant
                    self.last_tournament_error = f"{type(exc).__name__}: {exc}"
                    LOG.warning("mise à jour HUD tournoi en échec: %s", self.last_tournament_error)

    def close(self, timeout=2.0):
        self._stop.set()
        try:
            self._queue.put_nowait(False)
        except queue.Full:
            pass
        if self._thread is not None:
            self._thread.join(timeout=max(0.0, timeout))


__all__ = [
    "AUTO_RULE_SUMMARY_LABELS", "RULE_VERSION", "AutoObservationService", "derive_observations",
    "backfill_history", "backup_notes_db", "derive_opportunities", "ensure_auto_schema", "is_anonymous_seat", "summarize_auto_observations",
    "list_auto_observations", "lookup_auto_observations", "reclassify_unknown_formats", "resolve_history_dir",
    "resolve_live_history_dirs", "resolve_lookback_hours", "resolve_scan_interval",
    "resolve_tournament_history_dir", "scan_history", "scan_live_histories",
]
