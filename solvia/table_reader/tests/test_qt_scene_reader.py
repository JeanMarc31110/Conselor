"""Scene transitions checked against two actual PMU scene captures."""
import copy
import json
from pathlib import Path
import unittest

from qt_scene_reader import QtSceneReader, decode_scene, hero_to_act

ROOT = Path(__file__).parent


def snapshots(name):
    records = json.loads((ROOT / "logs" / name).read_text(encoding="utf-8"))["events"]
    return [record["message"]["payload"] for record in records
            if record["message"].get("payload", {}).get("type") == "snapshot"]


class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real = snapshots("tree-snapshot-20260923-234748.json")
        cls.board = snapshots("tree-snapshot-20260923-234613.json")
        cls.chips = snapshots("tree-snapshot-20260924-214351.json")
        cls.variants = snapshots("tree-snapshot-20260924-214738.json")
        cls.psob = snapshots("tree-snapshot-20260924-215415.json")
        cls.transitions = snapshots("tree-snapshot-20260925-012032.json")
        cls.board_counts = snapshots("tree-snapshot-20260925-113941.json")

    def test_real_two_hands_and_hero_fold(self):
        decoded = [decode_scene(s) for s in self.real]
        self.assertEqual(len(decoded), 54)
        self.assertTrue(all(d is not None for d in decoded))
        self.assertEqual([d["hand"] for d in (decoded[0], decoded[-1])], ["9102147780", "9102147959"])
        self.assertEqual(decoded[0]["hero_cards"], ["AC", "KC"])
        self.assertEqual(next(d["hero_cards"] for d in decoded if d["hand"] == "9102147959" and not d["hero_folded"]),
                         ["2H", "8H"])
        self.assertTrue(any(d["hero_folded"] is True and d["hero_cards"] == [] and not d["buttons"] for d in decoded))

    def test_real_flop_board_order_and_same_snapshot_pot(self):
        decoded = [decode_scene(s) for s in self.board]
        flops = [d for d in decoded if d and d["boards"]["normal"] is not None]
        self.assertTrue(flops)
        self.assertEqual(flops[0]["boards"]["normal"], ["9D", "AH", "AC"])
        self.assertEqual(len(flops[0]["pots"]), 1)
        self.assertEqual(flops[0]["pots"][0]["source_class"], "CCompletePotData")

    def test_replace_whole_hand_and_fail_closed_on_incomplete_snapshot(self):
        reader = QtSceneReader()
        a = self.real[0]
        b = next(s for s in self.real if decode_scene(s)["hand"] != decode_scene(a)["hand"])
        reader._on_message({"payload": a}, None)
        self.assertIsNone(reader.reliable_tables(now_ms=a["timestamp"])[0]["hero_cards"])
        reader._on_message({"payload": b}, None)
        self.assertIsNone(reader.reliable_tables(now_ms=b["timestamp"])[0]["hero_cards"])
        self.assertEqual(reader.reliable_tables(now_ms=b["timestamp"]+2000), [])
        invalid = {**b, "complete": False}
        reader._on_message({"payload": invalid}, None)
        self.assertEqual(reader.poll(), [])

    def test_missing_header_or_hero_never_inherits_old_values(self):
        for kind in ("header", "CSeatData"):
            s = copy.deepcopy(self.real[0])
            s["records"] = [r for r in s["records"] if r["type"] != kind]
            self.assertIsNone(decode_scene(s))
        s = copy.deepcopy(self.real[0])
        s["records"] = [r for r in s["records"] if r["type"] != "card"]
        self.assertIsNone(decode_scene(s)["hero_cards"])

    def test_snapshot_window_and_hero_text_geometry_is_preserved_for_overlay(self):
        snapshot = copy.deepcopy(self.real[0])
        snapshot["window_size"] = {"width": 1200, "height": 800}
        snapshot["records"].extend([
            {"type": "scene_size", "object": "table-layout", "width": 1024, "height": 726},
            {"type": "hero_text_bounds", "object": "hero-name-label", "seat": "5",
             "label": "Itemisaest", "rect": {"x": 520, "y": 700, "width": 160, "height": 24}},
            {"type": "table_text_bounds", "object": "pot-label", "label": "POT 10 BB",
             "rect": {"x": 550, "y": 350, "width": 100, "height": 20}},
            {"type": "actionButtonData", "object": "bank-button",
             "values": {"sTextId": "BANK", "bVisible": "true", "bEnabled": "true"},
             "shown": True, "enabled": "true",
             "rect": {"x": 600, "y": 700, "width": 200, "height": 50}},
        ])
        table = decode_scene(snapshot)
        self.assertEqual(table["window_size"], {"width": 1200, "height": 800})
        self.assertEqual(table["scene_size"], {"width": 1024, "height": 726})
        self.assertEqual(table["hero_text_bounds"], [
            {"seat": "5", "label": "Itemisaest",
             "rect": {"x": 520, "y": 700, "width": 160, "height": 24}},
        ])
        self.assertEqual(table["all_text_bounds"], [
            {"label": "POT 10 BB", "rect": {"x": 550, "y": 350, "width": 100, "height": 20}},
        ])
        self.assertEqual(table["control_bounds"], [
            {"label": "BANK", "rect": {"x": 600, "y": 700, "width": 200, "height": 50}},
        ])

    def test_two_table_roots_stay_independent_duplicate_id_quarantined(self):
        reader = QtSceneReader()
        a = self.real[0]
        b = copy.deepcopy(self.real[0])
        b.update(root="0x123456", table="Other 999 | Holdem")
        reader._on_message({"payload": a}, None)
        reader._on_message({"payload": b}, None)
        self.assertEqual({t["table_id"] for t in reader.reliable_tables(now_ms=a["timestamp"])}, {"560237641", "999"})
        b["table"] = a["table"]
        reader._on_message({"payload": b}, None)
        self.assertEqual(reader.reliable_tables(now_ms=a["timestamp"]), [])

    def test_real_seat_chips_only_active_display_and_incomplete_rejected(self):
        complete = [snapshot for snapshot in self.chips if snapshot["complete"]]
        self.assertEqual(len(complete), 55)
        self.assertEqual(sum(not snapshot["complete"] for snapshot in self.chips), 1)
        self.assertTrue(all(decode_scene(snapshot) is not None for snapshot in complete))
        self.assertIsNone(decode_scene(next(s for s in self.chips if not s["complete"])))
        bets = [value for snapshot in complete for value in decode_scene(snapshot)["seat_bets"].values()
                if value["active"]]
        self.assertTrue(any(value["amount_bb"].startswith("5,20") for value in bets))
        self.assertTrue(any(value["amount_bb"].startswith("0,50") for value in bets))

    def test_real_shared_button_data_does_not_blank_table(self):
        self.assertEqual(len(self.variants), 114)
        self.assertTrue(all(decode_scene(snapshot) is not None for snapshot in self.variants))
        self.assertTrue(any(sum(record.get("values", {}).get("bVisible") == "true"
                                for record in snapshot["records"] if record["type"] == "actionButtonData")
                            for snapshot in self.variants))
        # These older captures did not include ancestor visibility, so the
        # button amount must remain withheld even when bVisible is true.
        self.assertTrue(all(not button["visible"] for snapshot in self.variants
                            for button in decode_scene(snapshot)["buttons"]))

    def test_real_hidden_psob_call_is_not_presented_as_live_call(self):
        decoded = [decode_scene(snapshot) for snapshot in self.psob if snapshot["complete"]]
        self.assertTrue(decoded)
        self.assertTrue(all(table is not None for table in decoded))
        calls = [button for table in decoded for button in table["psob_buttons"]
                 if button["action_id"] == "3" and button["amount_bb"].startswith("0,50")]
        self.assertTrue(calls)
        self.assertTrue(all(button["visible"] is False for button in calls))

    def test_solver_turn_gate_requires_one_live_hero_response_button(self):
        table = {"hero_folded": False, "buttons": [
            {"action_id": "25", "visible": True, "enabled": True},
            {"action_id": "3", "visible": True, "enabled": True},
            {"action_id": "23", "visible": True, "enabled": True},
        ]}
        self.assertTrue(hero_to_act(table))
        table["buttons"][1]["visible"] = False
        self.assertFalse(hero_to_act(table))
        table["buttons"][1]["visible"] = True
        table["buttons"].append({"action_id": "4", "visible": True, "enabled": True})
        self.assertFalse(hero_to_act(table))
        table["buttons"].pop()
        table["hero_folded"] = True
        self.assertFalse(hero_to_act(table))

    def test_incomplete_scene_preserves_hand_ledger_and_fold_clears_it(self):
        reader = QtSceneReader()
        valid = self.real[0]
        table = decode_scene(valid)
        reader._native_actions.states[table["root"]] = {
            "identity": (table["table_id"], table["hand"]), "events": [{"action": "CALL"}]}
        invalid = {**valid, "complete": False}
        reader._on_message({"payload": invalid}, None)
        self.assertEqual(reader._native_actions.states[table["root"]]["events"], [{"action": "CALL"}])
        folded = dict(table, hero_folded=True, confidence={"actions": "confirmed"},
                      timestamp=valid["timestamp"])
        reader._native_actions.snapshot(folded)
        self.assertNotIn(table["root"], reader._native_actions.states)
        self.assertEqual(folded["actions"], [])
        self.assertFalse(folded["action_history_confirmed"])

    def test_client_presence_without_table_snapshot_cannot_retain_a_hand(self):
        reader = QtSceneReader()
        scene = self.real[0]
        reader._on_message({"payload": scene}, None)
        self.assertEqual(len(reader.reliable_tables(now_ms=scene["timestamp"])), 1)
        # The client can remain running after this QQuickWindow stops sending
        # snapshots. Its presence alone is not evidence of an active table.
        self.assertEqual(reader.reliable_tables(now_ms=scene["timestamp"] + 1501), [])

    def test_real_new_hands_replace_folded_hand_without_number_order_rule(self):
        decoded = [decode_scene(scene) for scene in self.transitions]
        self.assertEqual(len(decoded), 113)
        self.assertTrue(all(table is not None for table in decoded))
        self.assertEqual([(decoded[i]["hand"], decoded[i]["hero_cards"])
                          for i in range(1, len(decoded)) if decoded[i]["hand"] != decoded[i-1]["hand"]],
                         [("9103340421", ["2D", "4H"]), ("9103340491", ["7C", "JC"])])
        self.assertTrue(decoded[76]["hero_folded"])
        self.assertEqual(decoded[76]["hero_cards"], [])
        self.assertFalse(decoded[77]["hero_folded"])
        reader = QtSceneReader()
        reader._on_message({"payload": self.transitions[76]}, None)
        reader._on_message({"payload": self.transitions[77]}, None)
        self.assertIsNone(reader.reliable_tables(now_ms=self.transitions[77]["timestamp"])[0]["hero_cards"])
        reader._on_message({"payload": self.transitions[78]}, None)
        self.assertEqual(reader.reliable_tables(now_ms=self.transitions[78]["timestamp"])[0]["hero_cards"],
                         ["7C", "JC"])

    def test_real_visible_action_labels_remain_separate_from_played_actions(self):
        reader = QtSceneReader()
        for scene in self.transitions[:40]:
            reader._on_message({"payload": scene}, None)
        table = reader.poll()[0]
        labels = [event["label"] for event in table["observed_action_labels"]]
        self.assertIn("btn_check_txt", labels)
        self.assertIn("bet_type_raise_short_txt", labels)
        self.assertEqual(table["actions"], [])
        self.assertFalse(table["action_history_confirmed"])
        self.assertTrue(all(event["confidence"] == "visible_label_only"
                            for event in table["observed_action_labels"]))
        reader._on_message({"payload": self.transitions[40]}, None)
        self.assertEqual(reader.poll()[0]["observed_action_labels"], [])
        reader._on_message({"payload": self.transitions[77]}, None)
        new_hand = reader.poll()[0]
        self.assertEqual(new_hand["hand"], "9103340491")
        self.assertEqual(new_hand["observed_action_labels"], [])

    def test_label_memory_is_per_table_and_clears_after_incomplete_snapshot(self):
        reader = QtSceneReader()
        first = self.transitions[13]
        changed = self.transitions[14]
        reader._on_message({"payload": first}, None)
        reader._on_message({"payload": changed}, None)
        self.assertTrue(reader.poll()[0]["observed_action_labels"])
        other = copy.deepcopy(changed)
        other.update(root="0xother", table="Other 999 | Holdem")
        reader._on_message({"payload": other}, None)
        by_root = {item["root"]: item for item in reader.poll()}
        self.assertEqual(by_root["0xother"]["observed_action_labels"], [])
        invalid = {**changed, "complete": False}
        reader._on_message({"payload": invalid}, None)
        reader._on_message({"payload": changed}, None)
        by_root = {item["root"]: item for item in reader.poll()}
        self.assertEqual(by_root[changed["root"]]["observed_action_labels"], [])

    def test_real_visible_call_and_hidden_call_are_distinguished(self):
        decoded = [decode_scene(scene) for scene in self.transitions]
        def visible_calls(table):
            return [button for button in table["buttons"] + table["psob_buttons"]
                    if button["action_id"] == "3" and button["visible"]]
        self.assertEqual(visible_calls(decoded[23]), [])
        self.assertEqual(len(visible_calls(decoded[24])), 1)
        self.assertTrue(visible_calls(decoded[24])[0]["amount_bb"].startswith("8<span>"))
        self.assertEqual(visible_calls(decoded[77]), [])

    def test_real_board_view_reports_zero_then_flop_and_turn(self):
        self.assertEqual(len(self.board_counts), 23)
        self.assertTrue(all(scene["complete"] for scene in self.board_counts))
        self.assertEqual(decode_scene(self.board_counts[0])["boards"]["normal"], [])
        self.assertEqual(decode_scene(self.board_counts[11])["boards"]["normal"], ["3S", "QH", "4D"])
        self.assertEqual(decode_scene(self.board_counts[22])["boards"]["normal"], ["3S", "QH", "4D", "4H"])


if __name__ == "__main__":
    unittest.main()
