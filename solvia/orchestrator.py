"""Orchestrateur : lecture, tour du héros, affichage de la table, conseil, sticker.

Boucle :
  agent de lecture (table Qt + stats HUD)
  -> si le héros doit parler, afficher la table lue
  -> agent de conseil (skills + modèle)
  -> sticker
"""
from __future__ import annotations

import json
import sys
import threading
import time
from collections import OrderedDict

from .advisor import build_messages
from .game_format import SKILLS
from .hand_memory import HandMemory
from .reader_agent import ReaderAgent, render_table, snapshot_payloads
from .stats import format_limit, format_population
from .sticker import format_sticker


def configure_stdio():
    """Force l'UTF-8 vers la console, y compris sous Windows PowerShell."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except (AttributeError, OSError):
            pass


class StickerBoard:
    """Stickers ouverts, un par table. Fermer la table retire le sien."""

    def __init__(self):
        self.open = {}


class TableSticker:
    def __init__(self, key, board):
        self.key = key
        self.board = board
        self.text = None
        self.advice = None
        board.open[key] = self

    def show(self, advice):
        self.advice = advice
        self.text = format_sticker(advice)

    def close(self):
        self.text = None
        self.advice = None
        if self.board.open.get(self.key) is self:
            self.board.open.pop(self.key, None)


class TableWatch:
    """Sous-agent d'une table : lecture, mémoire de main, conseil, sticker."""

    def __init__(self, orchestrator, key, advisor, owns_advisor):
        self.orch = orchestrator
        self.key = key
        self.title = key
        self.advisor = advisor
        self.owns_advisor = owns_advisor
        self.reader = ReaderAgent(
            hud_db=orchestrator.reader_agent.hud_db,
            game_format=orchestrator.reader_agent.game_format,
        )
        self.memory = HandMemory()
        self.sticker = TableSticker(key, orchestrator.board)
        self.closed = False
        self._last = None
        self._advice = None
        self._shown = False
        self._refreshed = 0.0
        self._preheated = False

    def preheat(self):
        if self.closed or self._preheated:
            return
        self._preheated = True
        preheat = getattr(self.advisor, "preheat", None)
        if preheat is not None:
            from .game_format import SKILLS, detect_format
            configured = self.reader.game_format
            fmt = configured if configured in SKILLS else detect_format(self.title or "")
            try:
                preheat(fmt)
            except TypeError:
                preheat()
        else:
            opener = getattr(self.advisor, "open", None)
            if opener is not None:
                opener()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.memory.clear()
        self.sticker.close()
        reader = self.reader.reader
        if reader is not None:
            closer = getattr(reader, "close", None)
            if closer is not None:
                closer()
            self.reader.reader = None
        if self.owns_advisor:
            closer = getattr(self.advisor, "close", None)
            if closer is not None:
                closer()

    def consider(self, table, context=None):
        if self.closed:
            return None
        table = self.memory.observe_snapshot(table)
        described = self.reader.describe(table, context)
        return self._on_described(described)

    def _on_described(self, described):
        kind = described.get("kind")
        if kind == "skip":
            return None
        context = described.get("context")
        if kind == "abstain":
            reason = described.get("reason")
            if reason == "héros pas à jouer":
                return self._clear(context, reason)
            if reason in ("board incomplet", "cartes héros non confirmées"):
                if self._last != ("wait", described.get("hand"), reason):
                    self._last = ("wait", described.get("hand"), reason)
                    print(f"ATTENTE {reason}", file=sys.stderr, flush=True)
                return None
            key = ("abstain", described.get("hand"), reason)
            if self._last == key:
                return None
            self._last = key
            advice = {
                "decision": None,
                "source": "ia",
                "label": "IA",
                "reason": reason,
                "street": described.get("street"),
                "hand": described.get("hand"),
                "timings": {
                    "lecture_ms": described.get("lecture_ms") or 0.0,
                    "stats_ms": described.get("stats_ms") or 0.0,
                    "modele_ms": 0.0,
                    "affichage_ms": 0.0,
                },
            }
            if context:
                advice["table_context"] = context
            advice = stamp_for_sticker(advice)
            self.sticker.show(advice)
            log_timings(advice)
            return advice
        spot = described["spot"]
        stats = described["stats"]
        from .spot import situation_key
        key = situation_key(spot)
        if self._last == key:
            return self._refresh()
        self.orch.hero_turns += 1
        if self.orch.defer_model:
            self.orch._pending.append({
                "spot": spot, "stats": stats, "context": context,
                "root": self.key, "key": key,
                "lecture_ms": described.get("lecture_ms") or 0.0,
                "stats_ms": described.get("stats_ms") or 0.0,
            })
            self._last = key
            return None
        return self._advise_and_show(
            spot, stats, context, key,
            described.get("lecture_ms") or 0.0,
            described.get("stats_ms") or 0.0,
        )

    def _advise_and_show(self, spot, stats, context, key, lecture_ms, stats_ms):
        shown = time.perf_counter()
        if self.orch.on_table is not None:
            self.orch.on_table(spot)
        self.memory.observe(spot.get("hand"))
        memory = self.memory if (self.memory.entries or self.memory.restarted) else None
        asked = time.perf_counter()
        try:
            from .advisor import tag_table
            tag_table(self.advisor, (context or {}).get("table") or self.key)
        except Exception:
            pass
        if self.orch.defer_brief and not self._preheated:
            self.preheat()  # filet : titre jamais lu -> format detecte ou cash
        table_title = (context or {}).get("table")
        if isinstance(table_title, str) and table_title:
            spot["table_title"] = table_title
        advice = self.advisor.advise(spot, stats, memory=memory)
        if advice is None:
            return None
        model_ms = advice.get("modele_ms")
        if not isinstance(model_ms, (int, float)):
            model_ms = (time.perf_counter() - asked) * 1000
        self.memory.record(spot, advice)
        advice["limit_label"] = format_limit(spot["table_limit"])
        advice["game_format"] = spot.get("game_format")
        advice["skill"] = SKILLS.get(spot.get("game_format"), "")
        positions = [row.get("position") for row in stats if row.get("position")]
        advice["population_line"] = format_population(spot.get("population"), positions)
        advice["opponents"] = stats
        advice["street"] = spot["street"]
        advice["hand"] = spot.get("hand")
        advice["board"] = list(spot.get("board") or [])
        advice["table_state"] = render_table(spot)
        if context:
            advice["table_context"] = context
        advice = stamp_for_sticker(advice, spot)
        self.sticker.show(advice)
        display_ms = (time.perf_counter() - shown) * 1000 - model_ms
        advice["timings"] = {
            "lecture_ms": lecture_ms,
            "stats_ms": stats_ms,
            "modele_ms": model_ms,
            "affichage_ms": max(0.0, display_ms),
        }
        log_timings(advice)
        self._last = key
        self._advice = advice
        self._shown = advice.get("decision") is not None
        self._refreshed = time.monotonic()
        if advice.get("decision") is not None:
            self.orch.count += 1
        return advice

    def _clear(self, context, reason):
        if not self._shown:
            return None
        self._shown = False
        self._advice = None
        self._last = ("clear",)
        advice = {
            "decision": None,
            "source": "ia",
            "source_class": "IA",
            "label": "IA",
            "reason": reason,
            "table_context": dict(context or {}),
        }
        advice = stamp_for_sticker(advice)
        self.sticker.show(advice)
        return advice

    def _refresh(self):
        advice = self._advice
        if advice is None or time.monotonic() - self._refreshed < self.orch.refresh_s:
            return None
        self._refreshed = time.monotonic()
        refreshed = dict(advice)
        refreshed["refresh"] = True
        ctx = dict(refreshed.get("table_context") or {})
        ctx["snapshot_ts_ms"] = int(time.time() * 1000)
        refreshed["table_context"] = ctx
        self._advice = refreshed
        self.sticker.show(refreshed)
        return refreshed

    def end_hand(self):
        """Oublie la main. La session modèle et les skills restent."""
        self.memory.clear()


class Orchestrator:
    """Ouvre un sous-agent par table et le ferme quand la fenêtre disparaît."""

    def __init__(self, advisor=None, hud_db=None, refresh_s=5, game_format="auto",
                 advisor_factory=None, auto_observation_service=None):
        self.advisor = advisor
        self._factory = advisor_factory
        self.reader_agent = ReaderAgent(hud_db=hud_db, game_format=game_format)
        self.refresh_s = refresh_s
        self.defer_model = False
        self.defer_brief = False
        self.on_table = None
        self._pending = []
        self.tables = {}
        self.board = StickerBoard()
        self.count = 0
        self.hero_turns = 0
        self.read_ms = 0.0
        self.auto_observations = auto_observation_service

    @property
    def reader(self):
        return self.reader_agent.reader

    @reader.setter
    def reader(self, value):
        self.reader_agent.reader = value

    def open_reader(self):
        self.reader_agent.open()
        self._factory_reader = self.reader_agent._factory

    def _ensure(self, root, title=None):
        had_active_mtt = self._has_active_mtt_table()
        watch = self.tables.get(root)
        if watch is None:
            if self._factory is not None:
                advisor = self._factory()
                owns = True
            else:
                advisor = self.advisor
                owns = False
            watch = TableWatch(self, root, advisor, owns)
            if isinstance(title, str) and title:
                watch.title = title
            self.tables[root] = watch
        # Prechauffage une fois le titre connu : seul le skill du format de la table est injecte.
        if not watch._preheated and (watch.owns_advisor or self.defer_brief):
            if isinstance(title, str) and title:
                watch.title = title
                watch.preheat()
            elif watch.owns_advisor and self.defer_brief is False:
                watch.preheat()
        if isinstance(title, str) and title and title != watch.sticker.key:
            self.board.open.pop(watch.sticker.key, None)
            watch.title = title
            watch.sticker.key = title
            self.board.open[title] = watch.sticker
        elif isinstance(title, str) and title:
            watch.title = title
        if (not had_active_mtt and self._has_active_mtt_table()
                and self.auto_observations is not None):
            self.auto_observations.request_scan()
        return watch

    def consider(self, table, root="table", context=None):
        """Une table déjà décodée. Affiche la table puis demande le conseil si c'est le tour."""
        title = None
        if isinstance(context, dict):
            title = context.get("table")
        elif isinstance(table, dict):
            title = table.get("table")
        return self._ensure(root, title).consider(table, context)

    def close_table(self, root):
        watch = self.tables.pop(root, None)
        if watch is None:
            return None
        title = watch.title or root
        watch.close()
        return stamp_for_sticker({
            "event": "table_closed",
            "decision": None,
            "reason": "table fermée",
            "table_context": {"table": title, "root": root},
        })

    def close_all(self):
        for root in list(self.tables):
            self.close_table(root)
        if self.auto_observations is not None:
            self.auto_observations.close()

    def start_auto_observations(self):
        if self.auto_observations is None:
            from .auto_observations import AutoObservationService
            self.auto_observations = AutoObservationService(
                tournament_update_allowed=self._has_active_mtt_table,
            )
        self.auto_observations.start()

    def _has_active_mtt_table(self):
        """Vrai seulement si un titre de table suivie identifie explicitement un MTT."""
        from .game_format import tournament_context_from_title
        for watch in self.tables.values():
            context = tournament_context_from_title(watch.title)
            if context["structure"] == "mtt":
                return True
        return False

    def flush_pending(self, max_decisions):
        """Conseil seulement pour les N dernières situations où le héros parle."""
        pending = self._pending
        self._pending = []
        if max_decisions is not None and max_decisions >= 0:
            pending = pending[-max_decisions:]
        advices = []
        for item in pending:
            watch = self.tables.get(item["root"])
            if watch is None or watch.closed:
                continue
            advices.append(watch._advise_and_show(
                item["spot"], item["stats"], item["context"], item["key"],
                item.get("lecture_ms") or 0.0, item.get("stats_ms") or 0.0,
            ))
        return advices

    def _sync_windows(self, payload):
        roots = []
        for item in payload.get("open") or []:
            if not isinstance(item, dict) or not isinstance(item.get("root"), str):
                continue
            roots.append(item["root"])
            self._ensure(item["root"], item.get("table"))
        closed = []
        for root in list(self.tables):
            if root not in roots:
                advice = self.close_table(root)
                if advice is not None:
                    closed.append(advice)
        return closed

    def _clear_for_sticker(self, root, event, reason, hand=None, title=None):
        """Retire le texte du sticker. Même chemin pour PMU et PokerStars."""
        watch = self.tables.get(root) if isinstance(root, str) else None
        if not isinstance(title, str) or not title.strip() or title.strip().lower().startswith("0x"):
            title = watch.title if watch is not None and watch.title else root
        if not isinstance(title, str) or not title:
            return None
        advice = {
            "event": event,
            "decision": None,
            "reason": reason,
            "table_context": {"table": title, "root": root},
        }
        if hand is not None:
            advice["hand"] = hand
        return stamp_for_sticker(advice)

    def feed(self, payload):
        if not isinstance(payload, dict):
            return None
        kind = payload.get("type")
        if kind == "windows":
            return self._sync_windows(payload)
        if kind == "window_closed":
            root = payload.get("root")
            return self.close_table(root) if isinstance(root, str) else None
        if kind == "hero_done":
            root = payload.get("root")
            watch = self.tables.get(root) if isinstance(root, str) else None
            if watch is not None:
                # Le héros a agi : la décision suivante de la main est nouvelle, même si
                # l'historique lu n'a pas changé (actions manquées par le lecteur).
                watch._last = None
            return self._clear_for_sticker(
                root, "hero_done", "héros a joué", payload.get("hand"), payload.get("table"),
            )
        if kind == "hand_end":
            if self.auto_observations is not None:
                self.auto_observations.request_scan()
            root = payload.get("root")
            watch = self.tables.get(root) if isinstance(root, str) else None
            if watch is not None:
                watch.end_hand()
            return self._clear_for_sticker(
                root, "hand_end", "main terminée", payload.get("hand"), payload.get("table"),
            )
        if kind in ("decision", "hero_turn_state"):
            root = payload.get("root") if isinstance(payload.get("root"), str) else "table"
            state = payload.get("state")
            title = payload.get("table")
            if not isinstance(title, str) and isinstance(state, dict):
                title = state.get("table")
            context = {
                "table": title if isinstance(title, str) else root,
                "root": root,
                "table_id": payload.get("table_id"),
                "hand": payload.get("hand") or (state.get("hand") if isinstance(state, dict) else None),
                "snapshot_ts_ms": int(time.time() * 1000),
            }
            return self._ensure(root, context["table"]).consider(state, context)
        root = payload.get("root") if isinstance(payload.get("root"), str) else "table"
        title = payload.get("table") if isinstance(payload.get("table"), str) else None
        watch = self._ensure(root, title)
        if watch.reader.reader is None:
            watch.reader.open()
        found = watch.reader.feed(payload)
        if found is None:
            return None
        table, _root, context = found
        context = dict(context)
        context["snapshot_ts_ms"] = int(time.time() * 1000)
        return watch.consider(table, context)


def iter_payloads(lines):
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            yield from snapshot_payloads(json.loads(line))
        except json.JSONDecodeError:
            continue


def _emit(on_advice, result):
    if result is None:
        return
    if isinstance(result, list):
        for advice in result:
            if advice is not None:
                on_advice(advice)
        return
    on_advice(result)


class AdvicePump:
    """En suivi live, une nouvelle action démarre sans attendre le délai du calcul précédent."""

    def __init__(self, session, on_advice):
        self.session = session
        self.on_advice = on_advice
        self._holders = {}
        self._pending = OrderedDict()
        self._lock = threading.Lock()
        self._active_key = None
        self._windows_signature = None
        self._wake = threading.Event()
        self._closed = False
        self._thread = threading.Thread(target=self._loop, name="solvia-advice", daemon=True)
        self._thread.start()

    @staticmethod
    def _root(payload):
        root = payload.get("root") if isinstance(payload, dict) else None
        if isinstance(root, str) and root:
            return root
        state = payload.get("state") if isinstance(payload, dict) else None
        root = state.get("root") if isinstance(state, dict) else None
        return root if isinstance(root, str) and root else "table"

    def _holder(self, root):
        return self._holders.setdefault(root, {"epoch": 0})

    def submit(self, payload):
        kind = payload.get("type") if isinstance(payload, dict) else None
        with self._lock:
            if self._closed:
                return
            if kind == "windows":
                # Le lecteur Qt répète le même état des fenêtres à chaque scan (~100 ms).
                # Ces doublons ne doivent ni remplacer une décision ni annuler son calcul.
                opened = payload.get("open")
                signature = tuple(sorted(
                    (item.get("root"), item.get("table"))
                    for item in opened
                    if isinstance(item, dict) and isinstance(item.get("root"), str)
                )) if isinstance(opened, list) else ()
                if signature == self._windows_signature:
                    return
                previous_roots = {root for root, _title in self._windows_signature or ()}
                current_roots = {root for root, _title in signature}
                for root in previous_roots - current_roots:
                    self._holder(root)["epoch"] += 1
                    self._pending.pop(root, None)
                self._windows_signature = signature
                key, holder, epoch = None, None, 0
            else:
                root = self._root(payload)
                holder = self._holder(root)
                if kind in ("hero_done", "hand_end", "window_closed", "table_closed"):
                    # Invalider uniquement le conseil de cette table. L'événement est
                    # ensuite traité dans le même worker que les décisions.
                    holder["epoch"] += 1
                elif kind in ("decision", "hero_turn_state", "snapshot"):
                    # Une nouvelle situation remplace l'ancien calcul de cette table,
                    # sans supplanter celui d'une autre table PMU.
                    holder["epoch"] += 1
                epoch = holder["epoch"]
                key = root
            self._pending[key] = (payload, holder, epoch)
            self._wake.set()

    def _loop(self):
        from .advice_cancel import bind
        while True:
            with self._lock:
                if not self._pending:
                    if self._closed:
                        return
                    item = None
                else:
                    key, item = self._pending.popitem(last=False)
                    self._active_key = key
            if item is None:
                self._wake.wait(0.2)
                self._wake.clear()
                continue
            payload, holder, epoch = item
            bind(holder, epoch)
            try:
                result = self.session.feed(payload)
            except Exception:
                result = None
            finally:
                bind(None, None)
            with self._lock:
                self._active_key = None
                current = holder is None or holder["epoch"] == epoch
                if result is not None and current:
                    _emit(self.on_advice, result)

    def close(self):
        with self._lock:
            self._closed = True
            self._wake.set()
        self._thread.join(timeout=2.0)


def follow(path, advisor, hud_db=None, on_advice=print, follow_mode=False, poll=0.1,
          idle_stop=None, game_format="auto", max_decisions=None, on_table=None,
          from_end=False, auto_observations=False):
    """Boucle orchestrateur sur une capture JSONL.

    ``max_decisions`` limite les appels au modèle aux N dernières situations
    où le héros doit parler. ``None`` conseille chaque situation, ce que fait
    le suivi live. ``from_end`` n'attend que les lignes nouvelles.
    """
    session = Orchestrator(advisor, hud_db=hud_db, game_format=game_format)
    session.on_table = on_table
    session.defer_model = max_decisions is not None
    # Position de depart prise AVANT le prechauffage : les decisions arrivees pendant
    # qu'il chauffe sont conseillees ensuite au lieu d'etre perdues.
    start_offset = None
    if from_end:
        try:
            with open(path, encoding="utf-8") as probe:
                probe.seek(0, 2)
                start_offset = probe.tell()
        except OSError:
            start_offset = None
    preheated = time.perf_counter()
    preheat = getattr(advisor, "preheat", None)
    from .game_format import SKILLS
    if preheat is not None and game_format in SKILLS:
        try:
            preheat(game_format)
        except TypeError:
            preheat()
    else:
        # Format auto : demarre les sessions sans manuel ; le skill du format
        # est injecte quand la table (et son titre) est detectee.
        session.defer_brief = preheat is not None
        opener = getattr(advisor, "open", None)
        if opener is not None:
            opener()
    print(f"TEMPS préchauffage={(time.perf_counter() - preheated) * 1000:.0f}ms",
          file=sys.stderr, flush=True)
    pump = AdvicePump(session, on_advice) if follow_mode else None
    try:
        session.open_reader()
        if auto_observations:
            session.start_auto_observations()
        buffer = ""
        last_data = time.monotonic()
        with open(path, encoding="utf-8") as handle:
            if from_end:
                if start_offset is not None:
                    handle.seek(start_offset)
                else:
                    handle.seek(0, 2)
            while True:
                started = time.perf_counter()
                chunk = handle.read()
                if chunk:
                    last_data = time.monotonic()
                    buffer += chunk
                    *complete, buffer = buffer.split("\n")
                    payloads = list(iter_payloads(complete))
                    session.read_ms += (time.perf_counter() - started) * 1000
                    for payload in payloads:
                        if pump is not None:
                            pump.submit(payload)
                        else:
                            _emit(on_advice, session.feed(payload))
                    continue
                session.read_ms += (time.perf_counter() - started) * 1000
                if not follow_mode:
                    break
                if idle_stop is not None and time.monotonic() - last_data > idle_stop:
                    break
                time.sleep(poll)
        if session.defer_model:
            for advice in session.flush_pending(max_decisions):
                on_advice(advice)
        return session
    finally:
        if pump is not None:
            pump.close()
        session.close_all()
        closer = getattr(advisor, "close", None)
        if closer is not None:
            closer()


def log_timings(advice):
    timings = advice.get("timings") if isinstance(advice, dict) else None
    if not isinstance(timings, dict):
        return
    print(
        "TEMPS lecture={lecture_ms:.0f}ms stats={stats_ms:.0f}ms "
        "modèle={modele_ms:.0f}ms affichage={affichage_ms:.0f}ms".format(
            lecture_ms=float(timings.get("lecture_ms") or 0),
            stats_ms=float(timings.get("stats_ms") or 0),
            modele_ms=float(timings.get("modele_ms") or 0),
            affichage_ms=float(timings.get("affichage_ms") or 0),
        ),
        file=sys.stderr,
        flush=True,
    )


def stamp_for_sticker(advice, spot=None):
    """Met le conseil au format lu par le sticker."""
    advice = dict(advice)
    advice["source_class"] = "IA"
    decision = advice.get("decision")
    if isinstance(decision, dict):
        decision = dict(decision)
        action = decision.get("action")
        size = decision.get("size_bb")
        if action in ("bet", "raise") and isinstance(size, (int, float)) and size > 0:
            decision["total_bb"] = size
        if action == "call" and spot is not None and not isinstance(size, (int, float)):
            decision["size_bb"] = spot["to_call_bb"]
        advice["decision"] = decision
    context = dict(advice.get("table_context") or {})
    if not isinstance(context.get("snapshot_ts_ms"), (int, float)):
        context["snapshot_ts_ms"] = int(time.time() * 1000)
    advice["table_context"] = context
    return advice


def show_on_console(advice):
    """Le sticker reçoit aussi les effacements. La console cache seulement « pas à jouer »."""
    if advice.get("refresh"):
        return False
    if advice.get("decision") is None and advice.get("reason") == "héros pas à jouer":
        return False
    return True


def render_text(advice):
    if advice.get("decision") is None:
        street = advice.get("street") or "?"
        return f"AUCUN CONSEIL [{street}] : {advice.get('reason')}"
    decision = advice["decision"]
    action = decision["action"].upper()
    if decision.get("action") == "call" and decision.get("all_in"):
        action = "ALL-IN"
    line = f"CONSEIL IA [{advice.get('street') or '?'}] : {action}"
    size = decision.get("size_bb")
    if isinstance(size, (int, float)) and size:
        line += f" {float(size):.1f} BB"
    lines = [line]
    if isinstance(size, (int, float)):
        lines.append(f"  size_bb : {float(size):.1f}")
    else:
        lines.append("  size_bb : null")
    if advice.get("reason"):
        lines.append(f"  raison : {advice['reason']}")
    shown = []
    for row in advice.get("opponents") or []:
        if row.get("lines"):
            shown.append(f"{row['position']} {row['lines'][0]}")
    if shown:
        lines.append("  stats : " + " ; ".join(shown))
    if advice.get("limit_label"):
        lines.append("  " + advice["limit_label"])
    if advice.get("population_line"):
        lines.append("  " + advice["population_line"])
    lines.append(f"  source : ia / {advice.get('model') or 'modèle'}")
    return "\n".join(lines)


def prompt_for(spot, stats):
    """Expose le texte envoyé au modèle, pour contrôle. Ne contacte pas le modèle."""
    return build_messages(spot, stats)[1]["content"]
