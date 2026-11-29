"""Evidence-gated action ledger from native current-hand models and inserts."""
from __future__ import annotations

from copy import deepcopy
import math
import os
import re
from live_advice import _amount_bb
from qt_model_history import Unresolved, missing_units, reconstruct

STREETS = {
    "table_pre_flop_txt": "preflop", "table_flop_txt": "flop",
    "table_turn_txt": "turn", "table_river_txt": "river",
}
# Actual QString roles in CHudActionHistoryItemData.pRoundActionsModel.
ACTION_LABELS = {
    "btn_fold_txt": "FOLD", "btn_check_txt": "CHECK",
    "action_call_txt": "CALL", "action_bet_txt": "BET",
    "bet_type_raise_short_txt": "RAISE",
}
_REFERENCED_ACTION_LABELS = {
    "{ref:action_call_txt}(2)": "action_call_txt",
    "{ref:bet_type_raise_short_txt}(2)": "bet_type_raise_short_txt",
}


# PMU fusionne les actions consécutives de même type d'un joueur sur une street :
# "{ref:bet_type_raise_short_txt}(2)" = relance puis sur-relance (main 9159509349).
_REPEAT_LABEL = re.compile(r"^\{ref:([A-Za-z0-9_]+)\}\((\d+)\)$")


def _split_action_label(label):
    """Return (native label, repeat count) for a native history row label."""
    if isinstance(label, str):
        match = _REPEAT_LABEL.match(label)
        if match and int(match.group(2)) >= 1:
            return match.group(1), int(match.group(2))
    return _REFERENCED_ACTION_LABELS.get(label, label), 1


def _canonical_action_label(label):
    """Normalize native Qt reference forms, including the repeat counter."""
    return _split_action_label(label)[0]


def _hero_to_act(table):
    """Require an active action-bar control; PSOBs are pre-action shortcuts."""
    if table.get("hero_folded") is not False:
        return False
    buttons = table.get("buttons")
    buttons = buttons if isinstance(buttons, list) else []
    active_buttons = [b for b in buttons if isinstance(b, dict)
                      and b.get("visible") is True and b.get("enabled") is True]
    active = [str(b.get("action_id")) for b in active_buttons
              if str(b.get("action_id")) in {"0", "3", "4", "7", "23"}]
    response = [a for a in active if a in {"3", "4"}]
    if not response and sorted(active) == ["0", "7"]:
        response = ["7"]
    return len(response) == 1 and len(active) == len(set(active))


def decode_native_history(table, records):
    table.update(native_action_history={}, native_history_valid=False,
                 action_history=[], action_history_confirmed=False)
    physical = [s for s in table["seats"].values() if isinstance(s.get("seat"), str)
                and s["seat"].isdecimal() and int(s["seat"]) > 0]
    seats = {s["seat"]: table["players"].get(s.get("avatar"), {}).get("name") for s in physical}
    if len(seats) != len(physical):
        return
    expected = {seat: name for seat, name in seats.items() if isinstance(name, str) and name.strip()}
    histories = {}
    for record in records:
        if record.get("type") != "native_history":
            continue
        seat, player, rows = record.get("seat"), record.get("player"), record.get("rows")
        if seat in histories or seat not in seats or player != seats[seat]:
            return
        if rows == []:
            # An empty native history is a complete observation of zero rows.
            # Participation is established separately from cards or a posted
            # blind/action; an empty model must not invalidate other actors.
            histories[seat] = {"player": player,
                               "streets": {street: [] for street in STREETS.values()}}
            continue
        if not isinstance(rows, list) or len(rows) != 4:
            return
        rounds = {}
        for index, row in enumerate(rows):
            if (not isinstance(row, dict) or isinstance(row.get("index"), bool) or row.get("index") != index
                    or row.get("street") not in STREETS or row["street"] in rounds
                    or not isinstance(row.get("actions"), list) or len(row["actions"]) > 100):
                return
            actions = []
            for number, action in enumerate(row["actions"]):
                if (not isinstance(action, dict) or isinstance(action.get("index"), bool) or action.get("index") != number
                        or not isinstance(action.get("label"), str)):
                    return
                label, repeat = _split_action_label(action["label"])
                actions.append({"index": number, "label": label, "action": ACTION_LABELS.get(label),
                                "repeat": repeat,
                                "confidence": "confirmed" if label in ACTION_LABELS else "unknown"})
            rounds[row["street"]] = actions
        if set(rounds) != set(STREETS):
            return
        histories[seat] = {"player": player, "streets": {STREETS[k]: v for k, v in rounds.items()}}
    table["native_action_history"] = histories
    if not expected or any(seat not in histories for seat in expected):
        return
    table["native_history_valid"] = True


def _tokens(table):
    return {(seat, street, a["index"], a["label"])
            for seat, h in table.get("native_action_history", {}).items()
            for street, actions in h["streets"].items() for a in actions}


def _baseline(table):
    if not table.get("native_history_valid") or _tokens(table) or table["boards"].get("normal") != []:
        return False
    pots = table.get("pots", [])
    if (len(pots) != 1 or pots[0].get("show_bb") != "true"
            or pots[0].get("switch_bb") != "true"):
        return False
    bets = [v for v in table.get("seat_bets", {}).values() if v.get("active") is True]
    amounts = [_amount_bb(v.get("amount_bb")) for v in bets]
    if (len(bets) not in (2, 3)
            or any(v.get("show_bb") != "true" or v.get("switch_bb") != "true" for v in bets)
            or any(amount not in (.5, 1.0) for amount in amounts)
            or amounts.count(.5) != 1 or amounts.count(1.0) != len(amounts) - 1
            or _amount_bb(pots[0].get("amount")) != sum(amounts)):
        return False
    # For the three-post case, the extra big-blind-sized contribution is only
    # accepted after native positions identify a real BB and a distinct seat.
    if len(bets) == 3:
        positions = table.get("positions", {})
        by_amount = {seat: _amount_bb(value.get("amount_bb"))
                     for seat, value in table.get("seat_bets", {}).items()
                     if value.get("active") is True}
        small = [seat for seat, amount in by_amount.items() if amount == .5]
        bigs = [seat for seat, amount in by_amount.items() if amount == 1.0]
        if (len(small) != 1 or len(bigs) != 2
                or positions.get(small[0]) not in ("SB", "BTN/SB")
                or sum(positions.get(seat) == "BB" for seat in bigs) != 1):
            return False
    return True


class NativeActionLedger:
    def __init__(self):
        import os
        self.reconcile_pending = os.environ.get("POKERLIVE_RECONCILE_PENDING_AMOUNTS") == "1"
        self.retain_folded = os.environ.get("POKERLIVE_RETAIN_FOLDED_PARTICIPANTS") == "1"
        self.resolve_allin_labels = os.environ.get("POKERLIVE_RESOLVE_ALLIN_LABEL") == "1"
        self.recover_missing_checks = os.environ.get("POKERLIVE_RECOVER_MISSING_CHECKS") == "1"
        self.history_pot_guard = os.environ.get("POKERLIVE_HISTORY_POT_GUARD") == "1"
        self.recover_bb_preflop_check = os.environ.get("POKERLIVE_RECOVER_BB_PREFLOP_CHECK") == "1"
        self.recover_missing_actions = os.environ.get("POKERLIVE_RECOVER_MISSING_ACTIONS") == "1"
        self.recover_blind_baseline = os.environ.get("POKERLIVE_RECOVER_BLIND_BASELINE") == "1"
        # Filet de sécurité par défaut : reconstruction depuis le modèle natif (0 pour couper).
        self.model_history = os.environ.get("POKERLIVE_MODEL_HISTORY", "1") != "0"
        self.states = {}
        self.last_sequence = 0
        self.last_event = None

    def clear(self):
        self.states.clear()
        self.last_sequence = 0
        self.last_event = None

    def discard(self, root):
        self.states.pop(root, None)

    @staticmethod
    def _mark_invalid(state, reason):
        state["invalid"] = True
        reasons = state.setdefault("invalid_reasons", [])
        if reason not in reasons:
            reasons.append(reason)

    def invalidate(self, root=None):
        for key, state in self.states.items():
            if root is None or key == root:
                self._mark_invalid(state, "native event decode failure")

    def _state(self, table):
        root, identity = table["root"], (table["table_id"], table["hand"])
        state = self.states.get(root)
        if state is None or state["identity"] != identity:
            state = {"identity": identity, "baseline": False, "invalid": False,
                     "invalid_reasons": [], "events": [], "stamp": None}
            self.states[root] = state
        return state

    def prime(self, table):
        state = self._state(table)
        if not state["events"] and not state["invalid"] and _baseline(table):
            state["baseline"] = True
            if self.reconcile_pending or self.history_pot_guard:
                blinds = {}
                for seat, v in table.get("seat_bets", {}).items():
                    if v.get("active") is True:
                        amount = _amount_bb(v.get("amount_bb"))
                        if amount is not None:
                            blinds[seat] = amount
                state["blinds"] = blinds

    def _recover_blind_baseline(self, table, state):
        """Recover directly visible posts after a complete prefix of native folds.

        No action is inferred. In particular, a model already containing actions
        at startup cannot supply their missing insert order. Two observations
        are required, so the posts are proved before the published snapshot.
        """
        if state["baseline"] or not self.history_pot_guard or state["invalid"]:
            return
        previous = state.pop("blind_baseline_candidate", None)
        events = sorted(state["events"], key=lambda e: e["sequence"])
        stamp = table.get("timestamp")
        positions = table.get("positions", {})
        if (not isinstance(stamp, (int, float)) or isinstance(stamp, bool)
                or not math.isfinite(stamp) or not table.get("native_history_valid")
                or table.get("confidence", {}).get("positions") != "confirmed"
                or not positions or not events
                or len(events) != len(_tokens(table))
                or _tokens(table) != {(e["seat"], e["street"], e["index"], e["label"])
                                     for e in events}
                or any(e["street"] != "preflop" or e["action"] != "FOLD"
                       or e["index"] != 0 or e["confidence"].get("action") != "confirmed"
                       or e["confidence"].get("order") != "confirmed"
                       or not isinstance(e.get("timestamp"), (int, float))
                       or isinstance(e.get("timestamp"), bool)
                       or not math.isfinite(e["timestamp"]) or e["timestamp"] >= stamp
                       for e in events)):
            return
        # The old baseline predicate audits the actual chip/pot observations;
        # only its zero-actions precondition is evaluated on an empty view.
        empty_view = {**table, "native_action_history": {}}
        if not _baseline(empty_view):
            return
        blinds = {seat: _amount_bb(chips.get("amount_bb"))
                  for seat, chips in table.get("seat_bets", {}).items()
                  if chips.get("active") is True}
        if (any(seat not in positions for seat in blinds)
                or any(e["seat"] in blinds for e in events)
                or sum(positions.get(s) in ("SB", "BTN/SB") and v == .5
                       for s, v in blinds.items()) != 1
                or sum(positions.get(s) == "BB" and v == 1 for s, v in blinds.items()) != 1):
            return
        candidate = {**state, "baseline": True, "blinds": blinds}
        turn = self._recovery_turn(table, candidate)
        if turn is None or self._history_pot_problem(table, candidate) is not None:
            return
        players = {}
        for seat in table.get("seats", {}).values():
            if seat.get("seat") not in positions:
                continue
            player = table.get("players", {}).get(seat.get("avatar"), {})
            stack = _amount_bb(player.get("stack"))
            name = player.get("name")
            if (not isinstance(name, str) or not name.strip() or stack is None
                    or not math.isfinite(stack) or stack <= 0):
                return
            players[seat["seat"]] = (name, stack)
        if set(players) != set(positions):
            return
        proof = {"timestamp": stamp, "positions": deepcopy(positions), "players": players,
                 "blinds": blinds, "tokens": _tokens(table)}
        if (previous is not None and previous["timestamp"] < stamp
                and all(previous[k] == proof[k] for k in ("positions", "players", "blinds", "tokens"))):
            state["baseline"] = True
            state["blinds"] = blinds
            state["blind_baseline_proof"] = previous
        else:
            state["blind_baseline_candidate"] = proof

    def _recover_bb_option_check(self, table, state, actual, captured):
        """Place the sole evidenced BB CHECK after a complete unraised prefix."""
        if (not state["baseline"] or state["invalid"] or not table.get("native_history_valid")
                or table.get("confidence", {}).get("positions") != "confirmed"):
            return
        heroes = [s.get("seat") for s in table.get("seats", {}).values() if s.get("hero") is True]
        if len(heroes) != 1:
            return
        seat = heroes[0]
        positions = table.get("positions", {})
        token = (seat, "preflop", 0, "btn_check_txt")
        if positions.get(seat) != "BB" or actual - captured != {token} or not captured <= actual:
            return
        events = sorted(state["events"], key=lambda e: e["sequence"])
        preflop = [e for e in events if e["street"] == "preflop"]
        if (not preflop or len(captured) != len(events)
                or {e["seat"] for e in preflop} != set(positions) - {seat}
                or len(preflop) != len(positions) - 1
                or any(e["index"] != 0 or e["action"] not in ("CALL", "FOLD")
                       or e["confidence"]["action"] != "confirmed"
                       or e["confidence"].get("order") != "confirmed"
                       or e["confidence"]["amount"] == "unknown"
                       or (e["action"] == "CALL" and e["total_bb"] != 1.0) for e in preflop)
                or any(isinstance(e.get("timestamp"), bool)
                       or not isinstance(e.get("timestamp"), (int, float))
                       or not math.isfinite(e["timestamp"])
                       or e["timestamp"] >= table["timestamp"] for e in events)
                or events[:len(preflop)] != preflop):
            return
        left = preflop[-1]["sequence"]
        right = events[len(preflop)]["sequence"] if len(events) > len(preflop) else self.last_sequence + 1
        if left >= right:
            return
        event = {"sequence": (left + right) / 2, "timestamp": table["timestamp"],
                 "seat": seat, "player": table["native_action_history"][seat]["player"],
                 "street": "preflop", "index": 0, "label": "btn_check_txt", "action": "CHECK",
                 "position": "BB", "total_bb": None,
                 "confidence": {"action": "confirmed", "amount": "not_applicable",
                                "order": "derived: BB option check"}}
        events.insert(len(preflop), event)
        state["events"] = events

    def insert(self, payload, table):
        sequence = payload.get("sequence")
        fingerprint = (payload.get("owner"), payload.get("first"), payload.get("last"), payload.get("rows"),
                       None if table is None else (table["table_id"], table["hand"]))
        if sequence == self.last_sequence and fingerprint == self.last_event:
            return
        sequence_bad = (isinstance(sequence, bool) or not isinstance(sequence, int)
                        or sequence != self.last_sequence + 1)
        if sequence_bad:
            for state in self.states.values():
                self._mark_invalid(state, "native action sequence gap or duplicate")
        if isinstance(sequence, int) and not isinstance(sequence, bool):
            self.last_sequence = sequence
            self.last_event = deepcopy(fingerprint)
        if table is None:
            root = payload.get("owner", {}).get("root")
            if root in self.states:
                self._mark_invalid(self.states[root], "native insert without decodable scene")
            return
        state = self._state(table)
        if sequence_bad:
            self._mark_invalid(state, "native action sequence gap or duplicate")
        if self.retain_folded:
            from qt_positions import retain_folded_participants
            retain_folded_participants(table, state)
        owner, first, last = payload.get("owner", {}), payload.get("first"), payload.get("last")
        street = STREETS.get(owner.get("street"))
        seat = owner.get("seat")
        h = table.get("native_action_history", {}).get(seat, {})
        values = h.get("streets", {}).get(street, [])
        if (owner.get("root") != table["root"] or owner.get("table") != table["table"]
                or owner.get("player") != h.get("player") or street is None
                or isinstance(first, bool) or not isinstance(first, int) or first != last
                or first < 0 or first >= len(values)):
            self._mark_invalid(state, "insert payload disagrees with native model")
            return
        observed = values[first]
        row_values = payload.get("rows", [])
        if (not isinstance(row_values, list) or len(row_values) != len(values)
                or any(row.get("index") != i
                       or _canonical_action_label(row.get("label")) != values[i]["label"]
                       for i, row in enumerate(row_values) if isinstance(row, dict))
                or any(not isinstance(row, dict) for row in row_values)):
            self._mark_invalid(state, "insert rows disagree with native model")
            return
        existing = {e["index"] for e in state["events"] if e["seat"] == seat and e["street"] == street
                    and e.get("index") is not None}
        if len(existing) != first:
            self._mark_invalid(state, "insert prefix missing before observed index")
        event = {"sequence": sequence, "timestamp": payload.get("timestamp"), "seat": seat,
                 "player": h["player"], "street": street, "index": first,
                 "label": observed["label"], "action": observed["action"],
                 "position": table.get("positions", {}).get(seat), "total_bb": None,
                 "confidence": {"action": observed["confidence"], "order": "confirmed",
                                "amount": "not_applicable" if observed["action"] in ("FOLD", "CHECK") else "unknown"}}
        state["events"].append(event)
        row_amount = row_values[first].get("amount")
        if isinstance(row_amount, str) and row_amount.strip():
            chips = table.get("seat_bets", {}).get(seat, {})
            self.amount({"root": table["root"], "table": table["table"],
                         "hand": table["hand"], "sequence": sequence,
                         "seat": seat, "street": owner.get("street"),
                         "index": first,
                         "values": {"sAmountInBB": row_amount,
                                    "bActive": "true" if chips.get("active") is True else "false",
                                    "bShowAmountInBB": chips.get("show_bb"),
                                    "bSwitchBBDisplay": chips.get("switch_bb")}}, table,
                         source="native")
        if len(state["events"]) > 400:
            self._mark_invalid(state, "ledger event limit exceeded")
            state["events"] = state["events"][-400:]

    def amount(self, payload, table, source="native_action_amount"):
        state = self.states.get(payload.get("root"))
        if state is None or state["identity"][1] != payload.get("hand"):
            return
        events = [e for e in state["events"] if e["sequence"] == payload.get("sequence")
                  and e["seat"] == payload.get("seat") and e["index"] == payload.get("index")
                  and e["street"] == STREETS.get(payload.get("street"))]
        if len(events) != 1:
            self._mark_invalid(state, "amount event has no unique action ledger entry")
            return
        event, values = events[0], payload.get("values", {})
        amount = _amount_bb(values.get("sAmountInBB"))
        if (event.get("amount_source") == "derived: call to confirmed street max"
                and (amount is None or amount != event.get("total_bb"))):
            self._mark_invalid(state, "native amount conflicts with derived call amount")
            return
        if (event.get("total_bb") is not None
                and (amount is None or event.get("total_bb") != amount)):
            self._mark_invalid(state, "conflicting native action amounts")
            return
        chips = table.get("seat_bets", {}).get(event["seat"], {}) if table else {}
        board = table.get("boards", {}).get("normal") if table else None
        if (table is None or table["root"] != payload.get("root")
                or (table["table_id"], table["hand"]) != state["identity"]
                or table["table"] != payload.get("table")
                or (event["seat"], event["street"], event["index"], event["label"]) not in _tokens(table)
                or not isinstance(board, list)
                or len(board) != {"preflop": 0, "flop": 3, "turn": 4, "river": 5}[event["street"]]
                or chips.get("active") is not True or chips.get("amount_bb") != values.get("sAmountInBB")
                or chips.get("show_bb") != "true" or chips.get("switch_bb") != "true"):
            return
        if (event["action"] not in ("CALL", "BET", "RAISE") or values.get("bActive") != "true"
                or values.get("bShowAmountInBB") != "true" or values.get("bSwitchBBDisplay") != "true"):
            return
        if amount is None or amount <= 0:
            return
        event["total_bb"] = amount
        event["confidence"]["amount"] = "confirmed"
        if event.get("amount_source") not in (
                "derived: call to confirmed street max", "derived: all-in label + later snapshot chips"):
            event["amount_source"] = source

    def _reconcile_pending_amounts(self, table, state, actual_tokens):
        if not state["baseline"] or state["invalid"] or not table.get("native_history_valid"):
            return
        
        street_map = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
        boards = table.get("boards", {}).get("normal")
        if not isinstance(boards, list):
            return
        current_street_len = len(boards)
        
        # Find which street the current snapshot represents
        current_street = next((s for s, l in street_map.items() if l == current_street_len), None)
        if current_street is None:
            return

        events = sorted(state["events"], key=lambda e: e["sequence"])
        for i, e in enumerate(events):
            if (e["action"] not in ("BET", "RAISE") 
                or e["confidence"]["amount"] != "unknown" 
                or e["total_bb"] is not None):
                continue
            
            token = (e["seat"], e["street"], e["index"], e["label"])
            if token not in actual_tokens:
                continue
            
            seat, street = e["seat"], e["street"]
            
            # 1. Same street
            if street != current_street:
                continue
            
            # 2. No later action by same seat on this street
            seat_hist = table.get("native_action_history", {}).get(seat, {}).get("streets", {}).get(street, [])
            if len(seat_hist) != e["index"] + 1:
                continue
            # Ligne répétée "(N)" : la mise visible appartient à la dernière répétition.
            if (seat_hist[e["index"]].get("repeat") or 1) != (e.get("repeat") or 1):
                continue
            if any(ev["seat"] == seat and ev["street"] == street and ev["index"] > e["index"] for ev in events):
                continue
                
            # 3. Valid chips in snapshot
            chips = table.get("seat_bets", {}).get(seat, {})
            if not (chips.get("active") is True and chips.get("show_bb") == "true" and chips.get("switch_bb") == "true"):
                continue
            amount = _amount_bb(chips.get("amount_bb"))
            if amount is None or amount <= 0:
                continue
                
            # 4. Prior commitment check
            prior = 0.0
            if street == "preflop" and e["index"] == 0:
                prior = state.get("blinds", {}).get(seat, 0.0)
            elif e["index"] == 0:
                prior = 0.0
            else:
                prev_ev = next((ev for ev in reversed(events[:i]) if ev["seat"] == seat and ev["street"] == street), None)
                if prev_ev is None or prev_ev["total_bb"] is None or prev_ev["confidence"]["amount"] != "confirmed":
                    continue
                prior = prev_ev["total_bb"]
            
            if amount <= prior:
                continue
                
            # 5. Earlier events on street must be confirmed and amount must be strictly greater
            earlier_bets = [ev for ev in events[:i] if ev["street"] == street and ev["action"] in ("BET", "RAISE")]
            if any(ev["total_bb"] is None or ev["confidence"]["amount"] != "confirmed" for ev in earlier_bets):
                continue
            
            max_prior_bet = max([ev["total_bb"] for ev in earlier_bets], default=0.0)
            if amount <= max_prior_bet:
                continue
            if street == "preflop" and amount <= 1.0:
                continue
                
            # All checks passed: reconcile
            e["total_bb"] = amount
            e["confidence"]["amount"] = "confirmed"
            e["amount_source"] = "reconciled: later snapshot chip same hand/street/seat/index"
            e["amount_proof"] = {"timestamp": table.get("timestamp"), "board_len": current_street_len}

    def _resolve_allin_labels(self, table, state, actual, captured):
        """Resolve a pending label only from a later, complete matching model."""
        if (not state["baseline"] or state["invalid"] or not table.get("native_history_valid")
                or actual != captured):
            return
        board = table.get("boards", {}).get("normal")
        street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(
            len(board) if isinstance(board, list) else -1)
        events = sorted(state["events"], key=lambda e: e["sequence"])
        for index, event in enumerate(events):
            if (event["label"] != "table_pz_all_in_txt" or event["action"] is not None
                    or event["street"] != street):
                continue
            stamp = event.get("timestamp")
            if (isinstance(stamp, bool) or not isinstance(stamp, (int, float))
                    or not math.isfinite(stamp) or table["timestamp"] <= stamp):
                continue
            history = table["native_action_history"][event["seat"]]["streets"][street]
            if (len(history) != event["index"] + 1
                    or any(e["seat"] == event["seat"] and e["street"] == street
                           for e in events[index + 1:])):
                continue
            prior = [e for e in events[:index] if e["street"] == street]
            if any(e["confidence"]["action"] != "confirmed" for e in prior):
                continue
            aggressors = [e for e in prior if e["action"] in ("BET", "RAISE")]
            if any(e["confidence"]["amount"] != "confirmed" or e["total_bb"] is None
                   for e in aggressors):
                continue
            chips = table.get("seat_bets", {}).get(event["seat"], {})
            amount = _amount_bb(chips.get("amount_bb"))
            if (chips.get("active") is not True or chips.get("show_bb") != "true"
                    or chips.get("switch_bb") != "true" or amount is None or amount <= 0):
                continue
            street_max = max([1.0 if street == "preflop" else 0.0]
                             + [e["total_bb"] for e in aggressors])
            event["action"] = ("BET" if street != "preflop" and not aggressors else
                               "RAISE" if amount > street_max else "CALL")
            event["total_bb"] = amount
            event["amount_source"] = "derived: all-in label + later snapshot chips"
            event["confidence"].update(action="confirmed", amount="confirmed")

    def _recover_missing_checks(self, table, state, actual, captured):
        """Recover only native first CHECKs in a proven all-check positional order.

        Build the candidate transactionally. Native sequence IDs are preserved;
        derived events use intermediate sequence values, never transport IDs.
        """
        allowed_reason = "native insert without decodable scene"
        if (not state["baseline"] or not table.get("native_history_valid")
                or not captured < actual
                or any(reason != allowed_reason for reason in state["invalid_reasons"])
                or (state["invalid"] and not state["invalid_reasons"])
                or table.get("confidence", {}).get("positions") != "confirmed"):
            return
        missing = actual - captured
        if any(label != "btn_check_txt" or index != 0 or street == "preflop"
               for seat, street, index, label in missing):
            return
        positions = table.get("positions", {})
        roles = ("SB", "BB", "UTG", "HJ", "CO", "BTN", "BTN/SB")
        if (any(p not in roles for p in positions.values())
                or len(set(positions.values())) != len(positions)):
            return
        streets = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}
        board = table.get("boards", {}).get("normal")
        current = {0: 0, 3: 1, 4: 2, 5: 3}.get(len(board) if isinstance(board, list) else -1)
        if current is None or any(streets[street] > current for _, street, _, _ in missing):
            return
        events = sorted(state["events"], key=lambda e: e["sequence"])
        if (len(captured) != len(events)
                or any(isinstance(e.get("timestamp"), bool)
                       or not isinstance(e.get("timestamp"), (int, float))
                       or not math.isfinite(e["timestamp"]) or e["timestamp"] >= table["timestamp"]
                       for e in events)
                or any(a["sequence"] >= b["sequence"] or streets[a["street"]] > streets[b["street"]]
                       for a, b in zip(events, events[1:]))):
            return
        candidate = list(events)
        for street in sorted({t[1] for t in missing}, key=streets.get):
            tokens = [t for t in actual if t[1] == street]
            if any(index != 0 or label != "btn_check_txt" or seat not in positions
                   for seat, _, index, label in tokens):
                return
            ordered_seats = sorted((t[0] for t in tokens), key=lambda seat: roles.index(positions[seat]))
            existing = [e for e in events if e["street"] == street]
            if (any(e["action"] != "CHECK" or e["confidence"]["action"] != "confirmed"
                    or e.get("position") != positions[e["seat"]] for e in existing)
                    or [ordered_seats.index(e["seat"]) for e in existing]
                    != sorted(ordered_seats.index(e["seat"]) for e in existing)):
                return
            # The captured events bracket the all-check street in the ledger.
            start = next((i for i, e in enumerate(candidate) if streets[e["street"]] >= streets[street]), len(candidate))
            end = start + len(existing)
            by_seat = {e["seat"]: e for e in existing}
            rows = []
            for seat in ordered_seats:
                if seat in by_seat:
                    rows.append(by_seat[seat])
                else:
                    rows.append({"sequence": None, "timestamp": table["timestamp"], "seat": seat,
                                 "player": table["native_action_history"][seat]["player"],
                                 "street": street, "index": 0, "label": "btn_check_txt", "action": "CHECK",
                                 "position": positions[seat], "total_bb": None,
                                 "confidence": {"action": "confirmed", "amount": "not_applicable",
                                                "order": "derived: positional order, all-check street"}})
            candidate[start:end] = rows
        # Interpolate each missing run between its real sequence anchors.
        index = 0
        while index < len(candidate):
            if candidate[index]["sequence"] is not None:
                index += 1
                continue
            end = index
            while end < len(candidate) and candidate[end]["sequence"] is None:
                end += 1
            left = candidate[index - 1]["sequence"] if index else 0
            right = candidate[end]["sequence"] if end < len(candidate) else self.last_sequence + 1
            if left >= right:
                return
            for offset, event in enumerate(candidate[index:end], 1):
                event["sequence"] = left + (right - left) * offset / (end - index + 1)
            index = end
        if any(a["sequence"] >= b["sequence"] for a, b in zip(candidate, candidate[1:])):
            return
        state["events"] = candidate
        state["invalid"] = False
        state["invalid_reasons"] = []

    @staticmethod
    def _derive_confirmed_calls(table, state, guard_pending_allins=False):
        """Derive only calls that match an already confirmed street maximum."""
        if not state["baseline"] or state["invalid"] or not table.get("native_history_valid"):
            return
        tokens = _tokens(table)
        events = sorted(state["events"], key=lambda event: event["sequence"])
        for index, event in enumerate(events):
            if (event.get("action") != "CALL"
                    or event.get("confidence", {}).get("amount") != "unknown"
                    or (event["seat"], event["street"], event["index"], event["label"]) not in tokens):
                continue
            prior = [candidate for candidate in events[:index]
                     if candidate["street"] == event["street"]]
            if guard_pending_allins and any(candidate.get("action") is None for candidate in prior):
                continue
            aggressors = [candidate for candidate in prior
                          if candidate.get("action") in ("BET", "RAISE")]
            if any(candidate.get("confidence", {}).get("amount") != "confirmed"
                   or candidate.get("total_bb") is None for candidate in aggressors):
                continue
            # The confirmed blind baseline has exactly one BB-sized maximum.
            street_max = 1.0 if event["street"] == "preflop" else 0.0
            if aggressors:
                street_max = max(street_max, *(candidate["total_bb"] for candidate in aggressors))
            seat = table.get("seats", {}).get(event["seat"])
            if not isinstance(seat, dict):
                seat = next((candidate for candidate in table.get("seats", {}).values()
                             if candidate.get("seat") == event["seat"]), {})
            player = table.get("players", {}).get(seat.get("avatar"), {})
            stack_after = _amount_bb(player.get("stack"))
            if stack_after is None or stack_after <= 0 or street_max <= 0:
                continue
            # A positive stack alone also describes a pre-action snapshot.
            chips = table.get("seat_bets", {}).get(event["seat"], {})
            post_action = (chips.get("active") is True
                           and chips.get("show_bb") == "true"
                           and chips.get("switch_bb") == "true"
                           and _amount_bb(chips.get("amount_bb")) == street_max)
            prior_bet = (_amount_bb(chips.get("amount_bb"))
                         if chips.get("active") is True else 0.0)
            amount_to_call = max(0.0, street_max - (prior_bet or 0.0))
            # A pre-action snapshot is safe only when its stack covers the call.
            if not post_action and stack_after < amount_to_call:
                continue
            event["total_bb"] = street_max
            event["amount_source"] = "derived: call to confirmed street max"
            event["confidence"]["amount"] = "confirmed"

    @staticmethod
    def _street_commitments(table, state):
        """Audit totals independently of native token equality; never add actions.

        Amounts on actions are street totals, not increments. Folds keep their
        money in the pot and remove a player only from that street onward.
        """
        streets = ("preflop", "flop", "turn", "river")
        board = table.get("boards", {}).get("normal")
        current = {0: 0, 3: 1, 4: 2, 5: 3}.get(len(board) if isinstance(board, list) else -1)
        blinds = state.get("blinds")
        if current is None or not blinds:
            return None, "blindes ou street non confirmée"
        positions = table.get("positions", {})
        if table.get("confidence", {}).get("positions") != "confirmed" or not positions:
            return None, "participants non confirmés"
        active, total = set(positions), 0.0
        events = sorted(state["events"], key=lambda e: e["sequence"])
        if any(e["street"] not in streets or streets.index(e["street"]) > current for e in events):
            return None, "action sur une street future"
        if any(streets.index(a["street"]) > streets.index(b["street"])
               for a, b in zip(events, events[1:])):
            return None, "ordre des streets incohérent"
        allin = set()
        commitments = {}
        for street in streets[:current + 1]:
            committed = dict(blinds) if street == "preflop" else {}
            for e in events:
                if e["street"] != street:
                    continue
                seat = e["seat"]
                if seat not in active:
                    return None, f"{street}: action après FOLD ou participant inconnu ({seat})"
                if e["action"] == "FOLD":
                    active.remove(seat)
                elif e["action"] in ("CALL", "BET", "RAISE"):
                    amount = e.get("total_bb")
                    if (e["confidence"]["amount"] != "confirmed" or isinstance(amount, bool)
                            or not isinstance(amount, (int, float)) or not math.isfinite(amount)
                            or amount <= 0 or amount < committed.get(seat, 0)):
                        return None, f"{street}: montant non confirmé ou décroissant ({seat})"
                    committed[seat] = amount
                    if e["label"] == "table_pz_all_in_txt":
                        allin.add(seat)
                elif e["action"] != "CHECK":
                    return None, f"{street}: action non confirmée ({seat})"
            commitments[street] = committed
            total += sum(committed.values())
            if streets.index(street) < current:
                maximum = max(committed.values(), default=0.0)
                unequal = [seat for seat in active - allin
                           if abs(committed.get(seat, 0.0) - maximum) > 0.02 + 1e-9]
                if unequal:
                    # Also catches a player acting on a later street without
                    # matching an earlier raise, even if that player later folds.
                    return None, f"{street} non close: engagement non égalisé ({', '.join(sorted(unequal))})"
        return {"total_bb": total, "streets": commitments}, None

    def _infer_closing_calls(self, table, state):
        """Ajoute un CALL de cloture quand une street passee n'est pas egalisee pour un
        seul joueur encore actif (CALL repete absent du modele natif). None sinon."""
        audit, problem = self._street_commitments(table, state)
        if not problem or "non close" not in problem:
            return None
        streets = ("preflop", "flop", "turn", "river")
        board = table.get("boards", {}).get("normal")
        current = {0: 0, 3: 1, 4: 2, 5: 3}.get(len(board) if isinstance(board, list) else -1)
        if not current:
            return None
        events = sorted(state["events"], key=lambda e: e["sequence"])
        active, added = set(table.get("positions", {})), []
        for street in streets[:current]:
            committed = dict(state.get("blinds") or {}) if street == "preflop" else {}
            rows = [e for e in events if e["street"] == street]
            for e in rows:
                if e["action"] == "FOLD":
                    active.discard(e["seat"])
                elif e["action"] in ("CALL", "BET", "RAISE") and isinstance(e.get("total_bb"), (int, float)):
                    committed[e["seat"]] = e["total_bb"]
                if e.get("label") == "table_pz_all_in_txt":
                    return None
            maximum = max(committed.values(), default=0.0)
            short = [s for s in active if abs(committed.get(s, 0.0) - maximum) > 0.02 + 1e-9]
            if not short:
                continue
            if len(short) != 1 or not rows:
                return None
            seat = short[0]
            later = [e for e in events if streets.index(e["street"]) > streets.index(street)]
            left = rows[-1]["sequence"]
            right = later[0]["sequence"] if later else left + 1
            added.append({"sequence": (left + right) / 2, "timestamp": table.get("timestamp"),
                          "seat": seat, "player": None, "street": street, "index": None,
                          "label": "action_call_txt", "action": "CALL",
                          "position": table["positions"][seat], "total_bb": maximum,
                          "amount_source": "derived: street suivante distribuee (cloture)",
                          "confidence": {"action": "confirmed", "amount": "confirmed",
                                         "order": "derived: cloture de street"}})
        if not added:
            return None
        view = {**state, "events": sorted(events + added, key=lambda e: e["sequence"])}
        view["inferred_closing_calls"] = added
        _, problem = self._street_commitments(table, view)
        if problem:
            return None
        return view

    def _infer_visible_calls(self, table, state):
        """Street courante: un joueur dont la mise visible (seat_bets, en BB) egale la
        plus haute mise confirmee, mais dont l'historique natif s'arrete avant cette
        relance, a paye (CALL repete absent du modele natif). None sinon; le
        garde-fou pot (pot complet + mises visibles) valide ensuite le tout."""
        streets = ("preflop", "flop", "turn", "river")
        board = table.get("boards", {}).get("normal")
        current = {0: 0, 3: 1, 4: 2, 5: 3}.get(len(board) if isinstance(board, list) else -1)
        if current is None:
            return None
        street = streets[current]
        events = sorted(state["events"], key=lambda e: e["sequence"])
        rows = [e for e in events if e["street"] == street]
        if not rows:
            return None
        folded = {e["seat"] for e in events if e["action"] == "FOLD"}
        committed = dict(state.get("blinds") or {}) if street == "preflop" else {}
        for e in rows:
            if e.get("label") == "table_pz_all_in_txt":
                return None
            if e["action"] in ("CALL", "BET", "RAISE") and isinstance(e.get("total_bb"), (int, float)):
                committed[e["seat"]] = e["total_bb"]
        maximum = max(committed.values(), default=0.0)
        added = []
        for seat, chips in table.get("seat_bets", {}).items():
            if chips.get("active") is not True or seat in folded or seat not in table.get("positions", {}):
                continue
            if chips.get("show_bb") != "true" or chips.get("switch_bb") != "true":
                continue
            amount = _amount_bb(chips.get("amount_bb"))
            if amount is None or abs(amount - committed.get(seat, 0.0)) <= 0.02 + 1e-9:
                continue
            if abs(amount - maximum) > 0.02 + 1e-9:
                return None  # mise visible qui n'est pas un call: pas de deduction
            added.append({"sequence": rows[-1]["sequence"] + 0.5 + 0.01 * len(added),
                          "timestamp": table.get("timestamp"), "seat": seat, "player": None,
                          "street": street, "index": None, "label": "action_call_txt", "action": "CALL",
                          "position": table["positions"][seat], "total_bb": maximum,
                          "amount_source": "derived: mise visible egale a la relance",
                          "confidence": {"action": "confirmed", "amount": "confirmed",
                                         "order": "derived: apres la derniere action native"}})
        if not added:
            return None
        view = {**state, "events": sorted(events + added, key=lambda e: e["sequence"])}
        view["inferred_visible_calls"] = added
        return view

    def _history_pot_problem(self, table, state):
        audit, problem = self._street_commitments(table, state)
        if problem:
            return problem
        pots = table.get("pots", [])
        if not pots:
            return "pot observé absent"
        observed = 0.0
        for pot in pots:
            amount = _amount_bb(pot.get("amount"))
            if (pot.get("source_class") != "CCompletePotData"
                    or pot.get("show_bb") != "true" or pot.get("switch_bb") != "true"
                    or amount is None or not math.isfinite(amount) or amount < 0):
                return "pot observé non confirmé en BB"
            observed += amount
        # CCompletePotData is the complete pot, including live chips: e.g.
        # 9134325839, 1792494838105: 7.5 = preflop 3.5 + flop 2 + 2.
        # Adding seat_bets would double count those 4 BB. Check them separately.
        street = next(reversed(audit["streets"]))
        for seat, chips in table.get("seat_bets", {}).items():
            if chips.get("active") is not True:
                continue
            amount = _amount_bb(chips.get("amount_bb"))
            if (chips.get("show_bb") != "true" or chips.get("switch_bb") != "true"
                    or amount is None or not math.isfinite(amount) or amount < 0):
                return "mise active non confirmée en BB"
            committed = audit["streets"][street].get(seat, 0.0)
            if abs(committed - amount) > 0.02 + 1e-9:
                return f"{street}: mise active différente de l'engagement confirmé ({seat})"
        # Un libellé resté sur les blindes (2 BB) ne doit pas effacer des mises déjà lues.
        if observed + 0.02 < audit["total_bb"]:
            return None
        if abs(audit["total_bb"] - observed) > 0.02 + 1e-9:
            return f"pot incohérent: engagements {audit['total_bb']:g} BB, observé {observed:g} BB"
        return None

    @staticmethod
    def _recovery_turn(table, state):
        """Validate the entire betting order, returning the next actor and totals.

        This deliberately excludes all-ins/side pots: a chip difference cannot
        prove their reopening rules. Native indices remain native indices.
        """
        positions = table.get("positions", {})
        roles = ("SB", "BB", "UTG", "HJ", "CO", "BTN", "BTN/SB")
        if (not positions or len(set(positions.values())) != len(positions)
                or any(role not in roles for role in positions.values())):
            return None
        streets = ("preflop", "flop", "turn", "river")
        events = sorted(state["events"], key=lambda e: e["sequence"])
        active = set(positions)
        answer = None
        for street in streets:
            rows = [e for e in events if e["street"] == street]
            if not rows and street != "preflop":
                break
            order_roles = (("UTG", "HJ", "CO", "BTN", "SB", "BTN/SB", "BB")
                           if street == "preflop" else roles)
            order = sorted(active, key=lambda seat: order_roles.index(positions[seat]))
            pending = list(order)
            committed = dict(state.get("blinds", {})) if street == "preflop" else {}
            maximum = max(committed.values(), default=0.0)
            if answer is not None and answer[0] is not None:
                return None  # Previous street was never closed.
            for event in rows:
                seat, action = event["seat"], event["action"]
                if (not pending or seat != pending[0]
                        or event["confidence"]["action"] != "confirmed"
                        or event["label"] == "table_pz_all_in_txt"):
                    return None
                pending.pop(0)
                if action == "FOLD":
                    active.remove(seat)
                elif action == "CHECK":
                    if abs(committed.get(seat, 0.0) - maximum) > 1e-9:
                        return None
                elif action in ("CALL", "BET", "RAISE"):
                    amount = event.get("total_bb")
                    if (event["confidence"]["amount"] != "confirmed"
                            or not isinstance(amount, (int, float)) or isinstance(amount, bool)
                            or not math.isfinite(amount) or amount <= committed.get(seat, 0.0)):
                        return None
                    if action == "CALL":
                        if abs(amount - maximum) > 1e-9:
                            return None
                    else:
                        if amount <= maximum or (action == "BET") != (maximum == 0):
                            return None
                        maximum = amount
                        offset = order.index(seat)
                        pending = [s for s in order[offset + 1:] + order[:offset] if s in active]
                    committed[seat] = amount
                else:
                    return None
            answer = (pending[0] if pending and len(active) > 1 else None,
                      committed, maximum, street)
        return answer

    def _recover_chip_action(self, table, state, native_confirmed):
        """Observe a unique stack/pot transfer; publish only on a later snapshot.

        Recovered events are kept OUT of the native ledger and token equality.
        A native model which omits a repeated CALL must never be rewritten to
        look as if it contained that row. Both observations and the reconstructed
        full history must pass the independent pot guard.
        """
        recovered = state.setdefault("recovered_actions", [])
        combined = sorted(state["events"] + recovered, key=lambda e: e["sequence"])
        view = {**state, "events": combined}
        previous = state.pop("chip_observation", None)
        board = table.get("boards", {}).get("normal")
        street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(
            len(board) if isinstance(board, list) else -1)
        if (not native_confirmed or street is None
                or table.get("confidence", {}).get("positions") != "confirmed"):
            return view
        signature = [(e["sequence"], e["seat"], e["street"], e["index"],
                      e["label"], e["action"], e["total_bb"], e["confidence"])
                     for e in state["events"]]
        players = {}
        for seat in table.get("seats", {}).values():
            seat_id = seat.get("seat")
            if seat_id in table["positions"]:
                player = table["players"].get(seat.get("avatar"), {})
                players[seat_id] = {"name": player.get("name"), "stack": _amount_bb(player.get("stack")),
                                    "label": player.get("action"), "folded": player.get("folded"),
                                    "sit_out": player.get("sit_out")}
        pots = table.get("pots", [])
        pot = (_amount_bb(pots[0].get("amount")) if len(pots) == 1
               and pots[0].get("source_class") == "CCompletePotData"
               and pots[0].get("show_bb") == pots[0].get("switch_bb") == "true" else None)
        usable = (set(players) == set(table["positions"]) and pot is not None
                  and all(p["stack"] is not None and p["stack"] > 0 for p in players.values()))
        previous_street = ({0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(len(previous["board"]))
                           if previous else None)
        street_order = ("preflop", "flop", "turn", "river")
        same_or_next = (previous and (previous["board"] == board
                        or (street_order.index(street) == street_order.index(previous_street) + 1
                            and board[:len(previous["board"])] == previous["board"]))) if street else False
        if (usable and previous and previous["signature"] == signature
                and previous["positions"] == table["positions"]
                and previous["timestamp"] < table["timestamp"]
                and 0 < table["timestamp"] - previous["timestamp"] <= 1500
                and same_or_next
                and set(previous["players"]) == set(players)):
            changed = [seat for seat in players if players[seat] != previous["players"][seat]]
            if len(changed) == 1:
                seat = changed[0]
                old, new = previous["players"][seat], players[seat]
                delta = old["stack"] - new["stack"]
                turn = self._recovery_turn(previous["table"], view)
                if (delta > 0 and abs(pot - previous["pot"] - delta) < 1e-9
                        and old["name"] == new["name"] and new["folded"] is False
                        and old["folded"] is False and old["sit_out"] == new["sit_out"] is False
                        and turn and turn[0] == seat and turn[3] == previous_street):
                    amount = turn[1].get(seat, 0.0) + delta
                    label = _canonical_action_label(new["label"])
                    action = ACTION_LABELS.get(label)
                    if ((action == "CALL" and abs(amount - turn[2]) < 1e-9)
                            or (action == "RAISE" and amount > turn[2])):
                        left = combined[-1]["sequence"] if combined else 0
                        right = self.last_sequence + 1
                        event = {"sequence": (left + right) / 2, "timestamp": table["timestamp"],
                                 "seat": seat, "player": new["name"], "street": previous_street,
                                 "index": None, "label": label, "action": action,
                                 "position": table["positions"][seat], "total_bb": amount,
                                 "amount_source": "derived: unique stack and complete pot transfer",
                                 "amount_proof": {"before": previous["timestamp"],
                                                  "timestamp": table["timestamp"], "delta_bb": delta},
                                 "confidence": {"action": "confirmed", "amount": "confirmed",
                                                "order": "derived: unique next actor and chip transfer"}}
                        candidate = {**view, "events": combined + [event]}
                        chips = table.get("seat_bets", {}).get(seat, {})
                        live_proof = (chips.get("active") is True
                                      and chips.get("show_bb") == chips.get("switch_bb") == "true"
                                      and _amount_bb(chips.get("amount_bb")) == amount)
                        # A last call may collect all chips before the board changes.
                        collected = all(v.get("active") is False for v in table.get("seat_bets", {}).values())
                        if (left < right and (live_proof or collected)
                                and self._recovery_turn(table, candidate)
                                and self._history_pot_problem(table, candidate) is None):
                            recovered.append(event)
                            combined, view = candidate["events"], candidate
        if usable and self._history_pot_problem(table, view) is None:
            state["chip_observation"] = {"timestamp": table["timestamp"], "board": deepcopy(board),
                                         "signature": deepcopy(signature), "players": players, "pot": pot,
                                         "positions": deepcopy(table["positions"]), "table": deepcopy(table)}
        # The proof snapshot itself is never a newly confirmed reconstruction.
        visible = [e for e in recovered if e["amount_proof"]["timestamp"] < table["timestamp"]]
        return {**state, "events": sorted(state["events"] + visible, key=lambda e: e["sequence"])}

    @staticmethod
    def _remember_posts(table, state):
        """Blindes visibles au début de la main, avant toute action native."""
        histories = table.get("native_action_history", {})
        if (table.get("boards", {}).get("normal") != [] or state.get("events")
                or any(h["streets"].get("preflop") for h in histories.values())):
            return
        posts = state.setdefault("posts", {})
        for seat, chips in table.get("seat_bets", {}).items():
            if (seat in posts or seat not in histories or chips.get("active") is not True
                    or chips.get("show_bb") != "true" or chips.get("switch_bb") != "true"):
                continue
            amount = _amount_bb(chips.get("amount_bb"))
            if amount is not None and 0 < amount <= 1.5 + 1e-9:
                posts[seat] = amount

    def snapshot(self, table):
        root = table.get("root")
        if table.get("hero_folded") is True:
            self.discard(root)
            table.update(actions=[], action_history=[], action_history_confirmed=False,
                         action_history_status="Historique effacé après le fold de Hero")
            table.setdefault("confidence", {})["actions"] = "unknown"
            return
        state = self._state(table)
        stamp = table["timestamp"]
        valid_stamp = isinstance(stamp, (int, float)) and not isinstance(stamp, bool) and math.isfinite(stamp)
        if not valid_stamp or (state["stamp"] is not None and stamp <= state["stamp"]):
            self._mark_invalid(state, "snapshot timestamp is invalid or non-monotonic")
        state["stamp"] = stamp if valid_stamp else None
        if not state["events"] and not state["invalid"] and _baseline(table):
            self.prime(table)
        if self.recover_blind_baseline:
            self._recover_blind_baseline(table, state)
        if self.retain_folded:
            from qt_positions import retain_folded_participants
            retain_folded_participants(table, state)
        actual = _tokens(table)
        captured = {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}
        if table.get("native_history_valid") and not captured.issubset(actual):
            self._mark_invalid(state, "native current-hand model lost a captured action")
        if self.recover_missing_checks:
            self._recover_missing_checks(table, state, actual, captured)
            captured = {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}
        
        if self.reconcile_pending:
            self._reconcile_pending_amounts(table, state, actual)
            
        if self.resolve_allin_labels:
            self._resolve_allin_labels(table, state, actual, captured)
        self._derive_confirmed_calls(table, state, guard_pending_allins=self.resolve_allin_labels)
        if self.recover_bb_preflop_check:
            self._recover_bb_option_check(table, state, actual, captured)
            captured = {(e["seat"], e["street"], e["index"], e["label"]) for e in state["events"]}
        confirmed = (state["baseline"] and not state["invalid"] and table.get("native_history_valid")
                     and actual == captured and all(e["confidence"]["action"] == "confirmed"
                         and e["confidence"]["amount"] != "unknown" for e in state["events"]))
        output = state
        if self.recover_missing_actions and self.history_pot_guard:
            output = self._recover_chip_action(table, state, confirmed)
            if state.get("recovered_actions") and not self._recovery_turn(table, output):
                confirmed = False
        if (os.environ.get("POKERLIVE_INFER_CLOSING_CALLS") == "1" and self.history_pot_guard
                and state["baseline"] and not state["invalid"] and table.get("native_history_valid")):
            inferred = self._infer_closing_calls(table, output)
            visible = self._infer_visible_calls(table, inferred or output)
            if visible is not None:
                inferred = visible
            if inferred is not None:
                # Street suivante distribuee => chaque joueur encore actif a egalise.
                # L'appel deduit n'est accepte que si le garde-fou pot (pot complet
                # observe) confirme ensuite l'historique complet.
                output = inferred
                confirmed = actual == captured and all(
                    e["confidence"]["action"] == "confirmed" and e["confidence"]["amount"] != "unknown"
                    for e in state["events"])
        pot_problem = self._history_pot_problem(table, output) if confirmed and self.history_pot_guard else None
        if pot_problem:
            confirmed = False
        reconstructed, incomplete = None, None
        if self.model_history and table.get("native_history_valid"):
            self._remember_posts(table, state)
            gap = missing_units(table, output["events"])
            # Appels déduits sans ligne native (index None) : l'ordre du modèle est plus sûr.
            inferred = any(e.get("index") is None for e in output["events"])
            if gap or not confirmed or inferred:
                try:
                    events, info = reconstruct(table, state, self.last_sequence,
                                               hero_to_act=_hero_to_act(table))
                except Unresolved as exc:
                    if gap:
                        confirmed = False
                        incomplete = {"missing": gap, "reason": str(exc)}
                else:
                    state.setdefault("model_amounts", {}).update(info["memory"])
                    output = {**output, "events": events}
                    confirmed, pot_problem, reconstructed = True, None, info
        table["actions"] = deepcopy(output["events"])
        table["action_history"] = [deepcopy(e) for e in output["events"] if e["street"] == "preflop"]
        table["action_history_confirmed"] = bool(confirmed)
        table["confidence"]["actions"] = "confirmed" if confirmed else "unknown"
        table["action_history_status"] = ("Historique natif complet jusqu'à cet état" if confirmed
                                          else "Historique incomplet, interrompu ou montant non confirmé")
        if pot_problem:
            table["action_history_status"] = "Historique non confirmé — garde-fou pot: " + pot_problem
        table["action_history_incomplete"] = incomplete
        if reconstructed is not None:
            table["action_history_status"] = (
                "Historique reconstruit depuis le modèle natif (ordre de parole, mises visibles et pot vérifiés)"
                + (f" : {reconstructed['derived']} action(s) sans événement natif" if reconstructed["derived"] else ""))
        elif incomplete is not None:
            table["action_history_status"] = (
                f"Historique incomplet : {incomplete['missing']} action(s) du modèle natif non placée(s) "
                f"({incomplete['reason']})")

