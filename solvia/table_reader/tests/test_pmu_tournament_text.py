import copy
import json
from pathlib import Path

from qt_scene_probe import SOURCE
from qt_scene_reader import decode_scene


ROOT = Path(__file__).resolve().parents[3]


def test_probe_collects_visible_nonhero_labeled_text_without_live_client():
    assert 'const tournamentLabel=' in SOURCE
    assert 'node.label.length>160||!tournamentLabel.test(node.label)' in SOURCE
    assert 'tournamentTextCount>=80' in SOURCE
    assert 'owner.seat.hero==="true"' in SOURCE
    assert 'type:"table_text"' in SOURCE


def test_synthetic_scene_snapshot_carries_decoded_tournament_info():
    fixture = json.loads((ROOT / "tests" / "fixtures" / "pmu_tournament" / "mtt_pko.json").read_text(encoding="utf-8"))
    snapshot = {
        "type": "snapshot", "complete": True, "table": "PMU MTT Turbo PKO 721 | Hold'em",
        "root": "0x1", "timestamp": 100,
        "records": [
            {"type": "header", "object": "header", "label": "ID: 123",
             "chain": [{"name": "tableHeaderButtonsAreaLoader", "visible": "true"}]},
            {"type": "CSeatData", "object": "seat1",
             "values": {"bHHReplayerFlag": "false", "bIsItMe": "true", "iSeatIndex": "1"},
             "avatar": "avatar1"},
            {"type": "CAvatarElementData", "object": "avatar1",
             "values": {"bIsFolded": "false", "sPlayerNickname": "Hero"}},
            *copy.deepcopy(fixture["records"]),
        ],
    }
    table = decode_scene(snapshot)
    assert table is not None
    assert table["tournament_info"]["speed"] == "turbo"
    assert table["tournament_info"]["ante"] == 50
    assert table["tournament_info"]["level"] == 4
    assert table["tournament_info"]["remaining"] == 125
