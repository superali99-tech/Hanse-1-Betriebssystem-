"""Neo AI – the AI of NovaOS 4. ``nova-neo --ask TEXT`` asks at once, ``--models`` shows the models."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QObject

from novaos.common.i18n import _
from novaos.kit import start

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Main.qml")


def parts() -> dict[str, QObject]:
    from novaos.neo.models import Models
    from novaos.neo.talk import Talk

    known = Models()
    return {"Models": known, "Talk": Talk(known)}


def wish(args: list[str]) -> str:
    """"ask:TEXT", "models" or "" - one line, as a second start hands it on."""
    if args[:1] == ["--ask"]:
        text = " ".join(" ".join(args[1:]).split())
        return "ask:" + text if text else ""
    return "models" if args[:1] == ["--models"] else ""


def fulfil(window, text: str) -> None:
    kind, _sep, more = text.partition(":")
    if kind == "ask" and more:
        window.parts["Talk"].fresh()
        window.root.showTalk()
        window.parts["Talk"].ask(more)
    elif kind == "models":
        window.root.showModels()


def connect(window) -> None:
    from PyQt6.QtWidgets import QApplication

    known, talk = window.parts["Models"], window.parts["Talk"]
    talk.failed.connect(window.system.toast)
    window.system.going_on = lambda: (_("Neo is loading a model"), _("It goes on without the window.")) if known.busy else None
    known.moved.connect(lambda: None if known.busy else window.system.back(False))
    QApplication.instance().aboutToQuit.connect(talk.close)


def main() -> int:
    return start("org.novaos.Neo", "Neo AI", "nova-neo", QML, parts, fulfil, wish(sys.argv[1:]), connect)


if __name__ == "__main__":
    sys.exit(main())
