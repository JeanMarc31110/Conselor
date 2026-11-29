from copy import deepcopy

from solvia.hand_memory import HandMemory
from solvia.orchestrator import Orchestrator


def _action(street, seat, action, total=None, amount_confidence=None):
    row = {
        "street": street,
        "seat": str(seat),
        "action": action,
        "confidence": {"action": "confirmed"},
        "source": "reader",
    }
    if total is not None:
        row["total_bb"] = total
        if amount_confidence:
            row["confidence"]["amount"] = amount_confidence
    return row


def _snapshot(hand, timestamp, *, history=None, actions=None, **extra):
    return {
        "hand": hand,
        "timestamp": timestamp,
        "source": "pokerstars_cocos",
        "action_history": deepcopy(history or []),
        "actions": deepcopy(actions or []),
        "action_history_confirmed": False,
        "action_history_source": "reader_snapshot",
        **extra,
    }


def test_memory_merges_successive_snapshots_without_duplicate_actions_or_inventing_amounts():
    memory = HandMemory()
    check = _action("flop", 5, "CHECK")
    call_without_amount = _action("flop", 7, "CALL")

    first = memory.observe_snapshot(_snapshot("h1", 100, actions=[check, call_without_amount]))
    repeated = memory.observe_snapshot(_snapshot("h1", 200, actions=[check, call_without_amount]))
    later_call = _action("flop", 7, "CALL", 2.5, "confirmed")
    later = memory.observe_snapshot(_snapshot("h1", 300, actions=[check, later_call]))

    assert len(memory.snapshots) == 2  # The repeated board/action state is stored once.
    assert len(memory.action_events) == 2
    assert [(row["seat"], row["action"]) for row in first["actions"]] == [
        ("5", "CHECK"), ("7", "CALL"),
    ]
    assert len(repeated["actions"]) == 2
    assert later["actions"][1]["total_bb"] == 2.5
    assert later["actions"][1]["confidence"]["amount"] == "confirmed"
    assert memory.action_events[1]["total_bb"] == 2.5
    assert later["action_history_confirmed"] is False
    assert memory.snapshots[0].get("cocos_raw") is None


def test_memory_keeps_new_actions_in_order_and_clears_at_hand_end_or_new_hand():
    memory = HandMemory()
    preflop = _action("preflop", 4, "RAISE", 3.0, "confirmed")
    flop_check = _action("flop", 5, "CHECK")
    flop_bet = _action("flop", 7, "BET", 2.0, "confirmed")
    memory.observe_snapshot(_snapshot("h1", 1, history=[preflop]))
    merged = memory.observe_snapshot(_snapshot(
        "h1", 2, history=[preflop], actions=[flop_check, flop_bet],
    ))
    assert [row["action"] for row in merged["action_history"]] == ["RAISE"]
    assert [row["action"] for row in merged["actions"]] == ["CHECK", "BET"]

    new_hand = memory.observe_snapshot(_snapshot(
        "h2", 3, history=[_action("preflop", 9, "FOLD")],
    ))
    assert new_hand["action_history"][0]["seat"] == "9"
    assert new_hand["actions"] == []
    assert len(memory.snapshots) == 1
    memory.clear()
    assert memory.hand_id is None
    assert memory.snapshots == []
    assert memory.action_events == []


def test_conflicting_confirmed_amounts_do_not_stay_confirmed():
    memory = HandMemory()
    first = _action("flop", 7, "BET", 2.0, "confirmed")
    conflict = _action("flop", 7, "BET", 3.0, "confirmed")
    memory.observe_snapshot(_snapshot("h1", 1, actions=[first]))
    merged = memory.observe_snapshot(_snapshot("h1", 2, actions=[conflict]))

    event = merged["actions"][0]
    assert event["confidence"]["amount"] == "conflict"
    assert event["amount_conflict"] == [2.0, 3.0]


def test_counselor_pipe_uses_accumulated_actions_and_retains_them_after_hero_done():
    observed_spots = []
    estimated_paths = []

    class Advisor:
        def advise(self, spot, stats, memory=None):
            observed_spots.append(deepcopy(spot))
            from solvia.range_estimate import describe_ranges
            estimated_paths.append({
                row["position"]: row["path"] for row in describe_ranges(spot, stats)
            })
            return {"decision": {"action": "check"}, "reason": "test"}

    from support import synthetic_table

    orchestrator = Orchestrator(Advisor())
    try:
        table = synthetic_table()
        table.update({
            "hand": "h1",
            "table": "test-table",
            "source": "pokerstars_cocos",
            "boards": {"normal": ["2C", "3D", "4H"], "upper": None, "lower": None},
            "display_pot": 1.5,
        })
        first = deepcopy(table)
        first["actions"] = [_action("flop", 2, "CHECK")]
        orchestrator.consider(first, root="root")

        second = deepcopy(table)
        second["actions"] = [
            _action("flop", 2, "CHECK"),
            _action("flop", 3, "BET", 2.0, "confirmed"),
        ]
        second["display_pot"] = 3.5
        second["pots"] = [{"amount": "3,5 BB"}]
        orchestrator.consider(second, root="root")

        assert len(observed_spots) == 2
        assert [(row["position"], row["action"]) for row in observed_spots[-1]["actions"]] == [
            ("HJ", "check"), ("CO", "bet"),
        ]
        assert "flop mise" in estimated_paths[-1]["CO"]
        watch = orchestrator.tables["root"]
        assert len(watch.memory.snapshots) == 2
        orchestrator.feed({"type": "hero_done", "root": "root", "hand": "h1"})
        assert len(watch.memory.snapshots) == 2

        orchestrator.feed({"type": "hand_end", "root": "root", "hand": "h1"})
        assert watch.memory.snapshots == []
        next_hand = deepcopy(table)
        next_hand["hand"] = "h2"
        next_hand["actions"] = [_action("flop", 4, "CHECK")]
        next_hand["display_pot"] = 1.5
        next_hand["pots"] = [{"amount": "1,5 BB"}]
        orchestrator.consider(next_hand, root="root")
        assert [(row["position"], row["action"]) for row in observed_spots[-1]["actions"]] == [
            ("BTN", "check"),
        ]
        assert len(watch.memory.snapshots) == 1
    finally:
        orchestrator.close_all()
