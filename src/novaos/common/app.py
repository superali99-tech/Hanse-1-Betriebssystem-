"""Application bootstrap shared by all NovaOS apps."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QLibraryInfo, QLocale, QStandardPaths, Qt, QTranslator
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


def already_open(app_id: str) -> bool:
    """For apps with one window: if there is one, it comes to the front instead of a second one."""
    path = _meeting_point(app_id)
    if not path or not os.path.exists(path):
        return False
    socket = QLocalSocket()
    socket.connectToServer(path)
    # only trust an answer: a window that hangs does not keep the app from starting
    return socket.waitForConnected(500) and socket.waitForReadyRead(2000)


def to_front(window: QWidget) -> None:
    if QGuiApplication.platformName().startswith("wayland"):
        window.hide()   # Wayland does not let a window raise itself, but a new one is in front
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()


def only_window(app_id: str, window: QWidget) -> None:
    """``window`` is the one that ``already_open`` finds from now on."""
    path = _meeting_point(app_id)
    if not path:
        return
    QLocalServer.removeServer(path)   # left over after a crash
    server = QLocalServer(window)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

    def answer() -> None:
        socket = server.nextPendingConnection()
        if socket is not None:
            to_front(window)
            socket.disconnected.connect(socket.deleteLater)
            socket.write(b"1")
            socket.disconnectFromServer()

    server.newConnection.connect(answer)
    server.listen(path)
