import threading, time
from solvia import advisor as A
from solvia.cursor_session import CursorSessionError


class FakeSession:
    made = []

    def __init__(self, stuck=False):
        self.stuck = stuck
        self.started = False
        self.closed = False
        self.prompts = []
        FakeSession.made.append(self)

    def start(self):
        self.started = True

    def ask(self, prompt, timeout=None):
        self.prompts.append(prompt)
        if self.stuck and not prompt.startswith("BRIEF"):
            raise CursorSessionError("délai de l'agent Cursor dépassé")
        return '{"action": "fold", "reason": "ok"}'

    def close(self):
        self.closed = True


def _make(stuck_first=True, spare=True):
    FakeSession.made = []
    seq = iter([True] + [False] * 10) if stuck_first else iter([False] * 10)
    adv = A.CursorQuotaAdvisor(model="auto", timeout=0.5, start_timeout=1,
                               session_factory=lambda: FakeSession(stuck=next(seq)), spare=spare)
    adv._workspace = "."
    return adv


def _spot():
    return {"street": "preflop", "limits": {}, "hand": "AsKs"}


def test_timeout_discards_session_and_uses_spare(monkeypatch):
    monkeypatch.setattr(A, "skill_briefing", lambda key: "BRIEF " + key)
    monkeypatch.setattr(A, "parse_decision", lambda raw, limits, estimation=None: ({"decision": {"action": "fold"}, "reason": "ok"}, None))
    monkeypatch.setattr(A.CursorQuotaAdvisor, "_prompt", lambda self, *a, **k: "SPOT")
    adv = _make()
    adv.preheat("cash")
    adv._spare_thread.join(2)
    first = adv.advise(_spot(), [])
    assert first.get("decision") is None and "lai" in first["reason"]
    stuck = FakeSession.made[0]
    time.sleep(0.1)
    assert stuck.closed, "la session au tour annulé doit être fermée"
    second = adv.advise(_spot(), [])
    assert second.get("decision") == {"action": "fold"}
    assert adv._session is not stuck
    assert "BRIEF cash" in adv._session.prompts[0], "la rechange est briefée"
    adv.close()


def test_timeout_without_spare_opens_fresh_session(monkeypatch):
    monkeypatch.setattr(A, "skill_briefing", lambda key: "BRIEF " + key)
    monkeypatch.setattr(A, "parse_decision", lambda raw, limits, estimation=None: ({"decision": {"action": "fold"}, "reason": "ok"}, None))
    monkeypatch.setattr(A.CursorQuotaAdvisor, "_prompt", lambda self, *a, **k: "SPOT")
    adv = _make(spare=False)
    adv.preheat("cash")
    assert adv.advise(_spot(), []).get("decision") is None
    second = adv.advise(_spot(), [])
    assert second.get("decision") == {"action": "fold"}
    assert len(FakeSession.made) == 2 and FakeSession.made[0].closed
    assert FakeSession.made[1].prompts[0] == "BRIEF cash"
    adv.close()


def test_codex_never_recycles():
    assert A.CodexAdvisor.RECYCLE is False


def test_advice_deadline(monkeypatch):
    monkeypatch.delenv("SOLVIA_ADVICE_DEADLINE_S", raising=False)
    assert A.advice_deadline("auto", "cursor", settings={}) == 25
    assert A.advice_deadline("composer-2.5", "cursor", settings={}) == 15
    assert A.advice_deadline("gpt-6-luna", "codex", settings={}) == 15
    assert A.advice_deadline("auto", "cursor", settings={"advice_deadline_s": 30}) == 30
    monkeypatch.setenv("SOLVIA_ADVICE_DEADLINE_S", "12")
    assert A.advice_deadline("auto", "cursor", settings={}) == 12


def test_sticker_max_age_follows_deadline(monkeypatch):
    from solvia import sticker
    monkeypatch.delenv("SOLVIA_STICKER_MAX_AGE", raising=False)
    monkeypatch.setattr(A, "advice_deadline", lambda model=None, backend=None, settings=None: 25)
    assert sticker.sticker_max_age() == 35
    monkeypatch.setenv("SOLVIA_STICKER_MAX_AGE", "20")
    assert sticker.sticker_max_age() == 20
