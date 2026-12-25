"""The conversations: what was said, in the window and in files of this user, and how an answer comes about."""

from __future__ import annotations

import datetime
import json
import os
import re
import secrets
import threading
import time

from PyQt6.QtCore import QAbstractListModel, QModelIndex, QObject, QSettings, Qt, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from novaos.common.i18n import LANG, _
from novaos.kit import Failed, beside
from novaos.neo import models, orders
from novaos.neo.engine import CONTEXT, Engine

LETTERS = 3.2                # letters per token, a careful guess for German
FILE_TYPES = (".txt", ".md", ".csv", ".json", ".xml", ".html", ".css", ".js", ".ts", ".py", ".java", ".c", ".cpp", ".h", ".rs", ".go", ".sh",
              ".ini", ".conf", ".cfg", ".yaml", ".yml", ".toml", ".log", ".sql", ".srt", ".tex", ".desktop", ".service", ".pdf", ".docx", ".odt")


def folder() -> str:
    return os.path.join(os.path.dirname(models.folder()), "chats")


# ------------------------------------------------------------------ text for the window
def tame(text: str) -> str:
    """Markdown without HTML and without pictures: an answer never loads anything from the internet."""
    out = []
    for i, part in enumerate(re.split(r"(`+[^`\n]*`+)", text)):
        out.append(part if i % 2 else part.replace("&", "&amp;").replace("<", "&lt;").replace("![", "["))
    return simple_sums("".join(out))


_SIGNS = {r"\times": "×", r"\cdot": "·", r"\div": "÷", r"\approx": "≈", r"\le": "≤", r"\leq": "≤", r"\ge": "≥", r"\geq": "≥", r"\neq": "≠",
          r"\pm": "±", r"\rightarrow": "→", r"\to": "→", r"\Rightarrow": "⇒", r"\pi": "π", r"\infty": "∞", r"\sum": "Σ", r"\Delta": "Δ",
          r"\alpha": "α", r"\beta": "β", r"\degree": "°", r"\circ": "°", r"\quad": "  ", r"\,": " ", r"\%": "%", r"\left": "", r"\right": ""}


def simple_sums(text: str) -> str:
    """The models like to write formulas as LaTeX, which nobody can read: make plain signs of the simple ones."""
    def one(hit: re.Match) -> str:
        sums = hit[1]
        sums = re.sub(r"\\(?:text|mathrm|mathbf|textbf|operatorname)\{([^{}]*)\}", r"\1", sums)
        for _i in range(3):
            sums = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1) / (\2)", sums)
        sums = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", sums)
        for sign in sorted(_SIGNS, key=len, reverse=True):
            sums = re.sub(re.escape(sign) + (r"(?![a-zA-Z])" if sign[-1].isalpha() else ""), lambda _m, s=sign: _SIGNS[s], sums)
        sums = re.sub(r"\((\w+)\) / \((\w+)\)", r"\1 / \2", sums)
        sums = sums.replace("^2", "²").replace("^3", "³").replace("{,}", ",").replace("*", "\\*").replace("_", "\\_")
        return re.sub(r"[ \t]+", " ", sums).strip()

    text = re.sub(r"\$\$\s*(.+?)\s*\$\$", lambda m: "\n\n**" + one(m) + "**\n\n", text, flags=re.S)
    text = re.sub(r"\\\[\s*(.+?)\s*\\\]", lambda m: "\n\n**" + one(m) + "**\n\n", text, flags=re.S)
    text = re.sub(r"\\\((.+?)\\\)", one, text)
    return re.sub(r"\$(?=[^\s$])([^$\n]*[^\s$])\$(?!\d)", lambda m: one(m) if re.search(r"[\\=^]", m[1]) else m[0], text)


def blocks(text: str) -> list[dict]:
    """The answer as pieces: text (Markdown) and code, which gets a box and a button of its own."""
    out: list[dict] = []
    now: list[str] = []
    code: str | None = None
    lang = ""

    def close() -> None:
        piece = "\n".join(now).strip("\n")
        if code is not None:
            out.append({"kind": "code", "text": piece, "lang": lang})
        elif piece.strip():
            out.append({"kind": "text", "text": tame(piece), "lang": ""})
        now.clear()

    for line in text.split("\n"):
        fence = re.match(r"^\s{0,3}(`{3,}|~{3,})\s*([\w+#.-]*)", line)
        if fence and code is None:
            close()
            code, lang = fence[1], fence[2]
        elif fence and line.strip().startswith(code or "```") and not fence[2]:
            close()
            code, lang = None, ""
        else:
            now.append(line)
    close()
    return out


# ------------------------------------------------------------------ what is told to the model
def first_name() -> str:
    import pwd

    me = pwd.getpwuid(os.getuid())
    name = me.pw_gecos.split(",")[0].strip()
    return name.split(" ")[0] if name else ""


def role(model: models.Model, day: datetime.date | None = None) -> str:
    """Who Neo is. Short: small models mix up long explanations."""
    day = day or datetime.date.today()
    german = LANG == "de"
    language = "Deutsch und duze die Person" if german else "the language of the question"
    if german:
        return (f"Du bist Neo, die KI in NovaOS 4. Du rechnest auf diesem PC, ohne Internet. Antworte auf {language}. Komm sofort zur Sache: "
                "keine Begrüßung, keine Vorstellung, keine Wiederholung der Frage. Halte dich kurz, außer die Person möchte einen langen Text. "
                "Wenn du etwas nicht sicher weißt, sag das. Schreib Formeln als normalen Text ohne LaTeX. "
                f"Heute ist {orders.long_date(day)}. "
                f"Nur wenn nach dir gefragt wird: Du heißt Neo, dein Modell ist {model.name}, dahinter steckt {model.behind}.")
    return (f"You are Neo, the AI in NovaOS 4. You run on this PC, without internet. Answer in {language}. Come straight to the point: "
            "no greeting, no introduction, do not repeat the question. Be brief unless a long text is wanted. "
            "If you are not sure, say so. Write formulas as plain text without LaTeX. "
            f"Today is {orders.long_date(day)}. "
            f"Only if someone asks about you: your name is Neo, your model is {model.name}, behind it is {model.behind}.")


def fitting(lines: list[dict], limit: float) -> list[dict]:
    """The newest messages that fit into the memory of the model, starting with one of the person."""
    out: list[dict] = []
    used = 0
    for line in reversed(lines):
        used += len(line["content"]) + 20
        if out and used > limit:
            break
        out.insert(0, line)
    while out and out[0]["role"] != "user":
        out.pop(0)
    return out


def messages(chat: list[dict], model: models.Model) -> list[dict]:
    """The chat as the model gets it: orders carried out by NovaOS and answers without a text are left out."""
    lines: list[dict] = []
    for m in chat:
        if m.get("order") or not m["text"].strip():
            if m["role"] == "neo" and lines and lines[-1]["role"] == "user":
                lines.pop()
            continue
        text = "".join(_("File “{name}”:").format(name=f["name"]) + "\n" + f["text"] + "\n\n" for f in m.get("files") or []) + m["text"]
        lines.append({"role": "assistant" if m["role"] == "neo" else "user", "content": text})
    return [{"role": "system", "content": role(model)}] + fitting(lines, (CONTEXT - 1800) * LETTERS)


def read_file(path: str, limit: int = 16000) -> dict:
    """The text of a file to talk about."""
    name = os.path.basename(path)
    kind = os.path.splitext(name)[1].lower()
    from novaos.kit import output

    if not os.path.isfile(path):
        raise Failed(_("This file cannot be read."))
    if kind == ".pdf":
        text = output("pdftotext", "-layout", "-nopgbrk", path, "-", timeout=30, check=True)
    elif kind in (".docx", ".odt"):
        text = office_text(path, kind)
    else:
        try:
            with open(path, "rb") as fh:
                raw = fh.read(limit * 4)
        except OSError:
            raise Failed(_("This file cannot be read.")) from None
        if b"\0" in raw:
            raise Failed(_("Neo can only read text: text files, PDF and documents."))
        text = raw.decode("utf-8", "replace")
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]{3,}", "  ", text)).strip()
    if not text:
        raise Failed(_("There is no text in this file."))
    return {"name": name, "text": text[:limit], "cut": len(text) > limit}


def office_text(path: str, kind: str) -> str:
    import zipfile

    try:
        with zipfile.ZipFile(path) as box:
            info = box.getinfo("word/document.xml" if kind == ".docx" else "content.xml")
            if info.file_size > 30_000_000:
                raise Failed(_("This file is too large."))
            xml = box.read(info).decode("utf-8", "replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        raise Failed(_("This file cannot be read.")) from None
    import html

    xml = re.sub(r"</(?:w:p|text:p|text:h)>", "\n", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<w:tab/>|<text:tab/>", "\t", xml)))


# ------------------------------------------------------------------ files
class Store:
    """One file per conversation, readable only for this user."""

    def __init__(self, base: str | None = None):
        self.base = base or folder()

    def _path(self, ident: str) -> str:
        return os.path.join(self.base, ident + ".json")

    def list(self) -> list[dict]:
        out = []
        for name in os.listdir(self.base) if os.path.isdir(self.base) else []:
            if name.endswith(".json"):
                chat = self.load(name[:-5])
                if chat:
                    out.append({k: chat[k] for k in ("id", "title", "changed")})
        return sorted(out, key=lambda c: -c["changed"])

    def load(self, ident: str) -> dict | None:
        try:
            with open(self._path(ident), encoding="utf-8") as fh:
                chat = json.load(fh)
            if isinstance(chat["lines"], list) and isinstance(chat["title"], str) and chat["changed"] > 0:
                return {**chat, "id": ident}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

    def save(self, chat: dict) -> None:
        os.makedirs(self.base, mode=0o700, exist_ok=True)
        path = self._path(chat["id"])
        with open(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as fh:
            json.dump(chat, fh, ensure_ascii=False)
        os.replace(path + ".new", path)

    def remove(self, ident: str) -> None:
        if os.path.exists(self._path(ident)):
            os.unlink(self._path(ident))


def group(when: float, now: float | None = None) -> str:
    day = datetime.date.fromtimestamp(when)
    gone = (datetime.date.fromtimestamp(now or time.time()) - day).days
    return _("Today") if gone <= 0 else _("Yesterday") if gone == 1 else _("This week") if gone < 7 else _("Older")


def title_of(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= 44 else line[:43].rsplit(" ", 1)[0].rstrip(",;:") + " …"


# ------------------------------------------------------------------ for the window
class Lines(QAbstractListModel):
    """The messages of the open conversation; only what changes is drawn again."""

    ROLES = ("role", "text", "blocks", "files", "order", "thought", "state", "note")
    FIRST = Qt.ItemDataRole.UserRole + 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: list[dict] = []

    def roleNames(self):  # noqa: N802 - Qt API
        return {self.FIRST + i: ("said_" + n).encode() for i, n in enumerate(self.ROLES)}

    def rowCount(self, parent=QModelIndex()):  # noqa: B008, N802 - Qt API
        return 0 if parent.isValid() else len(self.rows)

    def data(self, index, role=0):
        if not index.isValid() or not 0 <= index.row() < len(self.rows):
            return None
        name = self.ROLES[role - self.FIRST] if self.FIRST <= role < self.FIRST + len(self.ROLES) else ""
        row = self.rows[index.row()]
        if name == "blocks":
            return blocks(row["text"]) if row["role"] == "neo" else []
        if name == "files":
            return [f["name"] for f in row.get("files") or []]
        return row.get(name) or ({} if name == "order" else "")

    def put(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def add(self, row: dict) -> None:
        self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows))
        self.rows.append(row)
        self.endInsertRows()

    def drop(self, at: int) -> None:
        self.beginRemoveRows(QModelIndex(), at, len(self.rows) - 1)
        del self.rows[at:]
        self.endRemoveRows()

    def touch(self, at: int) -> None:
        self.dataChanged.emit(self.index(at), self.index(at))


class Talk(QObject):
    """The conversation of the window."""

    changed = pyqtSignal()
    failed = pyqtSignal(str)
    needsModel = pyqtSignal()  # noqa: N815 - a question is waiting, but no model is there
    came = pyqtSignal()        # something new at the end of the conversation
    _piece = pyqtSignal(str, str, str)
    _ended = pyqtSignal(str, object, str)

    def __init__(self, known: models.Models, parent=None):
        super().__init__(parent)
        self.known = known
        self.store = Store()
        self.engine = Engine()
        self.lines = Lines(self)
        self._set = QSettings("NovaOS", "Neo")
        self._chat: dict | None = None
        self._list = self.store.list()
        self._state = ""             # "", "wake", "think", "write"
        self._turn = ""              # the answer that is being written
        self._waiting = ""           # a question without a model
        self._files: list[dict] = []
        self._tick = QTimer(self, interval=80, singleShot=True)
        self._tick.timeout.connect(lambda: self.lines.touch(len(self.lines.rows) - 1))
        self._piece.connect(self._took)
        self._ended.connect(self._end)
        known.came.connect(self._model_came)
        known.changed.connect(self.changed)

    # ---------------------------------------------------------- what is shown
    @pyqtProperty(QObject, constant=True)
    def said(self):
        return self.lines

    @pyqtProperty("QVariantList", notify=changed)
    def chats(self) -> list:
        return [{**c, "group": group(c["changed"])} for c in self._list]

    @pyqtProperty(str, notify=changed)
    def here(self) -> str:
        return self._chat["id"] if self._chat else ""

    @pyqtProperty(str, notify=changed)
    def title(self) -> str:
        return self._chat["title"] if self._chat else ""

    @pyqtProperty(str, notify=changed)
    def state(self) -> str:
        return self._state

    @pyqtProperty("QVariantList", notify=changed)
    def files(self) -> list:
        return [{"name": f["name"], "cut": f["cut"]} for f in self._files]

    @pyqtProperty(str, constant=True)
    def person(self) -> str:
        return first_name()

    @pyqtProperty(str, notify=changed)
    def greeting(self) -> str:
        hour = datetime.datetime.now().hour
        text = _("Good night") if hour < 5 else _("Good morning") if hour < 11 else _("Hello") if hour < 18 else _("Good evening")
        return f"{text}, {first_name()}" if first_name() else text

    @pyqtProperty(bool, constant=True)
    def works(self) -> bool:
        return Engine.installed()

    @pyqtProperty(str, notify=changed)
    def model(self) -> str:
        """The chosen model, if it is there; otherwise the best one that is."""
        have = [m for m in models.MODELS if models.there(m)]
        wish = str(self._set.value("model", ""))
        if any(m.id == wish for m in have):
            return wish
        for ident in ("neo-1", "neo-pro", "pronix-55", "lanev-57", "lanev-56"):
            if any(m.id == ident for m in have):
                return ident
        return ""

    @pyqtProperty(str, notify=changed)
    def modelName(self) -> str:  # noqa: N802
        return models.BY_ID[self.model].name if self.model else ""

    @pyqtProperty(bool, notify=changed)
    def canThink(self) -> bool:  # noqa: N802
        return bool(self.model) and models.BY_ID[self.model].thinks

    @pyqtProperty(bool, notify=changed)
    def think(self) -> bool:
        return str(self._set.value("think", "false")) == "true"

    # ---------------------------------------------------------- choosing
    @pyqtSlot(str)
    def setModel(self, ident: str) -> None:  # noqa: N802
        if ident in models.BY_ID:
            self._set.setValue("model", ident)
            self.changed.emit()

    @pyqtSlot(bool)
    def setThink(self, on: bool) -> None:  # noqa: N802
        self._set.setValue("think", "true" if on else "false")
        self.changed.emit()

    @pyqtSlot()
    def fresh(self) -> None:
        self.stop()
        self._chat = None
        self._files = []
        self.lines.put([])
        self.changed.emit()

    @pyqtSlot(str)
    def open(self, ident: str) -> None:
        if ident == self.here:
            return
        chat = self.store.load(ident)
        self.stop()
        if chat is None:
            self.failed.emit(_("This conversation cannot be read."))
            return
        for line in chat["lines"]:
            if line.get("state") == "writes":
                line["state"] = "stopped"
        self._chat = chat
        self._files = []
        self.lines.put(chat["lines"])
        self.changed.emit()
        self.came.emit()

    @pyqtSlot(str)
    def remove(self, ident: str) -> None:
        if ident == self.here:
            self.fresh()
        self.store.remove(ident)
        self._list = [c for c in self._list if c["id"] != ident]
        self.changed.emit()

    @pyqtSlot()
    def removeAll(self) -> None:  # noqa: N802
        self.fresh()
        for c in self._list:
            self.store.remove(c["id"])
        self._list = []
        self.changed.emit()

    @pyqtSlot(str, str)
    def rename(self, ident: str, title: str) -> None:
        chat = self._chat if ident == self.here else self.store.load(ident)
        title = title_of(title)
        if chat and title:
            chat["title"] = title
            self._save(chat)

    # ---------------------------------------------------------- files
    @pyqtSlot(str)
    def attach(self, url: str) -> None:
        from PyQt6.QtCore import QUrl

        path = QUrl(url).toLocalFile() if url.startswith("file:") else url
        if len(self._files) >= 4:
            self.failed.emit(_("Up to four files at once."))
            return

        def job():
            try:
                return read_file(path)
            except Failed as exc:
                return str(exc)

        def then(found) -> None:
            if isinstance(found, dict):
                self._files.append(found)
                self.changed.emit()
                if found["cut"]:
                    self.failed.emit(_("“{name}” is long: Neo reads the beginning of it.").format(name=found["name"]))
            else:
                self.failed.emit(found or _("This file cannot be read."))
        beside(job, then)

    @pyqtSlot(int)
    def detach(self, at: int) -> None:
        if 0 <= at < len(self._files):
            del self._files[at]
            self.changed.emit()

    # ---------------------------------------------------------- asking
    @pyqtSlot(str)
    def ask(self, text: str) -> None:
        text = text.strip()
        if not text or self._state:
            return
        order = None if self._files else orders.understand(text)
        if order is None and not self.model:
            self._waiting = text
            self.needsModel.emit()
            return
        self._add({"role": "you", "text": text, "files": self._files})
        self._files = []
        if order is not None:
            self._do(order)
        else:
            self._answer()

    def _add(self, line: dict) -> None:
        if self._chat is None:
            self._chat = {"id": secrets.token_hex(8), "title": title_of(line["text"]), "changed": time.time(), "lines": self.lines.rows}
            self.lines.put(self._chat["lines"])
        self.lines.add(line)
        self._save(self._chat)
        self.came.emit()

    def _save(self, chat: dict) -> None:
        chat["changed"] = time.time()
        try:
            self.store.save(chat)
        except OSError as exc:
            self.failed.emit(_("The conversation could not be saved: {why}").format(why=exc.strerror or exc))
        self._list = [{k: chat[k] for k in ("id", "title", "changed")}] + [c for c in self._list if c["id"] != chat["id"]]
        self.changed.emit()

    def _do(self, order: orders.Order) -> None:
        chat = self._chat
        self._state = "do"
        self.changed.emit()

        def job() -> orders.Done:
            try:
                return orders.carry_out(order)
            except Exception:  # noqa: BLE001 - one order that fails must not end the conversation
                import traceback

                traceback.print_exc()
                return orders.Done(_("That did not work on this PC."), "dialog-warning-symbolic", False)

        def then(done: orders.Done | None) -> None:
            self._state = ""
            if self._chat is chat and done is not None:
                self._add({"role": "neo", "text": "", "order": {"text": done.text, "icon": done.icon, "good": done.good, "button": done.button,
                           "then": {"kind": done.then.kind, "args": done.then.args} if done.then else {}}})
            self.changed.emit()
        beside(job, then)

    @pyqtSlot(int)
    def press(self, at: int) -> None:
        """The button of an order, e.g. "Shut down". It works once."""
        row = self.lines.rows[at] if 0 <= at < len(self.lines.rows) else {}
        then = (row.get("order") or {}).get("then")
        if not then or self._state:
            return
        row["order"] = {**row["order"], "button": "", "then": {}}
        self.lines.touch(at)
        self._do(orders.Order(then["kind"], then["args"]))

    def _answer(self) -> None:
        model = models.BY_ID[self.model]
        chat, think = self._chat, self.think and model.thinks
        text = messages(chat["lines"], model)
        turn = self._turn = secrets.token_hex(4)
        self.lines.add({"role": "neo", "text": "", "thought": "", "state": "writes", "note": ""})
        self.came.emit()
        if not self.engine.runs(model.path):
            free = models.memory()[1]
            if not models.fits(model, free):
                self._state = "wake"
                self._ended.emit(turn, None, _("{name} needs about {need} of free memory, but only {free} are free. Close other apps or choose a smaller model.")
                                 .format(name=model.name, need=models.size((model.size / models.GB * 1.08 + 0.7) * models.GB), free=models.size(free * models.GB)))
                return
            try:
                self.engine.begin(model.path)
            except OSError:
                self._ended.emit(turn, None, _("Neo is not completely installed. Please search for updates."))
                return
        self._state = "wake"
        self.changed.emit()

        def work() -> None:
            found, said = None, ""
            try:
                self.engine.ready(lambda: self._turn != turn)
                if self._turn == turn:
                    self._piece.emit(turn, "ready", "")
                    found = self.engine.ask(text, think, lambda kind, more: self._piece.emit(turn, kind, more))
            except Failed as exc:
                said = str(exc)
            except Exception as exc:  # noqa: BLE001
                said = str(exc) or _("That did not work.")
            try:
                self._ended.emit(turn, found, said)
            except RuntimeError:      # the window is closed already
                pass

        threading.Thread(target=work, daemon=True).start()

    def _took(self, turn: str, kind: str, more: str) -> None:
        if turn != self._turn or not self.lines.rows:
            return
        row = self.lines.rows[-1]
        if kind == "ready":
            self._state = "think"
            self.changed.emit()
            return
        if kind == "thought":
            row["thought"] = row.get("thought", "") + more
        else:
            if self._state != "write":
                self._state = "write"
                self.changed.emit()
            row["text"] = (row["text"] + more).lstrip("\n")
        if not self._tick.isActive():
            self._tick.start()

    def _end(self, turn: str, found: dict | None, said: str) -> None:
        if turn != self._turn or not self.lines.rows:
            return
        self._turn, self._state = "", ""
        row = self.lines.rows[-1]
        row["state"] = "failed" if said else ""
        why = (found or {}).get("why")
        if said:
            row["note"] = said
        elif why == "length":
            row["note"] = _("This is where the space for an answer ended. Write “go on” and it continues.")
        elif why == "stopped" or not row["text"].strip():
            row["state"] = "stopped"
            row["note"] = _("Stopped.") if why == "stopped" else _("No answer came. Please ask in another way.")
        self._tick.stop()
        self.lines.touch(len(self.lines.rows) - 1)
        self._save(self._chat)
        self.came.emit()

    @pyqtSlot()
    def stop(self) -> None:
        if self._turn:
            turn = self._turn
            self.engine.stop()
            self._end(turn, {"why": "stopped"}, "")

    @pyqtSlot()
    def again(self) -> None:
        """Another answer to the last question."""
        rows = self.lines.rows
        if self._state or not rows or not self.model:
            return
        if rows[-1]["role"] == "neo" and not rows[-1].get("order"):
            self.lines.drop(len(rows) - 1)
        if rows and rows[-1]["role"] == "you":
            self._answer()

    def _model_came(self, ident: str) -> None:
        """Loaded: it is used at once, and a question that was waiting is asked."""
        self.setModel(ident)
        waiting, self._waiting = self._waiting, ""
        if waiting and not self._state:
            self.ask(waiting)

    def close(self) -> None:
        self.stop()
        self.engine.end()
