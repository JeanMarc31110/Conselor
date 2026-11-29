"""Table synthétique au format déjà décodé par le lecteur Qt."""


def synthetic_table():
    """Table 6-max confirmée, réservée aux tests. Le héros est d'abord UTG."""
    positions = ("UTG", "HJ", "CO", "BTN", "SB", "BB")
    seats, players, bets, pos_map = {}, {}, {}, {}
    for i, position in enumerate(positions):
        seat_id, avatar = str(i + 1), f"avatar-{i}"
        seats[f"seat-{i}"] = {"seat": seat_id, "hero": i == 0, "avatar": avatar}
        players[avatar] = {"name": f"player-{i}", "stack": "100 BB", "folded": False}
        pos_map[seat_id] = position
        amount = "0,5 BB" if position == "SB" else "1 BB" if position == "BB" else "0 BB"
        bets[seat_id] = {"active": amount != "0 BB", "amount_bb": amount}
    return {
        "confidence": {"hand": "confirmed", "hero_cards": "confirmed",
                       "positions": "confirmed", "actions": "confirmed"},
        "action_history_confirmed": True, "hero_folded": False,
        "buttons": [
            {"action_id": "0", "visible": True, "enabled": True},
            {"action_id": "3", "visible": True, "enabled": True},
            {"action_id": "23", "visible": True, "enabled": True},
        ],
        "positions": pos_map, "seats": seats, "players": players,
        "hero_cards": ["AS", "KH"], "boards": {"normal": [], "upper": None, "lower": None},
        "pots": [{"amount": "1,5 BB"}], "seat_bets": bets,
        "action_history": [], "actions": [],
    }
