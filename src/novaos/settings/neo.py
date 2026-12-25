"""Neo AI in the settings: which model answers, which ones are on this PC and how much room they take."""

from __future__ import annotations

import os

from PyQt6.QtCore import QSettings, pyqtSlot

from novaos.kit import Part


class Neo(Part):
    def empty(self) -> dict:
        return {"ready": False, "there": True, "models": [], "chosen": "", "room": ""}

    def read(self) -> dict:
        from novaos.neo.engine import PROGRAM
        from novaos.neo.models import MODELS, size, there

        own = [m for m in MODELS if there(m)]
        keep = QSettings("NovaOS", "Neo")
        keep.sync()
        wish = str(keep.value("model", ""))
        return {"there": os.path.exists(PROGRAM), "room": size(sum(m.size for m in own)) if own else "",
                "models": [{"id": m.id, "name": m.name, "text": m.behind + " · " + size(m.size)} for m in own],
                "chosen": wish if any(m.id == wish for m in own) else own[0].id if own else ""}

    @pyqtSlot(str)
    def choose(self, ident: str) -> None:
        """The next conversation uses this model."""
        self.show(chosen=ident)
        keep = QSettings("NovaOS", "Neo")
        keep.setValue("model", ident)
        keep.sync()
