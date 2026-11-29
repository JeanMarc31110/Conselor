import pytest


@pytest.fixture(autouse=True)
def _cursor_backend_for_legacy_tests(request, monkeypatch):
    """Les anciens tests visent le chemin Cursor ; test_codex_backend vérifie le défaut codex."""
    if request.module.__name__.endswith("test_codex_backend"):
        return
    monkeypatch.setenv("SOLVIA_BACKEND", "cursor")
