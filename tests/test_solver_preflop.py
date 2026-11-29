import os, time
import pytest
from solvia import solver_preflop as sp

needs_data = pytest.mark.skipif(not (sp.DATA_DIR / "preflop6v2_100bb.json").is_file(),
                                reason="tables du Solveur absentes")


def spot(position, cards, actions=(), stacks=None, seated=("UTG", "HJ", "CO", "BTN", "SB", "BB"), street="preflop"):
    stacks = stacks or {}
    opps = []
    for pos in seated:
        if pos == position:
            continue
        acted = [a for a in actions if a[0] == pos]
        folded = any(a[1] == "fold" for a in acted)
        committed = max([a[2] for a in acted if a[2]] + [0.5 if pos == "SB" else 1.0 if pos == "BB" else 0.0])
        opps.append({"name": pos.lower(), "position": pos, "stack_bb": stacks.get(pos, 100.0) - committed,
                     "committed_bb": committed, "folded": folded})
    hero_commit = 0.5 if position == "SB" else 1.0 if position == "BB" else 0.0
    return {"street": street,
            "hero": {"position": position, "cards": list(cards), "stack_bb": stacks.get(position, 100.0) - hero_commit,
                     "committed_bb": hero_commit},
            "opponents": opps,
            "actions": [{"street": "preflop", "position": p, "action": k, "total_to_bb": t or 0.0}
                        for p, k, t in actions]}


@needs_data
def test_rfi_btn_strong_hand_raises():
    s = spot("BTN", ["AS", "KD"], [("UTG", "fold", None), ("HJ", "fold", None), ("CO", "fold", None)])
    info = sp.lookup(s)
    assert info["node"] == "RFI_BTN" and info["hand_class"] == "AKo" and info["depth_bb"] == 100
    assert max(info["q"], key=info["q"].get) != "F"
    line = sp.hint_line(s)
    assert line.startswith("Solveur préflop (AKo, noeud RFI_BTN, 100 BB") and "EV" in line


@needs_data
def test_facing_open_and_trash_folds():
    s = spot("BB", ["7C", "2D"], [("UTG", "fold", None), ("HJ", "fold", None), ("CO", "raise", 2.5),
                                  ("BTN", "fold", None), ("SB", "fold", None)])
    info = sp.lookup(s)
    assert info["node"] == "BB_vs_CO_R"
    assert max(info["q"], key=info["q"].get) == "F"


@needs_data
def test_three_handed_short_stack_is_flagged_approx():
    s = spot("BTN", ["QH", "JH"], [], stacks={"BTN": 22, "SB": 22, "BB": 22}, seated=("BTN", "SB", "BB"))
    info = sp.lookup(s)
    assert info["node"] == "RFI_BTN" and info["depth_bb"] == 20
    assert any("joueurs assis" in r for r in info["approximations"])
    assert "APPROX" in sp.hint_line(s)


@needs_data
def test_too_short_or_postflop_gives_no_line():
    assert sp.hint_line(spot("BTN", ["AS", "KD"], [], stacks={"BTN": 8, "SB": 8, "BB": 8},
                             seated=("BTN", "SB", "BB"))) is None
    assert sp.hint_line(spot("BTN", ["AS", "KD"], street="flop")) is None


def test_disabled_by_env(monkeypatch):
    monkeypatch.setenv("SOLVIA_SOLVER_HINT", "0")
    assert sp.hint_line(spot("BTN", ["AS", "KD"])) is None


def test_missing_data_never_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(sp, "DATA_DIR", tmp_path)
    monkeypatch.setattr(sp, "_cache", {})
    assert sp.hint_line(spot("BTN", ["AS", "KD"])) is None
    line, ms = sp.timed_hint(spot("BTN", ["AS", "KD"]))
    assert line is None and ms < 1000


def test_garbage_spot_never_raises():
    assert sp.hint_line({"street": "preflop", "hero": {"position": "BTN", "cards": ["??"]}}) is None
    assert sp.hint_line({}) is None


@needs_data
def test_lookup_latency_p95_after_warm():
    sp.warm(background=False)
    s = spot("CO", ["TS", "9S"], [("UTG", "fold", None), ("HJ", "raise", 2.5)])
    times = []
    for _ in range(200):
        t = time.perf_counter(); sp.hint_line(s); times.append((time.perf_counter() - t) * 1000)
    times.sort()
    assert times[int(len(times) * .95)] < 5.0
