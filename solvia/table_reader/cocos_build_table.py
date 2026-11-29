"""Build Solvia table dicts from PokerStars Cocos raw views (no Frida here)."""
from __future__ import annotations

import re
from typing import Any

HERO = "Marco130862"
DECK = [r + s for s in "shdc" for r in "23456789TJQKA"]
# Compatibilité des anciens fixtures hors lecture live.
BOARD_TEXTURE_BASE = 266
_NOT_A_PLAYER = re.compile(r"^(temps\b|si[eè]ge\s*vide\b)", re.I)
IDX = {c: i for i, c in enumerate(DECK)}
SEAT_BET_MAX_DIST = 140.0
POT_MIN_DIST = 140.0

def parse_bb(text: str | None) -> float | None:
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return float(text) if text >= 0 else None
    m = re.search(r"([0-9]+(?:[.,][0-9]+)?)\s*BB", str(text).replace("\xa0", " "), re.I)
    if not m:
        return None
    return float(m.group(1).replace(",", "."))


def decode_tid(tid: int, base: int | None) -> str | None:
    if base is None:
        return None
    off = tid - base
    if 0 <= off < 52:
        c = DECK[off]
        return (c[0] + c[1]).upper()  # AS, TD
    return None


def decode_all(tids, base) -> list[str] | None:
    """Toutes les textures, ou None si une seule ne se décode pas."""
    if not tids or base is None:
        return None
    cards = []
    for tid in tids:
        card = decode_tid(tid, base)
        if card is None:
            return None
        cards.append(card)
    return cards


def texture_window(tids, base: int) -> list[int]:
    """Textures du paquet de 52. Les doublons et l'id vide 253 sont écartés."""
    kept = []
    seen = set()
    for tid in tids or []:
        try:
            value = int(tid)
        except (TypeError, ValueError):
            continue
        if value in seen or not (base <= value < base + 52):
            continue
        seen.add(value)
        kept.append(value)
    return kept


def remembered_name(raw, previous=None) -> str:
    """Nom de joueur. « Temps 50 secondes » est le time-bank, pas un siège."""
    text = str(raw or "").strip()
    if _NOT_A_PLAYER.search(text):
        return str(previous or "").strip()
    return text


def decode_board(tids, base) -> tuple[list[str], int | None]:
    """Board. La base 266 est celle de ce client. 274 décode aussi un faux flop."""
    cleaned = texture_window(tids, BOARD_TEXTURE_BASE)
    if len(cleaned) in (3, 4, 5):
        cards = decode_all(cleaned, BOARD_TEXTURE_BASE)
        if cards is not None:
            return cards, BOARD_TEXTURE_BASE
    if not tids or base is None:
        return [], base
    cards = decode_all(list(tids), base)
    if cards is not None and len(cards) in (3, 4, 5):
        return cards, base
    return [], base


def player_stacks(players) -> dict[str, float]:
    """Nom -> tapis en BB. Accepte le dict joueurs ou les libellés déjà lus."""
    out = {}
    if not isinstance(players, dict):
        return out
    for key, val in players.items():
        if isinstance(val, dict):
            name = str(val.get("name") or key)
            amount = parse_bb(val.get("stack"))
        else:
            name, amount = str(key), parse_bb(val if isinstance(val, str) else str(val))
        if name and amount is not None:
            out[name] = amount
    return out


def advance_pot(state, *, stacks, graphic, hero_tids, board_n):
    """Pot suivi par les baisses de tapis.

    Le jeton « Pot » de PokerStars reste parfois en dessous des mises déjà
    retirées des tapis (9,9 BB affichés, 10,5 BB déjà engagés). On part du
    premier pot lu, puis on ajoute chaque baisse de tapis. Un pot affiché
    plus haut remplace le total. Une donne nouvelle (autres cartes, board
    revenu à vide, tapis qui remonte) repart du pot affiché.
    """
    state = dict(state or {})
    def stable_card_key(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return str(value)
    key = tuple(sorted((stable_card_key(t) for t in (hero_tids or [])), key=str))
    prev_key = state.get("key")
    prev_board = state.get("board_n")
    prev_stacks = dict(state.get("stacks") or {})
    fresh = not prev_stacks
    if key and prev_key and key != prev_key:
        fresh = True
    if board_n == 0 and isinstance(prev_board, int) and prev_board >= 3:
        fresh = True
    for name, cur in (stacks or {}).items():
        prev = prev_stacks.get(name)
        if prev is not None and cur > prev + 1.5 and board_n == 0:
            fresh = True
            break
    shown = float(graphic or 0)
    if fresh:
        pot = round(shown, 2)
    else:
        dropped = 0.0
        for name, cur in (stacks or {}).items():
            prev = prev_stacks.get(name)
            if prev is not None and prev - cur > 0.05:
                dropped += prev - cur
        pot = round(float(state.get("pot") or 0) + dropped, 2)
        if shown > pot + 0.05:
            pot = round(shown, 2)
    return {
        "key": key or prev_key,
        "board_n": board_n,
        "stacks": dict(stacks or {}),
        "pot": pot,
    }, pot


def decode_hero(tids, base) -> tuple[list[str], int | None]:
    """Decode legacy/offline texture fixtures only; live Cocos uses resource names."""
    if base is not None and tids and len(list(tids)) >= 2:
        cards = decode_all(list(tids)[:2], base)
        if cards is not None:
            return cards, base
    return [], base


_RANK_RES = re.compile(r"(?:^|/)rank_(10|[2-9]|a|j|q|k)(?:\.png)?$", re.I)
_SUIT_RES = re.compile(r"(?:^|/)suit_(club|diamond|heart|spade)2?(?:_base)?(?:\.png)?$", re.I)
_CARD_RES = re.compile(r"(?:^|/)(10|[2-9tjqka])([shdcobefan])(?:\.png)?$", re.I)
_CARD_CODE = re.compile(r"^(10|[2-9tjqka])([shdc])$", re.I)
_RANK_CANON = {"10": "T", **{x: x.upper() for x in "23456789tjqka"}}
_SUIT_CANON = {"club": "C", "diamond": "D", "heart": "H", "spade": "S"}
_FULL_CARD_SUIT_CANON = {
    "s": "S", "a": "S",
    "h": "H", "n": "H",
    "c": "C", "o": "C", "f": "C",
    "d": "D", "b": "D", "e": "D",
}


def _resource_identity(name: str | None) -> tuple[str, str] | None:
    """Translate the exact resource names used by the PokerStars Cocos sprites."""
    if not name:
        return None
    value = str(name).replace("\\", "/").lower().split("/")[-1]
    full = _CARD_RES.search(value)
    if full:
        rank = _RANK_CANON[full.group(1).lower()]
        suit = _FULL_CARD_SUIT_CANON[full.group(2).lower()]
        return "card", rank + suit
    rank = _RANK_RES.search(value)
    if rank:
        return "rank", _RANK_CANON[rank.group(1).lower()]
    suit = _SUIT_RES.search(value)
    if suit:
        return "suit", _SUIT_CANON[suit.group(1).lower()]
    return None


def is_cocos_card_resource(name: str | None) -> bool:
    return _resource_identity(name) is not None


def decode_cocos_resources(records, expected: int) -> list[str]:
    """Decode visible card sprites by Cocos frame resource names, never texture IDs.

    Full-card resources (for example ``4s.png``) decode directly. Composed cards
    pair rank and suit resources by their nearest Cocos node paths; ambiguous,
    incomplete, or duplicate cards are rejected.
    """
    rows = [r for r in records or [] if isinstance(r, dict) and r.get("shown")]
    full = []
    ranks, suits = [], []
    for i, row in enumerate(rows):
        code = _CARD_CODE.fullmatch(str(row.get("cardCode") or ""))
        if code:
            rank = _RANK_CANON[code.group(1).lower()]
            full.append((i, rank + code.group(2).upper(), tuple(str(part) for part in (row.get("path") or []))))
            continue
        identity = _resource_identity(row.get("resourceName"))
        if not identity:
            continue
        kind, value = identity
        path = tuple(str(part) for part in (row.get("path") or []))
        if kind == "rank":
            ranks.append((i, value, path))
        elif kind == "suit":
            suits.append((i, value, path))
        elif kind == "card":
            full.append((i, value, path))
    if full and (ranks or suits):
        return []
    if full:
        cards = [card for _, card, _ in full]
    else:
        if not ranks or not suits:
            return []
        card_order = {}
        for ri, rank, rp in ranks:
            distances = []
            for si, suit, sp in suits:
                common = 0
                for a, b in zip(rp, sp):
                    if a != b:
                        break
                    common += 1
                distances.append((len(rp) + len(sp) - 2 * common, si, suit))
            nearest_distance = min(row[0] for row in distances)
            nearest_suits = {row[2] for row in distances if row[0] == nearest_distance}
            if len(nearest_suits) != 1:
                return []
            card = rank + next(iter(nearest_suits))
            card_order[card] = min(ri, card_order.get(card, ri))
        cards = [card for card, _ in sorted(card_order.items(), key=lambda row: row[1])]
    if len(cards) != expected or len(set(cards)) != expected:
        return []
    return cards


def decode_cocos_pixel_codes(records, expected: int) -> list[str]:
    """Live PokerStars decoding: accept only card codes verified against GL pixels."""
    cards = []
    for row in records or []:
        if not isinstance(row, dict) or not row.get("shown"):
            continue
        match = _CARD_CODE.fullmatch(str(row.get("cardCode") or ""))
        evidence = row.get("cardPixelMatch")
        if not match or not isinstance(evidence, dict):
            continue
        rank = _RANK_CANON[match.group(1).lower()]
        code = rank + match.group(2).upper()
        if str(evidence.get("best") or "").upper() != code:
            continue
        try:
            mismatch = float(evidence.get("mismatch"))
            alpha_mismatch = float(evidence.get("alpha_mismatch"))
            next_mismatch = float(evidence.get("next_mismatch"))
        except (TypeError, ValueError):
            continue
        if mismatch > 0.03 or alpha_mismatch > 0.01 or next_mismatch - mismatch < 0.04:
            continue
        cards.append(code)
    if len(cards) != expected or len(set(cards)) != expected:
        return []
    return cards


def hero_texture_ids(blocks) -> list:
    """Deux cartes héros. Les sprites masqués par un parent restent lisibles."""
    shown, any_ids = [], []
    for block in blocks or []:
        for seat in block.get("hero") or []:
            for card in seat.get("found") or []:
                tid = card.get("textureId")
                if tid is None:
                    continue
                any_ids.append(tid)
                if card.get("shown"):
                    shown.append(tid)
    if len(shown) >= 2:
        return shown[:2]
    if len(any_ids) == 2:
        return any_ids
    return shown


def occupied_seats(seats, gaps) -> list[dict]:
    """Sièges avec un nom affiché. Un nom vide ou un siège masqué est absent."""
    del gaps
    kept = []
    for seat in seats or []:
        if not isinstance(seat, dict):
            continue
        name = remembered_name(seat.get("name"))
        if not name:
            continue
        if seat.get("shown") is False:
            continue
        kept.append(seat)
    return kept


def classify_bets(seats: list[dict], overlays: list[dict], seat_bet_labels: list[dict] | None = None) -> dict:
    by_seat = {s["seat"]: s for s in seats if s.get("name")}
    seat_map: dict[int, dict] = {}
    pot: list[dict] = []
    for b in overlays or []:
        labels = b.get("labels") or []
        texts = [x.get("text") for x in labels if isinstance(x, dict) and x.get("text") and x.get("shown")]
        if not texts:
            continue
        bp = b.get("pos") or [0, 0]
        best, bd = None, 1e18
        for s in by_seat.values():
            sp = s.get("pos") or [0, 0]
            d = (bp[0] - sp[0]) ** 2 + (bp[1] - sp[1]) ** 2
            if d < bd:
                bd, best = d, s
        dist = bd ** 0.5
        if best is not None and dist <= SEAT_BET_MAX_DIST:
            sn = best["seat"]
            seat_map.setdefault(sn, {"amounts": [], "dists": []})
            for t in texts:
                if t not in seat_map[sn]["amounts"]:
                    seat_map[sn]["amounts"].append(t)
            seat_map[sn]["dists"].append(dist)
        elif dist >= POT_MIN_DIST or best is None:
            pot.append({"amounts": texts, "dist": dist})
    for sb in seat_bet_labels or []:
        if not sb.get("name") or not sb.get("amounts"):
            continue
        sn = sb["seat"]
        seat_map.setdefault(sn, {"amounts": [], "dists": []})
        for a in sb["amounts"]:
            if isinstance(a, dict) and a.get("shown") is False:
                continue
            if isinstance(a, dict) and a.get("shown") is not True:
                continue
            t = a.get("text") if isinstance(a, dict) else a
            if t and t not in seat_map[sn]["amounts"]:
                seat_map[sn]["amounts"].append(t)
    return {"seatBets": seat_map, "pot": pot}


def map_buttons(raw_buttons: list[dict]) -> list[dict]:
    """Map Stars FR/EN labels to PMU-like action_id buttons for hero_to_act."""
    out = []
    for b in raw_buttons or []:
        shown = bool(b.get("shown"))
        enabled = b.get("enabled") if isinstance(b.get("enabled"), bool) else None
        texts = []
        for t in b.get("texts") or []:
            if isinstance(t, dict):
                if t.get("text") and t.get("shown") is not False:
                    texts.append(str(t["text"]))
            elif t:
                texts.append(str(t))
        blob = " ".join(texts)
        action_id = None
        if re.search(r"Passer|Fold", blob, re.I):
            action_id = "0"
        elif re.search(r"Suivre|Call", blob, re.I):
            action_id = "3"
        elif re.search(r"Check", blob, re.I):
            action_id = "3"
        elif re.search(r"Relancer|Raise|Miser|Bet", blob, re.I):
            action_id = "4"
        if action_id is None or not shown or enabled is False:
            continue
        # PokerStars keeps stub Call/1000 placeholders on button_4/5 — ignore them.
        if re.search(r"Call\s*\n?\s*1000", blob, re.I) and not re.search(r"BB", blob, re.I):
            continue
        out.append({
            "action_id": action_id,
            "visible": shown,
            "enabled": enabled,
            "text": blob,
            "button": b.get("button"),
        })
    return out


def _cocos_tree_nodes(raw: dict):
    for tree in raw.get("cocosTree") or []:
        if isinstance(tree, dict) and isinstance(tree.get("nodes"), list):
            yield tree, tree["nodes"]


def _rendered_node(node: dict, by_pointer: dict) -> bool:
    """Require the node and its full captured parent chain to be drawn."""
    current = node
    visited = set()
    while isinstance(current, dict):
        pointer = current.get("pointer")
        if pointer is not None and pointer in visited:
            return False
        if pointer is not None:
            visited.add(pointer)
        if current.get("effectiveVisible") is not True:
            return False
        opacity = current.get("opacity")
        if isinstance(opacity, (int, float)) and opacity <= 0:
            return False
        parent = current.get("parent")
        if parent is None:
            return True
        current = by_pointer.get(parent)
        if current is None:
            return False
    return False


def cocos_visible_action_indicators(raw: dict, board: list | None = None) -> list[dict]:
    """Decode only action text actually rendered under a player's Cocos Action node."""
    street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(
        len(board) if isinstance(board, list) else -1
    )
    decoded = []
    seen = set()
    for _, nodes in _cocos_tree_nodes(raw):
        by_pointer = {
            node.get("pointer"): node for node in nodes
            if isinstance(node, dict) and node.get("pointer") is not None
        }
        for node in nodes:
            if not isinstance(node, dict) or not isinstance(node.get("text"), str):
                continue
            label = " ".join(node["text"].split()).strip()
            if not label or not _rendered_node(node, by_pointer):
                continue
            current = node
            seat = None
            under_action = False
            while isinstance(current, dict):
                name = str(current.get("name") or "")
                match = re.fullmatch(r"Seat\s+(\d+)", name, re.I)
                if match:
                    seat = match.group(1)
                if "CocosPlayerActionIndicatorImpl" in str(current.get("type") or ""):
                    under_action = True
                parent = current.get("parent")
                current = by_pointer.get(parent) if parent is not None else None
            if not under_action or seat is None:
                continue
            if re.search(r"\b(pass|passer|fold)\b", label, re.I):
                action = "FOLD"
            elif re.search(r"\b(check|parole)\b", label, re.I):
                action = "CHECK"
            elif re.search(r"\b(call|suivre)\b", label, re.I):
                action = "CALL"
            elif re.search(r"\b(raise|relancer)\b", label, re.I):
                action = "RAISE"
            elif re.search(r"\b(bet|miser)\b", label, re.I):
                action = "BET"
            else:
                continue
            key = (seat, action, label, street)
            if key in seen:
                continue
            seen.add(key)
            decoded.append({
                "seat": seat,
                "label": label,
                "action": action,
                "street": street,
                "source": "cocos_visible_action_indicator",
            })
    return decoded


def cocos_visible_dealers(raw: dict) -> tuple[list[dict], int | None]:
    """Find dealer markers from the visible Sprite child, not placeholder visibility."""
    candidates = []
    unique_tree = False
    for tree, nodes in _cocos_tree_nodes(raw):
        by_pointer = {
            node.get("pointer"): node for node in nodes
            if isinstance(node, dict) and node.get("pointer") is not None
        }
        children = {}
        for node in nodes:
            if isinstance(node, dict) and node.get("parent") is not None:
                children.setdefault(node["parent"], []).append(node)
        unique_tree = len(raw.get("cocosTree") or []) == 1 and tree.get("complete") is True
        for node in nodes:
            if not isinstance(node, dict) or "CocosDealerButtonPlaceholderImpl" not in str(node.get("type") or ""):
                continue
            sprites = [
                child for child in children.get(node.get("pointer"), [])
                if child.get("type") == ".?AVSprite@cocos2d@@"
                and _rendered_node(child, by_pointer)
            ]
            if not sprites or not _rendered_node(node, by_pointer):
                continue
            current = node
            seat = None
            while isinstance(current, dict):
                match = re.fullmatch(r"Seat\s+(\d+)", str(current.get("name") or ""), re.I)
                if match:
                    seat = int(match.group(1))
                parent = current.get("parent")
                current = by_pointer.get(parent) if parent is not None else None
            if seat is not None and seat not in candidates:
                candidates.append(seat)
    dealers = [
        {"seat": seat, "shown": True, "active": True,
         "source": "cocos_visible_dealer_sprite"}
        for seat in sorted(candidates)
    ]
    dealer_seat = candidates[0] if unique_tree and len(candidates) == 1 else None
    return dealers, dealer_seat


def stars_hero_to_act(table: dict) -> bool:
    if not isinstance(table, dict) or table.get("hero_folded") is not False:
        return False
    buttons = table.get("buttons")
    if not isinstance(buttons, list):
        return False
    active = [
        b for b in buttons
        if isinstance(b, dict) and b.get("visible") is True and b.get("enabled") is True
        and str(b.get("action_id")) in {"0", "3", "4"}
    ]
    if not active:
        return False
    ids = {str(b.get("action_id")) for b in active}
    # Fold+Call/Raise, or Check/Call+Raise/Bet (Stars often keeps Fold as a Call/1000 stub).
    ok = False
    if "0" in ids and (("3" in ids) or ("4" in ids)):
        ok = True
    elif "3" in ids and "4" in ids:
        ok = True
    elif "3" in ids:
        ok = True
    if not ok:
        return False
    # Check painted early while UTG/HJ/... still to open: not hero's turn.
    try:
        from cocos_spot_rebuild import others_still_to_act, parse_action_buttons
        parsed = parse_action_buttons(buttons)
        if parsed.get("can_check") and others_still_to_act(table):
            return False
    except Exception:
        pass
    return True


def position_labels(seat_count: int) -> tuple[str, ...] | None:
    """Canonical clockwise positions for 2–10 dealt-in players."""
    if seat_count == 2:
        return ("BTN/SB", "BB")
    if seat_count == 3:
        return ("BTN", "SB", "BB")
    if seat_count == 4:
        return ("BTN", "SB", "BB", "CO")
    if seat_count == 5:
        return ("BTN", "SB", "BB", "UTG", "CO")
    if not 6 <= seat_count <= 10:
        return None
    early = ("UTG",) + tuple(f"UTG+{index}" for index in range(1, seat_count - 5))
    return ("BTN", "SB", "BB", *early, "HJ", "CO")


def infer_positions(occupied_seats: list[int], seat_bets: dict[int, dict]) -> dict[str, str] | None:
    """Assign BTN/SB/BB/... from the unique visible small blind."""
    if len(occupied_seats) < 2:
        return None
    seats = sorted(occupied_seats)
    small_blinds = []
    for sn, info in seat_bets.items():
        amts = [parse_bb(a) for a in info.get("amounts") or []]
        amts = [a for a in amts if a is not None]
        if not amts:
            continue
        val = max(amts)
        if abs(val - 0.5) < 0.05:
            small_blinds.append(sn)
    if len(small_blinds) != 1:
        # Calls can make the BB amount ambiguous; a unique SB is the anchor.
        return None
    sb = small_blinds[0]
    # BTN = previous occupied before SB in circular order by seat number
    try:
        si = seats.index(sb)
    except ValueError:
        return None
    btn = seats[(si - 1) % len(seats)]
    # clockwise from BTN
    ordered = []
    start = seats.index(btn)
    for i in range(len(seats)):
        ordered.append(seats[(start + i) % len(seats)])
    labels = position_labels(len(ordered))
    if not labels:
        return None
    # For 2-pack BTN/SB is the SB seat
    if len(ordered) == 2:
        bb = seats[(seats.index(sb) + 1) % len(seats)]
        return {str(sb): "BTN/SB", str(bb): "BB"}
    if str(sb) != str(ordered[1]):
        return None
    return {str(seat): labels[i] for i, seat in enumerate(ordered)}


def dealt_in_position_seats(
    occupied_seats: list[int], players: dict, *, require_native: bool = True,
) -> list[int]:
    """Return seats known to have received cards; unknown status is not enough for positions."""
    occupied = [int(seat) for seat in occupied_seats]
    statuses = []
    any_known = False
    for seat in occupied:
        player = (players or {}).get(f"seat-{seat}") or {}
        status = player.get("dealt_in") if isinstance(player, dict) else None
        any_known = any_known or isinstance(status, bool)
        if not isinstance(status, bool):
            if require_native or any_known:
                return []
            continue
        statuses.append((seat, status))
    if not any_known and not require_native:
        return occupied
    if len(statuses) != len(occupied):
        return []
    return [seat for seat, dealt_in in statuses if dealt_in]


def infer_positions_from_hero_small_blind(
    occupied_seats: list[int],
    seat_bets: dict[int, dict],
    hero_seat: str | int | None,
    call_more: float | None,
    *,
    preflop_confirmed: bool,
    all_stacks_visible: bool,
) -> dict[str, str] | None:
    """Recover positions when Hero's posted SB is uniquely visible at decision time.

    This is deliberately narrow: only a confirmed preflop state, a visible stack
    for every occupied seat, Hero's unique 0.5 BB contribution, and an exact
    0.5 BB call are enough to anchor SB. The next occupied seat in the same
    circular order used by ``infer_positions`` must show the 1 BB big blind.
    """
    if not preflop_confirmed or not all_stacks_visible or hero_seat is None:
        return None
    if call_more is None or abs(call_more - 0.5) >= 0.05:
        return None
    try:
        hero = int(hero_seat)
        seats = sorted({int(seat) for seat in occupied_seats})
    except (TypeError, ValueError):
        return None
    if len(seats) < 2 or len(seats) > 10 or hero not in seats:
        return None

    contributions = {}
    for seat in seats:
        info = seat_bets.get(seat, seat_bets.get(str(seat), {})) or {}
        amount = info.get("amount_bb")
        if amount is None:
            amounts = [parse_bb(value) for value in (info.get("amounts") or [])]
            amounts = [value for value in amounts if value is not None]
            amount = max(amounts) if amounts else 0.0
        try:
            contributions[seat] = float(amount or 0.0)
        except (TypeError, ValueError):
            return None

    if abs(contributions[hero] - 0.5) >= 0.05:
        return None
    if sum(abs(amount - 0.5) < 0.05 for amount in contributions.values()) != 1:
        return None

    hero_index = seats.index(hero)
    sb = hero
    bb = seats[(hero_index + 1) % len(seats)]
    if abs(contributions[bb] - 1.0) >= 0.05:
        return None

    labels = position_labels(len(seats))
    if labels is None:
        return None
    if len(seats) == 2:
        return {str(sb): "BTN/SB", str(bb): "BB"}

    ordered = [seats[(hero_index - 1) % len(seats)], sb, bb]
    ordered.extend(seats[(hero_index + offset) % len(seats)] for offset in range(2, len(seats) - 1))
    if len(ordered) != len(labels) or len(set(ordered)) != len(seats):
        return None
    return {str(seat): labels[index] for index, seat in enumerate(ordered)}


def build_table_from_raw(
    raw: dict,
    *,
    hand_id: str | None,
    hero_base: int | None,
    board_base: int | None,
    table_name: str,
    hwnd: str | None = None,
) -> dict[str, Any]:
    """Convert one Cocos view (+ resolved hand id / bases) into a Solvia table dict."""
    sig = raw.get("signals") or {}
    gaps = raw.get("gaps") or {}
    seats_raw = occupied_seats(sig.get("seats") or [], gaps)
    hero_tids = hero_texture_ids(raw.get("cards") or [])
    board_tids = []
    board_visible_candidates = 0
    for block in raw.get("cards") or []:
        for s in block.get("board") or []:
            found = list(s.get("found") or [])
            board_visible_candidates += sum(1 for card in found if card.get("shown"))
            shown = [c["textureId"] for c in found if c.get("shown") and c.get("textureId") is not None]
            any_ids = [c["textureId"] for c in found if c.get("textureId") is not None]
            chosen = shown if len(shown) >= 3 else any_ids
            if len(any_ids) in (3, 4, 5) and len(any_ids) > len(chosen):
                chosen = any_ids
            board_tids.extend(chosen)

    decoded = raw.get("decoded_cards") if isinstance(raw.get("decoded_cards"), dict) else None
    if decoded is not None:
        hero_cards = list(decoded.get("hero") or [])
        hero_tids = list(hero_cards)
        hero_base = None
        board_cards = list(decoded.get("board") or [])
        board_tids = list(board_cards)
        board_base = None
    else:
        hero_cards, hero_base = decode_hero(hero_tids, hero_base)
        board_cards, board_base = decode_board(board_tids, board_base)
    if len(hero_cards) != 2:
        hero_cards = []
    if len(board_cards) not in (3, 4, 5):
        board_cards = []

    visible_action_indicators = cocos_visible_action_indicators(raw, board_cards)
    visible_folded_seats = {
        int(row["seat"]) for row in visible_action_indicators
        if row.get("action") == "FOLD" and str(row.get("seat", "")).isdigit()
    }
    dealers, dealer_seat = cocos_visible_dealers(raw)

    bets = classify_bets(seats_raw, sig.get("bets") or [], gaps.get("seatBets"))
    buttons = map_buttons(sig.get("buttons") or [])
    shown_action = any(b.get("visible") and str(b.get("action_id")) in {"0", "3", "4"} for b in buttons)

    players = {}
    seats = {}
    native_dealt_in = {}
    native_folded = {}
    native_folded_street = {}
    native_slots = raw.get("native_player_slots")
    if isinstance(native_slots, list) and len(native_slots) == 6:
        native_seat_order = (5, 7, 9, 10, 2, 4)
        if all(
            isinstance(slot, dict) and slot.get("index") == index
            for index, slot in enumerate(native_slots)
        ):
            named_cocos_seats = {
                int(s["seat"]) for s in seats_raw
                if str(s.get("name") or "").strip()
            }
            vacant_name_conflict = any(
                slot.get("state_code") == "Ne" and seat_id in named_cocos_seats
                for seat_id, slot in zip(native_seat_order, native_slots)
            )
            if not vacant_name_conflict:
                for seat_id, slot in zip(native_seat_order, native_slots):
                    state_code = slot.get("state_code")
                    if state_code in {"No", "Nu", "Lo", "Lu", "Ln"}:
                        native_dealt_in[seat_id] = True
                    elif state_code in {"Nn", "Ne"}:
                        native_dealt_in[seat_id] = False
                    if isinstance(slot.get("folded"), bool):
                        native_folded[seat_id] = slot["folded"]
                        native_folded_street[seat_id] = slot.get("folded_street")
    for s in seats_raw:
        sn = s["seat"]
        avatar = f"seat-{sn}"
        stack_txt = None
        for ch in s.get("chips") or []:
            # chips may be nested; probes often only give summary
            pass
        # prefer explicit stack field if present
        stack_txt = s.get("stack") or s.get("chips_text")
        if not stack_txt and isinstance(s.get("chips"), list) and s["chips"]:
            # leave unknown
            stack_txt = s.get("stack")
        players[avatar] = {
            "name": s["name"],
            # Missing Cocos text/state is unknown, not a zero stack or false state.
            "stack": stack_txt,
            "folded": (
                True if sn in visible_folded_seats
                else native_folded[sn] if sn in native_folded
                else s.get("folded") if isinstance(s.get("folded"), bool) else None
            ),
            "folded_source": (
                "cocos_visible_action_indicator" if sn in visible_folded_seats
                else "pokerstars_native_view_players" if sn in native_folded
                else "cocos_scene" if isinstance(s.get("folded"), bool) else None
            ),
            "folded_street": native_folded_street.get(sn),
            "sit_out": s.get("sit_out") if isinstance(s.get("sit_out"), bool) else None,
            "cards": None,
            "cards_confidence": "unknown",
            "dealt_in": native_dealt_in.get(sn),
            "dealt_in_source": (
                "pokerstars_native_view_players" if sn in native_dealt_in else None
            ),
            "object": avatar,
            "avatar": avatar,
        }
        seats[avatar] = {
            "seat": sn,
            "hero": s["name"] == HERO,
            "avatar": avatar,
            "object": avatar,
            "pos": s.get("pos"),
        }

    seat_bets = {}
    for sn, info in bets["seatBets"].items():
        amt = None
        for a in info.get("amounts") or []:
            v = parse_bb(a)
            if v is not None:
                amt = v if amt is None else max(amt, v)
        seat_bets[str(sn)] = {
            "active": amt is not None and amt > 0,
            "amount": f"{amt} BB" if amt is not None else "0 BB",
            "amount_bb": amt or 0.0,
        }
    # every occupied seat needs a bet entry
    for s in seats_raw:
        sid = str(s["seat"])
        if sid not in seat_bets:
            seat_bets[sid] = {"active": False, "amount": "0 BB", "amount_bb": 0.0}

    labeled_pot = None
    for text in gaps.get("potTexts") or []:
        if isinstance(text, dict) and text.get("shown") is False:
            continue
        raw_text = text.get("text") if isinstance(text, dict) else text
        labeled = parse_bb(raw_text if isinstance(raw_text, str) else None)
        if labeled is not None:
            labeled_pot = labeled
            break
    pot_amt = 0.0
    if labeled_pot is None:
        for p in bets["pot"]:
            for a in p.get("amounts") or []:
                v = parse_bb(a)
                if v is not None:
                    pot_amt = max(pot_amt, v)
        if pot_amt <= 0:
            pot_amt = sum(v.get("amount_bb") or 0 for v in seat_bets.values())
    else:
        pot_amt = labeled_pot

    # Facing bet from live action buttons (authoritative while hero to act).
    hero_seat = None
    for s in seats_raw:
        if s.get("name") == HERO:
            hero_seat = str(s["seat"])
            break
    call_more = None
    raise_to = None
    for b in buttons:
        if not b.get("visible"):
            continue
        blob = str(b.get("text") or "")
        if re.search(r"Call\s*\n?\s*1000", blob, re.I):
            continue
        if re.search(r"Suivre|Call", blob, re.I):
            v = parse_bb(blob)
            if v is not None:
                call_more = v
        if re.search(r"Relancer|Raise|Miser|Bet", blob, re.I):
            v = parse_bb(blob)
            if v is not None:
                raise_to = v
    occupied = [s["seat"] for s in seats_raw]
    position_seats = dealt_in_position_seats(
        occupied, players, require_native=bool(raw.get("positions_require_dealt_in"))
    )
    seat_bets_for_pos = {}
    for sid, info in seat_bets.items():
        try:
            seat_bets_for_pos[int(sid)] = {"amounts": [info.get("amount")], "dists": []}
        except Exception:
            pass
    positions = (
        infer_positions(position_seats, seat_bets_for_pos)
        or infer_positions(position_seats, bets["seatBets"])
    ) if len(position_seats) >= 2 else None
    positions_source = (
        "inferred_from_native_dealt_in_and_visible_small_blind"
        if positions and raw.get("positions_require_dealt_in")
        else "inferred_from_seat_order_and_blinds" if positions else None
    )
    if not positions:
        decoded_board_confirmed_preflop = (
            decoded is not None
            and decoded.get("board_confirmed") is True
            and not board_cards
            and len(hero_cards) == 2
        )
        all_stacks_visible = all(parse_bb(seat.get("stack") or seat.get("chips_text")) is not None for seat in seats_raw)
        positions = infer_positions_from_hero_small_blind(
            position_seats,
            seat_bets_for_pos,
            hero_seat,
            call_more,
            preflop_confirmed=decoded_board_confirmed_preflop,
            all_stacks_visible=all_stacks_visible,
        )
        if positions:
            positions_source = (
                "inferred_from_native_dealt_in_and_hero_small_blind"
                if raw.get("positions_require_dealt_in")
                else "inferred_from_hero_small_blind_and_seat_order"
            )

    # Reconstruct preflop actions: blinds + any seat putting in more than the BB blind.
    action_history = []
    actions = []
    if positions:
        inv = {v: k for k, v in positions.items()}
        for label, default in (("SB", 0.5), ("BTN/SB", 0.5), ("BB", 1.0)):
            seat = inv.get(label)
            if not seat:
                continue
            bb = seat_bets.get(str(seat), {}).get("amount_bb") or default
            action_history.append({
                "street": "preflop",
                "seat": str(seat),
                "action": "RAISE",
                "total_bb": bb,
                "confidence": {"action": "inferred", "amount": "confirmed"},
            })
        for sid, info in seat_bets.items():
            bb = float(info.get("amount_bb") or 0.0)
            if bb <= 1.0 + 1e-9:
                continue
            # Skip if already listed as blind row with same total
            if any(e["seat"] == str(sid) and abs(float(e["total_bb"]) - bb) < 1e-6 for e in action_history):
                continue
            action_history.append({
                "street": "preflop",
                "seat": str(sid),
                "action": "RAISE",
                "total_bb": bb,
                "confidence": {"action": "inferred", "amount": "confirmed"},
            })
        seen = set()
        uniq = []
        for e in action_history:
            key = (e["seat"], float(e["total_bb"]))
            if key in seen:
                continue
            seen.add(key)
            uniq.append(e)
        action_history = uniq

    board_normal: list | None
    if board_cards:
        board_normal = board_cards
    elif len(hero_cards) == 2:
        board_normal = []  # preflop
    else:
        board_normal = None

    hand_is_synthetic = isinstance(hand_id, str) and hand_id.startswith("ps-")
    conf_hand = "confirmed" if hand_id and not hand_is_synthetic else "unknown"
    conf_hero = "confirmed" if len(hero_cards) == 2 and (decoded is not None or hero_base is not None) else "unknown"
    conf_board = "confirmed" if decoded is None or decoded.get("board_confirmed") else "unknown"
    conf_pos = "inferred" if positions else "unknown"
    conf_actions = "inferred" if action_history else "unknown"
    session_id = None
    for item in gaps.get("sessionID") or []:
        if isinstance(item, dict):
            if item.get("shown") is False:
                continue
            value = item.get("text")
        else:
            value = item
        if isinstance(value, str) and value.strip():
            session_id = value.strip()
            break

    table = {
        "table": table_name,
        "table_id": str(hwnd or table_name),
        "hand": hand_id,
        "sessionID": session_id,
        "timestamp": raw.get("timestamp") or 0,
        "root": str(hwnd or table_name),
        "source": "pokerstars_cocos",
        "players": players,
        "seats": seats,
        "pots": [{"amount": f"{pot_amt} BB", "complete_amount": f"{pot_amt} BB"}],
        # Keep the visible Cocos pot separate from the later bet/button rebuild.
        "display_pot": pot_amt,
        "buttons": buttons,
        "psob_buttons": [],
        "actions": actions,
        "action_history": action_history,
        "action_history_confirmed": False,
        "action_history_source": "inferred_from_visible_bet_totals" if action_history else None,
        "chips": [],
        "hero_cards": hero_cards if len(hero_cards) == 2 else None,
        "seat_bets": seat_bets,
        "dealers": dealers,
        "dealer_seat": dealer_seat,
        "visible_action_indicators": visible_action_indicators,
        "seat_card_views": {},
        "boards": {"normal": board_normal, "upper": None, "lower": None},
        "positions": positions or {},
        "positions_source": positions_source,
        "positions_require_dealt_in": bool(raw.get("positions_require_dealt_in")),
        "hero_folded": (
            native_folded.get(5) if 5 in native_folded
            else False if shown_action or hero_cards else None
        ),
        "validation": "partial",
        "confidence": {
            "hand": conf_hand,
            "hero_cards": conf_hero,
            "board": conf_board,
            "positions": conf_pos,
            "actions": conf_actions,
        },
        "hero_tids": hero_tids,
        "board_tids": board_tids,
        "board_visible_candidates": board_visible_candidates,
    }
    # Reconstruct street from action bar (authoritative) + chip amounts.
    from cocos_spot_rebuild import rebuild_table_street
    return rebuild_table_street(table)

