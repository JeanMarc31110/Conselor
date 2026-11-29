"""Reconstruction déterministe de l'historique d'une main PMU depuis le modèle natif.

Le client PMU fusionne les actions consécutives de même type d'un joueur sur une
street en une seule ligne dont le libellé porte un compteur, par exemple
``{ref:bet_type_raise_short_txt}(2)`` pour relance puis sur-relance. Le compteur
change par mise à jour de la ligne : aucun ``rowsInserted`` n'est émis, donc
aucun événement d'insertion n'arrive au lecteur (main 9159509349 : 4-bet du héros
puis tapis adverse absents). De même, un lecteur attaché en cours de main voit
des lignes sans événement d'insertion.

Ce module ne devine rien : il déplie chaque ligne native selon son compteur,
place les actions dans l'unique ordre de parole compatible (positions natives,
folds et tapis), puis calcule les montants à partir de preuves visibles
(montants natifs déjà lus, mise visible du siège, call = mise maximale, pot
complet). Toute incohérence ou ambiguïté lève ``Unresolved`` : l'appelant marque
alors l'historique incomplet au lieu d'inventer.
"""
from __future__ import annotations

import math
import re

from live_advice import _amount_bb

STREETS = ("preflop", "flop", "turn", "river")
BOARD_STREET = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}
PREFLOP_ORDER = ("UTG", "HJ", "CO", "BTN", "SB", "BTN/SB", "BB")
POSTFLOP_ORDER = ("SB", "BB", "UTG", "HJ", "CO", "BTN", "BTN/SB")
ALLIN_LABEL = "table_pz_all_in_txt"
TOL = 0.02 + 1e-9
_STAKES = re.compile(r"(\d+(?:,\d+)?)\s*€\s*/\s*(\d+(?:,\d+)?)\s*€")
# Montants natifs dignes de confiance (lus sur les jetons du siège au moment de l'action).
TRUSTED_SOURCES = ("native", "native_action_amount", "derived: all-in label + later snapshot chips",
                   "reconciled: later snapshot chip same hand/street/seat/index")
ORDER_NOTE = "derived: modèle natif (compteur de répétition) + ordre de parole"


class Unresolved(Exception):
    """Historique non reconstructible sans supposition."""


def model_units(table):
    """Actions du modèle natif dépliées selon le compteur de répétition."""
    units = {}
    for seat, history in (table.get("native_action_history") or {}).items():
        for street, actions in history.get("streets", {}).items():
            for action in actions:
                for k in range(1, max(1, int(action.get("repeat") or 1)) + 1):
                    units.setdefault((seat, street), []).append(
                        {"seat": seat, "street": street, "index": action["index"], "k": k,
                         "label": action["label"], "action": action.get("action"),
                         "player": history.get("player")})
    return units


def missing_units(table, events):
    """Nombre d'actions du modèle natif absentes de ``events`` (par siège et street)."""
    counts = {}
    for event in events:
        key = (event.get("seat"), event.get("street"))
        counts[key] = counts.get(key, 0) + 1
    return sum(max(0, len(units) - counts.get(key, 0)) for key, units in model_units(table).items())


def _stakes_sb(table):
    match = _STAKES.search(table.get("table") or "")
    if not match:
        return None
    small, big = (float(value.replace(",", ".")) for value in match.groups())
    return round(small / big, 4) if big > 0 else None


def _chips(table, seat):
    chips = (table.get("seat_bets") or {}).get(seat) or {}
    if chips.get("active") is not True:
        return 0.0 if chips.get("active") is False else None
    if chips.get("show_bb") != "true" or chips.get("switch_bb") != "true":
        return None
    amount = _amount_bb(chips.get("amount_bb"))
    return amount if amount is not None and math.isfinite(amount) and amount >= 0 else None


def _pot(table):
    pots = table.get("pots") or []
    if not pots:
        return None
    total = 0.0
    for pot in pots:
        amount = _amount_bb(pot.get("amount"))
        if (pot.get("source_class") != "CCompletePotData" or pot.get("show_bb") != "true"
                or pot.get("switch_bb") != "true" or amount is None or not math.isfinite(amount)):
            return None
        total += amount
    return total


# Montant linéaire en une seule inconnue X : (constante, coefficient).
def _lin(value):
    return (float(value), 0.0)


def _eq(a, b):
    return abs(a[0] - b[0]) <= TOL and abs(a[1] - b[1]) <= 1e-9


def _num(a, x=None):
    if a[1] == 0:
        return a[0]
    return None if x is None else a[0] + a[1] * x


def reconstruct(table, state, last_sequence, hero_to_act=False):
    """Retourne ``(events, info)`` ou lève ``Unresolved``."""
    board = (table.get("boards") or {}).get("normal")
    current = BOARD_STREET.get(len(board) if isinstance(board, list) else -1)
    if current is None:
        raise Unresolved("street courante inconnue")
    cur = STREETS.index(current)
    if not table.get("native_history_valid"):
        raise Unresolved("modèle natif incomplet")
    positions = table.get("positions") or {}
    if (table.get("confidence", {}).get("positions") != "confirmed" or len(positions) < 2
            or any(role not in PREFLOP_ORDER for role in positions.values())
            or len(set(positions.values())) != len(positions)):
        raise Unresolved("positions non confirmées")
    units = model_units(table)
    for (seat, street), rows in units.items():
        if seat not in positions:
            raise Unresolved(f"action native d'un siège hors participants ({seat})")
        if STREETS.index(street) > cur:
            raise Unresolved("action native sur une street future")
        for unit in rows:
            if unit["action"] is None and unit["label"] != ALLIN_LABEL:
                raise Unresolved(f"libellé natif inconnu ({unit['label']})")
    by_key = {(u["seat"], u["street"], u["index"], u["k"]): u for rows in units.values() for u in rows}
    known = {}
    for event in state.get("events", []):
        if event.get("index") is None:
            continue
        key = (event["seat"], event["street"], event["index"], event.get("repeat") or 1)
        if key not in by_key:
            raise Unresolved("action capturée absente du modèle natif")
        known[key] = event
    memory = state.get("model_amounts") or {}

    # 1. Ordre de parole : unique entrelacement compatible avec les files par siège.
    order_out, active, allin, next_actor = [], set(positions), set(), None
    for street in STREETS[:cur + 1]:
        roles = PREFLOP_ORDER if street == "preflop" else POSTFLOP_ORDER
        order = sorted(positions, key=lambda seat: roles.index(positions[seat]))
        queues = {seat: list(units.get((seat, street), [])) for seat in order}
        if any(queues[seat] for seat in order if seat not in active or seat in allin):
            raise Unresolved(f"{street}: action après fold ou tapis")
        pos, guard = 0, 0
        while any(queues.values()):
            guard += 1
            if guard > 400:
                raise Unresolved("ordre de parole non convergent")
            seat = order[pos % len(order)]
            pos += 1
            if seat not in active or seat in allin:
                continue
            if not queues[seat]:
                raise Unresolved(f"{street}: ordre de parole incohérent (siège {seat} sans action)")
            unit = queues[seat].pop(0)
            order_out.append(unit)
            if unit["action"] == "FOLD":
                active.discard(seat)
            elif unit["label"] == ALLIN_LABEL:
                allin.add(seat)
        if street == current:
            live = [seat for seat in order if seat in active and seat not in allin]
            if len(active) > 1 and live:
                for offset in range(len(order)):
                    seat = order[(pos + offset) % len(order)]
                    if seat in live:
                        next_actor = seat
                        break
    hero = next((s.get("seat") for s in table.get("seats", {}).values() if s.get("hero") is True), None)
    if hero_to_act and next_actor != hero:
        raise Unresolved(f"tour de parole déduit ({next_actor}) différent du héros ({hero})")

    # 2. L'ordre natif déjà capturé doit être respecté.
    rank = {(u["seat"], u["street"], u["index"], u["k"]): i for i, u in enumerate(order_out)}
    captured = sorted(known.items(), key=lambda item: item[1]["sequence"])
    if any(rank[a[0]] >= rank[b[0]] for a, b in zip(captured, captured[1:])):
        raise Unresolved("ordre natif capturé contredit l'ordre de parole")

    # 3. Montants.
    blinds = dict(state.get("blinds") or {})
    if not blinds:
        sb = _stakes_sb(table)
        for seat, role in positions.items():
            if role == "BB":
                blinds[seat] = 1.0
            elif role in ("SB", "BTN/SB"):
                if sb is None:
                    raise Unresolved("blindes inconnues")
                blinds[seat] = sb
    # Blindes vues sur les jetons avant toute action du siège (nouveau joueur qui paie
    # la BB, BB + SB morte...) : preuve directe, prioritaire sur les rôles.
    for seat, amount in (state.get("posts") or {}).items():
        if seat in positions:
            blinds[seat] = amount
    if current == "preflop":
        for seat, amount in blinds.items():
            if not units.get((seat, "preflop")):
                chips = _chips(table, seat)
                if chips is not None and abs(chips - amount) > TOL:
                    raise Unresolved("blinde visible différente des enjeux de la table")
    big = 1.0
    # Part morte d'une blinde (BB + SB morte = 1,4 BB) : comptée dans le pot et dans
    # les montants natifs du siège, mais pas dans la mise à égaliser.
    dead = {seat: round(amount - big, 4) for seat, amount in blinds.items()
            if amount > big + TOL and positions.get(seat) not in ("SB", "BTN/SB")}
    totals, actions, sources = {}, {}, {}
    x_key = None
    commitments = {}
    folded = set()
    for street in STREETS[:cur + 1]:
        rows = [u for u in order_out if u["street"] == street]
        committed = {seat: _lin(v) for seat, v in blinds.items()} if street == "preflop" else {}
        maximum = (_lin(max([v - dead.get(s, 0.0) for s, v in blinds.items()], default=0.0))
                   if street == "preflop" else _lin(0.0))
        offset = (lambda seat: dead.get(seat, 0.0)) if street == "preflop" else (lambda seat: 0.0)
        raised = False
        for i, unit in enumerate(rows):
            key = (unit["seat"], unit["street"], unit["index"], unit["k"])
            seat, action = unit["seat"], unit["action"]
            event = known.get(key)
            prior = committed.get(seat, _lin(0.0))
            if action == "FOLD":
                folded.add(seat)
                actions[key] = "FOLD"
                continue
            if action == "CHECK":
                live = (prior[0] - offset(seat), prior[1])
                if not _eq(live, maximum):
                    if (street == "preflop" and not raised and maximum[1] == 0
                            and seat not in blinds and prior == _lin(0.0)):
                        # Check préflop d'un siège sans blinde connue : il a forcément payé
                        # la BB (nouveau joueur) ; le pot complet le vérifie plus bas.
                        blinds[seat] = maximum[0]
                        committed[seat] = maximum
                    else:
                        raise Unresolved(f"{street}: check face à une mise ({seat})")
                actions[key] = "CHECK"
                continue
            total, source = None, None
            if (event is not None and event.get("total_bb") is not None
                    and event.get("confidence", {}).get("amount") == "confirmed"
                    and event.get("amount_source", "native") in TRUSTED_SOURCES):
                total, source = _lin(event["total_bb"]), event.get("amount_source", "native")
            elif key in memory:
                total, source = _lin(memory[key][1]), "derived: mémorisé (preuve antérieure)"
            if action == "CALL":
                expected = (maximum[0] + offset(seat), maximum[1])
                if total is not None and not _eq(total, expected) and _num(expected) is not None:
                    raise Unresolved(f"{street}: call différent de la mise maximale ({seat})")
                total, source = expected, source or "derived: call = mise maximale de la street"
            else:
                last_of_seat = not any(u["seat"] == seat for u in rows[i + 1:])
                if total is None and street == current and last_of_seat:
                    chips = _chips(table, seat)
                    if chips is not None and chips > 0:
                        total, source = _lin(chips), "derived: mise visible du siège"
                if total is None:
                    for later in rows[i + 1:]:
                        if later["action"] in ("BET", "RAISE") or later["label"] == ALLIN_LABEL:
                            break
                        later_event = known.get((later["seat"], later["street"], later["index"], later["k"]))
                        if (later["action"] == "CALL" and later_event is not None
                                and later_event.get("total_bb") is not None
                                and later_event.get("amount_source", "native") in TRUSTED_SOURCES):
                            total, source = _lin(later_event["total_bb"]), "derived: montant du call suivant"
                            break
                if total is None:
                    if x_key is not None:
                        raise Unresolved("plusieurs montants inconnus")
                    if action is None and any(u["action"] in ("CALL", "BET", "RAISE") or u["label"] == ALLIN_LABEL
                                              for u in rows[i + 1:]):
                        raise Unresolved(f"{street}: tapis de montant inconnu suivi d'actions")
                    x_key, total, source = key, (0.0, 1.0), "derived: pot complet observé"
                total_live = (total[0] - offset(seat), total[1])
                if action in ("BET", "RAISE"):
                    raised = True
                    max_n, total_n = _num(maximum), _num(total_live)
                    if max_n is not None and total_n is not None and total_n <= max_n + 1e-9:
                        raise Unresolved(f"{street}: relance non supérieure à la mise ({seat})")
                    if action == "BET" and max_n not in (None, 0.0):
                        raise Unresolved(f"{street}: bet face à une mise ({seat})")
                    maximum = total_live
                elif action is None and x_key != key:
                    total_n, max_n = _num(total_live), _num(maximum)
                    if total_n is not None and max_n is not None and total_n > max_n + 1e-9:
                        maximum, raised = total_live, True
            committed[seat] = total
            totals[key], sources[key] = total, source
            actions[key] = action
        if STREETS.index(street) < cur:
            for seat in positions:
                if seat in folded or seat in allin_seats(order_out, street):
                    continue
                value = committed.get(seat, _lin(0.0))
                if not _eq((value[0] - offset(seat), value[1]), maximum):
                    raise Unresolved(f"{street} non égalisée ({seat})")
        commitments[street] = committed

    # 4. Pot complet et mises visibles : preuves indépendantes (et inconnue X).
    pot = _pot(table)
    if pot is None:
        raise Unresolved("pot complet non lisible")
    total_lin = [0.0, 0.0]
    for committed in commitments.values():
        for value in committed.values():
            total_lin[0] += value[0]
            total_lin[1] += value[1]
    x = None
    if x_key is not None:
        if total_lin[1] <= 0:
            raise Unresolved("montant inconnu non déterminable")
        x = (pot - total_lin[0]) / total_lin[1]
        if not math.isfinite(x) or x <= 0:
            raise Unresolved("montant inconnu incohérent avec le pot")
    elif abs(total_lin[0] - pot) > TOL:
        raise Unresolved(f"pot incohérent: reconstruit {total_lin[0]:g} BB, observé {pot:g} BB")
    for seat in positions:
        chips = _chips(table, seat)
        value = _num(commitments[current].get(seat, _lin(0.0)), x)
        if chips is None or value is None or abs(chips - value) > TOL:
            raise Unresolved(f"mise visible du siège {seat} différente de l'historique reconstruit")

    # 5. Événements publiés (séquences natives conservées, dérivées interpolées).
    events, pending = [], []
    def flush(right):
        left = events[-1]["sequence"] if events else 0
        for n, item in enumerate(pending, 1):
            item["sequence"] = left + (right - left) * n / (len(pending) + 1)
            events.append(item)
        pending.clear()
    new_memory = {}
    max_by_street = {}
    for unit in order_out:
        key = (unit["seat"], unit["street"], unit["index"], unit["k"])
        total = totals.get(key)
        total_n = None if total is None else _num(total, x)
        action = actions[key]
        street_dead = dead.get(unit["seat"], 0.0) if unit["street"] == "preflop" else 0.0
        street_max = max_by_street.get(unit["street"], max([v - dead.get(s, 0.0) for s, v in blinds.items()], default=0.0)
                                       if unit["street"] == "preflop" else 0.0)
        if action is None:  # tapis : nature déduite du montant
            action = ("CALL" if total_n - street_dead <= street_max + TOL
                      else ("BET" if street_max == 0 else "RAISE"))
        if total_n is not None:
            max_by_street[unit["street"]] = max(street_max, total_n - street_dead)
        event = known.get(key)
        if event is not None:
            item = dict(event)
            item["confidence"] = dict(event.get("confidence") or {})
            if total_n is not None and (item.get("total_bb") is None or abs(item["total_bb"] - total_n) > TOL):
                item["total_bb"] = round(total_n, 2)
                item["amount_source"] = sources[key]
            if item.get("action") is None:
                item["action"] = action
            item["confidence"]["action"] = "confirmed"
            if action in ("CALL", "BET", "RAISE"):
                item["confidence"]["amount"] = "confirmed"
            flush(item["sequence"])
            events.append(item)
            continue
        item = {"sequence": None, "timestamp": table.get("timestamp"), "seat": unit["seat"],
                "player": unit["player"], "street": unit["street"], "index": unit["index"],
                "repeat": unit["k"], "label": unit["label"], "action": action,
                "position": positions.get(unit["seat"]),
                "total_bb": None if total_n is None else round(total_n, 2),
                "confidence": {"action": "confirmed",
                               "amount": "not_applicable" if total_n is None else "confirmed",
                               "order": ORDER_NOTE}}
        if total_n is not None:
            item["amount_source"] = sources[key]
            new_memory[key] = (action, round(total_n, 2))
        pending.append(item)
    flush(last_sequence + 1)
    return events, {"memory": new_memory, "next_actor": next_actor, "derived": sum(
        1 for e in events if e.get("confidence", {}).get("order") == ORDER_NOTE)}


def allin_seats(order_out, street):
    """Sièges à tapis au plus tard sur ``street``."""
    return {u["seat"] for u in order_out if u["label"] == ALLIN_LABEL
            and STREETS.index(u["street"]) <= STREETS.index(street)}