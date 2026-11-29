"""Ancien point d'entrée du suivi. Le flux est celui de l'orchestrateur."""
from .orchestrator import (  # noqa: F401
    Orchestrator,
    configure_stdio,
    follow,
    iter_payloads,
    prompt_for,
    render_text,
    show_on_console,
    stamp_for_sticker,
)
from .reader_agent import prepare_reader, reader_dir, render_table, snapshot_payloads  # noqa: F401

SolviaSession = Orchestrator
