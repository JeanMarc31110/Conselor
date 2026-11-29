"""Fixture réelle : lecteur Qt, stats HUD, prompt envoyé au modèle simulé."""
import json
import sqlite3
from pathlib import Path

from solvia.session import SolviaSession, prepare_reader, prompt_for

FIXTURE = (Path(__file__).resolve().parents[1] / "solvia" / "table_reader"
           / "tests_fixtures" / "phase23c" / "3_participants.jsonl")


class Scripted:
    def __init__(self):
        self.spots = []
        self.stats = []

    def advise(self, spot, stats, memory=None):
        self.spots.append(spot)
        self.stats.append(stats)
        return {
            "decision": {"action": "fold", "size_bb": None},
            "source": "ia",
            "label": "IA",
            "reason": "script",
            "model": "script",
            "street": spot["street"],
            "hand": spot.get("hand"),
        }


def test_phase23c_goes_from_the_reader_to_stats_and_the_prompt(tmp_path):
    prepare_reader()
    from qt_scene_reader import QtSceneReader, decode_scene

    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    observed = decode_scene(raw["payload"])
    assert observed["hero_cards"] == ["2C", "KC"]
    reader = QtSceneReader()
    reader._on_message({"type": "send", "payload": raw["payload"]}, None)
    table = dict(next(iter(reader._latest.values())))
    assert table["hero_position"] == "BTN"
    assert table["confidence"]["hero_cards"] == "unknown"
    # Une seule capture ne suffit pas au lecteur pour confirmer les cartes.
    # On pose l'état qu'il écrit lui-même après cette preuve.
    table["hero_cards"] = list(observed["hero_cards"])
    confidence = dict(table["confidence"])
    confidence["hero_cards"] = "confirmed"
    table["confidence"] = confidence

    database = tmp_path / "hud.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE players (name TEXT, sample_hands INT, statistics TEXT)")
    connection.execute(
        "INSERT INTO players VALUES (?, ?, ?)",
        ("shiptriple794", 80, json.dumps({
            "vpip": {"successes": 40, "opportunities": 80},
            "pfr": {"successes": 16, "opportunities": 80},
        })),
    )
    connection.execute(
        "CREATE TABLE position_stats (name TEXT, context TEXT, position TEXT, "
        "stat_name TEXT, successes INT, opportunities INT)"
    )
    connection.execute(
        "INSERT INTO position_stats VALUES (?, ?, ?, ?, ?, ?)",
        ("IsidoritoFish", "6max", "BB", "vpip", 30, 90),
    )
    connection.commit()
    connection.close()

    advisor = Scripted()
    advice = SolviaSession(advisor, hud_db=database).consider(
        table, context={"table": table["table"]})
    assert advice["decision"]["action"] == "fold"
    assert "NL2" in advice["limit_label"]
    text = prompt_for(advisor.spots[0], advisor.stats[0])
    assert "BTN" in text
    assert "2♣ K♣" in text
    assert "shiptriple794" in text
    assert "vpip 40/80" in text
    assert advisor.spots[0]["hero"]["name"] == "Itemisaest"
