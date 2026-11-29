"""Offline evidence decoding, NOT a current-hand state reconstructor.

The 52 original 4c_4 PNGs extracted at 20260923-174708 were individually
visually checked. No other theme is covered. The absence of a card/board
event never establishes an empty board, a fold, or the end of a hand.
"""
from __future__ import annotations

import re


VERIFIED_ASSETS = {
    f"qrc:/Images/4c_4_{suit}{rank}": f"{rank.upper()}{suit.upper()}"
    for suit in "cdhs"
    for rank in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "j", "q", "k", "a")
}


def classify_observation(event):
    """Classify one copied visual observation without joining separate events.

    A confirmed asset identity is not confirmation of its hand membership.
    Model-role notifications alone have no table/seat ownership.
    """
    result = {"accepted": False, "reason": "missing visual ownership",
              "hand_id": None, "confidence": {"current_hand": "unknown"}}
    if not isinstance(event, dict) or event.get("type") != "visible_asset":
        return result
    chain = event.get("chain")
    title = event.get("title")
    if not isinstance(title, str) or not isinstance(chain, list) or not chain:
        return result
    identity = re.match(r"^.+?\s+(\d+)\s*\|", title)
    if not identity or any(not isinstance(node, dict) for node in chain):
        return result
    result["table_id"] = identity.group(1)
    if any(node.get("visible") != "true" for node in chain):
        result["reason"] = "hidden or unknown visibility"
        return result
    names = [node.get("name", "") for node in chain]
    seats = [node["seat"] for node in chain if isinstance(node.get("seat"), dict)]
    if any(seat.get("replayer") != "false" for seat in seats):
        result["reason"] = "replayer or unknown replay status"
        return result
    label = event.get("label", "")
    hand = re.fullmatch(r"ID:\s*(\d+)", label) if isinstance(label, str) else None
    if hand and "tableHeaderButtonsAreaLoader" in names:
        result.update(accepted=True, kind="hand_label", observed_hand_id=hand.group(1),
                      reason="header text observed; no card joined")
        return result
    asset = event.get("asset")
    card = VERIFIED_ASSETS.get(asset) if isinstance(asset, str) else None
    if card is None:
        result["reason"] = "unverified asset"
        return result
    result.update(card=card, asset=asset)
    result["confidence"]["asset_identity"] = "confirmed"
    if any(isinstance(name, str) and name.startswith("rabbitHunt") for name in names):
        result["reason"] = "rabbit hunt is not the live board"
        return result
    owners = {(seat.get("seat"), seat.get("hero")) for seat in seats}
    if seats:
        if len(owners) != 1:
            result["reason"] = "conflicting seat ownership"
            return result
        seat, hero = next(iter(owners))
        if not isinstance(seat, str) or not seat.isdecimal() or hero != "true":
            result["reason"] = "not a proven hero card"
            return result
        result.update(accepted=True, kind="hero_card_observation", seat=seat,
                      reason="visible hero asset; current hand remains unproven")
        return result
    boards = [re.fullmatch(r"commonCard(UpperBoard|LowerBoard)?([0-4])", name)
              for name in names if isinstance(name, str)]
    boards = [match for match in boards if match]
    if len(boards) == 1 and "commonCardsArea" in names:
        board = boards[0]
        result.update(accepted=True, kind="board_card_observation",
                      board={None: "normal", "UpperBoard": "upper", "LowerBoard": "lower"}[board.group(1)],
                      index=int(board.group(2)),
                      reason="QML delegate observed; current hand remains unproven")
    return result
