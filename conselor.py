"""Lance Conselor depuis son dossier.

  .venv\\Scripts\\python.exe conselor.py suivre CAPTURE.jsonl --suivre
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from solvia.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
