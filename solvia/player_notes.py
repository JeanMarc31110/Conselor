"""Notes manuelles par adversaire, dans une base Solvia séparée du HUD."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .rooms import absolute_path, room_relative
from .site import SITE_PMU, SITE_POKERSTARS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAX_NOTE_CHARS = 800
ROOMS = (SITE_PMU, SITE_POKERSTARS)
# Formats de note. "tous" doit être demandé explicitement : une note sans
# format précisé est une note cash.
NOTE_FORMATS = ("cash", "tournoi", "tous")
DEFAULT_NOTE_FORMAT = "cash"
_FORMAT_ALIASES = {
    "cash": "cash", "cashgame": "cash", "cash-game": "cash",
    "tournoi": "tournoi", "tournament": "tournoi", "tournois": "tournoi",
    "mtt": "tournoi", "jackpot": "tournoi", "sng": "tournoi", "twister": "tournoi",
    "tous": "tous", "all": "tous", "tout": "tous", "tous-formats": "tous",
}


def _room(value):
    room = value.strip().lower() if isinstance(value, str) else ""
    if room not in ROOMS:
        raise ValueError("room doit être 'pmu' ou 'pokerstars'")
    return room


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("name ne peut pas être vide")
    return value.strip()


def _note(value):
    if not isinstance(value, str):
        raise ValueError("note doit être du texte")
    normalized = value.strip()
    if not normalized:
        raise ValueError("note ne peut pas être vide; utilisez clear pour la supprimer")
    if len(normalized) > MAX_NOTE_CHARS:
        raise ValueError(f"note limitée à {MAX_NOTE_CHARS} caractères")
    return normalized


def normalize_note_format(value):
    """cash, tournoi ou tous. None donne le défaut cash; toute autre valeur est refusée."""
    if value is None:
        return DEFAULT_NOTE_FORMAT
    text = value.strip().lower().replace("_", "-") if isinstance(value, str) else ""
    if text not in _FORMAT_ALIASES:
        raise ValueError("format de note: cash, tournoi ou tous")
    return _FORMAT_ALIASES[text]


def note_pool_for_family(family):
    """Famille de prompt (cash/mtt/jackpot/unknown) -> pool de notes, ou None si inconnu."""
    if family == "cash":
        return "cash"
    if family in ("mtt", "jackpot", "tournoi"):
        return "tournoi"
    return None


def resolve_notes_db():
    """Résout SOLVIA_NOTES_DB, puis la room, puis solvia.json, puis data/pmu/notes.sqlite3."""
    configured = os.environ.get("SOLVIA_NOTES_DB")
    if configured:
        path = Path(configured).expanduser()
        return path if path.is_absolute() else PROJECT_ROOT / path
    relative = room_relative("notes_db")
    if relative:
        return absolute_path(relative)
    config = PROJECT_ROOT / "solvia.json"
    try:
        payload = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        payload = None
    configured = payload.get("notes_db") if isinstance(payload, dict) else None
    path = Path(configured) if isinstance(configured, str) and configured.strip() else Path(
        "data/pmu/notes.sqlite3"
    )
    return path if path.is_absolute() else PROJECT_ROOT / path


def _path(db_path=None):
    return Path(db_path) if db_path is not None else resolve_notes_db()


def _backup_before_first_write(path):
    if not path.is_file() or path.stat().st_size == 0:
        return
    backup = Path(str(path) + ".pre-player-notes.bak")
    if backup.exists():
        return
    shutil.copy2(path, backup)


def _connect(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path, timeout=10)


_CREATE_NOTES = (
    "CREATE TABLE {table} ("
    "room TEXT NOT NULL, "
    "name TEXT COLLATE BINARY NOT NULL, "
    "game_format TEXT NOT NULL DEFAULT 'cash' "
    "CHECK (game_format IN ('cash', 'tournoi', 'tous')), "
    "note TEXT NOT NULL, "
    "updated_at TEXT NOT NULL, "
    "PRIMARY KEY (room, name, game_format))"
)
# Les notes créées avant la séparation par format s'appliquaient à toutes les
# tables : elles sont conservées telles quelles, marquées "tous".
LEGACY_NOTE_FORMAT = "tous"


def _backup_before_format_migration(path):
    """Copie de la base avant la reconstruction de player_notes (une seule fois)."""
    if not path.is_file() or path.stat().st_size == 0:
        return
    backup = Path(str(path) + ".pre-notes-format.bak")
    if backup.exists():
        return
    shutil.copy2(path, backup)


def _note_columns(connection):
    return [row[1] for row in connection.execute("PRAGMA table_info(player_notes)")]


def _ensure_schema(path):
    _backup_before_first_write(path)
    connection = _connect(path)
    try:
        columns = _note_columns(connection)
    finally:
        connection.close()
    if columns and "game_format" not in columns:
        _backup_before_format_migration(path)
    connection = _connect(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        columns = _note_columns(connection)
        if not columns:
            connection.execute(_CREATE_NOTES.format(table="player_notes"))
        elif "game_format" not in columns:
            # Migration additive : reconstruction dans une transaction, aucune note perdue.
            connection.execute("DROP TABLE IF EXISTS player_notes_format_migration")
            connection.execute(_CREATE_NOTES.format(table="player_notes_format_migration"))
            connection.execute(
                "INSERT INTO player_notes_format_migration(room, name, game_format, note, updated_at) "
                "SELECT room, name, ?, note, updated_at FROM player_notes",
                (LEGACY_NOTE_FORMAT,),
            )
            before = connection.execute("SELECT COUNT(*) FROM player_notes").fetchone()[0]
            after = connection.execute(
                "SELECT COUNT(*) FROM player_notes_format_migration"
            ).fetchone()[0]
            if before != after:
                raise sqlite3.DatabaseError("migration des notes incomplète; base inchangée")
            connection.execute("DROP TABLE player_notes")
            connection.execute("ALTER TABLE player_notes_format_migration RENAME TO player_notes")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


_SELECT = "SELECT room, name, game_format, note, updated_at FROM player_notes"


def _record(row):
    if row is None:
        return None
    room, name, game_format, note, updated_at = row
    return {
        "room": room,
        "name": name,
        "game_format": game_format,
        "note": note[:MAX_NOTE_CHARS],
        "updated_at": updated_at,
    }


def get_note(room, name, *, game_format=None, db_path=None):
    room, name = _room(room), _name(name)
    game_format = normalize_note_format(game_format)
    path = _path(db_path)
    _ensure_schema(path)
    connection = _connect(path)
    try:
        row = connection.execute(
            _SELECT + " WHERE room=? AND name=? COLLATE BINARY AND game_format=?",
            (room, name, game_format),
        ).fetchone()
        return _record(row)
    finally:
        connection.close()


def set_note(room, name, text, *, game_format=None, db_path=None):
    room, name, note = _room(room), _name(name), _note(text)
    game_format = normalize_note_format(game_format)
    path = _path(db_path)
    _ensure_schema(path)
    updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    connection = _connect(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "INSERT INTO player_notes(room, name, game_format, note, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(room, name, game_format) DO UPDATE SET note=excluded.note, "
            "updated_at=excluded.updated_at",
            (room, name, game_format, note, updated_at),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return {"room": room, "name": name, "game_format": game_format, "note": note,
            "updated_at": updated_at}


def clear_note(room, name, *, game_format=None, db_path=None):
    room, name = _room(room), _name(name)
    game_format = normalize_note_format(game_format)
    path = _path(db_path)
    _ensure_schema(path)
    connection = _connect(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            "DELETE FROM player_notes WHERE room=? AND name=? COLLATE BINARY AND game_format=?",
            (room, name, game_format),
        )
        connection.commit()
        return cursor.rowcount > 0
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_notes(room=None, *, game_format=None, db_path=None):
    """Notes d'une room (ou toutes). game_format=None liste tous les formats."""
    path = _path(db_path)
    selected_room = _room(room) if room is not None else None
    selected_format = normalize_note_format(game_format) if game_format is not None else None
    _ensure_schema(path)
    clauses, params = [], []
    if selected_room is not None:
        clauses.append("room=?")
        params.append(selected_room)
    if selected_format is not None:
        clauses.append("game_format=?")
        params.append(selected_format)
    sql = _SELECT
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY room, name COLLATE BINARY, game_format"
    connection = _connect(path)
    try:
        return [_record(row) for row in connection.execute(sql, params).fetchall()]
    finally:
        connection.close()


def notes_for_family(room, family, *, db_path=None):
    """Notes à envoyer au modèle pour une famille de table.

    cash -> notes cash + tous; mtt/jackpot -> notes tournoi + tous;
    format inconnu -> toutes les notes, chacune garde son format pour être étiquetée.
    """
    pool = note_pool_for_family(family)
    rows = list_notes(room, db_path=db_path)
    if pool is None:
        return rows
    return [row for row in rows if row["game_format"] in (pool, "tous")]
