import sys
import types

import pytest


@pytest.fixture
def probe(monkeypatch):
    previous = sys.modules.pop("qt_scene_probe", None)
    monkeypatch.setitem(sys.modules, "frida", types.ModuleType("frida"))
    import qt_scene_probe
    yield qt_scene_probe
    sys.modules.pop("qt_scene_probe", None)
    if previous is not None:
        sys.modules["qt_scene_probe"] = previous


def test_options_off_keeps_source_byte_for_byte(probe):
    assert probe.build_source({}) == probe.SOURCE


def test_budget_replaces_only_snapshot_budget_literal(probe):
    source = probe.build_source({"POKERLIVE_SNAPSHOT_BUDGET_MS": "250"})
    assert "Date.now()-started>250" in source
    assert "Date.now()-started>100" not in source
    assert source.count("Date.now()-started>250") == 1


@pytest.mark.parametrize("value", ["", "99", "301", "250.0", "abc", 250.5])
def test_invalid_budget_warns_and_uses_100(probe, value):
    with pytest.warns(UserWarning, match="using 100"):
        source = probe.build_source({"POKERLIVE_SNAPSHOT_BUDGET_MS": value})
    assert source == probe.SOURCE


def test_single_table_per_tick_is_opt_in_and_round_robin(probe):
    baseline = probe.build_source({})
    source = probe.build_source({"POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK": "1"})
    assert "roots.sort((a,b)=>(lastTable.get(a.toString())||0)-(lastTable.get(b.toString())||0))" in source
    assert "observeHistorySnapshot(root,scene);break;" in source
    assert "roots.sort(" not in baseline
    assert "observeHistorySnapshot(root,scene);break;" not in baseline


def test_skip_replayer_is_opt_in(probe):
    baseline = probe.build_source({})
    source = probe.build_source({"POKERLIVE_SKIP_REPLAYER_WINDOWS": "1"})
    assert 'if(title.startsWith("Replayer"))continue;' in source
    assert 'if(title.startsWith("Replayer"))continue;' not in baseline


def test_options_can_be_enabled_together(probe):
    source = probe.build_source({
        "POKERLIVE_SNAPSHOT_BUDGET_MS": "250",
        "POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK": "1",
        "POKERLIVE_SKIP_REPLAYER_WINDOWS": "1",
    })
    assert "Date.now()-started>250" in source
    assert "observeHistorySnapshot(root,scene);break;" in source
    assert 'if(title.startsWith("Replayer"))continue;' in source


def test_javascript_syntax_when_node_is_available(probe, tmp_path):
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = probe.build_source({
        "POKERLIVE_SNAPSHOT_BUDGET_MS": "250",
        "POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK": "1",
        "POKERLIVE_SKIP_REPLAYER_WINDOWS": "1",
    })
    # Replace Frida's native API surface so Node can parse the injected script.
    path = tmp_path / "scene.js"
    path.write_text(source, encoding="utf-8")
    # `node --check` parses without evaluating Frida globals.
    result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
