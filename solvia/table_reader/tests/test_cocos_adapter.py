"""PokerStars Cocos adapter: build_table + hero_to_act + build_spot without Frida."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TR = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(TR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from cocos_build_table import (  # noqa: E402
    IDX,
    build_table_from_raw,
    decode_tid,
    infer_positions,
    infer_positions_from_hero_small_blind,
    position_labels,
    stars_hero_to_act,
)
from cocos_spot_rebuild import spot_ready_for_stars_advice  # noqa: E402
from spot import Abstain, build_spot, hero_to_act  # noqa: E402


def _raw_preflop_hero_to_act():
    return {
        "viewName": "Erinome - Marco130862",
        "hwnd": "0xSTAR1",
        "timestamp": 1_700_000_000_000,
        "table_token": "Erinome",
        "signals": {
            "seats": [
                {"seat": 1, "name": "VillainA", "pos": [100, 100], "stack": "40 BB", "folded": False},
                {"seat": 2, "name": "VillainB", "pos": [200, 100], "stack": "39.5 BB", "folded": False},
                {"seat": 3, "name": "Marco130862", "pos": [300, 100], "stack": "39 BB", "folded": False},
            ],
            "bets": [
                {"shown": True, "pos": [100, 120], "labels": [{"shown": True, "text": "1 BB"}]},
                {"shown": True, "pos": [200, 120], "labels": [{"shown": True, "text": "1 BB"}]},
                {"shown": True, "pos": [300, 120], "labels": [{"shown": True, "text": "1 BB"}]},
            ],
            "buttons": [
                {"shown": True, "enabled": True, "button": 1, "texts": [{"shown": True, "text": "Passer"}]},
                {"shown": True, "enabled": True, "button": 2, "texts": [{"shown": True, "text": "Check"}]},
                {"shown": True, "enabled": True, "button": 3, "texts": [{"shown": True, "text": "Bet 2 BB"}]},
            ],
        },
        "gaps": {
            "seatBets": [
                {"seat": 1, "name": "VillainA", "stack": "40 BB", "amounts": [{"text": "1 BB"}]},
                {"seat": 2, "name": "VillainB", "stack": "39.5 BB", "amounts": [{"text": "1 BB"}]},
                {"seat": 3, "name": "Marco130862", "stack": "39 BB", "amounts": [{"text": "1 BB"}]},
            ]
        },
        "cards": [
            {
                "hero": [{"found": [
                    {"shown": True, "textureId": 319 + IDX["As"]},
                    {"shown": True, "textureId": 319 + IDX["Kd"]},
                ]}],
                "board": [],
            }
        ],
    }


def test_deck_offsets_as_kd():
    assert decode_tid(326 + IDX["As"], 326) == "AS"
    assert decode_tid(326 + IDX["Kd"], 326) == "KD"


def test_build_table_and_hero_to_act_stars():
    raw = _raw_preflop_hero_to_act()
    table = build_table_from_raw(
        raw,
        hand_id="262623999001",
        hero_base=319,
        board_base=274,
        table_name="Erinome",
        hwnd="0xSTAR1",
    )
    assert table["source"] == "pokerstars_cocos"
    assert table["hand"] == "262623999001"
    assert table["hero_cards"] == ["AS", "KD"]
    assert table["boards"]["normal"] == []
    assert stars_hero_to_act(table) is True
    assert hero_to_act(table) is True
    assert table["confidence"]["positions"] == "inferred"
    assert table["confidence"]["actions"] == "inferred"
    assert table["action_history_confirmed"] is False
    assert table["action_history_source"] == "inferred_from_visible_bet_totals"
    assert spot_ready_for_stars_advice(table)


def test_cocos_tree_decodes_only_rendered_action_indicators_and_dealer_sprite():
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"].append(
        {"seat": 4, "name": "VillainD", "pos": [400, 100], "stack": "40 BB"}
    )
    raw["signals"]["seats"].append(
        {"seat": 7, "name": "VillainE", "pos": [500, 100], "stack": "40 BB"}
    )
    raw["native_player_slots"] = [
        {"index": 0, "state_code": "No", "folded": False},
        {"index": 1, "state_code": "No", "folded": False},
        {"index": 2, "state_code": "No", "folded": False},
        {"index": 3, "state_code": "No", "folded": False},
        {"index": 4, "state_code": "No", "folded": False},
        {"index": 5, "state_code": "No", "folded": False},
    ]
    raw["cocosTree"] = [{
        "complete": True,
        "nodes": [
            {"pointer": "table", "name": "TableLayout", "type": ".?AVTable@@",
             "effectiveVisible": True, "opacity": 255, "parent": None},
            {"pointer": "seat4", "name": "Seat 4", "type": ".?AVCocosSeatNodeImpl@@",
             "effectiveVisible": True, "opacity": 255, "parent": "table"},
            {"pointer": "action4", "name": "Action", "type": ".?AVCocosPlayerActionIndicatorImpl@@",
             "effectiveVisible": True, "opacity": 255, "parent": "seat4"},
            {"pointer": "fold4", "name": "Text", "type": ".?AVCocosText@@", "text": "Passer",
             "effectiveVisible": True, "opacity": 255, "parent": "action4"},
            {"pointer": "seat7", "name": "Seat 7", "type": ".?AVCocosSeatNodeImpl@@",
             "effectiveVisible": True, "opacity": 255, "parent": "table"},
            {"pointer": "action7", "name": "Action", "type": ".?AVCocosPlayerActionIndicatorImpl@@",
             "effectiveVisible": True, "opacity": 255, "parent": "seat7"},
            {"pointer": "stale7", "name": "Text", "type": ".?AVCocosText@@", "text": "Passer",
             "effectiveVisible": False, "opacity": 255, "parent": "action7"},
            {"pointer": "dealer4", "name": "DealerButton",
             "type": ".?AV?$CocosDealerButtonPlaceholderImpl@VSprite@cocos2d@@@@",
             "effectiveVisible": True, "opacity": 255, "parent": "seat4"},
            {"pointer": "sprite4", "name": "", "type": ".?AVSprite@cocos2d@@",
             "effectiveVisible": True, "opacity": 255, "parent": "dealer4"},
            {"pointer": "dealer7", "name": "DealerButton",
             "type": ".?AV?$CocosDealerButtonPlaceholderImpl@VSprite@cocos2d@@@@",
             "effectiveVisible": True, "opacity": 255, "parent": "seat7"},
        ],
    }]

    table = build_table_from_raw(
        raw, hand_id="ps-visible-signals", hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )

    assert table["visible_action_indicators"] == [{
        "seat": "4", "label": "Passer", "action": "FOLD", "street": "preflop",
        "source": "cocos_visible_action_indicator",
    }]
    assert table["players"]["seat-4"]["folded"] is True
    assert table["players"]["seat-4"]["folded_source"] == "cocos_visible_action_indicator"
    assert table["players"]["seat-7"]["folded"] is False
    assert table["players"]["seat-7"]["folded_source"] == "pokerstars_native_view_players"
    assert table["dealer_seat"] == 4
    assert table["dealers"] == [{
        "seat": 4, "shown": True, "active": True,
        "source": "cocos_visible_dealer_sprite",
    }]


def test_visible_cocos_table_buttons_override_false_widget_flags(monkeypatch):
    import cocos_scene_reader
    from cocos_scene_reader import CocosSceneReader

    raw = _raw_preflop_hero_to_act()
    raw["table"] = [{"buttons": [
        {"button": 1, "visible": True, "effectiveVisible": True},
        {"button": 2, "visible": True, "effectiveVisible": False},
        {"button": 3, "visible": True, "effectiveVisible": True},
    ]}]
    raw["signals"]["buttons"] = [
        {"button": 1, "shown": False, "enabled": False, "btnVis": False,
         "texts": [{"shown": True, "text": "Passer"}]},
        {"button": 2, "shown": True, "enabled": True, "btnVis": True,
         "texts": [{"shown": True, "text": "Relancer à 3 BB"}]},
        {"button": 3, "shown": False, "enabled": False, "btnVis": False,
         "texts": [{"shown": True, "text": "Suivre 2 BB"}]},
    ]
    monkeypatch.setattr(
        cocos_scene_reader, "live_client_action_buttons",
        lambda *_args: (_ for _ in ()).throw(AssertionError("native log must not be consulted")),
    )

    table = CocosSceneReader().decode_view(raw)

    assert table["action_buttons_source"] == "cocos_visible_table_nodes"
    assert [button["action_id"] for button in table["buttons"]] == ["0", "3"]
    assert all(button["visible"] is True and button["enabled"] is True for button in table["buttons"])
    assert table["cocos_raw"]["signals"]["buttons"][0]["enabled"] is False

    hidden = _raw_preflop_hero_to_act()
    hidden["table"] = [{"buttons": [
        {"button": 1, "visible": True, "effectiveVisible": False},
        {"button": 2, "visible": True, "effectiveVisible": False},
        {"button": 3, "visible": True, "effectiveVisible": False},
    ]}]
    for button in hidden["signals"]["buttons"]:
        button.update({"shown": True, "enabled": True, "btnVis": True, "ctrlVis": True})
    hidden_table = CocosSceneReader().decode_view(hidden)
    assert hidden_table["buttons"] == []
    assert hidden_table.get("action_buttons_source") is None


def test_native_view_player_status_maps_dealt_in_to_six_max_cocos_seats():
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"] = [
        {"seat": seat, "name": name, "pos": [seat * 10, 0], "stack": "40 BB"}
        for seat, name in ((5, "Marco130862"), (7, "VillainA"), (9, "VillainB"),
                           (10, "VillainC"), (2, "VillainD"), (4, "VillainE"))
    ]
    raw["gaps"]["seatBets"] = []
    raw["native_player_slots"] = [
        {"index": 0, "state_code": "Lo"},
        {"index": 1, "state_code": "Nn"},
        {"index": 2, "state_code": "No"},
        {"index": 3, "state_code": "Nu"},
        {"index": 4, "state_code": "No"},
        {"index": 5, "state_code": "Nn"},
    ]

    table = build_table_from_raw(
        raw, hand_id="262623999001", hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )

    assert [table["players"][f"seat-{seat}"]["dealt_in"] for seat in (5, 7, 9, 10, 2, 4)] == [
        True, False, True, True, True, False,
    ]
    assert table["players"]["seat-7"]["dealt_in_source"] == "pokerstars_native_view_players"
    assert table["players"]["seat-7"]["sit_out"] is None


def test_native_current_fold_overrides_cocos_snapshot_and_keeps_initial_dealt_roster():
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"] = [
        {"seat": seat, "name": name, "pos": [seat * 10, 0], "stack": "40 BB"}
        for seat, name in ((5, "Marco130862"), (7, "VillainA"), (9, "VillainB"),
                           (10, "VillainC"), (2, "VillainD"), (4, "VillainE"))
    ]
    raw["native_player_slots"] = [
        {"index": 0, "state_code": "Lo", "folded": False},
        {"index": 1, "state_code": "Nn", "folded": None},
        {"index": 2, "state_code": "No", "folded": True},
        {"index": 3, "state_code": "No", "folded": None},
        {"index": 4, "state_code": "No", "folded": False},
        {"index": 5, "state_code": "No", "folded": None},
    ]

    table = build_table_from_raw(
        raw, hand_id="262623999001", hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )

    assert table["players"]["seat-9"]["dealt_in"] is True
    assert table["players"]["seat-9"]["folded"] is True
    assert table["players"]["seat-9"]["folded_source"] == "pokerstars_native_view_players"
    assert table["players"]["seat-9"]["folded_street"] is None


def test_native_dealt_in_and_unique_small_blind_set_five_player_positions():
    raw = _raw_preflop_hero_to_act()
    names = {2: "Xavicn80", 4: "JanzOne", 5: "Marco130862", 7: "SittingOut",
             9: "AAloha88", 10: "jjjjose126"}
    raw["signals"]["seats"] = [
        {"seat": seat, "name": name, "pos": [seat * 10, 0], "stack": "100 BB"}
        for seat, name in names.items()
    ]
    raw["gaps"]["seatBets"] = [
        {"seat": seat, "name": names[seat], "amounts": [{"text": amount}]}
        for seat, amount in ((4, "0,5 BB"), (5, "1 BB"), (9, "3 BB"))
    ]
    raw["signals"]["bets"] = []
    raw["native_player_slots"] = [
        {"index": 0, "state_code": "Lo"},
        {"index": 1, "state_code": "Nn"},
        {"index": 2, "state_code": "No"},
        {"index": 3, "state_code": "No"},
        {"index": 4, "state_code": "No"},
        {"index": 5, "state_code": "No"},
    ]
    raw["positions_require_dealt_in"] = True

    table = build_table_from_raw(
        raw, hand_id="262842294701", hero_base=319, board_base=274,
        table_name="Feronia IX", hwnd="0xSTAR1",
    )

    assert table["positions"] == {
        "2": "BTN", "4": "SB", "5": "BB", "9": "UTG", "10": "CO",
    }
    assert table["positions_source"] == "inferred_from_native_dealt_in_and_visible_small_blind"
    assert table["players"]["seat-7"]["dealt_in"] is False


def test_live_position_inference_abstains_when_native_dealt_in_is_unknown():
    raw = _raw_preflop_hero_to_act()
    raw["positions_require_dealt_in"] = True

    table = build_table_from_raw(
        raw, hand_id="ps-unresolved", hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )

    assert table["positions"] == {}
    assert table["confidence"]["positions"] == "unknown"


def test_positions_cache_is_not_reused_for_a_different_hand():
    from cocos_scene_reader import CocosSceneReader

    reader = CocosSceneReader()
    reader._pos_cache["Erinome"] = {"1": "BTN", "2": "SB", "3": "BB"}
    reader._pos_hand["Erinome"] = "ps-Erinome-1"
    table = {
        "source": "pokerstars_cocos", "table": "Erinome", "hand": "ps-Erinome-2",
        "positions": {}, "seats": {f"seat-{n}": {"seat": n} for n in (1, 2, 3)},
        "players": {}, "seat_bets": {}, "buttons": [], "pots": [], "confidence": {},
    }

    result = reader._apply_position_cache(table)

    assert result["positions"] == {}
    assert result["confidence"].get("positions") is None


def test_native_empty_slot_conflicting_with_cocos_name_is_not_mapped():
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"] = [
        {"seat": seat, "name": name, "pos": [seat * 10, 0], "stack": "40 BB"}
        for seat, name in ((5, "Marco130862"), (7, "VillainA"), (9, "VillainB"),
                           (10, "VillainC"), (2, "VillainD"), (4, "StaleName"))
    ]
    raw["gaps"]["seatBets"] = []
    raw["positions_require_dealt_in"] = True
    raw["native_player_slots"] = [
        {"index": 0, "state_code": "Lo"},
        {"index": 1, "state_code": "Nn"},
        {"index": 2, "state_code": "No"},
        {"index": 3, "state_code": "No"},
        {"index": 4, "state_code": "No"},
        {"index": 5, "state_code": "Ne"},
    ]

    table = build_table_from_raw(
        raw, hand_id="262623999001", hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )

    assert all(player["dealt_in"] is None for player in table["players"].values())
    assert table["positions"] == {}
    assert table["confidence"]["positions"] == "unknown"


def test_scene_reader_attaches_native_dealt_in_only_to_resolved_hand(monkeypatch):
    import cocos_scene_reader
    from cocos_scene_reader import CocosSceneReader

    raw = _raw_preflop_hero_to_act()
    seat_data = [
        (5, "Marco130862"), (7, "VillainA"), (9, "VillainB"),
        (10, "VillainC"), (2, "VillainD"), (4, "VillainE"),
    ]
    raw["signals"]["seats"] = [
        {"seat": seat, "name": name, "pos": [seat * 10, 0], "stack": "40 BB"}
        for seat, name in seat_data
    ]
    raw["signals"]["bets"] = []
    for button in raw["signals"]["buttons"]:
        button.update(btnVis=True, ctrlVis=True, opacity=255)
    raw["gaps"]["seatBets"] = [
        {
            "seat": seat, "name": name, "stack": "40 BB",
            "amounts": ([{"text": "0.5 BB", "shown": True}] if seat == 10 else
                        [{"text": "1 BB", "shown": True}] if seat == 2 else []),
        }
        for seat, name in seat_data
    ]
    monkeypatch.setattr(
        cocos_scene_reader, "live_client_hand_id",
        lambda *args, **kwargs: ("262836151921", "6538878641"),
    )
    slots = [
        {"index": 0, "state_code": "Lo", "dealt_in": True},
        {"index": 1, "state_code": "Nn", "dealt_in": False},
        {"index": 2, "state_code": "No", "dealt_in": True},
        {"index": 3, "state_code": "No", "dealt_in": True},
        {"index": 4, "state_code": "No", "dealt_in": True},
        {"index": 5, "state_code": "Nn", "dealt_in": False},
    ]
    calls = []

    def player_slots(table_id, hand_id, *, snapshot_time_ms=None, hero_decision=False):
        calls.append((table_id, hand_id, snapshot_time_ms, hero_decision))
        return slots

    monkeypatch.setattr(cocos_scene_reader, "live_client_player_slots", player_slots)

    decoded = CocosSceneReader().decode_view(raw)

    assert calls == [("6538878641", "262836151921", raw["timestamp"], True)]
    assert decoded["players"]["seat-5"]["dealt_in"] is True
    assert decoded["players"]["seat-7"]["dealt_in"] is False
    assert decoded["players"]["seat-4"]["dealt_in"] is False
    assert decoded["positions"] == {"2": "BB", "5": "CO", "9": "BTN", "10": "SB"}
    assert decoded["positions_source"] == "inferred_from_native_dealt_in_and_visible_small_blind"


def test_hero_small_blind_fallback_recovers_six_max_positions_at_live_turn():
    occupied = [2, 4, 5, 7, 9, 10]
    bets = {
        2: {"amount_bb": 1.0},
        4: {"amount_bb": 1.0},
        5: {"amount_bb": 0.5},
        7: {"amount_bb": 1.0},
        9: {"amount_bb": 0.0},
        10: {"amount_bb": 0.0},
    }

    positions = infer_positions_from_hero_small_blind(
        occupied, bets, "5", 0.5,
        preflop_confirmed=True,
        all_stacks_visible=True,
    )

    assert positions == {
        "4": "BTN",
        "5": "SB",
        "7": "BB",
        "9": "UTG",
        "10": "HJ",
        "2": "CO",
    }


@pytest.mark.parametrize("seat_count", range(2, 11))
def test_cocos_position_inference_covers_every_supported_table_size(seat_count):
    occupied = list(range(1, seat_count + 1))
    sb, bb = (1, 2) if seat_count == 2 else (2, 3)
    bets = {
        seat: {"amounts": ["0.5 BB"] if seat == sb else ["1 BB"] if seat == bb else []}
        for seat in occupied
    }
    expected_labels = position_labels(seat_count)
    inferred = infer_positions(occupied, bets)

    assert expected_labels is not None
    assert len(expected_labels) == seat_count == len(set(expected_labels))
    assert inferred is not None
    expected = {str(seat): label for seat, label in zip(occupied, expected_labels)}
    assert inferred == expected

    hero = sb
    contributions = {seat: {"amount_bb": 0.5 if seat == sb else 1.0 if seat == bb else 0.0}
                      for seat in occupied}
    fallback = infer_positions_from_hero_small_blind(
        occupied, contributions, str(hero), 0.5,
        preflop_confirmed=True, all_stacks_visible=True,
    )
    assert fallback == expected
    from cocos_spot_rebuild import positions_hero_as_bb
    big_blind_anchored = positions_hero_as_bb(occupied, bb)
    assert big_blind_anchored == expected


@pytest.mark.parametrize("seat_count", range(2, 11))
def test_cocos_preflop_table_builds_a_spot_at_every_supported_table_size(seat_count):
    from solvia.advisor import short_prompt

    occupied = list(range(1, seat_count + 1))
    sb, hero = (1, 2) if seat_count == 2 else (2, 3)
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"] = [
        {"seat": seat, "name": "Marco130862" if seat == hero else f"Villain{seat}",
         "pos": [seat * 20, seat * 10], "stack": "100 BB", "folded": False,
         "shown": True}
        for seat in occupied
    ]
    raw["signals"]["bets"] = []
    raw["signals"]["buttons"] = [
        {"shown": True, "enabled": True, "button": 1, "texts": [{"shown": True, "text": "Check"}]},
        {"shown": True, "enabled": True, "button": 2, "texts": [{"shown": True, "text": "Miser 1 BB"}]},
    ]
    raw["gaps"]["seatBets"] = [
        {"seat": seat, "name": "Marco130862" if seat == hero else f"Villain{seat}",
         "stack": "100 BB",
         "amounts": ([{"text": "0.5 BB"}] if seat == sb else
                     [{"text": "1 BB"}] if seat == hero else [])}
        for seat in occupied
    ]
    raw["gaps"]["potTexts"] = [{"text": "Pot : 1.5 BB", "shown": True}]
    raw["decoded_cards"] = {"hero": ["AS", "KD"], "board": [], "board_confirmed": True}

    table = build_table_from_raw(
        raw, hand_id=f"ps-{seat_count}-hand", hero_base=None,
        board_base=None, table_name="Erinome", hwnd="0xSTAR1",
    )
    spot = build_spot(table)
    prompt = short_prompt(spot, [])

    assert table["positions"] == {
        str(seat): label for seat, label in zip(occupied, position_labels(seat_count))
    }
    assert spot["hero"]["cards"] == ["AS", "KD"]
    assert spot["hero"]["position"] == "BB"
    assert spot["street"] == "preflop"
    assert f"Adversaires encore dans le coup : {seat_count - 1}." in prompt
    prompt_positions = ("SB", "BB") if seat_count == 2 else position_labels(seat_count)
    assert all(label in prompt for label in prompt_positions)


@pytest.mark.parametrize(
    ("hero_bet", "call_more", "bb_bet", "preflop", "stacks_visible"),
    [
        (0.0, 0.5, 1.0, True, True),
        (0.5, 1.0, 1.0, True, True),
        (0.5, 0.5, 2.0, True, True),
        (0.5, 0.5, 1.0, False, True),
        (0.5, 0.5, 1.0, True, False),
    ],
)
def test_hero_small_blind_fallback_rejects_ambiguous_or_inconsistent_state(
    hero_bet, call_more, bb_bet, preflop, stacks_visible
):
    occupied = [2, 4, 5, 7, 9, 10]
    bets = {
        2: {"amount_bb": 1.0},
        4: {"amount_bb": 1.0},
        5: {"amount_bb": hero_bet},
        7: {"amount_bb": bb_bet},
        9: {"amount_bb": 0.0},
        10: {"amount_bb": 0.0},
    }

    assert infer_positions_from_hero_small_blind(
        occupied, bets, "5", call_more,
        preflop_confirmed=preflop,
        all_stacks_visible=stacks_visible,
    ) is None


def test_build_table_uses_small_blind_fallback_only_with_confirmed_empty_board():
    raw = _raw_preflop_hero_to_act()
    positions = {
        2: [275, 145], 4: [300, -25], 5: [0, -125],
        7: [-300, -25], 9: [-275, 145], 10: [0, 198],
    }
    names = {2: "VillainA", 4: "VillainB", 5: "Marco130862", 7: "VillainC", 9: "VillainD", 10: "VillainE"}
    raw["signals"]["seats"] = [
        {"seat": seat, "name": names[seat], "pos": pos, "stack": "40 BB", "shown": True}
        for seat, pos in positions.items()
    ]
    raw["signals"]["bets"] = []
    raw["signals"]["buttons"] = [
        {"shown": True, "enabled": True, "button": 1, "texts": [{"shown": True, "text": "Passer"}]},
        {"shown": True, "enabled": True, "button": 2, "texts": [{"shown": True, "text": "Suivre 0,5 BB"}]},
        {"shown": True, "enabled": True, "button": 3, "texts": [{"shown": True, "text": "Relancer à 2 BB"}]},
    ]
    bet_amounts = {7: "1 BB", 2: "1 BB", 4: "1 BB", 5: "0,5 BB"}
    raw["gaps"]["seatBets"] = [
        {
            "seat": seat,
            "name": names[seat],
            "stack": "40 BB",
            "amounts": [{"text": bet_amounts[seat], "shown": True}] if seat in bet_amounts else [],
        }
        for seat in (7, 2, 4, 5, 9, 10)
    ]
    raw["decoded_cards"] = {"hero": ["AS", "KD"], "board": [], "board_confirmed": True}

    table = build_table_from_raw(raw, hand_id="1", hero_base=None, board_base=None, table_name="Erinome")

    assert table["positions"] == {
        "4": "BTN", "5": "SB", "7": "BB", "9": "UTG", "10": "HJ", "2": "CO",
    }
    assert table["positions_source"] == "inferred_from_seat_order_and_blinds"
    assert table["confidence"]["positions"] == "inferred"
    assert stars_hero_to_act(table) is True
    assert spot_ready_for_stars_advice(table)
    assert build_spot(table)["street"] == "preflop"

    raw["decoded_cards"]["board_confirmed"] = False
    raw["positions_require_dealt_in"] = True
    for bet in raw["gaps"]["seatBets"]:
        if bet["seat"] == 5:
            bet["amounts"] = [{"text": "1 BB", "shown": True}]
    unconfirmed = build_table_from_raw(raw, hand_id="1", hero_base=None, board_base=None, table_name="Erinome")
    assert unconfirmed["positions"] == {}
    assert unconfirmed["positions_source"] is None


def test_missing_cocos_player_values_and_button_enabled_state_stay_unknown():
    from cocos_build_table import map_buttons

    raw = _raw_preflop_hero_to_act()
    for seat in raw["signals"]["seats"]:
        seat.pop("stack", None)
        seat.pop("folded", None)
        seat.pop("sit_out", None)
    for seat in raw["gaps"]["seatBets"]:
        seat.pop("stack", None)
    table = build_table_from_raw(
        raw, hand_id=None, hero_base=319, board_base=274,
        table_name="Erinome", hwnd="0xSTAR1",
    )
    assert all(player["stack"] is None for player in table["players"].values())
    assert all(player["folded"] is None for player in table["players"].values())
    assert all(player["sit_out"] is None for player in table["players"].values())
    button = map_buttons([{"shown": True, "texts": [{"text": "Call 2 BB"}]}])[0]
    assert button["visible"] is True
    assert button["enabled"] is None


def test_unmatched_action_bar_facing_abstains_instead_of_inventing_a_seat_bet():
    raw = _raw_preflop_hero_to_act()
    raw["signals"]["buttons"][1]["texts"] = [
        {"shown": True, "text": "Suivre 5 BB"},
    ]
    table = build_table_from_raw(
        raw, hand_id="1", hero_base=319, board_base=274, table_name="Erinome", hwnd="0xSTAR1",
    )

    assert table["stars_facing"]["consistent"] is False
    assert not spot_ready_for_stars_advice(table)
    before = {seat: item["amount_bb"] for seat, item in table["seat_bets"].items()}
    with pytest.raises(Abstain, match="PokerStars incohérente"):
        build_spot(table)
    assert {seat: item["amount_bb"] for seat, item in table["seat_bets"].items()} == before


def test_disabled_cocos_buttons_are_not_treated_as_actions():
    from cocos_build_table import map_buttons

    assert map_buttons([{
        "button": 1,
        "shown": True,
        "enabled": False,
        "texts": [{"shown": True, "text": "Passer"}],
    }]) == []


def test_hidden_stale_bet_label_is_not_added_to_a_seat_bet_or_pot():
    from cocos_build_table import classify_bets

    seats = [
        {"seat": 9, "name": "Button", "pos": [-275, 145]},
        {"seat": 10, "name": "SmallBlind", "pos": [0, 198]},
        {"seat": 2, "name": "BigBlind", "pos": [275, 145]},
    ]
    result = classify_bets(seats, [
        {"pos": [-181, 133], "shown": False,
         "labels": [{"text": "2 BB", "shown": False}]},
        {"pos": [39, 186], "shown": True,
         "labels": [{"text": "0,5 BB", "shown": True}]},
        {"pos": [166, 149], "shown": True,
         "labels": [{"text": "1 BB", "shown": True}]},
    ])

    assert set(result["seatBets"]) == {2, 10}
    assert result["seatBets"][10]["amounts"] == ["0,5 BB"]
    assert result["seatBets"][2]["amounts"] == ["1 BB"]
    assert result["pot"] == []


def test_native_log_can_restore_only_matching_visible_cocos_action_widgets(monkeypatch):
    import cocos_scene_reader

    raw = _raw_preflop_hero_to_act()
    raw["signals"]["buttons"] = [
        {
            "button": 1, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Passer"}],
        },
        {
            "button": 2, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Suivre\\n2 BB"}],
        },
        {
            "button": 3, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Relancer à\\n4 BB"}],
        },
    ]
    raw_before = copy.deepcopy(raw)
    monkeypatch.setattr(
        cocos_scene_reader, "live_client_action_buttons",
        lambda _table, _timestamp: ["Passer", "Suivre", "Relancer à"],
    )

    table = cocos_scene_reader.CocosSceneReader().decode_view(raw)

    assert raw == raw_before
    assert table["cocos_raw"] == raw_before
    assert table["action_buttons_source"] == "pokerstars_client_log+cocos_visible_widget"
    assert [button["action_id"] for button in table["buttons"]] == ["0", "3", "4"]
    assert all(button["visible"] and button["enabled"] for button in table["buttons"])
    assert table["cocos_raw"]["signals"]["buttons"][0]["enabled"] is False

    hidden = _raw_preflop_hero_to_act()
    for button in hidden["signals"]["buttons"]:
        button.update({"shown": False, "enabled": False, "btnVis": False, "opacity": 0})
    hidden_table = cocos_scene_reader.CocosSceneReader().decode_view(hidden)
    assert hidden_table["buttons"] == []
    assert hidden_table.get("action_buttons_source") is None


def test_tournament_visible_action_bar_recovers_without_client_log_join(monkeypatch):
    import cocos_scene_reader

    raw = _raw_preflop_hero_to_act()
    raw["viewName"] = (
        "Temps de poker restant : 149 h 10 m Phoenix €5 | €12,500 Gtd - "
        "250/500 ante 60 - Tournoi 4048686891 Table 5 - Connecté en tant que Marco130862"
    )
    raw["table_token"] = "Temps de poker restant : 149 h 10 m Phoe"
    raw["signals"]["buttons"] = [
        {
            "button": 1, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Passer"}],
        },
        {
            "button": 2, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Suivre\n1 BB"}],
        },
        {
            "button": 3, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Relancer à\n3 BB"}],
        },
        {
            "button": 4, "shown": False, "enabled": False,
            "btnVis": False, "ctrlVis": True, "opacity": 0,
            "texts": [{"shown": True, "text": "Call 1000"}],
        },
    ]
    raw["cards"] = [{
        "hero": [{"seat": 3, "resources": [
            {"shown": True, "name": "card", "cardCode": "AS",
             "cardPixelMatch": {"best": "AS", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
            {"shown": True, "name": "card", "cardCode": "TC",
             "cardPixelMatch": {"best": "TC", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
        ]}],
        "board": [{"resources": [{"shown": False, "name": "card"}] }],
    }]
    monkeypatch.setattr(cocos_scene_reader, "live_client_action_buttons", lambda *_args: [])

    table = cocos_scene_reader.CocosSceneReader().decode_view(raw)

    assert table["table"] == "Phoenix €5 | €12,500 Gtd - Tournoi 4048686891 Table 5"
    assert table["hero_cards"] == ["AS", "TC"]
    assert table["action_buttons_source"] == "cocos_visible_action_bar"
    assert [button["action_id"] for button in table["buttons"]] == ["0", "3", "4"]
    assert all(button["visible"] and button["enabled"] for button in table["buttons"])
    assert stars_hero_to_act(table) is True


def test_tournament_visual_action_bar_fails_closed_when_hidden_or_incomplete(monkeypatch):
    import cocos_scene_reader

    raw = _raw_preflop_hero_to_act()
    raw["signals"]["buttons"] = [
        {
            "button": 1, "shown": False, "enabled": False,
            "btnVis": True, "ctrlVis": True, "opacity": 255,
            "texts": [{"shown": True, "text": "Passer"}],
        },
        {
            "button": 2, "shown": False, "enabled": False,
            "btnVis": False, "ctrlVis": True, "opacity": 0,
            "texts": [{"shown": True, "text": "Suivre 1 BB"}],
        },
        {
            "button": 3, "shown": False, "enabled": False,
            "btnVis": False, "ctrlVis": True, "opacity": 0,
            "texts": [{"shown": True, "text": "Relancer à 3 BB"}],
        },
    ]
    monkeypatch.setattr(cocos_scene_reader, "live_client_action_buttons", lambda *_args: [])

    table = cocos_scene_reader.CocosSceneReader().decode_view(raw)

    assert table["buttons"] == []
    assert table.get("action_buttons_source") is None


def test_tournament_table_token_ignores_countdown_and_blind_level():
    from cocos_live_reader import table_token

    first = (
        "Temps de poker restant : 149 h 10 m Phoenix €5 | €12,500 Gtd - "
        "250/500 ante 60 - Tournoi 4048686891 Table 5 - Connecté en tant que Marco130862"
    )
    later = (
        "Temps de poker restant : 148 h 57 m Phoenix €5 | €12,500 Gtd - "
        "350/700 ante 90 - Tournoi 4048686891 Table 5 - Connecté en tant que Marco130862"
    )

    expected = "Phoenix €5 | €12,500 Gtd - Tournoi 4048686891 Table 5"
    assert table_token(first) == expected
    assert table_token(later) == expected


def test_tournament_table_token_recovers_replacement_characters_from_cocos_title():
    from cocos_live_reader import table_token
    from solvia.game_format import resolve_format

    captured = (
        "Temps de poker restant�: 148�h�35�m Phoenix �5 | �12,500 Gtd - "
        "500/1 000 ante�125 - Tournoi 4048686891 Table 57 - "
        "Connect� en tant que Marco130862"
    )

    title = table_token(captured)

    assert title == "Phoenix 5 | 12,500 Gtd - Tournoi 4048686891 Table 57"
    assert resolve_format(title, "auto") == ("mtt", "table")


def test_reader_agent_picks_cocos_when_env(monkeypatch):
    monkeypatch.setenv("SOLVIA_SITE", "pokerstars")
    from solvia import reader_agent as ra

    called = {}

    class Fake:
        def __init__(self):
            called["ok"] = True

    monkeypatch.setattr(ra, "prepare_reader", lambda: None)
    import types

    mod = types.ModuleType("cocos_scene_reader")
    mod.CocosSceneReader = Fake
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", mod)
    # resolve_site imported inside open from site_detect
    import site_detect
    monkeypatch.setattr(site_detect, "resolve_site", lambda: "pokerstars")
    monkeypatch.setitem(sys.modules, "site_detect", site_detect)
    agent = ra.ReaderAgent()
    agent.open()
    assert called.get("ok") is True
    assert agent._factory is Fake
    assert agent.site == "pokerstars"


def test_reader_agent_auto_stars_from_process(monkeypatch):
    monkeypatch.delenv("SOLVIA_SITE", raising=False)
    from solvia import reader_agent as ra
    import site_detect

    called = {}

    class Fake:
        def __init__(self):
            called["ok"] = True

    monkeypatch.setattr(ra, "prepare_reader", lambda: None)
    monkeypatch.setattr(
        site_detect,
        "detect_running_clients",
        lambda: {"pmu": False, "pokerstars": True},
    )
    monkeypatch.setitem(sys.modules, "site_detect", site_detect)
    import types

    mod = types.ModuleType("cocos_scene_reader")
    mod.CocosSceneReader = Fake
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", mod)
    agent = ra.ReaderAgent()
    agent.open()
    assert called.get("ok") is True
    assert agent.site == "pokerstars"


def test_table_token_keeps_cash_blinds():
    from cocos_live_reader import table_token

    title = (
        "Temps de poker restant : 157 h 56 m Endeavour VII - "
        "Hold'em No Limit 0,05 €/0,10 € EUR - Connecté en tant que Marco130862"
    )
    assert table_token(title) == "Endeavour VII - Hold'em No Limit 0,05 €/0,10 €"
    assert table_token("Erinome - Marco130862") == "Erinome"


def test_turn_board_uses_the_base_that_decodes_every_card():
    raw = _raw_preflop_hero_to_act()
    raw["cards"][0]["board"] = [{
        "found": [
            {"shown": True, "textureId": 309},
            {"shown": True, "textureId": 272},
            {"shown": False, "textureId": 300},
            {"shown": True, "textureId": 276},
        ]
    }]
    raw["gaps"]["potTexts"] = ["Pot : 42,5 BB"]
    raw["signals"]["seats"].append(
        {"seat": 4, "name": "cresus3177", "shown": False, "pos": [10, 10], "stack": "49,9 BB"}
    )
    raw["signals"]["seats"].append(
        {"seat": 8, "name": "", "shown": True, "pos": [12, 12]}
    )
    raw["signals"]["seats"].append(
        {"seat": 9, "name": "Temps 50 secondes", "shown": True, "pos": [14, 14], "stack": "200 BB"}
    )
    raw["signals"]["buttons"] = [
        {"shown": False, "button": 1, "texts": [{"shown": False, "text": "Suivre 1 BB"}]},
        {"shown": True, "button": 2, "texts": [{"shown": True, "text": "Check"}]},
        {"shown": True, "button": 3, "texts": [{"shown": True, "text": "Miser 5,4 BB"}]},
    ]
    table = build_table_from_raw(
        raw, hand_id="1", hero_base=319, board_base=274, table_name="Endeavour VII",
    )
    assert table["boards"]["normal"] == ["6C", "8S", "TD", "QS"]
    assert table["pots"][0]["amount"] == "42.5 BB"
    names = [p["name"] for p in table["players"].values()]
    assert "cresus3177" not in names
    assert "" not in names
    assert "Marco130862" in names
    texts = [b.get("text") for b in table["buttons"]]
    assert texts == ["Check", "Miser 5,4 BB"]
    overlap = _raw_preflop_hero_to_act()
    overlap["cards"][0]["board"] = [{
        "found": [
            {"shown": True, "textureId": 307},
            {"shown": True, "textureId": 314},
            {"shown": True, "textureId": 302},
            {"shown": True, "textureId": 278},
        ]
    }]
    turned = build_table_from_raw(
        overlap, hand_id="2", hero_base=319, board_base=274, table_name="Endeavour VII",
    )
    assert turned["boards"]["normal"] == ["4C", "JC", "QD", "AS"]


def test_recorded_endeavour_textures_match_the_hand_history():
    """Legacy/offline fixture decodes only when its explicit base is supplied."""
    from cocos_build_table import decode_board, decode_hero, remembered_name

    hero, base = decode_hero([321, 346], 319)
    assert (hero, base) == (["4S", "3D"], 319)
    hero, _base = decode_hero([362, 360], 319)
    assert hero == ["6C", "4C"]
    board, bbase = decode_board([309, 272, 300, 276], 274)
    assert (board, bbase) == (["6C", "8S", "TD", "QS"], 266)
    board, _bbase = decode_board([307, 314, 302, 278], 274)
    assert board == ["4C", "JC", "QD", "AS"]
    board, _bbase = decode_board([309, 292, 289, 253, 253], 274)
    assert board == ["6C", "2D", "QH"]
    assert remembered_name("Temps 50 secondes", "maluisma") == "maluisma"
    assert remembered_name("Siège Vide") == ""
    assert remembered_name("") == ""


def test_cocos_resource_names_decode_composed_and_full_cards():
    from cocos_build_table import decode_cocos_resources

    records = [
        {"shown": True, "resourceName": "0546/images/rank_4.png", "path": ["Board", "#0", "Card0", "rank"]},
        {"shown": True, "resourceName": "0546/images/suit_spade.png", "path": ["Board", "#0", "Card0", "suit"]},
        {"shown": True, "resourceName": "0546/images/rank_3.png", "path": ["Board", "#1", "Card1", "rank"]},
        {"shown": True, "resourceName": "0546/images/suit_diamond2.png", "path": ["Board", "#1", "Card1", "suit"]},
    ]
    assert decode_cocos_resources(records, 2) == ["4S", "3D"]
    assert decode_cocos_resources([
        {"shown": True, "resourceName": "images/4s.png"},
        {"shown": True, "resourceName": "images/3d.png"},
    ], 2) == ["4S", "3D"]
    # PokerStars card faces can draw the same rank/suit in multiple positions.
    assert decode_cocos_resources([
        {"shown": True, "resourceName": "rank_4.png", "path": ["Board", "#0", "Card0", "rank_top"]},
        {"shown": True, "resourceName": "rank_4.png", "path": ["Board", "#0", "Card0", "rank_bottom"]},
        {"shown": True, "resourceName": "suit_spade.png", "path": ["Board", "#0", "Card0", "suit_0"]},
        {"shown": True, "resourceName": "suit_spade.png", "path": ["Board", "#0", "Card0", "suit_1"]},
    ], 1) == ["4S"]


def test_cocos_texture_code_decodes_cards_and_rejects_duplicate_codes():
    from cocos_build_table import decode_cocos_resources

    assert decode_cocos_resources([
        {"shown": True, "cardCode": "3S", "textureNameId": 308},
        {"shown": True, "cardCode": "4C", "textureNameId": 321},
        {"shown": True, "cardCode": "JH", "textureNameId": 310},
    ], 3) == ["3S", "4C", "JH"]
    assert decode_cocos_resources([
        {"shown": True, "cardCode": "3S"},
        {"shown": True, "cardCode": "3S"},
    ], 2) == []
    assert decode_cocos_resources([
        {"shown": True, "cardCode": "AS"},
        {"shown": False, "cardCode": "KD"},
    ], 2) == []


def test_cocos_resource_decoder_rejects_ambiguous_or_hidden_card_parts():
    from cocos_build_table import decode_cocos_resources

    assert decode_cocos_resources([
        {"shown": True, "resourceName": "rank_4.png", "path": ["Board"]},
        {"shown": True, "resourceName": "suit_spade.png", "path": ["Board"]},
        {"shown": True, "resourceName": "suit_heart.png", "path": ["Board"]},
    ], 1) == []


@pytest.mark.parametrize("board", [
    ["AS", "KD", "4C"],
    ["AS", "KD", "4C", "7H"],
    ["AS", "KD", "4C", "7H", "2S"],
])
def test_cocos_resource_decoder_reads_flop_turn_and_river(board):
    from cocos_build_table import decode_cocos_resources

    suit_name = {"S": "spade", "H": "heart", "D": "diamond", "C": "club"}
    records = []
    for i, card in enumerate(board):
        rank, suit = card
        records.extend([
            {"shown": True, "resourceName": f"0546/images/rank_{rank}.png",
             "path": ["Board", f"#{i}", f"Card{i}", "rank"]},
            {"shown": True, "resourceName": f"0546/images/suit_{suit_name[suit]}.png",
             "path": ["Board", f"#{i}", f"Card{i}", "suit"]},
        ])
    assert decode_cocos_resources(records, len(board)) == board
    assert decode_cocos_resources([
        {"shown": False, "resourceName": "rank_4.png", "path": ["Card"]},
        {"shown": True, "resourceName": "suit_spade.png", "path": ["Card"]},
    ], 1) == []


def test_cocos_full_card_cache_assets_decode_real_pokerstars_suit_codes():
    from cocos_build_table import decode_cocos_resources

    board = [
        {"shown": True, "resourceName": "Gx/table-view/cards/western/1440/cache/9s.png", "path": ["Board", "#0"]},
        {"shown": True, "resourceName": "Gx/table-view/cards/western/1440/cache/Qs.png", "path": ["Board", "#1"]},
        {"shown": True, "resourceName": "Gx/table-view/cards/western/1440/cache/3o.png", "path": ["Board", "#2"]},
    ]
    assert decode_cocos_resources(board, 3) == ["9S", "QS", "3C"]
    assert decode_cocos_resources([
        {"shown": True, "resourceName": "cache/Ab.png", "path": ["Card", "#0"]},
        {"shown": True, "resourceName": "cache/Td.png", "path": ["Card", "#1"]},
    ], 2) == ["AD", "TD"]
    assert decode_cocos_resources([
        {"shown": True, "resourceName": "simple/1440/cache/Qf.png", "path": ["Board", "#0"]},
        {"shown": True, "resourceName": "simple/1440/cache/6n.png", "path": ["Board", "#1"]},
        {"shown": True, "resourceName": "simple/1440/cache/Ka.png", "path": ["Board", "#2"]},
    ], 3) == ["QC", "6H", "KS"]


def test_live_postflop_spot_abstains_if_visible_board_is_not_decoded():
    raw = _raw_preflop_hero_to_act()
    raw["decoded_cards"] = {"hero": ["AS", "KD"], "board": [], "board_confirmed": False}
    raw["cards"][0]["board"] = [{
        "found": [{"shown": True, "textureId": 321}],
        "resources": [{"shown": True, "name": "card", "resourceName": None}],
    }]
    table = build_table_from_raw(
        raw, hand_id="1", hero_base=None, board_base=None, table_name="Endeavour VII",
    )
    assert table["boards"]["normal"] == []
    assert table["confidence"]["board"] == "unknown"
    assert table["board_visible_candidates"] == 1
    assert not spot_ready_for_stars_advice(table)


def test_live_postflop_board_resources_set_the_street_from_cocos_cards():
    raw = _raw_preflop_hero_to_act()
    raw["decoded_cards"] = {
        "hero": ["AS", "KD"],
        "board": ["2C", "3D", "4H"],
        "board_confirmed": True,
    }
    table = build_table_from_raw(
        raw, hand_id="1", hero_base=None, board_base=None, table_name="Endeavour VII",
    )
    assert table["boards"]["normal"] == ["2C", "3D", "4H"]
    assert table["confidence"]["board"] == "confirmed"
    assert table["confidence"]["positions"] == "inferred"
    assert table["confidence"]["actions"] == "inferred"
    assert spot_ready_for_stars_advice(table)


def test_cocos_spot_reaches_the_same_prompt_with_reader_confidence_disclosed():
    from solvia.advisor import short_prompt, show_cards

    table = build_table_from_raw(
        _raw_preflop_hero_to_act(), hand_id="ps-test-hand", hero_base=319,
        board_base=274, table_name="Erinome", hwnd="0xSTAR1",
    )
    spot = build_spot(table)
    prompt = short_prompt(spot, [])

    assert spot["hero"]["cards"] == ["AS", "KD"]
    assert spot["street"] == "preflop"
    assert "historique reconstitué à partir des snapshots Cocos" in prompt
    assert "board vide interprété préflop" not in prompt
    assert "positions inférées" not in prompt


def test_stars_seated_opponent_without_stack_is_ignored_even_if_bet_remains_visible():
    from solvia.advisor import short_prompt

    raw = _raw_preflop_hero_to_act()
    raw["signals"]["seats"][0]["stack"] = None
    raw["gaps"]["seatBets"][0]["stack"] = None
    table = build_table_from_raw(
        raw, hand_id="ps-paused-seat", hero_base=319,
        board_base=274, table_name="Erinome", hwnd="0xSTAR1",
    )

    spot = build_spot(table)
    paused = spot["paused_opponents"]
    prompt = short_prompt(spot, [])

    assert len(paused) == 1
    assert paused[0]["name"] == "VillainA"
    assert paused[0]["stack_bb"] is None
    assert paused[0]["committed_bb"] == 1.0
    assert "VillainA" not in [opponent["name"] for opponent in spot["active_opponents"]]
    assert "VillainB" in [opponent["name"] for opponent in spot["active_opponents"]]
    assert "VillainA" in prompt and "tapis masqué" in prompt
    assert "VillainA : 0 BB" not in prompt


def test_cocos_scene_reader_decodes_pixel_verified_cards_and_keeps_frame_evidence():
    from cocos_scene_reader import CocosSceneReader
    import copy

    def pixel(code):
        return {"cardCode": code, "cardPixelMatch": {
            "best": code, "mismatch": 0.013, "alpha_mismatch": 0.0, "next_mismatch": 0.11,
        }}

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [{"seat": 3, "resources": [
            {"shown": True, "resourceName": "western/1440/cache/As.png", "name": "card", "path": ["Seat 3", "#0"],
             "frame": "0x111", "texture": "0x222", "textureNameId": 17, **pixel("AS")},
            {"shown": True, "resourceName": "western/1440/cache/Kd.png", "name": "card", "path": ["Seat 3", "#1"], **pixel("KD")},
        ]}],
        "board": [{"resources": [
            {"shown": True, "resourceName": "western/1440/cache/9s.png", "name": "card", "path": ["Board", "#0"], **pixel("9S")},
            {"shown": True, "resourceName": "western/1440/cache/Qs.png", "name": "card", "path": ["Board", "#1"], **pixel("QS")},
            {"shown": True, "resourceName": "western/1440/cache/3o.png", "name": "card", "path": ["Board", "#2"], **pixel("3C")},
        ]}],
    }]
    raw.update({
        "frameLookupCalls": 0,
        "frameLookupNameSamples": [],
        "textureCacheHooked": True,
        "textureLookupCalls": 52,
        "textureLookupNameSamples": ["western/1440/cache/9s.png", "western/1440/cache/Qs.png", "western/1440/cache/3o.png"],
    })
    raw["gaps"]["sessionID"] = [{"text": "session-123", "shown": True}]
    raw["cocosTree"] = [{"nodes": [{
        "name": "ActionIndicator", "type": ".?AVCocosPlayerActionIndicatorImpl@@",
        "text": "BET 10 BB", "userObject": {"pointer": "0x1234", "type": ".?AVHandID@@"},
    }], "truncated": False}]

    cocos_source = copy.deepcopy(raw)
    table = CocosSceneReader().decode_view(raw)

    assert table["hero_cards"] == ["AS", "KD"]
    assert table["boards"]["normal"] == ["9S", "QS", "3C"]
    assert table["confidence"]["hero_cards"] == "confirmed"
    assert table["confidence"]["board"] == "confirmed"
    assert table["hand"].startswith("ps-")
    assert table["confidence"]["hand"] == "unknown"
    assert table["sessionID"] == "session-123"
    assert table["card_read_debug"]["texture_cache_hooked"] is True
    assert table["card_read_debug"]["hero_resources"][0]["cardPixelMatch"]["best"] == "AS"
    assert table["card_read_debug"]["board_resources"][2]["resourceName"].endswith("3o.png")
    assert table["card_read_debug"]["hero_resources"][0]["textureNameId"] == 17
    assert table["card_read_debug"]["hero_resources"][0]["texture"] == "0x222"
    assert table["cocos_raw"] == cocos_source
    assert table["cocos_raw"]["cocosTree"][0]["nodes"][0]["text"] == "BET 10 BB"


def test_cocos_scene_reader_passes_decoded_cards_to_native_hand_id_resolver(monkeypatch):
    import cocos_scene_reader
    from cocos_scene_reader import CocosSceneReader

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [{"seat": 3, "resources": [
            {"name": "card", "shown": True, "cardCode": "AS",
             "cardPixelMatch": {"best": "AS", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
            {"name": "card", "shown": True, "cardCode": "KD",
             "cardPixelMatch": {"best": "KD", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
        ]}],
        "board": [{"resources": [
            {"name": "card", "shown": True, "cardCode": "9S",
             "cardPixelMatch": {"best": "9S", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
            {"name": "card", "shown": True, "cardCode": "QS",
             "cardPixelMatch": {"best": "QS", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
            {"name": "card", "shown": True, "cardCode": "3C",
             "cardPixelMatch": {"best": "3C", "mismatch": 0.01,
                                "alpha_mismatch": 0.0, "next_mismatch": 0.2}},
        ]}],
    }]
    calls = []

    def resolve(table, *, hero_cards, board_cards):
        calls.append((table, hero_cards, board_cards))
        return "262836151921", "6538878641"

    monkeypatch.setattr(cocos_scene_reader, "live_client_hand_id", resolve)
    decoded = CocosSceneReader().decode_view(raw)

    assert calls == [("Erinome", ["AS", "KD"], ["9S", "QS", "3C"])]
    assert decoded["hand"] == "262836151921"
    assert decoded["hand_id_source"] == "pokerstars_client_log"
    assert decoded["hand_id_client_table_key"] == "6538878641"


def test_live_reader_ignores_filename_guess_without_pixel_evidence():
    from cocos_scene_reader import CocosSceneReader

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [{"seat": 3, "resources": [
            {"shown": True, "resourceName": "simple/1440/cache/As.png", "name": "card"},
            {"shown": True, "resourceName": "simple/1440/cache/Kd.png", "name": "card"},
        ]}],
        "board": [{"resources": [
            {"shown": True, "resourceName": "simple/1440/cache/9s.png", "name": "card"},
            {"shown": True, "resourceName": "simple/1440/cache/Qs.png", "name": "card"},
            {"shown": True, "resourceName": "simple/1440/cache/3o.png", "name": "card"},
        ]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["hero_cards"] is None
    assert table["boards"]["normal"] is None
    assert table["confidence"]["hero_cards"] == "unknown"


def test_truncated_cocos_card_scan_does_not_confirm_pixel_matches():
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"shown": True, "cardCode": code, "cardPixelMatch": {
            "best": code, "mismatch": 0.01, "alpha_mismatch": 0.0,
            "next_mismatch": 0.2,
        }}

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [{"seat": 3, "truncated": True, "resources": [
            {"name": "card", **pixel("AS")}, {"name": "card", **pixel("KD")},
        ]}],
        "board": [{"truncated": True, "resources": [
            {"name": "card", **pixel("9S")}, {"name": "card", **pixel("QS")},
            {"name": "card", **pixel("3C")},
        ]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["hero_cards"] is None
    assert table["boards"]["normal"] is None
    assert table["confidence"]["hero_cards"] == "unknown"
    assert table["confidence"]["board"] == "unknown"


def test_pixel_verified_opponent_cards_are_decoded_by_seat():
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"name": "card", "shown": True, "cardCode": code,
                "cardPixelMatch": {"best": code, "mismatch": 0.01,
                                   "alpha_mismatch": 0.0, "next_mismatch": 0.2}}

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [],
        "board": [],
        "seats": [{"seat": 1, "playerName": "VillainA", "truncated": False,
                   "resources": [pixel("QH"), pixel("TS")]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["players"]["seat-1"]["cards"] == ["QH", "TS"]
    assert table["players"]["seat-1"]["cards_confidence"] == "confirmed"
    assert table["seat_card_views"]["1"] == {
        "cards": ["QH", "TS"], "confidence": "confirmed", "source": "pixel_match",
    }
    assert table["hero_cards"] is None
    assert table["confidence"]["hero_cards"] == "unknown"


def test_hero_seat_pixel_cards_are_promoted_to_the_advice_fields():
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"name": "card", "shown": True, "cardCode": code,
                "cardPixelMatch": {"best": code, "mismatch": 0.01,
                                   "alpha_mismatch": 0.0, "next_mismatch": 0.2}}

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        # This Cocos layout exposes Hero only under the generic seat subtree.
        "hero": [],
        "board": [{"resources": [pixel("6H"), pixel("2C"), pixel("QH")]}],
        "seats": [{"seat": 3, "playerName": "Marco130862", "resources": [
            pixel("AD"), pixel("3S"),
        ]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["players"]["seat-3"]["cards"] == ["AD", "3S"]
    assert table["seat_card_views"]["3"] == {
        "cards": ["AD", "3S"], "confidence": "confirmed", "source": "pixel_match",
    }
    assert table["hero_cards"] == ["AD", "3S"]
    assert table["confidence"]["hero_cards"] == "confirmed"
    assert not spot_ready_for_stars_advice(table)
    assert table["confidence"]["positions"] == "unknown"
    assert table["hand"].startswith("ps-")
    with pytest.raises(Abstain, match="positions non confirmées"):
        build_spot(table)


def test_timer_overlay_hero_is_recovered_from_authenticated_title_and_pixel_cards():
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"name": "card", "shown": True, "cardCode": code,
                "cardPixelMatch": {"best": code, "mismatch": 0.01,
                                   "alpha_mismatch": 0.0, "next_mismatch": 0.2}}

    raw = _raw_preflop_hero_to_act()
    raw["viewName"] = (
        "Aldib VIII - Hold'em No Limit 0,05 €/0,10 € - "
        "Connect� en tant que Marco130862"
    )
    raw["signals"]["seats"][2]["name"] = "Temps 12 secondes"
    raw["cards"] = [{
        "hero": [],
        "board": [{"resources": [pixel("6H"), pixel("2C"), pixel("QH")]}],
        "seats": [{"seat": 3, "truncated": False,
                   "resources": [pixel("AD"), pixel("3S")]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["players"]["seat-3"]["name"] == "Marco130862"
    assert table["hero_cards"] == ["AD", "3S"]
    assert table["boards"]["normal"] == ["6H", "2C", "QH"]
    assert table["confidence"]["hero_cards"] == "confirmed"
    assert table["hand"].startswith("ps-")
    assert table["confidence"]["positions"] == "unknown"
    with pytest.raises(Abstain, match="positions non confirmées"):
        build_spot(table)


def test_recorded_aldb_timer_overlay_abstains_without_position_roster():
    """A visible card/action state is insufficient without confirmed live positions."""
    from cocos_scene_reader import CocosSceneReader

    fixture = Path(__file__).parent / "fixtures" / "pokerstars_timer_overlay_aldb.json"
    raw = json.loads(fixture.read_text(encoding="utf-8"))
    raw.pop("_fixture_source", None)

    table = CocosSceneReader().decode_view(raw)

    assert raw["signals"]["seats"]
    assert next(seat for seat in raw["signals"]["seats"] if seat["seat"] == 5)["name"] == "Temps 12 secondes"
    assert table["hand"].startswith("ps-")
    assert table["hero_cards"] == ["AD", "3S"]
    assert table["confidence"]["hero_cards"] == "confirmed"
    assert table["boards"]["normal"] == ["6H", "2C", "QH"]
    assert {str(button["action_id"]) for button in table["buttons"] if button.get("visible")} >= {"3", "4"}
    assert table["confidence"]["positions"] == "unknown"
    with pytest.raises(Abstain, match="positions non confirmées"):
        build_spot(table)


@pytest.mark.parametrize("ambiguity", ["wrong_account", "two_timers", "truncated_cards"])
def test_timer_overlay_is_not_attributed_without_unique_confirmed_evidence(ambiguity):
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"name": "card", "shown": True, "cardCode": code,
                "cardPixelMatch": {"best": code, "mismatch": 0.01,
                                   "alpha_mismatch": 0.0, "next_mismatch": 0.2}}

    raw = _raw_preflop_hero_to_act()
    raw["viewName"] = "Aldib VIII - Connecté en tant que Marco130862"
    raw["signals"]["seats"][2]["name"] = "Temps 12 secondes"
    raw["cards"] = [{"hero": [], "board": [], "seats": [{
        "seat": 3, "truncated": ambiguity == "truncated_cards",
        "resources": [pixel("AD"), pixel("3S")],
    }]}]
    if ambiguity == "wrong_account":
        raw["viewName"] = "Aldib VIII - Connecté en tant que OtherPlayer"
    elif ambiguity == "two_timers":
        raw["signals"]["seats"][1]["name"] = "Temps 8 secondes"

    table = CocosSceneReader().decode_view(raw)

    assert table["players"].get("seat-3", {}).get("name") != "Marco130862"
    assert table["hero_cards"] is None


def test_conflicting_primary_and_seat_hero_cards_remain_unusable():
    from cocos_scene_reader import CocosSceneReader

    def pixel(code):
        return {"name": "card", "shown": True, "cardCode": code,
                "cardPixelMatch": {"best": code, "mismatch": 0.01,
                                   "alpha_mismatch": 0.0, "next_mismatch": 0.2}}

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{
        "hero": [{"seat": 3, "resources": [pixel("AS"), pixel("KD")]}],
        "board": [],
        "seats": [{"seat": 3, "playerName": "Marco130862", "resources": [
            pixel("AD"), pixel("3S"),
        ]}],
    }]

    table = CocosSceneReader().decode_view(raw)

    assert table["hero_cards"] is None
    assert table["confidence"]["hero_cards"] == "unknown"
    assert not spot_ready_for_stars_advice(table)


def test_cocos_scene_reader_does_not_confirm_missing_board_subtree_as_preflop():
    from cocos_scene_reader import CocosSceneReader

    raw = _raw_preflop_hero_to_act()
    raw["cards"] = [{"hero": [], "board": []}]

    table = CocosSceneReader().decode_view(raw)

    assert table["boards"]["normal"] is None
    assert table["confidence"]["board"] == "unknown"
    assert not spot_ready_for_stars_advice(table)


def test_cocos_synthetic_hand_id_survives_streets_and_advances_for_next_deal():
    from cocos_scene_reader import CocosSceneReader

    reader = CocosSceneReader()
    preflop = reader._synthetic_hand_id("Table", ["AS", "KD"], [])
    assert reader._synthetic_hand_id("Table", ["AS", "KD"], ["2C", "3D", "4H"]) == preflop
    assert reader._synthetic_hand_id("Table", ["AS", "KD"], []) != preflop
    reader._synthetic_hand_id("Table", [], [])
    next_hand = reader._synthetic_hand_id("Table", ["AS", "KD"], [])
    assert next_hand != preflop


def test_cocos_frame_resource_names_are_seeded_into_next_live_sample():
    from cocos_view_probe import CARD_JS, STATE_JS
    from cocos_live_reader import _inject_js_with_frame_names
    from cocos_live_reader import _build_inject_js

    source = _inject_js_with_frame_names(
        {"0x1234": "0546/images/rank_4.png"},
        {"0xabcd": "western/1440/cache/3o.png"},
    )
    assert "new Map([[\"0x1234\",\"0546/images/rank_4.png\"]])" in source
    assert "new Map([[\"0xabcd\",\"western/1440/cache/3o.png\"]])" in source
    assert "resourceLookupHooked" in source
    assert "frameLookupCalls" in source
    assert "frameLookupNameSamples" in source
    assert "spriteFrameByName@SpriteFrameCache" in source
    assert "setSpriteFrame@Sprite@cocos2d" in source
    assert "rememberFrame(spriteFrame(this.sprite), this.frameName)" in source
    assert source.index("let frameLookupHooked = false;") < source.index("frameLookupHooked = true;")
    assert "textureCacheHooked" in source
    assert "textureLookupCalls" in source
    assert "frameRect" in source
    assert "textureNameId" in source
    assert "textureResourceName" in source
    assert "addImage@TextureCache" in source
    assert "getTexture(cache, makeStdString(path))" in source
    assert "cardTextureCacheStatus" in source
    assert "cardCodeFromTextureName" not in source
    assert "addImage(cache" not in source
    assert "const ancestorsShown = tableShown && !!nodeVisible(layout) && !!nodeVisible(p)" in source
    assert "const seatScans = tableStateValue[i].seats.flatMap" in source
    assert "find(layout, 'Seat ' + seatInfo.seat).flatMap(p => {" in source
    assert "function cocosNodeTree(scene)" in STATE_JS
    assert "const COCOS_TREE_MAX_NODES = 12000;" in STATE_JS
    assert "const COCOS_TREE_MAX_DEPTH = 64;" in STATE_JS
    assert "truncated: queue.length > 0 || depthLimited || nodeLimited || readErrorCount > 0" in STATE_JS
    assert "fieldErrors" in STATE_JS
    assert "availableProperties" in STATE_JS
    assert "getUserData@Node@cocos2d" in STATE_JS
    assert "getUserObject@Node@cocos2d" in STATE_JS
    assert "getLocalZOrder@Node@cocos2d" in STATE_JS
    assert "handIdNodes: matches(/hand.?id/i)" in STATE_JS
    assert "actionIndicatorNodes: matches(/action.?indicator|actionhistory|historyaction/i)" in STATE_JS
    assert "out.cocosTree = cocosNodeTree(scene);" in STATE_JS
    assert "out.cocosTree = cocosNodeTree(scene);" in CARD_JS
    live_source = _build_inject_js()
    assert "out.cocosTree = cocosNodeTree(scene);" in live_source
    assert "const viewHasHero = String(out.viewName||'').includes('Marco130862')" in live_source
    assert "const sceneHasHero = (out.table||[]).some" in live_source
    assert "if (!viewHasHero && !sceneHasHero) return" in live_source
    assert "getTextureForKey@TextureCache" in source
    assert "glGetTexImage" in source
    assert "type: 'texture_pixels'" in source
    assert "assetDir:" in source
    assert "entryOpcode === 0xe8 || entryOpcode === 0xe9" in source
    assert "frameFactory.add(offset).readU8() === signature[i]" in source
    seeded_source = _inject_js_with_frame_names({}, {}, card_texture_cache_seeded=True)
    assert "const CARD_TEXTURE_CACHE_SEEDED = true;" in seeded_source


def test_live_pot_reader_uses_the_named_cocos_pot_node():
    from cocos_live_reader import EXTRA_SEAT_BET

    assert "['Layouts', 'totalpot_cap', 'bkg_totalpot', 'label']" in EXTRA_SEAT_BET
    assert "potTexts.push({text, shown: !!nodeVisible(labelNode)})" in EXTRA_SEAT_BET
    assert "bounded(table, 10, 1500" not in EXTRA_SEAT_BET


def test_live_card_texture_pixels_are_attached_to_the_exact_frame():
    from cocos_card_pixels import CardTexture, match_card_texture
    from cocos_live_reader import CocosLiveReader

    templates = [
        CardTexture("KS", 1, 1, bytes((10, 20, 30, 255)), (0,)),
        CardTexture("7C", 1, 1, bytes((40, 50, 60, 255)), (0,)),
    ]
    reader = CocosLiveReader()
    reader._card_pixel_templates = templates
    reader._on_message({"type": "send", "payload": {
        "type": "texture_pixels", "width": 1, "height": 1,
        "sample": 3, "frame": "0xframe-a", "assetDir": "unused",
    }}, bytes((10, 20, 30, 255)))
    view = {"sample": 3, "cards": [{"hero": [{"resources": [
        {"frame": "0xframe-a", "textureNameId": 337, "shown": True},
        {"frame": "0xframe-b", "textureNameId": 370, "shown": True},
    ]}]}]}

    reader._apply_pixel_card_codes(view)

    assert view["cards"][0]["hero"][0]["resources"][0]["cardCode"] == "KS"
    assert "cardCode" not in view["cards"][0]["hero"][0]["resources"][1]


def test_frida_wrapped_probe_errors_are_not_discarded():
    from cocos_live_reader import _injected_error

    wrapped = {"type": "send", "payload": {
        "type": "error", "sample": 2, "error": "ReferenceError: layout is not defined",
    }}
    direct = {"type": "error", "description": "script load failed"}

    assert _injected_error(wrapped) == wrapped["payload"]
    assert _injected_error(direct) == direct
    assert _injected_error({"type": "send", "payload": {"type": "view"}}) is None


def test_card_texture_match_fails_closed_for_ambiguous_and_unmatched_pixels():
    from cocos_card_pixels import CardTexture, match_card_texture

    duplicate = bytes((10, 20, 30, 255))
    templates = [
        CardTexture("KS", 1, 1, duplicate, (0,)),
        CardTexture("7C", 1, 1, duplicate, (0,)),
    ]
    code, detail = match_card_texture(duplicate, 1, 1, templates)
    assert code is None
    assert detail["reason"] == "ambiguous_match"

    code, detail = match_card_texture(bytes((240, 240, 240, 255)), 1, 1, templates)
    assert code is None
    assert detail["reason"] == "mismatch_too_large"


def test_installed_pokerstars_palette_pngs_decode_all_52_card_identities():
    from pathlib import Path
    from cocos_card_pixels import load_card_textures, match_card_texture

    card_dir = Path(r"C:\Program Files (x86)\PokerStars.FR\Gx\table-view\cards\simple\1440\cache")
    if not card_dir.is_dir():
        pytest.skip("PokerStars simple theme is not installed on this machine")
    templates = load_card_textures(card_dir)
    assert len(templates) == 104
    codes = {texture.code for texture in templates}
    assert len(codes) == 52
    for expected in codes:
        texture = next(item for item in templates if item.code == expected)
        code, detail = match_card_texture(texture.rgba, texture.width, texture.height, templates)
        assert code == expected
        assert detail["mismatch"] == 0


def test_hidden_stale_pot_text_does_not_override_visible_pot():
    raw = _raw_preflop_hero_to_act()
    raw["gaps"]["potTexts"] = [
        {"text": "Pot : 25,5 BB", "shown": False},
        {"text": "Pot : 3,5 BB", "shown": True},
    ]
    table = build_table_from_raw(
        raw, hand_id="1", hero_base=319, board_base=266, table_name="Erinome",
    )
    assert table["display_pot"] == 3.5


def test_scene_reader_restarts_pot_from_visible_label_on_a_new_hand():
    from cocos_scene_reader import CocosSceneReader

    reader = CocosSceneReader()
    table = {
        "source": "pokerstars_cocos",
        "table": "Aschera VIII",
        "hand": "ps-Aschera VIII-321-346",
        "hero_tids": [321, 346],
        "display_pot": 3.5,
        "pots": [{"amount": "25.5 BB"}],
        "seat_bets": {"1": {"amount_bb": 11}, "2": {"amount_bb": 11},
                      "3": {"amount_bb": 3.5}},
        "players": {},
        "seats": {},
        "boards": {"normal": []},
        "confidence": {},
    }

    assert reader._apply_position_cache(table)["pots"][0]["amount"] == "3.5 BB"


def test_endeavour_window_title_is_cash_with_blinds():
    from solvia.game_format import SKILLS, detect_format, prompt_format, resolve_format
    from solvia.stats import parse_limit

    title = "Endeavour VII - Hold'em No Limit 0,05 €/0,10 €"
    family, source = resolve_format(title, "auto")
    limit = parse_limit(title)
    assert detect_format(title) == "cash"
    assert (family, source) == ("cash", "table")
    assert prompt_format(family, source, title) == "cash"
    assert SKILLS[family] == "nlhe-cashgame-6max"
    assert limit["small_blind_eur"] == 0.05
    assert limit["big_blind_eur"] == 0.1
    assert limit["nl"] == 10


def test_pot_tracker_builds_the_pot_from_stack_changes():
    from cocos_build_table import advance_pot, player_stacks

    series = [
        ([353, 360], 3, 6.5, {"Marco130862": "100\xa0BB", "508508860": "58,2\xa0BB", "maluisma": "290,1\xa0BB"}, 6.5),
        ([353, 360], 3, 6.1, {"Marco130862": "100\xa0BB", "508508860": "58,2\xa0BB", "maluisma": "288,1\xa0BB"}, 8.5),
        ([353, 360], 4, 9.9, {"Marco130862": "100\xa0BB", "508508860": "56,2\xa0BB", "maluisma": "288,1\xa0BB"}, 10.5),
        ([353, 360], 4, 9.9, {"Marco130862": "100\xa0BB", "508508860": "56,2\xa0BB", "maluisma": "284,2\xa0BB"}, 14.4),
        ([353, 360], 5, 17.2, {"Marco130862": "100\xa0BB", "508508860": "52,3\xa0BB", "maluisma": "284,2\xa0BB"}, 18.3),
        ([354, 333], 0, 1.5, {"Marco130862": "100\xa0BB", "508508860": "51,8\xa0BB", "maluisma": "300,4\xa0BB"}, 1.5),
    ]
    state = None
    pots = []
    for tids, board_n, graphic, stacks, _expected in series:
        state, pot = advance_pot(
            state,
            stacks=player_stacks(stacks),
            graphic=graphic,
            hero_tids=tids,
            board_n=board_n,
        )
        pots.append(pot)
    assert pots == [6.5, 8.5, 10.5, 14.4, 18.3, 1.5]
    assert pots[-1] == 1.5
