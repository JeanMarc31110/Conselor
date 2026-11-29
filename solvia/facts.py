"""Chiffres déjà calculés pour le conseil. Aucune fréquence, aucune EV."""
from __future__ import annotations

_POSTFLOP_ORDER = ("SB", "BB", "UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN")


def _bb(value):
    return f"{float(value):.2f}"


def decision_facts(spot):
    """Effectif restant, SPR, seuil du call et actions légales.

    Le SPR est le tapis restant effectif divisé par le pot lu. Le pot latéral
    n'est pas séparé. Le rake stratégique reste 0 tant qu'aucun rake n'est fourni.
    """
    if not isinstance(spot, dict) or not isinstance(spot.get("hero"), dict):
        return ["Calculs : données insuffisantes pour l'effectif et le SPR."]
    hero = spot["hero"]
    try:
        hero_stack = float(hero["stack_bb"])
        pot = float(spot["pot_bb"])
    except (KeyError, TypeError, ValueError):
        return ["Calculs : données insuffisantes pour l'effectif et le SPR."]
    lines = ["Calculs :"]
    active = spot.get("active_opponents")
    if active is None:
        active = [item for item in (spot.get("opponents") or [])
                  if not item.get("folded") and item.get("status") != "pause_stack_masqué"]
    lines.append(f"Adversaires encore dans le coup : {len(active)}.")
    hidden_stacks = [item for item in active if item.get("stack_bb") is None]
    depth = _depth_bb(hero, active)
    if depth is not None:
        qualifier = " parmi les tapis lisibles" if hidden_stacks else ""
        lines.append(
            f"Profondeur{qualifier} : {_bb(depth)} BB "
            "(plus petit tapis de départ encore dans le coup, mises de la street comprises)."
        )
    for opponent in hidden_stacks:
        who = f"{opponent.get('position') or ''} {opponent.get('name') or ''}".strip()
        committed = opponent.get("committed_bb")
        committed_text = f" mise engagée {_bb(committed)} BB," if committed is not None else ""
        lines.append(
            f"{who} : tapis résiduel masqué,{committed_text} effectif individuel inconnu ; "
            "ne pas l'assimiler à un joueur en pause."
        )
    for opponent in active:
        try:
            opp_stack = float(opponent["stack_bb"])
        except (KeyError, TypeError, ValueError):
            continue
        who = f"{opponent.get('position') or ''} {opponent.get('name') or ''}".strip()
        effective = min(hero_stack, opp_stack)
        if pot > 0:
            spr = effective / pot
            lines.append(
                f"Contre {who} : effectif restant {_bb(effective)} BB, "
                f"SPR {_bb(spr)} (tapis restant / pot lu)."
            )
        else:
            lines.append(f"Contre {who} : effectif restant {_bb(effective)} BB.")
    limits = spot.get("limits") if isinstance(spot.get("limits"), dict) else {}
    try:
        to_call = float(limits.get("to_call_bb", spot.get("to_call_bb") or 0))
    except (TypeError, ValueError):
        to_call = 0.0
    if to_call > 0 and pot + to_call > 0:
        price = to_call / (pot + to_call) * 100
        lines.append(
            "Seuil du call si plus aucune mise : "
            f"{price:.1f} % (call {_bb(to_call)} BB, pot lu {_bb(pot)} BB, "
            "mise adverse comprise)."
        )
    if spot.get("street") != "preflop":
        place = _postflop_place(hero.get("position"), active, active)
        if place:
            lines.append(place)
    legal = _legal_line(limits)
    if legal:
        lines.append(legal)
    side_pots = _separate_pots(spot)
    lines.append("Rake stratégique = 0 : hypothèse, pas un rake mesuré.")
    if side_pots is None:
        lines.append("Pas de pot latéral séparé.")
    else:
        parts = [f"pot principal {_bb(side_pots['main'])} BB"]
        parts.extend(
            f"pot latéral {index} {_bb(amount)} BB"
            for index, amount in enumerate(side_pots["side"], 1)
        )
        if side_pots["uncalled"] > 0:
            parts.append(f"{_bb(side_pots['uncalled'])} BB non suivis à rembourser")
        lines.append(
            "Pots séparés calculés depuis les engagements confirmés : "
            + "; ".join(parts) + "."
        )
    solver = _solver_line(spot)
    if solver:
        lines.append(solver)
    return lines


def _start_stack(player):
    try:
        return float(player["stack_bb"]) + float(player.get("committed_bb") or 0)
    except (KeyError, TypeError, ValueError):
        return None


def _depth_bb(hero, active):
    stacks = []
    hero_start = _start_stack(hero)
    if hero_start is not None:
        stacks.append(hero_start)
    for opponent in active:
        start = _start_stack(opponent)
        if start is not None:
            stacks.append(start)
    if not stacks:
        return None
    return min(stacks)


def _solver_line(spot):
    """Repère préflop déjà calculé. Absent si la grille manque ou si le spot n'est pas couvert."""
    if not isinstance(spot, dict) or spot.get("street") not in (None, "preflop"):
        return None
    try:
        from .solver_preflop import hint_line
        return hint_line(spot)
    except Exception:
        return None


def _postflop_place(hero_position, active, all_opponents=()):
    positions = [hero_position]
    positions.extend(item.get("position") for item in active)
    if any(position not in _POSTFLOP_ORDER and position != "BTN/SB" for position in positions):
        return None
    table_positions = {hero_position}
    table_positions.update(item.get("position") for item in all_opponents)
    if len(table_positions) == 2 and table_positions in ({"BTN", "BB"}, {"BTN/SB", "BB"}):
        order = {"BTN": 0, "BTN/SB": 0, "BB": 1}
    else:
        order = {name: index for index, name in enumerate(_POSTFLOP_ORDER)}
        order["BTN/SB"] = order["SB"]
    last = max(positions, key=lambda name: order[name])
    if last == hero_position:
        return "Parole postflop : le héros parle en dernier parmi les joueurs encore actifs."
    return "Parole postflop : un adversaire encore actif parle après le héros."


def _separate_pots(spot):
    """Sépare les contributions uniquement si l'historique confirmé ferme le pot."""
    if spot.get("commitments_confirmed") is not True:
        return None
    actions = spot.get("actions")
    if not isinstance(actions, list):
        return None
    per_street = {}
    for action in actions:
        if not isinstance(action, dict):
            return None
        if action.get("action") not in ("call", "bet", "raise"):
            continue
        seat = action.get("seat")
        street = action.get("street")
        total = action.get("total_to_bb")
        if seat is None or street not in ("preflop", "flop", "turn", "river"):
            return None
        try:
            total = float(total)
        except (TypeError, ValueError):
            return None
        if total < 0:
            return None
        key = (str(seat), street)
        per_street[key] = max(per_street.get(key, 0.0), total)
    totals = {}
    for (seat, _street), total in per_street.items():
        totals[seat] = totals.get(seat, 0.0) + total
    contributions = sorted(value for value in totals.values() if value > 0)
    if len(contributions) < 2 or len(set(contributions)) < 2:
        return None
    try:
        pot = float(spot["pot_bb"])
    except (KeyError, TypeError, ValueError):
        return None
    if abs(sum(contributions) - pot) > 0.02:
        return None
    main = 0.0
    side = []
    uncalled = 0.0
    previous = 0.0
    for level in sorted(set(contributions)):
        count = sum(value >= level for value in contributions)
        tranche = (level - previous) * count
        if count == 1:
            uncalled += tranche
        elif main == 0.0:
            main = tranche
        else:
            side.append(tranche)
        previous = level
    if main <= 0:
        return None
    return {"main": main, "side": side, "uncalled": uncalled}


def _legal_line(limits):
    if not limits:
        return None
    labels = []
    if limits.get("can_fold"):
        labels.append("fold")
    if limits.get("can_check"):
        labels.append("check")
    if limits.get("can_call"):
        try:
            labels.append(f"call {_bb(limits.get('to_call_bb') or 0)} BB")
        except (TypeError, ValueError):
            labels.append("call")
    if limits.get("can_bet"):
        labels.append("bet")
    if limits.get("can_raise"):
        labels.append("raise")
    if not labels:
        return None
    extra = []
    if limits.get("can_bet") and isinstance(limits.get("min_bet_to_bb"), (int, float)):
        extra.append(f"mise min {_bb(limits['min_bet_to_bb'])} BB")
    if limits.get("can_raise") and isinstance(limits.get("min_raise_to_bb"), (int, float)):
        extra.append(f"relance min {_bb(limits['min_raise_to_bb'])} BB")
    if (limits.get("can_bet") or limits.get("can_raise")) and isinstance(limits.get("max_total_bb"), (int, float)):
        extra.append(f"maximum {_bb(limits['max_total_bb'])} BB")
    if limits.get("all_in_only"):
        extra.append("tapis seul")
    suffix = f" ({'; '.join(extra)})" if extra else ""
    return "Actions légales : " + ", ".join(labels) + suffix + "."
