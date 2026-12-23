"""Application bootstrap shared by all NovaOS apps."""

from __future__ import annotations

import os
import subprocess
import sys

from PyQt6.QtCore import QEvent, QLibraryInfo, QLocale, QLockFile, QStandardPaths, Qt, QThreadPool, QTranslator
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QPainter
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QWidget

from novaos import __version__
from novaos.common import style

ICON_DIRS = (
    "/usr/share/icons/hicolor/scalable/apps",
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "icons", "hicolor", "scalable", "apps"),
)


def nova_icon(name: str) -> QIcon:
    """Theme icon with a fallback to the NovaOS SVG shipped with the apps."""
    icon = QIcon.fromTheme(name)
    if not icon.isNull():
        return icon
    for base in ICON_DIRS:
        path = os.path.abspath(os.path.join(base, name + ".svg"))
        if os.path.exists(path):
            return QIcon(path)
    return QIcon()


def themed_icon(*names: str) -> QIcon:
    """First available freedesktop/Breeze icon out of ``names``."""
    for name in names:
        icon = QIcon.fromTheme(name)
        if not icon.isNull():
            return icon
    return QIcon()


def white_icon(*names: str) -> QIcon:
    """The same symbol in white, for buttons with a colour gradient (NovaPrimary)."""
    source, icon = themed_icon(*names), QIcon()
    if source.isNull():
        return icon
    for size in (16, 22, 32, 44, 64):
        pixmap = source.pixmap(size, size)
        painter = QPainter(pixmap)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(pixmap.rect(), QColor("white"))
        painter.end()
        icon.addPixmap(pixmap)
    return icon


def create_app(app_id: str, display_name: str, icon_name: str) -> QApplication:
    """Create the QApplication with NovaOS metadata.

    ``app_id`` must match the .desktop file name (without suffix) so that
    Plasma's task manager can associate windows with their launcher.
    """
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(app_id.split(".")[-1])
    app.setApplicationDisplayName(display_name)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("NovaOS")
    app.setOrganizationDomain("novaos.org")
    app.setDesktopFileName(app_id)
    app.setWindowIcon(nova_icon(icon_name))

    # Qt's own strings (standard buttons, file dialogs, ...)
    translator = QTranslator(app)
    path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(QLocale.system(), "qtbase", "_", path):
        app.installTranslator(translator)

    style.apply(app)
    return app


def run(app: QApplication) -> int:
    """The event loop, and then a clean end.

    Python takes a program apart in any order: the application before its windows, while threads still
    report to objects that are gone. Some apps crashed that way after their window was closed. Here the
    settings are written and the threads finish what they are writing, then the process just ends."""
    code = app.exec()
    for server in app.findChildren(QLocalServer):
        server.close()                # started again from now on: a new window
    app.sendPostedEvents(None, QEvent.Type.UpdateRequest.value)   # QSettings write changes with this event
    pool = QThreadPool.globalInstance()
    pool.clear()
    pool.waitForDone(5000)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (AttributeError, OSError, ValueError):
            pass
    os._exit(code)


def notify(title: str, text: str, icon: str = "") -> None:
    """A message of the desktop, with the name of the app."""
    try:
        subprocess.Popen(["notify-send", "-a", QApplication.applicationDisplayName(),
                          "-i", icon or QApplication.windowIcon().name() or "novaos", title, text])
    except OSError:
        pass


def _session_ends() -> bool:
    """The desktop is being closed: log out, restart or switch off."""
    from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage

    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        return False
    ask = QDBusMessage.createMethodCall("org.kde.ksmserver", "/KSMServer", "org.kde.KSMServerInterface", "isShuttingDown")
    ask.setAutoStartService(False)
    answer = bus.call(ask, QDBus.CallMode.Block, 2000)
    return answer.type() == QDBusMessage.MessageType.ReplyMessage and answer.arguments() == [True]


def goes_on(window: QWidget, event, busy: bool, title: str, text: str) -> bool:
    """For ``closeEvent``. While something is being installed (``busy``) closing only hides the window: the
    work goes on, and a message (``title``, ``text``) says so. ``back_again`` when it is done."""
    QApplication.setQuitOnLastWindowClosed(not busy)
    if busy:
        event.ignore()
        window.hide()
        if not _session_ends():   # otherwise NovaOS itself says that it waits (plasma-workspace/shutdown)
            notify(title, text)
    return busy


def back_again(window: QWidget, show: bool = True) -> None:
    """The work is done. If the window was closed in the meantime, it comes back with the result, or
    the program ends (``show=False``, or when the desktop is being closed)."""
    if window.isVisible():
        return
    QApplication.setQuitOnLastWindowClosed(True)
    if show and not _session_ends():
        to_front(window)
    else:
        QApplication.quit()


def _meeting_point(app_id: str) -> str:
    """A socket in the user's own runtime folder; "" where there is none."""
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
    return os.path.join(folder, app_id) if folder and os.path.isdir(folder) else ""


ANSWER_MS = 15000   # a slow PC needs seconds to open a window or to draw one
_waiting: dict[str, QLocalServer] = {}


def already_open(app_id: str, wish: str = "") -> bool:
    """For apps with one window: if there is one, or if it is just being opened, it comes to the front
    instead of a second one, and gets the ``wish`` (e.g. the page to show). Otherwise this program is
    the one from now on (see ``only_window``)."""
    path = _meeting_point(app_id)
    if not path:
        return False
    lock = QLockFile(path + ".lock")   # two starts at the same moment, e.g. a double click
    lock.tryLock(5000)
    socket = QLocalSocket()
    socket.connectToServer(path)
    if socket.waitForConnected(500):
        lock.unlock()
        socket.write((wish + "\n").encode())
        # no answer for so long: that window hangs and must not keep the app from starting
        if socket.waitForReadyRead(ANSWER_MS):
            return True
    QLocalServer.removeServer(path)    # left over after a crash
    server = QLocalServer(QGuiApplication.instance())
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if server.listen(path):
        _waiting[app_id] = server
    lock.unlock()
    return False


def to_front(window: QWidget) -> None:
    if QGuiApplication.platformName().startswith("wayland"):
        window.hide()   # Wayland does not let a window raise itself, but a new one is in front
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()


def only_window(app_id: str, window: QWidget, fulfil=lambda wish: None) -> None:
    """``window`` is the one that comes to the front when the app is started again. ``fulfil`` gets the
    wish of that start."""
    server = _waiting.pop(app_id, None)
    if server is None:
        return

    def answer() -> None:
        while (socket := server.nextPendingConnection()) is not None:
            to_front(window)
            socket.waitForReadyRead(500)
            wish = bytes(socket.readAll()).decode(errors="replace").strip()
            socket.disconnected.connect(socket.deleteLater)
            socket.write(b"1")
            socket.disconnectFromServer()
            if wish:
                fulfil(wish)

    server.newConnection.connect(answer)
    answer()   # started again while this window was being built
