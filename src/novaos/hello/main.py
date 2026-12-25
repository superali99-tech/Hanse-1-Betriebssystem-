"""Welcome to NovaOS 4: comes once after the upgrade and once for every new account (started by ``nova-welcome``)."""

from __future__ import annotations

import os
import pwd
import shutil
import sys

from PyQt6.QtCore import QObject, QSettings, pyqtSlot

from novaos.common.i18n import _
from novaos.common.sysinfo import edition
from novaos.kit import Part, start

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Main.qml")


def settings() -> QSettings:
    return QSettings("NovaOS", "nova-welcome")


def person() -> str:
    """The first name, or the name of the account."""
    who = pwd.getpwuid(os.getuid())
    return (who.pw_gecos.split(",")[0].split() or [who.pw_name])[0]


class Hello(Part):
    def empty(self) -> dict:
        return {"ready": False, "name": person(), "model": False, "neo": True, "game": False}

    def read(self) -> dict:
        from novaos.neo.engine import PROGRAM
        from novaos.neo.models import MODELS, there

        return {"name": person(), "model": any(there(m) for m in MODELS), "neo": os.path.exists(PROGRAM), "game": bool(shutil.which("nova-perseid"))}

    @pyqtSlot()
    def done(self) -> None:
        """Seen: it does not come again by itself."""
        keep = settings()
        keep.setValue("done", True)
        keep.setValue("seen_edition", edition())
        keep.setValue("tour_edition", max(4, edition()))
        keep.sync()


def parts() -> dict[str, QObject]:
    from novaos.settings import look

    return {"Hello": Hello(), "Look": look.Look()}


def main() -> int:
    return start("org.novaos.Welcome", _("Welcome to NovaOS {n}").format(n=4), "nova-welcome", QML, parts)


if __name__ == "__main__":
    sys.exit(main())
