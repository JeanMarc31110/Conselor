"""Historique d'actions PMU cash complet : lignes natives répétées "(N)" et filet de sécurité.

Fixtures : extraits de captures réelles (tests_fixtures/lecteur_20261109). Les
attendus viennent des XML PMU de ces mains (attendus_xml.json), pas du lecteur.
"""
import gzip
import json
from pathlib import Path

import pytest

from qt_action_history import NativeActionLedger, _split_action_label, decode_native_history
from qt_model_history import Unresolved, missing_units, model_units, reconstruct
from qt_scene_reader import QtSceneReader

FIXTURES = Path(__file__).resolve().parents[1] / "tests_fixtures" / "lecteur_20261109"
EXPECTED = json.loads((FIXTURES / "attendus_xml.json").read_text(encoding="utf-8"))
# Drapeaux de lancer_session.ps1 (configuration réelle du lecteur).
LIVE_FLAGS = ("POKERLIVE_RECONCILE_PENDING_AMOUNTS", "POKERLIVE_RETAIN_FOLDED_PARTICIPANTS",
              "POKERLIVE_RESOLVE_ALLIN_LABEL", "POKERLIVE_RECOVER_MISSING_CHECKS",
              "POKERLIVE_HISTORY_POT_GUARD", "POKERLIVE_RECOVER_BB_PREFLOP_CHECK",
              "POKERLIVE_RECOVER_MISSING_ACTIONS", "POKERLIVE_RECOVER_BLIND_BASELINE",
              "POKERLIVE_INFER_CLOSING_CALLS")


@pytest.fixture
def live_flags(monkeypatch):
    for name in LIVE_FLAGS:
        monkeypatch.setenv(name, "1")
    monkeypatch.delenv("POKERLIVE_MODEL_HISTORY", raising=False)
    return monkeypatch


def _history(table):
    rows = list(table.get("action_history") or []) + [
        e for e in table.get("actions") or [] if e.get("street") != "preflop"]
    return [[e["street"], e["seat"], e["action"],
             None if e.get("total_bb") is None else round(e["total_bb"], 2)] for e in rows]


def _replay(name, mutate=None):
    case = EXPECTED[name]
    archive = FIXTURES / case["file"]
    if not archive.is_file():
        pytest.skip("capture absente : " + archive.name)
    wanted = {d["ts"]: d for d in case["decisions"]}
    reader, seen = QtSceneReader(), {}
    with gzip.open(archive, "rt", encoding="utf-8") as stream:
        for raw in stream:
            payload = json.loads(raw)["payload"]
            if mutate and payload.get("type") == "snapshot":
                payload = mutate(payload, wanted)
            reader._on_message({"type": "send", "payload": payload}, None)
            table = reader._latest.get(payload.get("root")) if payload.get("type") == "snapshot" else None
            if table and table.get("hand") == case["hand"] and table.get("timestamp") in wanted:
                seen[table["timestamp"]] = json.loads(json.dumps(table))
    return case, seen


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_history_at_each_hero_decision_matches_pmu_xml(live_flags, name):
    case, seen = _replay(name)
    assert set(seen) == {d["ts"] for d in case["decisions"]}
    for decision in case["decisions"]:
        table = seen[decision["ts"]]
        assert _history(table) == decision["actions"], (name, decision["ts"], table.get("action_history_status"))
        assert table["action_history_confirmed"] is True
        assert table["action_history_incomplete"] is None


def test_qq_shove_has_hero_4bet_and_villain_shove(live_flags):
    case, seen = _replay("qq_relance_repetee")
    last = seen[max(seen)]
    assert _history(last) == [
        ["preflop", "5", "FOLD", None], ["preflop", "6", "RAISE", 2.48], ["preflop", "10", "FOLD", None],
        ["preflop", "1", "RAISE", 11.0], ["preflop", "3", "FOLD", None],
        ["preflop", "6", "RAISE", 23.52], ["preflop", "1", "RAISE", 100.0]]
    native = last["native_action_history"]
    assert native["6"]["streets"]["preflop"][0]["repeat"] == 2
    assert native["1"]["streets"]["preflop"][0]["repeat"] == 2


def test_without_safety_net_the_repeated_rows_are_missed(live_flags):
    """Comportement d'avant : le compteur "(2)" n'émet aucun insert natif."""
    live_flags.setenv("POKERLIVE_MODEL_HISTORY", "0")
    case, seen = _replay("qq_relance_repetee")
    last = seen[max(seen)]
    assert len(_history(last)) == 5
    assert last["action_history_confirmed"] is False


def test_unverifiable_reconstruction_is_flagged_incomplete_not_invented(live_flags):
    """Pot contradictoire au moment de la décision : rien n'est inventé, l'historique est marqué incomplet."""
    last_ts = max(d["ts"] for d in EXPECTED["qq_relance_repetee"]["decisions"])

    def corrupt_pot(payload, wanted):
        if payload.get("timestamp", 0) < last_ts - 2500:
            return payload
        records = []
        for record in payload.get("records", []):
            if record.get("type") == "CCompletePotData":
                values = dict(record.get("values") or {})
                values["sAmountInBB"] = "999<span>&nbsp;</span>{ref:table_amounts_in_bigblind_txt}"
                record = dict(record, values=values)
            records.append(record)
        return dict(payload, records=records)

    case, seen = _replay("qq_relance_repetee", mutate=corrupt_pot)
    last = seen[max(seen)]
    assert last["action_history_confirmed"] is False
    assert last["action_history_incomplete"]["missing"] == 2
    assert "pot incohérent" in last["action_history_incomplete"]["reason"]
    assert last["action_history_status"].startswith("Historique incomplet")
    assert len(_history(last)) == 5  # les 5 actions lues, aucune action supposée


def test_repeat_label_is_split_for_any_count():
    assert _split_action_label("{ref:bet_type_raise_short_txt}(2)") == ("bet_type_raise_short_txt", 2)
    assert _split_action_label("{ref:action_call_txt}(3)") == ("action_call_txt", 3)
    assert _split_action_label("action_call_txt") == ("action_call_txt", 1)
    assert _split_action_label("table_pz_all_in_txt") == ("table_pz_all_in_txt", 1)


def _table(rows):
    table = {"seats": {"a": {"seat": "1", "avatar": "p1"}, "b": {"seat": "3", "avatar": "p3"}},
             "players": {"p1": {"name": "Un"}, "p3": {"name": "Trois"}}}
    records = [{"type": "native_history", "seat": seat, "player": name,
                "rows": [{"index": i, "street": street, "actions": [{"index": n, "label": label}
                                                                    for n, label in enumerate(labels)]}
                         for i, (street, labels) in enumerate(zip(
                             ("table_pre_flop_txt", "table_flop_txt", "table_turn_txt", "table_river_txt"),
                             streets))]}
               for seat, name, streets in rows]
    decode_native_history(table, records)
    return table


def test_model_units_unfold_repeats_and_count_missing_actions():
    table = _table([("1", "Un", (["{ref:bet_type_raise_short_txt}(2)", "table_pz_all_in_txt"], [], [], [])),
                    ("3", "Trois", (["{ref:action_call_txt}(2)"], [], [], []))])
    assert table["native_history_valid"] is True
    units = model_units(table)
    assert [(u["index"], u["k"], u["action"]) for u in units[("1", "preflop")]] == [
        (0, 1, "RAISE"), (0, 2, "RAISE"), (1, 1, None)]
    one = [{"seat": "1", "street": "preflop"}, {"seat": "3", "street": "preflop"}]
    assert missing_units(table, one) == 3


def test_reconstruct_refuses_out_of_turn_order():
    """Le BB a parlé alors que le SB, premier de parole, n'a aucune action native."""
    table = _table([("1", "Un", ([], [], [], [])),
                    ("3", "Trois", (["btn_check_txt"], [], [], []))])
    table.update(boards={"normal": []}, positions={"1": "SB", "3": "BB"},
                 confidence={"positions": "confirmed"}, seat_bets={}, pots=[])
    with pytest.raises(Unresolved, match="ordre de parole"):
        reconstruct(table, {"events": []}, 0)


def test_safety_net_is_on_by_default(monkeypatch):
    monkeypatch.delenv("POKERLIVE_MODEL_HISTORY", raising=False)
    assert NativeActionLedger().model_history is True
    monkeypatch.setenv("POKERLIVE_MODEL_HISTORY", "0")
    assert NativeActionLedger().model_history is False