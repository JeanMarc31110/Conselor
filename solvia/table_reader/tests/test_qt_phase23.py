"""Phase 23 regression checks; all mutations below are explicitly SYNTHETIC."""
import copy
import json
from pathlib import Path
import unittest

from qt_scene_reader import QtSceneReader, decode_scene

ROOT = Path(__file__).parent


def saved_snapshots(filename):
    payload = json.loads((ROOT / "logs" / filename).read_text(encoding="utf-8"))
    return [event["message"]["payload"] for event in payload.get("events", [])
            if event.get("message", {}).get("payload", {}).get("type") == "snapshot"]


class Phase23SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = saved_snapshots("tree-snapshot-20260923-234613.json")
        cls.transitions = saved_snapshots("tree-snapshot-20260925-012032.json")

    def test_saved_snapshot_decode_only_observes_hero_cards(self):
        table = decode_scene(self.cards[0])
        self.assertEqual(table["confidence"]["hero_cards"], "observed")
        self.assertEqual(len(table["hero_cards"]), 2)

    def test_reader_confirms_new_hand_after_same_pair_repeats_and_prior_differs(self):
        reader = QtSceneReader()
        folded, first, repeat = self.transitions[76:79]
        reader._on_message({"payload": folded}, None)
        reader._on_message({"payload": first}, None)
        self.assertIsNone(reader.poll()[0]["hero_cards"])
        reader._on_message({"payload": repeat}, None)
        table = reader.poll()[0]
        self.assertEqual(table["hero_cards"], ["7C", "JC"])
        self.assertEqual(table["confidence"]["hero_cards"], "confirmed")

    def test_SYNTHETIC_card_assets_appearing_after_hand_id_are_promoted(self):
        reader = QtSceneReader()
        without_cards = copy.deepcopy(self.cards[0])
        without_cards["records"] = [record for record in without_cards["records"]
                                    if record.get("type") != "card"]
        with_cards = copy.deepcopy(self.cards[1])
        with_cards["root"] = without_cards["root"]
        with_cards["table"] = without_cards["table"]
        # SYNTHETIC mutation preserves one hand identity and advances time.
        with_cards["timestamp"] = without_cards["timestamp"] + 10
        reader._on_message({"payload": without_cards}, None)
        self.assertIsNone(reader.poll()[0]["hero_cards"])
        reader._on_message({"payload": with_cards}, None)
        self.assertEqual(reader.poll()[0]["confidence"]["hero_cards"], "confirmed")

    def test_SYNTHETIC_duplicate_hero_board_card_fails_closed(self):
        snapshot = copy.deepcopy(self.cards[0])
        hero_asset = next(record["asset"] for record in snapshot["records"]
                          if record.get("type") == "card"
                          and any(isinstance(node.get("seat"), dict)
                                  and node["seat"].get("hero") == "true"
                                  for node in record.get("chain", [])))
        board_record = next(record for record in snapshot["records"]
                            if record.get("type") == "card"
                            and any(str(node.get("name", "")).startswith("commonCard")
                                    for node in record.get("chain", [])))
        board_record["asset"] = hero_asset
        self.assertIsNone(decode_scene(snapshot))

    def test_SYNTHETIC_non_dict_record_values_fails_closed_and_message_does_not_raise(self):
        snapshot = copy.deepcopy(self.cards[0])
        record = next(record for record in snapshot["records"] if record.get("type") == "CSeatData")
        record["values"] = ["not", "a", "mapping"]
        self.assertIsNone(decode_scene(snapshot))
        reader = QtSceneReader()
        reader._on_message({"payload": snapshot}, None)
        self.assertEqual(reader.poll(), [])

    def test_capture_excerpts_confirm_short_handed_positions_and_native_layout(self):
        from qt_positions import SIX_SEAT_LAYOUT

        fixture_dir = ROOT / "tests_fixtures" / "phase23c"
        expected_counts = {"3_participants.jsonl": 3,
                           "4_participants.jsonl": 4,
                           "5_participants.jsonl": 5}
        layout_points = {tuple(point) for point, _marker in SIX_SEAT_LAYOUT}
        dealer_points = {tuple(marker) for _point, marker in SIX_SEAT_LAYOUT}
        for filename, count in expected_counts.items():
            with self.subTest(filename=filename):
                row = json.loads((fixture_dir / filename).read_text(encoding="utf-8"))
                snapshot = row["payload"]
                self.assertEqual(snapshot["window_size"], {"width": 778, "height": 552})
                table = decode_scene(snapshot)
                self.assertEqual(table["scene_size"], {"width": 1024, "height": 726})
                self.assertEqual(len(table["positions"]), count)
                points = {(seat["position"]["x"], seat["position"]["y"])
                          for seat in table["seats"].values()
                          if (seat["position"]["x"], seat["position"]["y"]) != (0, 0)}
                self.assertEqual(points, layout_points)
                self.assertEqual(len(table["dealers"]), 1)
                dealer = table["dealers"][0]
                self.assertTrue(dealer["active"] and dealer["shown"])
                self.assertIn((dealer["position"]["x"], dealer["position"]["y"]), dealer_points)


if __name__ == "__main__":
    unittest.main()
