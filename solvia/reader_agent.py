"""Agent de lecture : table Qt et statistiques HUD.

Il ne demande pas de conseil. Il décrit l'état lu au moment où le héros
doit parler, ou explique pourquoi cet état ne permet pas encore de décider.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

from .game_format import prompt_format, resolve_format
from .pmu_tournament_text import tournament_context_for_spot
from .site import SITE_PMU
from .spot import Abstain, build_spot
from .stats import (
    DEFAULT_HUD_DB, DEFAULT_TOURNAMENT_HUD_DB, lookup_opponents, lookup_population, parse_limit, select_hud_pool,
)


def _uses_configured_hud(hud_db):
    """Vrai pour la base du processus, pas pour une base de test passée en argument."""
    if hud_db is None:
        return True
    try:
        return Path(hud_db).resolve() == Path(DEFAULT_HUD_DB).resolve()
    except (OSError, TypeError, ValueError):
        return False


def reader_dir():
    """Dossier du lecteur Qt livré avec Solvia, ou SOLVIA_POKER_LIVE."""
    configured = os.environ.get("SOLVIA_POKER_LIVE")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parent / "table_reader"


def prepare_reader():
    """Rend le lecteur importable. Frida n'est pas attaché ici."""
    path = reader_dir()
    if path.is_dir() and str(path) not in sys.path:
        sys.path.insert(0, str(path))
    try:
        import frida  # noqa: F401
    except ImportError:
        import types
        sys.modules.setdefault("frida", types.ModuleType("frida"))


def snapshot_payloads(value):
    """Yield les snapshots et les messages d'actions d'une capture JSON."""
    accepted = {
        "snapshot", "native_action_insert", "native_action_amount",
        "decision", "hero_turn_state", "windows", "window_closed", "hand_end", "hero_done",
    }
    if isinstance(value, list):
        for item in value:
            yield from snapshot_payloads(item)
    elif isinstance(value, dict):
        if value.get("type") in accepted:
            yield value
        elif isinstance(value.get("events"), list):
            for event in value["events"]:
                if isinstance(event, dict):
                    payload = event.get("message", {}).get("payload")
                    if isinstance(payload, dict) and payload.get("type") in accepted:
                        yield payload
                    elif isinstance(event.get("payload"), dict):
                        yield from snapshot_payloads(event["payload"])
        else:
            for key in ("snapshots", "snapshot", "payload"):
                if key in value:
                    yield from snapshot_payloads(value[key])


def render_table(spot):
    """Texte de la table lue, avant l'appel au modèle."""
    hero = spot["hero"]
    board = " ".join(spot["board"]) if spot["board"] else "(aucune carte, préflop)"
    lines = [
        f"TABLE [{spot['street']}]",
        (f"  héros {hero['position']} {' '.join(hero['cards'])} "
         f"tapis {hero['stack_bb']:.1f} BB, engagé {hero['committed_bb']:.1f} BB"),
        f"  board {board}",
        f"  pot {spot['pot_bb']:.1f} BB",
    ]
    if spot.get("actions"):
        bits = []
        for action in spot["actions"]:
            size = ""
            if action["action"] in ("call", "bet", "raise"):
                size = f" {action['total_to_bb']:.1f}"
            bits.append(f"{action['street']} {action['position']} {action['action']}{size}")
        lines.append("  historique " + "; ".join(bits))
    for opponent in spot.get("opponents") or []:
        if opponent.get("status") == "pause_stack_masqué":
            lines.append(
                f"  {opponent['position']} {opponent['name']} en pause, "
                "tapis masqué, exclu des adversaires actifs"
            )
            continue
        state = "couché" if opponent["folded"] else "actif"
        stack = opponent.get("stack_bb")
        stack_text = (
            f"tapis {stack:.1f} BB"
            if isinstance(stack, (int, float)) and not isinstance(stack, bool)
            and math.isfinite(stack)
            else "tapis inconnu"
        )
        lines.append(
            f"  {opponent['position']} {opponent['name']} {state} {stack_text}"
        )
    if spot.get("history_note"):
        lines.append("  " + spot["history_note"])
    return "\n".join(lines)


class ReaderAgent:
    """Lit la capture Qt et joint les stats HUD. Ne choisit pas l'action."""

    def __init__(self, hud_db=None, game_format="auto", tournament_hud_db=None):
        self.hud_db = hud_db
        # Pool HUD tournoi séparé : jamais remplacé par la base cash en tournoi.
        # Par défaut, il n'accompagne que la base HUD configurée (pas une base de test).
        if tournament_hud_db is None and hud_db is not None:
            try:
                configured = Path(hud_db).resolve() == Path(DEFAULT_HUD_DB).resolve()
            except (OSError, TypeError, ValueError):
                configured = False
            tournament_hud_db = DEFAULT_TOURNAMENT_HUD_DB if configured else None
        self.tournament_hud_db = tournament_hud_db
        self.game_format = game_format
        self.reader = None
        self._factory = None

    def open(self):
        prepare_reader()
        from site_detect import SITE_POKERSTARS, resolve_site
        site = resolve_site()
        self.site = site
        if site == SITE_POKERSTARS:
            from cocos_scene_reader import CocosSceneReader
            self._factory = CocosSceneReader
            self.reader = CocosSceneReader()
        else:
            from qt_scene_reader import QtSceneReader
            self._factory = QtSceneReader
            self.reader = QtSceneReader()

    def feed(self, payload):
        """Rejoue un message du lecteur. Retourne (table, contexte) ou None."""
        if self.reader is None:
            self.open()
        kind = payload.get("type")
        try:
            if kind in ("native_action_insert", "native_action_amount"):
                self.reader._on_message({"type": "send", "payload": payload}, None)
                return None
            if kind != "snapshot":
                return None
            root = payload.get("root")
            self.reader._on_message({"type": "send", "payload": payload}, None)
        except (TypeError, ValueError, KeyError, AttributeError):
            return None
        if self.reader.error is not None:
            self.reader = self._factory()
            return None
        latest = self.reader._latest.get(root) if isinstance(root, str) else None
        if not (isinstance(latest, dict) and latest.get("timestamp") == payload.get("timestamp")):
            return None
        raw_title = payload.get("table")
        title = raw_title if isinstance(raw_title, str) else latest.get("table")
        if not isinstance(title, str) or not title:
            title = root
        context = {
            "table": title,
            "table_id": latest.get("table_id"),
            "root": root,
            "hand": latest.get("hand"),
        }
        return latest, root or "table", context

    def describe(self, table, context=None):
        """Spot + stats si le héros doit parler. Abstain sinon, sans appeler le modèle."""
        started = time.perf_counter()
        if not isinstance(table, dict):
            return {"kind": "skip", "lecture_ms": 0.0, "stats_ms": 0.0}
        try:
            spot = build_spot(table)
        except Abstain as exc:
            return {
                "kind": "abstain",
                "reason": str(exc),
                "street": _board_street(table),
                "hand": table.get("hand"),
                "context": context,
                "lecture_ms": (time.perf_counter() - started) * 1000,
                "stats_ms": 0.0,
            }
        spot["room"] = getattr(self, "site", None)
        title = None
        if isinstance(context, dict) and isinstance(context.get("table"), str):
            title = context["table"]
        elif isinstance(table.get("table"), str):
            title = table["table"]
        read_ms = (time.perf_counter() - started) * 1000
        stats_started = time.perf_counter()
        spot["table_limit"] = parse_limit(title)
        game_format, format_source = resolve_format(title, self.game_format)
        spot["table_title"] = title
        spot["game_format"] = game_format
        spot["format_source"] = format_source
        spot["tournament"] = tournament_context_for_spot(
            title, game_format=game_format, format_source=format_source,
            table_text=(table.get("table_text")
                        if getattr(self, "site", None) == SITE_PMU else None),
        )
        observation_format = prompt_format(game_format, format_source, title)
        hero_name = (spot.get("hero") or {}).get("name")
        pool_db = getattr(self, "tournament_hud_db", None)
        if observation_format == "jackpot" and _uses_configured_hud(self.hud_db):
            from .tournament_hud import resolve_jackpot_hud_db
            pool_db = resolve_jackpot_hud_db()
        hud_pool, hud_path, population_scope = select_hud_pool(
            observation_format, self.hud_db, pool_db,
        )
        spot["hud_pool"] = hud_pool
        spot["population"] = lookup_population(
            spot["street"], hud_path, exclude=(hero_name,) if hero_name else (),
            scope=population_scope, limit=spot.get("table_limit"),
        )
        stats = lookup_opponents(
            spot["active_opponents"], spot["street"], hud_path,
            room=getattr(self, "site", None),
            game_format=observation_format,
            hud_pool=hud_pool,
            limit=spot.get("table_limit"),
        )
        return {
            "kind": "ready",
            "spot": spot,
            "stats": stats,
            "context": context,
            "hand": spot.get("hand"),
            "street": spot["street"],
            "lecture_ms": read_ms,
            "stats_ms": (time.perf_counter() - stats_started) * 1000,
        }


def _board_street(table):
    board = (table.get("boards") or {}).get("normal") if isinstance(table, dict) else None
    if not isinstance(board, list):
        return None
    return {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(len(board))
