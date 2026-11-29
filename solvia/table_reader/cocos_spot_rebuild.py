# -*- coding: utf-8 -*-
"""Reconstruct a Stars decision spot from action buttons + stacks, not fragile overlay labels.

When hero is to act, Suivre/Check/Relancer are authoritative for to_call / min_raise.
Seat chip labels help fill multiway amounts; buttons always win on facing size.
"""
from __future__ import annotations

import re
from typing import Any

from cocos_build_table import (
    HERO,
    dealt_in_position_seats,
    infer_positions,
    parse_bb,
    position_labels,
)

_STUB = re.compile(r"Call\s*\n?\s*1000", re.I)


def parse_action_buttons(buttons: list[dict] | None) -> dict[str, Any]:
    """Read live FR/EN action bar. Ignores stub Call 1000 placeholders."""
    call_more = None
    raise_to = None
    can_check = False
    has_fold = False
    for b in buttons or []:
        if not isinstance(b, dict) or not b.get("visible"):
            continue
        blob = str(b.get("text") or "")
        if _STUB.search(blob):
            continue
        if re.search(r"Passer|Fold", blob, re.I):
            has_fold = True
        if re.search(r"\bCheck\b", blob, re.I) and not re.search(r"Suivre|Call", blob, re.I):
            can_check = True
            call_more = 0.0
        if re.search(r"Suivre|Call", blob, re.I):
            v = parse_bb(blob)
            if v is not None:
                call_more = v
        if re.search(r"Relancer|Raise|Miser|\bBet\b", blob, re.I):
            v = parse_bb(blob)
            if v is not None:
                raise_to = v
    return {
        "call_more": call_more,
        "raise_to": raise_to,
        "can_check": can_check or (call_more == 0.0),
        "has_fold": has_fold,
        "facing_known": call_more is not None or can_check,
    }


def positions_hero_as_bb(occupied: list[int], hero_seat: int) -> dict[str, str] | None:
    """Clockwise positions when SB chip is gone but hero still posts the BB (~1 BB in)."""
    seats = sorted(int(s) for s in occupied)
    if hero_seat not in seats or len(seats) < 2:
        return None
    bb = hero_seat
    si = seats.index(bb)
    sb = seats[(si - 1) % len(seats)]
    btn = seats[(si - 2) % len(seats)] if len(seats) > 2 else sb
    ordered = []
    start = seats.index(btn)
    for i in range(len(seats)):
        ordered.append(seats[(start + i) % len(seats)])
    labels = position_labels(len(ordered))
    if not labels:
        return None
    if len(ordered) == 2:
        return {str(sb): "BTN/SB", str(bb): "BB"}
    # Force BTN, SB, BB then rest after BB
    pos = {str(btn): "BTN", str(sb): "SB", str(bb): "BB"}
    rest_labels = [x for x in labels if x not in ("BTN", "SB", "BB", "BTN/SB")]
    after = []
    bi = seats.index(bb)
    for i in range(1, len(seats)):
        s = seats[(bi + i) % len(seats)]
        if s in (btn, sb, bb):
            continue
        after.append(s)
    # seats between BB and BTN going forward = UTG..CO
    forward = []
    i = (bi + 1) % len(seats)
    while seats[i] != btn:
        if seats[i] not in (sb, bb):
            forward.append(seats[i])
        i = (i + 1) % len(seats)
        if len(forward) > 10:
            break
    for seat, lab in zip(forward, rest_labels):
        pos[str(seat)] = lab
    return pos


def apply_button_facing(
    seat_bets: dict[str, dict],
    hero_seat: str | None,
    call_more: float | None,
) -> tuple[dict[str, dict], float | None]:
    """Return the amount the action bar implies; never assign it to an unobserved seat."""
    if hero_seat is None or call_more is None:
        return seat_bets, None
    hero_amt = float(seat_bets.get(hero_seat, {}).get("amount_bb") or 0.0)
    facing = round(hero_amt + float(call_more), 4)
    if call_more <= 0:
        return seat_bets, hero_amt
    # Never infer a seat from the amount alone; keep the observed scene.
    return seat_bets, facing


def rebuild_action_history(
    positions: dict[str, str] | None,
    seat_bets: dict[str, dict],
) -> list[dict]:
    if not positions:
        return []
    inv = {v: k for k, v in positions.items()}
    history: list[dict] = []
    for label, default in (("SB", 0.5), ("BTN/SB", 0.5), ("BB", 1.0)):
        seat = inv.get(label)
        if not seat:
            continue
        # Always post the blind size first; street raises are added below from seat_bets.
        history.append({
            "street": "preflop",
            "seat": str(seat),
            "action": "RAISE",
            "total_bb": float(default),
            "confidence": {"action": "inferred", "amount": "confirmed"},
        })
    raises = []
    for sid, info in seat_bets.items():
        bb = float(info.get("amount_bb") or 0.0)
        if bb <= 1.0 + 1e-9:
            continue
        if any(e["seat"] == str(sid) and abs(float(e["total_bb"]) - bb) < 1e-6 for e in history):
            continue
        raises.append({
            "street": "preflop",
            "seat": str(sid),
            "action": "RAISE",
            "total_bb": bb,
            "confidence": {"action": "inferred", "amount": "confirmed"},
        })
    # Chronological proxy: smaller street totals happened first (open then 3-bet…).
    raises.sort(key=lambda e: (float(e["total_bb"]), str(e["seat"])))
    history.extend(raises)
    seen = set()
    uniq = []
    for e in history:
        key = (e["seat"], float(e["total_bb"]))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(e)
    return uniq


def resolve_positions(
    occupied: list[int],
    seat_bets_classify: dict,
    seat_bets: dict[str, dict],
    hero_seat: str | None,
) -> dict[str, str] | None:
    pos = infer_positions(occupied, seat_bets_classify)
    if pos:
        return pos
    # Rebuild classify-shaped map from current seat_bets (may include 0.5/1.0)
    shaped = {}
    for sid, info in seat_bets.items():
        try:
            shaped[int(sid)] = {"amounts": [info.get("amount")], "dists": []}
        except Exception:
            pass
    pos = infer_positions(occupied, shaped)
    if pos:
        return pos
    if hero_seat is None:
        return None
    hero_amt = float(seat_bets.get(str(hero_seat), {}).get("amount_bb") or 0.0)
    # Hero posting BB (still ~1 BB in) while facing a raise, or check option as BB
    if abs(hero_amt - 1.0) <= 0.05 or abs(hero_amt - 0.0) <= 1e-9:
        try:
            return positions_hero_as_bb(occupied, int(hero_seat))
        except Exception:
            return None
    return None


def rebuild_table_street(table: dict) -> dict:
    """Mutate a pokerstars_cocos table so pot/to_call/history match the action bar."""
    if not isinstance(table, dict) or table.get("source") != "pokerstars_cocos":
        return table
    buttons = table.get("buttons") or []
    parsed = parse_action_buttons(buttons)
    seat_bets = {str(k): dict(v) for k, v in (table.get("seat_bets") or {}).items()
                 if isinstance(v, dict)}
    hero_seat = None
    for s in (table.get("seats") or {}).values():
        if isinstance(s, dict) and s.get("hero"):
            hero_seat = str(s.get("seat"))
            break
    if hero_seat is None:
        for avatar, p in (table.get("players") or {}).items():
            if isinstance(p, dict) and p.get("name") == HERO:
                seat_info = (table.get("seats") or {}).get(avatar) or {}
                if seat_info.get("seat") is not None:
                    hero_seat = str(seat_info["seat"])
                    break

    call_more = parsed["call_more"]
    seat_bets, facing = apply_button_facing(seat_bets, hero_seat, call_more)
    pot_amt = sum(float(v.get("amount_bb") or 0) for v in seat_bets.values())
    # Keep any larger pot already decoded
    for pot in table.get("pots") or []:
        if isinstance(pot, dict):
            v = parse_bb(pot.get("amount"))
            if v is not None:
                pot_amt = max(pot_amt, v)

    occupied = []
    for s in (table.get("seats") or {}).values():
        if isinstance(s, dict) and s.get("seat") is not None:
            occupied.append(int(s["seat"]))
    position_seats = dealt_in_position_seats(
        occupied,
        table.get("players") or {},
        require_native=bool(table.get("positions_require_dealt_in")),
    )
    # Prefer existing classify leftovers stored nowhere — use seat_bets shaped
    positions = table.get("positions") if table.get("confidence", {}).get("positions") == "confirmed" else None
    if not positions:
        positions = resolve_positions(position_seats, {}, seat_bets, hero_seat)

    history = rebuild_action_history(positions, seat_bets)
    # If board is postflop, keep existing actions list; preflop history is blinds+raises
    board = (table.get("boards") or {}).get("normal")
    is_preflop = isinstance(board, list) and len(board) == 0

    table["seat_bets"] = seat_bets
    table["pots"] = [{"amount": f"{pot_amt} BB", "complete_amount": f"{pot_amt} BB"}]
    if positions:
        table["positions"] = positions
    if is_preflop and history:
        table["action_history"] = history
        table["action_history_confirmed"] = False
        table["action_history_source"] = "inferred_from_visible_bet_totals"
    elif history and not table.get("action_history"):
        table["action_history"] = history
        table["action_history_confirmed"] = False
        table["action_history_source"] = "inferred_from_visible_bet_totals"

    conf = dict(table.get("confidence") or {})
    if positions:
        conf["positions"] = "inferred"
        table["positions_source"] = (
            "inferred_from_native_dealt_in_and_visible_small_blind"
            if table.get("positions_require_dealt_in")
            else "inferred_from_seat_order_and_blinds"
        )
    if table.get("action_history"):
        conf["actions"] = "inferred"
    # Button-facing coherence flag for the recorder gate
    table["stars_facing"] = {
        "call_more": call_more,
        "raise_to": parsed.get("raise_to"),
        "can_check": parsed.get("can_check"),
        "facing": facing,
        "hero_seat": hero_seat,
        "consistent": _facing_consistent(seat_bets, hero_seat, call_more, parsed.get("can_check")),
    }
    table["confidence"] = conf
    if table.get("actions") is None:
        table["actions"] = []
    return table


def _facing_consistent(seat_bets, hero_seat, call_more, can_check) -> bool:
    if can_check and (call_more is None or call_more == 0):
        return True
    if call_more is None:
        return False
    if hero_seat is None:
        return False
    hero_amt = float(seat_bets.get(str(hero_seat), {}).get("amount_bb") or 0.0)
    facing = hero_amt + float(call_more)
    street_max = max((float(v.get("amount_bb") or 0) for v in seat_bets.values()), default=0.0)
    return abs(street_max - facing) <= 0.08



_PRE_ORDER = ("UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN", "BTN/SB", "SB", "BB")
_POST_ORDER = ("SB", "BB", "UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN", "BTN/SB")


def _action_order(positions: dict[str, str] | None, board) -> list[str]:
    if not positions:
        return []
    labels = _POST_ORDER if isinstance(board, list) and len(board) > 0 else _PRE_ORDER
    inv = {}
    for seat, pos in positions.items():
        inv.setdefault(pos, str(seat))
    return [inv[p] for p in labels if p in inv]


def others_still_to_act(table: dict) -> bool:
    """True when a live seat can still act before the hero decision is valid.

    Preflop, the seats before Hero have already had their turn when the client
    offers Hero a check. Comparing every seat with the blind incorrectly made
    folded seats block the BB's option after a limp, so only positions after
    Hero in the preflop order are considered here.
    """
    positions = table.get("positions") or {}
    seat_bets = table.get("seat_bets") or {}
    board = (table.get("boards") or {}).get("normal")
    facing = table.get("stars_facing") or {}
    hero = facing.get("hero_seat")
    if hero is None:
        for s in (table.get("seats") or {}).values():
            if isinstance(s, dict) and s.get("hero"):
                hero = str(s.get("seat"))
                break
    if hero is None:
        return False
    amounts = {}
    for sid, info in seat_bets.items():
        if isinstance(info, dict):
            amounts[str(sid)] = float(info.get("amount_bb") or 0.0)
    for sid in positions:
        amounts.setdefault(str(sid), 0.0)
    folded = set()
    players = table.get("players") or {}
    for seat in (table.get("seats") or {}).values():
        if not isinstance(seat, dict) or seat.get("seat") is None:
            continue
        player = players.get(seat.get("avatar"))
        if isinstance(player, dict) and (
            player.get("folded") is True or player.get("sit_out") is True
        ):
            folded.add(str(seat["seat"]))
    street_max = max(amounts.values()) if amounts else 0.0
    order = _action_order(positions, board)
    if not order:
        return False
    if isinstance(board, list) and not board:
        try:
            hero_index = order.index(str(hero))
        except ValueError:
            return False
        for sid in order[hero_index + 1:]:
            if sid in folded:
                continue
            seat = next((s for s in (table.get("seats") or {}).values()
                         if isinstance(s, dict) and str(s.get("seat")) == sid), None)
            player = players.get(seat.get("avatar")) if isinstance(seat, dict) else None
            if isinstance(player, dict):
                if player.get("folded") is True or player.get("sit_out") is True:
                    continue
                stack = parse_bb(player.get("stack"))
                if stack == 0:
                    continue
            return True
        return False
    # Any live seat behind the current maximum may still have action to take.
    for sid in order:
        if sid == str(hero) or sid in folded:
            continue
        if amounts.get(sid, 0.0) + 1e-9 < street_max:
            return True
    return False


def spot_ready_for_stars_advice(table: dict) -> bool:
    """Only advise when hero cards + positions + button-facing agree."""
    if not isinstance(table, dict) or table.get("source") != "pokerstars_cocos":
        return True
    conf = table.get("confidence") or {}
    board = (table.get("boards") or {}).get("normal")
    if conf.get("hero_cards") != "confirmed":
        return False
    # Un board vide est normal avant le flop, même si Cocos ne le confirme pas.
    if conf.get("board") != "confirmed":
        if board not in (None, []) or int(table.get("board_visible_candidates") or 0) > 0:
            return False
    if conf.get("positions") != "confirmed" and not (
        isinstance(table.get("positions"), dict) and table.get("positions")
    ):
        return False
    facing = table.get("stars_facing") or {}
    # Must have parsed the bar; if fold+continue shown, facing must be consistent
    buttons = [b for b in (table.get("buttons") or []) if isinstance(b, dict) and b.get("visible")]
    if not buttons:
        return False
    if facing.get("consistent") is False:
        return False
    if facing.get("call_more") is None and not facing.get("can_check"):
        return False
    # PokerStars often paints Check/Bet before earlier seats act; don't advise then.
    if facing.get("can_check") and others_still_to_act(table):
        return False
    return True
