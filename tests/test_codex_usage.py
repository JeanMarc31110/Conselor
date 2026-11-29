import json
import sys
import time

from solvia.codex_session import CodexAppSession
from solvia import usage as U

FAKE = r"""
import json, sys
n = 0
def out(m):
    sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
def usage(turn, inp, cached):
    out({"method": "thread/tokenUsage/updated", "params": {"threadId": "t1", "turnId": turn, "tokenUsage": {
        "last": {"inputTokens": inp, "cachedInputTokens": cached, "outputTokens": 50,
                 "reasoningOutputTokens": 0, "totalTokens": inp + 50},
        "total": {"inputTokens": inp * n, "cachedInputTokens": cached * n, "outputTokens": 50 * n,
                  "reasoningOutputTokens": 0, "totalTokens": (inp + 50) * n},
        "modelContextWindow": 258400}}})
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    if m["method"] == "initialize":
        out({"id": m["id"], "result": {}})
    elif m["method"] == "thread/start":
        out({"id": m["id"], "result": {"thread": {"id": "t1"}}})
    elif m["method"] == "turn/start":
        n += 1
        turn = "u%d" % n
        out({"id": m["id"], "result": {"turn": {"id": turn}}})
        # une mesure d'un autre thread, ignoree
        out({"method": "thread/tokenUsage/updated", "params": {"threadId": "zz", "turnId": turn,
             "tokenUsage": {"last": {"inputTokens": 1, "cachedInputTokens": 1, "outputTokens": 1,
             "reasoningOutputTokens": 0, "totalTokens": 2}, "total": {"inputTokens": 1,
             "cachedInputTokens": 1, "outputTokens": 1, "reasoningOutputTokens": 0, "totalTokens": 2}}}})
        out({"method": "item/agentMessage/delta", "params": {"delta": json.dumps({"action": "fold"})}})
        if n == 1:
            usage(turn, 1000, 0)
            usage(turn, 42780, 9216)   # la derniere mesure du tour compte
            out({"method": "turn/completed", "params": {"turn": {"id": turn}}})
        else:
            out({"method": "turn/completed", "params": {"turn": {"id": turn}}})
            usage(turn, 47000, 42624)  # arrive apres turn/completed
"""


def _session(tmp_path):
    script = tmp_path / "fake_usage.py"
    script.write_text(FAKE, encoding="utf-8")
    s = CodexAppSession(model="gpt-6-luna", workspace=tmp_path / "w", timeout=10,
                        argv=[sys.executable, str(script)])
    s.usage_log = tmp_path / "codex-usage.jsonl"
    return s


def _rows(path, n, wait=3.0):
    end = time.time() + wait
    while time.time() < end:
        if path.exists():
            rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
            if len(rows) >= n:
                return rows
        time.sleep(0.05)
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def test_usage_logged_per_turn_before_and_after_completion(tmp_path):
    s = _session(tmp_path)
    try:
        s.usage_meta = {"role": "primary", "table": "Table 1", "kind": "preheat"}
        s.ask("a")
        s.usage_meta = {"role": "primary", "table": "Table 1", "kind": "advice"}
        s.ask("b")
        rows = _rows(s.usage_log, 2)
    finally:
        s.close()
    assert len(rows) == 2
    first, second = rows
    assert first["threadId"] == "t1" and first["turnId"] == "u1" and first["kind"] == "preheat"
    assert first["last_inputTokens"] == 42780 and first["last_cachedInputTokens"] == 9216
    assert first["cache_rate_pct"] == 21.5 and first["modelContextWindow"] == 258400
    assert first["model"] == "gpt-6-luna" and first["effort"] == "low" and first["role"] == "primary"
    assert isinstance(first["latency_ms"], int)
    assert second["turnId"] == "u2" and second["kind"] == "advice"
    assert second["last_cachedInputTokens"] == 42624 and second["cache_rate_pct"] == 90.7
    assert second["total_inputTokens"] == 94000


def test_usage_write_errors_never_break_advice(tmp_path):
    s = _session(tmp_path)
    s.usage_log = tmp_path  # un dossier : ecriture impossible
    try:
        assert json.loads(s.ask("a"))["action"] == "fold"
    finally:
        s.close()


def test_usage_command_prints_table(tmp_path, capsys):
    log = tmp_path / "codex-usage.jsonl"
    for turn, (inp, cached) in enumerate([(42780, 9216), (47000, 42624)]):
        U.write_usage({"threadId": "t1", "turnId": str(turn), "tokenUsage": {
            "last": {"inputTokens": inp, "cachedInputTokens": cached, "outputTokens": 60,
                     "reasoningOutputTokens": 0, "totalTokens": inp + 60},
            "total": {"inputTokens": inp, "cachedInputTokens": cached, "outputTokens": 60,
                      "reasoningOutputTokens": 0, "totalTokens": inp + 60},
            "modelContextWindow": 258400}}, {"model": "gpt-6-sol", "kind": "advice", "latency_ms": 2000}, log)
    assert U.main(str(log)) == 0
    text = capsys.readouterr().out
    assert "Thread t1" in text and "258400" in text and "90.7%" in text and "moy" in text


def test_routed_advisor_tags_roles():
    from solvia.advisor import CodexAdvisor, RoutedAdvisor, tag_table
    a, b = CodexAdvisor(model="gpt-6-luna"), CodexAdvisor(model="gpt-6-sol")
    routed = RoutedAdvisor(a, b)
    tag_table(routed, "T1")
    assert (a.usage_role, b.usage_role, a.usage_table, b.usage_table) == ("primary", "expert", "T1", "T1")
