"""About NovaOS – version and system information."""

from __future__ import annotations

import html
import subprocess
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from novaos import __version__
from novaos.common.app import create_app, nova_icon, run, themed_icon
from novaos.common import i18n
from novaos.common.i18n import _
from novaos.common.widgets import human_size
from novaos.common import sysinfo


def seconds(value: float) -> str:
    text = f"{value:.1f}"
    return text.replace(".", ",") if i18n.LANG == "de" else text


def boot_text(parts: dict[str, float]) -> str:
    """"22,6 s – login screen after 18,0 s" (NovaOS 3: so the start can be compared before and after)."""
    if "total" not in parts:
        return _("still starting – look again in a moment")
    if "graphical" in parts:
        login = sum(parts.get(k, 0.0) for k in ("firmware", "loader", "kernel", "initrd")) + parts["graphical"]
        return _("{total} s – login screen after {login} s").format(total=seconds(parts["total"]), login=seconds(login))
    return _("{total} s").format(total=seconds(parts["total"]))


class AboutWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(_("About NovaOS"))
        self.resize(720, 640)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 24)
        lay.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(nova_icon("novaos").pixmap(120, 120))
        lay.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        info = sysinfo.summary()
        title = QLabel(info["os"])
        title.setObjectName("NovaTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)
        sub = QLabel(_("Based on {base} · KDE Plasma · Linux").format(base=info["base"]))
        sub.setObjectName("NovaMuted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(sub)

        panel = QFrame()
        panel.setObjectName("NovaPanel")
        grid = QGridLayout(panel)
        grid.setContentsMargins(18, 14, 18, 14)
        grid.setHorizontalSpacing(24)
        rows = [
            (_("Operating system"), info["os"]),
            (_("Debian base"), info["base"]),
            (_("Kernel"), info["kernel"]),
            (_("Desktop"), info["desktop"] + (f" ({info['session']})" if info["session"] != "–" else "")),
            (_("Processor"), info["cpu"]),
            (_("Memory"), _("{total} ({used} in use)").format(total=info["memory"], used=human_size(sysinfo.memory_used()))),
            (_("Last start"), boot_text(sysinfo.boot_time())),
            (_("Graphics"), info["gpu"]),
            (_("System drive (free / total)"), info["disk"]),
            (_("Computer name"), info["hostname"]),
            (_("Nova apps"), __version__),
        ]
        self.report = "\n".join(f"{k}: {v}" for k, v in rows)
        for i, (k, v) in enumerate(rows):
            kl = QLabel(k)
            kl.setObjectName("NovaMuted")
            vl = QLabel(v)
            vl.setWordWrap(True)
            vl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(kl, i, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(vl, i, 1)
        lay.addWidget(panel)

        row = QHBoxLayout()
        copy = QPushButton(themed_icon("edit-copy"), _("Copy system report"))
        copy.clicked.connect(self.copy_report)
        upd = QPushButton(nova_icon("nova-updates"), _("Check for updates"))
        upd.clicked.connect(lambda: subprocess.Popen(["nova-updates"], start_new_session=True))
        details = QPushButton(themed_icon("hwinfo", "computer"), _("More details"))
        details.clicked.connect(lambda: subprocess.Popen(["kinfocenter"], start_new_session=True))
        start = QPushButton(themed_icon("speedometer", "chronometer", "clock"), _("Start details"))
        start.clicked.connect(self.show_start)
        for b in (copy, upd, start, details):
            row.addWidget(b)
        lay.addLayout(row)
        legal = QLabel(_("NovaOS is free software. It consists of Debian, KDE and many other open source projects, "
                         "each under its own licence (see /usr/share/doc/*/copyright). The NovaOS components are "
                         "licensed under the GPL-3.0-or-later. No telemetry."))
        legal.setWordWrap(True)
        legal.setObjectName("NovaMuted")
        lay.addWidget(legal)
        self.status = QLabel()
        self.status.setObjectName("NovaMuted")
        lay.addWidget(self.status)

    def show_start(self) -> None:
        """What took longest at the last start (helps to make the start faster)."""
        rows = sysinfo.boot_blame()
        text = "\n".join(f"{seconds(s):>7} s   {unit}" for s, unit in rows) or _("still starting – look again in a moment")
        box = QMessageBox(self)
        box.setWindowTitle(_("Start details"))
        box.setText("<b>" + _("Last start") + ": " + boot_text(sysinfo.boot_time()) + "</b><br>"
                    + _("These services took the longest (several run at the same time):"))
        box.setInformativeText(f"<pre>{html.escape(text)}</pre>")
        copy = box.addButton(_("Copy"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is copy:
            QGuiApplication.clipboard().setText(self.report + "\n\n" + text)

    def copy_report(self) -> None:
        QGuiApplication.clipboard().setText(self.report)
        self.status.setText(_("System report copied to the clipboard."))


def main() -> int:
    app = create_app("org.novaos.About", _("About NovaOS"), "nova-about")
    w = AboutWindow()
    w.show()
    return run(app)


if __name__ == "__main__":
    sys.exit(main())
