"""Situation de jeu lue sur une table déjà décodée par le lecteur Qt."""
from __future__ import annotations

import json
import re

_AGGRESSIVE = ("bet", "raise")
_CARD = re.compile(r"(?:10|[2-9TJQKA])[SHDC]")
_BB = re.compile(r"(\d+(?:[.,]\d+)?)\s*BB", re.IGNORECASE)
_BB_MARKUP = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*<span>\s*&nbsp;\s*</span>\s*"
    r"\{ref:table_amounts_in_bigblind_txt\}",
    re.IGNORECASE,
)
_EARLY_POSITIONS = ("UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4")
_PREFLOP_POSITION_ORDER = (*_EARLY_POSITIONS, "HJ", "CO", "BTN", "BTN/SB", "SB", "BB")
_KNOWN_POSITIONS = set(_PREFLOP_POSITION_ORDER)


class Abstain(ValueError):
    """La table décodée ne permet pas encore un conseil."""


def situation_key(spot):
    """Identifie un instant de décision. Une relance sur la même street change la clé.

    Le montant à payer et le cas « call = tapis » en font partie : si le lecteur
    rate une action (ex. 4-bet du héros puis tapis adverse), l'historique reste
    identique mais la décision a changé et doit recevoir un nouveau conseil.
    """
    limits = spot.get("limits") or {}
    to_call = spot.get("to_call_bb", limits.get("to_call_bb"))
    try:
        to_call = round(float(to_call), 1)
    except (TypeError, ValueError):
        to_call = None
    return (
        spot.get("hand"),
        spot["street"],
        json.dumps(spot["actions"], sort_keys=True, ensure_ascii=False),
        tuple(spot["board"]),
        tuple(spot["hero"]["cards"]),
        to_call,
        bool(limits.get("call_all_in")),
    )


def raise_bounds(street, actions, current_bb, hero_committed_bb, max_total_bb):
    """Taille minimale d'une mise ou d'une relance, en BB engagés sur la street.

    L'incrément minimal est la grosse blinde, ou le dernier relancement complet
    s'il est plus grand. Un tapis trop court pour cet incrément reste autorisé.
    """
    current = float(current_bb)
    committed = float(hero_committed_bb)
    max_total = float(max_total_bb)
    to_call = max(0.0, current - committed)
    aggressive = [item for item in actions
                  if item.get("street") == street and item.get("action") in _AGGRESSIVE]
    increment = 1.0
    previous = 1.0 if street == "preflop" else 0.0
    for item in aggressive:
        total = float(item["total_to_bb"])
        increase = total - previous
        # Un tapis inférieur au dernier incrément complet ne réouvre pas
        # l'incrément minimal pour les joueurs suivants.
        if increase > 1e-9 and increase + 1e-6 >= increment:
            increment = increase
        previous = max(previous, total)
    can_check = to_call <= 1e-9
    can_act = max_total > committed + 1e-9
    min_bet_to = None
    min_raise_to = None
    all_in_only = False
    if can_check and can_act:
        min_bet_to = min(committed + 1.0, max_total)
    elif not can_check and can_act and max_total > current + 1e-9:
        full = current + increment
        if max_total + 1e-6 >= full:
            min_raise_to = full
        else:
            min_raise_to = max_total
            all_in_only = True
    # Tapis adverse qui couvre le heros : seul choix fold ou call de tout son tapis.
    call_all_in = (not can_check) and can_act and max_total <= current + 1e-9
    if call_all_in:
        to_call = max_total - committed
    return {
        "to_call_bb": round(to_call, 2),
        "hero_committed_bb": round(committed, 2),
        "max_total_bb": round(max_total, 2),
        "min_bet_to_bb": None if min_bet_to is None else round(min_bet_to, 2),
        "min_raise_to_bb": None if min_raise_to is None else round(min_raise_to, 2),
        "all_in_only": all_in_only,
        "call_all_in": call_all_in,
        "can_fold": not can_check,
        "can_check": can_check,
        "can_call": (not can_check) and can_act,
        "can_bet": min_bet_to is not None,
        "can_raise": min_raise_to is not None,
        # En préflop il y a toujours une blinde à relever : une agression s'affiche RAISE.
        "street": street,
    }


def amount_bb(value):
    """Lit un montant en BB, y compris le balisage affiché par le client."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        return number if number >= 0 else None
    if not isinstance(value, str):
        return None
    text = value.strip()
    match = _BB.fullmatch(text) or _BB_MARKUP.fullmatch(text)
    if match is None:
        return None
    return float(match.group(1).replace(",", "."))


def hero_to_act(table):
    """Vrai si un contrôle de réponse actif est affiché (boutons Stars ou Qt)."""
    if isinstance(table, dict) and table.get("source") == "pokerstars_cocos":
        try:
            from cocos_build_table import stars_hero_to_act as _stars_hero_to_act
        except ImportError:
            import sys
            from pathlib import Path as _Path
            tr = str(_Path(__file__).resolve().parent / "table_reader")
            if tr not in sys.path:
                sys.path.insert(0, tr)
            from cocos_build_table import stars_hero_to_act as _stars_hero_to_act
        return _stars_hero_to_act(table)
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


def _mapped_position(position, has_board):
    if position == "BTN/SB":
        return "BTN" if has_board else "SB"
    return position


def _valid_card(card):
    return isinstance(card, str) and _CARD.fullmatch(card) is not None


def _canonical_card(card):
    return "T" + card[2:] if card.startswith("10") else card


def _street(board):
    return {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(len(board))


def _pot_from_actions(actions):
    """Somme des engagements confirmés. Le libellé de pot du client peut rester sur les blindes."""
    committed = {}
    for action in actions:
        if action.get("action") not in ("call", "bet", "raise"):
            continue
        key = (action.get("street"), str(action.get("seat")))
        total = float(action.get("total_to_bb") or 0)
        committed[key] = max(committed.get(key, 0.0), total)
    return sum(committed.values())


def _hero_seat(table):
    seats = table.get("seats")
    if not isinstance(seats, dict):
        raise Abstain("siège héros incohérent")
    found = [seat for seat in seats.values()
             if isinstance(seat, dict) and seat.get("hero") is True]
    if len(found) != 1 or not str(found[0].get("seat")):
        raise Abstain("siège héros incohérent")
    return found[0]


def _player(table, seat):
    avatar = seat.get("avatar")
    players = table.get("players")
    if not isinstance(players, dict):
        return None
    player = players.get(avatar)
    return player if isinstance(player, dict) else None



_TITLE_BLINDS = re.compile(
    r"\|\s*(\d+(?:[.,]\d+)?)\s*/\s*(\d+(?:[.,]\d+)?)\s*\|"
)


def _inactive_ante_amounts(table, seats):
    """Antes encore affichées devant les sièges inactifs, déjà en BB."""
    records = table.get("seat_bets")
    if not isinstance(records, dict):
        return []
    amounts = []
    for seat in seats:
        item = records.get(str(seat))
        if not isinstance(item, dict) or item.get("active") is not False:
            continue
        amount = amount_bb(item.get("amount_bb"))
        if amount:
            amounts.append(amount)
    return amounts


def _ante_bb_from_title(table):
    """Ante en BB seulement si le titre donne une unité BB, ou des jetons avec la BB.

    Sert uniquement à expliquer l'écart pot / mises préflop, sans écrire cette
    conversion dans le spot. Exemple : « Ante 50 » à 250/500 → 0,10 BB.
    """
    info = table.get("tournament_info")
    if not isinstance(info, dict):
        return None
    ante = info.get("ante")
    if not isinstance(ante, (int, float)) or isinstance(ante, bool) or ante <= 0:
        return None
    unit = info.get("ante_unit")
    if unit == "bb":
        return float(ante)
    title = info.get("title") or table.get("table") or ""
    if not isinstance(title, str):
        return None
    match = _TITLE_BLINDS.search(title)
    if match is None:
        return None
    bb = float(match.group(2).replace(",", "."))
    if bb <= 0:
        return None
    if unit in (None, "chips"):
        return float(ante) / bb
    return None


def _preflop_pot_matches_bets(table, positions, pot, bets):
    """Vrai si le pot préflop égale les mises actives, éventuellement plus les antes."""
    posted = sum(bets[seat] for seat in positions)
    if abs(posted - pot) <= 0.02:
        return True
    gap = pot - posted
    if gap < -0.02:
        return False
    # Ex. pot 2,10 = SB 0,50 + BB 1,00 + 6 × 0,10. Les antes des sièges encore
    # inactifs restent affichées ; celles de SB et BB sont déjà dans le pot sans
    # être ajoutées à leur mise (0,50 et 1,00).
    inactive = _inactive_ante_amounts(table, positions)
    visible = sum(inactive)
    hidden = gap - visible
    units = {round(value, 4) for value in inactive}
    unit = next(iter(units)) if len(units) == 1 else None
    n_active = sum(1 for seat in positions if bets.get(seat, 0) > 1e-9)
    if unit and unit > 1e-9 and abs(hidden - n_active * unit) <= 0.02:
        return True
    if visible > 0 and abs(hidden) <= 0.02:
        return True
    ante_bb = _ante_bb_from_title(table)
    if ante_bb and ante_bb > 1e-9 and abs(posted + ante_bb * len(positions) - pot) <= 0.02:
        return True
    return False


def _table_amounts(table):
    pots = table.get("pots")
    if not isinstance(pots, list) or not pots:
        raise Abstain("pot illisible")
    amounts = [amount_bb(pot.get("amount")) for pot in pots if isinstance(pot, dict)]
    if len(amounts) != len(pots) or any(amount is None for amount in amounts):
        raise Abstain("pot illisible")
    pot = sum(amounts)
    for item in pots:
        if not isinstance(item, dict):
            continue
        complete = amount_bb(item.get("complete_amount"))
        if complete is not None and complete > pot:
            pot = complete
    bets = table.get("seat_bets")
    if not isinstance(bets, dict) or not bets:
        raise Abstain("mises par siège incomplètes")
    parsed = {}
    for seat, item in bets.items():
        if not isinstance(item, dict):
            raise Abstain("mise par siège illisible")
        if item.get("active") is True:
            amount = amount_bb(item.get("amount_bb"))
            if amount is None:
                raise Abstain("mise par siège illisible")
        elif item.get("active") is False:
            amount = 0.0
        else:
            raise Abstain("mise par siège non confirmée")
        parsed[str(seat)] = amount
    if sum(parsed.values()) > pot + 1e-6:
        raise Abstain("pot incohérent avec les mises")
    return pot, parsed


def _action_rows_ready(table):
    """Les actions déjà lues ont un montant utilisable, même si le lot n'est pas certifié complet."""
    actions = table.get("actions")
    history = table.get("action_history")
    if not isinstance(actions, list) or not isinstance(history, list):
        return False
    for entry in history + actions:
        if not isinstance(entry, dict):
            return False
        confidence = entry.get("confidence")
        if isinstance(confidence, dict) and confidence.get("action") != "confirmed":
            return False
        if entry.get("action") in ("CALL", "BET", "RAISE"):
            total = entry.get("total_bb")
            if (not isinstance(confidence, dict) or confidence.get("amount") != "confirmed"
                    or total is None or total == ""):
                return False
    return True


def _promote_read_history(table):
    promoted = dict(table)
    promoted["action_history_confirmed"] = True
    confidence = dict(table.get("confidence") or {})
    confidence["actions"] = "confirmed"
    promoted["confidence"] = confidence
    return promoted


def _history(table, positions):
    entries = []
    preflop = table.get("action_history")
    postflop = table.get("actions")
    if not isinstance(preflop, list) or not isinstance(postflop, list):
        raise Abstain("historique d’actions illisible")
    for entry in preflop:
        if isinstance(entry, dict) and entry.get("street") == "preflop":
            entries.append(entry)
    entries.extend(entry for entry in postflop
                   if isinstance(entry, dict) and entry.get("street") in ("flop", "turn", "river"))
    running = {}
    street_max = {street: 0.0 for street in ("preflop", "flop", "turn", "river")}
    normalized = []
    for entry in entries:
        seat = str(entry.get("seat"))
        street, action = entry.get("street"), entry.get("action")
        if seat not in positions or street not in street_max or action not in (
                "FOLD", "CHECK", "CALL", "BET", "RAISE"):
            raise Abstain("historique d’actions incohérent")
        confidence = entry.get("confidence")
        action_confidence = confidence.get("action") if isinstance(confidence, dict) else None
        if isinstance(confidence, dict) and action_confidence != "confirmed" and not (
            table.get("source") == "pokerstars_cocos" and action_confidence == "inferred"
        ):
            raise Abstain("action non confirmée")
        if action in ("CALL", "BET", "RAISE"):
            total = amount_bb(entry.get("total_bb"))
            amount_confidence = confidence.get("amount") if isinstance(confidence, dict) else None
            if total is None or amount_confidence != "confirmed":
                raise Abstain("montant d’action non confirmé")
        else:
            total = running.get((street, seat), 0.0)
        prior = running.get((street, seat), 0.0)
        kind = {"FOLD": "fold", "CHECK": "check", "CALL": "call",
                "BET": "bet", "RAISE": "raise"}[action]
        normalized.append({
            "seat": seat,
            "position": positions[seat],
            "street": street,
            "action": kind,
            "total_to_bb": total,
            "added_bb": max(0.0, total - prior),
        })
        running[(street, seat)] = total
        street_max[street] = max(street_max[street], total)
    return normalized


def _preflop_order_context(table, positions, hero_id, bets, stacks, actions, folded_positions):
    """Infer passed/future preflop seats from Hero's live turn and visible contributions.

    Cocos often exposes the action buttons but no per-seat fold flag. In that case,
    a seat already passed in the current action cycle that has not matched the
    current amount and is not all-in has folded for this decision. Keep that
    inference explicitly labeled; never call seats after Hero folded.
    """
    if (table.get("source") != "pokerstars_cocos" or not hero_to_act(table)
            or hero_id not in positions):
        return None
    order_by_position = {position: seat for seat, position in positions.items()}
    order = [order_by_position[position] for position in _PREFLOP_POSITION_ORDER
             if position in order_by_position]
    if hero_id not in order:
        return None
    aggressors = [action for action in actions
                  if action.get("street") == "preflop"
                  and action.get("action") in ("raise", "bet")
                  and action.get("total_to_bb", 0) > 1.000001]
    aggressor = aggressors[-1].get("seat") if aggressors else None
    if aggressor is not None:
        if aggressor not in order:
            return None
        aggressor_index = order.index(aggressor)
        hero_index_in_order = order.index(hero_id)
        after_aggressor = order[aggressor_index + 1:]
        already_acted = order[:aggressor_index]
        if hero_index_in_order > aggressor_index:
            # Hero is still in the first pass after the raiser. Seats before
            # the raiser have already folded or entered the pot; do not wrap
            # them around as though they were yet to act.
            cycle = after_aggressor
        else:
            # A later raise reopened action for players who acted earlier.
            cycle = after_aggressor + already_acted
    else:
        # Unraised preflop action starts at UTG and proceeds toward the blinds.
        aggressor_index = None
        already_acted = []
        cycle = order
    try:
        hero_index = cycle.index(hero_id)
    except ValueError:
        return None
    target = max((float(bets.get(seat, 0.0) or 0.0) for seat in positions), default=0.0)
    before_hero = cycle[:hero_index]
    after_hero = cycle[hero_index + 1:]
    inferred_folded = []
    for seat in before_hero:
        if seat == aggressor or positions[seat] in folded_positions:
            continue
        stack = stacks.get(seat)
        if (stack is not None and stack > 0
                and float(bets.get(seat, 0.0) or 0.0) + 1e-9 < target):
            inferred_folded.append(seat)

    prior_voluntary = {
        action.get("seat") for action in actions
        if action.get("street") == "preflop"
        and action.get("action") in ("call", "bet", "raise")
    }
    prior_pending = []
    if aggressor is not None and order.index(hero_id) > aggressor_index:
        for seat in already_acted:
            if seat in folded_positions:
                continue
            committed = float(bets.get(seat, 0.0) or 0.0)
            if seat in prior_voluntary and committed + 1e-9 < target:
                # A limper/caller before the latest raise gets another action
                # after the seats that were still behind the raiser.
                prior_pending.append(seat)
            elif seat not in prior_voluntary and committed + 1e-9 < target:
                stack = stacks.get(seat)
                if stack is not None and stack > 0:
                    inferred_folded.append(seat)

    remaining = [seat for seat in after_hero + prior_pending
                 if positions[seat] not in folded_positions
                 and not (stacks.get(seat) == 0
                          and float(bets.get(seat, 0.0) or 0.0) + 1e-9 < target)]
    return {
        "aggressor_seat": aggressor,
        "inferred_folded_seats": inferred_folded,
        "remaining_to_act_seats": remaining,
        "inference": "ordre préflop, tour actif de Hero et contributions visibles",
    }


def _infer_postflop_preflop_folds(table, positions, hero_id, pot, actions, street):
    """Prune seats that cannot have contributed to a verified PokerStars pot.

    Cocos can leave folded flags unset after the flop. For ordinary cash tables,
    an exact preflop pot match can prove that unnamed seats never called: account
    for blinds, recorded preflop actions, Hero's call, and recorded postflop chips.
    Any unexplained chip prevents inference.
    """
    if (table.get("source") != "pokerstars_cocos" or street not in ("flop", "turn", "river")
            or not isinstance(table.get("table"), str)
            or not re.search(r"\d+(?:[.,]\d+)?\s*€\s*/\s*\d+(?:[.,]\d+)?\s*€",
                             table["table"])):
        return set()
    preflop = [row for row in actions if row.get("street") == "preflop"]
    raises = [row for row in preflop if row.get("action") in ("raise", "bet")]
    if len(raises) != 1:
        return set()

    forced = {
        seat: (0.5 if position in ("SB", "BTN/SB") else 1.0 if position == "BB" else 0.0)
        for seat, position in positions.items()
    }
    contributions = dict(forced)
    known_in_hand = {hero_id}
    for row in preflop:
        seat = str(row.get("seat"))
        if row.get("action") not in ("call", "bet", "raise"):
            continue
        total = row.get("total_to_bb")
        if not isinstance(total, (int, float)) or isinstance(total, bool):
            return set()
        contributions[seat] = max(contributions.get(seat, 0.0), float(total))
        known_in_hand.add(seat)

    target = max([1.0, *(float(v) for v in contributions.values())])
    contributions[hero_id] = max(contributions.get(hero_id, 0.0), target)
    # A postflop wager/call is direct evidence that this seat reached the flop.
    for row in actions:
        if row.get("street") != "preflop" and row.get("action") in ("call", "bet", "raise"):
            seat = str(row.get("seat"))
            if seat in positions:
                known_in_hand.add(seat)

    postflop_chips = sum(
        float(row.get("added_bb") or 0.0)
        for row in actions if row.get("street") in ("flop", "turn", "river")
    )
    observed_preflop = float(pot) - postflop_chips
    accounted_preflop = sum(contributions.values())
    if observed_preflop <= 0 or abs(observed_preflop - accounted_preflop) > 0.03:
        return set()
    return {
        seat for seat in positions
        if seat != hero_id and seat not in known_in_hand
    }


def _read_table(table):
    if not isinstance(table, dict):
        raise Abstain("scène illisible")
    stars = table.get("source") == "pokerstars_cocos"
    facing = table.get("stars_facing") if stars else None
    if isinstance(facing, dict) and facing.get("consistent") is False:
        raise Abstain("PokerStars incohérente : bouton et mises par siège divergent")
    if not hero_to_act(table):
        raise Abstain("héros pas à jouer")
    confidence = table.get("confidence")
    if not isinstance(confidence, dict):
        raise Abstain("niveaux de confiance absents")
    hand_id = table.get("hand")
    synthetic_stars_hand = stars and isinstance(hand_id, str) and bool(hand_id.strip()) \
        and confidence.get("hand") != "confirmed"
    if confidence.get("hand") != "confirmed" and not synthetic_stars_hand:
        raise Abstain("main non confirmée")
    if confidence.get("hero_cards") != "confirmed":
        raise Abstain("cartes héros non confirmées")
    if confidence.get("positions") != "confirmed":
        if not (stars and isinstance(table.get("positions"), dict) and table.get("positions")):
            raise Abstain("positions non confirmées")
    if confidence.get("actions") != "confirmed" or table.get("action_history_confirmed") is not True:
        if not (stars and isinstance(table.get("action_history"), list)):
            raise Abstain("historique d’actions non confirmé")
    boards = table.get("boards")
    if not isinstance(boards, dict):
        raise Abstain("boards illisibles")
    if boards.get("upper") not in (None, []) or boards.get("lower") not in (None, []):
        raise Abstain("board supérieur/inférieur présent")
    board = boards.get("normal")
    if board is None:
        # Scène en transition (board pas encore posé) : attente, pas incohérence.
        raise Abstain("board incomplet")
    if not isinstance(board, list) or any(not _valid_card(card) for card in board):
        shown = " ".join(str(card) for card in board) if isinstance(board, list) else "?"
        raise Abstain(f"board incohérent ({shown})")
    if _street(board) is None:
        raise Abstain("board incomplet")
    cards = table.get("hero_cards")
    if not (isinstance(cards, list) and len(cards) == 2 and all(_valid_card(card) for card in cards)):
        raise Abstain("cartes héros illisibles")
    hero_cards = [_canonical_card(card) for card in cards]
    board = [_canonical_card(card) for card in board]
    if len(set(hero_cards + board)) != len(hero_cards + board):
        raise Abstain("cartes dupliquées")
    raw_positions = table.get("positions")
    if (not isinstance(raw_positions, dict) or not raw_positions
            or any(not isinstance(position, str) or position not in _KNOWN_POSITIONS
                   for position in raw_positions.values())
            or len(set(raw_positions.values())) != len(raw_positions)):
        raise Abstain("positions incomplètes ou incohérentes")
    has_board = bool(board)
    positions = {str(seat): _mapped_position(position, has_board)
                 for seat, position in raw_positions.items()}
    hero = _hero_seat(table)
    hero_id = str(hero.get("seat"))
    if hero_id not in positions:
        raise Abstain("siège héros incohérent")
    pot, bets = _table_amounts(table)
    for seat in positions:
        if seat not in bets:
            raise Abstain("mises par siège incomplètes")
    if not board and not _preflop_pot_matches_bets(table, positions, pot, bets):
        # PokerStars affiche le pot déjà ramassé, plus gros que les jetons encore
        # devant les sièges. On le garde s'il couvre les mises et que le bouton
        # de suivi colle. Un pot plus petit que les mises reste refusé.
        facing = table.get("stars_facing") if stars else None
        posted = sum(bets[seat] for seat in positions)
        if not (
            stars and isinstance(facing, dict) and facing.get("consistent") is True
            and pot + 1e-6 >= posted
        ):
            raise Abstain("pot incohérent avec les mises")
    stacks = {}
    names = {}
    scene_folded = set()
    paused_stack_hidden = set()
    stack_hidden_after_action = set()
    actions = _history(table, positions)
    for seat_id in positions:
        seat_record = next((seat for seat in table["seats"].values()
                            if isinstance(seat, dict) and str(seat.get("seat")) == seat_id), None)
        if seat_record is None:
            raise Abstain("sièges incomplets")
        player = _player(table, seat_record)
        if player is None:
            raise Abstain("joueur sans tapis lisible")
        stack = amount_bb(player.get("stack"))
        if stack is None:
            # Joueur couche puis parti de la table : tapis vide, il n'est plus dans le coup.
            if player.get("folded") is True or seat_id != hero_id and player.get("sit_out") is True:
                stack = 0.0
            elif stars and seat_id != hero_id:
                # A hidden stack alone can mean a paused seat, but a seat with
                # a live wager and a recorded voluntary action is participating.
                # Keep it active with unknown remaining stack; never relabel an
                # observed raise/call/bet as a pause or invent a stack value.
                contributed_after_action = (
                    float(bets.get(seat_id, 0.0) or 0.0) > 0
                    and any(action.get("seat") == seat_id
                            and action.get("street") == "preflop"
                            and action.get("action") in ("call", "bet", "raise")
                            for action in actions)
                )
                if contributed_after_action:
                    stack_hidden_after_action.add(seat_id)
                else:
                    paused_stack_hidden.add(seat_id)
            else:
                raise Abstain("tapis illisible")
        stacks[seat_id] = stack
        if player.get("folded") is True or player.get("sit_out") is True:
            scene_folded.add(seat_id)
        names[seat_id] = player.get("name") if isinstance(player.get("name"), str) else None
    contributed = _pot_from_actions(actions)
    if contributed > pot + 0.02:
        pot = round(contributed, 2)
    # Couché : action FOLD lue, ou drapeau "folded"/"sit_out" de la scène pour la main.
    folded_from_scene_or_history = {item["position"] for item in actions if item["action"] == "fold"}
    folded_from_scene_or_history |= {positions[seat] for seat in scene_folded if seat != hero_id}
    street = _street(board)
    inferred_postflop_folded_seats = _infer_postflop_preflop_folds(
        table, positions, hero_id, pot, actions, street,
    )
    inferred_postflop_folded = {
        positions[seat] for seat in inferred_postflop_folded_seats if seat in positions
    }
    preflop_order = (_preflop_order_context(
        table, positions, hero_id, bets, stacks, actions, folded_from_scene_or_history
    ) if street == "preflop" else None)
    inferred_folded_seats = set(preflop_order.get("inferred_folded_seats") or []) \
        if isinstance(preflop_order, dict) else set()
    folded = set(folded_from_scene_or_history)
    folded.update(positions[seat] for seat in inferred_folded_seats if seat in positions)
    folded.update(inferred_postflop_folded)
    hero_committed = bets.get(hero_id, 0.0)
    current = max((bets[seat] for seat in positions), default=0.0)
    hero_stack = stacks[hero_id]
    active = [seat for seat in positions
              if seat != hero_id and positions[seat] not in folded
              and seat not in paused_stack_hidden
              and (stacks[seat] is None or stacks[seat] > 0 or bets.get(seat, 0) > 0)]
    if not active:
        raise Abstain("adversaire actif absent")
    opponents = []
    for seat_id, position in positions.items():
        if seat_id == hero_id or not names.get(seat_id):
            continue
        if position in folded_from_scene_or_history:
            status = "couché_confirmé"
        elif seat_id in inferred_folded_seats:
            status = "couché_inféré_par_ordre"
        elif seat_id in inferred_postflop_folded_seats:
            status = "couché_inféré_par_pot_préflop"
        elif seat_id in paused_stack_hidden:
            status = "pause_stack_masqué"
        elif seat_id in stack_hidden_after_action:
            status = "tapis_masqué_après_action"
        elif isinstance(preflop_order, dict) and seat_id in preflop_order.get("remaining_to_act_seats", []):
            status = "à_parler_après_héros"
        else:
            status = "actif_ou_inconnu"
        opponents.append({
            "name": names[seat_id],
            "position": position,
            "stack_bb": stacks[seat_id],
            "committed_bb": bets.get(seat_id, 0.0),
            "folded": position in folded,
            "status": status,
        })
    if not any(not item["folded"] and item.get("status") != "pause_stack_masqué"
               for item in opponents):
        raise Abstain("adversaire actif absent")
    limits = raise_bounds(street, actions, current, hero_committed, hero_committed + hero_stack)
    # La liste des actions du client est la source de vérité pour savoir si
    # une relance est encore proposée (notamment après un tapis court).
    active_buttons = [button for button in table.get("buttons") or []
                      if isinstance(button, dict) and button.get("visible") is True
                      and button.get("enabled") is True]
    aggressive_button = any(
        str(button.get("action_id")) in {"5", "23"}
        or bool(re.search(r"\b(bet|raise|miser|relancer)\b", " ".join(
            str(button.get(key) or "") for key in ("text_id", "text")
        ), re.IGNORECASE))
        for button in active_buttons
    )
    if limits["all_in_only"] and any(
        str(button.get("action_id")) == "7"
        or bool(re.search(r"all[ -]?in|tapis", " ".join(
            str(button.get(key) or "") for key in ("text_id", "text")
        ), re.IGNORECASE))
        for button in active_buttons
    ):
        aggressive_button = True
    if not aggressive_button:
        limits["can_raise"] = False
        limits["can_bet"] = False
    reader_warnings = []
    if confidence.get("actions") != "confirmed" or table.get("action_history_confirmed") is not True:
        reader_warnings.append(
            "PokerStars : historique reconstitué à partir des snapshots Cocos et non certifié complet ; "
            "ne déduis pas une action absente de la liste."
        )
    if preflop_order and inferred_folded_seats:
        inferred_positions = [positions[seat] for seat in inferred_folded_seats]
        reader_warnings.append(
            "PokerStars préflop : sièges couchés inférés par l'ordre d'action et leurs mises "
            f"inférieures au montant courant ({', '.join(inferred_positions)}); le client ne fournit "
            "pas de signal fold confirmé pour eux."
        )
    if inferred_postflop_folded_seats:
        inferred_positions = [positions[seat] for seat in sorted(inferred_postflop_folded_seats)]
        reader_warnings.append(
            "PokerStars postflop : sièges inférés couchés car le pot préflop exact "
            f"n'inclut aucune contribution de leur part ({', '.join(inferred_positions)})."
        )
    preflop_context = None
    if isinstance(preflop_order, dict):
        def seat_summary(seat):
            return {"seat": seat, "position": positions[seat], "name": names.get(seat)}
        preflop_context = {
            "hero_position": positions[hero_id],
            "aggressor": seat_summary(preflop_order["aggressor_seat"])
            if preflop_order.get("aggressor_seat") in positions else None,
            "inferred_folded": [seat_summary(seat) for seat in preflop_order["inferred_folded_seats"]],
            "remaining_to_act": [seat_summary(seat) for seat in preflop_order["remaining_to_act_seats"]],
            "inference": preflop_order["inference"],
        }
    return {
        "hand": table.get("hand"),
        "street": street,
        "hero": {
            "position": positions[hero_id],
            "cards": hero_cards,
            "stack_bb": hero_stack,
            "committed_bb": hero_committed,
            "name": names.get(hero_id),
        },
        "pot_bb": pot,
        "to_call_bb": limits["to_call_bb"],
        "board": board,
        "actions": actions,
        "street_actions": [item for item in actions if item["street"] == street],
        "opponents": opponents,
        "active_opponents": [item for item in opponents
                             if not item["folded"] and item.get("status") != "pause_stack_masqué"],
        "inferred_postflop_folded": sorted(inferred_postflop_folded),
        "paused_opponents": [item for item in opponents if item.get("status") == "pause_stack_masqué"],
        "preflop_action_context": preflop_context,
        "limits": limits,
        "buttons": [button for button in (table.get("buttons") or []) + (table.get("psob_buttons") or [])
                    if isinstance(button, dict)],
        "reader_warnings": reader_warnings,
    }


def _history_incomplete(table):
    """Le lecteur voit des actions sur la table qu'il n'a pas pu placer sans supposition."""
    gap = table.get("action_history_incomplete")
    if not isinstance(gap, dict) or not gap.get("missing"):
        return None
    return (f"ATTENTION historique incomplet : {gap['missing']} action(s) vue(s) sur la table "
            "n'ont pas pu être placées sans supposition ; les mises, tapis et pot indiqués font foi.")


def build_spot(table):
    """Valide la table et décrit la décision courante. Lève Abstain si elle est illisible.

    La profondeur de tapis ne fait pas refuser le spot. Un historique lu mais non
    certifié complet n'empêche pas l'appel, tant que chaque montant lu est confirmé.
    """
    try:
        spot = _read_table(table)
    except Abstain as exc:
        if str(exc) != "historique d’actions non confirmé" or not _action_rows_ready(table):
            raise
        spot = _read_table(_promote_read_history(table))
        spot["history_note"] = "Historique non certifié complet : seules les actions lues sont indiquées."
        spot["history_incomplete"] = _history_incomplete(table)
        return spot
    spot["history_note"] = None
    spot["history_incomplete"] = _history_incomplete(table)
    return spot
