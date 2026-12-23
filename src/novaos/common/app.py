"""Application bootstrap shared by all NovaOS apps."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QLibraryInfo, QLocale, QLockFile, QStandardPaths, Qt, QTranslator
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


def _meeting_point(app_id: str) -> str:
    """A socket in the user's own runtime folder; "" where there is none."""
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
    return os.path.join(folder, app_id) if folder and os.path.isdir(folder) else ""


ANSWER_MS = 15000   # a slow PC needs seconds to open a window or to draw one
_waiting: dict[str, QLocalServer] = {}


def already_open(app_id: str) -> bool:
    """For apps with one window: if there is one, or if it is just being opened, it comes to the front
    instead of a second one. Otherwise this program is the one from now on (see ``only_window``)."""
    path = _meeting_point(app_id)
    if not path:
        return False
    lock = QLockFile(path + ".lock")   # two starts at the same moment, e.g. a double click
    lock.tryLock(5000)
    socket = QLocalSocket()
    socket.connectToServer(path)
    if socket.waitForConnected(500):
        lock.unlock()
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


def only_window(app_id: str, window: QWidget) -> None:
    """``window`` is the one that comes to the front when the app is started again."""
    server = _waiting.pop(app_id, None)
    if server is None:
        return

    def answer() -> None:
        while (socket := server.nextPendingConnection()) is not None:
            to_front(window)
            socket.disconnected.connect(socket.deleteLater)
            socket.write(b"1")
            socket.disconnectFromServer()

    server.newConnection.connect(answer)
    answer()   # started again while this window was being built
