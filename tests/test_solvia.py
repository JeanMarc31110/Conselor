"""Solvia conseille par IA, y compris deux fois sur la même street."""
import json
import sqlite3
import sys
import types
import urllib.error
from pathlib import Path

import pytest

from solvia.spot import Abstain
from solvia.advisor import (
    CursorQuotaAdvisor,
    ModelConfigError,
    OpenAIAdvisor,
    DEFAULT_CURSOR_MODEL,
    cursor_agent_acp_argv,
    cursor_agent_argv,
    cursor_model,
    load_model_settings,
    parse_decision,
    short_prompt,
)
from solvia.cursor_session import CursorAcpSession
from solvia.session import follow, prompt_for, render_text
from solvia.spot import build_spot, raise_bounds
from solvia.stats import DEFAULT_HUD_DB, lookup_opponents, lookup_population, parse_limit
from support import synthetic_table


class Scripted:
    def __init__(self, decisions):
        self.decisions = list(decisions)
        self.spots = []
        self.stats = []

    def advise(self, spot, stats, memory=None):
        self.spots.append(spot)
        self.stats.append(stats)
        item = self.decisions.pop(0)
        return {
            "decision": item,
            "source": "ia",
            "label": "IA",
            "reason": "script",
            "model": "script",
            "street": spot["street"],
            "hand": spot.get("hand"),
        }


def _raise(seat, total):
    return {
        "seat": seat, "street": "preflop", "action": "RAISE", "total_bb": f"{total} BB",
        "confidence": {"action": "confirmed", "amount": "confirmed"},
    }


def _fold(seat):
    return {"seat": seat, "street": "preflop", "action": "FOLD"}


def _table(hero_seat="4"):
    table = synthetic_table()
    table["hand"] = "main-1"
    for seat in table["seats"].values():
        seat["hero"] = seat["seat"] == hero_seat
    return table


def open_then_button():
    """UTG ouvre à 3 BB, HJ et CO couchent, le héros au bouton doit parler."""
    table = _table("4")
    table["timestamp"] = 1
    table["action_history"] = [_raise("1", 3), _fold("2"), _fold("3")]
    table["seat_bets"]["1"] = {"active": True, "amount_bb": "3 BB"}
    table["pots"] = [{"amount": "4,5 BB"}]
    return table


def reraise_then_button():
    """Même street : le bouton a relancé à 9, UTG surrelance à 30, le héros reparle."""
    table = open_then_button()
    table["timestamp"] = 2
    table["action_history"] = [
        _raise("1", 3), _fold("2"), _fold("3"), _raise("4", 9),
        _fold("5"), _fold("6"), _raise("1", 30),
    ]
    table["players"]["avatar-0"]["stack"] = "70 BB"
    table["players"]["avatar-3"]["stack"] = "91 BB"
    table["players"]["avatar-4"]["stack"] = "99,5 BB"
    table["players"]["avatar-5"]["stack"] = "99 BB"
    table["seat_bets"]["1"] = {"active": True, "amount_bb": "30 BB"}
    table["seat_bets"]["4"] = {"active": True, "amount_bb": "9 BB"}
    table["seat_bets"]["5"] = {"active": False, "amount_bb": "0 BB"}
    table["seat_bets"]["6"] = {"active": False, "amount_bb": "0 BB"}
    table["pots"] = [{"amount": "39 BB"}]
    return table


def flop_for_blind():
    table = _table("6")
    table["timestamp"] = 3
    table["hand"] = "main-1"
    table["boards"]["normal"] = ["2C", "7D", "9H"]
    table["action_history"] = [
        _fold("1"), _fold("2"), _fold("3"), _fold("4"),
        {"seat": "5", "street": "preflop", "action": "CALL", "total_bb": "1 BB",
         "confidence": {"action": "confirmed", "amount": "confirmed"}},
        {"seat": "6", "street": "preflop", "action": "CHECK"},
    ]
    table["actions"] = []
    for seat in table["seat_bets"]:
        table["seat_bets"][seat] = {"active": False, "amount_bb": "0 BB"}
    table["pots"] = [{"amount": "2 BB"}]
    return table


def test_read_history_still_calls_the_model_when_the_ledger_is_not_certified():
    table = open_then_button()
    table["action_history_confirmed"] = False
    table["confidence"]["actions"] = "unknown"
    from solvia.session import SolviaSession

    advisor = Scripted([{"action": "raise", "size_bb": 9}])
    advice = SolviaSession(advisor).consider(
        table, context={"table": "Galati | NL Hold'em | 0,02€/0,05€"})
    assert advice["decision"]["action"] == "raise"
    assert advisor.spots[0]["hero"]["cards"] == ["AS", "KH"]
    prompt = short_prompt(advisor.spots[0], [])
    assert "A♠ K♥" in prompt
    assert "Historique non certifié" not in prompt


def test_unknown_action_amount_still_blocks_the_model():
    table = open_then_button()
    table["action_history_confirmed"] = False
    table["confidence"]["actions"] = "unknown"
    table["action_history"][0]["confidence"]["amount"] = "unknown"
    with pytest.raises(Abstain, match="historique"):
        build_spot(table)


def test_min_raise_grows_after_a_reraise_on_the_same_street():
    facing_open = raise_bounds("preflop", [
        {"street": "preflop", "action": "raise", "total_to_bb": 3},
    ], 3, 0, 100)
    assert facing_open["min_raise_to_bb"] == 5
    assert facing_open["can_fold"] and facing_open["can_call"] and facing_open["can_raise"]
    facing_thirty = raise_bounds("preflop", [
        {"street": "preflop", "action": "raise", "total_to_bb": 3},
        {"street": "preflop", "action": "raise", "total_to_bb": 9},
        {"street": "preflop", "action": "raise", "total_to_bb": 30},
    ], 30, 9, 100)
    assert facing_thirty["to_call_bb"] == 21
    assert facing_thirty["min_raise_to_bb"] == 51


def test_short_all_in_does_not_reduce_the_last_full_raise_increment():
    limits = raise_bounds("preflop", [
        {"street": "preflop", "action": "raise", "total_to_bb": 2},
        {"street": "preflop", "action": "raise", "total_to_bb": 6},
        {"street": "preflop", "action": "raise", "total_to_bb": 7},
    ], 7, 2, 100)
    assert limits["min_raise_to_bb"] == 11
    assert not limits["all_in_only"]


def test_call_only_buttons_disable_raise_even_when_stack_allows_it():
    from solvia.advisor import parse_decision

    table = synthetic_table()
    table["buttons"] = [
        {"action_id": "0", "visible": True, "enabled": True},
        {"action_id": "3", "visible": True, "enabled": True},
    ]
    spot = build_spot(table)
    assert spot["limits"]["can_call"]
    assert not spot["limits"]["can_raise"]
    _, error = parse_decision(
        '{"action":"raise","size_bb":2,"reason":"relance"}', spot["limits"]
    )
    assert error == "action IA interdite (raise)"


def test_same_street_recalculates_when_the_bet_changes():
    from solvia.session import SolviaSession

    advisor = Scripted([
        {"action": "raise", "size_bb": 9},
        {"action": "fold", "size_bb": None},
    ])
    session = SolviaSession(advisor, hud_db=None)
    first = session.consider(open_then_button())
    second = session.consider(reraise_then_button())
    repeated = session.consider(reraise_then_button())
    assert first["decision"]["size_bb"] == 9
    assert second["decision"]["action"] == "fold"
    assert repeated is None
    assert advisor.spots[0]["street"] == "preflop"
    assert advisor.spots[0]["to_call_bb"] == 3
    assert advisor.spots[0]["limits"]["min_raise_to_bb"] == 5
    assert advisor.spots[1]["street"] == "preflop"
    assert advisor.spots[1]["street_actions"][-1]["total_to_bb"] == 30
    assert advisor.spots[1]["to_call_bb"] == 21
    assert session.count == 2


def test_new_street_is_a_new_decision():
    from solvia.session import SolviaSession

    advisor = Scripted([
        {"action": "raise", "size_bb": 9},
        {"action": "check", "size_bb": None},
    ])
    session = SolviaSession(advisor, hud_db=None)
    preflop = session.consider(open_then_button())
    flop = session.consider(flop_for_blind())
    assert preflop["street"] == "preflop"
    assert flop["street"] == "flop"
    assert advisor.spots[1]["board"] == ["2C", "7D", "9H"]
    assert "Board: 2♣ 7♦ 9♥" in short_prompt(advisor.spots[1], [])
    assert advisor.spots[1]["limits"]["can_check"] is True


def test_waiting_for_hero_does_not_call_the_model():
    from solvia.session import SolviaSession

    table = open_then_button()
    table["buttons"] = []
    advisor = Scripted([{"action": "fold", "size_bb": None}])
    assert SolviaSession(advisor).consider(table) is None
    assert advisor.spots == []


def test_visible_pmu_psob_pre_action_does_not_call_the_model():
    from solvia.session import SolviaSession

    table = open_then_button()
    table["buttons"] = []
    table["psob_buttons"] = [
        {"action_id": "10", "text_id": "table_action_check_fold_txt", "visible": True},
        {"action_id": "4", "text_id": "btn_check_txt", "visible": True},
    ]
    advisor = Scripted([{"action": "check", "size_bb": None}])

    assert SolviaSession(advisor).consider(table) is None
    assert advisor.spots == []


def test_short_stack_is_still_described_for_the_model():
    table = synthetic_table()
    for player in table["players"].values():
        player["stack"] = "40 BB"
    spot = build_spot(table)
    assert spot["street"] == "preflop"
    assert spot["hero"]["stack_bb"] == 40
    assert spot["limits"]["can_raise"] is True


def test_unconfirmed_cards_abstain_once_without_calling_the_model():
    from solvia.session import SolviaSession

    table = open_then_button()
    table["confidence"]["hero_cards"] = "observed"
    advisor = Scripted([])
    session = SolviaSession(advisor)
    first = session.consider(table)
    second = session.consider(table)
    assert first is None
    assert second is None
    assert advisor.spots == []


def test_parse_accepts_a_legal_raise_and_rejects_a_short_one():
    limits = raise_bounds("preflop", [
        {"street": "preflop", "action": "raise", "total_to_bb": 3},
        {"street": "preflop", "action": "raise", "total_to_bb": 9},
        {"street": "preflop", "action": "raise", "total_to_bb": 30},
    ], 30, 9, 100)
    parsed, error = parse_decision('{"action":"relance","size_bb":51,"reason":"trop cher"}', limits)
    assert error is None and parsed["decision"] == {"action": "raise", "size_bb": 51}
    parsed, error = parse_decision('{"action":"raise","size_bb":9,"reason":"non"}', limits)
    assert parsed is None and error == "taille IA hors limites"
    parsed, error = parse_decision('{"action":"fold","size_bb":null,"reason":"couché"}', limits)
    assert error is None and parsed["decision"]["action"] == "fold"


def test_prompt_mentions_the_new_price_and_the_stat():
    spot = build_spot(reraise_then_button())
    text = prompt_for(spot, [{
        "name": "player-0", "position": "UTG", "hands": 200,
        "lines": ["fold_to_three_bet 70% (70/100, UTG)"],
    }])
    assert "preflop" in text
    assert "30.00 BB" in text
    assert "A♠ K♥" in text
    assert "fold_to_three_bet 70%" in text
    assert "nlhe-cashgame-6max" in text
    assert "fréquence inventée" not in text.lower()


def test_hud_lookup(tmp_path):
    database = tmp_path / "hud.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE players (name TEXT, sample_hands INT, statistics TEXT)")
    connection.execute(
        "INSERT INTO players VALUES (?, ?, ?)",
        ("Villain", 80, json.dumps({
            "vpip": {"successes": 40, "opportunities": 80},
            "pfr": {"successes": 16, "opportunities": 80},
            "three_bet": {"successes": 4, "opportunities": 40},
            "flop_cbet": {"successes": 10, "opportunities": 20},
        })),
    )
    connection.commit()
    connection.close()
    rows = lookup_opponents(
        [{"name": "Villain", "position": "UTG", "folded": False},
         {"name": "Out", "position": "HJ", "folded": True}],
        "preflop",
        database,
    )
    assert len(rows) == 1
    assert rows[0]["hands"] == 80
    text = " ".join(rows[0]["lines"])
    assert "vpip 40/80" in text
    assert "three_bet 4/40" in text
    assert "échantillon" not in text
    assert "flop_cbet" not in text
    assert lookup_opponents(
        [{"name": "Villain", "position": "UTG", "folded": False}], "preflop", tmp_path / "absente.sqlite3",
    ) == []


def _population_db(path):
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE position_stats (name TEXT, context TEXT, position TEXT, "
        "stat_name TEXT, successes INT, opportunities INT)"
    )
    connection.executemany(
        "INSERT INTO position_stats VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("Hero", "6max/6dealt/BTN", "BTN", "vpip", 10, 100),
            ("Villain", "6max/6dealt/UTG", "UTG", "vpip", 40, 80),
            ("Field", "6max/6dealt/UTG", "UTG", "vpip", 20, 100),
            ("Field", "6max/5dealt/UTG", "UTG", "pfr", 18, 100),
        ],
    )
    connection.commit()
    connection.close()


def test_limit_and_population_are_told_to_the_model(tmp_path):
    database = tmp_path / "hud.sqlite3"
    _population_db(database)
    limit = parse_limit("Eindhoven 560234323 | NL Hold'em | 0,05€/0,10€     v.26.7.1.21")
    assert limit["nl"] == 10
    assert limit["label"] == "NL10 (0,05€/0,10€)"
    assert parse_limit("Table sans blinds") is None
    population = lookup_population("preflop", database, exclude=("Hero",))
    assert population["positions"]["UTG"]["vpip"] == (60, 180)
    assert "BTN" not in population["positions"]
    spot = build_spot(open_then_button())
    spot["table_limit"] = limit
    spot["population"] = population
    text = short_prompt(spot, [{"position": "UTG", "name": "player-0", "lines": ["vpip 40/80 (UTG)"]}])
    assert "Limite NL10 (0,05€/0,10€)." in text
    assert "Population" not in text
    assert "toutes limites" not in text
    assert "vpip 40/80 (UTG)" in text
    assert "Pot 4.50 BB" in text
    assert "tapis 100.00 BB" in text
    assert "Aucun outil" in text
    assert "N'ouvre aucun fichier" in text
    assert "nlhe-cashgame-6max" in text
    assert "conseil-cash-pro" not in text
    assert "exploit-6max" not in text
    assert "à suivre" not in text
    assert "échantillon" not in text
    assert "suite gratuite" not in text


def test_format_comes_from_the_title_or_falls_back_to_cash():
    from solvia.game_format import detect_format, resolve_format
    from solvia.session import SolviaSession

    assert detect_format("Eindhoven | NL Hold'em | 0,05€/0,10€") == "cash"
    assert detect_format("Twister 3 joueurs") == "jackpot"
    assert detect_format("MTT 50€ freezeout") == "mtt"
    assert detect_format("table 4") is None
    assert resolve_format("table 4", "auto") == ("cash", "defaut")
    assert resolve_format("Twister", "cash") == ("cash", "option")
    advisor = Scripted([{"action": "fold", "size_bb": None}])
    advice = SolviaSession(advisor).consider(
        open_then_button(), context={"table": "Expresso"})
    assert advice["skill"] == "nlhe-jackpot-sng"
    assert advisor.spots[0]["game_format"] == "jackpot"


def test_session_keeps_limit_and_population_on_the_advice(tmp_path):
    from solvia.session import SolviaSession, render_text

    database = tmp_path / "hud.sqlite3"
    _population_db(database)
    advisor = Scripted([{"action": "fold", "size_bb": None}])
    session = SolviaSession(advisor, hud_db=database)
    advice = session.consider(
        open_then_button(),
        context={"table": "Eindhoven 1 | NL Hold'em | 0,05€/0,10€"},
    )
    assert advice["limit_label"] == "Limite NL10 (0,05€/0,10€)."
    assert "UTG vpip 33% (n=180)" in advice["population_line"]
    assert "Limite NL10" in render_text(advice)
    assert "Population" in render_text(advice)


def test_advice_workspace_receives_the_three_skills(tmp_path, monkeypatch):
    monkeypatch.setenv("TEMP", str(tmp_path))
    monkeypatch.setenv("TMP", str(tmp_path))
    from solvia.advisor import _cursor_workspace

    root = _cursor_workspace()
    for folder in (".cursor/skills", ".agents/skills", ".codex/skills"):
        cash = (root / folder / "nlhe-cashgame-6max" / "SKILL.md").read_text(encoding="utf-8")
        assert "name: nlhe-cashgame-6max" in cash
        contrat = (root / folder / "nlhe-cashgame-6max" / "references" / "contrat.md").read_text(encoding="utf-8")
        assert "size_bb" in contrat
        mtt = (root / folder / "nlhe-mtt" / "SKILL.md").read_text(encoding="utf-8")
        assert "name: nlhe-mtt" in mtt
        jackpot = (root / folder / "nlhe-jackpot-sng" / "SKILL.md").read_text(encoding="utf-8")
        assert "name: nlhe-jackpot-sng" in jackpot
        assert (root / folder / "nlhe-jackpot-sng" / "references" / "profondeurs.md").is_file()
        assert not (root / folder / "conseil-cash-pro").exists()
        assert not (root / folder / "exploit-6max").exists()


def test_live_hud_population_is_readable():
    if not DEFAULT_HUD_DB.is_file():
        pytest.skip("base HUD absente")
    population = lookup_population("preflop", DEFAULT_HUD_DB, exclude=("Itemisaest",))
    pair = population["positions"].get("BTN", {}).get("vpip")
    if pair is None:
        pytest.skip("base HUD vide")
    assert pair[1] > 100 and pair[0] <= pair[1]


def test_advisor_posts_the_spot_and_retries_an_invalid_answer(monkeypatch):
    import urllib.request

    spot = build_spot(open_then_button())
    answers = iter([
        {"choices": [{"message": {"content": "bonjour"}}]},
        {"choices": [{"message": {"content": json.dumps(
            {"action": "raise", "size_bb": 9, "reason": "bouton contre une ouverture"})}}]},
    ])
    seen = []

    def fake_urlopen(request, timeout=0):
        seen.append((request.full_url, request.data, request.header_items()))
        payload = next(answers)

        class Response:
            def read(self):
                return json.dumps(payload).encode()

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    advice = OpenAIAdvisor("http://127.0.0.1:9/v1", "secret-key", model="qwen-test").advise(spot, [])
    assert advice["decision"] == {"action": "raise", "size_bb": 9.0}
    assert advice["source"] == "ia"
    assert len(seen) == 2
    body = seen[0][1].decode()
    user = json.loads(body)["messages"][1]["content"]
    assert "secret-key" not in body
    assert "preflop HÉROS (toi) BTN" in user
    assert any(name == "Ngrok-skip-browser-warning" for name, _value in seen[0][2])


def test_advisor_reports_an_unreachable_model_without_a_solver_decision(monkeypatch):
    import urllib.request

    def fake_urlopen(request, timeout=0):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    spot = build_spot(open_then_button())
    advice = OpenAIAdvisor("http://127.0.0.1:9/v1", "secret-key", model="qwen-test").advise(spot, [])
    assert advice["decision"] is None
    assert advice["reason"] == "modèle IA indisponible (modèle injoignable)"
    assert "secret-key" not in advice["reason"]
    assert "ev_bb" not in advice


def test_missing_model_configuration_is_explicit(monkeypatch):
    monkeypatch.delenv("SOLVIA_BASE_URL", raising=False)
    monkeypatch.delenv("SOLVIA_API_KEY", raising=False)
    monkeypatch.delenv("CODEX_MODEL_API_KEY", raising=False)
    monkeypatch.setattr("solvia.advisor._read_connector_env", lambda: {})
    monkeypatch.setattr("solvia.advisor._read_session_url", lambda: None)
    with pytest.raises(ModelConfigError):
        load_model_settings()


def test_render_names_the_ai_and_not_the_solver():
    text = render_text({
        "decision": {"action": "raise", "size_bb": 9},
        "reason": "valeur au bouton",
        "street": "preflop",
        "source": "ia",
        "model": "qwen-test",
        "opponents": [{"position": "UTG", "lines": ["vpip 40% (40/100, toutes positions)"]}],
    })
    assert "CONSEIL IA [preflop] : RAISE 9.0 BB" in text
    assert "size_bb : 9.0" in text
    assert "ia / qwen-test" in text
    assert "CONSEIL IA" in text


def install_fake_reader(monkeypatch):
    # Tests must be isolated from a PokerStars process running on the host;
    # these fixtures exercise the Qt/PMU reader path.
    monkeypatch.setenv("SOLVIA_SITE", "pmu")

    class FakeReader:
        def __init__(self):
            self._latest = {}
            self.error = None

        def _on_message(self, message, _data):
            payload = message["payload"]
            if payload["type"] == "snapshot":
                self._latest[payload["root"]] = payload["table"]

    def hero_to_act(table):
        if not isinstance(table, dict) or table.get("hero_folded") is not False:
            return False
        buttons = table.get("buttons")
        if not isinstance(buttons, list):
            return False
        active = [button for button in buttons
                  if isinstance(button, dict) and button.get("visible") is True
                  and button.get("enabled") is True
                  and str(button.get("action_id")) in {"0", "3", "4", "23"}]
        response = [button for button in active if str(button.get("action_id")) in {"3", "4"}]
        ids = [str(button.get("action_id")) for button in active]
        return len(response) == 1 and len(ids) == len(set(ids))

    module = types.ModuleType("qt_scene_reader")
    module.QtSceneReader = FakeReader
    module.decode_scene = lambda payload: payload.get("table")
    module.hero_to_act = hero_to_act
    monkeypatch.setitem(sys.modules, "qt_scene_reader", module)


def _record(table):
    return {"payload": {"type": "snapshot", "root": "fenetre", "timestamp": table["timestamp"], "table": table}}


def test_follow_emits_both_moments_of_the_same_street(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    tables = [open_then_button(), reraise_then_button()]
    capture.write_text("\n".join(json.dumps(_record(table)) for table in tables) + "\n", encoding="utf-8")
    advisor = Scripted([
        {"action": "raise", "size_bb": 9},
        {"action": "fold", "size_bb": None},
    ])
    received = []
    follow(capture, advisor, hud_db=str(tmp_path / "absente.sqlite3"), on_advice=received.append)
    assert [item["decision"]["action"] for item in received] == ["raise", "fold"]
    assert received[0]["street"] == received[1]["street"] == "preflop"
    assert advisor.spots[1]["actions"][-1]["total_to_bb"] == 30


def test_cli_prints_an_ai_advice(tmp_path, monkeypatch, capsys):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")
    monkeypatch.setenv("SOLVIA_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("SOLVIA_API_KEY", "secret-key")
    monkeypatch.setattr(
        "solvia.__main__.OpenAIAdvisor",
        lambda *args, **kwargs: Scripted([{"action": "raise", "size_bb": 9}]),
    )
    from solvia.__main__ import main

    assert main(["conseil", str(capture), "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    output = capsys.readouterr().out
    assert "CONSEIL IA [preflop] : RAISE 9.0 BB" in output
    assert "CONSEIL IA" in output
    assert "secret-key" not in output


def test_solvia_source_does_not_call_the_solver():
    text = "\n".join(path.read_text(encoding="utf-8") for path in Path("solvia").glob("*.py"))
    assert "sim6max.advise" not in text
    assert "solved_preflop" not in text
    assert "TexasSolver" not in text
    assert "Agent(" not in text.replace("ReaderAgent(", "")


def test_cursor_model_follows_the_option_then_the_environment_then_the_constant(monkeypatch):
    monkeypatch.delenv("SOLVIA_MODEL", raising=False)
    assert cursor_model(None) == DEFAULT_CURSOR_MODEL
    assert cursor_model("autre-modele") == "autre-modele"
    monkeypatch.setenv("SOLVIA_MODEL", "via-env")
    assert cursor_model(None) == "via-env"
    assert cursor_model("cli") == "cli"


def test_cursor_quota_advisor_reads_the_cli_answer_and_retries(monkeypatch):
    monkeypatch.delenv("SOLVIA_MODEL", raising=False)
    seen = []

    def runner(prompt, model=None, timeout=0):
        seen.append(prompt)
        if len(seen) == 1:
            return "pas du json"
        return '{"action":"raise","size_bb":9,"reason":"bouton"}'

    advice = CursorQuotaAdvisor(runner=runner).advise(build_spot(open_then_button()), [])
    assert advice["decision"] == {"action": "raise", "size_bb": 9.0}
    assert advice["source"] == "ia"
    assert advice["model"] == DEFAULT_CURSOR_MODEL
    assert "Aucun outil" in seen[0]
    assert "preflop HÉROS (toi) BTN" in seen[0]
    assert len(seen) == 2


def test_cursor_command_stays_in_ask_mode(tmp_path, monkeypatch):
    folder = tmp_path / "cursor-agent"
    folder.mkdir()
    (folder / "cursor-agent.ps1").write_text("", encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("SOLVIA_MODEL", raising=False)
    argv = cursor_agent_argv("bonjour", workspace=tmp_path)
    assert argv[argv.index("--mode") + 1] == "ask"
    assert argv[argv.index("--model") + 1] == DEFAULT_CURSOR_MODEL
    assert "--sandbox" not in argv
    assert "--force" not in argv
    assert argv[-1] == "bonjour"


def test_cli_defaults_to_cursor_quota(tmp_path, monkeypatch, capsys):
    install_fake_reader(monkeypatch)
    monkeypatch.delenv("SOLVIA_BASE_URL", raising=False)
    monkeypatch.delenv("SOLVIA_API_KEY", raising=False)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")
    monkeypatch.setattr(
        "solvia.__main__.CursorQuotaAdvisor",
        lambda *args, **kwargs: Scripted([{"action": "fold", "size_bb": None}]),
    )
    from solvia.__main__ import main

    assert main(["conseil", str(capture), "--hud-db", str(tmp_path / "absente.sqlite3")]) == 0
    output = capsys.readouterr().out
    assert "CONSEIL IA [preflop] : FOLD" in output
    assert "ia / script" in output


def test_cursor_uses_node_directly_when_it_is_installed(tmp_path, monkeypatch):
    folder = tmp_path / "cursor-agent" / "versions" / "2026.10.22-aaaa"
    folder.mkdir(parents=True)
    (folder / "node.exe").write_bytes(b"")
    (folder / "index.js").write_text("", encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    argv = cursor_agent_argv("bonjour", workspace=tmp_path)
    assert argv[0].endswith("node.exe")
    assert "powershell.exe" not in argv
    assert argv[argv.index("--mode") + 1] == "ask"


def test_sticker_of_the_solver_program_shows_the_ai_advice():
    from solvia.sticker import StickerState, format_sticker
    from solvia.session import SolviaSession, stamp_for_sticker

    title = "Table test 560999001 | NL"
    advisor = Scripted([{"action": "raise", "size_bb": 9, "reason": "valeur"}])
    session = SolviaSession(advisor, refresh_s=0)
    shown = session.consider(open_then_button(), context={"table": title})
    assert format_sticker(shown) == "RAISE 9 BB"
    assert shown["source_class"] == "IA"
    state = StickerState()
    state.update(shown)
    assert state.background_for(title) == "#2457a6"
    assert state.layout([(7, title)], {7: (0, 0, 800, 600)}.get)[title][0] == "RAISE 9 BB"
    again = session.consider(open_then_button(), context={"table": title})
    assert again["refresh"] is True and len(advisor.spots) == 1
    waiting = open_then_button()
    waiting["buttons"] = []
    cleared = session.consider(waiting, context={"table": title})
    assert cleared["decision"] is None
    state.update(cleared)
    assert title not in state.layout([(7, title)], {7: (0, 0, 800, 600)}.get)
    assert stamp_for_sticker({"decision": {"action": "call", "size_bb": 3}})["decision"]["size_bb"] == 3


def test_live_mode_writes_the_sticker_journal(tmp_path, monkeypatch, capsys):
    install_fake_reader(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SOLVIA_BASE_URL", raising=False)
    monkeypatch.delenv("SOLVIA_API_KEY", raising=False)
    started = []

    class FakeSticker:
        def poll(self):
            return None

        def terminate(self):
            return None

    monkeypatch.setattr(
        "solvia.__main__.start_sticker",
        lambda path: started.append(Path(path)) or FakeSticker(),
    )
    monkeypatch.setattr(
        "solvia.__main__.CursorQuotaAdvisor",
        lambda *args, **kwargs: Scripted([{"action": "raise", "size_bb": 9}]),
    )
    capture = tmp_path / "capture.jsonl"
    table = open_then_button()
    capture.write_text(json.dumps(_record(table)) + "\n", encoding="utf-8")
    from solvia.__main__ import main

    assert main([
        "suivre", str(capture), "--suivre", "--inactivite", "0.05",
        "--hud-db", str(tmp_path / "absente.sqlite3"),
    ]) == 0
    assert started and started[0].is_file()
    payload = json.loads(started[0].read_text(encoding="utf-8").splitlines()[0])
    assert payload["source_class"] == "IA"
    assert payload["decision"]["action"] == "raise"
    assert payload["decision"]["total_bb"] == 9
    assert "Sticker :" in capsys.readouterr().out


def test_acp_command_stays_open_in_ask_mode(tmp_path, monkeypatch):
    folder = tmp_path / "cursor-agent" / "versions" / "2026.10.22-aaaa"
    folder.mkdir(parents=True)
    (folder / "node.exe").write_bytes(b"")
    (folder / "index.js").write_text("", encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("SOLVIA_MODEL", raising=False)
    argv = cursor_agent_acp_argv(workspace=tmp_path)
    assert argv[argv.index("--mode") + 1] == "ask"
    assert argv[argv.index("--model") + 1] == DEFAULT_CURSOR_MODEL
    assert argv[-1] == "acp"
    assert "-p" not in argv
    assert "--sandbox" not in argv
    assert "--force" not in argv


def test_one_acp_process_answers_two_prompts(tmp_path):
    script = tmp_path / "fake_acp.py"
    script.write_text(
        "import json, sys\n"
        "def read():\n"
        "    line = sys.stdin.buffer.readline()\n"
        "    if not line:\n"
        "        return None\n"
        "    return json.loads(line.decode('utf-8'))\n"
        "def write(obj):\n"
        "    sys.stdout.buffer.write((json.dumps(obj) + '\\n').encode('utf-8'))\n"
        "    sys.stdout.buffer.flush()\n"
        "n = 0\n"
        "while True:\n"
        "    msg = read()\n"
        "    if msg is None:\n"
        "        break\n"
        "    method = msg.get('method')\n"
        "    mid = msg.get('id')\n"
        "    if method == 'initialize':\n"
        "        assert 'clientCapabilities' in msg['params']\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'protocolVersion':1}})\n"
        "    elif method == 'session/new':\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'sessionId':'s1'}})\n"
        "    elif method == 'session/set_mode':\n"
        "        assert msg['params']['modeId'] == 'ask'\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{}})\n"
        "    elif method == 'session/prompt':\n"
        "        n += 1\n"
        "        if n == 1:\n"
        "            write({'jsonrpc':'2.0','id':900,'method':'session/request_permission','params':{}})\n"
        "            reply = read()\n"
        "            assert reply['result']['outcome']['outcome'] == 'selected'\n"
        "            assert reply['result']['outcome']['optionId'] == 'reject-once'\n"
        "        text = '{\"action\":\"check\",\"size_bb\":null,\"reason\":\"n%d\"}' % n\n"
        "        write({'jsonrpc':'2.0','method':'session/update','params':{'sessionId':'s1','update':{'sessionUpdate':'agent_message_chunk','content':{'type':'text','text':text}}}})\n"
        "        write({'jsonrpc':'2.0','id':mid,'result':{'stopReason':'end_turn'}})\n"
        "    else:\n"
        "        write({'jsonrpc':'2.0','id':mid,'error':{'code':-32601,'message':'unsupported'}})\n",
        encoding="utf-8",
    )
    session = CursorAcpSession(
        argv=[sys.executable, "-u", str(script)],
        workspace=tmp_path,
        timeout=10,
    )
    session.start()
    try:
        first = session.ask("un")
        pid = session._proc.pid
        second = session.ask("deux")
        assert session._proc.pid == pid
        assert session._proc.poll() is None
    finally:
        session.close()
    assert '"reason": "n1"' in first or '"reason":"n1"' in first
    assert "n2" in second


def test_cursor_advisor_reuses_the_open_session():
    class FakeSession:
        def __init__(self):
            self.starts = 0
            self.prompts = []
            self.closed = 0

        def start(self):
            self.starts += 1

        def ask(self, prompt, timeout=None):
            self.prompts.append(prompt)
            return '{"action":"fold","size_bb":null,"reason":"ok"}'

        def close(self):
            self.closed += 1

    fake = FakeSession()
    advisor = CursorQuotaAdvisor(session=fake)
    first = advisor.advise(build_spot(open_then_button()), [])
    second = advisor.advise(build_spot(reraise_then_button()), [])
    advisor.close()
    assert fake.starts == 1
    assert len(fake.prompts) == 2
    assert first["decision"]["action"] == second["decision"]["action"] == "fold"
    assert fake.closed == 1


def test_follow_closes_the_advisor_at_the_end(tmp_path, monkeypatch):
    install_fake_reader(monkeypatch)
    capture = tmp_path / "capture.jsonl"
    capture.write_text(json.dumps(_record(open_then_button())) + "\n", encoding="utf-8")

    class Tracking:
        def __init__(self):
            self.opened = 0
            self.closed = 0

        def open(self):
            self.opened += 1

        def close(self):
            self.closed += 1

        def advise(self, spot, stats, memory=None):
            return {
                "decision": {"action": "fold", "size_bb": None},
                "source": "ia", "label": "IA", "reason": "script",
                "model": "script", "street": spot["street"], "hand": spot.get("hand"),
            }

    advisor = Tracking()
    follow(capture, advisor, hud_db=str(tmp_path / "absente.sqlite3"), on_advice=lambda _item: None)
    assert advisor.opened == 1
    assert advisor.closed == 1


def test_build_spot_rejects_a_missing_table():
    with pytest.raises(Abstain):
        build_spot(None)


def test_briefing_injects_only_the_table_format():
    from solvia.advisor import skill_briefing
    mtt = skill_briefing("mtt")
    assert "nlhe-mtt/references/contrat.md" in mtt
    assert "nlhe-cashgame-6max" not in mtt and "nlhe-jackpot-sng" not in mtt
    assert "ICM risk premium et tables finales" in mtt
    assert "nlhe-cashgame-6max/references/profondeurs.md" in skill_briefing(None)
