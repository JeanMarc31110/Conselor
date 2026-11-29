"""Le délai d'un conseil ne bloque pas le conseil suivant."""
import threading
import time

from solvia.advice_cancel import bind, poll_wait, replaced
from solvia.orchestrator import AdvicePump


def test_replaced_calculation_does_not_wait_for_the_deadline():
    event = threading.Event()
    holder = {"epoch": 1}
    bind(holder, 1)

    def bump():
        time.sleep(0.08)
        holder["epoch"] = 2

    threading.Thread(target=bump, daemon=True).start()
    started = time.monotonic()
    try:
        assert poll_wait(event, 5, True) == "replaced"
        assert time.monotonic() - started < 0.6
    finally:
        bind(None, None)


def test_next_advice_starts_while_the_previous_one_is_still_open():
    starts = []

    class Slow:
        def feed(self, payload):
            starts.append((payload, time.monotonic()))
            began = time.monotonic()
            while not replaced() and time.monotonic() - began < 3:
                time.sleep(0.02)
            return {"decision": {"action": "check"}, "hand": payload}

    pump = AdvicePump(Slow(), lambda _item: None)
    try:
        pump.submit({"type": "hero_turn_state", "n": 1})
        deadline = time.monotonic() + 1
        while len(starts) < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert len(starts) == 1
        first = starts[0][1]
        pump.submit({"type": "hero_turn_state", "n": 2})
        deadline = time.monotonic() + 1
        while len(starts) < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert len(starts) == 2
        assert starts[1][1] - first < 0.6
        assert starts[1][0]["n"] == 2
    finally:
        pump.close()


def test_repeated_window_snapshots_do_not_cancel_an_active_advice():
    started = threading.Event()
    finished = threading.Event()
    results = []

    class Slow:
        def feed(self, payload):
            if payload.get("type") == "decision":
                started.set()
                began = time.monotonic()
                while not replaced() and time.monotonic() - began < 0.25:
                    time.sleep(0.005)
                results.append(payload["n"])
                finished.set()
            return None

    pump = AdvicePump(Slow(), lambda _item: None)
    try:
        windows = {"type": "windows", "open": [{"root": "table-a", "table": "PMU A"}]}
        pump.submit(windows)
        pump.submit({"type": "decision", "n": 1})
        assert started.wait(1)
        for _ in range(30):
            pump.submit(dict(windows))
            time.sleep(0.005)
        assert finished.wait(1)
        assert results == [1]
    finally:
        pump.close()


def test_decisions_on_two_tables_are_both_advised_and_hero_done_is_scoped():
    started = []
    finished = threading.Event()
    results = []

    class Slow:
        def feed(self, payload):
            kind = payload.get("type")
            root = payload.get("root")
            if kind == "decision":
                started.append(root)
                began = time.monotonic()
                while not replaced() and time.monotonic() - began < 0.2:
                    time.sleep(0.005)
                return {"type": "advice", "root": root}
            if kind == "hero_done":
                return {"type": "clear", "root": root}
            return None

    def received(item):
        results.append((item["type"], item["root"]))
        if len(results) >= 2:
            finished.set()

    pump = AdvicePump(Slow(), received)
    try:
        pump.submit({"type": "decision", "root": "table-a"})
        deadline = time.monotonic() + 1
        while "table-a" not in started and time.monotonic() < deadline:
            time.sleep(0.005)
        assert "table-a" in started

        pump.submit({"type": "decision", "root": "table-b"})
        pump.submit({"type": "hero_done", "root": "table-a"})
        assert finished.wait(2)
        assert ("advice", "table-a") not in results
        assert ("advice", "table-b") in results
        assert ("clear", "table-a") in results
    finally:
        pump.close()
