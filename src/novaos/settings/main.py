"""Nova Settings – everything that can be set, in one window (NovaOS 4).

``nova-settings --page display`` opens a certain page."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSlot

from novaos.common.i18n import _
from novaos.kit import start
from novaos.settings import model

QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Main.qml")


class Guide(QObject):
    """The pages and the search."""

    @pyqtProperty("QVariantList", constant=True)
    def pages(self) -> list:
        return model.pages()

    @pyqtSlot(str, result="QVariantList")
    def search(self, text: str) -> list:
        return model.search(text)


def parts() -> dict[str, QObject]:
    from novaos.settings import apps, bluetooth, device, display, look, neo, network, person, power, sound
    from novaos.updater.system import Updates

    return {"Guide": Guide(), "Sound": sound.Sound(), "Display": display.Display(), "Power": power.Power(), "Network": network.Network(),
            "Bluetooth": bluetooth.Bluetooth(), "Look": look.Look(), "Apps": apps.Apps(), "Account": person.Account(),
            "Region": person.Region(), "Device": device.Device(), "Storage": device.Storage(), "Privacy": device.Privacy(),
            "Pointer": device.Pointer(), "Access": device.Access(), "Messages": device.Messages(), "Neo": neo.Neo(), "Updates": Updates()}


def page(args: list[str]) -> str:
    """The page of the command line; "" = the first one."""
    for a, b in zip(args, args[1:] + [""]):
        wish = b if a == "--page" else a.removeprefix("--page=") if a.startswith("--page=") else ""
        if wish in model.IDS:
            return wish
    return ""


def main() -> int:
    return start("org.novaos.Settings", _("Settings"), "org.novaos.Settings", QML, parts,
                 lambda window, wish: window.root.open(wish), page(sys.argv[1:]))


if __name__ == "__main__":
    sys.exit(main())
