"""scheduling_hint: present in the probe source when enabled and kept verbatim by the recorder."""
import io, json, sys, types
sys.modules.setdefault("frida", types.ModuleType("frida"))
import record_session
from qt_scene_probe import build_source


def test_hint_only_with_option():
    assert "scheduling_hint" in build_source({"POKERLIVE_SNAPSHOT_HERO_PRIORITY": "1"})
    assert "scheduling_hint" not in build_source({})


def test_recorder_keeps_scheduling_hint():
    cls = next(v for v in vars(record_session).values() if isinstance(v, type) and hasattr(v, "record_message"))
    rec = cls.__new__(cls)
    import threading
    rec._lock, rec.output, rec.bytes_written, rec.max_bytes = threading.Lock(), io.StringIO(), 0, 10**9
    rec.stop_event, rec.snapshots, rec.clock = threading.Event(), 0, lambda: 1.0
    hint = {"hero_response_before_snapshot": True, "scan_started_ms": 5, "scan_duration_ms": 2}
    assert rec.record_message({"type": "send", "payload": {"type": "snapshot", "root": "r", "scheduling_hint": hint}})
    assert json.loads(rec.output.getvalue())["payload"]["scheduling_hint"] == hint
