"""Lance Solvia depuis son propre dossier.

  .venv\\Scripts\\python.exe solvia.py conseil CAPTURE.jsonl
  .venv\\Scripts\\python.exe solvia.py suivre  CAPTURE.jsonl --suivre

Le programme lit la capture du lecteur Qt et les stats HUD. Codex est le backend
par défaut ; --backend cursor sélectionne Cursor. --model-url vise un serveur OpenAI-compatible.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from solvia.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
