"""PokerStars Cocos scene reader — same consumer contract as QtSceneReader."""
from __future__ import annotations

import re
import threading
import time
from collections import defaultdict

from cocos_build_table import (
    HERO, advance_pot, build_table_from_raw, decode_cocos_pixel_codes, is_cocos_card_resource,
    parse_bb, player_stacks, remembered_name, stars_hero_to_act,
)
from cocos_action_ledger import StreetActionLedger
from cocos_spot_rebuild import rebuild_table_street
from cocos_hand_id import (
    exclusive_id, live_client_action_buttons, live_client_hand_id,
    live_client_player_slots, pick_live_id,
)
from cocos_live_reader import CocosLiveReader, table_token

DEFAULT_BASES = {"hero_base": None, "board_base": None}
_TIMER_SEAT_NAME = re.compile(r"^temps\s+\d+\s*(?:s|secondes?)$", re.I)
_LOGIN_NAME = re.compile(
    r"\b(?:connect[eé�]\s+en\s+tant\s+que|logged\s+in\s+as)\s+(.+?)\s*$",
    re.I,
)


class CocosSceneReader(CocosLiveReader):
    def __init__(self, sample_seconds: float = 1.2, poll_interval: float = 0.5):
        super().__init__(sample_seconds=sample_seconds)
        self.poll_interval = poll_interval
        self._bases = dict(DEFAULT_BASES)
        self._tables: dict = {}
        self._unique_cache: dict[str, set[str]] = defaultdict(set)
        self._hand_cache: dict[str, str | None] = {}
        self._synthetic_hand_state: dict[str, dict] = {}
        self._hand_id_at: float = 0.0
        self._hand_id_min_interval: float = 12.0
        self._seat_names: dict[str, dict] = defaultdict(dict)
        self._pot_state: dict[str, dict] = {}
        self._pos_cache: dict[str, dict] = {}
        self._pos_hand: dict[str, str | None] = {}
        self._action_ledger = StreetActionLedger()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._table_callback = None

    def set_table_callback(self, callback) -> None:
        self._table_callback = callback

    def start(self) -> None:
        super().start()
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="cocos-scene", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.poll()
            except Exception as exc:
                self.error = str(exc)
                break
            self._stop.wait(self.poll_interval)

    def close(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=5.0)
        self._thread = None
        super().close()

    def _update_uniques(self, table: str, names: list[str]) -> None:
        for n in names:
            if n and n != "Marco130862":
                self._unique_cache[table].add(n)

    def _unique_for(self, table: str, occupied: list[str]) -> tuple[list[str], list[str]]:
        sets = {t: set(v) for t, v in self._unique_cache.items()}
        if table not in sets:
            sets[table] = set(occupied) - {"Marco130862"}
        shared = set.intersection(*sets.values()) if len(sets) >= 2 else set()
        own = sorted((sets.get(table) or set()) - shared)
        live = [n for n in own if n in occupied] or own
        rivals = []
        for t, s in sets.items():
            if t != table:
                rivals.extend(sorted(s - shared))
        return live, rivals

    def _blinds_history(self, positions: dict) -> list[dict]:
        """Blind-sized contributions inferred from positions; Stars exposes no action feed."""
        inv = {v: k for k, v in positions.items()}
        out = []
        for label, total in (("SB", 0.5), ("BTN/SB", 0.5), ("BB", 1.0)):
            seat = inv.get(label)
            if not seat:
                continue
            out.append({
                "street": "preflop",
                "seat": str(seat),
                "action": "RAISE",
                "total_bb": total,
                "confidence": {"action": "inferred", "amount": "confirmed"},
            })
        # de-dup BTN/SB + SB
        seen = set()
        uniq = []
        for e in out:
            key = (e["seat"], e["total_bb"])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(e)
        return uniq

    def _synthetic_hand_id(self, table: str, hero: list[str], board: list[str]) -> str | None:
        previous = self._synthetic_hand_state.get(table)
        if len(hero) != 2:
            if not board and previous is not None:
                previous = dict(previous)
                previous["hero"] = None
                previous["board_n"] = 0
                self._synthetic_hand_state[table] = previous
            return None
        hero_key = tuple(sorted(hero))
        board_n = len(board)
        sequence = int((previous or {}).get("sequence") or 0)
        fresh = previous is None
        if previous is not None:
            old_hero = previous.get("hero")
            fresh = hero_key != old_hero or (
                board_n == 0 and int(previous.get("board_n") or 0) >= 3
            ) or old_hero is None
        if fresh:
            sequence += 1
        self._synthetic_hand_state[table] = {
            "hero": hero_key,
            "board_n": board_n,
            "sequence": sequence,
        }
        return f"ps-{table}-{sequence}"

    def _apply_position_cache(self, table: dict) -> dict:
        """Reuse preflop positions/blinds postflop so spot does not abstain."""
        if not isinstance(table, dict):
            return table
        # build_table_from_raw keeps the currently visible pot before action-bar
        # reconstruction; hidden Cocos labels can contain a previous hand's value.
        graphic = table.get("display_pot")
        if graphic is None:
            pots_before_rebuild = table.get("pots") or []
            if pots_before_rebuild and isinstance(pots_before_rebuild[0], dict):
                graphic = parse_bb(pots_before_rebuild[0].get("amount"))
        table = rebuild_table_street(table)
        name = table.get("table") or ""
        hand = table.get("hand")
        conf = dict(table.get("confidence") or {})
        positions = table.get("positions") or {}
        if positions:
            self._pos_cache[name] = dict(positions)
            self._pos_hand[name] = hand
        else:
            cached = self._pos_cache.get(name)
            cached_hand = self._pos_hand.get(name)
            # Positions are hand-specific; carry them only within the exact same resolved hand.
            seat_ids = {
                str(s.get("seat"))
                for s in (table.get("seats") or {}).values()
                if isinstance(s, dict) and s.get("seat") is not None
            }
            if cached and hand is not None and cached_hand == hand and set(cached.keys()) <= seat_ids:
                table["positions"] = dict(cached)
                conf["positions"] = "inferred"
                table["positions_source"] = "cached_inferred_from_seat_order_and_blinds"
                positions = table["positions"]
        if positions:
            if not table.get("action_history"):
                table["action_history"] = self._blinds_history(positions)
            if table.get("action_history"):
                table["action_history_confirmed"] = False
                table["action_history_source"] = "inferred_from_visible_bet_totals"
                conf["actions"] = "inferred"
            if table.get("actions") is None:
                table["actions"] = []
        table["confidence"] = conf
        self._action_ledger.observe(table)
        board = (table.get("boards") or {}).get("normal")
        board_n = len(board) if isinstance(board, list) else 0
        tracked, pot = advance_pot(
            self._pot_state.get(name),
            stacks=player_stacks(table.get("players")),
            graphic=graphic,
            hero_tids=table.get("hero_tids"),
            board_n=board_n,
        )
        self._pot_state[name] = tracked
        table["pots"] = [{"amount": f"{pot} BB", "complete_amount": f"{pot} BB"}]
        # Live decision checklist (throttled) once rebuild+cache applied.
        try:
            from cocos_build_table import stars_hero_to_act as _hta
            from cocos_spot_rebuild import spot_ready_for_stars_advice as _ready
            if _hta(table):
                _now = time.monotonic()
                if _now - getattr(self, "_stars_checklist_at", 0.0) >= 3.0:
                    self._stars_checklist_at = _now
                    from pathlib import Path as _P
                    import json as _json
                    facing = table.get("stars_facing") or {}
                    pots = table.get("pots") or []
                    board = (table.get("boards") or {}).get("normal")
                    stacks = {
                        k: (v.get("stack") if isinstance(v, dict) else None)
                        for k, v in (table.get("players") or {}).items()
                    }
                    btns = [
                        b.get("text")
                        for b in (table.get("buttons") or [])
                        if isinstance(b, dict) and b.get("visible")
                    ]
                    line = {
                        "t": time.time(),
                        "kind": "decision_checklist",
                        "hand": table.get("hand"),
                        "hero_cards": table.get("hero_cards"),
                        "board": board,
                        "stacks": stacks,
                        "positions": table.get("positions"),
                        "buttons": btns,
                        "pot": pots[0].get("amount") if pots and isinstance(pots[0], dict) else None,
                        "to_call": facing.get("call_more"),
                        "raise_to": facing.get("raise_to"),
                        "can_check": facing.get("can_check"),
                        "facing_consistent": facing.get("consistent"),
                        "seat_bets": table.get("seat_bets"),
                        "action_history": table.get("action_history"),
                        "confidence": table.get("confidence"),
                        "ready": _ready(table),
                    }
                    dbg = _P(r"C:\Users\rigai\Desktop\Solvia_autonome\logs\stars_checklist.jsonl")
                    dbg.parent.mkdir(parents=True, exist_ok=True)
                    with dbg.open("a", encoding="utf-8") as f:
                        f.write(_json.dumps(line, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass
        return table

    def decode_view(self, raw: dict) -> dict | None:
        # Recompute from the full view title: an older cached token may contain
        # only the first 40 characters (the moving tournament countdown).
        table = table_token(raw.get("viewName") or raw.get("table_token") or "")
        if not table:
            return None
        # Keep the probe snapshot, and work on local containers. The recursive
        # Cocos tree is read-only during decoding; copying the whole tree on
        # every poll is unnecessary. Copy the small mutable button rows below.
        cocos_source = dict(raw)
        raw = dict(raw)
        sig = dict(raw.get("signals") or {})
        sig["buttons"] = [
            dict(button) if isinstance(button, dict) else button
            for button in (sig.get("buttons") or [])
        ]
        gaps = raw.get("gaps") or {}
        known = self._seat_names[table]
        # The native title retains the authenticated account while Cocos may
        # temporarily paint its time-bank countdown over that seat's name.
        # Attribute the seat only when the account matches this installation,
        # exactly one timer-labelled seat exists, and that seat has two
        # independently pixel-confirmed hole cards.
        title = str(raw.get("viewName") or "")
        login_match = _LOGIN_NAME.search(title)
        timer_seats = [
            seat.get("seat")
            for seat in sig.get("seats") or []
            if isinstance(seat, dict)
            and seat.get("shown") is not False
            and _TIMER_SEAT_NAME.fullmatch(str(seat.get("name") or "").strip())
        ]
        explicit_hero_seats = {
            seat.get("seat")
            for seat in sig.get("seats") or []
            if isinstance(seat, dict)
            and remembered_name(seat.get("name"), known.get(seat.get("seat"))) == HERO
        }
        candidate_hero_seats = set(explicit_hero_seats)
        if login_match and login_match.group(1).strip() == HERO and len(timer_seats) == 1:
            candidate_hero_seats.add(timer_seats[0])
        pixel_seats = {}
        for block in raw.get("cards") or []:
            for seat_cards in block.get("seats") or []:
                seat_no = seat_cards.get("seat")
                if seat_no not in candidate_hero_seats or seat_cards.get("truncated"):
                    continue
                cards = decode_cocos_pixel_codes(seat_cards.get("resources") or [], 2)
                if len(cards) == 2 and len(set(cards)) == 2:
                    pixel_seats[seat_no] = cards
        # Multiple apparent Hero seats or incomplete/conflicting seat scans
        # cannot be used to infer a Hero identity.
        if len(pixel_seats) != 1:
            pixel_seats.clear()
        # The captured table subtree's effective visibility is the display
        # truth for the action controls. Widget enabled/shown getters can be
        # false while those controls are actually rendered.
        cocos_button_states = self._cocos_table_button_states(raw)
        native_labels = (
            [] if cocos_button_states is not None
            else live_client_action_buttons(table, raw.get("timestamp"))
        )
        native_keys = [self._button_key(label) for label in native_labels]
        restored_native_buttons = False
        restored_visible_action_bar = False
        restored_cocos_tree_buttons = False
        if cocos_button_states is not None:
            candidates = []
            for button in sig.get("buttons") or []:
                if not isinstance(button, dict):
                    continue
                try:
                    button_id = str(int(button.get("button")))
                except (TypeError, ValueError):
                    continue
                if cocos_button_states.get(button_id) is not True:
                    continue
                texts = [
                    row.get("text") for row in button.get("texts") or []
                    if isinstance(row, dict) and row.get("shown") is True
                    and isinstance(row.get("text"), str)
                ]
                key = self._button_key(" ".join(texts))
                action = None
                if re.search(r"\b(pass|passer|fold)\b", key):
                    action = "fold"
                elif re.search(r"\b(call|suivre)\b", key):
                    action = "call"
                elif re.search(r"\b(check|parole)\b", key):
                    action = "check"
                elif re.search(r"\b(raise|relancer|bet|miser)\b", key):
                    action = "aggressive"
                if action:
                    candidates.append((button, action))
            action_kinds = {action for _, action in candidates}
            response_pair = (
                {"fold", "call"} <= action_kinds
                or {"check", "aggressive"} <= action_kinds
                or {"call", "aggressive"} <= action_kinds
            )
            for button in sig.get("buttons") or []:
                if isinstance(button, dict):
                    button["shown"] = False
                    button["enabled"] = False
            if response_pair:
                for button, _ in candidates:
                    button["shown"] = True
                    button["enabled"] = True
                restored_cocos_tree_buttons = True
        elif native_keys:
            # Legacy captures lack the summarized table-button subtree. Keep
            # the native log join only as a compatibility path for them.
            for button in sig.get("buttons") or []:
                if not isinstance(button, dict):
                    continue
                visual = (
                    button.get("btnVis") is True
                    and button.get("ctrlVis") is True
                    and isinstance(button.get("opacity"), (int, float))
                    and button.get("opacity") >= 200
                )
                texts = [
                    row.get("text") if isinstance(row, dict) else row
                    for row in button.get("texts") or []
                ]
                keys = [self._button_key(text) for text in texts if text]
                matched = visual and any(
                    key and any(
                        key == native or key.startswith(native) or native.startswith(key)
                        for native in native_keys
                    )
                    for key in keys
                )
                if matched:
                    button["shown"] = True
                    button["enabled"] = True
                    restored_native_buttons = True
        elif not native_labels:
            # In some tournament windows the title exposed by Cocos is only
            # the moving countdown (so the client-log table-name join fails).
            # The client also reports enabled=False for live Cocos buttons.
            # Recover the bar only when the action widgets themselves are
            # visibly drawn and their visible labels form a valid response
            # set. Check/Bet is still filtered later by turn order.
            visual_actions = []
            for button in sig.get("buttons") or []:
                if not isinstance(button, dict):
                    continue
                visual = (
                    button.get("btnVis") is True
                    and button.get("ctrlVis") is True
                    and isinstance(button.get("opacity"), (int, float))
                    and button.get("opacity") >= 200
                )
                if not visual:
                    continue
                texts = [
                    row.get("text") if isinstance(row, dict) and row.get("shown") is True else None
                    for row in button.get("texts") or []
                ]
                blob = " ".join(str(text) for text in texts if text)
                key = self._button_key(blob)
                action = None
                if re.search(r"\b(pass|passer|fold)\b", key):
                    action = "fold"
                elif re.search(r"\b(call|suivre)\b", key):
                    action = "call"
                elif re.search(r"\b(check|parole)\b", key):
                    action = "check"
                elif re.search(r"\b(raise|relancer|bet|miser)\b", key):
                    action = "aggressive"
                if action:
                    visual_actions.append((button, action))
            action_kinds = {action for _, action in visual_actions}
            response_pair = (
                {"fold", "call"} <= action_kinds
                or {"check", "aggressive"} <= action_kinds
            )
            if response_pair:
                for button, _action in visual_actions:
                    button["shown"] = True
                    button["enabled"] = True
                restored_visible_action_bar = True
        seats = []
        for s in sig.get("seats") or []:
            s = dict(s)
            for sb in gaps.get("seatBets") or []:
                if sb.get("seat") == s.get("seat") and sb.get("stack"):
                    s["stack"] = sb["stack"]
                    s["chips_text"] = sb["stack"]
            raw_name = s.get("name")
            name = remembered_name(raw_name, known.get(s.get("seat")))
            if s.get("seat") in pixel_seats:
                name = HERO
            if name and name == str(raw_name or "").strip():
                known[s.get("seat")] = name
            elif not str(raw_name or "").strip():
                known.pop(s.get("seat"), None)
                name = ""
            s["name"] = name
            seats.append(s)
        sig["seats"] = seats
        raw["signals"] = sig

        occupied = [s.get("name") for s in seats if s.get("name")]
        self._update_uniques(table, occupied)
        live_u, rivals = self._unique_for(table, occupied)

        cards_blocks = raw.get("cards") or []
        hero_records, board_records = [], []
        seat_card_records: dict[int, list[dict]] = {}
        seat_card_scan_complete: dict[int, bool] = {}
        hero_scan_complete = True
        board_scan_complete = True
        board_sprite_present = False
        board_slots_present = False
        for block in cards_blocks:
            for seat in block.get("hero") or []:
                hero_scan_complete &= not bool(seat.get("truncated"))
                if int(seat.get("seat") or -1) in {
                    int(s.get("seat") or -2) for s in seats if s.get("name") == "Marco130862"
                }:
                    hero_records.extend(seat.get("resources") or [])
            for card in block.get("board") or []:
                board_scan_complete &= not bool(card.get("truncated"))
                resources = card.get("resources") or []
                board_records.extend(resources)
                board_slots_present |= any(r.get("name") == "card" for r in resources)
                board_sprite_present |= any(
                    r.get("shown") and (r.get("name") == "card" or is_cocos_card_resource(r.get("resourceName")))
                    for r in resources
                )
            for seat in block.get("seats") or []:
                seat_no = seat.get("seat")
                if not isinstance(seat_no, int):
                    continue
                seat_card_scan_complete[seat_no] = (
                    seat_card_scan_complete.get(seat_no, True)
                    and not bool(seat.get("truncated"))
                )
                seat_card_records.setdefault(seat_no, []).extend(
                    seat.get("resources") or []
                )
        hero = decode_cocos_pixel_codes(hero_records, 2) if hero_scan_complete else []
        board = []
        if board_sprite_present and board_scan_complete:
            for count in (3, 4, 5):
                candidate = decode_cocos_pixel_codes(board_records, count)
                if candidate:
                    board = candidate
                    break
        # Resolve the timer-overlay Hero before hand-id generation and native
        # hand-log lookup. Otherwise the cards are promoted later, after both
        # identity paths have already been attempted with an empty Hero hand.
        if len(hero) != 2 and len(pixel_seats) == 1:
            candidate = next(iter(pixel_seats.values()))
            if not (isinstance(board, list) and set(candidate).intersection(board)):
                hero = list(candidate)
        raw["decoded_cards"] = {
            "hero": hero,
            "board": board,
            # An empty/missing Board subtree is not proof of a preflop board.
            # PokerStars can temporarily omit that subtree while community
            # cards remain rendered (for example after a seat/layout change).
            # Confirm an empty board only when Cocos exposes hidden card slots.
            "board_confirmed": (
                (board_scan_complete and not board_sprite_present and board_slots_present)
                or len(board) in (3, 4, 5)
            ),
        }
        synthetic_hand_id = self._synthetic_hand_id(table, hero, board)
        hand_id = None
        hand_id_source = None
        client_table_key = None
        # PokerStars.log contains the native Table/Hand pair. Resolve its
        # process-local table key through an already-written hand history.
        # This is read-only and does not attach another Frida session.
        try:
            hand_id, client_table_key = live_client_hand_id(
                table, hero_cards=hero, board_cards=board
            )
            if hand_id:
                hand_id_source = "pokerstars_client_log"
        except Exception:
            hand_id = None
            client_table_key = None
        # The optional heap scan is retained as a last resort only. A second
        # Frida attach can crash PokerStars, so it remains disabled by default.
        now = time.monotonic()
        import os as _os
        want_id = (
            _os.environ.get("SOLVIA_STARS_HEAP_ID") == "1"
            and self.pid and live_u and len(hero) == 2
        )
        due = (now - self._hand_id_at) >= self._hand_id_min_interval
        if hand_id is None and want_id and due:
            self._hand_id_at = now
            try:
                ex = exclusive_id(self.pid, live_u, rivals)
                hid, _, _, _hand = pick_live_id(ex, table, hero, board)
                if hid:
                    hand_id = hid
                    self._hand_cache[table] = hid
                    hand_id_source = "cocos_heap_and_hand_history"
            except Exception:
                # Never kill the reader / never thrash attach on failure.
                pass
        if hand_id is None:
            hand_id = synthetic_hand_id
            if hand_id:
                hand_id_source = "synthetic_cocos"

        # Live position labels must be grounded in the native dealt-in roster.
        raw["positions_require_dealt_in"] = True

        if hand_id_source == "pokerstars_client_log" and client_table_key:
            try:
                native_player_slots = live_client_player_slots(
                    client_table_key, hand_id, snapshot_time_ms=raw.get("timestamp"),
                    hero_decision=restored_native_buttons or restored_visible_action_bar,
                )
                if native_player_slots:
                    raw["native_player_slots"] = native_player_slots
            except Exception:
                pass

        built = build_table_from_raw(
            raw,
            hand_id=hand_id,
            hero_base=None,
            board_base=None,
            table_name=table,
            hwnd=raw.get("hwnd"),
        )
        built["hand_id_source"] = hand_id_source
        if restored_cocos_tree_buttons:
            built["action_buttons_source"] = "cocos_visible_table_nodes"
        elif restored_native_buttons:
            built["action_buttons_source"] = "pokerstars_client_log+cocos_visible_widget"
        elif restored_visible_action_bar:
            built["action_buttons_source"] = "cocos_visible_action_bar"
        if client_table_key:
            built["hand_id_client_table_key"] = client_table_key
        def debug_rows(records):
            return [{
                key: row.get(key)
                for key in (
                    "name", "resourceName", "textureResourceName", "textureNameId",
                    "frame", "texture", "shown", "path", "frameRect", "cardCode",
                    "cardPixelMatch", "visited", "truncated",
                )
                if key in row
            } for row in records if isinstance(row, dict)]

        built["card_read_debug"] = {
            "hero_resources": debug_rows(hero_records),
            "board_resources": debug_rows(board_records),
            "seat_resources": {
                str(seat): debug_rows(records)
                for seat, records in seat_card_records.items()
            },
            "frame_lookup_calls": raw.get("frameLookupCalls"),
            "frame_lookup_names": raw.get("frameLookupNameSamples"),
            "texture_cache_hooked": raw.get("textureCacheHooked"),
            "texture_lookup_calls": raw.get("textureLookupCalls"),
            "texture_lookup_names": raw.get("textureLookupNameSamples"),
            "card_texture_cache": raw.get("cardTextureCacheStatus"),
        }
        seat_card_views = {}
        for seat_no, records in seat_card_records.items():
            if not seat_card_scan_complete.get(seat_no, False):
                continue
            cards = decode_cocos_pixel_codes(records, 2)
            if not cards:
                continue
            view = {"cards": cards, "confidence": "confirmed", "source": "pixel_match"}
            seat_card_views[str(seat_no)] = view
            for avatar, seat_info in built.get("seats", {}).items():
                if isinstance(seat_info, dict) and seat_info.get("seat") == seat_no:
                    built["players"][avatar]["cards"] = list(cards)
                    built["players"][avatar]["cards_confidence"] = "confirmed"
        # Some Cocos layouts expose Hero's hole cards only through the generic
        # per-seat card subtree, not the dedicated hero subtree. Promote that
        # pixel-verified pair to the fields consumed by spot.py, but only when
        # exactly one explicitly marked Hero seat supplies matching evidence.
        hero_seats = [
            (avatar, seat_info)
            for avatar, seat_info in (built.get("seats") or {}).items()
            if isinstance(seat_info, dict) and seat_info.get("hero") is True
            and isinstance((built.get("players") or {}).get(avatar), dict)
            and built["players"][avatar].get("name") == HERO
        ]
        if len(hero_seats) == 1:
            avatar, seat_info = hero_seats[0]
            view = seat_card_views.get(str(seat_info.get("seat")))
            player = built["players"][avatar]
            cards = view.get("cards") if isinstance(view, dict) else None
            board_cards = (built.get("boards") or {}).get("normal")
            valid_hero_view = (
                isinstance(view, dict)
                and view.get("source") == "pixel_match"
                and view.get("confidence") == "confirmed"
                and isinstance(cards, list)
                and len(cards) == 2
                and len(set(cards)) == 2
                and player.get("cards") == cards
                and player.get("cards_confidence") == "confirmed"
                and not (isinstance(board_cards, list) and set(cards).intersection(board_cards))
            )
            if valid_hero_view:
                current = built.get("hero_cards")
                if current is None or current == cards:
                    built["hero_cards"] = list(cards)
                    built["confidence"]["hero_cards"] = "confirmed"
                else:
                    # Conflicting independent card views must remain unusable.
                    built["hero_cards"] = None
                    built["confidence"]["hero_cards"] = "unknown"
        built["seat_card_views"] = seat_card_views
        built["cocos_raw"] = cocos_source
        return self._apply_position_cache(built)

    @staticmethod
    def _button_key(value) -> str:
        import unicodedata
        text = "".join(
            char for char in unicodedata.normalize("NFKD", str(value or "").casefold())
            if not unicodedata.combining(char)
        )
        return " ".join(text.split())

    @staticmethod
    def _cocos_table_button_states(raw: dict) -> dict[str, bool] | None:
        """Return per-button effective visibility, or None for legacy payloads."""
        tables = raw.get("table")
        if not isinstance(tables, list):
            return None
        for table in tables:
            if not isinstance(table, dict) or not isinstance(table.get("buttons"), list):
                continue
            states = {}
            for button in table["buttons"]:
                if not isinstance(button, dict) or button.get("button") is None:
                    continue
                try:
                    key = str(int(button["button"]))
                except (TypeError, ValueError):
                    continue
                states[key] = button.get("effectiveVisible") is True
            return states
        return None

    def poll(self) -> list[dict]:
        views = super().poll()
        tables = []
        for raw in views:
            table = self.decode_view(raw)
            if table is None:
                continue
            if not table.get("timestamp"):
                table["timestamp"] = int(time.time() * 1000)
            key = table.get("root") or table.get("table_id")
            self._tables[key] = table
            self._latest[key] = table
            tables.append(table)
            cb = self._table_callback
            if cb is not None:
                try:
                    cb(table)
                except Exception:
                    pass
        return tables

    def reliable_tables(self, now_ms=None, max_age_ms=2500) -> list[dict]:
        now_ms = now_ms if now_ms is not None else int(time.time() * 1000)
        by_id = {}
        for table in self._tables.values():
            ts = table.get("timestamp") or 0
            if now_ms - ts > max_age_ms:
                continue
            tid = table.get("table_id")
            prev = by_id.get(tid)
            if prev is None or (table.get("timestamp") or 0) >= (prev.get("timestamp") or 0):
                by_id[tid] = table
        return list(by_id.values())


def hero_to_act(table):
    return stars_hero_to_act(table)
