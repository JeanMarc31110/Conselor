"""Exclusive PokerStars live hand id from process heap (local Frida only)."""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path

import frida

HH_DIR = Path.home() / "AppData/Local/PokerStars.FR/HandHistory/Marco130862"
LOG_PATH = Path.home() / "AppData/Local/PokerStars.FR/PokerStars.log.0"
HERO = "Marco130862"
MIN_UNIQUE_HITS = 2


_HH_CACHE: dict[str, tuple[tuple, dict[str, dict]]] = {}
_LOG_CACHE: dict[str, dict] = {}


def _hand_blocks(text: str):
    starts = list(re.finditer(r"Main PokerStars n[°.]\s*(\d+)\s*:", text))
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        yield match.group(1), text[match.start():end]


def _history_hand_map(hh_dir: Path = HH_DIR) -> dict[str, dict]:
    """Index the local hand histories; cache by file size and modification time."""
    hh_dir = Path(hh_dir)
    files = sorted(hh_dir.glob("HH*")) if hh_dir.exists() else []
    signature = []
    for path in files:
        try:
            stat = path.stat()
        except OSError:
            continue
        signature.append((str(path), stat.st_size, stat.st_mtime_ns))
    key = str(hh_dir.resolve())
    cached = _HH_CACHE.get(key)
    signature_tuple = tuple(signature)
    if cached and cached[0] == signature_tuple:
        return cached[1]

    hands: dict[str, dict] = {}
    for path, _, _ in signature:
        try:
            text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for hand_id, block in _hand_blocks(text):
            parsed = _parse_hand_block(hand_id, block, Path(path).name)
            if parsed:
                hands[hand_id] = parsed
    _HH_CACHE[key] = (signature_tuple, hands)
    return hands


def _card_codes(text: str) -> list[str]:
    return [rank.upper() + suit.upper() for rank, suit in
            re.findall(r"\b([2-9TJQKA])([cdhs])\b", text, re.I)]


def _parse_hand_block(hand_id: str, block: str, filename: str) -> dict | None:
    table_match = re.search(r"^Table\s+'([^']+)'", block, re.M)
    dealt = re.search(rf"Distribu\w*\s+{re.escape(HERO)}\s+\[([^\]]+)\]", block, re.I)
    hero = _card_codes(dealt.group(1)) if dealt else []
    board: list[str] = []
    street_pattern = re.compile(
        r"\*\*\*\s*(FLOP|TURN|TOURNANT|RIVER|RIVI[ÈE]RE)\s*\*\*\*([^\r\n]*)",
        re.I,
    )
    for street in street_pattern.finditer(block):
        groups = re.findall(r"\[([^\]]*)\]", street.group(2))
        if not groups:
            continue
        label = street.group(1).upper()
        cards = _card_codes(groups[0] if label == "FLOP" else groups[-1])
        if label == "FLOP":
            board = cards
        elif cards:
            board.extend(cards)
    date_match = re.search(
        r" - (\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})\s+(CET|CEST)", block
    )
    return {
        "id": hand_id,
        "table": table_match.group(1).strip() if table_match else None,
        "hero": hero,
        "board": board,
        "date": date_match.group(1) if date_match else None,
        "timezone": date_match.group(2) if date_match else None,
        "complete": "*** SYNTHÈSE ***" in block or "*** SUMMARY ***" in block,
        "file": filename,
    }


def hh_table_of(hand_id: str, hh_dir: Path = HH_DIR) -> str | None:
    hand = _history_hand_map(hh_dir).get(str(hand_id))
    return hand.get("table") if hand else None


def hh_hand(hand_id: str, hh_dir: Path = HH_DIR) -> dict | None:
    return _history_hand_map(hh_dir).get(str(hand_id))


def _client_log_hands(log_path: Path = LOG_PATH) -> dict | None:
    """Incrementally read native table/hand IDs without attaching to the client."""
    log_path = Path(log_path)
    try:
        stat = log_path.stat()
    except OSError:
        return None
    key = str(log_path.resolve())
    identity = (getattr(stat, "st_dev", 0), getattr(stat, "st_ino", 0))
    cached = _LOG_CACHE.get(key)
    reset = (
        cached is None
        or cached.get("identity") != identity
        or stat.st_size < cached.get("offset", 0)
    )
    offset = 0 if reset else cached["offset"]
    pending = "" if reset else cached.get("pending", "")
    by_table = defaultdict(list) if reset else defaultdict(list, cached["by_table"])
    hand_to_table = {} if reset else dict(cached["hand_to_table"])
    details = {} if reset else dict(cached["details"])
    event_time_ms = 0 if reset else cached.get("event_time_ms", 0)
    marker_pattern = re.compile(r"^\[(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})Z\]")
    try:
        with log_path.open("rb") as stream:
            stream.seek(offset)
            text = pending + stream.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    complete = text.endswith(("\n", "\r"))
    lines = text.splitlines()
    if not complete and lines:
        pending = lines.pop()
    else:
        pending = ""
    table_pattern = re.compile(r"Table\s*\{\s*(\d+)\s*\}\s*Hand\s*\{\s*(\d+)\s*\}")
    view_pattern = re.compile(r"View\s*\{\s*\d+\s*\}\s*Hand\s*\{\s*(\d+)\s*\}")
    for line in lines:
        marker = marker_pattern.match(line)
        if marker:
            try:
                event_time_ms = int(datetime.strptime(
                    marker.group(1), "%Y/%m/%d %H:%M:%S"
                ).replace(tzinfo=timezone.utc).timestamp() * 1000)
            except ValueError:
                event_time_ms = 0
        match = table_pattern.search(line)
        table_id = None
        hand_id = None
        if match and match.group(2) != "0":
            table_id, hand_id = match.groups()
            hand_to_table[hand_id] = table_id
            if not by_table[table_id] or by_table[table_id][-1] != hand_id:
                by_table[table_id].append(hand_id)
                del by_table[table_id][:-256]
        view = view_pattern.search(line)
        if view:
            hand_id = view.group(1)
            table_id = hand_to_table.get(hand_id)
        elif match and match.group(2) == "0":
            table_id = match.group(1)
            recent = by_table.get(table_id) or []
            hand_id = recent[-1] if recent else None
        if not table_id:
            continue
        if not hand_id:
            continue
        detail = details.setdefault((table_id, hand_id), {
            "hero": None, "board": None, "action_buttons": [],
            "action_open_ms": None, "action_clear_ms": None,
            "action_confirmed": False, "action_events": [],
            "player_status_events": [],
        })
        controls = re.search(r"GameControls Actions\s*\{\s*(.*?)\s*\}", line)
        if controls and event_time_ms:
            if controls.group(1).strip() == "{}":
                detail["action_buttons"] = []
                detail["action_clear_ms"] = event_time_ms
                detail["action_confirmed"] = False
                for event in detail["action_events"]:
                    if event.get("clear_ms") is None:
                        event["clear_ms"] = event_time_ms
            else:
                detail["action_open_ms"] = detail.get("action_open_ms") or event_time_ms
                detail["action_confirmed"] = True
        if "Action Complete {" in line and event_time_ms:
            detail["action_buttons"] = []
            detail["action_clear_ms"] = event_time_ms
            detail["action_confirmed"] = False
            for event in detail["action_events"]:
                if event.get("clear_ms") is None:
                    event["clear_ms"] = event_time_ms
        if not view:
            continue
        view_players = re.search(
            r"Type\s*\{[^}]*\}.*?\bPlayers\s*\{\s*(.*?)\s*\}\s*(?:initial=|$)",
            line,
        )
        if view_players:
            slots = re.findall(
                r"\b(\d+):([A-Za-z]{2})[+-]\s+(\S+)\s+(\S+)",
                view_players.group(1),
            )
            if len(slots) == 6 and [int(slot[0]) for slot in slots] == list(range(6)):
                hero_cards_rendered = sum(token.endswith("pB") for token in slots[0][2:])
                parsed = []
                for index, state_code, card0, card1 in slots:
                    if state_code in {"No", "Nu", "Lo", "Lu", "Ln"}:
                        dealt_in = True
                    elif state_code in {"Nn", "Ne"}:
                        dealt_in = False
                    else:
                        dealt_in = None
                    parsed.append({
                        "index": int(index),
                        "state_code": state_code,
                        "cards": [card0, card1],
                        "dealt_in": dealt_in,
                    })
                if detail.get("player_slots") is None and hero_cards_rendered == 2:
                    detail["player_slots"] = parsed
                if detail.get("player_slots") is not None and event_time_ms:
                    board_state = re.search(r"Board\s*\{\s*\d+\s*,\s*(\d+)\s*\}", line)
                    event = {
                        "timestamp_ms": event_time_ms,
                        "board_code": int(board_state.group(1)) if board_state else None,
                        "state_codes": [slot["state_code"] for slot in parsed],
                    }
                    events = detail["player_status_events"]
                    if not events or events[-1] != event:
                        events.append(event)
                        del events[:-512]
        dictionary = re.search(r"Dictionary\s*\{\s*([^}]*)\}", line)
        if dictionary:
            cards = _card_codes(dictionary.group(1))
            if len(cards) == 2:
                detail["hero"] = cards
        board = re.search(r"Board\s*\{\s*\{\s*([^}]*)\}\s*\}", line)
        if board:
            cards = _card_codes(board.group(1))
            if len(cards) in (3, 4, 5):
                detail["board"] = cards
        button_line = re.search(r"Action Buttons:\s*\{(.*)\}", line)
        if button_line:
            labels = re.findall(r"'([^']+)'\s*,\s*shown", button_line.group(1), re.I)
            if labels and event_time_ms and detail.get("action_confirmed"):
                detail["action_buttons"] = labels
                detail["action_open_ms"] = event_time_ms
                detail["action_clear_ms"] = None
                detail["action_events"].append({
                    "open_ms": event_time_ms, "clear_ms": None, "labels": labels,
                })
    _LOG_CACHE[key] = {
        "identity": identity,
        "offset": stat.st_size,
        "pending": pending,
        "by_table": dict(by_table),
        "hand_to_table": hand_to_table,
        "details": details,
        "event_time_ms": event_time_ms,
    }
    return {
        "by_table": dict(by_table),
        "details": details,
        "modified": stat.st_mtime,
    }


def live_client_player_slots(
    table_id: str | None,
    hand_id: str | None,
    log_path: Path = LOG_PATH,
    *,
    snapshot_time_ms: int | float | None = None,
    hero_decision: bool = False,
) -> list[dict] | None:
    """Return the initial dealt roster plus the latest native state at this snapshot."""
    if not table_id or not hand_id:
        return None
    log = _client_log_hands(log_path)
    if not log:
        return None
    details = log.get("details") or {}
    detail = details.get((str(table_id), str(hand_id))) or {}
    slots = detail.get("player_slots")
    if not isinstance(slots, list):
        return None
    result = [dict(slot) for slot in slots]
    if snapshot_time_ms is None:
        return result
    try:
        snapshot_ms = int(snapshot_time_ms)
    except (TypeError, ValueError, OverflowError):
        return result
    events = [
        event for event in detail.get("player_status_events", [])
        if isinstance(event, dict) and isinstance(event.get("timestamp_ms"), int)
        and event["timestamp_ms"] <= snapshot_ms
    ]
    # The live decision path samples only when Hero's action bar is present.
    # At that point the latest same-hand seat state is the state needed by the
    # decision; otherwise honor the native log's one-second timestamp margin.
    stable = events if hero_decision else [
        event for event in events if event["timestamp_ms"] + 1000 <= snapshot_ms
    ]
    latest = stable[-1] if stable else None
    ambiguous = [] if hero_decision else [
        event for event in events if event["timestamp_ms"] + 1000 > snapshot_ms
    ]
    states = latest.get("state_codes") if latest else None
    for index, slot in enumerate(result):
        current = states[index] if isinstance(states, list) and len(states) == 6 else None
        if current is not None and any(
            isinstance(event.get("state_codes"), list)
            and len(event["state_codes"]) == 6
            and event["state_codes"][index] != current
            for event in ambiguous
        ):
            current = None
        slot["current_state_code"] = current
        slot["current_state_timestamp_ms"] = latest.get("timestamp_ms") if latest else None
        slot["current_board_code"] = latest.get("board_code") if latest else None
        folded = None
        if slot.get("dealt_in") is True and current is not None:
            prior_active = any(
                isinstance(event.get("state_codes"), list)
                and len(event["state_codes"]) == 6
                and event["state_codes"][index] in {"No", "Nu", "Lo", "Lu"}
                for event in stable
            )
            if current == "Ln" or current == "Nn" and prior_active:
                folded = True
            elif current in {"No", "Lo", "Lu"}:
                folded = False
        slot["folded"] = folded
        # The state transition can be logged after the player actually folded;
        # it establishes current folded state, not the action's exact street.
        slot["folded_street"] = None
    return result


def live_client_action_buttons(
    table_title: str,
    snapshot_time_ms: int | float | None,
    log_path: Path = LOG_PATH,
    hh_dir: Path = HH_DIR,
    *,
    max_event_age_ms: int = 25_000,
) -> list[str]:
    """Return native visible action labels only inside their logged live interval.

    This is an action-state signal, not a hand-ID resolver. It fails closed when
    the table key cannot be uniquely mapped, timestamps are missing/stale, or a
    clear/action-complete event has occurred.
    """
    try:
        snapshot_ms = int(snapshot_time_ms)
    except (TypeError, ValueError, OverflowError):
        return []
    log = _client_log_hands(log_path)
    if not log or not log.get("by_table"):
        return []
    wanted = _table_name_from_title(table_title).casefold()
    hands = _history_hand_map(hh_dir)
    mapped = []
    for table_id, hand_ids in log["by_table"].items():
        names = {
            hand["table"] for hand_id in hand_ids
            if (hand := hands.get(hand_id)) and hand.get("table")
        }
        if any(name.casefold() == wanted for name in names):
            mapped.append((table_id, hand_ids))
    if len(mapped) != 1:
        return []
    table_id, hand_ids = mapped[0]
    if not hand_ids:
        return []
    detail = log["details"].get((table_id, hand_ids[-1])) or {}
    for event in reversed(detail.get("action_events") or []):
        opened = event.get("open_ms")
        cleared = event.get("clear_ms")
        labels = event.get("labels") or []
        if not opened or not labels or snapshot_ms < opened:
            continue
        if snapshot_ms - opened > max_event_age_ms:
            continue
        if cleared is not None and snapshot_ms >= cleared:
            continue
        return list(labels)
    return []


def _table_name_from_title(value: str) -> str:
    title = (value or "").replace("\xa0", " ").strip()
    match = re.match(r"(.+?)\s+-\s+Hold", title, re.I)
    return (match.group(1) if match else title).strip()


def live_client_hand_id(
    table_title: str,
    hero_cards: list[str] | None = None,
    board_cards: list[str] | None = None,
    log_path: Path = LOG_PATH,
    hh_dir: Path = HH_DIR,
    *,
    max_log_age_seconds: float = 900.0,
) -> tuple[str | None, str | None]:
    """Resolve the current hand ID by joining PokerStars.log to completed hand files.

    The table key in the client log is process-local. It is mapped to a visible
    table name through any hand ID already written to that table's HH file.
    Ambiguous or stale mappings fail closed.
    """
    log = _client_log_hands(log_path)
    if not log:
        return None, None
    by_table = log["by_table"]
    modified = log["modified"]
    if max_log_age_seconds >= 0 and __import__("time").time() - modified > max_log_age_seconds:
        return None, None
    wanted = _table_name_from_title(table_title).casefold()
    if not wanted:
        return None, None
    hands = _history_hand_map(hh_dir)
    mapped = []
    for table_id, hand_ids in by_table.items():
        known_tables = {
            hand.get("table")
            for hand_id in hand_ids
            if (hand := hands.get(hand_id)) and hand.get("table")
        }
        if any(name.casefold() == wanted for name in known_tables):
            mapped.append(table_id)
    if len(mapped) != 1:
        return None, None
    table_id = mapped[0]
    recent = by_table.get(table_id) or []
    if not recent:
        return None, None
    expected_hero = [str(card).upper() for card in (hero_cards or [])]
    expected_board = [str(card).upper() for card in (board_cards or [])]
    # Require at least one visible card fingerprint. Table mapping alone can
    # lag one hand while the client log and Cocos scene update asynchronously.
    if not expected_hero and not expected_board:
        return None, None

    matches = []
    for candidate in recent:
        detail = log["details"].get((table_id, candidate)) or {}
        history = hands.get(candidate) or {}
        known_hero = detail.get("hero") or history.get("hero") or []
        known_board = detail.get("board") or history.get("board") or []
        if expected_hero and (
            not known_hero or sorted(expected_hero) != sorted(known_hero)
        ):
            continue
        if expected_board and (
            not known_board
            or not (
                known_board[:len(expected_board)] == expected_board
                or expected_board[:len(known_board)] == known_board
            )
        ):
            continue
        matches.append(candidate)
    # The log can be one or more hands ahead of a rendered Cocos frame. Search
    # the bounded recent window by visible cards, but refuse reused/ambiguous
    # fingerprints instead of guessing the newest candidate.
    if len(matches) != 1:
        return None, None
    return matches[0], table_id


def exclusive_id(pid: int, own_unique: list[str], rival_unique: list[str]) -> dict:
    js = """
'use strict';
const own = %s;
const rival = %s;
const minHits = %d;
const ranges = Process.enumerateRanges({protection:'rw-', coalesce:true})
  .filter(r => r.size >= 0x1000 && r.size <= 16*1024*1024);
const pref = '262623'.split('').map(c => ('0'+c.charCodeAt(0).toString(16)).slice(-2)).join(' ');
const by = {};
for (const r of ranges) {
  let found; try { found = Memory.scanSync(r.base, r.size, pref); } catch (e) { continue; }
  for (const h of found) {
    try {
      const id = h.address.readUtf8String(12);
      if (!/^262623\\d{6}$/.test(id)) continue;
      const u8 = new Uint8Array(h.address.sub(100).readByteArray(240));
      let s = '';
      for (let i = 0; i < u8.length; i++) {
        const c = u8[i];
        s += (c >= 32 && c < 127) ? String.fromCharCode(c) : '.';
      }
      const ownHits = [];
      const rivalHits = [];
      for (const n of own) if (s.indexOf(n) >= 0) ownHits.push(n);
      for (const n of rival) if (s.indexOf(n) >= 0) rivalHits.push(n);
      const event = /nouvelle main/.test(s) || /main commence/.test(s) || /Hand #/.test(s);
      if (ownHits.length < minHits || !event) continue;
      if (ownHits.length <= rivalHits.length) continue;
      const score = ownHits.length * 10 - rivalHits.length;
      if (!by[id] || score > by[id].score) {
        by[id] = {id, score, ownHits, rivalHits, why: ownHits.concat(['event'])};
      }
    } catch (e) {}
  }
}
const linked = Object.values(by).sort((a,b) => a.id < b.id ? -1 : 1);
send({n: linked.length, newest: linked.length ? linked[linked.length - 1] : null, top: linked.slice(-8)});
""" % (json.dumps(own_unique), json.dumps(rival_unique), MIN_UNIQUE_HITS)
    session = frida.attach(pid)
    res, ev = {}, threading.Event()
    sc = session.create_script(js)

    def on(m, _):
        nonlocal res
        if m.get("type") == "send":
            res = m.get("payload") or {}
            ev.set()
        elif m.get("type") == "error":
            res = {"_error": m}
            ev.set()

    sc.on("message", on)
    try:
        sc.load()
        ev.wait(20)
    finally:
        try:
            sc.unload()
        except Exception:
            pass
        session.detach()
    return res


def pick_live_id(ex: dict, table: str, hero: list[str], board: list[str]) -> tuple:
    top = list(ex.get("top") or [])
    newest = ex.get("newest")
    if newest and newest not in top:
        top.append(newest)
    top = sorted({c["id"]: c for c in top if c and c.get("id")}.values(), key=lambda c: c["id"])
    for c in reversed(top):
        hid = c["id"]
        ht = hh_table_of(hid)
        if ht and ht != table:
            continue
        hand = hh_hand(hid) if ht else None
        if hand and hero and hand.get("hero"):
            if sorted(hero) != sorted(hand["hero"]):
                continue
        if hand and board and hand.get("board") and len(board) == len(hand["board"]):
            if board != hand["board"]:
                continue
        return hid, c, ht, hand
    return None, None, None, None
