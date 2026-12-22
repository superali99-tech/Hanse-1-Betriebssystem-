"""NovaOS 3, step 1: less at login - Nova Welcome starts only when it has something to show, the
calendar reminders run without the user interface and only with a calendar."""

import datetime as dt
import os
import re
import subprocess

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
WRAPPER = os.path.join(ROOT, "src", "data", "libexec", "nova-welcome-autostart")


def starts(tmp_path, conf: str | None, edition: str | None, live: bool = False) -> bool:
    home = tmp_path / "home"
    cfg = home / ".config" / "NovaOS"
    cfg.mkdir(parents=True)
    if conf is not None:
        (cfg / "nova-welcome.conf").write_text("[General]\n" + conf)
    (tmp_path / "cmdline").write_text("BOOT_IMAGE=/vmlinuz root=UUID=x quiet splash" + (" boot=live" if live else ""))
    if edition is not None:   # NovaOS 3 has a file of its own next to the one of NovaOS 2
        (tmp_path / "edition").write_text("2\n" if edition == "3\n" else edition)
        if edition == "3\n":
            (tmp_path / "edition-3").write_text(edition)
    started = tmp_path / "started"
    fake = tmp_path / "nova-welcome"
    fake.write_text(f"#!/bin/sh\necho \"$@\" > {started}\n")
    fake.chmod(0o755)
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "NOVA_WELCOME": str(fake),
           "NOVA_EDITION_FILE": str(tmp_path / "edition"), "NOVA_CMDLINE": str(tmp_path / "cmdline"),
           "NOVA_LIVE_DIR": str(tmp_path / "no-live")}
    subprocess.run(["/bin/sh", WRAPPER], env=env, check=True, timeout=20)
    return started.exists() and started.read_text().strip() == "--autostart"


@pytest.mark.parametrize("conf,edition,live,expected", [
    (None, None, False, True),                                    # first login: the assistant
    ("done=true\nseen_edition=1\n", None, False, False),          # NovaOS 1, assistant done: nothing
    ("done=true\nnova2_tour=2\n", "2\n", False, False),           # NovaOS 2: nothing
    ("done=true\nnova2_tour=2\n", "3\n", False, True),            # after "NovaOS 3 holen": the card
    ("done=true\ntour_edition=3\n", "3\n", False, False),         # seen: nothing
    ("done=false\ntour_edition=3\n", "3\n", False, True),         # "Show this assistant at the next login"
    ("done=true\ntour_edition=3\n", "3\n", True, True),           # live system: always
    ("done=true\ntour_edition=x\n", "broken", False, False),      # damaged values: like NovaOS 1
])
def test_welcome_only_when_needed(tmp_path, conf, edition, live, expected):
    assert starts(tmp_path, conf, edition, live) is expected


def test_tour_edition_matches_the_app():
    with open(WRAPPER, encoding="utf-8") as fh:
        shell = int(re.search(r"^TOUR_EDITION=(\d+)", fh.read(), re.M).group(1))
    with open(os.path.join(ROOT, "src", "novaos", "welcome", "main.py"), encoding="utf-8") as fh:
        app = int(re.search(r"^TOUR_EDITION = (\d+)", fh.read(), re.M).group(1))
    assert shell == app


def test_autostart_uses_the_wrapper():
    with open(os.path.join(ROOT, "src", "data", "autostart", "org.novaos.Welcome.desktop"), encoding="utf-8") as fh:
        assert "Exec=/usr/libexec/novaos/nova-welcome-autostart" in fh.read()


def test_reminders_without_qt(tmp_path):
    """The background module must not load the user interface (memory!)."""
    code = ("import sys; import novaos.calendar.reminders; "
            "sys.exit(1 if any(m.startswith('PyQt6') for m in sys.modules) else 0)")
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), XDG_DATA_HOME=str(tmp_path))
    assert subprocess.run(["python3", "-c", code], env=env, timeout=60).returncode == 0


def test_reminders_notify_once(tmp_path):
    from novaos.calendar import reminders
    from novaos.calendar.store import CalendarStore, CalEvent

    store = CalendarStore(str(tmp_path / "calendar.ics"))
    now = dt.datetime(2026, 12, 22, 14, 45, 30)
    start = dt.datetime(2026, 12, 22, 15, 0)
    store.add(CalEvent("Zahnarzt", start, start + dt.timedelta(hours=1), location="Praxis", reminder_minutes=15))
    store.save()
    sent: list[tuple[str, str]] = []
    reminders.run(store, lambda t, b: sent.append((t, b)), now=lambda: now, pause=lambda s: None, rounds=3)
    assert sent == [("Zahnarzt", "15:00 · Praxis")]      # once, although it was due in three rounds


def test_reminder_units():
    d = os.path.join(ROOT, "src", "data", "systemd")
    with open(os.path.join(d, "nova-calendar-reminders.path"), encoding="utf-8") as fh:
        path = fh.read()
    with open(os.path.join(d, "nova-calendar-reminders.service"), encoding="utf-8") as fh:
        service = fh.read()
    assert "PathExists=%h/.local/share/nova-calendar/calendar.ics" in path and "WantedBy=graphical-session.target" in path
    assert "[Install]" not in service and "/usr/libexec/novaos/nova-calendar-reminders" in service
