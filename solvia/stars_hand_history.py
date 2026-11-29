"""Historiques texte PokerStars vers la base de cette room.

Même sortie que le HUD PMU : une ligne joueur, des compteurs succès/opportunités.
Le lecteur Cocos ne remplit pas cette base. Il lit la table en cours.
Les historiques anglais (« PokerStars Hand # ») et français (« Main PokerStars »)
sont lus. Un fichier déjà importé, inchangé, n'est pas ajouté une seconde fois.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path

from .rooms import absolute_path, project_root, room_relative

_HAND = re.compile(
    r"^(?:PokerStars Hand #\d+:|Main PokerStars\b.*)",
    re.MULTILINE,
)
_HEADER = re.compile(
    r"PokerStars Hand #\d+:\s+(.+?)\s+\(([^)]+)\)",
)
_SEAT = re.compile(r"^(?:Seat|Place) \d+: ([^(]+?) \(", re.MULTILINE)
_ACTION = re.compile(
    r"^([^:\n]+):\s*(folds|checks|calls|bets|raises|passe|parole|suit|mise|relance)\b",
    re.MULTILINE | re.IGNORECASE,
)
_BLINDS = re.compile(
    r"\((?:[$€£]?\s*)?(\d+(?:[.,]\d+)?)\s*[$€£]?\s*/\s*(?:[$€£]?\s*)?(\d+(?:[.,]\d+)?)"
)
_MAX = re.compile(r"(\d+)-max", re.IGNORECASE)
_ACTION_MAP = {
    "folds": "folds",
    "passe": "folds",
    "checks": "checks",
    "parole": "checks",
    "calls": "calls",
    "suit": "calls",
    "bets": "bets",
    "mise": "bets",
    "raises": "raises",
    "relance": "raises",
}
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS players ("
    "name TEXT PRIMARY KEY, sample_hands INTEGER NOT NULL, "
    "statistics TEXT NOT NULL, data TEXT NOT NULL);"
)
_IMPORTS = (
    "CREATE TABLE IF NOT EXISTS stars_import_files ("
    "path TEXT PRIMARY KEY, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, "
    "hands INTEGER NOT NULL);"
)


def _normalize(text):
    return text.replace("\u00a0", " ").replace("\u202f", " ").replace("\ufeff", "")


def history_dirs():
    """Dossiers d'historiques présents. Le client français est cherché en premier."""
    configured = os.environ.get("SOLVIA_STARS_HISTORY")
    if configured:
        return [Path(configured)]
    home = Path.home()
    local = Path(os.environ.get("LOCALAPPDATA") or (home / "AppData" / "Local"))
    candidates = [
        local / "PokerStars.FR" / "HandHistory",
        local / "PokerStars" / "HandHistory",
        home / "Documents" / "PokerStars" / "HandHistory",
    ]
    found = []
    seen = set()
    for path in candidates:
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        if path.is_dir():
            found.append(path)
    return found or candidates[:1]


def history_dir():
    folders = history_dirs()
    return folders[0]


def database_for(kind):
    """kind: cash, mtt ou jackpot."""
    key = {"cash": "hud_db", "mtt": "hud_db_tournament", "jackpot": "hud_db_jackpot"}[kind]
    relative = room_relative(key, "pokerstars")
    if relative:
        return absolute_path(relative)
    return project_root() / "data" / "pokerstars" / {
        "cash": "hud_cash.sqlite3",
        "mtt": "hud_mtt.sqlite3",
        "jackpot": "hud_jackpot.sqlite3",
    }[kind]


def classify(header):
    text = header.lower()
    if "tournament" in text or "tournoi" in text:
        if any(word in text for word in ("twister", "spin", "expresso", "zoom")):
            return "jackpot" if "twister" in text or "spin" in text or "expresso" in text else "mtt"
        return "mtt"
    if any(word in text for word in ("twister", "spin & go", "spin and go", "expresso")):
        return "jackpot"
    return "cash"


def _blind_text(raw):
    return f"{float(raw.replace(',', '.')):.2f}".rstrip("0").rstrip(".")


def _pool_key(kind, block):
    family = {"mtt": "tournoi", "jackpot": "jackpot"}.get(kind, "cash")
    if family != "cash":
        return f"{family}:unknown"
    header = block.split("***", 1)[0]
    blinds = _BLINDS.search(header)
    if blinds is None:
        base = f"{family}:unknown"
    else:
        base = f"{family}:{_blind_text(blinds.group(1))}/{_blind_text(blinds.group(2))}"
    seats = _MAX.search(header)
    if seats:
        return f"{base}:{int(seats.group(1))}max"
    return base


def parse_hands(text):
    """Découpe un fichier et retourne des dicts {kind, pool_key, players}."""
    if not isinstance(text, str):
        return []
    text = _normalize(text)
    if "PokerStars Hand #" not in text and "Main PokerStars" not in text:
        return []
    hands = []
    for match in _HAND.finditer(text):
        start = match.start()
        next_match = _HAND.search(text, match.end())
        block = text[start: next_match.start() if next_match else len(text)]
        parsed = _one_hand(block)
        if parsed:
            hands.append(parsed)
    return hands


def _header_line(block):
    header = _HEADER.search(block)
    if header:
        return header.group(0)
    lines = block.splitlines()
    return lines[0] if lines else ""


def _hole_marker(block):
    for marker in ("*** HOLE CARDS ***", "*** CARTES FERMÉES ***", "*** CARTES FERMEES ***"):
        if marker in block:
            return marker
    return None


def _one_hand(block):
    kind = classify(_header_line(block))
    marker = _hole_marker(block)
    if marker is None:
        return None
    pre = block.split(marker, 1)[1].split("***", 1)[0]
    names = [name.strip() for name in _SEAT.findall(block)]
    if len(names) < 2:
        return None
    voluntary = {name: False for name in names}
    raised = {name: False for name in names}
    raises = 0
    three_bet = {name: False for name in names}
    for name, action in _ACTION.findall(pre):
        name = name.strip()
        action = _ACTION_MAP[action.lower()]
        if name not in voluntary:
            continue
        if action in ("calls", "raises", "bets"):
            voluntary[name] = True
        if action in ("raises", "bets"):
            raises += 1
            raised[name] = True
            if raises >= 2:
                three_bet[name] = True
    players = {}
    for name in names:
        players[name] = {
            "vpip": (1 if voluntary[name] else 0, 1),
            "pfr": (1 if raised[name] else 0, 1),
            "three_bet": (1 if three_bet[name] else 0, 1 if raises >= 1 else 0),
        }
    return {"kind": kind, "pool_key": _pool_key(kind, block), "players": players}


def _empty_pair():
    return {"successes": 0, "opportunities": 0}


def ensure_database(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.executescript(_SCHEMA)
        connection.commit()
    finally:
        connection.close()
    return path


def _columns(path):
    connection = sqlite3.connect(path)
    try:
        return [row[1] for row in connection.execute("PRAGMA table_info(players)")]
    finally:
        connection.close()


def _accumulate(store, hand):
    for name, stats in hand["players"].items():
        profile = store.setdefault(name, {"hands": 0, "stats": {}})
        profile["hands"] += 1
        for stat, (successes, opportunities) in stats.items():
            if opportunities <= 0:
                continue
            pair = profile["stats"].setdefault(stat, _empty_pair())
            pair["successes"] += successes
            pair["opportunities"] += opportunities


def _merged_stats(path, name, profile, pool_key):
    connection = sqlite3.connect(path)
    try:
        if pool_key is None:
            row = connection.execute(
                "SELECT sample_hands, statistics FROM players WHERE name = ?",
                (name,),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT sample_hands, statistics FROM players WHERE name = ? AND pool_key = ?",
                (name, pool_key),
            ).fetchone()
    finally:
        connection.close()
    hands = profile["hands"]
    stats = {key: dict(value) for key, value in profile["stats"].items()}
    if not row:
        return hands, stats
    hands += int(row[0])
    try:
        previous = json.loads(row[1])
    except (TypeError, json.JSONDecodeError):
        previous = {}
    if isinstance(previous, dict):
        for stat, pair in previous.items():
            if not isinstance(pair, dict):
                continue
            current = stats.setdefault(stat, _empty_pair())
            current["successes"] += int(pair.get("successes") or 0)
            current["opportunities"] += int(pair.get("opportunities") or 0)
    return hands, stats


def _write_players(path, players, pool_key):
    connection = sqlite3.connect(path)
    try:
        for name, profile in players.items():
            hands, stats = _merged_stats(path, name, profile, pool_key)
            payload = json.dumps(stats, ensure_ascii=False)
            if pool_key is None:
                connection.execute(
                    "INSERT INTO players(name, sample_hands, statistics, data) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(name) DO UPDATE SET sample_hands=excluded.sample_hands, "
                    "statistics=excluded.statistics",
                    (name, hands, payload, "{}"),
                )
            else:
                existing = connection.execute(
                    "SELECT 1 FROM players WHERE name = ? AND pool_key = ?",
                    (name, pool_key),
                ).fetchone()
                if existing:
                    connection.execute(
                        "UPDATE players SET sample_hands = ?, statistics = ? "
                        "WHERE name = ? AND pool_key = ?",
                        (hands, payload, name, pool_key),
                    )
                else:
                    connection.execute(
                        "INSERT INTO players(name, pool_key, sample_hands, statistics, data) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (name, pool_key, hands, payload, "{}"),
                    )
        connection.commit()
    finally:
        connection.close()


def import_text(text, destinations=None):
    """Ajoute les mains au fichier de la famille. Retourne le nombre de mains acceptées."""
    destinations = destinations or {}
    accepted = 0
    grouped = {}
    for hand in parse_hands(text):
        accepted += 1
        pools = grouped.setdefault(hand["kind"], {})
        _accumulate(pools.setdefault(hand.get("pool_key") or "cash:unknown", {}), hand)
    for kind, pools in grouped.items():
        path = Path(destinations.get(kind) or database_for(kind))
        ensure_database(path)
        pooled = "pool_key" in _columns(path)
        if not pooled:
            merged = {}
            for players in pools.values():
                for name, profile in players.items():
                    target = merged.setdefault(name, {"hands": 0, "stats": {}})
                    target["hands"] += profile["hands"]
                    for stat, pair in profile["stats"].items():
                        current = target["stats"].setdefault(stat, _empty_pair())
                        current["successes"] += pair["successes"]
                        current["opportunities"] += pair["opportunities"]
            if merged:
                _write_players(path, merged, None)
            continue
        for pool_key, players in pools.items():
            if players:
                _write_players(path, players, pool_key)
    return accepted


def _marker_connection(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        ensure_database(path)
    connection = sqlite3.connect(path)
    connection.execute(_IMPORTS)
    return connection


def _already_imported(file_path, databases):
    size = file_path.stat().st_size
    mtime = file_path.stat().st_mtime_ns
    key = str(file_path.resolve())
    for database in databases:
        if not Path(database).is_file():
            return False
        connection = _marker_connection(database)
        try:
            row = connection.execute(
                "SELECT size, mtime_ns FROM stars_import_files WHERE path = ?",
                (key,),
            ).fetchone()
        finally:
            connection.close()
        if row != (size, mtime):
            return False
    return bool(databases)


def _remember_import(file_path, databases, hands):
    size = file_path.stat().st_size
    mtime = file_path.stat().st_mtime_ns
    key = str(file_path.resolve())
    for database in databases:
        connection = _marker_connection(database)
        try:
            connection.execute(
                "INSERT INTO stars_import_files(path, size, mtime_ns, hands) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(path) DO UPDATE SET size=excluded.size, mtime_ns=excluded.mtime_ns, "
                "hands=excluded.hands",
                (key, size, mtime, hands),
            )
            connection.commit()
        finally:
            connection.close()


def import_directory(folder=None, destinations=None):
    folder = Path(folder) if folder else history_dir()
    destinations = destinations or {}
    databases = [
        Path(destinations.get(kind) or database_for(kind))
        for kind in ("cash", "mtt", "jackpot")
    ]
    if not folder.is_dir():
        for kind in ("cash", "mtt", "jackpot"):
            ensure_database(databases[{"cash": 0, "mtt": 1, "jackpot": 2}[kind]])
        return 0
    total = 0
    for path in sorted(folder.rglob("*.txt")):
        if _already_imported(path, databases):
            continue
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        accepted = import_text(text, destinations)
        total += accepted
        if accepted or ("Main PokerStars" not in text and "PokerStars Hand #" not in text):
            _remember_import(path, databases, accepted)
    return total


def ensure_configured_databases():
    """Crée les fichiers vides des deux rooms. N'écrit aucun joueur."""
    from .rooms import load_config
    rooms = load_config().get("rooms") or {}
    for block in rooms.values():
        if not isinstance(block, dict):
            continue
        for key in ("hud_db", "hud_db_tournament", "hud_db_jackpot"):
            relative = block.get(key)
            if isinstance(relative, str) and relative.strip():
                ensure_database(absolute_path(relative.strip()))


def main():
    ensure_configured_databases()
    folders = [path for path in history_dirs() if path.is_dir()]
    if not folders:
        for kind in ("cash", "mtt", "jackpot"):
            ensure_database(database_for(kind))
        print("Mains PokerStars importées : 0")
        return 0
    count = 0
    for folder in folders:
        count += import_directory(folder)
    print(f"Mains PokerStars importées : {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
