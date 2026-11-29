from solvia.advisor import RoutedAdvisor, delta_prompt
from solvia.hand_memory import HandMemory


def test_routed_advisor_resets_memory_when_leaving_expert():
    calls = []

    class Fake:
        def __init__(self, name):
            self.name = name

        def advise(self, spot, stats, memory=None):
            calls.append(
                (
                    self.name,
                    bool(getattr(memory, "restarted", False)),
                    len(getattr(memory, "entries", []) or []),
                )
            )
            return {"decision": {"action": "check"}}

    memory = HandMemory()
    memory.hand_id = "h"
    memory.entries = [{"street": "flop", "action": "check", "size_bb": None, "reason": "x"}]
    memory.last_board = ["AS", "KD", "2C"]
    r = RoutedAdvisor(Fake("luna"), Fake("sol"))
    mw = {"hand": "h", "board": ["AS", "KD", "2C"], "active_opponents": [1, 2]}
    hu = {"hand": "h", "board": ["AS", "KD", "2C"], "active_opponents": [1]}
    r.advise(mw, [], memory=memory)
    r.advise(hu, [], memory=memory)
    assert calls[0][0] == "sol" and calls[0][1] is True
    assert calls[1][0] == "luna" and calls[1][1] is True and calls[1][2] == 0


def test_delta_prompt_always_includes_board():
    memory = HandMemory()
    memory.entries = [{"street": "flop", "action": "check", "size_bb": None, "reason": "x"}]
    memory.last_board = ["9D", "AD", "8H"]
    memory.last_actions = []
    spot = {
        "hand": "h1",
        "street": "flop",
        "board": ["9D", "AD", "8H"],
        "hero": {"position": "BB", "cards": ["3H", "5S"], "stack_bb": 99, "committed_bb": 0},
        "opponents": [{"position": "HJ", "name": "x", "stack_bb": 28, "committed_bb": 1.5, "folded": False}],
        "pot_bb": 4.5,
        "actions": [],
        "to_call_bb": 1.5,
        "can_fold": True,
        "can_check": False,
        "can_call": True,
        "can_bet": False,
        "can_raise": True,
        "min_raise_bb": 3.0,
        "max_total_bb": 28,
    }
    text = delta_prompt(spot, [], memory)
    assert "Board:" in text
    assert "9" in text and "A" in text
