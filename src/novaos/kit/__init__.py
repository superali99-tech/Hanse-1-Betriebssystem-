"""What the apps of NovaOS 4 are made of: windows in QML with one look, the colours of the system,
texts, icons and helpers that read and change things beside the window.

An app calls ``start`` with its QML file and its parts (``Part``). In QML a part is known by its
name, e.g. ``Sound.data.volume`` and ``Sound.setVolume(40)``; the components are in the module
``Nova`` (folder ``qml``)."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import traceback
from collections import OrderedDict
from urllib.parse import parse_qs, unquote

from PyQt6.QtCore import (QEvent, QObject, QRectF, QSize, Qt, QThreadPool, QTranslator, QUrl, pyqtProperty, pyqtSignal,
                          pyqtSlot)
from PyQt6.QtGui import QColor, QIcon, QImage, QImageReader, QPainter, QPainterPath, QPalette, QPixmap
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickImageProvider
from PyQt6.QtWidgets import QApplication

from novaos.common.app import _session_ends, already_open, back_again, create_app, notify, only_window, run
from novaos.common.i18n import _
from novaos.common.style import mix

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml")
ACCENT = QColor(47, 123, 246)


# ------------------------------------------------------------------ look
COLOURS = ("paper", "side", "card", "field", "text", "hover", "press", "line", "muted", "faint", "accent", "onAccent",
           "accentSoft", "accentText", "ok", "warn", "bad")


class Theme(QObject):
    """The colours of the system as the apps use them. They follow light, dark and the accent at once."""

    changed = pyqtSignal()
    for _name in COLOURS:   # Theme.paper, Theme.card, ... in QML
        locals()[_name] = pyqtProperty(QColor, (lambda name: lambda self: self._c[name])(_name), notify=changed)
    del _name

    def __init__(self, app: QApplication):
        super().__init__(app)
        self._c: dict[str, QColor] = {}
        self._load()
        app.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt API
        if event.type() == QEvent.Type.ApplicationPaletteChange:
            old = self._c
            self._load()
            if old != self._c:
                self.changed.emit()
        return False

    def _load(self) -> None:
        self._c = colours(QApplication.palette())

    @pyqtProperty(bool, notify=changed)
    def dark(self) -> bool:
        return self._c["paper"].lightness() < 128


def colours(pal: QPalette) -> dict[str, QColor]:
    window, text = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.WindowText)
    accent = pal.color(QPalette.ColorRole.Highlight)
    dark = window.lightness() < 128
    # the same tone as the title bar of NovaOS 4: window and frame are one piece
    paper = {(28, 30, 36): QColor(22, 24, 29), (243, 245, 249): QColor(236, 239, 245)}.get(window.getRgb()[:3], window)
    white, black = QColor("white"), QColor("black")
    if dark:
        card, side, field = mix(paper, white, 0.055), mix(paper, white, 0.02), mix(paper, white, 0.095)
    else:
        card, side, field = mix(paper, white, 0.82), mix(paper, white, 0.25), mix(paper, black, 0.045)
    return {
        "paper": paper, "side": side, "card": card, "field": field, "text": text,
        "hover": mix(card, text, 0.06), "press": mix(card, text, 0.11), "line": mix(card, text, 0.11 if dark else 0.10),
        "muted": mix(text, card, 0.38), "faint": mix(text, card, 0.6),
        "accent": accent if accent != QColor(33, 104, 226) else ACCENT, "onAccent": white,
        "accentSoft": mix(card, accent, 0.24 if dark else 0.14), "accentText": mix(accent, white if dark else black, 0.42 if dark else 0.16),
        "ok": QColor("#2fbf71" if dark else "#168a4d"), "warn": QColor("#f0a63a" if dark else "#a86200"),
        "bad": QColor("#f2696d" if dark else "#c92f36"),
    }


# ------------------------------------------------------------------ pictures
def _args(ident: str) -> tuple[str, dict[str, str]]:
    name, _sep, query = ident.partition("?")
    return unquote(name), {k: v[0] for k, v in parse_qs(query).items()}


class Icons(QQuickImageProvider):
    """``image://icon/NAME,OTHER?color=rrggbb``: an icon of the system, on request in one colour."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, ident: str, size: QSize):  # noqa: N802 - Qt API
        names, args = _args(ident)
        side = max(size.width(), size.height(), 16)
        icon = QIcon()
        for name in names.split(","):
            icon = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name)
            if not icon.isNull():
                break
        pix = icon.pixmap(QSize(side, side), 1.0) if not icon.isNull() else QPixmap(side, side)
        if icon.isNull():
            pix.fill(Qt.GlobalColor.transparent)
        elif "color" in args:
            painter = QPainter(pix)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(pix.rect(), QColor("#" + args["color"]))
            painter.end()
        return pix, pix.size()


class Pictures(QQuickImageProvider):
    """``image://picture/PATH?r=12``: a picture that fills its place, with round corners."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, ident: str, size: QSize):  # noqa: N802 - Qt API
        path, args = _args(ident)
        want = size if size.width() > 0 and size.height() > 0 else QSize(320, 180)
        return cover("/" + path.lstrip("/"), want, float(args.get("r", 0))), want


def cover(path: str, want: QSize, radius: float) -> QImage:
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    full = reader.size()
    if full.isValid():   # a photo is read at the size that is needed, not in full
        reader.setScaledSize(full.scaled(want, Qt.AspectRatioMode.KeepAspectRatioByExpanding))
    image = reader.read()
    out = QImage(want, QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(Qt.GlobalColor.transparent)
    if image.isNull():
        return out
    if image.width() < want.width() or image.height() < want.height():
        image = image.scaled(want, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    painter = QPainter(out)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    shape = QPainterPath()
    shape.addRoundedRect(QRectF(0, 0, want.width(), want.height()), radius, radius)
    painter.setClipPath(shape)
    painter.drawImage((want.width() - image.width()) // 2, (want.height() - image.height()) // 2, image)
    painter.end()
    return out


# ------------------------------------------------------------------ texts
class Texts(QTranslator):
    """qsTr("...") in QML takes the same translations as _("...") in Python."""

    def isEmpty(self) -> bool:  # noqa: N802 - Qt API
        return False

    def translate(self, context, source, disambiguation=None, n=-1) -> str | None:
        found = _(source) if source else None
        return found if found != source else None   # None = ask the next translator, in the end the source text


# ------------------------------------------------------------------ work beside the window
class Failed(Exception):
    """Something did not work; the text is for the user."""


class _Return(QObject):
    """Brings results of the other threads back to the window."""
    came = pyqtSignal(object, object)

    def __init__(self):
        super().__init__()
        self.came.connect(lambda then, value: then(value))


_return: _Return | None = None


def beside(job, then=lambda value: None) -> None:
    """Do ``job`` beside the window and give its result to ``then``."""
    global _return
    if _return is None:
        _return = _Return()
    back = _return

    def work() -> None:
        try:
            value = job()
        except Exception:  # noqa: BLE001 - one broken part must not stop the others
            traceback.print_exc()
            value = None
        try:
            back.came.emit(then, value)
        except RuntimeError:   # the window is closed already
            pass

    QThreadPool.globalInstance().start(work)


class Part(QObject):
    """One area of the system for the window: ``read`` collects what is shown (``data`` in QML), ``do`` changes
    something. Both run beside the window, one after the other; only the newest of several equal wishes counts
    (a slider that is being moved)."""

    changed = pyqtSignal()
    failed = pyqtSignal(str)
    _came = pyqtSignal(object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._data: dict = self.empty()
        self._todo: OrderedDict = OrderedDict()
        self._lock = threading.Lock()
        self._busy = False
        self._came.connect(self._take)

    def empty(self) -> dict:
        return {"ready": False}

    def read(self) -> dict:
        return {}

    @pyqtProperty("QVariant", notify=changed)
    def data(self):
        return self._data

    @pyqtSlot()
    def refresh(self) -> None:
        self.do("", None)

    def do(self, name: str, job) -> None:
        with self._lock:
            self._todo.pop(name, None)
            self._todo[name] = job
            if self._busy:
                return
            self._busy = True
        QThreadPool.globalInstance().start(self._work)

    def _work(self) -> None:
        try:
            self._work_off()
        except RuntimeError:   # the window has been closed in the meantime: nobody waits for the answer any more
            pass

    def _work_off(self) -> None:
        while True:
            with self._lock:
                job = self._todo.popitem(last=False)[1] if self._todo else self.read
                last = job == self.read
            try:
                found = job() if job else None
                if last:
                    self._came.emit(found)
            except Failed as exc:
                self.failed.emit(str(exc))
            except Exception:  # noqa: BLE001 - e.g. a program that is not installed
                traceback.print_exc()
                if last:
                    self._came.emit(None)
            if last:
                with self._lock:
                    if not self._todo:
                        self._busy = False
                        return

    def _take(self, found: dict | None) -> None:
        if found is None:
            found = dict(self._data)
        found["ready"] = True
        if found != self._data:
            self._data = found
            self.changed.emit()

    def show(self, **values) -> None:
        """What is shown changes at once, before the system has answered."""
        self._data = {**self._data, **values}
        self.changed.emit()


def output(*cmd: str, timeout: float = 20, check: bool = False, env: dict | None = None, text: str | None = None) -> str:
    """What a program writes; "" if it is not there. ``check``: its complaint becomes ``Failed``."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout, input=text,
                             env=dict(os.environ, LC_ALL="C.UTF-8", **(env or {})))
    except FileNotFoundError:
        if check:
            raise Failed(_("“{name}” is not installed.").format(name=cmd[0])) from None
        return ""
    except subprocess.TimeoutExpired:
        if check:
            raise Failed(_("The system did not answer in time. Please try again.")) from None
        return ""
    if check and res.returncode != 0:
        raise Failed((res.stderr or res.stdout).strip().split("\n")[-1] or _("That did not work."))
    return res.stdout


def quiet(*cmd: str, timeout: float = 20) -> bool:
    """A program that leaves another one running behind (which would keep the ends of ``output`` open)."""
    try:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class System(QObject):
    """Small things every window may ask for."""

    toast = pyqtSignal(str)
    going_on = None      # set by an app that works on without its window: () -> (title, text) or None
    window = None

    @pyqtSlot(result=bool)
    def mayClose(self) -> bool:    # noqa: N802
        """For ``onClosing``: False while something is being installed. The window is hidden then, and a message
        says that the work goes on; ``back`` brings it back at the end."""
        busy = self.going_on() if self.going_on else None
        QApplication.setQuitOnLastWindowClosed(not busy)
        if not busy:
            return True
        self.window.hide()
        if not _session_ends():
            notify(*busy)
        return False

    def back(self, show: bool = True) -> None:
        if self.window is not None and not self.window.isVisible():
            back_again(_Front(self.window), show)

    @pyqtSlot(str)
    @pyqtSlot(str, list)
    def open(self, program: str, args: list | None = None) -> None:
        """Start another app as an app of its own."""
        cmd = [program, *map(str, args or [])]
        try:
            subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        except OSError:
            self.toast.emit(_("“{name}” is not installed.").format(name=program))

    @pyqtSlot(str)
    def copy(self, text: str) -> None:
        QApplication.clipboard().setText(text)
        self.toast.emit(_("Copied"))

    @pyqtSlot(str, result=str)
    def picture(self, path: str) -> str:
        """The address of a picture file for ``Picture``."""
        return "image://picture/" + bytes(QUrl.toPercentEncoding(path.lstrip("/"))).decode()


# ------------------------------------------------------------------ start
class _Front:
    """A QML window for novaos.common.app, which knows the windows of the older apps."""

    def __init__(self, window):
        self._w = window

    def windowState(self):  # noqa: N802
        return self._w.windowStates()

    def setWindowState(self, state) -> None:  # noqa: N802
        self._w.setWindowStates(state)

    def activateWindow(self) -> None:  # noqa: N802
        self._w.requestActivate()

    def __getattr__(self, name):
        return getattr(self._w, name)


class Window:
    """The engine, the window and what must stay alive as long as they do."""

    def __init__(self, app: QApplication, qml: str, parts: dict[str, QObject]):
        self.theme, self.system, self.texts = Theme(app), System(), Texts(app)
        app.installTranslator(self.texts)
        self.engine = QQmlApplicationEngine()
        self.engine.addImportPath(QML)
        self.icons, self.pictures = Icons(), Pictures()
        self.engine.addImageProvider("icon", self.icons)
        self.engine.addImageProvider("picture", self.pictures)
        self.parts = {"Theme": self.theme, "System": self.system, **parts}
        for name, part in self.parts.items():
            self.engine.rootContext().setContextProperty(name, part)
            if isinstance(part, Part):
                part.failed.connect(self.system.toast)
        self.engine.load(QUrl.fromLocalFile(qml))
        roots = self.engine.rootObjects()
        self.root = self.system.window = roots[0] if roots else None
        if self.root is not None and self.root.screen() is not None:
            fit(self.root, self.root.screen().geometry().size(), self.root.screen().availableGeometry().size())


def fit(window, screen: QSize, free: QSize) -> None:
    """On a small screen (or with everything enlarged) a window ends above the taskbar. Under Wayland an app does not
    learn how much of the screen the taskbar takes, so the room for it and for the title bar is always left."""
    wide, high = min(screen.width(), free.width()) - 24, min(screen.height() - 96, free.height() - 40)
    if window.height() > high > 200:
        window.setMinimumHeight(min(window.minimumHeight(), high))
        window.setHeight(high)
    if window.width() > wide > 300:
        window.setMinimumWidth(min(window.minimumWidth(), wide))
        window.setWidth(wide)


def start(app_id: str, title: str, icon: str, qml: str, make_parts, fulfil=None, wish: str = "", ready=None) -> int:
    """Open the window ``qml``. ``make_parts`` builds what QML can use, ``fulfil(window, wish)`` answers a wish of the
    command line, also one of a second start; ``ready(window)`` connects the parts with each other."""
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")   # our own look, not one of the desktop on top
    sys.excepthook = lambda *what: traceback.print_exception(*what)   # one fault must not close the whole window
    app = create_app(app_id, title, icon)
    app.setStyleSheet("")
    if already_open(app_id, wish):
        return 0
    window = Window(app, qml, make_parts())
    if window.root is None:
        return 1
    if ready:
        ready(window)
    answer = (lambda text: fulfil(window, text)) if fulfil else (lambda text: None)
    only_window(app_id, _Front(window.root), answer)
    if wish:
        answer(wish)
    return run(app)
