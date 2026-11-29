"""Session persistante `codex app-server` (quota ChatGPT/Codex), sans outil."""
from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path


class CodexSessionError(RuntimeError):
    pass


def codex_executable():
    explicit = os.environ.get("SOLVIA_CODEX_EXE")
    if explicit:
        return explicit
    found = shutil.which("codex")
    if found:
        return found
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OpenAI" / "Codex" / "bin" / "codex.exe"
    return str(local)


class CodexAppSession:
    """Un processus app-server et un thread par table. ask() = un tour."""

    def __init__(self, model, effort="low", fast=True, workspace=None, timeout=60,
                 trace=None, argv=None, instructions=None):
        self.model = model
        self.effort = effort
        self.fast = fast
        self.workspace = Path(workspace or Path(os.environ.get("TEMP") or ".") / "solvia-codex-empty")
        self.timeout = timeout
        self.trace = trace
        self.argv = argv or [codex_executable(), "app-server"]
        self.instructions = instructions or (
            "Tu es l'agent de conseil poker de Solvia. N'appelle aucun outil, "
            "n'ouvre aucun fichier, ne lance aucune commande. Réponds uniquement en JSON."
        )
        self._proc = None
        self._queue = queue.Queue()
        self._id = 0
        self.thread_id = None
        self._trace_file = None
        # Journal des tokens par tour (jamais bloquant).
        self.usage_meta = {}
        self.usage_log = None
        self._usage = {}
        self._usage_pending = {}
        self._usage_lock = threading.Lock()

    def _log(self, direction, message):
        if self._trace_file is None:
            return
        self._trace_file.write(json.dumps({"dir": direction, "t": time.time(), "msg": message},
                                          ensure_ascii=False) + "\n")
        self._trace_file.flush()

    def _write(self, message):
        self._log("out", message)
        try:
            self._proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
            self._proc.stdin.flush()
        except (OSError, ValueError) as exc:
            raise CodexSessionError(f"app-server fermé ({exc})") from None

    def _request(self, method, params):
        self._id += 1
        self._write({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        return self._id

    def _reader(self):
        for line in self._proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except ValueError:
                continue
            self._log("in", message)
            if message.get("method") == "thread/tokenUsage/updated":
                self._on_usage(message.get("params") or {})
            self._queue.put(message)
        self._queue.put(None)

    def _on_usage(self, params):
        """Thread lecteur : garde la derniere mesure du tour, ou l'ecrit si le tour est fini."""
        try:
            if self.thread_id and params.get("threadId") != self.thread_id:
                return
            turn = params.get("turnId")
            with self._usage_lock:
                context = self._usage_pending.pop(turn, None)
                if context is None:
                    self._usage[turn] = params
                    return
            self._emit_usage(params, context)
        except Exception:
            return

    def _finish_turn(self, turn_id, started):
        try:
            context = {"model": self.model, "effort": self.effort, **(self.usage_meta or {}),
                       "latency_ms": round((time.monotonic() - started) * 1000)}
            with self._usage_lock:
                params = self._usage.pop(turn_id, None) if turn_id else None
                if params is None and not turn_id and len(self._usage) == 1:
                    params = self._usage.pop(next(iter(self._usage)))
                if params is None:
                    # mesure en retard : ecrite par le thread lecteur a son arrivee
                    self._usage_pending[turn_id] = context
                    return
            self._emit_usage(params, context)
        except Exception:
            return

    def _emit_usage(self, params, context):
        try:
            from .usage import write_usage
            write_usage(params, context, self.usage_log)
        except Exception:
            return

    def _next(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CodexSessionError("délai du modèle Codex dépassé")
        try:
            message = self._queue.get(timeout=remaining)
        except queue.Empty:
            raise CodexSessionError("délai du modèle Codex dépassé") from None
        if message is None:
            raise CodexSessionError("app-server Codex arrêté")
        if "method" in message and "id" in message:
            # Demande du serveur (approbation, outil, saisie) : toujours refusée.
            self._write({"jsonrpc": "2.0", "id": message["id"], "result": {"decision": "decline"}})
            return None
        return message

    def _wait(self, request_id, deadline):
        while True:
            message = self._next(deadline)
            if message is None or "method" in message:
                continue
            if message.get("id") == request_id:
                if "error" in message:
                    raise CodexSessionError(str(message["error"].get("message") or message["error"]))
                return message.get("result") or {}

    def start(self):
        if self._proc is not None:
            return
        self.workspace.mkdir(parents=True, exist_ok=True)
        if self.trace:
            Path(self.trace).parent.mkdir(parents=True, exist_ok=True)
            self._trace_file = open(self.trace, "a", encoding="utf-8")
        try:
            self._proc = subprocess.Popen(
                self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=str(self.workspace),
                encoding="utf-8", errors="replace", bufsize=1,
            )
        except OSError as exc:
            raise CodexSessionError(f"codex impossible à lancer ({exc})") from None
        threading.Thread(target=self._reader, daemon=True).start()
        deadline = time.monotonic() + self.timeout
        self._wait(self._request("initialize", {"clientInfo": {"name": "solvia", "version": "1"}}), deadline)
        self._write({"jsonrpc": "2.0", "method": "initialized"})
        params = {
            "model": self.model, "cwd": str(self.workspace), "approvalPolicy": "never",
            "sandbox": "read-only", "ephemeral": True, "baseInstructions": self.instructions,
        }
        if self.fast:
            params["serviceTier"] = "priority"
        result = self._wait(self._request("thread/start", params), deadline)
        self.thread_id = (result.get("thread") or {}).get("id")
        if not self.thread_id:
            raise CodexSessionError("thread Codex non créé")

    def ask(self, prompt, timeout=None):
        if self._proc is None:
            self.start()
        started = time.monotonic()
        deadline = started + (timeout or self.timeout)
        params = {"threadId": self.thread_id, "input": [{"type": "text", "text": prompt}],
                  "effort": self.effort}
        if self.fast:
            params["serviceTier"] = "priority"
        request_id = self._request("turn/start", params)
        parts, final = [], None
        while True:
            message = self._next(deadline)
            if message is None:
                continue
            method = message.get("method", "")
            if not method:
                if message.get("id") == request_id and "error" in message:
                    raise CodexSessionError(str(message["error"].get("message") or message["error"]))
                continue
            params_in = message.get("params") or {}
            if method.endswith("agentMessage/delta"):
                parts.append(params_in.get("delta") or "")
            elif method == "item/completed":
                item = params_in.get("item") or {}
                if item.get("type") == "agentMessage" and item.get("text"):
                    final = item["text"]
            elif method == "error":
                error = params_in.get("error") or params_in
                if not params_in.get("willRetry"):
                    raise CodexSessionError(str(error.get("message") if isinstance(error, dict) else error))
            elif method == "turn/completed":
                turn = params_in.get("turn") if isinstance(params_in.get("turn"), dict) else {}
                self._finish_turn(turn.get("id") or params_in.get("turnId"), started)
                return final if final is not None else "".join(parts)

    def close(self):
        proc, self._proc = self._proc, None
        if proc is not None:
            try:
                proc.kill()
            except OSError:
                pass
        if self._trace_file is not None:
            self._trace_file.close()
            self._trace_file = None
