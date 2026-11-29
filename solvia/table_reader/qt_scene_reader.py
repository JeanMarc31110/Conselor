"""Transactional visible-scene reader with no delta merging."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import frida
from qt_card_evidence import classify_observation
from qt_live_reader import QtLiveReader, HELPER
from qt_scene_probe import build_source
from qt_positions import derive_positions
from qt_action_history import NativeActionLedger, decode_native_history
# Ensure project root is importable when cwd is solvia/table_reader (recorder).
import sys as _solvia_sys
from pathlib import Path as _SolviaPath
_SOLVIA_PROJECT_ROOT = str(_SolviaPath(__file__).resolve().parents[2])
if _SOLVIA_PROJECT_ROOT not in _solvia_sys.path:
    _solvia_sys.path.insert(0, _SOLVIA_PROJECT_ROOT)
from solvia.pmu_tournament_text import tournament_context_for_spot


def hero_to_act(table):
    """Return true only when Qt exposes an active action-bar response for Hero.

    PSOB controls are pre-action shortcuts (for example Check/Fold) and can
    remain visible while another player is acting. They are not evidence that
    Hero may act now.
    """
    if not isinstance(table, dict) or table.get("hero_folded") is not False:
        return False
    buttons = table.get("buttons")
    if not isinstance(buttons, list):
        buttons = []
    active_buttons = [button for button in buttons
                      if isinstance(button, dict) and button.get("visible") is True
                      and button.get("enabled") is True]
    active = [button for button in active_buttons
              if str(button.get("action_id")) in {"0", "3", "4", "7", "23"}]
    response = [button for button in active if str(button.get("action_id")) in {"3", "4"}]
    if not response and sorted(str(b.get("action_id")) for b in active) == ["0", "7"]:
        # Tapis adverse qui couvre le heros : PMU ne montre que Fold + All-in (7).
        response = [button for button in active if str(button.get("action_id")) == "7"]
    if len(response) != 1:
        return False
    ids = [str(button.get("action_id")) for button in active]
    return len(ids) == len(set(ids))


def decode_scene(snapshot):
    """Decode one complete scene without asserting hero-card hand membership.

    Hero assets are only ``observed`` here. QtSceneReader promotes them after
    per-root evidence ties them to the hand ID; a pure snapshot cannot do that.
    """
    title = snapshot.get("table", "")
    identity = re.match(r"^.+?\s+(\d+)\s*\|", title)
    records = snapshot.get("records")
    if not identity or snapshot.get("complete") is not True or not isinstance(records, list):
        return None
    if any(not isinstance(record, dict) for record in records):
        return None
    if any("values" in record and not isinstance(record["values"], dict) for record in records):
        return None
    observations = []
    for record in records:
        if record.get("type") in ("header", "card"):
            observations.append(classify_observation({**record, "type": "visible_asset", "title": title}))
    hands = {value["observed_hand_id"] for value in observations if value.get("kind") == "hand_label"}
    if len(hands) != 1:
        return None
    stamp = snapshot.get("timestamp")
    table = {"table": title, "table_id": identity.group(1), "hand": next(iter(hands)),
             "timestamp": stamp, "root": snapshot.get("root"), "players": {}, "seats": {},
             "window_size": snapshot.get("window_size"), "scene_size": None,
             "hero_text_bounds": [], "all_text_bounds": [], "control_bounds": [],
             "pots": [], "buttons": [], "psob_buttons": [], "actions": [], "chips": [], "hero_cards": None,
             "seat_bets": {}, "dealers": [], "seat_card_views": {},
             "boards": {"normal": None, "upper": None, "lower": None},
             "hero_folded": None, "validation": "partial", "source": "qt_scene",
             "confidence": {"hand": "confirmed", "hero_cards": "unknown", "actions": "unknown"}}
    table["table_text"] = [record for record in records if record.get("type") == "table_text"]
    table["tournament_info"] = tournament_context_for_spot(
        title, format_source="table_title", table_text=table["table_text"],
    )
    unique = {}
    for record in records:
        if record.get("type") in ("header", "card"):
            continue
        key = (record.get("type"), record.get("object"))
        if key in unique and unique[key] != record:
            if record.get("type") not in ("actionButtonData", "psobButtonData") or unique[key].get("values") != record.get("values"):
                return None
            previous = unique[key]
            unique[key] = {**previous,
                           "shown": previous.get("shown") is True or record.get("shown") is True,
                           "enabled": "true" if previous.get("enabled") == "true" or record.get("enabled") == "true" else "false",
                           "rect": record.get("rect") if record.get("shown") is True else previous.get("rect")}
        else:
            unique[key] = record
    def flag(value):
        return {"true": True, "false": False}.get(value)
    for (kind, obj), record in unique.items():
        value = record.get("values", {})
        if kind == "CSeatData":
            if value.get("bHHReplayerFlag") != "false":
                return None
            table["seats"][obj] = {"seat": value.get("iSeatIndex"), "hero": flag(value.get("bIsItMe")),
                                   "avatar": record.get("avatar"), "position": record.get("position"),
                                   "position_type": record.get("position_type"), "layout_max": value.get("iLayoutMaxPlayers"),
                                   "timestamp": stamp}
        elif kind == "CAvatarElementData":
            table["players"][obj] = {"avatar": obj, "name": value.get("sPlayerNickname"),
                                     "stack": value.get("sPlayerMoneyInBB"), "action": value.get("sPlayerAction"),
                                     "folded": flag(value.get("bIsFolded")),
                                     "sit_out": flag(value.get("bIsSitOut")), "timestamp": stamp}
        elif kind == "dealer_chip":
            table["dealers"].append({"object": obj, "active": flag(value.get("active")),
                                     "shown": record.get("shown"), "position": record.get("position"),
                                     "position_type": record.get("position_type"), "timestamp": stamp})
        elif kind == "CCompletePotData":
            table["pots"].append({"source_class": kind, "object": obj, "amount": value.get("sAmountInBB"),
                                  "complete_amount": value.get("sCompletePotAmount"), "show_bb": value.get("bShowAmountInBB"),
                                  "switch_bb": value.get("bSwitchBBDisplay"), "timestamp": stamp})
        elif kind == "actionButtonData":
            visible = record.get("shown") is True and value.get("bVisible") == "true"
            table["buttons"].append({"object": obj, "action_id": value.get("iActionId"), "text_id": value.get("sTextId"),
                                     "amount_bb": value.get("sAmountInBB"), "amount_text": value.get("sActionAmountTxt"),
                                     "show_bb": value.get("bShowAmountInBB"), "switch_bb": value.get("bSwitchBBDisplay"),
                                     "visible": visible,
                                     "enabled": record.get("enabled") == value.get("bEnabled") == "true", "timestamp": stamp})
            rect = record.get("rect")
            if (visible and isinstance(rect, dict)
                    and all(isinstance(rect.get(key), (int, float)) for key in ("x", "y", "width", "height"))
                    and rect["width"] > 0 and rect["height"] > 0):
                table["control_bounds"].append({"label": value.get("sTextId"), "rect": dict(rect)})
        elif kind == "psobButtonData":
            visible = record.get("shown") is True and value.get("bVisible") == "true"
            table["psob_buttons"].append({"object": obj, "action_id": value.get("iActionId"),
                                          "text_id": value.get("sTextId"), "amount_bb": value.get("sAmountInBB"),
                                          "amount_text": value.get("sAmountTxt"), "show_bb": value.get("bShowAmountInBB"),
                                          "switch_bb": value.get("bSwitchBBDisplay"),
                                          "visible": visible,
                                          "timestamp": stamp})
            rect = record.get("rect")
            if (visible and isinstance(rect, dict)
                    and all(isinstance(rect.get(key), (int, float)) for key in ("x", "y", "width", "height"))
                    and rect["width"] > 0 and rect["height"] > 0):
                table["control_bounds"].append({"label": value.get("sTextId"), "rect": dict(rect)})
        elif kind == "seat_chips":
            seat = record.get("seat")
            if not isinstance(seat, str) or not seat.isdecimal() or seat in table["seat_bets"]:
                return None
            table["seat_bets"][seat] = {
                "active": flag(value.get("bActive")), "amount_bb": value.get("sAmountInBB"),
                "amount_currency": value.get("sChipsAmount"), "show_bb": value.get("bShowAmountInBB"),
                "switch_bb": value.get("bSwitchBBDisplay"), "timestamp": stamp}
        elif kind == "seat_cards_view":
            seat = record.get("seat")
            if not isinstance(seat, str) or not seat.isdecimal() or seat in table["seat_card_views"]:
                return None
            table["seat_card_views"][seat] = {"count": record.get("count"), "shown": record.get("shown")}
        elif kind == "hero_text_bounds":
            rect = record.get("rect")
            if (isinstance(record.get("seat"), str) and isinstance(rect, dict)
                    and all(isinstance(rect.get(key), (int, float)) for key in ("x", "y", "width", "height"))):
                table["hero_text_bounds"].append({"seat": record["seat"], "label": record.get("label"),
                                                   "rect": dict(rect)})
        elif kind == "scene_size":
            width, height = record.get("width"), record.get("height")
            if (isinstance(width, (int, float)) and isinstance(height, (int, float))
                    and width > 0 and height > 0):
                if table["scene_size"] is not None:
                    return None
                table["scene_size"] = {"width": width, "height": height}
        elif kind == "table_text_bounds":
            rect = record.get("rect")
            if isinstance(rect, dict) and all(isinstance(rect.get(key), (int, float))
                                              for key in ("x", "y", "width", "height")):
                table["all_text_bounds"].append({"label": record.get("label"), "rect": dict(rect)})
    heroes = [seat for seat in table["seats"].values() if seat["hero"] is True]
    if len(heroes) != 1:
        return None
    hero = heroes[0]
    player = table["players"].get(hero["avatar"], {})
    table["hero_folded"] = player.get("folded")
    cards = [value["card"] for value in observations if value.get("kind") == "hero_card_observation"
             and value.get("seat") == hero["seat"]]
    if table["hero_folded"] is True:
        table["hero_cards"] = []
        table["buttons"] = []
        table["psob_buttons"] = []
        table["confidence"]["hero_cards"] = "observed"
    elif table["hero_folded"] is False and len(cards) == len(set(cards)) == 2:
        table["hero_cards"] = cards
        table["confidence"]["hero_cards"] = "observed"
    for board in table["boards"]:
        entries = [value for value in observations if value.get("kind") == "board_card_observation" and value["board"] == board]
        indices = sorted(value["index"] for value in entries)
        if len(entries) in (3, 4, 5) and indices == list(range(len(entries))):
            values = [value["card"] for value in sorted(entries, key=lambda value: value["index"])]
            if len(set(values)) == len(values):
                table["boards"][board] = values
    hero_cards = table["hero_cards"] if isinstance(table["hero_cards"], list) else []
    board_cards = [card for board_cards in table["boards"].values()
                   if isinstance(board_cards, list) for card in board_cards]
    if set(hero_cards).intersection(board_cards):
        return None
    board_views = [record for record in records
                   if record.get("type") == "board_view" and record.get("shown") is True]
    if len(board_views) == 1 and str(board_views[0].get("count", "")).isdecimal():
        count = int(board_views[0]["count"])
        normal = table["boards"]["normal"]
        if count == 0 and not any(value.get("kind") == "board_card_observation" for value in observations):
            table["boards"]["normal"] = []
        elif count not in (3, 4, 5) or normal is None or len(normal) != count:
            table["boards"]["normal"] = None
    decode_native_history(table, records)
    derive_positions(table)
    return table


FIRST_HAND_CONFIRM_MS = 1500


class QtSceneReader(QtLiveReader):
    def __init__(self, helper=HELPER):
        super().__init__(helper)
        self.process_id = None
        self._action_observations = {}
        self._position_observations = {}
        self._hero_card_observations = {}
        self._native_actions = NativeActionLedger()

    def _remember_positions(self, table):
        """Freeze only the native participant set once it is actually proved."""
        root = table["root"]
        identity = (table["table_id"], table["hand"])
        confirmed = table["confidence"]["positions"] == "confirmed"
        signature = (tuple(sorted((seat_id,
                                   table["players"].get(next((s.get("avatar") for s in table["seats"].values()
                                                               if s.get("seat") == seat_id), None), {}).get("name"))
                                  for seat_id in table["positions"]))
                     if confirmed else None)
        previous = self._position_observations.get(root)
        if previous is None or previous["identity"] != identity:
            previous = {"identity": identity, "signature": signature,
                        "dealer": table["dealer_seat"], "ambiguous": False}
        else:
            if (confirmed and previous["signature"] is not None
                    and previous["signature"] != signature):
                previous["ambiguous"] = True
            if confirmed and previous["dealer"] is not None and previous["dealer"] != table["dealer_seat"]:
                previous["ambiguous"] = True
            if confirmed and previous["signature"] is None:
                previous["signature"] = signature
                previous["dealer"] = table["dealer_seat"]
        self._position_observations[root] = previous
        if previous["ambiguous"]:
            table.update(dealer_seat=None, positions={}, position_order=[], hero_position=None)
            table["confidence"].update(dealer="unknown", positions="unknown")
            table["position_status"] = "Occupation/dealer modifié pendant la main : positions inconnues"

    def _remember_hero_cards(self, table):
        """Promote cards only after same-hand temporal evidence.

        A pair needs either (1) an observed appearance/change after this hand
        ID's first complete snapshot, or (2) two consecutive complete snapshots
        with the same pair when that pair differs from the last confirmed pair
        of the previous hand. Memory is isolated by Qt root.
        """
        root = table["root"]
        identity = (table["table_id"], table["hand"])
        cards = table.get("hero_cards")
        cards = tuple(cards) if isinstance(cards, list) and len(cards) == 2 else None
        stamp = table.get("timestamp")
        valid_stamp = isinstance(stamp, (int, float)) and not isinstance(stamp, bool)
        previous = self._hero_card_observations.get(root)
        if previous is None or previous["identity"] != identity:
            prior_confirmed = previous.get("confirmed") if previous else None
            state = {"identity": identity, "first": cards, "candidate": cards,
                     "streak": 1 if cards else 0, "confirmed": None,
                     "prior_confirmed": prior_confirmed,
                     "timestamp": stamp if valid_stamp else None,
                     "since": stamp if (cards and valid_stamp) else None}
        else:
            state = previous
            consecutive_time = (valid_stamp and isinstance(state.get("timestamp"), (int, float))
                                and stamp > state["timestamp"])
            if cards is None:
                state["candidate"], state["streak"], state["since"] = None, 0, None
            elif cards == state["candidate"]:
                state["streak"] = state["streak"] + 1 if consecutive_time else 1
                if not consecutive_time:
                    state["since"] = stamp if valid_stamp else None
            else:
                state["candidate"], state["streak"] = cards, 1
                state["since"] = stamp if valid_stamp else None
                if consecutive_time and cards != state["first"]:
                    state["confirmed"] = cards
            state["timestamp"] = stamp if valid_stamp else None
        if (cards is not None and state["streak"] >= 2
                and state["prior_confirmed"] is not None
                and cards != state["prior_confirmed"]):
            state["confirmed"] = cards
        # Premiere main vue sur cette table (demarrage de Solvia / table ouverte) :
        # aucune main precedente pour exclure des cartes perimees. On confirme une
        # paire restee identique sur des snapshots consecutifs pendant au moins
        # FIRST_HAND_CONFIRM_MS (un reste d'affichage de la main precedente ne dure pas).
        since = state.get("since")
        if (cards is not None and state.get("confirmed") is None
                and state["prior_confirmed"] is None and state["streak"] >= 2
                and valid_stamp and isinstance(since, (int, float))
                and stamp - since >= FIRST_HAND_CONFIRM_MS):
            state["confirmed"] = cards
        if table.get("hero_folded") is True:
            state["confirmed"] = ()
            table["hero_cards"] = []
            table["confidence"]["hero_cards"] = "confirmed"
        elif cards is not None and state.get("confirmed") == cards:
            table["confidence"]["hero_cards"] = "confirmed"
        else:
            table["hero_cards"] = None
            table["confidence"]["hero_cards"] = "unknown"
        self._hero_card_observations[root] = state

    def _remember_visible_labels(self, table):
        """Keep observed label changes by hand; never promote them to played actions."""
        root = table["root"]
        identity = (table["table_id"], table["hand"])
        stamp = table["timestamp"]
        previous = self._action_observations.get(root)
        if table["hero_folded"] is True:
            self._action_observations.pop(root, None)
            table["observed_action_labels"] = []
            table["action_history_confirmed"] = False
            return
        if (previous is None or previous["identity"] != identity
                or not isinstance(stamp, (int, float))
                or not isinstance(previous["timestamp"], (int, float))
                or stamp <= previous["timestamp"] or stamp - previous["timestamp"] > 1500):
            previous = {"identity": identity, "timestamp": stamp, "labels": {}, "events": []}
        current = {}
        board = table["boards"].get("normal")
        street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(
            len(board) if isinstance(board, list) else -1)
        for seat in table["seats"].values():
            seat_id = seat.get("seat")
            player = table["players"].get(seat.get("avatar"), {})
            name, label = player.get("name"), player.get("action")
            if not seat_id or not name:
                continue
            key = (seat_id, name)
            current[key] = label
            if key in previous["labels"] and previous["labels"][key] != label and label:
                previous["events"].append({"seat": seat_id, "player": name,
                                           "label": label, "street_observed": street,
                                           "timestamp": stamp,
                                           "confidence": "visible_label_only"})
        previous["labels"] = current
        previous["timestamp"] = stamp
        previous["events"] = previous["events"][-100:]
        self._action_observations[root] = previous
        table["observed_action_labels"] = list(previous["events"])
        table["action_history_confirmed"] = False

    def start(self):
        if self._session is not None:
            return
        device = frida.get_local_device()
        targets = [p for p in device.enumerate_processes() if p.name.lower() == "pokerclient.exe"]
        if len(targets) != 1:
            raise RuntimeError("client PMU absent ou plusieurs clients : sélection ambiguë")
        self.process_id = targets[0].pid
        self._closed = False
        self.error = None
        try:
            self._session = device.attach(targets[0].pid)
            self._session.on("detached", self._on_detached)
            source = build_source().replace("VISUAL_HELPER_PATH", json.dumps(str(Path(__file__).parent / "temp/qt_visual_children_points3.dll")))
            source = source.replace("HELPER_PATH", json.dumps(str(HELPER)))
            self._script = self._session.create_script(source)
            self._script.on("message", self._on_message)
            self._script.load()
        except Exception:
            self.close()
            raise

    def _on_message(self, message, data):
        payload = message.get("payload", {}) if isinstance(message, dict) else {}
        if payload.get("type") == "failure":
            self._on_detached(payload.get("error", "snapshot failed"))
            return
        if payload.get("type") in ("native_action_insert", "native_action_amount"):
            with self._lock:
                if self._closed or self.error:
                    return
                try:
                    table = decode_scene(payload.get("scene") or {})
                    if table is not None:
                        self._remember_positions(table)
                    if payload["type"] == "native_action_amount":
                        self._native_actions.amount(payload, table)
                    else:
                        self._native_actions.insert(payload, table)
                except (TypeError, ValueError, KeyError, AttributeError):
                    self._native_actions.invalidate()
            return
        if payload.get("type") != "snapshot":
            if isinstance(message, dict) and message.get("type") == "error":
                super()._on_message(message, data)
            return
        try:
            table = decode_scene(payload)
        except (TypeError, ValueError, KeyError, AttributeError):
            table = None
        key = payload.get("root")
        if not isinstance(key, str) or not key:
            self._on_detached("snapshot without window identity")
            return
        with self._lock:
            if self._closed or self.error:
                return
            if table is None:
                self._latest.pop(key, None)
                self._action_observations.pop(key, None)
                self._position_observations.pop(key, None)
                card_state = self._hero_card_observations.get(key)
                if card_state is not None:
                    card_state["candidate"], card_state["streak"] = None, 0
                    card_state["timestamp"] = None
                # Keep the hand ledger across incomplete visual snapshots. It is
                # only consumed again after a fresh, complete scene arrives.
            else:
                self._remember_positions(table)
                self._remember_hero_cards(table)
                self._remember_visible_labels(table)
                self._native_actions.snapshot(table)
                self._latest[key] = table

    def _on_detached(self, reason, *_args):
        super()._on_detached(reason, *_args)
        with self._lock:
            self._action_observations.clear()
            self._position_observations.clear()
            self._hero_card_observations.clear()
            self._native_actions.clear()

    def close(self):
        super().close()
        self.process_id = None
        with self._lock:
            self._action_observations.clear()
            self._position_observations.clear()
            self._hero_card_observations.clear()
            self._native_actions.clear()

    def reliable_tables(self, now_ms=None, max_age_ms=1500):
        now_ms = time.time() * 1000 if now_ms is None else now_ms
        tables = [table for table in self.poll() if isinstance(table.get("timestamp"), (int, float))
                  and 0 <= now_ms - table["timestamp"] <= max_age_ms]
        counts = {}
        for table in tables:
            counts[table["table_id"]] = counts.get(table["table_id"], 0) + 1
        return [table for table in tables if counts[table["table_id"]] == 1]
