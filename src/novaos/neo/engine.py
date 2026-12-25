"""The program that thinks: ``llama-server`` of llama.cpp (package novaos-neo), started by the window and gone with it.

It listens on a socket file that only this user can open – nothing on the network, no port – and never goes online
itself. After a few minutes without a question it gives the memory back."""

from __future__ import annotations

import collections
import http.client
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time

from novaos.common.i18n import _
from novaos.kit import Failed

PROGRAM = "/usr/lib/novaos-neo/llama-server"
CONTEXT = 8192               # tokens: about 20 pages of conversation
REST = 300                   # seconds without a question until the memory is free again
START = 240                  # seconds a slow drive may take to read the model


class _Local(http.client.HTTPConnection):
    """HTTP through a socket file."""

    def __init__(self, path: str, timeout: float):
        super().__init__("neo", timeout=timeout)
        self._path = path
        self.line: socket.socket | None = None

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self._path)
        self.line = self.sock       # http.client lets go of it while the answer is still coming


def threads(cores: int) -> int:
    """All real cores but one, so that the desktop keeps running smoothly."""
    return max(1, min(cores - 1, 12)) if cores > 2 else max(1, cores)


def cores() -> int:
    import psutil

    return psutil.cpu_count(logical=False) or os.cpu_count() or 2


def command(model: str, sock: str, count: int) -> list[str]:
    cmd = [PROGRAM, "--model", model, "--host", sock, "--ctx-size", str(CONTEXT), "--parallel", "1", "--threads", str(count),
           "--no-ui", "--offline", "--no-slots", "--cache-ram", "0", "--sleep-idle-seconds", str(REST), "--reasoning-budget", "1200",
           "--log-colors", "off"]
    if shutil.which("setpriv"):       # it must not live on when the window crashes
        cmd = ["setpriv", "--pdeathsig", "TERM", "--", *cmd]
    return cmd


class Engine:
    """``begin`` in the main thread, everything else from any thread."""

    def __init__(self):
        self._proc: subprocess.Popen | None = None
        self._model = ""
        self._sock = ""
        self._dir = ""
        self._said: collections.deque = collections.deque(maxlen=30)
        self._talk: _Local | None = None
        self._lock = threading.Lock()

    @staticmethod
    def installed() -> bool:
        return os.access(PROGRAM, os.X_OK)

    def runs(self, model: str) -> bool:
        return self._proc is not None and self._proc.poll() is None and self._model == model

    def begin(self, model: str) -> None:
        if self.runs(model):
            return
        self.end()
        base = os.environ.get("XDG_RUNTIME_DIR") or None
        self._dir = tempfile.mkdtemp(prefix="nova-neo-", dir=base if base and os.path.isdir(base) else None)   # 0700
        self._sock = os.path.join(self._dir, "neo.sock")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_", "GGML_"))}
        self._said.clear()
        self._model = model
        self._proc = subprocess.Popen(command(model, self._sock, threads(cores())), stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env, cwd="/",
                                      text=True, errors="replace", preexec_fn=lambda: os.nice(4))
        threading.Thread(target=self._listen, args=(self._proc, self._said), daemon=True).start()

    @staticmethod
    def _listen(proc: subprocess.Popen, said: collections.deque) -> None:
        for line in proc.stderr:
            said.append(line.rstrip())

    def end(self) -> None:
        proc, self._proc = self._proc, None
        self._model = ""
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(3)
        if self._dir:
            shutil.rmtree(self._dir, ignore_errors=True)
            self._dir = ""

    def last_words(self) -> str:
        return "\n".join(self._said)

    def ready(self, given_up=lambda: False) -> None:
        """Wait until the model is in memory."""
        proc, until = self._proc, time.monotonic() + START
        while time.monotonic() < until and not given_up():
            if proc is None or proc.poll() is not None:
                words = self.last_words().lower()
                if "alloc" in words or "memory" in words or (proc is not None and proc.returncode in (-9, 137)):
                    raise Failed(_("There is not enough free memory for this model. Close other apps or choose a smaller model."))
                raise Failed(_("Neo could not start. Please choose another model or load this one again."))
            try:
                talk = _Local(self._sock, 5)
                talk.request("GET", "/health")
                good = talk.getresponse().status == 200
                talk.close()
                if good:
                    return
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(0.15)
        if not given_up():
            raise Failed(_("The model takes too long to start. Please choose a smaller one."))

    def ask(self, messages: list[dict], think: bool, took, longest: int = 2048) -> dict:
        """One answer, piece by piece: ``took(kind, text)`` with "text" or "thought". Gives back how it ended."""
        body = {"messages": messages, "stream": True, "max_tokens": longest + (1300 if think else 0), "cache_prompt": True,
                "stream_options": {"include_usage": True}, "chat_template_kwargs": {"enable_thinking": think}}
        if not think:
            body["reasoning_effort"] = "none"
        talk = _Local(self._sock, 600)
        with self._lock:
            self._talk = talk
        out = {"why": "", "tokens": 0, "speed": 0.0}
        try:
            talk.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
            answer = talk.getresponse()
            if answer.status != 200:
                raise Failed(problem(answer.read(4000)))
            for raw in answer:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    if line.startswith("error:"):
                        raise Failed(problem(line[6:].encode()))
                    continue
                if line == "data: [DONE]":
                    break
                piece = json.loads(line[5:])
                if "error" in piece:
                    raise Failed(problem(line[5:].encode()))
                times = piece.get("timings") or {}
                if times:
                    out["tokens"], out["speed"] = times.get("predicted_n", 0), times.get("predicted_per_second", 0.0)
                for choice in piece.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("reasoning_content"):
                        took("thought", delta["reasoning_content"])
                    if delta.get("content"):
                        took("text", delta["content"])
                    out["why"] = choice.get("finish_reason") or out["why"]
            if not out["why"]:
                raise OSError("the answer ended without an end")
            return out
        except (OSError, http.client.HTTPException, ValueError, AttributeError) as exc:
            if self._talk is not talk:        # stopped on purpose
                return {**out, "why": "stopped"}
            if self._proc is None or self._proc.poll() is not None:
                raise Failed(_("Neo stopped working – probably the memory was full. Close other apps or choose a smaller model.")) from exc
            raise Failed(_("The answer broke off. Please try again.")) from exc
        finally:
            with self._lock:
                if self._talk is talk:
                    self._talk = None
            talk.close()

    def stop(self) -> None:
        """Neo stops in the middle of the sentence."""
        with self._lock:
            talk, self._talk = self._talk, None
        if talk is not None and talk.line is not None:
            try:
                talk.line.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def problem(raw: bytes) -> str:
    try:
        said = json.loads(raw).get("error", {})
        text = said.get("message", "") if isinstance(said, dict) else str(said)
    except ValueError:
        text = ""
    if "context" in text or "exceed" in text:
        return _("This conversation is too long for the model. Start a new chat or attach less.")
    return _("Neo could not answer that. Please ask in another way.")
