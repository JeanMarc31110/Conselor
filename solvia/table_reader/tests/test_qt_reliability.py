import json
from pathlib import Path
import unittest
from qt_live_reader import QtLiveReader


class ReliabilityTests(unittest.TestCase):
    def feed(self, reader, data):
        reader._on_message({"payload": {"type": "update", "data": data}}, None)

    def test_real_capture_quarantines_unidentified_hero_table(self):
        path = Path(__file__).parent / "logs/live-validation-20260923-010653-212908.json"
        capture = json.loads(path.read_text(encoding="utf-8"))
        reader = QtLiveReader()
        for table in capture["final_tables"]:
            self.feed(reader, table)
        tables = reader.reliable_tables(now_ms=1790118413200)
        self.assertEqual([t["table_id"] for t in tables], ["560334598"])
        self.assertFalse(any(s.get("hero") for t in tables for s in t["seats"].values()))
        self.assertTrue(all(not t["actions"] for t in tables))
        self.assertEqual(reader.reliable_tables(now_ms=1790118420000), [])

    def test_other_updates_do_not_refresh_old_player_values(self):
        reader = QtLiveReader()
        self.feed(reader, {"table": "Table 123 | Holdem", "players": {
            "hero": {"timestamp": 1, "stack": "100 BB"}},
            "chips": [{"timestamp": 5000, "amount": "1 BB"}]})
        self.assertEqual(reader.reliable_tables(now_ms=5000)[0]["players"], {})

    def test_future_timestamps_are_not_live(self):
        reader = QtLiveReader()
        self.feed(reader, {"table": "Table 123 | Holdem", "chips": [{"timestamp": 10000}]})
        self.assertEqual(reader.reliable_tables(now_ms=5000), [])

    def test_ambiguous_same_id_is_not_merged(self):
        reader = QtLiveReader()
        for name in ("First", "Second"):
            self.feed(reader, {"table": name + " 123 | Holdem", "chips": [{"timestamp": 1000}]})
        self.assertEqual(reader.reliable_tables(now_ms=1000), [])

    def test_queue_is_bounded_and_closed_reader_rejects_updates(self):
        reader = QtLiveReader()
        for i in range(1000):
            self.feed(reader, {"table": "Table 123 | Holdem", "sequence": i})
        self.assertLessEqual(reader._queue.qsize(), 64)
        reader.close()
        self.feed(reader, {"table": "Table 123 | Holdem"})
        self.assertEqual(reader.poll(), [])

    def test_malformed_update_is_ignored(self):
        reader = QtLiveReader()
        self.feed(reader, {"players": {}})
        self.assertEqual(reader.poll(), [])


if __name__ == "__main__":
    unittest.main()
