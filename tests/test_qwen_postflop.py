import hashlib, json
import solvia.advisor as A
from solvia.advisor import OpenAIAdvisor, qwen_postflop_rules

MARK = "## Postflop : multiway, SPR, agression"
# Hash figé après la fiche (profondeur nommée) et les skills qui ne demandent plus
# de recalculer. Le test exige toujours l'absence de MARK Qwen.
BASELINE = "319e99ce6db9ff1ac61b379bdb05d2eb95707d2a42ea052f099b8de84b4427ba"


def _parts():
    parts = [A.skill_briefing()] + [A.skill_briefing(k) for k in __import__('solvia.game_format', fromlist=['x']).SKILLS]
    try:
        from solvia.__main__ import _sample_spot
        sp = _sample_spot()
        parts.append(json.dumps(A.build_messages(sp, {}), ensure_ascii=False, sort_keys=True))
        parts.append(A.system_prompt(sp))
    except Exception:
        pass
    return parts


def test_codex_cursor_prompts_unchanged_and_without_qwen_rules():
    parts = _parts()
    assert len(parts) == 6
    assert all(MARK not in p for p in parts)
    assert hashlib.sha256("\n\x00".join(parts).encode("utf-8")).hexdigest() == BASELINE


def test_openai_advisor_includes_qwen_rules():
    from solvia.__main__ import _sample_spot
    rules = qwen_postflop_rules()
    assert rules.startswith(MARK)
    msgs = OpenAIAdvisor("http://x", "k", model="m")._messages(_sample_spot(), {})
    assert msgs[0]["role"] == "system" and msgs[0]["content"].endswith(rules)
    assert MARK not in json.dumps(A.build_messages(_sample_spot(), {}), ensure_ascii=False)


def test_rappel_postflop_only_in_openai_user_message():
    from solvia.__main__ import _sample_spot
    from solvia.advisor import QWEN_RAPPEL
    adv = OpenAIAdvisor("http://x", "k", model="m")
    sp = _sample_spot()
    pre = dict(sp, street="preflop")
    post = dict(sp, street="flop")
    if not post.get("board"):
        post["board"] = ["Ks", "8d", "2c"]
    assert QWEN_RAPPEL not in json.dumps(adv._messages(pre, {}), ensure_ascii=False)
    m = adv._messages(post, {})
    assert m[-1]["role"] == "user" and m[-1]["content"].endswith(QWEN_RAPPEL)
    assert QWEN_RAPPEL not in json.dumps(A.build_messages(post, {}), ensure_ascii=False)
    assert len(QWEN_RAPPEL) < 700


def test_fewshot_only_in_openai_postflop():
    from solvia.__main__ import _sample_spot
    from solvia.advisor import QWEN_FEWSHOT, parse_decision
    adv = OpenAIAdvisor("http://x", "k", model="m")
    sp = _sample_spot()
    pre = dict(sp, street="preflop")
    post = dict(sp, street="flop")
    if not post.get("board"):
        post["board"] = ["Ks", "8d", "2c"]
    first = QWEN_FEWSHOT[0][0]
    assert first not in json.dumps(adv._messages(pre, {}), ensure_ascii=False)
    assert first not in json.dumps(A.build_messages(post, {}), ensure_ascii=False)
    m = adv._messages(post, {})
    assert m[1] == {"role": "user", "content": first}
    assert m[2]["role"] == "assistant" and m[-1]["role"] == "user"
    assert sum(len(q) + len(a) for q, a in QWEN_FEWSHOT) < 2500
    for _, answer in QWEN_FEWSHOT:
        assert json.loads(answer)["action"] in {"bet", "check"}


def _capture(spot, monkeypatch, content='{"action":"check","size_bb":null,"reason":"x"}', **env):
    for k in ("SOLVIA_TEMPERATURE", "SOLVIA_SEED", "SOLVIA_THINK_POSTFLOP", "SOLVIA_THINK_BUDGET"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    bodies = []
    def transport(method, path, body):
        bodies.append(body)
        return {"choices": [{"message": {"content": content}}]}
    res = OpenAIAdvisor("http://x", "k", model="m", transport=transport).advise(spot, {})
    return bodies, res


def _spots():
    from solvia.__main__ import _sample_spot
    sp = _sample_spot()
    post = dict(sp, street="flop")
    if not post.get("board"):
        post["board"] = ["Ks", "8d", "2c"]
    return dict(sp, street="preflop"), post


def test_request_params_temperature_seed_and_thinking(monkeypatch):
    pre, post = _spots()
    b, _ = _capture(pre, monkeypatch)
    assert b[0]["temperature"] == 0 and b[0]["seed"] == 0 and b[0]["max_tokens"] == 250
    assert "chat_template_kwargs" not in b[0]
    b, _ = _capture(post, monkeypatch)
    assert "chat_template_kwargs" not in b[0] and b[0]["max_tokens"] == 250
    b, _ = _capture(post, monkeypatch, SOLVIA_THINK_POSTFLOP="1")
    assert b[0]["chat_template_kwargs"] == {"enable_thinking": True} and b[0]["max_tokens"] == 650
    b, _ = _capture(post, monkeypatch, SOLVIA_THINK_POSTFLOP="0", SOLVIA_TEMPERATURE="0.2", SOLVIA_SEED="off")
    assert "chat_template_kwargs" not in b[0] and b[0]["temperature"] == 0.2 and "seed" not in b[0]
    b, _ = _capture(post, monkeypatch, SOLVIA_THINK_POSTFLOP="1", SOLVIA_THINK_BUDGET="150")
    assert b[0]["max_tokens"] == 400


def test_think_tags_stripped(monkeypatch):
    from solvia.advisor import strip_think
    assert strip_think('<think>SPR 2, pot 10 {x}</think>\n{"a":1}') == '{"a":1}'
    assert strip_think('{"a":1}<think>coupé') == '{"a":1}'
    pre, post = _spots()
    answer = '{"action":"fold","size_bb":null,"reason":"ok"}'
    b0, plain = _capture(post, monkeypatch, content=answer)
    b, res = _capture(post, monkeypatch, content='<think>je calcule {pas json}</think>' + answer)
    assert len(b) == len(b0) and res == plain
