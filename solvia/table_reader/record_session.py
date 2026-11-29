"""Save raw Qt scene/action payloads for offline replay; importing never attaches."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import copy
import re
from pathlib import Path
import threading
import time


CAPTURE_DIR = Path(__file__).resolve().parent / "captures"
MAX_CAPTURE_BYTES = 500 * 1024 * 1024
RAW_TYPES = {"snapshot", "native_action_insert", "native_action_amount", "windows", "window_closed", "hand_end"}
_BET_SIZE_IN_BUTTON = re.compile(
    r"(?<![\w])\d+(?:[.,]\d+)?\s*(?:BB|€|chips?)", re.IGNORECASE
)


class SessionRecorder:
    def __init__(self, output, stop_event=None, max_bytes=MAX_CAPTURE_BYTES, clock=None,
                 decisions=None):
        self.output = output
        self.decisions = decisions
        self.stop_event = stop_event or threading.Event()
        self.max_bytes = max_bytes
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())
        self.snapshots = 0
        self.bytes_written = 0
        self._hero_to_act_events = set()
        self._hands = {}
        self._lock = threading.Lock()

    def _write_decision(self, payload):
        if getattr(self, "decisions", None) is None:
            return
        line = json.dumps(payload, ensure_ascii=False, default=str) + "\n"
        with self._lock:
            self.decisions.write(line)
            self.decisions.flush()

    @property
    def hero_to_act_count(self):
        with self._lock:
            return len(self._hero_to_act_events)

    def record_hero_to_act(self, root, table):
        buttons = table.get("buttons")
        if not isinstance(root, str) or not isinstance(table, dict) or not isinstance(buttons, list):
            return
        button_state = tuple(sorted(
            (str(button.get("action_id")), button.get("visible"), button.get("enabled"))
            for button in buttons if isinstance(button, dict)
        ))
        event = (root, table.get("hand"), _decision_state_mark(table), button_state)
        with self._lock:
            if event in self._hero_to_act_events:
                return False
            self._hero_to_act_events.add(event)
            return True

    def record_decision(self, root, table):
        """Une ligne autonome : l'état déjà lu au moment où le héros doit parler."""
        if getattr(self, "decisions", None) is None or not isinstance(table, dict):
            return
        # Freeze the exact decision state now; later polling must not mutate it.
        state = copy.deepcopy(table)
        payload = {
            "type": "decision",
            "root": root,
            "table": state.get("table"),
            "table_id": state.get("table_id"),
            "hand": state.get("hand"),
            "state": state,
        }
        self._write_decision(payload)

    def record_hero_turn_state(self, root, table, quality):
        """Send the observed Hero-to-act state to Conselor; the model chooses."""
        if getattr(self, "decisions", None) is None or not isinstance(table, dict):
            return
        state = copy.deepcopy(table)
        payload = {
            "type": "hero_turn_state",
            "root": root,
            "table": state.get("table"),
            "hand": state.get("hand"),
            "quality": dict(quality),
            "state": state,
        }
        self._write_decision(payload)

    def note_side(self, payload):
        if getattr(self, "decisions", None) is None or not isinstance(payload, dict):
            return
        if payload.get("type") not in ("windows", "window_closed", "hand_end", "hero_done"):
            return
        self._write_decision(payload)

    def record_message(self, message):
        payload = message.get("payload") if isinstance(message, dict) else None
        if not isinstance(payload, dict) or payload.get("type") not in RAW_TYPES:
            return False
        line = json.dumps({"received_at": self.clock(), "payload": payload},
                          ensure_ascii=False, separators=(",", ":")) + "\n"
        encoded_size = len(line.encode("utf-8"))
        with self._lock:
            if self.bytes_written + encoded_size > self.max_bytes:
                self.stop_event.set()
                return False
            self.output.write(line)
            self.output.flush()
            self.bytes_written += encoded_size
            self.snapshots += payload.get("type") == "snapshot"
        self.note_side(payload)
        return True

    def detached(self):
        self.stop_event.set()


def _street_mark(table):
    """Street + nombre d'actions lues : meme boutons au flop et au turn = decisions distinctes."""
    boards = table.get("boards") if isinstance(table, dict) else None
    board = boards.get("normal") if isinstance(boards, dict) else None
    history = table.get("action_history") if isinstance(table, dict) else None
    return (len(board) if isinstance(board, list) else -1,
            len(history) if isinstance(history, list) else -1)


def _decision_state_mark(table):
    """Stable marker for a distinct observed action/decision state.

    Buttons alone are insufficient: a same-street raise often leaves the same
    buttons visible while changing the pot, call amount, bets, and action log.
    Conversely, the editable raise-size slider changes its suggested amount
    while the same decision is still open; Conselor chooses that amount, so it
    must not restart the two-snapshot confirmation.
    """
    if not isinstance(table, dict):
        return ""
    fields = (
        "boards", "action_history", "actions", "seat_bets", "pots",
    )
    observed = {key: table.get(key) for key in fields}
    facing = table.get("stars_facing")
    if isinstance(facing, dict):
        # raise_to is the current slider suggestion, not a game-state change.
        observed["stars_facing"] = {key: value for key, value in facing.items()
                                    if key != "raise_to"}
    else:
        observed["stars_facing"] = facing
    buttons = []
    for button in table.get("buttons") or []:
        if not isinstance(button, dict):
            continue
        text = str(button.get("text") or button.get("text_id") or "")
        text = _BET_SIZE_IN_BUTTON.sub("<sizing>", text)
        text = " ".join(text.split()).casefold()
        buttons.append((str(button.get("action_id")), button.get("visible"),
                        button.get("enabled"), text))
    observed["buttons"] = sorted(buttons, key=lambda item: tuple(str(part) for part in item))
    return json.dumps(observed, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), default=str)


def _cards_ready(table):
    """Capture seulement quand la main et les cartes du heros sont confirmees."""
    confidence = table.get("confidence")
    if not isinstance(confidence, dict):
        return True  # lecteur sans niveaux de confiance (tests) : pas de filtre
    # PokerStars: heap hand_id often null; hero cards + turn are enough to emit.
    if table.get("source") == "pokerstars_cocos":
        if confidence.get("hero_cards") != "confirmed":
            return False
    elif confidence.get("hand") != "confirmed" or confidence.get("hero_cards") != "confirmed":
        return False
    boards = table.get("boards")
    if isinstance(boards, dict):
        board = boards.get("normal")
        # board en cours de pose : on attend le snapshot suivant au lieu de perdre le spot
        if not isinstance(board, list) or len(board) not in (0, 3, 4, 5):
            return False
    return True



def _stars_spot_ready(table):
    """Stars: wait until button-facing, pot and positions agree (PMU unchanged)."""
    if not isinstance(table, dict) or table.get("source") != "pokerstars_cocos":
        return True
    try:
        from cocos_spot_rebuild import spot_ready_for_stars_advice, rebuild_table_street
        rebuild_table_street(table)
        return spot_ready_for_stars_advice(table)
    except Exception:
        return False



SPOT_WAIT_MS = 2500
_SPOT = None


def _spot_module():
    global _SPOT
    if _SPOT is None:
        import importlib.util
        path = Path(__file__).resolve().parent.parent / "spot.py"
        spec = importlib.util.spec_from_file_location("solvia_spot_for_recorder", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _SPOT = module
    return _SPOT


def _spot_ready(table, since):
    """Le conseiller s'abstiendrait (donnee transitoire) : on attend un snapshot plus
    complet, au plus SPOT_WAIT_MS, puis on emet quand meme la decision."""
    try:
        spot = _spot_module()
    except Exception:
        return True
    try:
        spot.build_spot(table)
        return True
    except spot.Abstain:
        stamp = table.get("timestamp")
        if not isinstance(stamp, (int, float)) or not isinstance(since, (int, float)):
            return True
        return stamp - since >= SPOT_WAIT_MS
    except Exception:
        return True


def _recording_reader(recorder):
    """Import and attach site reader only when the executable path starts."""
    from site_detect import SITE_POKERSTARS, resolve_site
    site = resolve_site()
    if site == SITE_POKERSTARS:
        return _recording_cocos_reader(recorder)
    from qt_scene_reader import QtSceneReader
    from qt_scene_reader import hero_to_act

    class RecordingQtSceneReader(QtSceneReader):
        def _on_message(self, message, data):
            recorder.record_message(message)
            super()._on_message(message, data)
            payload = message.get("payload", {}) if isinstance(message, dict) else {}
            if payload.get("type") == "snapshot":
                root = payload.get("root")
                table = self._latest.get(root) if isinstance(root, str) else None
                try:
                    if not hasattr(recorder, "_armed"):
                        recorder._armed = {}
                        recorder._candidate = {}
                    if isinstance(table, dict) and hero_to_act(table):
                        previous = recorder._hands.get(root)
                        hand = table.get("hand")
                        if previous and previous != hand:
                            recorder.note_side({"type": "hand_end", "root": root, "hand": previous})
                        recorder._hands[root] = hand
                        buttons = table.get("buttons") or []
                        key = (hand, _street_mark(table), tuple(sorted(
                            (str(b.get("action_id")), b.get("visible"), b.get("enabled"))
                            for b in buttons if isinstance(b, dict))))
                        # Confirmation sur 2 snapshots consecutifs : un fold pre-selectionne
                        # (avant son tour) joue instantanement et ne lance pas de conseil.
                        if not hasattr(recorder, "_candidate_since"):
                            recorder._candidate_since = {}
                        if recorder._candidate.get(root) != key:
                            recorder._candidate[root] = key
                            recorder._candidate_since[root] = table.get("timestamp")
                        elif not _cards_ready(table):
                            pass  # cartes pas encore confirmees : on attend le snapshot suivant
                        elif not _spot_ready(table, recorder._candidate_since.get(root)):
                            pass  # donnee transitoire (positions, mises...) : snapshot suivant
                        elif recorder.record_hero_to_act(root, table):
                            recorder.record_decision(root, table)
                            recorder._armed[root] = hand
                    else:
                        recorder._candidate.pop(root, None)
                        hand = recorder._armed.pop(root, None)
                        if hand is not None:
                            recorder.note_side({"type": "hero_done", "root": root, "hand": hand})
                except ImportError:
                    pass

        def _on_detached(self, reason, *_args):
            super()._on_detached(reason, *_args)
            recorder.detached()

    return RecordingQtSceneReader()


def _recording_cocos_reader(recorder):
    """PokerStars path: poll Cocos tables and emit decisions.jsonl like Qt."""
    import threading
    from cocos_scene_reader import CocosSceneReader, hero_to_act

    class RecordingCocosSceneReader(CocosSceneReader):
        def __init__(self):
            super().__init__()
            self._armed = {}
            self._candidate = {}
            self._candidate_since = {}
            self.set_table_callback(self._record_table)

        def _record_table(self, table):
            if not isinstance(table, dict):
                return
            root = table.get("root")
            if not isinstance(root, str):
                return
            # Keep a compact snapshot line so the capture file stays non-empty.
            recorder.record_message({
                "type": "send",
                "payload": {
                    "type": "snapshot",
                    "root": root,
                    "table": table.get("table"),
                    "table_id": table.get("table_id"),
                    "hand": table.get("hand"),
                    "timestamp": table.get("timestamp"),
                    "source": "pokerstars_cocos",
                    # Preserve the exact decoded reader state for audit/replay.
                    # The compact card_read view remains for existing consumers.
                    "state": table,
                    "cocos_raw": table.get("cocos_raw"),
                    "card_read": {
                        "hero_cards": table.get("hero_cards"),
                        "board": (table.get("boards") or {}).get("normal"),
                        "confidence": {
                            "hero_cards": (table.get("confidence") or {}).get("hero_cards"),
                            "board": (table.get("confidence") or {}).get("board"),
                        },
                        "reader_debug": table.get("card_read_debug"),
                    },
                },
            })
            hand = table.get("hand")
            if isinstance(hand, str) and hand:
                previous = recorder._hands.get(root)
                if previous and previous != hand:
                    recorder.note_side({"type": "hand_end", "root": root, "hand": previous})
                    self._armed.pop(root, None)
                    self._candidate.pop(root, None)
                recorder._hands[root] = hand
            if not hero_to_act(table):
                self._candidate.pop(root, None)
                if root not in self._armed:
                    return
                hand = self._armed.pop(root, None)
                if hand is not None:
                    recorder.note_side({
                        "type": "hero_done",
                        "root": root,
                        "hand": hand,
                        "table": table.get("table"),
                    })
                return
            key = (hand, _decision_state_mark(table))
            if self._candidate.get(root) != key:
                self._candidate[root] = key
                self._candidate_since[root] = table.get("timestamp")
                facing = table.get("stars_facing")
                native_buttons_confirmed = (
                    table.get("action_buttons_source")
                    == "pokerstars_client_log+cocos_visible_widget"
                    and isinstance(facing, dict)
                    and facing.get("consistent") is True
                    and any(
                        isinstance(button, dict)
                        and button.get("visible") is True
                        and button.get("enabled") is True
                        and str(button.get("action_id")) in {"0", "3", "4"}
                        for button in table.get("buttons") or []
                    )
                )
                # A native PokerStars action log plus the visible Cocos widget
                # already confirms the live controls. Emit that first usable
                # state immediately; some multi-table polls expose it only once.
                if not native_buttons_confirmed:
                    return
            # Send only observed table data. Reader-side checks must not decide
            # whether Conselor receives the state; the model owns the action.
            turn_state = copy.deepcopy(table)
            if not recorder.record_hero_to_act(root, turn_state):
                return
            facing = turn_state.get("stars_facing")
            confidence = turn_state.get("confidence")
            quality = {
                "confidence": copy.deepcopy(confidence) if isinstance(confidence, dict) else {},
                "facing_consistent": (
                    facing.get("consistent") if isinstance(facing, dict) else None
                ),
                "reader_filtered": False,
            }
            recorder.record_hero_turn_state(root, turn_state, quality)
            self._armed[root] = hand

        def close(self):
            super().close()
            recorder.detached()

    return RecordingCocosSceneReader()



def capture_basename(moment=None, site=None) -> str:
    """Nom de capture propre à la room, pour que PMU et PokerStars n'écrivent pas le même fichier."""
    moment = moment or datetime.now()
    chosen = (site if site is not None else os.environ.get("SOLVIA_SITE") or "").strip().lower()
    stamp = moment.strftime("%Y%m%d-%H%M%S-%f")
    if chosen in ("pmu", "pokerstars"):
        return f"session-{stamp}-{chosen}"
    return f"session-{stamp}"


def run_session(reader_factory=None, output_dir=CAPTURE_DIR, stop_event=None,
                interval=10.0, max_bytes=MAX_CAPTURE_BYTES):
    stop_event = stop_event or threading.Event()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    basename = capture_basename()
    output_path = output_dir / f"{basename}.jsonl"
    decisions_path = output_dir / f"{basename}.decisions.jsonl"
    with output_path.open("w", encoding="utf-8", newline="\n") as stream, \
            decisions_path.open("w", encoding="utf-8", newline="\n") as decisions:
        recorder = SessionRecorder(stream, stop_event, max_bytes, decisions=decisions)
        reader = (reader_factory or (lambda: _recording_reader(recorder)))()
        try:
            reader.start()
            last_report = time.monotonic()
            while not stop_event.wait(min(max(interval, 0.01), 1.0)):
                if getattr(reader, "error", None) is not None:
                    print(f"Erreur lecteur: {reader.error}", flush=True)
                    stop_event.set()
                    break
                now = time.monotonic()
                if now - last_report >= interval:
                    print(f"Snapshots: {recorder.snapshots} | héros à jouer: {recorder.hero_to_act_count}", flush=True)
                    last_report = now
        except KeyboardInterrupt:
            stop_event.set()
        finally:
            reader.close()
    return output_path, recorder.snapshots


def main():
    try:
        path, count = run_session()
    except Exception as exc:
        print(f"Enregistrement arrêté: {type(exc).__name__}: {exc}")
        return 1
    print(f"Capture enregistrée: {path} ({count} snapshots)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
