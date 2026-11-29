"""Correctifs session 2026-11-09 : format des observations, BET préflop, notation 86o, dédup QQ."""
import json
import sqlite3

from solvia import auto_observations as auto
from solvia.advisor import _hero_cards_text, _legal_line, parse_decision
from solvia.pmu_hand_history import parse_session_xml
from solvia.solver_preflop import hand_class
from solvia.spot import build_spot, raise_bounds, situation_key

_GAME = """
 <game gamecode="{code}">
  <general><startdate>2026-11-09 11:52:17</startdate><players>
   <player bet="{a}" chips="25" dealer="1" name="Hero" seat="1" win="{w}"/>
   <player bet="{b}" chips="25" dealer="0" name="Vilain" seat="2" win="0"/>
  </players></general>
  <round no="0"><action no="1" player="Hero" sum="{sb}" type="1"/><action no="2" player="Vilain" sum="{bb}" type="2"/></round>
  <round no="1"><cards player="Hero" type="Pocket">SQ CQ</cards><cards player="Vilain" type="Pocket">X X</cards>
   <action no="3" player="Hero" sum="{r}" type="23"/><action no="4" player="Vilain" sum="0" type="0"/></round>
 </game>"""


def _session(general, code="g1"):
    game = _GAME.format(code=code, a="0,25€", b="0,10€", w="0,35€", sb="0,05€", bb="0,10€", r="0,25€")
    return ('<?xml version="1.0" encoding="utf-8"?>\n<session sessioncode="s1">\n <general>'
            + general + "</general>" + game + "\n</session>").encode("utf-8")


CASH = "<gametype>Holdem NL 0,10€/0,25€</gametype><tablename>Hervey Bay, 854361805</tablename>"
TWISTER = ("<gametype>Holdem NL</gametype><tablename>Flash Twister 1€, 1213686513</tablename>"
           "<tournamentcode>1213686512</tournamentcode><tournamentname>Flash Twister 1€</tournamentname>")
MTT = ("<gametype>Holdem NL</gametype><tablename>MS#118 3000€ PKO, 1184894857</tablename>"
       "<tournamentname>MS#118 3000€ PKO</tournamentname>")


def test_session_general_gametype_is_inherited_by_each_game():
    cash = parse_session_xml(_session(CASH))[0]
    assert cash["game_format"] == "cash"
    assert cash["gametype"] == "Holdem NL 0,10€/0,25€"
    assert "Hervey Bay" in cash["table_title"]
    twister = parse_session_xml(_session(TWISTER))[0]
    assert twister["game_format"] == "jackpot"
    mtt = parse_session_xml(_session(MTT))[0]
    assert mtt["game_format"] == "mtt" and mtt["format_tags"]["bounty"] == "pko"
    # Un XML de tournoi ne doit jamais devenir cash.
    assert {twister["game_format"], mtt["game_format"]}.isdisjoint({"cash"})


def test_session_without_general_stays_unknown():
    data = ('<session sessioncode="s">' + _GAME.format(
        code="g", a="1", b="1", w="2", sb="0,5", bb="1", r="1") + "</session>").encode("utf-8")
    assert parse_session_xml(data)[0]["game_format"] == "unknown"


def _insert_unknown(database, source_file, gamecode, name="Vilain"):
    auto.ensure_auto_schema(database)
    tags = {"structure": "unknown"}
    with sqlite3.connect(database) as connection:
        connection.execute(
            "INSERT INTO auto_observations (room, name, gamecode, rule_id, text, observed_at, source_file, "
            "evidence_json, rule_version, game_format, format_tags) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            ("pmu", name, gamecode, "preflop_open_flop_cbet", "texte", "2026-11-09T10:52:00+00:00",
             str(source_file), json.dumps({"game_format": "unknown", "format_tags": tags}),
             auto.RULE_VERSION, "unknown", json.dumps(tags)))


def test_reclassify_unknown_observations_from_cash_xml(tmp_path):
    from solvia.player_notes import get_note, set_note
    database = tmp_path / "notes.sqlite3"
    cash_xml = tmp_path / "cash.xml"
    cash_xml.write_bytes(_session(CASH, code="g-cash"))
    twister_xml = tmp_path / "twister.xml"
    twister_xml.write_bytes(_session(TWISTER, code="g-tw"))
    set_note("pmu", "Vilain", "note manuelle", game_format="cash", db_path=database)
    _insert_unknown(database, cash_xml, "g-cash")
    _insert_unknown(database, twister_xml, "g-tw", name="Autre")
    _insert_unknown(database, tmp_path / "absent.xml", "g-x", name="Fantome")
    backups = tmp_path / "bk"

    first = auto.reclassify_unknown_formats(database, backup_dir=backups)
    assert first["reclassified"] == 1 and first["by_format"] == {"cash": 1}
    assert first["unresolved"] == 2  # tournoi (pas cash) et XML absente : laissés tels quels
    assert first["backup"] and list(backups.glob("*.sqlite3"))
    row = auto.list_auto_observations("pmu", "Vilain", game_format="cash", db_path=database)[0]
    assert json.loads(row["evidence_json"])["game_format"] == "cash"
    assert json.loads(row["format_tags"])["structure"] == "cash"
    assert len(auto.list_auto_observations(game_format="unknown", db_path=database)) == 2
    assert get_note("pmu", "Vilain", game_format="cash", db_path=database)["note"] == "note manuelle"

    second = auto.reclassify_unknown_formats(database, backup_dir=backups)
    assert second["reclassified"] == 0 and second["backup"] is None
    assert len(list(backups.glob("*.sqlite3"))) == 1


def _bb_limped_preflop():
    return raise_bounds("preflop", [{"street": "preflop", "action": "call", "total_to_bb": 1}], 1, 1, 99)


def test_preflop_aggression_is_always_a_raise_with_same_total():
    limits = _bb_limped_preflop()
    parsed, error = parse_decision('{"action":"bet","size_bb":5.5,"reason":"iso"}', limits)
    assert error is None and parsed["decision"] == {"action": "raise", "size_bb": 5.5}
    parsed, error = parse_decision('{"action":"raise","size_bb":4,"reason":"iso"}', limits)
    assert error is None and parsed["decision"] == {"action": "raise", "size_bb": 4.0}
    parsed, error = parse_decision('{"action":"check","size_bb":null,"reason":"x"}', limits)
    assert error is None and parsed["decision"]["action"] == "check"
    line = _legal_line({"street": "preflop", "limits": limits})
    assert "bet" not in line.replace("raise", "")
    assert "raise mini (total) 2.00 BB" in line


def test_postflop_bet_is_unchanged():
    limits = raise_bounds("flop", [], 0, 0, 50)
    parsed, error = parse_decision('{"action":"bet","size_bb":2,"reason":"x"}', limits)
    assert error is None and parsed["decision"] == {"action": "bet", "size_bb": 2.0}
    assert "bet mini 1.00 BB" in _legal_line({"street": "flop", "limits": limits})


def test_preflop_hero_cards_carry_the_solver_class():
    spot = {"street": "preflop", "hero": {"cards": ["8C", "6S"]}}
    text = _hero_cards_text(spot)
    assert "(main 86o, dépareillée)" in text and hand_class(["8C", "6S"]) == "86o"
    assert "(main T9s, assortie)" in _hero_cards_text({"street": "preflop", "hero": {"cards": ["10H", "9H"]}})
    assert "(main QQ, paire)" in _hero_cards_text({"street": "preflop", "hero": {"cards": ["QC", "QS"]}})
    assert "main" not in _hero_cards_text({"street": "flop", "hero": {"cards": ["8C", "6S"]}})


def _spot(to_call, call_all_in=False):
    return {"hand": "9159509349", "street": "preflop", "actions": [{"position": "SB", "action": "raise"}],
            "board": [], "hero": {"cards": ["QC", "QS"]}, "to_call_bb": to_call,
            "limits": {"to_call_bb": to_call, "call_all_in": call_all_in}}


def test_same_history_but_facing_a_shove_is_a_new_decision():
    assert situation_key(_spot(8.52)) != situation_key(_spot(76.48, call_all_in=True))
    assert situation_key(_spot(8.52)) == situation_key(_spot(8.52))


def test_hero_done_forgets_the_last_situation():
    from solvia.orchestrator import Orchestrator

    class Silent:
        def advise(self, spot, stats, memory=None):
            raise AssertionError("aucun appel modèle attendu")

    orch = Orchestrator(Silent(), hud_db=None)
    try:
        watch = orch._ensure("0xroot", "Hervey Bay 854361805")
        watch._last = ("ancienne", "clé")
        orch.feed({"type": "hero_done", "root": "0xroot", "hand": "9159509349"})
        assert watch._last is None
    finally:
        closer = getattr(orch, "close", None)
        if closer:
            closer()

def test_incomplete_reader_history_reaches_the_prompt():
    from support import synthetic_table
    from solvia.advisor import _table_lines
    table = synthetic_table()
    assert build_spot(table).get("history_incomplete") is None
    table["action_history_incomplete"] = {"missing": 2, "reason": "pot incohérent"}
    spot = build_spot(table)
    assert spot["history_incomplete"].startswith("ATTENTION historique incomplet : 2 action(s)")
    lines = _table_lines(spot)
    assert spot["history_incomplete"] in lines
    assert lines.index(spot["history_incomplete"]) == next(
        i for i, line in enumerate(lines) if line.startswith("Historique:")) + 1