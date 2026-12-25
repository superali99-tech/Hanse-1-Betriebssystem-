"""Read and change what the desktop has stored, and talk to its services."""

from __future__ import annotations

import json
import os
import re

from novaos.kit import Failed, output

_GROUPS = re.compile(r"\[([^\]]*)\]")


def parse(text: str) -> dict[tuple[str, ...], dict[str, str]]:
    """KDE's settings files: [Group][Group below], key=value, key[$e]=value, key[de]=value."""
    out: dict[tuple[str, ...], dict[str, str]] = {}
    group = out.setdefault((), {})
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            group = out.setdefault(tuple(n for n in _GROUPS.findall(line) if not n.startswith("$")), {})
        elif "=" in line and not line.startswith("#"):
            key, _sep, value = line.partition("=")
            key = re.sub(r"\[\$\w+\]$", "", key.strip())
            group[key] = value.strip()
    return out


def folders() -> list[str]:
    """Where settings are looked for, the weakest first."""
    own = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    system = (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":")
    return [*reversed([d for d in system if d]), os.path.join(own, "kdedefaults"), own]


class Conf:
    """One settings file with everything below it (system, look, own)."""

    def __init__(self, name: str, where: list[str] | None = None):
        self.groups: dict[tuple[str, ...], dict[str, str]] = {}
        for folder in where if where is not None else folders():
            try:
                with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as fh:
                    for group, values in parse(fh.read()).items():
                        self.groups.setdefault(group, {}).update(values)
            except OSError:
                continue

    def get(self, group: str | tuple[str, ...], key: str, default: str = "") -> str:
        return self.groups.get((group,) if isinstance(group, str) else group, {}).get(key, default)

    def num(self, group, key: str, default: float) -> float:
        try:
            return float(self.get(group, key, str(default)))
        except ValueError:
            return default

    def yes(self, group, key: str, default: bool) -> bool:
        return self.get(group, key, "true" if default else "false").lower() in ("true", "1", "yes", "on")


def write(name: str, group: str | tuple[str, ...], key: str, value, notify: bool = True) -> None:
    """Store a setting; programs that listen take it over at once. ``None`` = back to the default."""
    cmd = ["kwriteconfig6", "--file", name]
    for part in (group,) if isinstance(group, str) else group:
        cmd += ["--group", part]
    cmd += ["--key", key]
    if notify:
        cmd += ["--notify"]
    if value is None:
        cmd += ["--delete", ""]
    elif isinstance(value, bool):
        cmd += ["--type", "bool", "true" if value else "false"]
    else:
        cmd += ["--", str(value)] if str(value).startswith("-") else [str(value)]
    output(*cmd, check=True)


# ------------------------------------------------------------------ services
def plain(value):
    """busctl's JSON with types -> the bare values."""
    if isinstance(value, dict) and set(value) == {"type", "data"}:
        return plain(value["data"])
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def call(where: str, path: str, method: str, *args: str, user: bool = True, check: bool = False, timeout: float = 20):
    """``call("org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure")``; arguments: the signature first. The answer, or
    None (nobody there, refused)."""
    face, _dot, name = method.rpartition(".")
    text = output("busctl", "--user" if user else "--system", "--json=short", f"--timeout={int(timeout)}", "call", where, path,
                  face, name, *map(str, args), check=check, timeout=timeout + 5)
    try:
        data = plain(json.loads(text))
    except ValueError:
        return None
    return data[0] if isinstance(data, list) and len(data) == 1 else data


def values(where: str, path: str, face: str, user: bool = True) -> dict:
    """All properties of an object."""
    found = call(where, path, "org.freedesktop.DBus.Properties.GetAll", "s", face, user=user)
    return found if isinstance(found, dict) else {}


def put(where: str, path: str, face: str, name: str, kind: str, value, user: bool = True) -> None:
    output("busctl", "--user" if user else "--system", "set-property", where, path, face, name, kind, str(value).lower()
           if isinstance(value, bool) else str(value), check=True)


def kwin_reload() -> None:
    call("org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure")


def plasma(script: str) -> str:
    """Let the desktop shell do something with its panels; what the script prints."""
    found = call("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", "s", script)
    if found is None:
        raise Failed("plasmashell")
    return str(found)


FONT, STYLE, CURSOR = 1, 2, 5


def tell(what: int) -> None:
    """Running programs read these settings again."""
    output("busctl", "--user", "emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", "ii", str(what), "0")
