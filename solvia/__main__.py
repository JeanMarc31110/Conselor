"""Point d'entrée : python -m solvia conseil|suivre CAPTURE.jsonl"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

from .advisor import (
    advice_deadline, CodexAdvisor, CursorQuotaAdvisor, DEFAULT_CODEX_EXPERT_MODEL,
    ModelConfigError, OpenAIAdvisor, load_model_settings,
)
from .game_format import FormatError, configured_format
from .display import StickerLog, start_sticker
from .decisions import load_advice_payloads
from .orchestrator import Orchestrator, configure_stdio, follow, render_text, show_on_console
from .player_notes import clear_note, get_note, list_notes, set_note
from .auto_observations import list_auto_observations
from .reader_agent import render_table
from .site import SITE_PMU, SITE_POKERSTARS
from .stats import DEFAULT_HUD_DB


def make_advisor(args):
    """Codex est le backend configuré par défaut; les options gardent les autres routes."""
    trace = getattr(args, "acp_trace", None)
    if args.model_url or os.environ.get("SOLVIA_BASE_URL"):
        base_url, api_key, model = load_model_settings(args.model_url, args.model)
        return OpenAIAdvisor(base_url, api_key, model=model, timeout=args.timeout)
    if _backend(args) == "codex":
        fast = False if getattr(args, "no_fast", False) else None
        primary = CodexAdvisor(model=args.model, timeout=args.timeout, trace=trace,
                               effort=getattr(args, "effort", None), fast=fast)
        configured_expert = os.environ.get("SOLVIA_CODEX_EXPERT") or _json_setting("codex_expert_model")
        expert_model = configured_expert or DEFAULT_CODEX_EXPERT_MODEL
        if expert_model == primary.model:
            return primary
        from .advisor import RoutedAdvisor
        expert = CodexAdvisor(model=expert_model, timeout=args.timeout, trace=trace,
                              effort=getattr(args, "effort", None), fast=fast)
        route_setting = _json_setting("codex_route")
        if route_setting == "street":
            from .advisor import is_postflop
            return RoutedAdvisor(
                primary, expert, route=is_postflop, fallback_to_primary=True,
                fallback_on_unsupported_only=True,
            )
        if route_setting == "street_or_complex" or (
            route_setting is None and configured_expert is None
        ):
            from .advisor import is_postflop_or_complex
            return RoutedAdvisor(
                primary, expert, route=is_postflop_or_complex, fallback_to_primary=True,
                fallback_on_unsupported_only=True,
            )
        return RoutedAdvisor(primary, expert)
    return CursorQuotaAdvisor(model=args.model, timeout=args.timeout, trace=trace,
                              spare=_json_flag("cursor_spare_session", True))


def _json_flag(key, default):
    path = Path(__file__).resolve().parents[1] / "solvia.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return default
    value = payload.get(key) if isinstance(payload, dict) else None
    return value if isinstance(value, bool) else default


def _json_setting(key):
    path = Path(__file__).resolve().parents[1] / "solvia.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    value = payload.get(key) if isinstance(payload, dict) else None
    return value if isinstance(value, str) and value.strip() else None


def _backend(args):
    """codex (défaut) ou cursor : --backend, puis SOLVIA_BACKEND, puis solvia.json `backend`."""
    value = getattr(args, "backend", None) or os.environ.get("SOLVIA_BACKEND") or _json_setting("backend") or "codex"
    value = value.strip().lower()
    if value not in ("cursor", "codex"):
        raise ModelConfigError(f"backend inconnu : {value} (cursor ou codex)")
    return value


def _decision_limit(args, live):
    """Le rejeu `conseil` n'appelle le modèle que pour la dernière décision, sauf --max."""
    if live:
        return None
    if getattr(args, "last", False):
        return 1
    limit = getattr(args, "max_decisions", None)
    if limit is None:
        return 1
    if limit <= 0:
        return None
    return limit


def _has_decision_records(path):
    """Les fichiers *.decisions.jsonl portent des états déjà complets."""
    with open(path, "rb") as handle:
        head = handle.read(512 * 1024)
    return b'"type":"decision"' in head or b'"type": "decision"' in head


def _feed_shown(session, payload, show):
    result = session.feed(payload)
    if result is None:
        return
    if isinstance(result, list):
        for advice in result:
            show(advice)
        return
    show(result)


def _conseil(path, advisor, hud_db, game_format, limit, show, show_table):
    """Rejoue la capture pour reconstruire la main, et n'appelle le modèle que N fois."""
    if _has_decision_records(path):
        started = time.perf_counter()
        payloads = load_advice_payloads(path, limit)
        print(
            f"TEMPS lecture_fichier={(time.perf_counter() - started) * 1000:.0f}ms "
            f"decisions={len(payloads)} conseils={len(payloads)}",
            file=sys.stderr, flush=True,
        )
        session = Orchestrator(advisor, hud_db=hud_db, game_format=game_format)
        session.on_table = show_table
        preheat = getattr(advisor, "preheat", None)
        if preheat is not None:
            try:
                preheat(game_format)
            except TypeError:
                preheat()
        else:
            opener = getattr(advisor, "open", None)
            if opener is not None:
                opener()
        try:
            session.open_reader()
            for payload in payloads:
                _feed_shown(session, payload, show)
        finally:
            session.close_all()
            closer = getattr(advisor, "close", None)
            if closer is not None:
                closer()
        return
    session = follow(
        path, advisor, hud_db=hud_db, on_advice=show, on_table=show_table,
        game_format=game_format, max_decisions=limit,
    )
    print(
        f"TEMPS lecture_fichier={session.read_ms:.0f}ms "
        f"decisions={session.hero_turns} conseils={session.count}",
        file=sys.stderr, flush=True,
    )


def _sample_spot():
    """Spot préflop minimal pour ping-model --conseil."""
    from .spot import build_spot
    table = {
        "hand": "ping",
        "hero_folded": False,
        "confidence": {
            "hand": "confirmed", "hero_cards": "confirmed",
            "positions": "confirmed", "actions": "confirmed",
        },
        "action_history_confirmed": True,
        "buttons": [
            {"action_id": "0", "visible": True, "enabled": True},
            {"action_id": "3", "visible": True, "enabled": True},
            {"action_id": "23", "visible": True, "enabled": True},
        ],
        "positions": {"1": "UTG", "4": "BTN"},
        "seats": {
            "a": {"seat": "1", "hero": False, "avatar": "v"},
            "b": {"seat": "4", "hero": True, "avatar": "h"},
        },
        "players": {
            "v": {"name": "Villain", "stack": "100 BB", "folded": False},
            "h": {"name": "Hero", "stack": "100 BB", "folded": False},
        },
        "hero_cards": ["AS", "KH"],
        "boards": {"normal": [], "upper": None, "lower": None},
        "pots": [{"amount": "3 BB"}],
        "seat_bets": {
            "1": {"active": True, "amount_bb": "3 BB"},
            "4": {"active": False, "amount_bb": "0 BB"},
        },
        "action_history": [{
            "seat": "1", "street": "preflop", "action": "RAISE", "total_bb": "3 BB",
            "confidence": {"action": "confirmed", "amount": "confirmed"},
        }],
        "actions": [],
    }
    return build_spot(table)


def _ping_model(args):
    """Temps d'un appel ACP à froid (démarrage compris) puis à chaud."""
    if _backend(args) == "codex":
        advisor = CodexAdvisor(
            model=args.model, timeout=args.timeout, start_timeout=args.timeout,
            trace=getattr(args, "acp_trace", None), effort=getattr(args, "effort", None),
            fast=False if getattr(args, "no_fast", False) else None,
        )
    else:
        advisor = CursorQuotaAdvisor(
            model=args.model, timeout=args.timeout, start_timeout=args.timeout,
            trace=getattr(args, "acp_trace", None),
        )
    try:
        if args.conseil:
            started = time.perf_counter()
            advisor.preheat()
            preheated = time.perf_counter() - started
            spot = _sample_spot()
            cold_started = time.perf_counter()
            first = advisor.advise(spot, [])
            cold = time.perf_counter() - cold_started
            warm_started = time.perf_counter()
            second = advisor.advise(spot, [])
            warm = time.perf_counter() - warm_started
            print(f"préchauffage: {preheated:.1f}s")
            print(f"conseil froid: {cold:.1f}s — {first.get('reason') or first.get('decision')}")
            print(f"conseil chaud: {warm:.1f}s — {second.get('reason') or second.get('decision')}")
            return 0
        text = "Réponds uniquement OK"
        started = time.perf_counter()
        advisor.open()
        first = advisor._call(text)
        cold = time.perf_counter() - started
        warm_started = time.perf_counter()
        second = advisor._call(text)
        warm = time.perf_counter() - warm_started
    except Exception as exc:
        print(f"ping-model échec : {exc}", file=sys.stderr)
        return 1
    finally:
        closer = getattr(advisor, "close", None)
        if closer is not None:
            closer()
    print(f"froid: {cold:.1f}s — {str(first).strip()[:120]}")
    print(f"chaud: {warm:.1f}s — {str(second).strip()[:120]}")
    return 0


def _backend_options(command):
    command.add_argument("--backend", default=None, choices=("cursor", "codex"),
                         help="codex (défaut, Luna/Sol via codex app-server) ou cursor (quota Cursor, grok)")
    command.add_argument("--effort", default=None,
                         help="effort de raisonnement Codex (défaut low)")
    command.add_argument("--no-fast", action="store_true",
                         help="Codex sans l'option Fast (service_tier priority)")


def _notes_command(args):
    try:
        if args.notes_action == "auto-list":
            rows = list_auto_observations(
                args.room, args.name, game_format=args.game_format, limit=args.limit,
            )
            if not rows:
                print("aucune observation automatique")
                return 0
            for row in rows:
                date = row["observed_at"][:10]
                print(f"{row['room']} / {row['name']} [{date}] "
                      f"({row['game_format']} / {row['gamecode']} / {row['rule_id']}): {row['text']}")
            return 0
        note_format = getattr(args, "note_format", None)
        if args.notes_action == "get":
            row = get_note(args.room, args.name, game_format=note_format)
            if row is None:
                print(f"aucune note: {args.room} / {args.name} ({note_format or 'cash'})")
            else:
                print(f"{row['room']} / {row['name']} ({row['game_format']}) "
                      f"[{row['updated_at']}]: {row['note']}")
            return 0
        if args.notes_action == "set":
            text = args.text if args.text is not None else sys.stdin.read()
            row = set_note(args.room, args.name, text, game_format=note_format)
            print(f"note enregistrée: {row['room']} / {row['name']} ({row['game_format']}) "
                  f"[{row['updated_at']}]")
            return 0
        if args.notes_action == "clear":
            removed = clear_note(args.room, args.name, game_format=note_format)
            print(("note supprimée: " if removed else "aucune note à supprimer: ")
                  + f"{args.room} / {args.name} ({note_format or 'cash'})")
            return 0
        rows = list_notes(args.room, game_format=note_format)
        if not rows:
            print("aucune note")
            return 0
        for row in rows:
            print(f"{row['room']} / {row['name']} ({row['game_format']}) "
                  f"[{row['updated_at']}]: {row['note']}")
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"Erreur notes: {exc}", file=sys.stderr)
        return 2


def main(argv=None):
    configure_stdio()
    try:
        from .stars_hand_history import ensure_configured_databases
        ensure_configured_databases()
    except (OSError, sqlite3.Error):
        pass
    parser = argparse.ArgumentParser(
        description="Conselor : conseil live, la fiche est calculée, le skill décide"
    )
    sub = parser.add_subparsers(dest="commande", required=True)
    usage = sub.add_parser("usage", help="tokens par tour Codex (codex-usage.jsonl)")
    usage.add_argument("session", nargs="?", default=None,
                       help="dossier ou nom de session, ou fichier jsonl (defaut : le plus recent)")
    notes = sub.add_parser("notes", help="gérer les notes manuelles par adversaire")
    notes_sub = notes.add_subparsers(dest="notes_action", required=True)
    note_rooms = (SITE_PMU, SITE_POKERSTARS)
    for action in ("get", "set", "clear"):
        command = notes_sub.add_parser(action)
        command.add_argument("--room", required=True, choices=note_rooms,
                             help="room de l'adversaire: pmu ou pokerstars")
        command.add_argument("--name", required=True, help="pseudo exact (casse respectée)")
        command.add_argument("--format", dest="note_format", default=None,
                             choices=("cash", "tournoi", "tous"),
                             help="format de la note: cash (défaut), tournoi, ou tous (explicite)")
        if action == "set":
            command.add_argument("--text", default=None,
                                 help="note (max. 800 caractères); si omis, lecture depuis stdin")
    note_list = notes_sub.add_parser("list", help="lister les notes")
    note_list.add_argument("--room", choices=note_rooms, default=None,
                           help="limiter à une room")
    note_list.add_argument("--format", dest="note_format", default=None,
                           choices=("cash", "tournoi", "tous"),
                           help="limiter à un format de note (défaut: tous les formats)")
    hud_tournament = sub.add_parser(
        "hud-tournoi",
        help="reconstruire la base HUD tournoi depuis les historiques PMU de tournoi (lecture seule)",
    )
    hud_tournament.add_argument("--historique", default=None,
                                help="dossier des XML de tournoi PMU (défaut History/Data/Tournaments)")
    hud_tournament.add_argument("--sortie", default=None,
                                help="base SQLite tournoi (défaut data/hud_tournament.sqlite3)")
    auto_list = notes_sub.add_parser(
        "auto-list", help="lister les observations factuelles extraites des historiques terminés",
    )
    auto_list.add_argument("--room", choices=note_rooms, default=None,
                           help="limiter à une room (les imports automatiques sont PMU)")
    auto_list.add_argument("--name", default=None, help="filtrer sur le pseudo exact")
    auto_list.add_argument("--format", dest="game_format",
                           choices=("cash", "mtt", "jackpot", "unknown"), default=None,
                           help="limiter à une famille de format")
    auto_list.add_argument("--limit", type=int, default=100, help="nombre maximal de lignes (défaut 100)")
    ping = sub.add_parser("ping-model", help="mesure un appel ACP à froid puis à chaud")
    ping.add_argument("--model", default=None)
    ping.add_argument("--timeout", type=float, default=60)
    ping.add_argument("--conseil", action="store_true",
                      help="envoie un vrai spot de test, skill inclus")
    ping.add_argument("--acp-trace", default=None, help="journal JSONL des messages ACP")
    _backend_options(ping)
    for name in ("conseil", "suivre"):
        command = sub.add_parser(name)
        command.add_argument("capture", help="JSONL produit par le lecteur Qt")
        command.add_argument("--json", action="store_true", help="sortie JSON au lieu du texte")
        command.add_argument("--hud-db", default=str(DEFAULT_HUD_DB), help="base HUD SQLite, lecture seule")
        command.add_argument("--model-url", default=None,
                             help="URL OpenAI-compatible ; sans cette option, le conseil passe par le quota Cursor")
        command.add_argument("--model", default=None, help="identifiant du modèle Cursor ou du serveur --model-url")
        command.add_argument("--timeout", type=float, default=None,
                             help="(solvia.json advice_deadline_s ; 25 s pour Cursor auto) attente maximale d'une réponse, en secondes (défaut 15)")
        command.add_argument("--format", default=None, choices=("auto", "cash", "mtt", "jackpot"),
                             help="format de jeu ; auto lit le titre, sinon cash 6-max")
        command.add_argument("--acp-trace", default=None,
                             help="journal JSONL de chaque message ACP pendant le conseil")
        _backend_options(command)
        if name == "conseil":
            command.add_argument("--last", action="store_true",
                                 help="conseiller seulement la dernière décision")
            command.add_argument("--max", type=int, default=None, dest="max_decisions",
                                 help="nombre max de conseils, les plus récents ; 0 = tous (défaut 1)")
        if name == "suivre":
            command.add_argument("--suivre", action="store_true", help="attendre les nouvelles lignes")
            command.add_argument("--depuis-la-fin", action="store_true",
                                 help="ignorer l'historique déjà écrit, ne lire que les lignes nouvelles")
            command.add_argument("--inactivite", type=float, default=None,
                                 help="arrêt après N secondes sans donnée, en mode suivi")
    args = parser.parse_args(argv)
    if args.commande == "notes":
        return _notes_command(args)
    if args.commande == "hud-tournoi":
        from .tournament_hud import build_tournament_hud, resolve_tournament_hud_db
        output = args.sortie or resolve_tournament_hud_db()
        try:
            report = build_tournament_hud(args.historique, output)
        except (OSError, sqlite3.Error) as exc:
            print(f"Erreur HUD tournoi: {exc}", file=sys.stderr)
            return 2
        print(f"base HUD tournoi: {output}")
        print(f"fichiers {report['source_files']} | mains {report['unique_hands']} | "
              f"acceptées {report['accepted_hands']} | joueurs {report['players']}")
        if report.get("excluded"):
            print("écartées: " + ", ".join(f"{k}={v}" for k, v in sorted(report["excluded"].items())))
        return 0
    if args.commande == "usage":
        from .usage import main as usage_main
        return usage_main(args.session)
    if args.commande == "ping-model":
        return _ping_model(args)
    try:
        if getattr(args, "timeout", 0) is None:
            backend = "openai" if (args.model_url or os.environ.get("SOLVIA_BASE_URL")) else _backend(args)
            from .advisor import cursor_model
            model = cursor_model(args.model) if backend == "cursor" else args.model
            args.timeout = advice_deadline(model=model, backend=backend)
        os.environ.setdefault("SOLVIA_ADVICE_DEADLINE_S", str(args.timeout))
        advisor = make_advisor(args)
        game_format = configured_format(args.format)
    except (ModelConfigError, FormatError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    live = bool(getattr(args, "suivre", False))
    sticker_log = None
    sticker = None
    if live:
        external = os.environ.get("SOLVIA_STICKER_LOG")
        if external:
            sticker_log = StickerLog(external)
        else:
            folder = Path("logs") / "solvia" / datetime.now().strftime("%Y%m%d-%H%M%S")
            sticker_log = StickerLog(folder / "follow.jsonl")
            try:
                sticker = start_sticker(sticker_log.path)
            except OSError as exc:
                print(f"Sticker non démarré : {exc}", file=sys.stderr)
            else:
                if sticker is not None:
                    print(f"Sticker : {sticker_log.path}", flush=True)

    def show_table(spot):
        if args.json:
            return
        print(render_table(spot), flush=True)
        print(flush=True)

    def show(advice):
        if sticker_log is not None:
            sticker_log.write(advice)
        if args.json:
            print(json.dumps(advice, ensure_ascii=False, default=str), flush=True)
            return
        if not show_on_console(advice):
            return
        print(render_text(advice), flush=True)
        print(flush=True)

    try:
        if args.commande == "conseil":
            _conseil(
                args.capture, advisor, args.hud_db, game_format,
                _decision_limit(args, live), show, show_table,
            )
        else:
            follow(
                args.capture,
                advisor,
                hud_db=args.hud_db,
                on_advice=show,
                on_table=show_table,
                follow_mode=live,
                idle_stop=getattr(args, "inactivite", None),
                game_format=game_format,
                max_decisions=None,
                from_end=bool(getattr(args, "depuis_la_fin", False)),
                auto_observations=live,
            )
    except KeyboardInterrupt:
        return 0
    except FileNotFoundError:
        print(f"Fichier de capture introuvable : {args.capture}", file=sys.stderr)
        return 2
    finally:
        if sticker is not None and sticker.poll() is None:
            sticker.terminate()
        if sticker_log is not None:
            sticker_log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
