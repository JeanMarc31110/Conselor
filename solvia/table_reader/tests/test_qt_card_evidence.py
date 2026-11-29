"""Real captured notifications plus explicitly synthetic rejection cases."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import pytest

pytest.importorskip("live_hud")

from qt_card_evidence import VERIFIED_ASSETS, classify_observation
from qt_live_reader import QtLiveReader
from live_hud import LiveHUD
from qt_scene_reader import QtSceneReader

ROOT = Path(__file__).parent


def captured_events(name):
    records = json.loads((ROOT / "logs" / name).read_text(encoding="utf-8"))
    return [record["message"].get("payload", {}) for record in records]


class CardEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = captured_events("visible-cards-20260923-175122.json")
        cls.hero = next(event for event in cls.events
                       if classify_observation(event).get("kind") == "hero_card_observation")

    def test_52_real_extracted_resources_cover_only_verified_theme(self):
        manifest = json.loads((ROOT / "logs/qt-resources-20260923-174708/manifest.json").read_text())
        self.assertEqual(len(manifest), 52)
        self.assertEqual({"qrc" + entry["path"] for entry in manifest}, set(VERIFIED_ASSETS))
        self.assertEqual(len(set(VERIFIED_ASSETS.values())), 52)
        for entry in manifest:
            path = ROOT / "logs/qt-resources-20260923-174708" / Path(entry["copy"]).name
            self.assertEqual(path.stat().st_size, entry["size"])
            self.assertTrue(path.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a")))

    def test_real_three_deals_and_header_ids_without_invented_join(self):
        decoded = [classify_observation(event) for event in self.events]
        heroes = [value for value in decoded if value.get("kind") == "hero_card_observation"]
        self.assertEqual([value["card"] for value in heroes], ["8S", "6D", "5D", "KH", "9H", "2S"])
        self.assertEqual({value["table_id"] for value in heroes}, {"560234324"})
        self.assertEqual({value["seat"] for value in heroes}, {"5"})
        self.assertTrue(all(value["hand_id"] is None for value in heroes))
        self.assertTrue(all(value["confidence"]["current_hand"] == "unknown" for value in heroes))
        headers = [value["observed_hand_id"] for value in decoded if value.get("kind") == "hand_label"]
        self.assertEqual(len(headers), 3)
        self.assertEqual(headers[:2], ["9101709037", "9101709896"])

    def test_real_hidden_cards_rejected_not_assumed_folded(self):
        hidden = [event for event in self.events if event.get("title") and event.get("asset")
                  and any(node.get("visible") == "false" for node in event.get("chain", []))]
        self.assertEqual(len(hidden), 4)
        for event in hidden:
            result = classify_observation(event)
            self.assertFalse(result["accepted"])
            self.assertNotIn("folded", result)

    def test_real_orphaned_board_and_role_notifications_rejected(self):
        events = captured_events("visible-cards-20260923-074105.json")
        selected = [event for event in events if event.get("type") == "role" or
                    any(node.get("name") == "commonCard-1" for node in event.get("chain", []))]
        self.assertGreater(len(selected), 10)
        self.assertTrue(all(not classify_observation(event)["accepted"] for event in selected))

    def test_replayer_other_player_and_conflicting_owner_rejected(self):
        for field, value in (("replayer", "true"), ("replayer", ""), ("hero", "false")):
            event = copy.deepcopy(self.hero)
            for node in event["chain"]:
                if node.get("seat"):
                    node["seat"][field] = value
            self.assertFalse(classify_observation(event)["accepted"])
        event = copy.deepcopy(self.hero)
        next(node["seat"] for node in event["chain"] if node.get("seat"))["seat"] = "999"
        self.assertFalse(classify_observation(event)["accepted"])

    def test_unknown_theme_missing_title_and_hidden_ancestor_rejected(self):
        for changes in ({"asset": "qrc:/Images/4c_99_s8"}, {"title": ""}, {"chain": []}):
            self.assertFalse(classify_observation({**self.hero, **changes})["accepted"])
        event = copy.deepcopy(self.hero)
        event["chain"][-1]["visible"] = "false"
        self.assertFalse(classify_observation(event)["accepted"])


class PotDisplayTests(unittest.TestCase):
    def test_real_tk_complete_pot_not_partial_and_unknown_flags(self):
        # Each GUI test owns its Tcl interpreter in a separate process.
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "test_qt_card_evidence.PotDisplayTests.check_render"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def check_render(self):
        with patch.object(QtSceneReader, "start", side_effect=RuntimeError("disabled in test")):
            hud = LiveHUD()
        try:
            hud.update_idletasks()
            complete = {"source_class": "CCompletePotData", "amount": "12 BB",
                        "complete_amount": "0,24 €", "show_bb": "true", "switch_bb": "true"}
            partial = {"source_class": "CPotsData", "amount": "999 BB"}
            for pots, expected in (([complete, partial], "12 BB"),
                                   ([{**complete, "show_bb": "false"}, partial], "0,24 €"),
                                   ([{**complete, "switch_bb": ""}], "inconnu"),
                                   ([partial], "inconnu"),
                                   ([complete, complete], "inconnu")):
                hud.last_data = [{"table": "Test 123 | Holdem", "table_id": "123", "hand": "7",
                                  "pots": pots, "seats": {}, "players": {}}]
                hud._draw_current()
                labels = [hud.canvas.itemcget(item, "text") for item in hud.canvas.find_all()
                          if hud.canvas.type(item) == "text"]
                self.assertIn("POT  " + ("?" if expected == "inconnu" else expected), labels)
                self.assertFalse(any("999" in label for label in labels))
        finally:
            for timer in hud.tk.call("after", "info"):
                hud.after_cancel(timer)
            hud.close()


if __name__ == "__main__":
    unittest.main()
