"""Ignore les tests de capture quand les journaux ne sont pas dans le dépôt."""
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent

# Ces modules relisent des captures PMU qui restent sur la machine.
_REQUIRED = {
    "test_qt_lecteur_20261019": HERE / "tests_fixtures" / "lecteur_20261019",
    "test_qt_lecteur_20261020": HERE / "tests_fixtures" / "lecteur_20261019",
    "test_qt_lecteur_20261020b": HERE / "tests_fixtures" / "lecteur_20261020",
    "test_qt_lecteur_20261021": HERE / "temp" / "lecteur_20261020b" / "verify_replays.py",
    "test_qt_phase23": HERE / "logs" / "tree-snapshot-20260923-234613.json",
    "test_qt_scene_reader": HERE / "logs" / "tree-snapshot-20260923-234748.json",
    "test_qt_phasee0": HERE / "tests_fixtures" / "phaseE0",
    "test_qt_e5c_pending_amounts": HERE / "tests_fixtures" / "e5c_pending_amount_l335.jsonl.gz",
    "test_qt_reliability": HERE / "logs" / "live-validation-20260923-010653-212908.json",
    "test_qt_card_evidence": HERE / "logs" / "qt-resources-20260923-174708" / "manifest.json",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        needed = _REQUIRED.get(Path(str(item.fspath)).stem)
        if needed is not None and not needed.exists():
            item.add_marker(pytest.mark.skip(reason="captures du lecteur absentes"))
