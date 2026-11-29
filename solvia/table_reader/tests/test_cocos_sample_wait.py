"""La lecture Cocos s'arrête dès que deux vues sont arrivées."""
import threading
import time

from cocos_live_reader import CocosLiveReader


def test_await_views_returns_before_the_maximum_when_two_arrive():
    reader = CocosLiveReader.__new__(CocosLiveReader)
    reader._lock = threading.Lock()
    reader._rows = []

    def feed():
        time.sleep(0.05)
        with reader._lock:
            reader._rows.append({"payload": {"type": "view", "n": 1}})
            reader._rows.append({"payload": {"type": "view", "n": 2}})

    threading.Thread(target=feed, daemon=True).start()
    started = time.perf_counter()
    rows = reader._await_views(2, 1.2)
    elapsed = time.perf_counter() - started
    views = [row for row in rows if row.get("payload", {}).get("type") == "view"]
    assert len(views) >= 2
    assert elapsed < 0.6


def test_await_views_waits_out_the_maximum_when_nothing_arrives():
    reader = CocosLiveReader.__new__(CocosLiveReader)
    reader._lock = threading.Lock()
    reader._rows = []
    started = time.perf_counter()
    rows = reader._await_views(2, 0.12)
    elapsed = time.perf_counter() - started
    assert rows == []
    assert elapsed >= 0.1
