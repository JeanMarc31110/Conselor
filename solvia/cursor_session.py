"""Un seul processus cursor-agent, gardé ouvert pour toute la session Solvia.

Le protocole est l'ACP (JSON-RPC, une ligne JSON par message). Le premier
échange paie le démarrage. Les conseils suivants partent dans la même session.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading

from .advice_cancel import armed, poll_wait


class CursorSessionError(RuntimeError):
    pass


def _same_id(value, waiters):
    """L'agent renvoie parfois l'id en chaîne, parfois en nombre."""
    if isinstance(value, str) and value.isdigit():
        number = int(value)
        if number in waiters:
            return number
    if isinstance(value, int) and str(value) in waiters:
        return str(value)
    return None


def _reject_permission(message):
    """Refus qui termine la requête. `cancelled` laissait le tour ouvert."""
    params = message.get("params") or {}
    options = params.get("options") if isinstance(params.get("options"), list) else []
    option_id = "reject-once"
    for option in options:
        if not isinstance(option, dict):
            continue
        oid = option.get("optionId") or option.get("id")
        label = str(oid or option.get("name") or option.get("kind") or "").lower()
        if "reject" in label or "refus" in label or "deny" in label:
            option_id = oid or "reject-once"
            break
    return {"outcome": {"outcome": "selected", "optionId": option_id}}


def _fs_result(method):
    """Réponse immédiate : le skill est déjà dans le contexte, pas dans un fichier."""
    if method == "fs/read_text_file":
        return {"content": (
            "Lecture refusée. Le skill est déjà dans le contexte. "
            "Réponds uniquement par le JSON demandé, sans outil."
        )}
    return {"error": f"{method} refusé"}


def _result_text(result):
    if isinstance(result, str):
        return result
    if not isinstance(result, dict):
        return ""
    for key in ("text", "output", "message"):
        value = result.get(key)
        if isinstance(value, str):
            return value
    content = result.get("content")
    if isinstance(content, dict) and isinstance(content.get("text"), str):
        return content["text"]
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "".join(parts)
    return ""


def _trace_view(payload):
    """Garde méthode, permission, stopReason et un aperçu du texte."""
    if not isinstance(payload, dict):
        return payload
    view = {}
    for key in ("jsonrpc", "id", "method"):
        if key in payload:
            view[key] = payload[key]
    if "error" in payload:
        view["error"] = payload["error"]
    if "params" in payload:
        view["params"] = _trim(payload["params"])
    if "result" in payload:
        view["result"] = _trim(payload["result"])
    return view


def _trim(value, limit=240):
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + "…"
    if isinstance(value, list):
        return [_trim(item, limit) for item in value[:8]]
    if isinstance(value, dict):
        kept = {}
        for key, item in value.items():
            if key in ("text", "content", "prompt", "skill"):
                kept[key] = _trim(item, limit)
            else:
                kept[key] = _trim(item, 80) if isinstance(item, str) else item
        return kept
    return value


def _redact(text):
    import re
    cleaned = re.sub(r"(?i)(api[_-]?key|authorization|bearer)\s*[:=]?\s*\S+", r"\1 [masqué]", text or "")
    return cleaned.strip()[-240:]


class CursorAcpSession:
    """Client ACP branché sur un processus déjà lancé, ou qu'il lance lui-même."""

    def __init__(self, argv=None, workspace=None, timeout=180, popen=None, trace=None):
        self.argv = list(argv or [])
        self.workspace = workspace
        self.timeout = timeout
        self.trace = trace
        self._popen = popen or subprocess.Popen
        self._proc = None
        self._session_id = None
        self._next = 1
        self._waiters = {}
        self._chunks = []
        self._collect = False
        self._started = False
        self._closed = False
        self._dead = None
        self._stderr = ""
        self._lock = threading.Lock()
        self._write_lock = threading.Lock()

    def start(self):
        if self._started:
            return
        if not self.argv:
            raise CursorSessionError("agent Cursor introuvable")
        kwargs = {
            "stdin": subprocess.PIPE,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "bufsize": 0,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self._proc = self._popen(self.argv, **kwargs)
        except OSError:
            raise CursorSessionError("agent Cursor impossible à lancer") from None
        threading.Thread(target=self._read, name="solvia-acp", daemon=True).start()
        threading.Thread(target=self._drain_stderr, name="solvia-acp-err", daemon=True).start()
        try:
            self.request("initialize", {
                "protocolVersion": 1,
                "clientCapabilities": {
                    "fs": {"readTextFile": True, "writeTextFile": False},
                    "terminal": False,
                },
                "clientInfo": {"name": "solvia", "title": "Solvia", "version": "0.1.0"},
            }, self.timeout)
            created = self._open_session()
            self._session_id = created["sessionId"]
            self.request("session/set_mode", {
                "sessionId": self._session_id,
                "modeId": "ask",
            }, self.timeout)
        except Exception:
            self.close()
            raise
        self._started = True

    def ask(self, prompt, timeout=None):
        if not self._started or not self._session_id:
            raise CursorSessionError(self._dead or "agent Cursor arrêté")
        limit = self.timeout if timeout is None else timeout
        with self._lock:
            self._chunks = []
            self._collect = True
        try:
            result = self.request("session/prompt", {
                "sessionId": self._session_id,
                "prompt": [{"type": "text", "text": prompt}],
            }, limit)
        except CursorSessionError:
            self._cancel()
            raise
        finally:
            with self._lock:
                self._collect = False
                text = "".join(self._chunks)
                self._chunks = []
        if not text:
            text = _result_text(result)
        return text

    def close(self):
        self._closed = True
        self._fail("agent Cursor arrêté")
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    def request(self, method, params, timeout):
        if self._dead:
            raise CursorSessionError(self._detail(self._dead))
        event = threading.Event()
        box = {"event": event, "message": None}
        with self._lock:
            req_id = self._next
            self._next += 1
            self._waiters[req_id] = box
        try:
            self._write({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
        except CursorSessionError:
            with self._lock:
                self._waiters.pop(req_id, None)
            raise
        watch = method == "session/prompt" and armed()
        outcome = poll_wait(event, timeout, watch)
        if outcome == "replaced":
            self._cancel()
            with self._lock:
                self._waiters.pop(req_id, None)
            raise CursorSessionError("calcul remplacé")
        if outcome == "timeout":
            with self._lock:
                self._waiters.pop(req_id, None)
            raise CursorSessionError("délai de l'agent Cursor dépassé")
        message = box["message"] or {}
        if "error" in message:
            err = message["error"]
            text = err.get("message") if isinstance(err, dict) else str(err)
            raise CursorSessionError(self._detail(text or "agent Cursor en erreur"))
        return message.get("result")

    def _open_session(self):
        params = {"cwd": str(self.workspace), "mcpServers": []}
        try:
            return self.request("session/new", params, self.timeout)
        except CursorSessionError as exc:
            lowered = str(exc).lower()
            if "auth" not in lowered and "login" not in lowered:
                raise
        self.request("authenticate", {"methodId": "cursor_login"}, self.timeout)
        return self.request("session/new", params, self.timeout)

    def _cancel(self):
        if not self._session_id:
            return
        try:
            self._write({
                "jsonrpc": "2.0",
                "method": "session/cancel",
                "params": {"sessionId": self._session_id},
            })
        except CursorSessionError:
            return

    def _write(self, payload):
        proc = self._proc
        if proc is None or proc.stdin is None or proc.poll() is not None:
            raise CursorSessionError(self._detail(self._dead or "agent Cursor arrêté"))
        data = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self._trace("out", payload)
        try:
            with self._write_lock:
                proc.stdin.write(data)
                proc.stdin.flush()
        except (BrokenPipeError, OSError):
            raise CursorSessionError(self._detail("agent Cursor arrêté")) from None

    def _read(self):
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        while not self._closed:
            line = proc.stdout.readline()
            if not line:
                self._fail("agent Cursor arrêté")
                return
            text = line.decode("utf-8", "replace").strip()
            if not text:
                continue
            try:
                message = json.loads(text)
            except json.JSONDecodeError:
                continue
            if not isinstance(message, dict):
                continue
            self._trace("in", message)
            if "method" in message and "id" in message:
                self._serve(message)
            elif "method" in message:
                self._notify(message)
            else:
                self._fulfill(message)

    def _serve(self, message):
        method = message.get("method") or ""
        if method == "session/request_permission":
            body = {"jsonrpc": "2.0", "id": message["id"], "result": _reject_permission(message)}
        elif method.startswith("fs/"):
            body = {"jsonrpc": "2.0", "id": message["id"], "result": _fs_result(method)}
        else:
            body = {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": "unsupported"}}
        try:
            self._write(body)
        except CursorSessionError:
            return

    def _notify(self, message):
        if message.get("method") != "session/update":
            return
        params = message.get("params") or {}
        update = params.get("update") if isinstance(params.get("update"), dict) else params
        kind = update.get("sessionUpdate")
        if kind not in ("agent_message_chunk", "agent_message"):
            return
        content = update.get("content") or {}
        text = content.get("text") if isinstance(content, dict) else None
        if not isinstance(text, str):
            return
        with self._lock:
            if self._collect:
                self._chunks.append(text)

    def _fulfill(self, message):
        with self._lock:
            waiter = self._waiters.pop(message.get("id"), None)
            if waiter is None:
                waiter = self._waiters.pop(_same_id(message.get("id"), self._waiters), None)
        if waiter is None:
            return
        waiter["message"] = message
        waiter["event"].set()

    def _fail(self, reason):
        self._dead = reason
        with self._lock:
            waiters = list(self._waiters.values())
            self._waiters.clear()
        for waiter in waiters:
            if not waiter["event"].is_set():
                waiter["message"] = {"error": {"message": reason}}
                waiter["event"].set()

    def _drain_stderr(self):
        proc = self._proc
        if proc is None or proc.stderr is None:
            return
        kept = []
        total = 0
        while True:
            block = proc.stderr.read(1024)
            if not block:
                break
            if total < 4000:
                kept.append(block)
                total += len(block)
        self._stderr = _redact(b"".join(kept).decode("utf-8", "replace"))

    def _trace(self, direction, payload):
        path = self.trace
        if not path:
            return
        try:
            line = json.dumps(
                {"dir": direction, "msg": _trace_view(payload)},
                ensure_ascii=False, default=str,
            )
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            return

    def _detail(self, text):
        cleaned = _redact(text)
        extra = _redact(self._stderr)
        if extra and extra not in cleaned:
            return (cleaned + " | " + extra)[-240:]
        return cleaned or "agent Cursor en erreur"
