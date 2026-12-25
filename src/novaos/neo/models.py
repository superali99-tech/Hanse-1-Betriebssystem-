"""The models Neo can think with: what they are called, what is behind them, and how they get onto this PC.

They are open models of other makers in the file format of llama.cpp. Each is one file, loaded once from Hugging Face:
a fixed revision with a checksum, so everybody gets exactly the file that was tested."""

from __future__ import annotations

import fcntl
import hashlib
import os
import shutil
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from PyQt6.QtCore import pyqtSignal, pyqtSlot

from novaos.common.i18n import _, number
from novaos.kit import Failed, Part

SITE = "https://huggingface.co/{repo}/resolve/{rev}/{file}"
GB = 1000 ** 3
ROOM = GB                    # so much stays free on the drive
BLOCK = 1 << 20


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    text: str
    behind: str              # the open model and its maker: said openly in the window and by Neo itself
    licence: str
    repo: str
    rev: str
    file: str
    size: int
    sha256: str
    ram: float               # GB of memory the PC should have
    thinks: bool = False     # can think before it answers

    @property
    def url(self) -> str:
        return SITE.format(repo=self.repo, rev=self.rev, file=self.file)

    @property
    def page(self) -> str:
        return "https://huggingface.co/" + self.repo

    @property
    def path(self) -> str:
        return os.path.join(folder(), f"{self.id}-{self.sha256[:8]}.gguf")


# the one that fits most PCs first
MODELS = [
    Model("neo-1", "Neo 1.0", _("The best mix of clever and fast"), _("Gemma 4 E2B by Google"), "Apache 2.0",
          "ggml-org/gemma-4-E2B-it-GGUF", "2a8538c2e2d4687953a86c422c7c623cfd022880", "gemma-4-E2B-it-Q4_0.gguf",
          2841481184, "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52", 7, True),
    Model("neo-pro", "Neo Pro", _("For hard tasks and long texts"), _("Gemma 4 E4B by Google"), "Apache 2.0",
          "ggml-org/gemma-4-E4B-it-GGUF", "8903cb408c7df39cde2ed15fac397e6d7be92951", "gemma-4-E4B-it-Q4_0.gguf",
          4590807392, "a555b900214b477d8880e7832e0b8925e139b0159640036b09fe472b6f2097f2", 11, True),
    Model("pronix-55", "Pronix 5.5", _("Thinks first, strong in code and logic"), _("Qwen 3.5 4B by Alibaba"), "Apache 2.0",
          "ggml-org/Qwen3.5-4B-GGUF", "8d43d974efc48399cb58957ad49c8b26bf5a109c", "Qwen3.5-4B-Q4_K_M.gguf",
          3032091584, "217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14", 7, True),
    Model("lanev-57", "Lanev 5.7", _("Writes clearly and helps every day"), _("Ministral 3 3B by Mistral AI"), "Apache 2.0",
          "mistralai/Ministral-3-3B-Instruct-2512-GGUF", "eb599d408350ea2bb60452cb86be7c7b2fc28227",
          "Ministral-3-3B-Instruct-2512-Q4_K_M.gguf", 2147023008, "9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8", 7),
    Model("lanev-56", "Lanev 5.6", _("Small and fast, for short questions"), _("LFM2.5 1.2B by Liquid AI"), "LFM Open License 1.0",
          "LiquidAI/LFM2.5-1.2B-Instruct-GGUF", "8ed288026e23958ad9dfa92d53ed773a8eee7125", "LFM2.5-1.2B-Instruct-Q4_K_M.gguf",
          730895168, "b1b3de114215d9507409a662a501a631095a479a419584e8a2ded6304b19b4f5", 4),
]
BY_ID = {m.id: m for m in MODELS}


def folder() -> str:
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "novaos", "neo", "models")


def memory() -> tuple[float, float]:
    """GB of memory this PC has, and GB that are free right now."""
    values = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as fh:
            for line in fh:
                name, _sep, rest = line.partition(":")
                values[name] = int(rest.split()[0]) * 1024 / GB
    except (OSError, ValueError, IndexError):
        pass
    return values.get("MemTotal", 0), values.get("MemAvailable", 0)


def there(model: Model) -> bool:
    try:
        return os.path.getsize(model.path) == model.size
    except OSError:
        return False


def advised(total: float) -> str:
    """The model for a PC with so much memory (a PC with "8 GB" says 8.2 or, with graphics inside, 7.4)."""
    return "neo-1" if total >= BY_ID["neo-1"].ram else "lanev-56"


def size(count: float) -> str:
    return _("{n} GB").format(n=number(count / GB, 1)) if count >= GB else _("{n} MB").format(n=round(count / 1e6))


def fits(model: Model, free: float) -> bool:
    """The file is read into memory, and working with it takes some more."""
    return free >= model.size / GB * 1.08 + 0.7


class Stopped(Exception):
    pass


def fetch(model: Model, moved, stop: threading.Event, tries: int = 6) -> None:
    """Load the file of a model. What is there already stays when it breaks off; ``moved(bytes)`` says how far it is."""
    os.makedirs(folder(), mode=0o700, exist_ok=True)
    part = model.path + ".part"
    with open(part, "ab") as out:
        try:
            fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Failed(_("This model is being loaded already.")) from None
        have = out.tell()
        if have > model.size:
            out.truncate(0)
            have = 0
        if shutil.disk_usage(folder()).free < model.size - have + ROOM:
            raise Failed(_("There is not enough free space: {need} are needed.").format(need=size(model.size - have + ROOM)))
        check = hashlib.sha256()
        with open(part, "rb") as old:     # what came the last time belongs to the checksum, too
            while chunk := old.read(BLOCK * 8):
                if stop.is_set():
                    raise Stopped
                check.update(chunk)
        moved(have)
        fails = 0
        while have < model.size:
            try:
                ask = urllib.request.Request(model.url, headers={"Range": f"bytes={have}-", "User-Agent": "Neo"})
                with urllib.request.urlopen(ask, timeout=30) as answer:
                    if have and answer.status != 206:       # the server starts again at the beginning
                        out.truncate(0)
                        have, check = 0, hashlib.sha256()
                    while chunk := answer.read(BLOCK):
                        if stop.is_set():
                            raise Stopped
                        out.write(chunk)
                        check.update(chunk)
                        have += len(chunk)
                        fails = 0
                        moved(have)
                if have < model.size:
                    raise OSError("the connection ended too early")
            except (OSError, urllib.error.URLError) as exc:
                if isinstance(exc, OSError) and exc.errno == 28:
                    raise Failed(_("The drive is full.")) from None
                fails += 1
                if fails >= tries:
                    raise Failed(_("The internet connection broke off. What is loaded so far stays – try again later.")) from None
                if stop.wait(min(30, 2 ** fails)):
                    raise Stopped from None
        out.flush()
        os.fsync(out.fileno())
        if have != model.size or check.hexdigest() != model.sha256:
            out.truncate(0)
            raise Failed(_("The file arrived damaged. Please load it again."))
        os.replace(part, model.path)
    for name in os.listdir(folder()):        # an older file of the same model
        if name.startswith(model.id + "-") and os.path.join(folder(), name) != model.path:
            os.unlink(os.path.join(folder(), name))


class Models(Part):
    """``data.models``: all models with their state; ``job``: the one that is being loaded."""

    moved = pyqtSignal()
    came = pyqtSignal(str)          # a model is there now
    _step = pyqtSignal(float, float)
    _end = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._job: dict = {}
        self._stop = threading.Event()
        self._since = (0.0, 0.0)
        self._step.connect(self._stepped)
        self._end.connect(self._ended)

    def empty(self) -> dict:
        total, free = memory()
        return {"ready": False, "models": self._list(total, free), "ram": round(total), "advised": advised(total)}

    def read(self) -> dict:
        out = self.empty()
        out.pop("ready")
        return out

    @staticmethod
    def _list(total: float, free: float) -> list[dict]:
        found = []
        for m in MODELS:
            half = m.path + ".part"
            found.append({"id": m.id, "name": m.name, "text": m.text, "behind": m.behind, "licence": m.licence, "page": m.page,
                          "size": size(m.size), "there": there(m), "thinks": m.thinks, "advised": m.id == advised(total),
                          "heavy": total < m.ram, "half": round(100 * os.path.getsize(half) / m.size) if os.path.exists(half) else 0})
        return found

    # job: {} or id, percent, text
    def _get_job(self):
        return self._job

    from PyQt6.QtCore import pyqtProperty as _prop
    job = _prop("QVariant", fget=_get_job, notify=moved)
    del _prop

    @property
    def busy(self) -> bool:
        return bool(self._job)

    @pyqtSlot(str)
    def load(self, ident: str) -> None:
        model = BY_ID.get(ident)
        if model is None or self._job or there(model):
            return
        self._stop = stop = threading.Event()
        self._since = (0.0, 0.0)
        self._job = {"id": ident, "percent": 0, "text": _("Getting ready …")}
        self.moved.emit()
        last = [0.0]

        def moved(have: int) -> None:
            now = time.monotonic()
            if now - last[0] > 0.25 or have == model.size:
                last[0] = now
                self._step.emit(float(have), float(model.size))

        def work() -> None:
            said = ""
            try:
                fetch(model, moved, stop)
            except Stopped:
                said = "stopped"
            except Failed as exc:
                said = str(exc)
            except Exception as exc:  # noqa: BLE001 - e.g. a folder that cannot be written
                said = str(exc) or _("That did not work.")
            try:
                self._end.emit(ident, said)
            except RuntimeError:      # the window is closed already
                pass

        threading.Thread(target=work, daemon=True).start()

    @pyqtSlot()
    def pause(self) -> None:
        self._stop.set()

    def _stepped(self, have: float, whole: float) -> None:
        if not self._job:
            return
        now = time.monotonic()
        if not self._since[0]:
            self._since = (now, have)
        text = _("{have} of {whole}").format(have=size(have), whole=size(whole))
        speed = (have - self._since[1]) / max(0.001, now - self._since[0])
        if now - self._since[0] > 3 and speed > 0 and have < whole:
            from novaos.updater.helper import left

            rest = left(50, (whole - have) / speed) if (whole - have) / speed >= 6 else _("less than a minute left")
            text += " · " + rest
        self._job = {**self._job, "percent": min(100.0, 100 * have / whole), "text": text}
        self.moved.emit()

    def _ended(self, ident: str, said: str) -> None:
        self._job = {}
        self.show(models=self._list(*memory()))
        self.moved.emit()
        if said and said != "stopped":
            self.failed.emit(said)
        elif not said:
            self.came.emit(ident)

    @pyqtSlot(str)
    def remove(self, ident: str) -> None:
        model = BY_ID.get(ident)
        if model is None or self._job.get("id") == ident:
            return
        for path in (model.path, model.path + ".part"):
            if os.path.exists(path):
                os.unlink(path)
        self.show(models=self._list(*memory()))
