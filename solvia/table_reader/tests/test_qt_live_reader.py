import unittest

from qt_live_reader import QtLiveReader


class QtLiveReaderTests(unittest.TestCase):
    def test_poll_keeps_tables_separate_and_returns_copy(self):
        reader = QtLiveReader()
        reader._latest = {
            "Table A 1": {"table": "Table A 1", "players": {"a": {"name": "A"}}},
            "Table B 2": {"table": "Table B 2", "players": {"b": {"name": "B"}}},
        }
        result = reader.poll()
        self.assertEqual({item["table"] for item in result}, {"Table A 1", "Table B 2"})
        result[0]["players"].clear()
        self.assertTrue(all(item["players"] for item in reader.poll()))

    def test_reader_has_no_xml_or_tempdata_dependency(self):
        reader = QtLiveReader()
        self.assertIsNone(reader._session)
        self.assertEqual(reader.poll(), [])


if __name__ == "__main__":
    unittest.main()
