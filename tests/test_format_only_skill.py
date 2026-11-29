"""Un seul skill par session : celui du format de la table (aucun appel modele reel)."""
from solvia.advisor import CodexAdvisor, RoutedAdvisor
from solvia.orchestrator import Orchestrator, follow

TWISTER = "Flash Twister 1\u20ac 1213682943 | NL Hold'em | Niveau 1 | 10/20     v.26.7.1.25"
CASH = "[FR]  Agen 560237276 | NL Hold'em | 0,01\u20ac/0,02\u20ac     v.26.7.1.25"
MTT = "Phoenix \u20ac5 | \u20ac12,500 Gtd - Tournoi 4048686891 Table 57"


class FakeSession:
    def __init__(self):
        self.prompts = []
        self.usage_meta = None

    def start(self):
        pass

    def ask(self, prompt, timeout=None):
        self.prompts.append(prompt)
        return '{"action":"check","size_bb":null,"reason":"ok"}'

    def close(self):
        pass

    def skills(self):
        return [name for p in self.prompts for name in
                ("nlhe-cashgame-6max", "nlhe-jackpot-sng", "nlhe-mtt") if f"skill Solvia {name}" in p]


def _advisor():
    s = FakeSession()
    return CodexAdvisor(model="fake", effort="low", fast=False, session=s), s


def _routed():
    (a, sa), (b, sb) = _advisor(), _advisor()
    return RoutedAdvisor(a, b), sa, sb


def _orch(advisor):
    orch = Orchestrator(advisor, game_format="auto")
    orch.defer_brief = True
    return orch


def test_jackpot_table_only_jackpot_skill_both_models():
    routed, sa, sb = _routed()
    _orch(routed)._ensure("root1", TWISTER)
    assert sa.skills() == ["nlhe-jackpot-sng"]
    assert sb.skills() == ["nlhe-jackpot-sng"]


def test_cash_table_only_cash_skill_once():
    routed, sa, sb = _routed()
    orch = _orch(routed)
    orch._ensure("root1", CASH)
    orch._ensure("root1", CASH)
    assert sa.skills() == ["nlhe-cashgame-6max"]
    assert sb.skills() == ["nlhe-cashgame-6max"]


def test_tournament_table_only_mtt_skill_is_loaded_automatically():
    routed, sa, sb = _routed()
    _orch(routed)._ensure("root-mtt", MTT)

    assert sa.skills() == ["nlhe-mtt"]
    assert sb.skills() == ["nlhe-mtt"]


def test_unknown_title_falls_back_to_cash():
    routed, sa, sb = _routed()
    _orch(routed)._ensure("root1", "Table sans format")
    assert sa.skills() == ["nlhe-cashgame-6max"]
    assert sb.skills() == ["nlhe-cashgame-6max"]


def test_no_title_waits_then_briefs_when_title_arrives():
    routed, sa, sb = _routed()
    orch = _orch(routed)
    orch._ensure("root1", None)
    assert sa.skills() == [] and sb.skills() == []
    orch._ensure("root1", TWISTER)
    assert sa.skills() == ["nlhe-jackpot-sng"] and sb.skills() == ["nlhe-jackpot-sng"]


def test_missing_title_falls_back_to_cash_before_advice():
    routed, sa, sb = _routed()
    orch = _orch(routed)
    watch = orch._ensure("root1", None)
    assert sa.skills() == []
    watch.preheat()  # chemin du filet avant le premier conseil
    assert sa.skills() == ["nlhe-cashgame-6max"] and sb.skills() == ["nlhe-cashgame-6max"]


def test_follow_auto_does_not_brief_before_table(tmp_path):
    routed, sa, sb = _routed()
    capture = tmp_path / "empty.jsonl"
    capture.write_text("", encoding="utf-8")
    follow(str(capture), routed, game_format="auto")
    assert sa.skills() == [] and sb.skills() == []


def test_follow_explicit_format_briefs_that_skill_at_start(tmp_path):
    routed, sa, sb = _routed()
    capture = tmp_path / "empty.jsonl"
    capture.write_text("", encoding="utf-8")
    follow(str(capture), routed, game_format="jackpot")
    assert sa.skills() == ["nlhe-jackpot-sng"] and sb.skills() == ["nlhe-jackpot-sng"]


