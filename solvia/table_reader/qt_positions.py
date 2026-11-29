"""Positions derived from the native dealer and an evidenced six- or three-seat layout.

No seat-number ordering, XML, action-label inference, or nearest-seat guess.
Other layouts require their own native evidence before they can be accepted.
"""
from __future__ import annotations

import math
from copy import deepcopy
from live_advice import _amount_bb


# Clockwise physical locations, not protocol seat IDs. Both coordinates use
# QML's center-left / center-bottom anchors (see the extracted QML resources).
# Evidence and independent blind checks are recorded in DEV_OPENAI/logs.
SIX_SEAT_LAYOUT = (
    ((-68, -236), (-102, -136)),  # bottom
    ((-366, -183), (-192, -124)), # bottom-left
    ((-449, 118), (-336, 86)),    # top-left
    ((-68, 202), (-104, 181)),    # top
    ((314, 118), (303, 86)),      # top-right
    ((231, -183), (163, -124)),   # bottom-right
)

# Three-handed (PMU Twister / jackpot SnG, iLayoutMaxPlayers "3"). Captured
# live 2026-11-01 (session-20261101-153347): the 3 seats sit on exactly the
# bottom, top-left and top-right points of the six-seat layout, and the dealer
# chip used the six-seat bottom / top-right markers. Clockwise order kept.
THREE_SEAT_LAYOUT = (SIX_SEAT_LAYOUT[0], SIX_SEAT_LAYOUT[2], SIX_SEAT_LAYOUT[4])

LAYOUTS = {"6": SIX_SEAT_LAYOUT, "3": THREE_SEAT_LAYOUT}


def _layout_for(seats):
    """Return the evidenced layout only when every seat agrees on it."""
    kinds = {seat.get("layout_max") for seat in seats}
    if len(kinds) != 1:
        return None
    layout = LAYOUTS.get(next(iter(kinds)))
    if layout is None or len(seats) != len(layout):
        return None
    return layout


POSITION_NAMES = {
    2: ("BTN/SB", "BB"),
    3: ("BTN", "SB", "BB"),
    4: ("BTN", "SB", "BB", "CO"),
    5: ("BTN", "SB", "BB", "HJ", "CO"),
    6: ("BTN", "SB", "BB", "UTG", "HJ", "CO"),
}


def retain_folded_participants(table, state):
    """Retain proved hand roles, never a departed player's current stack.

    Called only by the opt-in ledger. A native FOLD insert must terminate the
    complete captured prefix before an empty seat / cardless replacement may
    lose its native model. Current dealer and physical layout remain mandatory.
    """
    if (not state.get("baseline") or state.get("invalid") or not table.get("native_history_valid")
            or state.get("identity") != (table.get("table_id"), table.get("hand"))):
        return
    physical = {s.get("seat"): s for s in table.get("seats", {}).values()
                if str(s.get("seat", "")).isdecimal() and int(s["seat"]) > 0}
    layout = {k: (s.get("position"), s.get("position_type"), s.get("layout_max"), s.get("hero"))
              for k, s in physical.items()}
    dealers = table.get("dealers", [])
    if (_layout_for(list(physical.values())) is None or len(dealers) != 1 or dealers[0].get("active") is not True
            or dealers[0].get("shown") is not True):
        return
    marker = (dealers[0].get("position"), dealers[0].get("position_type"))
    proof = state.get("participant_proof")
    if proof is None:
        if table.get("confidence", {}).get("positions") == "confirmed":
            state["participant_proof"] = {
                "root": table.get("root"), "table": table.get("table"),
                "layout": deepcopy(layout), "marker": deepcopy(marker),
                "positions": deepcopy(table["positions"]), "timestamp": table.get("timestamp"),
                "names": {k: table["players"][physical[k]["avatar"]]["name"]
                          for k in table["positions"]}}
        return
    if (table.get("root") != proof["root"] or table.get("table") != proof["table"]
            or layout != proof["layout"] or marker != proof["marker"]):
        # A later return to the old geometry/dealer does not undo an ambiguity.
        state["participant_proof_blocked"] = True
        return
    if state.get("participant_proof_blocked"):
        return
    departures = {}
    for seat, name in proof["names"].items():
        current = table["players"].get(physical[seat].get("avatar"), {})
        if current.get("name") == name:
            continue
        events = [e for e in state["events"] if e["seat"] == seat]
        history = table.get("native_action_history", {}).get(seat, {})
        cards = table.get("seat_card_views", {}).get(seat, {})
        stamp = table.get("timestamp")
        if (not events or events[-1]["action"] != "FOLD"
                or any(e.get("player") != name or e.get("position") != proof["positions"][seat]
                       or e.get("confidence", {}).get("action") != "confirmed" for e in events)
                or any(e["action"] == "FOLD" for e in events[:-1])
                or not isinstance(stamp, (int, float)) or isinstance(stamp, bool)
                or not isinstance(events[-1].get("timestamp"), (int, float))
                or stamp < events[-1]["timestamp"]
                or any(history.get("streets", {}).values())
                or table.get("seat_bets", {}).get(seat, {}).get("active") is not False
                or not isinstance(current.get("name"), str)
                or (current["name"].strip() and cards.get("count") != "0")
                or (not current["name"].strip() and cards.get("count") not in (None, "0"))):
            state["participant_proof_blocked"] = True
            return
        rounds = {street: [] for street in ("preflop", "flop", "turn", "river")}
        for event in events:
            actions = rounds.get(event["street"])
            if actions is None or event["index"] != len(actions):
                return
            actions.append({"index": event["index"], "label": event["label"],
                            "action": event["action"], "confidence": "confirmed"})
        departures[seat] = {"player": name, "streets": rounds,
                            "source": "retained: captured native prefix ending in FOLD",
                            "fold_sequence": events[-1]["sequence"],
                            "fold_timestamp": events[-1]["timestamp"]}
    if not departures:
        # A known change of participants remains ambiguous even if that seat
        # later looks excluded again. Do not erase the reader's earlier veto.
        current = table
        if table.get("confidence", {}).get("positions") != "confirmed":
            current = deepcopy(table)
            derive_positions(current)
        if (current["confidence"].get("positions") == "confirmed"
                and current["positions"] != proof["positions"]):
            state["participant_proof_blocked"] = True
        return
    candidate = deepcopy(table)
    for seat, history in departures.items():
        avatar = physical[seat]["avatar"]
        occupant = candidate["players"][avatar]
        # Keep the live occupant observation separately. Its stack cannot be
        # attributed to the former participant, nor can an old stack be current.
        candidate.setdefault("retained_folded_participants", {})[seat] = {
            "player": history["player"], "fold_sequence": history["fold_sequence"],
            "fold_timestamp": history["fold_timestamp"],
            "positions_proved_at": proof["timestamp"],
            "current_occupant": deepcopy(occupant), "current_stack": "unknown"}
        candidate["players"][avatar] = {
            "avatar": avatar, "name": history["player"], "stack": None,
            "action": None, "folded": True, "sit_out": None,
            "timestamp": table.get("timestamp"), "source": "retained_folded_participant"}
        candidate["native_action_history"][seat] = history
    derive_positions(candidate)
    if (candidate["confidence"]["positions"] != "confirmed"
            or candidate["positions"] != proof["positions"]):
        state["participant_proof_blocked"] = True
        return
    for key in ("players", "native_action_history", "retained_folded_participants",
                "dealer_seat", "positions", "position_order", "hero_position"):
        table[key] = candidate[key]
    table["confidence"].update(dealer="confirmed", positions="confirmed")
    table["position_status"] = "Participants conservés après FOLD natif confirmé ; tapis du partant inconnu"


def _point(value):
    if not isinstance(value, dict):
        return None
    coordinates = (value.get("x"), value.get("y"))
    if any(isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n)
           for n in coordinates):
        return None
    return coordinates


def derive_positions(table):
    """Rebuild positions from THIS snapshot; never preserve an old dealer."""
    table.update(dealer_seat=None, positions={}, position_order=[], hero_position=None)
    table["confidence"].update(dealer="unknown", positions="unknown")
    if table.get("source") != "qt_scene" or not table.get("table_id") or not table.get("hand"):
        return
    seats = [seat for seat in table["seats"].values()
             if isinstance(seat.get("seat"), str) and seat["seat"].isdecimal()
             and int(seat["seat"]) > 0]
    layout_points = _layout_for(seats)
    if layout_points is None or any(seat.get("position_type") != "QPoint" for seat in seats):
        return
    size = len(layout_points)
    by_point = {_point(seat.get("position")): seat for seat in seats}
    if len(by_point) != size or set(by_point) != {point for point, _ in layout_points}:
        return
    if len({seat["seat"] for seat in seats}) != size:
        return
    dealers = table.get("dealers", [])
    if len(dealers) != 1:
        return
    dealer = dealers[0]
    if dealer.get("active") is not True or dealer.get("shown") is not True or dealer.get("position_type") != "QPoint":
        return
    candidates = [by_point[point] for point, marker in layout_points
                  if _point(dealer.get("position")) == marker]
    if len(candidates) != 1:
        return
    occupied = []
    names = set()
    for point, _ in layout_points:
        seat = by_point[point]
        player = table["players"].get(seat.get("avatar"))
        if not isinstance(player, dict) or not isinstance(player.get("name"), str):
            return
        name = player["name"].strip()
        if not name:
            continue  # keep the physical place in table["seats"], but no role
        cards = table.get("seat_card_views", {}).get(seat["seat"], {})
        card_evidence = (cards.get("count") == "2"
                         and (cards.get("shown") is True or player.get("folded") is True))
        history = table.get("native_action_history", {}).get(seat["seat"], {})
        action_evidence = any(actions for actions in history.get("streets", {}).values())
        bet = table.get("seat_bets", {}).get(seat["seat"], {})
        posted_evidence = (bet.get("active") is True and bet.get("show_bb") == "true"
                           and bet.get("switch_bb") == "true"
                           and (_amount_bb(bet.get("amount_bb")) or 0) > 0)
        if not (card_evidence or action_evidence or posted_evidence):
            if player.get("sit_out") is True or cards.get("count") == "0":
                continue  # native evidence proves this occupied seat did not receive cards
            # A seat name, sit-in state, or missing view alone does not prove
            # participation or exclusion. Keep the hand unconfirmed.
            return
        if name in names:
            return
        names.add(name)
        occupied.append(seat)
    dealer_seat = candidates[0]["seat"]
    ids = [seat["seat"] for seat in occupied]
    # A dead button, or an occupied seat not known to participate, is not a
    # normal live BTN. Do not fabricate its blinds/roles.
    if dealer_seat not in ids or len(ids) not in POSITION_NAMES:
        return
    index = ids.index(dealer_seat)
    order = occupied[index:] + occupied[:index]
    table["dealer_seat"] = dealer_seat
    table["position_order"] = [seat["seat"] for seat in order]
    table["positions"] = dict(zip(table["position_order"], POSITION_NAMES[len(order)]))
    hero = [seat for seat in occupied if seat.get("hero") is True]
    if len(hero) == 1:
        table["hero_position"] = table["positions"][hero[0]["seat"]]
    table["confidence"].update(dealer="confirmed", positions="confirmed")
    # Catch cross-model hand-start transitions and waiting/dead-blind cases.
    # This is a veto, never a source for assigning individual positions.
    pots = table.get("pots", [])
    if (table.get("boards", {}).get("normal") == [] and len(pots) == 1
            and pots[0].get("show_bb") == pots[0].get("switch_bb") == "true"
            and _amount_bb(pots[0].get("amount")) == 1.5):
        active = {seat: _amount_bb(v.get("amount_bb")) for seat, v in table.get("seat_bets", {}).items()
                  if v.get("active") is True and v.get("show_bb") == v.get("switch_bb") == "true"}
        if sorted(v for v in active.values() if v is not None) == [.5, 1] and len(active) == 2:
            small = next(seat for seat, amount in active.items() if amount == .5)
            big = next(seat for seat, amount in active.items() if amount == 1)
            if table["positions"].get(small) not in ("SB", "BTN/SB") or table["positions"].get(big) != "BB":
                table.update(dealer_seat=None, positions={}, position_order=[], hero_position=None)
                table["confidence"].update(dealer="unknown", positions="unknown")
