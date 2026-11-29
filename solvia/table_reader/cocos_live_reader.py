"""Live Frida attach to PokerStars.exe (Cocos) — short sample then detach."""
from __future__ import annotations

import re
import json
import threading
import time

import frida

from cocos_signals_probe import EXTRA_JS
from cocos_view_probe import CARD_JS
from cocos_card_pixels import load_card_textures, match_card_texture

EXTRA_SEAT_BET = r"""
function seatBetLabels(table) {
  const out = [];
  const layouts = descend(table, ['Layouts']);
  if (!layouts.length) return out;
  for (let n = 1; n <= 10; n++) {
    const nodes = find(layouts[0], 'Seat ' + n);
    if (nodes.length !== 1) continue;
    const seat = nodes[0];
    const nameNodes = descend(seat, ['PlayerInfo', 'seat', 'Name']);
    const name = nameNodes.length === 1 ? textOf(nameNodes[0]) : null;
    const amounts = [];
    let stackText = null;
    try {
      const bets = bounded(seat, 6, 400, p => label(p) === 'bet' && cppType(p) === '.?AVCocosText@@');
      for (const x of bets) {
        const t = textOf(x.p);
        // Parents often stay masked while the chip label still holds the live BB text.
        if (t && /BB/i.test(t)) amounts.push({text: t, pos: pos(x.p), shown: !!x.shown});
      }
    } catch (e) {}
    try {
      // Stack is the PlayerInfo Status label, e.g. "97,5 BB" (not under Chips sprites).
      const statusNodes = descend(seat, ['PlayerInfo', 'seat', 'Status']);
      for (const st of statusNodes) {
        const t = textOf(st);
        if (t && /BB|EUR|€/i.test(t)) { stackText = t; break; }
      }
      if (!stackText) {
        const labs = bounded(seat, 5, 200, p => label(p) === 'Status' && cppType(p) === '.?AVCocosText@@');
        for (const x of labs) {
          const t = textOf(x.p);
          if (t && /BB|EUR|€/i.test(t)) { stackText = t; break; }
        }
      }
    } catch (e) {}
    out.push({seat: n, name, pos: pos(seat), amounts, stack: stackText});
  }
  return out;
}
function gapExtras(scene) {
  const tables = childrenOf(scene).flatMap(p => find(p, 'TableLayout'));
  const table = tables[0];
  const session = descend(table, ['widget_observer', 'sessionIDHolder', 'sessionID']);
  let potTexts = [];
  try {
    // PokerStars exposes the visible total pot at a stable named path. A
    // bounded whole-table walk can silently stop before reaching this node.
    const labels = descend(table, ['Layouts', 'totalpot_cap', 'bkg_totalpot', 'label']);
    for (const labelNode of labels) {
      const text = String(textOf(labelNode) || '').trim();
      if (text) potTexts.push({text, shown: !!nodeVisible(labelNode)});
    }
  } catch (e) {}
  return {
    sessionID: session.map(p => ({text: textOf(p), shown: !!nodeVisible(p)})),
    seatBets: seatBetLabels(table),
    potTexts: potTexts,
  };
}
"""


_INJECT_JS: str | None = None


def _inject_js() -> str:
    """Le script ne change pas : on ne le reconstruit pas à chaque lecture."""
    global _INJECT_JS
    if _INJECT_JS is None:
        _INJECT_JS = _build_inject_js()
    return _INJECT_JS


def _inject_js_with_frame_names(
    frame_names: dict[str, str],
    texture_names: dict[str, str] | None = None,
    card_texture_cache_seeded: bool = False,
) -> str:
    source = _inject_js()
    if frame_names:
        seed = json.dumps(list(frame_names.items())[-256:], ensure_ascii=True, separators=(",", ":"))
        source = source.replace("const frameNames = new Map();", f"const frameNames = new Map({seed});")
    if texture_names:
        seed = json.dumps(list(texture_names.items())[-256:], ensure_ascii=True, separators=(",", ":"))
        source = source.replace("const textureNames = new Map();", f"const textureNames = new Map({seed});")
    source = source.replace(
        "const CARD_TEXTURE_CACHE_SEEDED = false;",
        f"const CARD_TEXTURE_CACHE_SEEDED = {'true' if card_texture_cache_seeded else 'false'};",
    )
    return source


def _build_inject_js() -> str:
    js = CARD_JS.replace(
        "let samples = 0, last = 0;",
        EXTRA_JS + "\n" + EXTRA_SEAT_BET + "\nlet samples = 0, last = 0;",
    )
    js = js.replace("samples >= 4", "samples >= 999999").replace("samples >= 2", "samples >= 999999").replace("samples >= 1", "samples >= 999999")
    js = js.replace(
        "    out.table = tableState(scene);",
        "    out.table = tableState(scene);\n"
        "    const viewHasHero = String(out.viewName||'').includes('Marco130862');\n"
        "    const sceneHasHero = (out.table||[]).some(t => (t.seats||[]).some(s => (s.name||[]).includes('Marco130862')));\n"
        "    if (!viewHasHero && !sceneHasHero) return;\n"
        "    samples++; out.sample = samples; last = now;",
    )
    js = js.replace("  samples++;\n", "")
    js = js.replace(
        "    out.cards = cardState(scene, out.table);",
        "    out.signals = signalState(scene);\n"
        "    try { out.gaps = gapExtras(scene); } catch (e) { out.gapsErr = String(e); }\n"
        "    out.cards = cardState(scene, out.table);\n"
        "    out.timestamp = Date.now();\n"
        ,
    )
    return js


_STARS_PROCESS_NAMES = frozenset({
    "pokerstars.exe",
    "pokerstarsopengl.exe",
})


def find_pokerstars_pid() -> int | None:
    device = frida.get_local_device()
    # Prefer the OpenGL/Cocos client when both the shell and the game process exist.
    found = []
    for p in device.enumerate_processes():
        if p.name.lower() in _STARS_PROCESS_NAMES:
            found.append(p)
    if not found:
        return None
    for p in found:
        if p.name.lower() == "pokerstarsopengl.exe":
            return p.pid
    return found[0].pid


_STAKES_TITLE = re.compile(
    r"\bm\s+(?P<table>.+?)\s+-\s+(?P<game>Hold(?:['’])?em\s+No\s+Limit\s+"
    r"\d+(?:[.,]\d+)?\s*€\s*/\s*\d+(?:[.,]\d+)?\s*€)",
    re.I,
)


def _injected_error(message: dict) -> dict | None:
    """Frida wraps send() payloads; keep both wrapped and direct errors visible."""
    if not isinstance(message, dict):
        return None
    payload = message.get("payload")
    if isinstance(payload, dict) and payload.get("type") == "error":
        return payload
    if message.get("type") == "error":
        return message
    return None


def table_token(view_name: str) -> str:
    """Titre stable : nom de table, partie et blinds. Sans le décompte qui change."""
    # Some native-client IPC/log paths replace unsupported Unicode spaces and
    # separators with U+FFFD. Treat those replacement glyphs as separators so
    # the countdown prefix does not hide a tournament's stable event identity.
    s = ((view_name or "").replace("\xa0", " ").replace("\u202f", " ")
         .replace("\ufffd", " "))
    s = re.sub(r"\s+", " ", s)
    stakes = _STAKES_TITLE.search(s)
    if stakes:
        return f"{stakes.group('table').strip()} - {stakes.group('game').strip()}"
    # Tournament windows use a countdown + current blind level instead of the
    # cash-game "- Hold'em No Limit ..." title. Keep the event/table identity
    # stable across blind changes so the hand tracker does not reset each level.
    tournament = re.search(
        r"Temps de poker restant\s*:\s*\d+\s*h\s*\d+\s*m\s+"
        r"(?P<event>.+?)\s+-\s+\d[\d ]*/\s*\d[\d ]*\s+"
        r"ante\s+\d[\d ]*\s+-\s+"
        r"(?P<kind>Tournoi|Tournament)\s+(?P<id>\d+)\s+Table\s+(?P<table>\d+)",
        s,
        re.I,
    )
    if tournament:
        return (
            f"{tournament.group('event').strip()} - "
            f"{tournament.group('kind')} {tournament.group('id')} "
            f"Table {tournament.group('table')}"
        )
    # "… m Kleopatra VI - Hold'em No Limit …" sans montant encore lu
    m = re.search(r"\bm\s+(.+?)\s+-\s+Hold", s, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(
        r"(Mebsuta|Erinome|Salome|Pallas|Delia|Asterope|Kleopatra|Endeavour)"
        r"\s*(?:VI|V|IV|III|II|I)?",
        s,
        re.I,
    )
    return m.group(0).strip() if m else s[:40]


class CocosLiveReader:
    """Persistent Frida session on PokerStars; poll() returns raw Cocos views.

    Attach once and keep the session: attach/detach every poll was crashing the client.
    Never kill or signal the game process from here.
    """

    def __init__(self, sample_seconds: float = 0.8):
        self.sample_seconds = sample_seconds
        self.pid: int | None = None
        self.error = None
        self._latest: dict = {}
        self._session = None
        self._script = None
        self._rows: list = []
        self._lock = threading.Lock()
        self._frame_names: dict[str, str] = {}
        self._texture_names: dict[str, str] = {}
        self._card_texture_cache_seeded = False
        self._card_pixel_templates = None
        self._pixel_card_codes: dict[tuple[int, str], tuple[str | None, dict]] = {}

    def start(self) -> None:
        self.pid = find_pokerstars_pid()
        if self.pid is None:
            raise RuntimeError("client PokerStars absent")
        self._ensure_session()

    def _on_message(self, message, data):
        payload = message.get("payload") if isinstance(message, dict) else None
        if (isinstance(payload, dict) and payload.get("type") == "texture_pixels"
                and data and payload.get("frame") is not None):
            try:
                if self._card_pixel_templates is None:
                    self._card_pixel_templates = load_card_textures(payload["assetDir"])
                code, detail = match_card_texture(
                    bytes(data), int(payload["width"]), int(payload["height"]),
                    self._card_pixel_templates,
                )
                key = (int(payload.get("sample") or 0), str(payload["frame"]))
                with self._lock:
                    self._pixel_card_codes[key] = (code, detail)
            except Exception as exc:
                key = (int(payload.get("sample") or 0), str(payload.get("frame")))
                with self._lock:
                    self._pixel_card_codes[key] = (None, {"reason": "pixel_match_error", "error": str(exc)})
        with self._lock:
            self._rows.append(message)

    def _ensure_session(self) -> None:
        if self._session is not None:
            return
        if self.pid is None:
            raise RuntimeError("client PokerStars absent")
        self._session = frida.attach(self.pid)

    def close(self) -> None:
        script, session = self._script, self._session
        self._script = None
        self._session = None
        if script is not None:
            try:
                script.unload()
            except Exception:
                pass
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass
        self.pid = None

    def sample_views(self) -> list[dict]:
        if self.pid is None:
            self.start()
        try:
            self._ensure_session()
        except Exception as exc:
            self.error = str(exc)
            self._script = None
            self._session = None
            return []
        # Unload previous script only; keep the Frida session attached.
        if self._script is not None:
            try:
                self._script.unload()
            except Exception:
                pass
            self._script = None
        with self._lock:
            self._rows = []
            self._pixel_card_codes = {}
        try:
            script_source = _inject_js_with_frame_names(
                self._frame_names, self._texture_names, self._card_texture_cache_seeded,
            )
            script = self._session.create_script(script_source)
            script.on("message", self._on_message)
            script.load()
            self._script = script
        except Exception as exc:
            self.error = str(exc)
            return []
        # Deux vues suffisent pour confirmer le tour. On ne garde pas l'attente
        # maximale si elles sont déjà arrivées. Le plafond reste sample_seconds.
        rows = self._await_views(2, self.sample_seconds)
        out = []
        for m in rows:
            p = m.get("payload") if isinstance(m, dict) else None
            if isinstance(p, dict) and p.get("type") == "view":
                p = dict(p)
                for frame, name in p.get("frameNames") or []:
                    if frame and name:
                        self._frame_names[str(frame)] = str(name)
                for texture, name in p.get("textureNames") or []:
                    if texture and name:
                        self._texture_names[str(texture)] = str(name)
                cache_status = p.get("cardTextureCacheStatus") or {}
                if cache_status.get("seeded"):
                    self._card_texture_cache_seeded = True
                self._apply_pixel_card_codes(p)
                if len(self._frame_names) > 256:
                    self._frame_names = dict(list(self._frame_names.items())[-256:])
                if len(self._texture_names) > 256:
                    self._texture_names = dict(list(self._texture_names.items())[-256:])
                p["table_token"] = table_token(p.get("viewName") or "")
                out.append(p)
            else:
                injected_error = _injected_error(m)
                if injected_error is not None:
                    self.error = injected_error
        return out

    def _apply_pixel_card_codes(self, view: dict) -> None:
        sample = int(view.get("sample") or 0)
        with self._lock:
            matches = dict(self._pixel_card_codes)
        for table in view.get("cards") or []:
            if not isinstance(table, dict):
                continue
            blocks = [
                *(table.get("board") or []),
                *(table.get("hero") or []),
                *(table.get("seats") or []),
            ]
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                for field in ("found", "resources"):
                    for row in block.get(field) or []:
                        if not isinstance(row, dict):
                            continue
                        match = matches.get((sample, str(row.get("frame"))))
                        if match is not None:
                            code, detail = match
                            row["cardCode"] = code
                            row["cardPixelMatch"] = detail

    def _await_views(self, minimum: int, timeout: float) -> list:
        """Attend au plus timeout, et s'arrête dès que minimum vues sont là."""
        deadline = time.monotonic() + max(0.0, timeout)
        rows: list = []
        while True:
            with self._lock:
                if self._rows:
                    rows.extend(self._rows)
                    self._rows = []
            got = 0
            for message in rows:
                payload = message.get("payload") if isinstance(message, dict) else None
                if isinstance(payload, dict) and payload.get("type") == "view":
                    got += 1
            if got >= minimum or time.monotonic() >= deadline:
                with self._lock:
                    if self._rows:
                        rows.extend(self._rows)
                        self._rows = []
                return rows
            time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))

    def poll(self) -> list[dict]:
        try:
            views = self.sample_views()
        except Exception as exc:
            self.error = str(exc)
            return []
        for v in views:
            key = v.get("hwnd") or v.get("table_token")
            if key:
                self._latest[key] = v
        return views
