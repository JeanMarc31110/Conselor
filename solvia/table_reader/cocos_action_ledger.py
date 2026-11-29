"""Historique d'actions PokerStars accumulé, pas reconstruit.

Chaque lecture ajoute les mises nouvelles, les passes et les paroles.
Les lignes déjà vues restent jusqu'à la rivière. Une baisse d'étiquette
ou un tableau incohérent ne les efface pas.
"""
from __future__ import annotations

_PRE = ("UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN", "BTN/SB", "SB", "BB")
_POST = ("SB", "BTN/SB", "BB", "UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN")
_STREET = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}
_EPS = 0.05


def hand_token(hand):
    if not isinstance(hand, str) or not hand:
        return None
    parts = hand.split("-")
    if len(parts) >= 2 and parts[-1].isdigit() and parts[-2].isdigit():
        return (parts[-2], parts[-1])
    return hand


def _street_name(board):
    if not isinstance(board, list) or len(board) not in _STREET:
        return None
    return _STREET[len(board)]


def _amounts(table):
    out = {}
    for seat, info in (table.get("seat_bets") or {}).items():
        if not isinstance(info, dict):
            continue
        try:
            out[str(seat)] = float(info.get("amount_bb") or 0.0)
        except (TypeError, ValueError):
            out[str(seat)] = 0.0
    return out


def _positions(table):
    raw = table.get("positions") or {}
    if not isinstance(raw, dict):
        return {}
    return {str(seat): pos for seat, pos in raw.items() if pos}


def ordered_seats(positions, street):
    labels = _PRE if street == "preflop" else _POST
    by_pos = {}
    for seat, pos in positions.items():
        by_pos.setdefault(pos, seat)
    ordered = []
    for label in labels:
        seat = by_pos.get(label)
        if seat and seat not in ordered:
            ordered.append(seat)
    rest = sorted(
        (seat for seat in positions if seat not in ordered),
        key=lambda seat: int(seat) if str(seat).isdigit() else 999,
    )
    return ordered + rest


def _explicit_hero(table):
    """Siège du héros seulement quand la scène le dit. Pas d'inférence par les mises."""
    for seat in (table.get("seats") or {}).values():
        if isinstance(seat, dict) and seat.get("hero") and seat.get("seat") is not None:
            return str(seat["seat"])
    facing = table.get("stars_facing") or {}
    if isinstance(facing, dict) and facing.get("hero_seat") not in (None, ""):
        return str(facing["hero_seat"])
    return None


def _facing(table):
    facing = table.get("stars_facing") or {}
    if isinstance(facing, dict):
        if facing.get("can_check"):
            return 0.0, True
        call = facing.get("call_more")
        if isinstance(call, (int, float)):
            return float(call), float(call) <= _EPS
    for button in table.get("buttons") or []:
        if not isinstance(button, dict):
            continue
        text = str(button.get("text") or "")
        if "Check" in text and "Suivre" not in text and "Call" not in text:
            return 0.0, True
    return None, False


def _event(street, seat, action, total):
    entry = {
        "street": street,
        "seat": str(seat),
        "action": action,
        "confidence": {"action": "inferred"},
    }
    if action in ("CALL", "BET", "RAISE"):
        entry["total_bb"] = round(float(total), 4)
        entry["confidence"]["amount"] = "confirmed"
    return entry


class StreetActionLedger:
    """Une main. Les streets s'ajoutent. Rien n'est réécrit par taille de mise."""

    def __init__(self):
        self.states = {}

    def observe(self, table):
        if not isinstance(table, dict) or table.get("source") != "pokerstars_cocos":
            return table
        token = hand_token(table.get("hand"))
        board = (table.get("boards") or {}).get("normal")
        street = _street_name(board)
        if token is None or street is None:
            return table
        name = table.get("table") or table.get("root") or ""
        state = self.states.get(name)
        if state is None or state["token"] != token:
            state = self._fresh(token)
            self.states[name] = state
        positions = _positions(table) or state["positions"]
        if positions and not state["positions"]:
            state["positions"] = dict(positions)
        if state["positions"]:
            positions = state["positions"]
        amounts = _amounts(table)
        to_call, can_check = _facing(table)
        board_n = len(board)
        if state["board_n"] < 0:
            self._open_street(state, board, street, amounts, can_check=False)
            self._apply(state, table, positions, amounts, to_call, can_check)
        elif board_n > state["board_n"]:
            # Une street plus longue garde les actions déjà lues, même si les
            # codes de cartes ne prolongent pas le board précédent.
            self._close_checked(state, positions)
            self._open_street(state, board, street, amounts, can_check)
            self._apply(state, table, positions, amounts, to_call, can_check)
        elif board == state["board"]:
            self._apply(state, table, positions, amounts, to_call, can_check)
        self._publish(table, state)
        return table

    def _fresh(self, token):
        return {
            "token": token,
            "board_n": -1,
            "board": [],
            "street": "preflop",
            "positions": {},
            "events": [],
            "committed": {},
            "voluntary": 0.0,
            "folded": set(),
            "snapshots": 0,
            "saw_check": False,
        }

    def _open_street(self, state, board, street, amounts, can_check):
        state["board_n"] = len(board)
        state["board"] = list(board)
        state["street"] = street
        state["snapshots"] = 0
        state["saw_check"] = False
        state["voluntary"] = 0.0
        if can_check:
            state["committed"] = dict(amounts)
        else:
            state["committed"] = {seat: 0.0 for seat in amounts}

    def _checks_before_hero(self, state, positions):
        """Les paroles déjà faites sont visibles pendant la street, pas seulement à la suivante."""
        if state["street"] == "preflop" or state["voluntary"] > _EPS or not state["saw_check"]:
            return
        hero = state.get("hero")
        order = ordered_seats(positions, state["street"])
        if not hero or hero not in order:
            return
        acted = {event["seat"] for event in state["events"] if event["street"] == state["street"]}
        for seat in order[:order.index(hero)]:
            if seat in state["folded"] or seat in acted:
                continue
            state["events"].append(_event(state["street"], seat, "CHECK", 0))

    def _checks_before_aggressor(self, state, positions):
        """Avant la mise, les sièges déjà passés ont parlé. Visible dès ce flop."""
        if state["street"] == "preflop" or state["voluntary"] <= _EPS:
            return
        order = ordered_seats(positions, state["street"])
        aggressors = [
            event["seat"] for event in state["events"]
            if event["street"] == state["street"] and event["action"] in ("BET", "RAISE")
        ]
        if not aggressors or aggressors[0] not in order:
            return
        first_aggressor = next(
            index for index, event in enumerate(state["events"])
            if event["street"] == state["street"]
            and event["seat"] == aggressors[0]
            and event["action"] in ("BET", "RAISE")
        )
        acted = {event["seat"] for event in state["events"] if event["street"] == state["street"]}
        checks = []
        for seat in order[:order.index(aggressors[0])]:
            if seat in state["folded"] or seat in acted:
                continue
            checks.append(_event(state["street"], seat, "CHECK", 0))
        state["events"][first_aggressor:first_aggressor] = checks

    def _close_checked(self, state, positions):
        if state["street"] == "preflop" or state["voluntary"] > _EPS or not state["saw_check"]:
            return
        acted = {e["seat"] for e in state["events"] if e["street"] == state["street"]}
        for seat in ordered_seats(positions, state["street"]):
            if seat in state["folded"] or seat in acted:
                continue
            state["events"].append(_event(state["street"], seat, "CHECK", 0))

    def _apply(self, state, table, positions, amounts, to_call, can_check):
        if can_check:
            state["saw_check"] = True
        # A Cocos seat's explicit folded flag is usable evidence. Silence and
        # a missing bet are not: the seat may be empty, sitting out, or stale.
        seat_rows = table.get("seats") or {}
        player_rows = table.get("players") or {}
        for avatar, player in player_rows.items():
            seat_row = seat_rows.get(avatar) if isinstance(seat_rows, dict) else None
            if not isinstance(player, dict) or player.get("folded") is not True:
                continue
            if not isinstance(seat_row, dict) or seat_row.get("seat") is None:
                continue
            seat = str(seat_row["seat"])
            if player.get("folded_source") == "pokerstars_native_view_players":
                # Native seat state establishes who is folded now, but the
                # logged transition may lag the actual fold. Do not turn it
                # into a street-specific FOLD action or retain inferred checks.
                state["events"] = [
                    event for event in state["events"]
                    if event["seat"] != seat or event["action"] != "CHECK"
                ]
                state["folded"].add(seat)
                continue
            if player.get("folded_source") == "cocos_visible_action_indicator":
                state["events"] = [
                    event for event in state["events"]
                    if event["seat"] != seat or event["action"] != "CHECK"
                ]
                if seat not in state["folded"]:
                    state["events"].append(_event(state["street"], seat, "FOLD", 0))
                    state["folded"].add(seat)
                continue
            if seat not in state["folded"]:
                state["events"].append(_event(state["street"], seat, "FOLD", 0))
                state["folded"].add(seat)
        order = ordered_seats(positions, state["street"]) or sorted(
            amounts, key=lambda seat: int(seat) if str(seat).isdigit() else 999,
        )
        increases = []
        for seat in order:
            new = amounts.get(seat, 0.0)
            old = state["committed"].get(seat, 0.0)
            if new > old + _EPS:
                increases.append((seat, old, new))
        voluntary = state["voluntary"]
        for seat, old, new in increases:
            kind, voluntary = self._kind(
                state["street"], old, new, voluntary, positions.get(seat),
            )
            state["committed"][seat] = new
            if kind is None:
                # Forced blind posts affect pot/stack but are not voluntary
                # range actions and must not be presented as raises.
                continue
            state["events"].append(_event(state["street"], seat, kind, new))
            self._place_before_later_bigger_bet(state, positions, seat)
        state["voluntary"] = voluntary
        hero = _explicit_hero(table)
        if hero:
            state["hero"] = hero
        self._checks_before_hero(state, positions)
        self._checks_before_aggressor(state, positions)
        state["snapshots"] += 1

    def _place_before_later_bigger_bet(self, state, positions, seat):
        """Une petite mise d'un siège qui parle avant, vue après une plus grosse.

        Le jeton arrive parfois une frame trop tard. Sans ce replacement,
        l'ouvreur devient celui qui a relancé, et le calcul de range se trompe.
        """
        order = ordered_seats(positions, state["street"])
        if seat not in order:
            return
        events = state["events"]
        mine = None
        for index in range(len(events) - 1, -1, -1):
            event = events[index]
            if (
                event["street"] == state["street"]
                and event["seat"] == seat
                and event["action"] in ("CALL", "BET", "RAISE")
            ):
                mine = index
                break
        if mine is None:
            return
        new_total = float(events[mine].get("total_bb") or 0)
        # Une mise d'au plus une grosse blinde est un post ou un limp, pas une ouverture vue trop tard.
        if state["street"] == "preflop" and new_total <= 1.0 + _EPS:
            return
        seat_index = order.index(seat)
        dest = None
        for index, event in enumerate(events[:mine]):
            if event["street"] != state["street"] or event["action"] not in ("BET", "RAISE"):
                continue
            other = event["seat"]
            if other not in order or order.index(other) <= seat_index:
                continue
            if float(event.get("total_bb") or 0) > new_total + _EPS:
                dest = index
                break
        if dest is None:
            return
        event = events.pop(mine)
        prior = 0.0
        for earlier in events[:dest]:
            if earlier["street"] != state["street"] or earlier["action"] not in ("BET", "RAISE", "CALL"):
                continue
            prior = max(prior, float(earlier.get("total_bb") or 0))
        if new_total > prior + _EPS:
            event["action"] = "BET" if state["street"] != "preflop" and prior <= _EPS else "RAISE"
        events.insert(dest, event)

    def _kind(self, street, old, new, voluntary, position):
        blind = (
            street == "preflop" and old <= _EPS and new <= 1.0 + _EPS
            and position in ("SB", "BB", "BTN/SB")
        )
        if blind:
            return None, voluntary
        # Reaching one big blind preflop is a limp/call, never a legal open
        # raise. This covers both an SB completing from 0.5 BB and a player
        # limping from zero; otherwise the model receives a false raise.
        if (street == "preflop" and new > _EPS and new <= 1.0 + _EPS
                and (old > _EPS or position not in ("SB", "BB", "BTN/SB"))):
            return "CALL", max(voluntary, new)
        if voluntary > _EPS and new <= voluntary + _EPS:
            return "CALL", voluntary
        if street != "preflop" and voluntary <= _EPS:
            return "BET", new
        return "RAISE", max(voluntary, new)

    def _publish(self, table, state):
        visible = {}
        for row in table.get("visible_action_indicators") or []:
            if not isinstance(row, dict):
                continue
            if row.get("source") != "cocos_visible_action_indicator":
                continue
            seat = str(row.get("seat") or "")
            action = row.get("action")
            street = row.get("street")
            if not seat or action not in ("FOLD", "CHECK", "CALL", "BET", "RAISE"):
                continue
            if street not in ("preflop", "flop", "turn", "river"):
                continue
            visible[(seat, action, street)] = row
        for event in state["events"]:
            key = (str(event.get("seat")), event.get("action"), event.get("street"))
            if key not in visible:
                continue
            confidence = dict(event.get("confidence") or {})
            confidence["action"] = "confirmed"
            event["confidence"] = confidence
            event["source"] = "cocos_visible_action_indicator"

        # Les indicateurs Cocos confirment aussi les CHECK/FOLD sans delta de
        # mise. Les montants restent absents tant que le snapshot ne les donne
        # pas explicitement.
        known = {
            (str(event.get("seat")), event.get("action"), event.get("street"))
            for event in state["events"]
        }
        for seat, action, street in visible:
            key = (seat, action, street)
            if key in known:
                continue
            state["events"].append({
                "street": street,
                "seat": seat,
                "action": action,
                "confidence": {"action": "confirmed"},
                "source": "cocos_visible_action_indicator",
            })
            known.add(key)
        # Keep direct Cocos confirmation after the rendered bubble disappears.
        preflop = [dict(e) for e in state["events"] if e["street"] == "preflop"]
        postflop = [dict(e) for e in state["events"] if e["street"] != "preflop"]
        table["action_history"] = preflop
        table["actions"] = postflop
        table["action_history_confirmed"] = False
        table["action_history_source"] = "inferred_from_cocos_snapshot_deltas"
        confidence = dict(table.get("confidence") or {})
        if state["events"]:
            confidence["actions"] = "inferred"
        table["confidence"] = confidence
