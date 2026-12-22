"""Nova Calendar reminders in the background - without the user interface (NovaOS 3).

Started by the user unit nova-calendar-reminders.path as soon as there is a calendar
(~/.local/share/nova-calendar/calendar.ics); without appointments nothing runs at all.
Checks once a minute and shows a notification when a reminder is due.
"""

from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
import time

from novaos.calendar.store import CalendarStore
from novaos.common.i18n import _

WINDOW = dt.timedelta(seconds=75)


def notification(event) -> tuple[str, str]:
    return event.title, f"{event.start:%H:%M}" + (f" · {event.location}" if event.location else "")


def run(store: CalendarStore, notify, now=dt.datetime.now, pause=time.sleep, rounds: int | None = None) -> None:
    """rounds: only for tests (None = forever)."""
    last_mtime = None
    notified: set[tuple[str, str]] = set()
    while rounds is None or rounds > 0:
        try:
            mtime = os.path.getmtime(store.path) if os.path.exists(store.path) else 0
            if mtime != last_mtime:
                store.load()
                last_mtime = mtime
            for e in store.due_reminders(now(), WINDOW):
                key = (e.uid, str(e.start))
                if key not in notified:
                    notified.add(key)
                    notify(*notification(e))
        except Exception as exc:  # noqa: BLE001 - a damaged calendar must not stop the reminders
            print("nova-calendar reminders:", exc, file=sys.stderr)
        if rounds is not None:
            rounds -= 1
        pause(60)


def main() -> int:
    def notify(title: str, body: str) -> None:
        subprocess.run(["notify-send", "-a", _("Nova Calendar"), "-i", "nova-calendar", title, body], check=False)

    run(CalendarStore(), notify)
    return 0


if __name__ == "__main__":
    sys.exit(main())
