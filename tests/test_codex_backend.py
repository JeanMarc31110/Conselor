import json
import sys
from types import SimpleNamespace

from solvia.advisor import CodexAdvisor, CursorQuotaAdvisor
from solvia.codex_session import CodexAppSession

FAKE = r'''
import json, sys
prompts = []
def out(m):
    sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    if m["method"] == "initialize":
        out({"id": m["id"], "result": {}})
    elif m["method"] == "thread/start":
        assert m["params"]["sandbox"] == "read-only"
        assert m["params"]["approvalPolicy"] == "never"
        assert m["params"]["serviceTier"] == "priority"
        out({"id": m["id"], "result": {"thread": {"id": "t1"}}})
    elif m["method"] == "turn/start":
        assert m["params"]["effort"] == "low"
        prompts.append(m["params"]["input"][0]["text"])
        out({"id": m["id"], "result": {"turn": {"id": "u"}}})
        out({"id": 900, "method": "item/commandExecution/requestApproval", "params": {}})
        reply = json.loads(sys.stdin.readline())
        assert reply["result"]["decision"] == "decline"
        text = json.dumps({"action": "fold", "size_bb": None, "reason": "n%d" % len(prompts)})
        out({"method": "item/agentMessage/delta", "params": {"delta": text}})
        out({"method": "turn/completed", "params": {}})
'''


def _session(tmp_path, trace=None):
    script = tmp_path / "fake_codex.py"
    script.write_text(FAKE, encoding="utf-8")
    return CodexAppSession(model="gpt-6-sol", workspace=tmp_path / "w", timeout=10,
                           argv=[sys.executable, str(script)], trace=trace)


def test_codex_session_is_persistent_and_declines_tools(tmp_path):
    session = _session(tmp_path, trace=tmp_path / "trace.jsonl")
    try:
        first = session.ask("a")
        second = session.ask("b")
    finally:
        session.close()
    assert json.loads(first)["reason"] == "n1"
    assert json.loads(second)["reason"] == "n2"
    assert (tmp_path / "trace.jsonl").read_text(encoding="utf-8").count('"turn/start"') == 2


def test_codex_advisor_preheats_one_format_then_advises(tmp_path):
    from test_live_contract import build_spot, open_then_button
    session = _session(tmp_path)
    advisor = CodexAdvisor(session=session, timeout=10)
    try:
        advisor.preheat("cash")
        advice = advisor.advise(build_spot(open_then_button()), [])
    finally:
        advisor.close()
    assert advice["decision"]["action"] == "fold"
    assert advice["model"].startswith("gpt-")


def test_installed_config_uses_codex_and_cursor_stays_selectable(monkeypatch):
    from solvia.__main__ import make_advisor
    monkeypatch.delenv("SOLVIA_BACKEND", raising=False)
    monkeypatch.delenv("SOLVIA_MODEL", raising=False)
    monkeypatch.delenv("SOLVIA_CODEX_EXPERT", raising=False)
    monkeypatch.delenv("SOLVIA_BASE_URL", raising=False)
    args = SimpleNamespace(model=None, model_url=None, timeout=15, acp_trace=None, backend=None)
    default = make_advisor(args)
    assert isinstance(default.primary, CodexAdvisor)
    assert default.primary.model == "gpt-6-luna"
    assert default.expert.model == "gpt-6.1-sol"
    args.backend = "codex"
    codex = make_advisor(args)
    codex = getattr(codex, "primary", codex)
    assert isinstance(codex, CodexAdvisor)
    assert codex.model.startswith("gpt-") and codex.effort == "low" and codex.fast
    args.backend = "cursor"
    cursor = make_advisor(args)
    assert type(cursor) is CursorQuotaAdvisor
    assert cursor.model == "auto"


def test_codex_fallback_models_match_default_route(monkeypatch):
    from solvia import advisor as A

    monkeypatch.delenv("SOLVIA_CODEX_MODEL", raising=False)
    monkeypatch.setattr(A, "_codex_json", lambda key: None)
    assert CodexAdvisor().model == "gpt-6-luna"
    assert A.DEFAULT_CODEX_EXPERT_MODEL == "gpt-6.1-sol"


def test_contract_requires_spr_in_reason():
    from pathlib import Path
    from solvia.game_format import skill_instruction
    assert "SPR" in skill_instruction({"game_format": "cash"})
    root = Path(__file__).resolve().parents[1] / "solvia" / "skills"
    for name in ("nlhe-cashgame-6max", "nlhe-mtt", "nlhe-jackpot-sng"):
        text = (root / name / "references" / "contrat.md").read_text(encoding="utf-8")
        assert "SPR" in text and "reason" in text


def test_routed_advisor_sends_multiway_postflop_to_expert():
    from solvia.advisor import RoutedAdvisor
    calls = []
    class Fake:
        def __init__(self, name): self.name = name
        def advise(self, spot, stats, memory=None):
            calls.append((self.name, getattr(memory, "restarted", None)))
            return {"decision": {"action": "check"}}
    r = RoutedAdvisor(Fake("luna"), Fake("sol"))
    pre = {"hand": "h", "board": [], "active_opponents": [1, 2]}
    hu = {"hand": "h", "board": ["AS", "KD", "2C"], "active_opponents": [1]}
    mw = {"hand": "h", "board": ["AS", "KD", "2C"], "active_opponents": [1, 2]}
    for spot in (pre, hu, mw, mw):
        r.advise(spot, [], memory=None)
    assert [c[0] for c in calls] == ["luna", "luna", "sol", "sol"]
    assert calls[2][1] is True and calls[3][1] is None


def test_routed_advisor_falls_back_to_primary_when_expert_fails():
    from solvia.advisor import RoutedAdvisor
    class Fake:
        def __init__(self, result): self.result = result
        def advise(self, spot, stats, memory=None):
            return dict(self.result)
    r = RoutedAdvisor(Fake({"decision": {"action": "call"}}),
                      Fake({"decision": None, "reason": "pas de conseil (délai dépassé)"}))
    mw = {"hand": "h", "board": ["AS", "KD", "2C"], "active_opponents": [1, 2]}
    advice = r.advise(mw, [], memory=None)
    assert advice["decision"] == {"action": "call"}
    assert advice["routed"] == "primary-fallback"

def test_aide_memoire_in_briefing_and_checklist_in_prompt():
    from solvia import advisor as A
    brief = A.skill_briefing("cash")
    assert "aide-memoire.md" in brief and brief.rstrip().endswith(brief.rstrip()[-20:])
    assert brief.index("aide-memoire.md") > brief.index("contrat.md")
    assert A._checklist_lines({"board": []}) == [A._CHECKLIST]
    assert A._HAND_CHECK in A._checklist_lines({"board": ["AS", "KD", "2C"]})


def test_cards_shown_with_suit_symbols_only():
    from solvia.advisor import show_cards
    assert show_cards(["KS", "7S"]) == "K♠ 7♠"
    assert show_cards(["10H", "QD"]) == "10♥ Q♦"
