"""Acceptance audit using synthetic input; never attaches to PMU."""
import unittest
from unittest.mock import patch

import pytest

pytest.importorskip("live_hud")

from qt_live_reader import QtLiveReader
from live_hud import LiveHUD
from qt_scene_reader import QtSceneReader


class ValidationAudit(unittest.TestCase):
    def update(self, reader, table="table-A"):
        reader._on_message({"type": "send", "payload": {
            "type": "update", "data": {"table": table, "players": {}}
        }}, None)

    def test_no_data_at_start(self):
        self.assertEqual(QtLiveReader().poll(), [])

    def test_two_tables_are_independent(self):
        reader = QtLiveReader()
        self.update(reader, "table-A")
        self.update(reader, "table-B")
        self.assertEqual({x["table"] for x in reader.poll()}, {"table-A", "table-B"})

    def test_close_clears_previous_live_state(self):
        reader = QtLiveReader()
        self.update(reader)
        reader.close()
        self.assertEqual(reader.poll(), [], "Closed reader still exposes old live state")

    def test_probe_error_invalidates_live_state(self):
        reader = QtLiveReader()
        self.update(reader)
        reader._on_message({"type": "error", "description": "probe failed"}, None)
        self.assertEqual(reader.poll(), [], "Probe failure leaves previous data live")

    def test_real_observed_bb_markup_is_readable(self):
        # Format observed in the supplied live probe output, not a numeric mapping.
        self.assertEqual(LiveHUD._strip_markup(
            "1<span>&nbsp;</span>{ref:table_amounts_in_bigblind_txt}"
        ).replace("\u00a0", " "), "1 BB")

    def test_detachment_clears_state_and_rejects_late_updates(self):
        reader = QtLiveReader()
        self.update(reader)
        reader._on_detached("process-terminated")
        self.update(reader)
        self.assertEqual(reader.poll(), [])

    def test_close_clears_state_even_when_unload_fails(self):
        from unittest.mock import Mock
        reader = QtLiveReader()
        self.update(reader)
        reader._script = Mock()
        reader._script.unload.side_effect = RuntimeError("already detached")
        with self.assertRaises(RuntimeError):
            reader.close()
        self.assertEqual(reader.poll(), [])

    def test_gui_no_client_and_hidden_call(self):
        # Real Tk widgets; native attachment explicitly disabled for this test.
        with patch.object(QtSceneReader, "start", side_effect=RuntimeError("client PMU absent")):
            hud = LiveHUD()
        try:
            hud.update_idletasks()
            hud.refresh()
            labels = [hud.canvas.itemcget(item, "text") for item in hud.canvas.find_all()
                      if hud.canvas.type(item) == "text"]
            self.assertIn("Pas de donnée live fiable", labels)
            hud.last_data = [{"table": "Test 123 | Holdem", "table_id": "123", "hand": "7",
                              "seats": {}, "players": {}, "buttons": [{
                                  "action_id": "3", "visible": False, "enabled": True, "amount_bb": "10 BB"}]}]
            hud._draw_current()
            labels = [hud.canvas.itemcget(item, "text") for item in hud.canvas.find_all()
                      if hud.canvas.type(item) == "text"]
            self.assertIn("À PAYER  ?", labels)
            self.assertNotIn("10 BB", labels)
        finally:
            for timer in hud.tk.call("after", "info"):
                hud.after_cancel(timer)
            hud.close()


if __name__ == "__main__":
    unittest.main()
