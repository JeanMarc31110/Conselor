from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TR = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(TR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from cocos_hand_id import (  # noqa: E402
    hh_hand, hh_table_of, live_client_action_buttons, live_client_hand_id,
    live_client_player_slots,
)


def _history_block(
    hand_id: str, *, table: str = "Arosa VIII", hero="Kh 9h",
    board=("Jd", "As", "8h", "Ad", "Kd"),
) -> str:
    flop = " ".join(board[:3])
    return f"""Main PokerStars n°{hand_id} : Hold'em No Limit - 27/11/2026 14:39:47 CET
Table '{table}' 6-max Siège #1 est au bouton.
Distribuées Marco130862 [{hero}]
*** FLOP *** [{flop}]
*** TOURNANT *** [{flop}] [{board[3]}]
*** RIVIÈRE *** [{flop} {board[3]}] [{board[4]}]
*** SYNTHÈSE ***
Pot total 0.21 €
"""


def test_french_hand_history_resolves_table_and_all_board_streets(tmp_path):
    hand_id = "262836078094"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(hand_id), encoding="utf-8"
    )

    hand = hh_hand(hand_id, tmp_path)

    assert hh_table_of(hand_id, tmp_path) == "Arosa VIII"
    assert hand["hero"] == ["KH", "9H"]
    assert hand["board"] == ["JD", "AS", "8H", "AD", "KD"]
    assert hand["complete"] is True


def test_client_log_maps_native_current_hand_to_table_via_history(tmp_path):
    previous_id = "262836078094"
    current_id = "262836123332"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id, hero="Qs Qd", board=("2c", "3c", "4c", "5c", "6c")), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        "THREADID=1 Table { 6538878641 } Hand { 262836078094 }\r\n"
        "THREADID=1 Table { 6538878641 } Hand { 0 }\r\n"
        f"THREADID=1 Table {{ 6538878641 }} Hand {{ {current_id} }}\r\n",
        encoding="utf-8",
    )
    with log.open("a", encoding="utf-8") as stream:
        stream.write(
            f"THREADID=1 View {{ 1 }} Hand {{ {current_id} }} Dictionary {{ Kh, 9h }}\r\n"
            f"THREADID=1 View {{ 1 }} Hand {{ {current_id} }} Board {{ {{ Jd, As, 8h, Ad }} }} initial=0\r\n"
        )

    assert live_client_hand_id(
        "Arosa VIII - Hold'em No Limit 0,01 €/0,02 €",
        hero_cards=["KH", "9H"],
        board_cards=["JD", "AS", "8H", "AD"],
        log_path=log,
        hh_dir=tmp_path,
    ) == (current_id, "6538878641")


def test_native_view_player_slots_decode_dealt_in_once_per_hand(tmp_path):
    previous_id = "262836078094"
    current_id = "262836123332"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        f"Table {{ 6538878641 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 6538878641 }} Hand {{ {current_id} }}\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Type {{ 20,o:0 }} Board {{ 5,0 }} {{}} "
        "Players { 0:Lo+ c0pB - 1:Nn+ - - 2:No+ - - 3:No+ - - 4:No+ - - 5:No+ - - } initial=0\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Type {{ 20,o:0 }} Board {{ 5,0 }} {{}} "
        "Players { 0:Lu+ c0pB c1pB 1:Nn+ - - 2:No+ --pB --pB 3:No+ --pB --pB "
        "4:No+ --pB --pB 5:No+ --pB --pB } initial=0\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Type {{ 20,o:0 }} Board {{ 5,0 }} {{}} "
        "Players { 0:Ln- c0pB c1pB 1:Nn+ - - 2:Nn+ - - 3:Nu+ - - "
        "4:No+ --pB --pB 5:No+ --pB --pB } initial=0\n",
        encoding="utf-8",
    )

    slots = live_client_player_slots("6538878641", current_id, log_path=log)

    assert slots is not None
    assert [slot["dealt_in"] for slot in slots] == [True, False, True, True, True, True]
    assert live_client_player_slots("6538878641", "missing", log_path=log) is None


def test_native_player_slots_follow_status_changes_as_of_cocos_snapshot_time(tmp_path):
    hand_id = "262836123332"
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        "[2026/11/28 10:00:00Z] THREADID=1 Table { 6538878641 } Hand { " + hand_id + " }\n"
        "[2026/11/28 10:00:01Z] THREADID=1 View { 1 } Hand { " + hand_id + " } Type { 20,o:0 } Board { 5,0 } {} "
        "Players { 0:Lo+ c0pB c1pB 1:Nn+ - - 2:No+ --pB --pB 3:No+ --pB --pB "
        "4:No+ --pB --pB 5:No+ --pB --pB } initial=0\n"
        "[2026/11/28 10:00:02Z] THREADID=1 View { 1 } Hand { " + hand_id + " } Type { 20,o:0 } Board { 5,0 } {} "
        "Players { 0:Lo+ c0pB c1pB 1:Nn+ - - 2:No+ --pB --pB 3:No+ --pB --pB "
        "4:No+ --pB --pB 5:No+ --pB --pB } initial=0\n"
        "[2026/11/28 10:00:05Z] THREADID=1 View { 1 } Hand { " + hand_id + " } Type { 20,o:0 } Board { 5,0 } {} "
        "Players { 0:Lo+ c0pB c1pB 1:Nn+ - - 2:Nn+ - - 3:Nu+ - - "
        "4:No+ --pB --pB 5:No+ --pB --pB } initial=0\n",
        encoding="utf-8",
    )

    before_fold = live_client_player_slots(
        "6538878641", hand_id, log_path=log, snapshot_time_ms=1795860004000,
    )
    after_fold = live_client_player_slots(
        "6538878641", hand_id, log_path=log, snapshot_time_ms=1795860006000,
    )
    same_second = live_client_player_slots(
        "6538878641", hand_id, log_path=log, snapshot_time_ms=1795860005500,
    )
    decision_turn = live_client_player_slots(
        "6538878641", hand_id, log_path=log, snapshot_time_ms=1795860005500,
        hero_decision=True,
    )

    assert before_fold[2]["dealt_in"] is True
    assert before_fold[2]["folded"] is False
    assert after_fold[2]["dealt_in"] is True
    assert after_fold[2]["current_state_code"] == "Nn"
    assert after_fold[2]["folded"] is True
    assert after_fold[2]["folded_street"] is None
    assert after_fold[3]["current_state_code"] == "Nu"
    assert after_fold[3]["folded"] is None
    assert same_second[2]["current_state_code"] is None
    assert same_second[2]["folded"] is None
    assert decision_turn[2]["current_state_code"] == "Nn"
    assert decision_turn[2]["folded"] is True


def test_client_log_resolution_rejects_card_mismatch_and_missing_fingerprint(tmp_path):
    previous_id, current_id = "262836078094", "262836123332"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id, hero="Qs Qd", board=("2c", "3c", "4c", "5c", "6c")), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        f"Table {{ 1001 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 1001 }} Hand {{ {current_id} }}\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Dictionary {{ 5c, 6d }}\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Board {{ {{ 9d, Ah, Ac }} }}\n",
        encoding="utf-8",
    )

    assert live_client_hand_id(
        "Arosa VIII", log_path=log, hh_dir=tmp_path
    ) == (None, None)
    assert live_client_hand_id(
        "Arosa VIII", hero_cards=["KH", "9H"], board_cards=["JD", "AS", "8H"],
        log_path=log, hh_dir=tmp_path,
    ) == (None, None)


def test_client_log_uses_unique_visible_fingerprint_when_log_is_ahead(tmp_path):
    previous_id, visible_id, later_id = (
        "262836078094", "262836123332", "262836131127"
    )
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id, hero="Qs Qd", board=("2c", "3c", "4c", "5c", "6c")), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        f"Table {{ 1001 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 1001 }} Hand {{ {visible_id} }}\n"
        f"View {{ 1 }} Hand {{ {visible_id} }} Dictionary {{ Kh, 9h }}\n"
        f"View {{ 1 }} Hand {{ {visible_id} }} Board {{ {{ Jd, As, 8h, Ad, Kd }} }}\n"
        f"Table {{ 1001 }} Hand {{ {later_id} }}\n"
        f"View {{ 1 }} Hand {{ {later_id} }} Dictionary {{ Ac, 5c }}\n"
        f"View {{ 1 }} Hand {{ {later_id} }} Board {{ {{ Ad, Tc, Kd }} }}\n",
        encoding="utf-8",
    )

    assert live_client_hand_id(
        "Arosa VIII", hero_cards=["KH", "9H"],
        board_cards=["JD", "AS", "8H", "AD", "KD"],
        log_path=log, hh_dir=tmp_path,
    ) == (visible_id, "1001")
    assert live_client_hand_id(
        "Arosa VIII", hero_cards=["KH", "9H"], board_cards=["JD", "AS", "8H"],
        log_path=log, hh_dir=tmp_path,
    ) == (visible_id, "1001")


def test_client_log_rejects_reused_fingerprint_as_ambiguous(tmp_path):
    previous_id, first_id, second_id = (
        "262836078094", "262836123332", "262836131127"
    )
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id, hero="Qs Qd", board=("2c", "3c", "4c", "5c", "6c")),
        encoding="utf-8",
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        f"Table {{ 1001 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 1001 }} Hand {{ {first_id} }}\n"
        f"View {{ 1 }} Hand {{ {first_id} }} Dictionary {{ Kh, 9h }}\n"
        f"View {{ 1 }} Hand {{ {first_id} }} Board {{ {{ Jd, As, 8h, Ad, Kd }} }}\n"
        f"Table {{ 1001 }} Hand {{ {second_id} }}\n"
        f"View {{ 1 }} Hand {{ {second_id} }} Dictionary {{ Kh, 9h }}\n"
        f"View {{ 1 }} Hand {{ {second_id} }} Board {{ {{ Jd, As, 8h, Ad, Kd }} }}\n",
        encoding="utf-8",
    )

    assert live_client_hand_id(
        "Arosa VIII", hero_cards=["KH", "9H"],
        board_cards=["JD", "AS", "8H", "AD", "KD"],
        log_path=log, hh_dir=tmp_path,
    ) == (None, None)


def test_client_log_resolution_fails_closed_when_table_mapping_is_ambiguous(tmp_path):
    first_id, second_id = "262836078094", "262836079000"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(first_id) + _history_block(second_id), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        f"Table {{ 1001 }} Hand {{ {first_id} }}\n"
        f"Table {{ 1002 }} Hand {{ {second_id} }}\n",
        encoding="utf-8",
    )

    assert live_client_hand_id(
        "Arosa VIII", log_path=log, hh_dir=tmp_path
    ) == (None, None)


def test_client_log_resolution_fails_closed_for_unmapped_table(tmp_path):
    hand_id = "262836078094"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(hand_id), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(f"Table {{ 1001 }} Hand {{ {hand_id} }}\n", encoding="utf-8")

    assert live_client_hand_id(
        "Different Table", log_path=log, hh_dir=tmp_path
    ) == (None, None)


def test_native_action_buttons_are_live_only_between_confirmed_open_and_clear(tmp_path):
    from datetime import datetime, timezone

    previous_id, current_id = "262836078094", "262836123332"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    start = datetime(2026, 11, 27, 14, 50, 0, tzinfo=timezone.utc)
    t0 = int(start.timestamp() * 1000)
    t3 = t0 + 3000
    log.write_text(
        f"[{start:%Y/%m/%d %H:%M:%S}Z]\n"
        f"Table {{ 1001 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 1001 }} Hand {{ {current_id} }} GameControls Actions {{ {{ F 0, C 2, E 4 }} }}\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Action Buttons: {{ {{ 'Passer', shown }}, {{ 'Suivre', shown }}, {{ 'Relancer à', shown }} }}\n"
        f"[{datetime.fromtimestamp(t3 / 1000, timezone.utc):%Y/%m/%d %H:%M:%S}Z]\n"
        f"Table {{ 1001 }} Hand {{ {current_id} }} Action Complete {{ 0 : msgid=ACT(8),a=F,v=0 }}\n"
        f"Table {{ 1001 }} Hand {{ {current_id} }} GameControls Actions {{ {{}} }}\n",
        encoding="utf-8",
    )

    title = "Arosa VIII - Hold'em No Limit 0,01 €/0,02 €"
    assert live_client_action_buttons(title, t0 - 1, log, tmp_path) == []
    assert live_client_action_buttons(title, t0 + 1500, log, tmp_path) == [
        "Passer", "Suivre", "Relancer à",
    ]
    assert live_client_action_buttons(title, t3, log, tmp_path) == []
    assert live_client_action_buttons(title, t0 + 30_000, log, tmp_path) == []


def test_native_button_labels_without_active_game_controls_are_rejected(tmp_path):
    previous_id, current_id = "262836078094", "262836123332"
    (tmp_path / "HH20261127 Arosa VIII.txt").write_text(
        _history_block(previous_id), encoding="utf-8"
    )
    log = tmp_path / "PokerStars.log.0"
    log.write_text(
        "[2026/11/27 14:50:00Z]\n"
        f"Table {{ 1001 }} Hand {{ {previous_id} }}\n"
        f"Table {{ 1001 }} Hand {{ {current_id} }}\n"
        f"View {{ 1 }} Hand {{ {current_id} }} Action Buttons: {{ {{ 'Passer', shown }} }}\n",
        encoding="utf-8",
    )

    assert live_client_action_buttons(
        "Arosa VIII", 1_795_791_001_000, log, tmp_path
    ) == []
