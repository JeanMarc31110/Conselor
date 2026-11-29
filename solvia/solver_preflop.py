"""Repère préflop tiré des tables 6-max précalculées du Solveur (lecture seule).

Le Solveur (C:/Users/rigai/Desktop/Solveur) n'est ni importé ni modifié : seuls ses
JSON ``tools/heurfree/preflop6/out2`` sont lus. La correspondance spot -> noeud
reprend celle de celle du module préflop 6-max du Solveur (_spec, _observed_code), sans l'importer.

Activé par défaut. Désactiver : variable d'environnement SOLVIA_SOLVER_HINT=0
(ou SOLVER_HINT_DEFAULT = False ci-dessous). Toute erreur -> aucune ligne, jamais
de conseil bloqué. Le modèle garde la décision finale.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace as _NS

SOLVER_HINT_DEFAULT = True
_DEFAULT_SOLVER = Path(__file__).resolve().parents[1] / "data" / "solver" / "preflop6"
DATA_DIR = Path(os.environ.get("SOLVIA_SOLVER_DATA", str(_DEFAULT_SOLVER)))
POSITIONS = ("UTG", "HJ", "CO", "BTN", "SB", "BB")
DEPTHS = (20, 25, 30, 40, 50, 60, 80, 100, 125, 150, 200)
LIMP_DEPTHS = (20, 30, 40, 60, 100, 150)
MIN_DEPTH_RATIO = 0.6   # sous 60 % de la plus petite grille (12 BB) : aucun repère
LOAD_TIMEOUT_S = 1.5
_RANK = {r: i for i, r in enumerate("23456789TJQKA")}
_NAMES = {"F": "fold", "X": "check", "C": "call", "L": "limp", "R": "raise",
          "ISO": "iso", "3B": "3bet", "4B": "4bet", "A": "all-in"}
_cache = {}
_lock = threading.Lock()


def enabled():
    flag = os.environ.get("SOLVIA_SOLVER_HINT")
    if flag is not None:
        return flag.strip() not in ("0", "false", "non", "off", "")
    return SOLVER_HINT_DEFAULT


def hand_class(cards):
    a, b = (str(c).upper() for c in cards)
    a = "T" + a[2:] if a.startswith("10") else a
    b = "T" + b[2:] if b.startswith("10") else b
    ra, rb = a[0], b[0]
    if ra == rb:
        return ra + rb
    hi, lo = sorted((ra, rb), key=_RANK.get, reverse=True)
    return hi + lo + ("s" if a[1] == b[1] else "o")


def _load(name):
    with _lock:
        if name in _cache:
            return _cache[name]
    path = DATA_DIR / name
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        nodes = payload.get("nodes") if isinstance(payload, dict) else None
    except (OSError, ValueError):
        nodes = None
    with _lock:
        _cache[name] = nodes
    return nodes


def warm(names=None, background=True):
    """Précharge les tables (thread de fond) pour garder la latence d'un conseil basse."""
    def run():
        for depth in DEPTHS:
            _load(f"preflop6v2_{depth}bb.json")
    if background:
        threading.Thread(target=run, daemon=True, name="solvia-solver-warm").start()
    else:
        run()


# ---- correspondance d'arbre, reprise du Solveur, sans import ----

def _raises(history):
    return [a for a in history if a.kind in ("raise", "bet", "all_in")
            and (a.kind != "all_in" or a.to_call < a.added)]


def _limpers(history):
    raises = _raises(history)
    first = next((i for i, a in enumerate(history) if a in raises), len(history))
    return list(dict.fromkeys(a.position for a in history[:first] if a.kind == "call"))


def _spec(position, history, depth, population=None):
    if position not in POSITIONS:
        return None
    raises = _raises(history)
    limpers = _limpers(history)
    reasons = []
    if len(limpers) > 1:
        reasons.append("limpeurs supplémentaires ignorés")
    if not raises:
        if limpers:
            if position == limpers[0]:
                return None
            key = "BB_vs_SB_limp" if limpers[0] == "SB" and population is None else f"{position}_vs_{limpers[0]}_L"
            target = 4.0 if key == "BB_vs_SB_limp" else (5.5 if position in ("SB", "BB") else 5.0)
            if key != "BB_vs_SB_limp" and target >= .4 * depth:
                target = depth
            return key, min(depth, target), reasons
        key = f"POP_RFI_{position}" if position == population else f"RFI_{position}"
        return key, min(depth, 3 if position == "SB" and population is None else 2.5), reasons
    opener = raises[0].position
    if limpers:
        limper = limpers[0]
        if limper == "SB" and population is None:
            if len(raises) == 1 and position == "SB" and opener == "BB":
                return "SB_L_vs_BB_iso", depth, reasons
            if len(raises) == 2 and position == "BB" and raises[1].position == "SB":
                return "BB_iso_vs_SB_jam", None, reasons
            return None
        base = f"{limper}_L_vs_{opener}_ISO"
        iso = min(depth, 5.5 if opener in ("SB", "BB") else 5.0)
        if iso >= .4 * depth:
            iso = depth
        tb = iso * 3
        if tb >= .4 * depth:
            tb = depth
        if len(raises) == 1 and position == limper:
            return base, tb, reasons
        if len(raises) == 2 and raises[1].position == limper and position == opener:
            return base + ("_vs_3Bjam" if tb >= depth else "_vs_3B"), depth, reasons
        if len(raises) == 3 and raises[2].position == opener and position == limper:
            return base + "_3B_vs_jam", None, reasons
        after_iso = history[history.index(raises[0]) + 1:]
        before_next = after_iso[:after_iso.index(raises[1])] if len(raises) > 1 else after_iso
        cold = list(dict.fromkeys(a.position for a in before_next if a.kind == "call" and a.position != limper))
        if len(cold) > 1:
            reasons.append("callers supplémentaires ignorés")
        if len(raises) == 1 and position not in (limper, opener):
            key = f"{position}_vs_{limper}_L_{opener}_ISO" + (f"_{cold[0]}C" if cold else "")
            sq = iso * (5.0 if cold else 4.0)
            return key, depth if sq >= .4 * depth else sq, reasons
        squeezer = raises[1].position if len(raises) > 1 else None
        tag = f"_{cold[0]}C" if cold else ""
        if squeezer not in (None, limper, opener):
            sq = iso * (5.0 if cold else 4.0)
            sq = depth if sq >= .4 * depth else sq
            if len(raises) == 2 and position == opener:
                return f"{opener}_ISO_vs_{squeezer}_SQ{tag}", depth, reasons
            if len(raises) == 3 and raises[2].position == opener and position == squeezer and sq < depth:
                return f"{opener}_ISO_vs_{squeezer}_SQ{tag}_vs_jam", None, reasons
        return None
    open_size = 3.0 if opener == "SB" and population is None else 2.5
    if len(raises) == 1 and raises[0].total_to / 100 >= depth * .99:
        return (f"{position}_vs_{opener}_jam", None, reasons) if position != opener else None
    after_open = history[history.index(raises[0]) + 1:]
    before_three = after_open[:after_open.index(raises[1])] if len(raises) > 1 else after_open
    callers = list(dict.fromkeys(a.position for a in before_three if a.kind == "call"))
    if len(callers) > 1:
        reasons.append("callers supplémentaires ignorés")
    if len(raises) == 1:
        if position == opener:
            return None
        key = f"{position}_vs_{opener}_R" + (f"_{callers[0]}C" if callers else "")
        tb = open_size * (4 if position in ("SB", "BB") else 3) + (open_size if callers else 0)
        return key, depth if tb >= .4 * depth else tb, reasons
    threebettor = raises[1].position
    tb = open_size * (4 if threebettor in ("SB", "BB") else 3) + (open_size if callers else 0)
    if tb >= .4 * depth:
        tb = depth
    base = f"{opener}_vs_{threebettor}_3B" + ("_sq" if callers else "")
    fb = depth if depth <= 60 else min(depth, round(tb * 2.3, 1))
    if len(raises) == 2 and position == opener:
        return base, fb, reasons
    pre = [a.position for a in history[history.index(raises[0]) + 1:] if a.kind == "call"]
    if len(raises) == 2 and position in pre:
        return f"{position}_vs_{threebettor}_3B", depth, reasons
    tag = f"_{callers[0]}C" if callers else ""
    order = POSITIONS.index
    if len(raises) == 2 and order(position) > order(threebettor):
        return f"{position}_vs_{opener}_R_{threebettor}_3B{tag}", depth, reasons
    if len(raises) == 3 and order(raises[2].position) > order(threebettor) and raises[2].position != opener:
        q = raises[2].position
        if position == threebettor:
            return f"{threebettor}_3B_vs_{opener}_R{tag}_{q}_coldjam", None, reasons
        if position == opener:
            return f"{opener}_R_{threebettor}_3B{tag}_vs_{q}_coldjam", None, reasons
    if len(raises) == 3 and raises[2].position == opener and position == threebettor:
        return base + ("_vs_4Bjam" if fb >= depth else "_vs_4B"), depth, reasons
    if len(raises) == 4 and raises[3].position == threebettor and position == opener:
        return base + "_4B_vs_5Bjam", None, reasons
    return None


def observed_code(action, spec, depth):
    """Action abstraite de l'arbre pour une action observée (reprise de _observed_code)."""
    key, target, _ = spec
    if action.kind in ("fold", "check"):
        return "F" if action.kind == "fold" else "X"
    if action.kind == "call" or (action.kind == "all_in" and action.added <= action.to_call):
        return "L" if key.startswith(("RFI_", "POP_RFI_")) else "C"
    if action.kind not in ("bet", "raise", "all_in"):
        return None
    if key.startswith(("RFI_", "POP_RFI_")):
        return "A" if not key.startswith("POP_") and action.total_to / 100 >= depth * .99 else "R"
    if key == "BB_vs_SB_limp":
        return "R"
    if key == "SB_L_vs_BB_iso" or "_vs_4B" in key or key.endswith("_vs_3B"):
        return "A"
    if key.endswith("_L"):
        return "ISO"
    if "_R_" in key and "_3B" in key and not key.endswith("_coldjam"):
        return "A"
    if "_ISO_vs_" in key and "_SQ" in key:
        return "A"
    if "_L_" in key and "_ISO" in key:
        return "3B"
    if key.endswith("_ISO") or "_R" in key:
        return "3B"
    if key.endswith(("_3B", "_3B_sq")):
        return "4B"
    return None


# ---- spot Solvia -> état du Solveur ----

def _history(spot):
    hist, put, cur = [], {}, {"SB": 50, "BB": 100}
    put.update(cur)
    level = 100
    for item in spot.get("actions") or []:
        if item.get("street") != "preflop":
            continue
        pos = item.get("position")
        kind = item.get("action")
        total = int(round(float(item.get("total_to_bb") or 0) * 100))
        before = put.get(pos, 0)
        to_call = max(level - before, 0)
        if kind in ("call", "bet", "raise"):
            added = max(total - before, 0)
        else:
            added, total = 0, before
        if kind == "bet":
            kind = "raise"
        hist.append(_NS(position=pos, kind=kind, total_to=total, added=added, to_call=to_call))
        put[pos] = max(before, total)
        level = max(level, put[pos])
    return hist, put, level


def _depth(spot, put):
    hero = spot["hero"]
    start = float(hero["stack_bb"]) + float(hero.get("committed_bb") or 0)
    opponents = spot.get("active_opponents")
    if not isinstance(opponents, list):
        opponents = spot.get("opponents") or []
    rivals = [float(o["stack_bb"]) + float(o.get("committed_bb") or 0)
              for o in opponents if not o.get("folded")
              and o.get("status") != "pause_stack_masqué" and o.get("stack_bb") is not None]
    rivals = [r for r in rivals if r > 0]
    return min(start, max(rivals)) if rivals else None


def lookup(spot):
    """Renvoie un dict (node, depth, q, mix, approximations) ou None si non couvert."""
    if spot.get("street") != "preflop":
        return None
    hero = spot.get("hero") or {}
    position = hero.get("position")
    cards = hero.get("cards") or []
    if position not in POSITIONS or len(cards) != 2:
        return None
    opponents = spot.get("active_opponents")
    if not isinstance(opponents, list):
        opponents = spot.get("opponents") or []
    history, put, level = _history(spot)
    if any(a.position not in POSITIONS for a in history):
        return None
    actual = _depth(spot, put)
    if not actual or not math.isfinite(actual):
        return None
    limpers = _limpers(history)
    population = limpers[0] if limpers and limpers[0] != "SB" else None
    grid = LIMP_DEPTHS if population else DEPTHS
    if actual < grid[0] * MIN_DEPTH_RATIO:
        return None
    depth = min(grid, key=lambda d: (abs(actual - d), d))
    name = f"limp_{population}_{depth}bb.json" if population else f"preflop6v2_{depth}bb.json"
    nodes = _load(name)
    if not nodes:
        return None
    reasons = []
    if abs(actual - depth) / depth > .15:
        reasons.append(f"profondeur {actual:.0f} BB lue sur la grille {depth} BB")
    spec = _spec(position, history, depth, population)
    if spec is None:
        return None
    key, target, more = spec
    reasons += more
    node = nodes.get(key)
    if not isinstance(node, dict) or node.get("player") != position:
        return None
    cls = hand_class(cards)
    actions = node.get("actions") or []
    q = dict(zip(actions, node.get("q_bb", {}).get(cls, [])))
    q = {a: float(v) for a, v in q.items() if isinstance(v, (int, float)) and math.isfinite(v)}
    if not q:
        return None
    mix = dict(zip(actions, node.get("strategy", {}).get(cls, [])))
    seated = {o.get("position") for o in opponents
              if not o.get("folded") and o.get("status") != "pause_stack_masqué"} | {position}
    if len(seated) < 6:
        reasons.append(f"{len(seated)} joueurs assis (arbre 6-max, absents traités comme couchés)")
    return {"node": key, "depth_bb": depth, "actual_depth_bb": actual, "hand_class": cls,
            "q": q, "mix": mix, "target_bb": target, "approximations": reasons}


def _label(code, target, depth):
    name = _NAMES.get(code, code)
    if code in ("R", "ISO", "3B", "4B") and target:
        return f"{name} {target:g}" if target < depth else f"{name} all-in"
    return name


def hint_line(spot):
    """Ligne compacte pour le prompt, ou None. Ne lève jamais."""
    if not enabled():
        return None
    try:
        info = lookup(spot)
    except Exception:
        return None
    if info is None:
        return None
    depth, target = info["depth_bb"], info["target_bb"]
    ranked = sorted(info["q"].items(), key=lambda kv: -kv[1])
    evs = ", ".join(f"{_label(c, target, depth)} EV {v:+.2f}" for c, v in ranked)
    mix = ", ".join(f"{_label(c, target, depth)} {p * 100:.0f}%" for c, p in
                    sorted(info["mix"].items(), key=lambda kv: -kv[1]) if p >= .05)
    tag = " APPROX: " + "; ".join(info["approximations"]) + "." if info["approximations"] else ""
    return (f"Solveur préflop ({info['hand_class']}, noeud {info['node']}, {depth} BB, sans rake, sizings fixes): "
            f"{evs} ; mix {mix}.{tag} EV en BB depuis le début de la main ; exploit HUD prioritaire.")


def timed_hint(spot, budget_s=0.25):
    """hint_line avec budget : si le chargement dépasse le budget, aucune ligne (le conseil continue)."""
    started = time.perf_counter()
    box = {}
    worker = threading.Thread(target=lambda: box.setdefault("line", hint_line(spot)), daemon=True)
    worker.start()
    worker.join(budget_s)
    return box.get("line"), (time.perf_counter() - started) * 1000
