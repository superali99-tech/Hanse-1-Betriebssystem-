"""Read-only APT queries for Nova Updates (no root needed)."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass

from novaos.common.i18n import _

HELPER = "/usr/libexec/novaos/nova-apt-helper"
PKEXEC = "/usr/bin/pkexec"
PERIODIC = "/etc/apt/apt.conf.d/20novaos-periodic"
REBOOT_FLAG = "/run/reboot-required"

LINE_RE = re.compile(r"^(?P<name>[^/\s]+)/(?P<suites>\S+)\s+(?P<new>\S+)\s+(?P<arch>\S+)\s+\[upgradable from: (?P<old>[^\]]+)\]")


@dataclass
class PackageUpdate:
    name: str
    old: str
    new: str
    suites: str
    arch: str

    @property
    def security(self) -> bool:
        return "-security" in self.suites


def parse_upgradable(text: str) -> list[PackageUpdate]:
    out = []
    for line in text.splitlines():
        m = LINE_RE.match(line.strip())
        if m:
            out.append(PackageUpdate(m["name"], m["old"], m["new"], m["suites"], m["arch"]))
    out.sort(key=lambda p: (not p.security, p.name))
    return out


def list_upgradable() -> list[PackageUpdate]:
    env = dict(os.environ, LC_ALL="C.UTF-8")
    res = subprocess.run(["apt", "list", "--upgradable"], capture_output=True, text=True, env=env, timeout=120)
    return parse_upgradable(res.stdout)


def lists_age_seconds(path: str = "/var/lib/apt/lists") -> float | None:
    """Time since apt last searched for updates.

    The lists carry the date of the file on the server; the folder for downloads that are
    under way ("partial") changes with every search."""
    import time

    try:
        lists = [f for f in os.listdir(path) if f.endswith(("Release", "Packages"))]
        if not lists:
            return None
        return time.time() - max(os.path.getmtime(os.path.join(path, f)) for f in ("partial", *lists)
                                 if os.path.exists(os.path.join(path, f)))
    except OSError:
        return None


def auto_updates_enabled() -> bool:
    try:
        with open(PERIODIC, encoding="utf-8") as fh:
            return 'Unattended-Upgrade "1"' in fh.read()
    except OSError:
        return False


def reboot_required() -> bool:
    return os.path.exists(REBOOT_FLAG)


def progress_text(text: str) -> str:
    """The helper runs as root and reports in English: the same in the language of the window."""
    text = text.removeprefix("Download: ")
    m = re.match(r"Retrieving file (\d+) of (\d+)", text)
    if m:
        return _("Downloading file {n} of {total}").format(n=m[1], total=m[2])
    if text.endswith(" is ready"):
        return _("{name} is ready").format(name=text.removesuffix(" is ready"))
    for start, shown in (
        ("Refreshing package lists", _("Refreshing the package lists …")),
        ("Waiting for another installation", _("Another installation is still running – it goes on right after that …")),
        ("Completing an interrupted installation", _("An installation that was cut off is being completed …")),
        ("Removing packages that are no longer needed", _("Tidying up …")),
        ("Preparing the update", _("Getting ready …")),
        ("Preparing to configure ", _("Setting up {name}")),
        ("Preparing for removal of ", _("Removing {name}")),
        ("Preparing ", _("Preparing {name}")),
        ("Unpacking ", _("Unpacking {name}")),
        ("Installing ", _("Installing {name}")),
        ("Configuring ", _("Setting up {name}")),
        ("Installed ", _("Installed: {name}")),
        ("Removing ", _("Removing {name}")),
        ("Running ", _("Finishing …")),
        ("Creating the start files", _("Creating the start files – this can take a moment …")),
        ("Done", _("Done")),
    ):
        if text.startswith(start):
            return shown.format(name=text[len(start):].split(" (")[0])   # "novaos-3 (amd64)"
    return text


def error_text(text: str) -> str:
    """What to do about it, with the message of apt below."""
    for found, shown in (
        (r"Could not get lock|Unable to (lock|acquire)",
         _("Another installation is still running. Please try again in a few minutes.")),
        (r"resolv|(Could not|Unable to) connect|Connection (failed|timed out)|unreachable|No route",
         _("There is no connection to the internet or to the update server. Please try again later.")),
        (r"enough free space|No space left", _("There is not enough free space on the disk.")),
    ):
        if re.search(found, text):
            return shown + "\n" + text
    return text


def parse_helper_line(line: str) -> tuple[str, int, str]:
    """('progress'|'log'|'error'|'done', percent, text)"""
    line = line.rstrip("\n")
    if line.startswith("PROGRESS "):
        parts = line.split(" ", 2)
        try:
            pct = int(parts[1])
        except (IndexError, ValueError):
            pct = 0
        return "progress", pct, parts[2] if len(parts) > 2 else ""
    if line.startswith("ERROR "):
        return "error", -1, line[6:]
    if line == "DONE":
        return "done", 100, ""
    if line.startswith("LOG "):
        return "log", -1, line[4:]
    return "log", -1, line
