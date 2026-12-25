"""NovaOS Update – the window (NovaOS 4). ``nova-updates --page apps|history`` opens a certain page, ``--apps`` updates
the apps without a window."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSlot

from novaos.common.app import notify
from novaos.common.i18n import _, amount
from novaos.kit import Part, start

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Main.qml")
PAGES = ("system", "apps", "history")


class History(Part):
    def empty(self) -> dict:
        return {"ready": False, "entries": []}

    def read(self) -> dict:
        from novaos.updater.history import timeline

        return {"entries": timeline()}


class Pictures(QObject):
    """Pictures of NovaOS for the window."""

    @pyqtProperty(str, constant=True)
    def sky(self) -> str:
        for path in ("/usr/share/wallpapers/NovaQuasar/contents/images_dark/3840x2160.jpg", "/usr/share/novaos/artwork/edition-4.jpg"):
            if os.path.exists(path):
                return path
        return ""

    @pyqtSlot(str, result=bool)
    def there(self, path: str) -> bool:
        return os.path.exists(path)


def parts() -> dict[str, QObject]:
    from novaos.updater import apps, system

    return {"Updates": system.Updates(), "AppUpdates": apps.AppUpdates(), "Log": History(), "Art": Pictures()}


def page(args: list[str]) -> str:
    for a, b in zip(args, args[1:] + [""]):
        wish = b if a == "--page" else a.removeprefix("--page=") if a.startswith("--page=") else ""
        if wish in PAGES:
            return wish
    return ""


def connect(window) -> None:
    """What happens at the end of a job, also when the window was closed in the meantime."""
    system, apps = window.parts["Updates"], window.parts["AppUpdates"]

    def going_on():
        if system.installing or apps.busy:
            return _("The installation goes on"), _("Just carry on with what you are doing. The window comes back as soon as everything is ready.")
        return None

    def system_done(kind: str, ok: bool) -> None:
        hidden = not window.root.isVisible()
        if hidden and ok and kind == "load":
            notify(_("The update is ready"), _("It is installed at the next restart. You decide when."), "nova-updates")
        elif hidden and ok and kind == "install":
            notify(_("Updates installed"), _("Your system is up to date."), "nova-updates")
        if kind in ("load", "install", "edition", "leave"):
            window.system.back(show=not ok or kind != "install")
        window.parts["Log"].refresh()

    def apps_done(good: int, bad: int) -> None:
        if not window.root.isVisible() and not bad:
            notify(_("Apps updated"), amount(good, "1 app is up to date again.", "{n} apps are up to date again."), "nova-updates")
        window.system.back(show=bool(bad))
        window.parts["Log"].refresh()

    window.system.going_on = going_on
    system.finished.connect(system_done)
    apps.finished.connect(apps_done)


def apps_by_themselves() -> int:
    """``nova-updates --apps``: once a day, started by nova-app-updates.timer."""
    from novaos.updater.apps import background
    from novaos.updates.main import _notify

    names = background()
    if names:
        shown = ", ".join(names[:4]) + (" …" if len(names) > 4 else "")
        _notify(amount(len(names), "1 app was updated", "{n} apps were updated"), shown)
    return 0


def main() -> int:
    if "--apps" in sys.argv:
        return apps_by_themselves()
    return start("org.novaos.Updates", _("Updates"), "nova-updates", QML, parts, lambda window, wish: window.root.open(wish),
                 page(sys.argv[1:]), connect)


if __name__ == "__main__":
    sys.exit(main())
