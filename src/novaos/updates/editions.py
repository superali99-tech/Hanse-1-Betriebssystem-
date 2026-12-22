"""The next NovaOS generation ("NovaOS 3 holen").

A generation is the package novaos-<number>. As soon as the update channel has a newer one than
this computer, Nova Updates offers it with a big card. Everything on the card comes from the
package itself (field Nova-Card / Nova-Card-En: the first line is the tagline, every other line
one point), so a new generation needs no update of this app first.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from novaos.common.i18n import _
from novaos.common.sysinfo import edition
from novaos.store.system_apps import parse_fields, policy

PICTURE = "/usr/share/novaos/artwork/edition-{n}.jpg"


@dataclass
class Edition:
    number: int
    tagline: str = ""
    points: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return f"NovaOS {self.number}"


def _apt_cache(*args: str) -> str:
    try:
        return subprocess.run(["apt-cache", *args], capture_output=True, text=True, timeout=30,
                              env=dict(os.environ, LC_ALL="C.UTF-8")).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def german() -> bool:
    lang = next((os.environ[k] for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(k)), "")
    return lang.startswith("de")


def describe(number: int, stanza: str, in_german: bool) -> Edition:
    """The card from the package fields (output of apt-cache show)."""
    fields = parse_fields(stanza)
    text = fields.get("Nova-Card" if in_german else "Nova-Card-En") or fields.get("Nova-Card", "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return Edition(number, lines[0] if lines else "", lines[1:])


def available() -> Edition | None:
    """The newest generation in the channel, if this computer does not have it yet."""
    here = edition()
    numbers = {int(m) for m in re.findall(r"^novaos-(\d{1,2})$", _apt_cache("pkgnames", "novaos-"), re.M)}
    for n in sorted((n for n in numbers if n > here), reverse=True):
        installed, candidate = policy(f"novaos-{n}")
        if candidate and not installed:
            return describe(n, _apt_cache("show", "--no-all-versions", f"novaos-{n}"), german())
    return None


class EditionCard(QFrame):
    """The card in Nova Updates: picture of the generation, what is new, one button."""

    RADIUS = 26

    def __init__(self, new: Edition, on_get, parent=None):
        super().__init__(parent)
        self.new = new
        self.picture = QPixmap(PICTURE.format(n=new.number))
        self.setObjectName("EditionCard")
        self.setStyleSheet("QFrame#EditionCard { background: transparent; border: none; }"
                           "QFrame#EditionCard QLabel { color: white; background: transparent; }")
        row = QHBoxLayout(self)
        row.setContentsMargins(32, 28, 32, 28)
        row.setSpacing(24)

        text = QVBoxLayout()
        text.setSpacing(4)
        tag = QLabel(_("NEW"))
        tag.setStyleSheet("font-size: 9pt; font-weight: 800; letter-spacing: 3px; color: #A5F3FC;")
        title = QLabel(f"NovaOS <span style='color:#C4B5FD'>{new.number}</span>")
        title.setStyleSheet("font-size: 38pt; font-weight: 900;")
        text.addWidget(tag)
        text.addWidget(title)
        if new.tagline:
            sub = QLabel(new.tagline)
            sub.setWordWrap(True)
            sub.setStyleSheet("font-size: 13pt; font-weight: 600;")
            text.addWidget(sub)
            text.addSpacing(8)
        points = QGridLayout()
        points.setHorizontalSpacing(10)
        points.setVerticalSpacing(6)
        points.setColumnStretch(1, 1)
        for i, point in enumerate(new.points):
            star, line = QLabel("✦"), QLabel(point)
            line.setWordWrap(True)
            star.setStyleSheet("font-size: 11pt; color: #C4B5FD;")
            line.setStyleSheet("font-size: 11pt; color: rgba(255,255,255,0.92);")
            points.addWidget(star, i, 0, Qt.AlignmentFlag.AlignTop)
            points.addWidget(line, i, 1)
        text.addLayout(points)
        text.addStretch(1)
        row.addLayout(text, 3)

        right = QVBoxLayout()
        right.addStretch(1)
        self.button = QPushButton()
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.setStyleSheet("QPushButton { background: white; color: #4C1D95; border: none; border-radius: 22px;"
                                  " padding: 13px 28px; font-weight: 800; font-size: 12pt; }"
                                  "QPushButton:hover { background: #EDE9FE; } QPushButton:disabled { color: #8B8B9E; }")
        self.button.clicked.connect(on_get)
        right.addWidget(self.button)
        note = QLabel(_("Free · your files and apps stay"))
        note.setStyleSheet("font-size: 9pt; color: rgba(255,255,255,0.85);")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setWordWrap(True)
        right.addWidget(note)
        row.addLayout(right, 2)
        self.set_busy(False)

    def set_busy(self, on: bool) -> None:
        self.button.setEnabled(not on)
        self.button.setText(_("Downloading…") if on else _("Get {name}").format(name=self.new.name))

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
        p.setClipPath(shape)
        base = QLinearGradient(0, 0, self.width(), self.height())
        base.setColorAt(0.0, QColor("#0F0C29"))
        base.setColorAt(0.5, QColor("#3B1A7A"))
        base.setColorAt(1.0, QColor("#0E5A8A"))
        p.fillRect(self.rect(), base)
        if not self.picture.isNull():
            pix = self.picture.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                      Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(self.width() - pix.width(), (self.height() - pix.height()) // 2, pix)   # the star is on the right
        shade = QLinearGradient(0, 0, self.width(), 0)   # calm behind the text
        shade.setColorAt(0.0, QColor(10, 8, 34, 235))
        shade.setColorAt(0.45, QColor(10, 8, 34, 160))
        shade.setColorAt(0.68, QColor(10, 8, 34, 0))
        p.fillRect(self.rect(), shade)
