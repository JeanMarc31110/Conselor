"""Sticker de conseil sous le siege du heros, une fenetre par table PMU.

Fenetre Windows separee (Tk), sans bordure, toujours au premier plan, transparente
aux clics et sans focus (WS_EX_LAYERED|WS_EX_TRANSPARENT|WS_EX_NOACTIVATE|
WS_EX_TOOLWINDOW). Les fenetres PMU sont seulement LUES (EnumWindows,
GetWindowTextW, GetWindowRect, IsIconic, IsWindow) : rien n'est injecte ni envoye
au client. Source : follow-*.jsonl (sortie de ``solvia.py suivre``), le dernier
conseil par table ; efface s'il n'y a pas de conseil, si ce n'est pas au heros de
jouer, ou si la fenetre de table est fermee.

Lancement : python -m solvia.sticker --session-dir DOSSIER
            (ou --follow FICHIER.jsonl). Position : SOLVIA_STICKER_POS="x,y"
            (fractions de la fenetre de table, defaut PMU 0.5,0.88 ; PokerStars 0.5,0.80).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_POS = (0.5, 0.88)  # position PMU existante
POKERSTARS_POS = (0.5, 0.80)  # PokerStars : juste sous le siege du heros
LABELS = {"fold": "FOLD", "check": "CHECK", "call": "CALL", "bet": "BET",
          "raise": "RAISE", "all_in": "ALL IN", "allin": "ALL IN"}
BACKGROUNDS = {"EXPLOIT": "#c56a12", "IA": "#2457a6", "IMPOSSIBLE": "#555555"}


def _amount(value):
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text


def format_sticker(advice):
    """Texte du sticker (action + montant BB) ou None (effacer)."""
    if not isinstance(advice, dict):
        return None
    if advice.get("source_class") == "IMPOSSIBLE":
        return "NO ADVICE"
    reason = advice.get("reason") if isinstance(advice.get("reason"), str) else ""
    if advice.get("decision") is None and reason.startswith("pas de conseil"):
        return "PAS DE CONSEIL"
    decision = advice.get("decision")
    if not isinstance(decision, dict):
        return None
    action = str(decision.get("action") or "").lower()
    label = LABELS.get(action)
    if label is None:
        return None
    if action in ("fold", "check"):
        return label
    if action == "call" and decision.get("all_in"):
        label = "ALL-IN"
    size = decision.get("size_bb")
    total = decision.get("total_bb")
    if total is None and isinstance(size, (int, float)):
        total = size + hero_street_commitment(advice)
    if action != "call" and isinstance(total, (int, float)) and total > 0:
        size = total  # RAISE/BET/ALL IN: montant total "relancer a" comme les boutons PMU
    if not isinstance(size, (int, float)) or size <= 0:
        return label
    return f"{label} {_amount(size)} BB"


def hero_street_commitment(advice):
    """Mise deja engagee par le heros sur la street (blindes comprises)."""
    state = advice.get("normalized_state") or {}
    hero = state.get("position")
    board = state.get("board") or []
    street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}.get(len(board))
    committed = {"SB": 0.5, "BB": 1.0}.get(hero, 0.0) if street == "preflop" else 0.0
    for event in state.get("action_history") or []:
        if event.get("street") == street and event.get("position") == hero:
            value = event.get("total_to_bb")
            if isinstance(value, (int, float)) and value > committed:
                committed = float(value)
    return committed


def _looks_like_win_hwnd(value):
    """True for a Win32 HWND hex/int; False for Qt object pointers (PMU root)."""
    if isinstance(value, int):
        return 0 < value <= 0xFFFFFFFF
    if isinstance(value, str) and value.lower().startswith("0x"):
        try:
            return 0 < int(value, 16) <= 0xFFFFFFFF
        except ValueError:
            return False
    return False


def table_key(advice):
    ctx = advice.get("table_context") if isinstance(advice, dict) else None
    if not isinstance(ctx, dict):
        return None
    # Le titre court (Endeavour VII, titre PMU) est stable. Le pointeur Cocos
    # 0x… n'est pas le HWND de la fenêtre : s'en servir empêchait le sticker
    # de se poser sur PokerStars. Le décompte « Temps de poker restant » est
    # ignoré plus loin, dans match_window.
    table = ctx.get("table")
    if isinstance(table, str) and table.strip() and not table.strip().lower().startswith("0x"):
        return table.strip()
    hwnd = ctx.get("hwnd")
    root = ctx.get("root") or ctx.get("table_id")
    if _looks_like_win_hwnd(hwnd):
        return hwnd if isinstance(hwnd, str) else hex(int(hwnd))
    if _looks_like_win_hwnd(root):
        return root if isinstance(root, str) else hex(int(root))
    return table or root


def table_id_of(title):
    m = re.search(r"\b(\d{6,})\b", title or "")
    return m.group(1) if m else None


def _plain_caption(value):
    """Espaces insécables du titre PokerStars FR ramenés à des espaces simples."""
    return str(value or "").replace("\xa0", " ").replace("\u202f", " ").replace("\u2009", " ")


def match_window(table, windows):
    """Associe un titre de table de la capture a une fenetre (hwnd, titre)."""
    if not table:
        return None
    plain = [(hwnd, _plain_caption(title)) for hwnd, title in windows]
    for hwnd, title in plain:
        if title == _plain_caption(table):
            return hwnd
    # PokerStars FR: "… Aschera VIII - Hold'em No Limit … Connecté en tant que …"
    # Le titre garde des espaces insécables ; le jeton de table les a déjà retirés.
    needle = _plain_caption(table).strip()
    if needle and not needle.lower().startswith("0x"):
        for hwnd, title in plain:
            if "Lobby" in title:
                continue
            if needle in title:
                return hwnd
        # Stars: ignore changing "Temps de poker restant … h … m" prefix; match table name.
        import re as _re
        m = _re.search(r"\bm\s+(.+?)\s+-\s+Hold", needle, _re.I)
        token = (m.group(1).strip() if m else "")
        if not token:
            head = needle.split(" - Hold")[0].strip()
            token = head if " " in head else ""
        if not token:
            m = _re.search(r"(Mebsuta|Erinome|Salome|Pallas|Delia|Asterope|Kleopatra)\s*(?:VI|V|IV|III|II|I)?", needle, _re.I)
            token = m.group(0).strip() if m else ""
        if token and len(token) >= 4:
            for hwnd, title in plain:
                if "Lobby" in title:
                    continue
                if token in title:
                    return hwnd
    tid = table_id_of(table)
    if tid:
        for hwnd, title in windows:
            if tid in (title or "") and table_id_of(title) == tid:
                return hwnd
    # Capture root/hwnd as hex (e.g. 0x220a4a) when advice key is the hwnd.
    if needle.lower().startswith("0x"):
        try:
            want = int(needle, 16)
        except ValueError:
            want = None
        if want is not None:
            for hwnd, title in windows:
                if int(hwnd) == want:
                    return hwnd
    return None


class StickerState:
    """Dernier conseil par table ; decide quoi afficher et ou."""

    def __init__(self):
        self.texts = {}
        self.backgrounds = {}
        self.stamps = {}
        self.seen_window = set()

    def update(self, advice):
        key = table_key(advice)
        if key is None:
            return
        if advice.get("event") == "table_closed":
            self.texts.pop(key, None)
            self.backgrounds.pop(key, None)
            self.stamps.pop(key, None)
            return
        text = format_sticker(advice)
        if text is None:
            self.texts.pop(key, None)
            self.backgrounds.pop(key, None)
            self.stamps.pop(key, None)
        else:
            self.texts[key] = text
            source_class = advice.get("source_class")
            self.backgrounds[key] = BACKGROUNDS.get(source_class, "#555555")
            ctx = advice.get("table_context") or {}
            self.stamps[key] = ctx.get("snapshot_ts_ms")

    def background_for(self, table):
        """Couleur de fond correspondant à la provenance du dernier conseil."""
        return self.backgrounds.get(table, "#555555")

    def expire(self, now_ms, max_age_s):
        """Efface un conseil perime (snapshot plus vieux que max_age_s)."""
        for key, ts in list(self.stamps.items()):
            if isinstance(ts, (int, float)) and now_ms - ts > max_age_s * 1000:
                self.texts.pop(key, None)
                self.backgrounds.pop(key, None)
                self.stamps.pop(key, None)

    def layout(self, windows, rect_of, iconic=lambda h: False, pos=None):
        """{table: (texte, x, y)} pour les tables affichables. Table dont la fenetre a
        disparu (fermee) : conseil supprime."""
        pos = pos or DEFAULT_POS
        table_windows = [
            (hwnd, title) for hwnd, title in windows
            if _is_pokerstars_title(title) and "lobby" not in _plain_caption(title).lower()
        ]
        multitabling = len(table_windows) > 1
        matched = []
        for table, text in list(self.texts.items()):
            hwnd = match_window(table, windows)
            if hwnd is None:
                if table in self.seen_window:  # fenetre vue puis fermee
                    self.texts.pop(table, None)
                    self.backgrounds.pop(table, None)
                    self.seen_window.discard(table)
                continue
            self.seen_window.add(table)
            if iconic(hwnd):
                continue
            left, top, right, bottom = rect_of(hwnd)
            title = next((title for handle, title in windows if handle == hwnd), "")
            is_stars = _is_pokerstars_title(title)
            display = text
            table_pos = POKERSTARS_POS if is_stars else pos
            matched.append((table, display, (left, top, right, bottom), table_pos, is_stars))

        # If PokerStars windows overlap or are stacked, a fixed anchor would put
        # every always-on-top sticker in the same pixels. Allocate separate
        # positions while keeping the sticker text focused on the advice.
        matched.sort(key=lambda item: (item[2][0], item[2][1], item[0]))
        out, occupied = {}, []
        for table, display, rect, table_pos, is_stars in matched:
            if is_stars and multitabling:
                x, y, bounds = _place_multitable_sticker(rect, display, table_pos, occupied)
                occupied.append(bounds)
            else:
                left, top, right, bottom = rect
                x = int(left + table_pos[0] * (right - left))
                y = int(top + table_pos[1] * (bottom - top))
                if is_stars:
                    width, height = _sticker_size(display)
                    occupied.append((x - width / 2, y, x + width / 2, y + height))
            out[table] = (display, x, y)
        return out


def _is_pokerstars_title(title):
    """Reconnaît le titre FR PokerStars même si le nom de la room est absent."""
    plain = _plain_caption(title).lstrip().lower()
    return plain.startswith("temps de poker restant") or "pokerstars" in plain


def _sticker_size(text):
    """Approximation en pixels de l'étiquette Tk (police Segoe UI 14 + padding)."""
    return min(320, max(70, len(str(text)) * 9 + 22)), 34


def _intersection_area(a, b):
    width = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return width * height


def _place_multitable_sticker(rect, text, preferred, occupied):
    """Place une étiquette PokerStars dans la fenêtre sans recouvrir une autre."""
    left, top, right, bottom = rect
    width, height = _sticker_size(text)
    min_x, max_x = left + width / 2 + 4, right - width / 2 - 4
    min_y, max_y = top + 40, bottom - height - 4
    if min_x > max_x:
        min_x = max_x = (left + right) / 2
    if min_y > max_y:
        min_y = max_y = (top + bottom - height) / 2
    candidates = [
        preferred, (0.18, 0.80), (0.82, 0.80), (0.50, 0.88),
        (0.18, 0.88), (0.82, 0.88), (0.50, 0.70),
        (0.18, 0.70), (0.82, 0.70), (0.50, 0.16),
    ]
    best = None
    for fx, fy in candidates:
        x = min(max(left + fx * (right - left), min_x), max_x)
        y = min(max(top + fy * (bottom - top), min_y), max_y)
        bounds = (x - width / 2, y, x + width / 2, y + height)
        overlap = sum(_intersection_area(bounds, other) for other in occupied)
        candidate = (overlap, bounds[1], abs(fx - preferred[0]), x, y, bounds)
        if best is None or candidate < best:
            best = candidate
        if overlap == 0:
            break
    _overlap, _y, _distance, x, y, bounds = best
    return int(round(x)), int(round(y)), bounds


class Tailer:
    """Lit les nouvelles lignes du follow-*.jsonl le plus recent d'un dossier."""

    def __init__(self, follow=None, session_dir=None):
        self.fixed = Path(follow) if follow else None
        self.session_dir = Path(session_dir) if session_dir else None
        self.path, self.offset, self.buffer = None, 0, ""

    def _current(self):
        if self.fixed:
            return self.fixed
        files = sorted(self.session_dir.glob("follow-*.jsonl")) if self.session_dir else []
        return files[-1] if files else None

    def read(self):
        path = self._current()
        if path is None or not path.exists():
            return []
        if path != self.path:
            self.path, self.offset, self.buffer = path, 0, ""
        with open(path, "rb") as handle:
            handle.seek(self.offset)
            data = handle.read()
            self.offset = handle.tell()
        self.buffer += data.decode("utf-8", errors="replace")
        *lines, self.buffer = self.buffer.split("\n")
        out = []
        for line in lines:
            try:
                item = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue
            if isinstance(item, dict):
                out.append(item)
        return out


def parse_pos(value):
    try:
        x, y = (float(v) for v in str(value).split(","))
        if 0 <= x <= 1 and 0 <= y <= 1.2:
            return (x, y)
    except (TypeError, ValueError):
        pass
    return DEFAULT_POS


def _raise_sticker(window):
    """Keep the passive sticker mapped above the table without taking focus."""
    window.deiconify()
    window.lift()


# ---------------------------------------------------------------- Windows / Tk
def _win32():
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32

    def windows():
        found = []
        proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                n = user32.GetWindowTextLengthW(hwnd)
                if n:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(hwnd, buf, n + 1)
                    found.append((int(hwnd), buf.value))
            return True
        user32.EnumWindows(proc(cb), 0)
        return found

    def rect_of(hwnd):
        r = wintypes.RECT()
        user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom

    def iconic(hwnd):
        return bool(user32.IsIconic(wintypes.HWND(hwnd)))

    def make_passive(tk_window):
        hwnd = user32.GetParent(tk_window.winfo_id()) or tk_window.winfo_id()
        GWL_EXSTYLE = -20
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        style |= 0x00080000 | 0x00000020 | 0x08000000 | 0x00000080 | 0x00000008
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    return windows, rect_of, iconic, make_passive


def sticker_max_age():
    """Age max d'un conseil affiche : jamais plus court que le delai du modele + 10 s."""
    raw = os.environ.get("SOLVIA_STICKER_MAX_AGE")
    if raw:
        try:
            return float(raw)
        except ValueError:
            pass
    from .advisor import advice_deadline
    model, backend = None, None
    try:
        import json as _json
        cfg = _json.loads((Path(__file__).resolve().parent.parent / "solvia.json").read_text(encoding="utf-8"))
        model, backend = cfg.get("model"), cfg.get("backend")
    except (OSError, ValueError):
        pass
    return max(20.0, advice_deadline(model=model, backend=backend or "codex") + 10)


def run(follow=None, session_dir=None, interval_ms=200, screenshot=None, max_seconds=None):
    import time
    import tkinter as tk
    windows, rect_of, iconic, make_passive = _win32()
    pos = parse_pos(os.environ.get("SOLVIA_STICKER_POS", ""))
    max_age = sticker_max_age()
    state, tailer = StickerState(), Tailer(follow, session_dir)
    root = tk.Tk()
    root.withdraw()
    stickers = {}
    started = time.monotonic()
    project = Path(__file__).resolve().parent.parent
    stop_files = [project / "logs" / "STOP"] + ([Path(session_dir) / "STOP"] if session_dir else [])

    def sticker(table):
        if table not in stickers:
            top = tk.Toplevel(root)
            top.overrideredirect(True)
            top.attributes("-topmost", True)
            top.attributes("-alpha", 0.92)
            label = tk.Label(top, font=("Segoe UI", 14, "bold"), fg="white", bg="#555555", padx=10, pady=4)
            label.pack()
            top.update_idletasks()
            make_passive(top)
            stickers[table] = (top, label)
        return stickers[table]

    def tick():
        for advice in tailer.read():
            state.update(advice)
        state.expire(time.time() * 1000, max_age)
        shown = state.layout(windows(), rect_of, iconic, pos)
        for table in list(stickers):
            if table not in shown:
                stickers.pop(table)[0].destroy()
        for table, (text, x, y) in shown.items():
            top, label = sticker(table)
            label.config(text=text, bg=state.background_for(table))
            top.update_idletasks()
            w = top.winfo_reqwidth()
            top.geometry(f"+{x - w // 2}+{y}")
            _raise_sticker(top)
        if screenshot and shown:
            try:
                from PIL import ImageGrab
                ImageGrab.grab(all_screens=True).save(screenshot)
            except Exception:
                pass
        if stop_files and any(Path(f).exists() for f in stop_files):
            root.destroy()  # STOP du lanceur: le sticker s'arrete seul
            return
        if max_seconds and time.monotonic() - started > max_seconds:
            root.destroy()
            return
        root.after(interval_ms, tick)

    root.after(0, tick)
    root.mainloop()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--follow")
    p.add_argument("--session-dir")
    p.add_argument("--max-seconds", type=float)
    p.add_argument("--screenshot")
    a = p.parse_args(argv)
    if not (a.follow or a.session_dir):
        p.error("--follow ou --session-dir requis")
    if os.environ.get("SOLVIA_STICKER", "1") == "0":
        print("sticker desactive (SOLVIA_STICKER=0)")
        return 0
    run(a.follow, a.session_dir, screenshot=a.screenshot, max_seconds=a.max_seconds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
