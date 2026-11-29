"""Mémoire de la main en cours, pour n'envoyer que le delta au modèle.

Aucun calcul de poker : on retient les conseils déjà renvoyés et les
actions lues, puis on oublie tout ça quand la main change. La session
modèle, elle, reste ouverte.
"""
from __future__ import annotations

from copy import deepcopy
import json


_SNAPSHOT_FIELDS = (
    "timestamp", "table", "table_id", "hand", "hero_cards", "boards",
    "buttons", "seat_bets", "pots", "display_pot", "dealer_seat",
    "players", "seats", "positions", "positions_source",
    "visible_action_indicators", "action_history", "actions",
    "action_history_confirmed", "action_history_source", "confidence",
    "stars_facing", "hero_folded",
)


class HandMemory:
    def __init__(self):
        self.hand_id = None
        self.entries = []
        self.last_actions = []
        self.last_board = []
        self.restarted = False
        self.snapshots = []
        self.action_events = []
        self._event_ids = []
        self._event_index = {}
        self._snapshot_signatures = set()

    def _forget_hand_data(self):
        self.entries = []
        self.last_actions = []
        self.last_board = []
        self.snapshots = []
        self.action_events = []
        self._event_ids = []
        self._event_index = {}
        self._snapshot_signatures = set()

    def observe(self, hand_id):
        """À appeler avant le conseil. Vrai si la main vient d'être oubliée."""
        if self.hand_id is None:
            self.hand_id = hand_id
            self.restarted = False
            return False
        if hand_id != self.hand_id:
            self._forget_hand_data()
            self.hand_id = hand_id
            self.restarted = True
            return True
        return False

    @staticmethod
    def _snapshot(table):
        """Keep decoded decision fields; Cocos' raw tree is large and not needed here."""
        return {
            key: deepcopy(table[key])
            for key in _SNAPSHOT_FIELDS
            if key in table
        }

    @staticmethod
    def _action_rows(table):
        rows = []
        for key in ("action_history", "actions"):
            values = table.get(key)
            if isinstance(values, list):
                rows.extend(row for row in values if isinstance(row, dict))
        return rows

    @staticmethod
    def _event_signature(row):
        street = row.get("street")
        seat = row.get("seat")
        action = row.get("action")
        if street is None or seat is None or action is None:
            return None
        return str(street), str(seat), str(action)

    @staticmethod
    def _subsequence(needle, haystack):
        cursor = iter(haystack)
        return all(any(candidate == item for candidate in cursor) for item in needle)

    def _merge_event(self, current, incoming):
        old_confidence = dict(current.get("confidence") or {})
        new_confidence = dict(incoming.get("confidence") or {})

        if new_confidence.get("action") == "confirmed":
            old_confidence["action"] = "confirmed"
            if incoming.get("source"):
                current["source"] = incoming["source"]
        elif "action" not in old_confidence and new_confidence.get("action"):
            old_confidence["action"] = new_confidence["action"]

        new_amount = incoming.get("total_bb")
        if isinstance(new_amount, (int, float)) and not isinstance(new_amount, bool):
            old_amount = current.get("total_bb")
            old_amount_confirmed = old_confidence.get("amount") == "confirmed"
            new_amount_confirmed = new_confidence.get("amount") == "confirmed"
            if old_amount is None or (new_amount_confirmed and not old_amount_confirmed):
                current["total_bb"] = new_amount
                if new_confidence.get("amount"):
                    old_confidence["amount"] = new_confidence["amount"]
            elif (new_amount_confirmed and old_amount_confirmed
                  and abs(float(old_amount) - float(new_amount)) > 0.0001):
                old_confidence["amount"] = "conflict"
                current["amount_conflict"] = [old_amount, new_amount]

        for key, value in incoming.items():
            if key in ("confidence", "total_bb", "source") or value is None:
                continue
            current.setdefault(key, deepcopy(value))
        current["confidence"] = old_confidence

    def _merge_event_order(self, incoming_ids):
        old_order = list(self._event_ids)
        if self._subsequence(old_order, incoming_ids):
            self._event_ids = list(incoming_ids)
            return

        order = old_order
        for index, event_id in enumerate(incoming_ids):
            if event_id in order:
                continue
            next_anchor = next(
                (candidate for candidate in incoming_ids[index + 1:] if candidate in order),
                None,
            )
            if next_anchor is not None:
                insert_at = order.index(next_anchor)
            else:
                previous_anchor = next(
                    (candidate for candidate in reversed(incoming_ids[:index]) if candidate in order),
                    None,
                )
                insert_at = order.index(previous_anchor) + 1 if previous_anchor is not None else len(order)
            order.insert(insert_at, event_id)
        self._event_ids = order

    def observe_snapshot(self, table):
        """Accumulate one reader JSON for this hand and return its merged state.

        Repeated snapshots are retained once. Actions keep the reader's original
        confidence and source; a later snapshot may add a confirmed amount or
        action label, but this layer never fabricates either.
        """
        if not isinstance(table, dict):
            return table
        # This accumulator is specifically for the decoded PokerStars Cocos
        # reader stream. Leave other reader contracts byte-for-byte intact.
        if table.get("source") != "pokerstars_cocos":
            return deepcopy(table)
        hand_id = table.get("hand")
        if not isinstance(hand_id, str) or not hand_id:
            return deepcopy(table)

        if self.hand_id is None:
            self.hand_id = hand_id
            self.restarted = False
        elif self.hand_id != hand_id:
            self._forget_hand_data()
            self.hand_id = hand_id
            self.restarted = True

        snapshot = self._snapshot(table)
        fingerprint_state = dict(snapshot)
        fingerprint_state.pop("timestamp", None)
        fingerprint = json.dumps(
            fingerprint_state, sort_keys=True, ensure_ascii=False, default=str,
        )
        if fingerprint not in self._snapshot_signatures:
            self._snapshot_signatures.add(fingerprint)
            self.snapshots.append(snapshot)

        occurrence = {}
        incoming_ids = []
        for row in self._action_rows(table):
            signature = self._event_signature(row)
            if signature is None:
                continue
            ordinal = occurrence.get(signature, 0)
            occurrence[signature] = ordinal + 1
            event_id = (*signature, ordinal)
            incoming_ids.append(event_id)
            existing = self._event_index.get(event_id)
            if existing is None:
                self._event_index[event_id] = deepcopy(row)
            else:
                self._merge_event(existing, row)
        if incoming_ids:
            self._merge_event_order(incoming_ids)

        self.action_events = [
            deepcopy(self._event_index[event_id])
            for event_id in self._event_ids
        ]
        merged = deepcopy(table)
        events = deepcopy(self.action_events)
        if events:
            merged["action_history"] = [row for row in events if row.get("street") == "preflop"]
            merged["actions"] = [row for row in events if row.get("street") != "preflop"]
        return merged

    def clear(self):
        self.hand_id = None
        self._forget_hand_data()
        self.restarted = False

    def record(self, spot, advice):
        decision = advice.get("decision") if isinstance(advice.get("decision"), dict) else {}
        self.entries.append({
            "street": spot.get("street"),
            "action": decision.get("action"),
            "size_bb": decision.get("size_bb"),
            "reason": advice.get("reason") or "",
        })
        self.last_actions = [dict(item) for item in (spot.get("actions") or [])]
        self.last_board = list(spot.get("board") or [])
        self.restarted = False

    def delta_actions(self, spot):
        current = list(spot.get("actions") or [])
        previous = self.last_actions or []
        if current[:len(previous)] == previous:
            return current[len(previous):]
        return current
