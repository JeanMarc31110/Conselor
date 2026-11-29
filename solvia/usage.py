"""Tokens par tour Codex (notification app-server `thread/tokenUsage/updated`).

Une ligne JSON par tour dans codex-usage.jsonl, a cote du journal de session.
Jamais bloquant : toute erreur d'ecriture est ignoree.
"""
from __future__ import annotations

import json
import os
import statistics
import threading
import time
from pathlib import Path

USAGE_METHOD = "thread/tokenUsage/updated"
_FIELDS = ("inputTokens", "cachedInputTokens", "outputTokens", "reasoningOutputTokens", "totalTokens")
_lock = threading.Lock()
ROOT = Path(__file__).resolve().parents[1]


def usage_log_path():
    """SOLVIA_USAGE_LOG, sinon dossier de session (SOLVIA_STICKER_LOG), sinon logs/."""
    explicit = os.environ.get("SOLVIA_USAGE_LOG")
    if explicit:
        return Path(explicit)
    sticker = os.environ.get("SOLVIA_STICKER_LOG")
    if sticker:
        return Path(sticker).parent / "codex-usage.jsonl"
    return ROOT / "logs" / "codex-usage.jsonl"


def build_record(params, context):
    usage = params.get("tokenUsage") or {}
    last = usage.get("last") or {}
    total = usage.get("total") or {}
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    record.update({k: v for k, v in (context or {}).items() if v is not None})
    record["threadId"] = params.get("threadId")
    record["turnId"] = params.get("turnId")
    for key in _FIELDS:
        record["last_" + key] = last.get(key)
        record["total_" + key] = total.get(key)
    record["modelContextWindow"] = usage.get("modelContextWindow")
    inp, cached = last.get("inputTokens"), last.get("cachedInputTokens")
    record["cache_rate_pct"] = round(cached / inp * 100, 1) if inp and cached is not None else None
    return record


def write_usage(params, context, path=None):
    try:
        record = build_record(params, context)
        target = Path(path) if path else usage_log_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        with _lock, open(target, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record
    except Exception:
        return None


def find_log(session=None):
    """Chemin explicite, dossier de session, nom de session, ou le plus recent."""
    if session:
        candidate = Path(session)
        if candidate.is_file():
            return candidate
        if candidate.is_dir():
            return candidate / "codex-usage.jsonl"
        hits = sorted(ROOT.glob(f"logs/**/{session}*/codex-usage.jsonl"), key=lambda p: p.stat().st_mtime)
        return hits[-1] if hits else None
    hits = sorted(ROOT.glob("logs/**/codex-usage.jsonl"), key=lambda p: p.stat().st_mtime)
    return hits[-1] if hits else None


def summarize(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    out, threads = [], {}
    for row in rows:
        threads.setdefault(row.get("threadId"), []).append(row)
    for tid, items in threads.items():
        head = items[0]
        out.append(f"Thread {tid}  modele={head.get('model')} {head.get('effort') or ''} role={head.get('role') or '-'} table={head.get('table') or '-'}")
        out.append(f"{'#':>3} {'type':<9} {'input':>8} {'cache':>8} {'sortie':>7} {'cache %':>8} {'contexte':>9} {'ms':>6}")
        for n, r in enumerate(items, 1):
            out.append(f"{n:>3} {str(r.get('kind') or '-'):<9} {r.get('last_inputTokens') or 0:>8} "
                       f"{r.get('last_cachedInputTokens') or 0:>8} {r.get('last_outputTokens') or 0:>7} "
                       f"{(r.get('cache_rate_pct') or 0):>7.1f}% {r.get('modelContextWindow') or 0:>9} "
                       f"{round(r.get('latency_ms') or 0):>6}")
        def avg(key):
            vals = [r.get(key) for r in items if isinstance(r.get(key), (int, float))]
            return statistics.mean(vals) if vals else 0
        out.append(f"moy {'':<9} {avg('last_inputTokens'):>8.0f} {avg('last_cachedInputTokens'):>8.0f} "
                   f"{avg('last_outputTokens'):>7.0f} {avg('cache_rate_pct'):>7.1f}% {'':>9} {avg('latency_ms'):>6.0f}")
        out.append("")
    return "\n".join(out)


def main(session=None):
    path = find_log(session)
    if path is None or not Path(path).is_file():
        print("Aucun journal codex-usage.jsonl trouve.")
        return 1
    print(f"Journal : {path}")
    print(summarize(path))
    return 0
