"""What was updated when: from the log of apt, and from our own list for the apps."""

from __future__ import annotations

import datetime
import gzip
import json
import os
import re

from novaos.common.i18n import _, amount

LOGS = ("/var/log/apt/history.log", "/var/log/apt/history.log.1.gz", "/var/log/apt/history.log.2.gz")
APPS = os.path.expanduser("~/.local/state/novaos/app-updates.json")
ITEM = re.compile(r"([^\s:,(]+)(?::\w+)? \(([^)]*)\)")
TOGETHER = 900      # seconds: what was installed in several steps right after each other is one update


def blocks(text: str) -> list[dict]:
    out = []
    for block in text.split("\n\n"):
        entry: dict = {}
        for line in block.strip().splitlines():
            key, _sep, value = line.partition(": ")
            entry[key] = value.strip()
        if "Start-Date" in entry:
            out.append(entry)
    return out


def _versions(text: str) -> dict[str, str]:
    """"a:amd64 (1.0, 1.1), b:all (2.0, automatic)" -> {"a": "1.1", "b": "2.0"}"""
    found = {}
    for name, inside in ITEM.findall(text):
        numbers = [v for v in inside.split(", ") if v != "automatic"]
        found[name] = numbers[-1] if numbers else ""
    return found


def system(text: str) -> list[dict]:
    """Updates of the system, the newest first: time, title, text, failed, edition."""
    out: list[dict] = []
    for block in blocks(text):
        try:
            time = datetime.datetime.strptime(" ".join(block["Start-Date"].split()), "%Y-%m-%d %H:%M:%S").timestamp()
        except ValueError:
            continue
        new, up = _versions(block.get("Install", "")), _versions(block.get("Upgrade", ""))
        gone = _versions(block.get("Remove", "") + ", " + block.get("Purge", ""))
        edition = max((int(n[7:]) for n in new if re.fullmatch(r"novaos-\d{1,2}", n)), default=0)
        left = max((int(n[7:]) for n in gone if re.fullmatch(r"novaos-\d{1,2}", n)), default=0)
        if not up and not edition and not left:
            continue            # an app was installed or removed: not an update
        entry = {"time": time, "count": len(up) + len(new), "edition": edition, "left": left, "failed": "Error" in block,
                 "build": up.get("novaos-apps", ""), "names": list(up), "security": "unattended-upgrade" in block.get("Commandline", "")}
        last = out[-1] if out else None
        if last and time - last["time"] < TOGETHER and not (edition and last["left"]) and not (left and last["edition"]):
            for key in ("edition", "left", "build"):
                entry[key] = entry[key] or last[key]
            entry["count"] += last["count"]
            entry["names"] = last["names"] + entry["names"]
            entry["failed"], entry["security"] = entry["failed"], entry["security"] and last["security"]
            entry["time"] = last["time"]
            out[-1] = entry
        else:
            out.append(entry)
    return [described(entry) for entry in reversed(out)]


def described(e: dict) -> dict:
    parts = amount(e["count"], "1 part of the system", "{n} parts of the system")
    if e["edition"]:
        title, text = _("NovaOS {n} installed").format(n=e["edition"]), parts
    elif e["left"]:
        title, text = _("Went back from NovaOS {n}").format(n=e["left"]), ""
    elif e["build"]:
        title, text = _("NovaOS {v}").format(v=e["build"]), parts
    elif e["security"]:
        title, text = _("Security updates"), ", ".join(e["names"][:4]) + (" …" if len(e["names"]) > 4 else "")
    else:
        title, text = _("System update"), parts
    if e["failed"]:
        text = _("Not everything could be installed.")
    return {"time": e["time"], "title": title, "text": text, "failed": e["failed"], "big": bool(e["edition"]), "app": ""}


def read_logs(paths=LOGS) -> str:
    """The oldest log first, as apt writes them."""
    texts = []
    for path in reversed(paths):
        try:
            with (gzip.open if path.endswith(".gz") else open)(path, "rt", encoding="utf-8", errors="replace") as fh:
                texts.append(fh.read())
        except OSError:
            continue
    return "\n\n".join(texts)


# ------------------------------------------------------------------ apps
def apps(path: str | None = None) -> list[dict]:
    """Updates of the apps, the newest first: id, title, version, time, by itself."""
    try:
        with open(path or APPS, encoding="utf-8") as fh:
            found = json.load(fh)
        return [e for e in found if isinstance(e, dict) and "time" in e and "title" in e]
    except (OSError, ValueError, TypeError):
        return []


def remember(entries: list[dict], path: str | None = None) -> None:
    path = path or APPS
    known = (entries + apps(path))[:80]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w", encoding="utf-8") as fh:
        json.dump(known, fh, ensure_ascii=False)
    os.replace(path + ".new", path)


# ------------------------------------------------------------------ dates
def day(time: float, now: float | None = None) -> str:
    then = datetime.datetime.fromtimestamp(time)
    today = datetime.datetime.fromtimestamp(now) if now is not None else datetime.datetime.now()
    days = (today.date() - then.date()).days
    if days == 0:
        return _("Today")
    if days == 1:
        return _("Yesterday")
    if 1 < days < 7:
        return _("{n} days ago").format(n=days)
    return then.strftime(_("%m/%d/%Y"))


def moment(time: float | None, now: float | None = None) -> str:
    """"Today, 14:03"."""
    if not time:
        return _("never")
    return day(time, now) + ", " + datetime.datetime.fromtimestamp(time).strftime("%H:%M")


def timeline(now: float | None = None) -> list[dict]:
    """Everything for the window, by days."""
    found = system(read_logs())[:60]
    for e in apps():
        found.append({"time": e["time"], "title": e["title"], "text": e.get("version", ""), "failed": False, "big": False,
                      "app": ",".join(filter(None, (e.get("icon"), e.get("theme"), e.get("id"))))})
    found.sort(key=lambda e: -e["time"])
    return [{**e, "day": day(e["time"], now), "clock": datetime.datetime.fromtimestamp(e["time"]).strftime("%H:%M")}
            for e in found[:120]]
