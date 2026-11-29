"""Offline-only replay of postflop facts from the 2026-11-08 sticker journal.

Read-only: prints aggregates and conservative literal category contradictions;
does not alter the journal or call a model.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

from solvia.hand_facts import verify_hand_facts


DEFAULT_LOG = Path(r"C:\Users\rigai\AppData\Local\Temp\solvia_snap_1108\sticker_1108.jsonl")
_CARD = re.compile(r"^(?:10|[2-9TJQKA])[SHDC]$", re.IGNORECASE)
_HERO = re.compile(r"^\s*héros\s+\S+\s+(\S+)\s+(\S+)\s+tapis\b", re.IGNORECASE | re.MULTILINE)
_BOARD = re.compile(r"^\s*board\s+(.*?)\s*$", re.IGNORECASE | re.MULTILINE)
_CLAIMS = (
    ("quinte flush", 8, re.compile(r"\bquinte\s+flush\b|\bstraight\s+flush\b", re.IGNORECASE)),
    ("deux paires", 2, re.compile(r"\bdeux\s+paires?\b", re.IGNORECASE)),
    ("brelan", 3, re.compile(r"\bbrelan\b|\btrips?\b", re.IGNORECASE)),
    ("full", 6, re.compile(r"\bfull(?:\s+house)?\b", re.IGNORECASE)),
    ("carré", 7, re.compile(r"\bcarré\b|\bquads?\b", re.IGNORECASE)),
    ("quinte", 4, re.compile(r"\bquinte\b|\bstraight\b", re.IGNORECASE)),
    ("couleur", 5, re.compile(r"\bcouleur\b|\bflush\b", re.IGNORECASE)),
    ("paire", 1, re.compile(r"\bpaire\b|\bpair\b", re.IGNORECASE)),
)


def _direct_positive_claim(reason, pattern):
    text = reason or ""
    if pattern is not _CLAIMS[0][2]:
        text = re.sub(r"\b(?:quinte|straight)\s+flush\b", " ", text, flags=re.IGNORECASE)
    for match in pattern.finditer(text):
        start = max(0, match.start() - 48)
        prefix = text[start:match.start()].lower()
        clause = re.split(r"[,;:.]", prefix)[-1]
        suffix = text[match.end():match.end() + 28].lower()
        if re.search(r"\b(?:sans|pas\s+de|aucune?|aucun|ni)\b", clause):
            continue
        if re.search(r"\b(?:bat|battent|battre|battant|contre)\b", clause + " " + suffix):
            continue
        if re.search(r"\b(?:tirage(?:\s+de)?|draw)\s*$", prefix):
            continue
        if re.search(r"\b(?:possible|possibles|peut|peuvent|pourrait|pourraient)\b", suffix):
            continue
        return match.group(0)
    return None


def replay(path=DEFAULT_LOG):
    total = invalid = 0
    categories = Counter()
    contradictions = []
    with Path(path).open("r", encoding="utf-8") as source:
        for line_number, raw in enumerate(source, 1):
            try:
                row = json.loads(raw)
            except (json.JSONDecodeError, UnicodeError):
                continue
            state = row.get("table_state")
            if not isinstance(state, str):
                continue
            street_match = re.search(r"^TABLE\s+\[(flop|turn|river)\]", state, re.IGNORECASE | re.MULTILINE)
            if not street_match:
                continue
            total += 1
            hero_match = _HERO.search(state)
            board_match = _BOARD.search(state)
            hero = list(hero_match.groups()) if hero_match else None
            board_text = board_match.group(1).strip() if board_match else ""
            board = board_text.split() if board_text and board_text != "(aucune carte, préflop)" else []
            if any(not _CARD.fullmatch(card) for card in (hero or []) + board):
                facts = {"available": False, "reason": "cartes illisibles"}
            else:
                facts = verify_hand_facts(hero, board, street_match.group(1).lower())
            if not facts.get("available"):
                invalid += 1
                continue
            categories[facts["category"]] += 1
            reason = row.get("reason")
            if not isinstance(reason, str):
                continue
            for label, category_code, pattern in _CLAIMS:
                if facts["category_code"] == category_code:
                    continue
                claim = _direct_positive_claim(reason, pattern)
                if claim:
                    contradictions.append({
                        "line": line_number,
                        "hand": row.get("hand"),
                        "hero": " ".join(hero or []),
                        "board": " ".join(board),
                        "actual": facts["description"],
                        "claimed": label,
                        "text": claim,
                        "reason": reason,
                    })
                    break

    print(f"Snapshots postflop traités: {total}")
    print(f"Faits disponibles: {total - invalid}; invalides: {invalid}")
    print("Distribution des catégories: " + (", ".join(f"{key}={value}" for key, value in sorted(categories.items())) or "aucune"))
    print(f"Contradictions textuelles évidentes détectées: {len(contradictions)}")
    for item in contradictions:
        print(json.dumps(item, ensure_ascii=False))
    return {"total": total, "invalid": invalid, "categories": categories, "contradictions": contradictions}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    replay(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LOG)
