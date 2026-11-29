"""Tests SYNTHETIC for raw session recording; no Frida or client is used."""
import io
import json
import threading
from pathlib import Path

from datetime import datetime

from record_session import SessionRecorder, capture_basename, run_session


def test_pokerstars_capture_keeps_card_read_and_confidence_on_each_snapshot(monkeypatch):
    import sys
    import types
    import record_session as recording

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None

        def set_table_callback(self, callback):
            self.callback = callback

        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: False
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)
    output = io.StringIO()
    recorder = SessionRecorder(output)
    reader = recording._recording_cocos_reader(recorder)
    table = {
        "root": "root-1", "table": "Table", "table_id": "id-1", "hand": "hand-1",
        "timestamp": 10, "hero_cards": ["9S", "QS"],
        "boards": {"normal": ["9S", "QS", "3C"]},
        "confidence": {"hero_cards": "confirmed", "board": "confirmed"},
        "seats": {"2": {"name": "Villain", "stack": 42.0}},
        "display_pot": 7.5,
        "seat_bets": {"2": 3.0},
        "buttons": [{"action_id": "call", "visible": True}],
        "action_history": [{"action": "BET", "amount": 3.0}],
        "cocos_raw": {"signals": {"seats": [{"seat": 2, "name": "Villain"}]}},
        "card_read_debug": {"board_resources": [{"resourceName": "cache/3o.png"}]},
    }
    reader._record_table(table)
    payload = json.loads(output.getvalue())['payload']
    assert payload["state"] == table
    assert payload["cocos_raw"] == table["cocos_raw"]
    assert payload["card_read"] == {
        "hero_cards": ["9S", "QS"],
        "board": ["9S", "QS", "3C"],
        "confidence": {"hero_cards": "confirmed", "board": "confirmed"},
        "reader_debug": {"board_resources": [{"resourceName": "cache/3o.png"}]},
    }


def test_pokerstars_emits_hero_done_on_first_snapshot_after_action():
    import io
    import json
    import record_session as recording

    decisions = io.StringIO()
    recorder = recording.SessionRecorder(io.StringIO(), decisions=decisions)
    reader = recording._recording_cocos_reader(recorder)
    table = {
        "root": "0xa0608",
        "table": "Aschera VIII - Hold'em No Limit 0,01 €/0,02 €",
        "hand": "ps-aschera",
    }
    reader._armed["0xa0608"] = "ps-aschera"
    reader._record_table(table)
    event = json.loads(decisions.getvalue().strip().splitlines()[-1])
    assert event["type"] == "hero_done"
    assert event["table"] == table["table"]
    assert reader._armed == {}


def test_each_room_gets_its_own_capture_name():
    moment = datetime(2026, 11, 26, 20, 36, 34, 123456)
    assert capture_basename(moment, "pokerstars") == "session-20261126-203634-123456-pokerstars"
    assert capture_basename(moment, "pmu") == "session-20261126-203634-123456-pmu"
    assert capture_basename(moment, "pokerstars") != capture_basename(moment, "pmu")


def test_SYNTHETIC_writes_raw_snapshot_and_native_messages_with_receive_time():
    stream = io.StringIO()
    recorder = SessionRecorder(stream, clock=lambda: "2030-01-02T03:04:05+00:00")
    payloads = [
        {"type": "snapshot", "root": "synthetic-root", "records": []},
        {"type": "native_action_insert", "sequence": 1},
        {"type": "native_action_amount", "sequence": 2},
    ]
    for payload in payloads:
        assert recorder.record_message({"type": "send", "payload": payload})
    rows = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [row["payload"] for row in rows] == payloads
    assert all(row["received_at"] == "2030-01-02T03:04:05+00:00" for row in rows)
    assert recorder.snapshots == 1


def test_SYNTHETIC_ignores_unrelated_messages_and_stops_at_size_guard():
    stream = io.StringIO()
    stop_event = threading.Event()
    recorder = SessionRecorder(stream, stop_event, max_bytes=1, clock=lambda: "now")
    assert not recorder.record_message({"type": "send", "payload": {"type": "other"}})
    assert not recorder.record_message({"type": "send", "payload": {"type": "snapshot"}})
    assert stop_event.is_set()
    assert stream.getvalue() == ""


def test_SYNTHETIC_fake_reader_detach_stops_session_and_closes(tmp_path):
    class FakeReader:
        closed = False

        def start(self):
            self.error = "synthetic detach"

        def close(self):
            self.closed = True

    fake = FakeReader()
    output, snapshots = run_session(lambda: fake, tmp_path, interval=0.01)
    assert output.parent == Path(tmp_path)
    assert output.name.startswith("session-") and output.suffix == ".jsonl"
    assert snapshots == 0
    assert fake.closed


def test_SYNTHETIC_recording_reader_counts_distinct_hero_turn_states(monkeypatch):
    import sys
    import types
    monkeypatch.setenv("SOLVIA_SITE", "pmu")

    class FakeQtSceneReader:
        def __init__(self):
            self._latest = {}
            self.error = None

        def _on_message(self, message, _data):
            payload = message.get("payload", {})
            if payload.get("type") == "snapshot":
                self._latest[payload["root"]] = payload["table"]

        def _on_detached(self, *_args):
            pass

        def close(self):
            pass

    module = types.ModuleType("qt_scene_reader")
    module.QtSceneReader = FakeQtSceneReader
    module.hero_to_act = lambda table: table.get("hero_turn") is True
    monkeypatch.setitem(sys.modules, "qt_scene_reader", module)
    from record_session import SessionRecorder, _recording_reader

    recorder = SessionRecorder(io.StringIO())
    reader = _recording_reader(recorder)
    states = [
        ("root-a", "hand-1", "3"),
        ("root-a", "hand-1", "3"),  # repeated snapshot, same response buttons
        ("root-a", "hand-1", "4"),  # distinct response-button state
        ("root-b", "hand-1", "3"),  # other table root
    ]
    states = [s for s in states for _ in (0, 1)]  # confirmation sur 2 snapshots
    for root, hand, action in states:
        table = {"hand": hand, "hero_turn": True, "buttons": [
            {"action_id": action, "visible": True, "enabled": True}]}
        reader._on_message({"type": "send", "payload": {
            "type": "snapshot", "root": root, "table": table}}, None)
    assert recorder.hero_to_act_count == 3


def test_SYNTHETIC_prefold_skipped_and_fold_emits_hero_done(monkeypatch):
    import sys, types
    monkeypatch.setenv("SOLVIA_SITE", "pmu")
    class FakeQtSceneReader:
        def __init__(self):
            self._latest = {}
            self.error = None
        def _on_message(self, message, _data):
            payload = message.get("payload", {})
            if payload.get("type") == "snapshot":
                self._latest[payload["root"]] = payload["table"]
        def _on_detached(self, *_args):
            pass
        def close(self):
            pass
    module = types.ModuleType("qt_scene_reader")
    module.QtSceneReader = FakeQtSceneReader
    module.hero_to_act = lambda table: table.get("hero_turn") is True
    monkeypatch.setitem(sys.modules, "qt_scene_reader", module)
    from record_session import SessionRecorder, _recording_reader
    out = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=out)
    reader = _recording_reader(recorder)
    def snap(hand, turn):
        table = {"hand": hand, "hero_turn": turn, "buttons": [
            {"action_id": "3", "visible": True, "enabled": True}]}
        reader._on_message({"type": "send", "payload": {
            "type": "snapshot", "root": "r", "table": table}}, None)
    snap("h1", True); snap("h1", False)          # pre-fold : un seul snapshot
    assert '"decision"' not in out.getvalue()
    snap("h2", True); snap("h2", True); snap("h2", False)
    text = out.getvalue()
    assert text.count('"type": "decision"') == 1
    assert '"hero_done"' in text


def test_SYNTHETIC_pmu_fold_emits_hero_done_and_new_hand_emits_hand_end(monkeypatch):
    import sys, types
    import site_detect
    monkeypatch.setattr(site_detect, "resolve_site", lambda **_kwargs: site_detect.SITE_PMU)

    class FakeQtSceneReader:
        def __init__(self):
            self._latest = {}
            self.error = None
        def _on_message(self, message, _data):
            payload = message.get("payload", {})
            if payload.get("type") == "snapshot":
                self._latest[payload["root"]] = payload["table"]
        def _on_detached(self, *_args):
            pass
        def close(self):
            pass

    module = types.ModuleType("qt_scene_reader")
    module.QtSceneReader = FakeQtSceneReader
    module.hero_to_act = lambda table: table.get("hero_turn") is True
    monkeypatch.setitem(sys.modules, "qt_scene_reader", module)
    from record_session import SessionRecorder, _recording_reader
    out = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=out)
    reader = _recording_reader(recorder)

    def snap(hand, turn):
        table = {"hand": hand, "hero_turn": turn, "buttons": [
            {"action_id": "3", "visible": True, "enabled": True}]}
        reader._on_message({"type": "send", "payload": {
            "type": "snapshot", "root": "r", "table": table}}, None)

    snap("h1", True)
    snap("h1", True)
    snap("h1", False)
    snap("h2", True)
    text = out.getvalue()
    assert text.count('"type": "decision"') == 1
    assert '"type": "hero_done"' in text
    assert '"type": "hand_end"' in text
    assert '"hand": "h1"' in text


def test_SYNTHETIC_same_buttons_on_next_street_is_new_decision():
    from record_session import SessionRecorder
    recorder = SessionRecorder(io.StringIO())
    buttons = [{"action_id": "3", "visible": True, "enabled": True}]
    flop = {"hand": "h", "buttons": buttons, "boards": {"normal": ["AS", "KD", "2C"]}}
    turn = {"hand": "h", "buttons": buttons, "boards": {"normal": ["AS", "KD", "2C", "7H"]}}
    assert recorder.record_hero_to_act("r", flop) is True
    assert recorder.record_hero_to_act("r", flop) is False
    assert recorder.record_hero_to_act("r", turn) is True


def test_same_street_raise_is_a_new_decision_even_when_buttons_do_not_change():
    recorder = SessionRecorder(io.StringIO())
    table = {
        "hand": "hand-1",
        "boards": {"normal": ["AS", "KD", "2C"]},
        "buttons": [{"action_id": "3", "visible": True, "enabled": True}],
        "actions": [],
        "action_history": [],
        "seat_bets": {"2": {"amount_bb": 4.0}},
        "pots": [{"amount": "8 BB"}],
        "stars_facing": {"call_more": 4.0},
    }
    assert recorder.record_hero_to_act("r", table) is True
    assert recorder.record_hero_to_act("r", table) is False
    raised = dict(table)
    raised["seat_bets"] = {"2": {"amount_bb": 12.0}}
    raised["pots"] = [{"amount": "16 BB"}]
    raised["stars_facing"] = {"call_more": 12.0}
    raised["actions"] = [{"street": "flop", "seat": "2", "action": "RAISE", "total_bb": 12.0}]
    assert recorder.record_hero_to_act("r", raised) is True


def test_cocos_slider_sizing_does_not_block_or_duplicate_the_same_decision(monkeypatch):
    import copy
    import sys
    import types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: True
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    first = {
        "root": "r", "table": "Table", "hand": "h1", "source": "pokerstars_cocos",
        "timestamp": 1, "buttons": [
            {"action_id": "3", "visible": True, "enabled": True, "text": "Check"},
            {"action_id": "4", "visible": True, "enabled": True,
             "text": "Relancer à 2 BB"},
        ],
        "boards": {"normal": []}, "action_history": [], "actions": [],
        "seat_bets": {"5": {"amount_bb": 1.0}, "9": {"amount_bb": 1.0}},
        "pots": [{"amount": "2.5 BB"}],
        "stars_facing": {"call_more": 0.0, "raise_to": 2.0, "can_check": True,
                          "facing": 1.0, "hero_seat": "5", "consistent": True},
    }
    changed_slider = copy.deepcopy(first)
    changed_slider["timestamp"] = 2
    changed_slider["buttons"][1]["text"] = "Relancer à 4 BB"
    changed_slider["stars_facing"]["raise_to"] = 4.0
    reader._record_table(first)
    reader._record_table(changed_slider)

    changed_again = copy.deepcopy(changed_slider)
    changed_again["timestamp"] = 3
    changed_again["buttons"][1]["text"] = "Relancer à 5 BB"
    changed_again["stars_facing"]["raise_to"] = 5.0
    reader._record_table(changed_again)

    raised = copy.deepcopy(changed_again)
    raised["timestamp"] = 4
    raised["seat_bets"]["9"]["amount_bb"] = 3.0
    raised["pots"] = [{"amount": "4.5 BB"}]
    raised["action_history"] = [{"street": "preflop", "seat": "9",
                                 "action": "RAISE", "total_bb": 3.0}]
    raised["stars_facing"].update({"call_more": 2.0, "facing": 3.0})
    raised_again = copy.deepcopy(raised)
    raised_again["timestamp"] = 5
    reader._record_table(raised)
    reader._record_table(raised_again)

    events = [json.loads(line) for line in decisions.getvalue().splitlines()]
    turns = [event for event in events if event.get("type") == "hero_turn_state"]
    assert len(turns) == 2
    assert turns[0]["state"]["stars_facing"]["raise_to"] == 4.0
    assert turns[1]["state"]["stars_facing"]["call_more"] == 2.0


def test_cocos_native_confirmed_action_emits_on_first_snapshot_without_duplicate(monkeypatch):
    import sys
    import types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: True
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    table = {
        "root": "0x9108b0", "table": "Finsen VIII", "hand": "h-9",
        "source": "pokerstars_cocos", "timestamp": 10,
        "action_buttons_source": "pokerstars_client_log+cocos_visible_widget",
        "buttons": [
            {"action_id": "0", "visible": True, "enabled": True, "text": "Passer"},
            {"action_id": "3", "visible": True, "enabled": True, "text": "Suivre 3 BB"},
            {"action_id": "4", "visible": True, "enabled": True, "text": "Relancer à 5 BB"},
        ],
        "boards": {"normal": []}, "action_history": [], "actions": [],
        "seat_bets": {"4": {"amount_bb": 3.0}, "5": {"amount_bb": 0.0}},
        "pots": [{"amount": "4.5 BB"}],
        "stars_facing": {
            "call_more": 3.0, "raise_to": 5.0, "can_check": False,
            "facing": 3.0, "hero_seat": "5", "consistent": True,
        },
        "hero_cards": ["KC", "QS"],
    }

    reader._record_table(table)
    reader._record_table(table)

    rows = [json.loads(line) for line in decisions.getvalue().splitlines()]
    turns = [row for row in rows if row.get("type") == "hero_turn_state"]
    assert len(turns) == 1
    assert turns[0]["state"]["hero_cards"] == ["KC", "QS"]
    assert turns[0]["state"]["stars_facing"]["call_more"] == 3.0


def test_cocos_visual_tournament_action_bar_emits_after_stable_second_snapshot(monkeypatch):
    import sys
    import types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: True
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    table = {
        "root": "0xTOURNEY", "table": "Phoenix - Tournoi 4048686891 Table 5",
        "hand": "ps-table5-9", "source": "pokerstars_cocos", "timestamp": 100,
        "action_buttons_source": "cocos_visible_action_bar",
        "buttons": [
            {"action_id": "0", "visible": True, "enabled": True, "text": "Passer"},
            {"action_id": "3", "visible": True, "enabled": True, "text": "Suivre 1 BB"},
            {"action_id": "4", "visible": True, "enabled": True, "text": "Relancer à 3 BB"},
        ],
        "boards": {"normal": []}, "action_history": [], "actions": [],
        "seat_bets": {"9": {"amount_bb": 2.0}, "10": {"amount_bb": 2.0}},
        "pots": [{"amount": "5.98 BB"}],
        "stars_facing": {
            "call_more": 1.0, "raise_to": 3.0, "can_check": False,
            "facing": 2.0, "hero_seat": "5", "consistent": True,
        },
        "hero_cards": ["AC", "TC"],
    }

    reader._record_table(table)
    assert '"type": "hero_turn_state"' not in decisions.getvalue()
    table["timestamp"] += 500
    reader._record_table(table)
    reader._record_table(table)

    rows = [json.loads(line) for line in decisions.getvalue().splitlines()]
    turns = [row for row in rows if row.get("type") == "hero_turn_state"]
    assert len(turns) == 1
    assert turns[0]["state"]["hero_cards"] == ["AC", "TC"]
    assert turns[0]["state"]["stars_facing"]["call_more"] == 1.0


def test_cocos_inconsistent_native_buttons_still_wait_for_confirmation(monkeypatch):
    import sys
    import types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: True
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    table = {
        "root": "r", "table": "Table", "hand": "h1",
        "source": "pokerstars_cocos", "timestamp": 10,
        "action_buttons_source": "pokerstars_client_log+cocos_visible_widget",
        "buttons": [{"action_id": "3", "visible": True, "enabled": True}],
        "boards": {"normal": []}, "action_history": [], "actions": [],
        "seat_bets": {}, "pots": [],
        "stars_facing": {"call_more": 3.0, "consistent": False},
    }

    reader._record_table(table)
    assert '"type": "hero_turn_state"' not in decisions.getvalue()
    table["timestamp"] = 20
    reader._record_table(table)
    assert decisions.getvalue().count('"type": "hero_turn_state"') == 1


def test_decision_record_is_frozen_when_later_snapshots_mutate():
    out = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=out)
    table = {"hand": "h1", "actions": [{"action": "BET", "total_bb": 2.0}]}
    recorder.record_decision("r", table)
    table["actions"][0]["total_bb"] = 99.0
    saved = json.loads(out.getvalue())
    assert saved["state"]["actions"][0]["total_bb"] == 2.0


def test_cocos_hand_end_is_recorded_when_next_hand_starts_before_hero_turn(monkeypatch):
    import sys, types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: False
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    reader._record_table({"root": "r", "hand": "h1", "source": "pokerstars_cocos"})
    reader._record_table({"root": "r", "hand": "h2", "source": "pokerstars_cocos"})
    events = [json.loads(line) for line in decisions.getvalue().splitlines()]
    assert any(event.get("type") == "hand_end" and event.get("hand") == "h1" for event in events)


def test_cocos_sends_each_stable_hero_turn_state_even_when_confidence_is_low(monkeypatch):
    import sys, types
    import record_session as rs

    class FakeCocosSceneReader:
        def __init__(self):
            self.callback = None
        def set_table_callback(self, callback):
            self.callback = callback
        def close(self):
            pass

    module = types.ModuleType("cocos_scene_reader")
    module.CocosSceneReader = FakeCocosSceneReader
    module.hero_to_act = lambda _table: True
    monkeypatch.setitem(sys.modules, "cocos_scene_reader", module)

    decisions = io.StringIO()
    recorder = SessionRecorder(io.StringIO(), decisions=decisions)
    reader = rs._recording_cocos_reader(recorder)
    table = {
        "root": "r", "table": "Table", "hand": "h1", "source": "pokerstars_cocos",
        "timestamp": 1, "confidence": {"hero_cards": "unknown"},
        "hero_cards": None, "boards": {"normal": ["AS", "KD", "2C"]},
        "action_history": [], "actions": [],
        "seat_bets": {"2": {"amount_bb": 4.0}}, "pots": [{"amount": "8 BB"}],
        "stars_facing": {"call_more": 4.0},
        "buttons": [{"action_id": "3", "visible": True, "enabled": True}],
    }

    reader._record_table(table)  # premier frame stable
    reader._record_table(table)  # capture l'état avant de parler
    later = dict(table)
    later["actions"] = [{"street": "flop", "seat": "2", "action": "RAISE", "total_bb": 12.0}]
    later["seat_bets"] = {"2": {"amount_bb": 12.0}}
    later["pots"] = [{"amount": "16 BB"}]
    later["stars_facing"] = {"call_more": 12.0}
    reader._record_table(later)
    reader._record_table(later)

    events = [json.loads(line) for line in decisions.getvalue().splitlines()]
    turns = [event for event in events if event.get("type") == "hero_turn_state"]
    assert len(turns) == 2
    assert turns[0]["quality"]["confidence"]["hero_cards"] == "unknown"
    assert turns[0]["quality"]["reader_filtered"] is False
    assert turns[0]["state"]["stars_facing"]["call_more"] == 4.0
    assert turns[1]["state"]["stars_facing"]["call_more"] == 12.0
    assert not any(event.get("type") == "decision" for event in events)


def test_SYNTHETIC_transient_abstain_waits_then_emits(monkeypatch):
    import record_session as rs
    class FakeAbstain(ValueError):
        pass
    calls = {"n": 0}
    class FakeSpot:
        Abstain = FakeAbstain
        @staticmethod
        def build_spot(table):
            if not table.get("positions_ok"):
                raise FakeAbstain("positions non confirmees")
            return {}
    monkeypatch.setattr(rs, "_SPOT", FakeSpot)
    assert rs._spot_ready({"timestamp": 1000, "positions_ok": True}, 1000) is True
    assert rs._spot_ready({"timestamp": 1300}, 1000) is False      # on attend
    assert rs._spot_ready({"timestamp": 1000 + rs.SPOT_WAIT_MS}, 1000) is True  # puis on emet


def test_SYNTHETIC_first_hand_cards_confirmed_after_stable_streak():
    from qt_scene_reader import QtSceneReader, FIRST_HAND_CONFIRM_MS
    reader = QtSceneReader.__new__(QtSceneReader)
    reader._hero_card_observations = {}
    def table(ts):
        return {"root": "r", "table_id": "t", "hand": "h1", "timestamp": ts,
                "hero_cards": ["AS", "KD"], "hero_folded": False,
                "confidence": {"hero_cards": "observed"}}
    first = table(0); reader._remember_hero_cards(first)
    assert first["confidence"]["hero_cards"] == "unknown"
    early = table(500); reader._remember_hero_cards(early)
    assert early["confidence"]["hero_cards"] == "unknown"
    late = table(FIRST_HAND_CONFIRM_MS); reader._remember_hero_cards(late)
    assert late["confidence"]["hero_cards"] == "confirmed"
    assert late["hero_cards"] == ["AS", "KD"]


def test_concurrent_decision_events_are_written_as_complete_jsonl_records():
    import time

    class SplitWriteBuffer:
        def __init__(self):
            self.parts = []

        def write(self, value):
            midpoint = len(value) // 2
            self.parts.append(value[:midpoint])
            time.sleep(0.0005)
            self.parts.append(value[midpoint:])

        def flush(self):
            pass

    output = SplitWriteBuffer()
    recorder = SessionRecorder(io.StringIO(), decisions=output)
    start = threading.Barrier(3)

    def write_turn_states():
        start.wait()
        for index in range(30):
            recorder.record_hero_turn_state(
                "root", {"hand": f"hand-{index}", "timestamp": index},
                {"reader_filtered": False},
            )

    def write_lifecycle_events():
        start.wait()
        for index in range(30):
            recorder.note_side({"type": "hero_done", "root": "root", "hand": f"hand-{index}"})

    threads = [threading.Thread(target=write_turn_states),
               threading.Thread(target=write_lifecycle_events)]
    for thread in threads:
        thread.start()
    start.wait()
    for thread in threads:
        thread.join(timeout=5)

    lines = "".join(output.parts).splitlines()
    assert len(lines) == 60
    payloads = [json.loads(line) for line in lines]
    assert sum(item["type"] == "hero_turn_state" for item in payloads) == 30
    assert sum(item["type"] == "hero_done" for item in payloads) == 30


def test_concurrent_decision_events_are_written_as_complete_jsonl_records():
    import time

    class SplitWriteBuffer:
        def __init__(self):
            self.parts = []

        def write(self, value):
            midpoint = len(value) // 2
            self.parts.append(value[:midpoint])
            time.sleep(0.0005)
            self.parts.append(value[midpoint:])

        def flush(self):
            pass

    output = SplitWriteBuffer()
    recorder = SessionRecorder(io.StringIO(), decisions=output)
    start = threading.Barrier(3)

    def write_turn_states():
        start.wait()
        for index in range(30):
            recorder.record_hero_turn_state(
                "root", {"hand": f"hand-{index}", "timestamp": index},
                {"reader_filtered": False},
            )

    def write_lifecycle_events():
        start.wait()
        for index in range(30):
            recorder.note_side({"type": "hero_done", "root": "root", "hand": f"hand-{index}"})

    threads = [threading.Thread(target=write_turn_states),
               threading.Thread(target=write_lifecycle_events)]
    for thread in threads:
        thread.start()
    start.wait()
    for thread in threads:
        thread.join(timeout=5)

    lines = "".join(output.parts).splitlines()
    assert len(lines) == 60
    payloads = [json.loads(line) for line in lines]
    assert sum(item["type"] == "hero_turn_state" for item in payloads) == 30
    assert sum(item["type"] == "hero_done" for item in payloads) == 30
