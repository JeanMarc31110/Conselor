"""Affiche le conseil Solvia dans le sticker de table."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def start_sticker(follow_path, popen=subprocess.Popen):
    """Lance l'overlay de conseil, branché sur le journal Solvia."""
    if os.environ.get("SOLVIA_STICKER", "1") == "0":
        return None
    root = Path(__file__).resolve().parents[1]
    return popen(
        [sys.executable, "-m", "solvia.sticker", "--follow", str(follow_path)],
        cwd=str(root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


class StickerLog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self.path.open("a", encoding="utf-8")

    def write(self, advice):
        self._handle.write(json.dumps(advice, ensure_ascii=False, default=str) + "\n")
        self._handle.flush()

    def close(self):
        self._handle.close()
