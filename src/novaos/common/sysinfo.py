"""System information helpers (os-release, hardware, live session)."""

from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess


def os_release(path: str = "/etc/os-release") -> dict[str, str]:
    data: dict[str, str] = {}
    for p in (path, "/usr/lib/os-release"):
        try:
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        data[k] = v.strip().strip('"')
            break
        except OSError:
            continue
    return data


def is_live_session() -> bool:
    """True when running from the NovaOS live medium."""
    try:
        with open("/proc/cmdline", encoding="utf-8") as fh:
            cmdline = fh.read()
    except OSError:
        cmdline = ""
    return "boot=live" in cmdline or os.path.isdir("/run/live/medium")


def cpu_model() -> str:
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def memory_total() -> int:
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        pass
    return 0


def memory_used() -> int:
    """Memory in use right now (total minus what is available), in bytes."""
    total = avail = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total = int(line.split()[1]) * 1024
                elif line.startswith("MemAvailable:"):
                    avail = int(line.split()[1]) * 1024
    except OSError:
        pass
    return max(0, total - avail)


_PART = re.compile(r"(\d+(?:\.\d+)?)(h|min|ms|s|us)")


def parse_seconds(text: str) -> float | None:
    """"1min 2.345s" / "945ms" / "12.4s" (systemd-analyze) -> seconds."""
    total, found = 0.0, False
    for num, unit in _PART.findall(text):
        found = True
        total += float(num) * {"h": 3600, "min": 60, "s": 1, "ms": 0.001, "us": 0.000001}[unit]
    return round(total, 6) if found else None


def parse_boot_time(text: str) -> dict[str, float]:
    """The parts of "systemd-analyze time": firmware, loader, kernel, initrd, userspace, total;
    and graphical - when the login screen was there (seconds after the start of userspace)."""
    out: dict[str, float] = {}
    first = text.split("\n", 1)[0]
    if "Startup finished in" not in first:
        return out
    body = first.split("Startup finished in", 1)[1]
    parts, _sep, total = body.rpartition("=")
    for chunk in parts.split("+"):
        m = re.match(r"\s*(.+?)\s*\((\w+)\)\s*$", chunk)
        if m:
            secs = parse_seconds(m.group(1))
            if secs is not None:
                out[m.group(2)] = secs
    secs = parse_seconds(total)
    if secs is not None:
        out["total"] = secs
    m = re.search(r"graphical\.target reached after (.+?) in userspace", text)
    if m and parse_seconds(m.group(1)) is not None:
        out["graphical"] = parse_seconds(m.group(1))
    return out


def boot_time() -> dict[str, float]:
    """How long the last start took (systemd-analyze); empty while the start is still running."""
    try:
        res = subprocess.run(["systemd-analyze", "time"], capture_output=True, text=True, timeout=10,
                             env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return {}
    return parse_boot_time(res.stdout) if res.returncode == 0 else {}


def parse_blame(text: str, limit: int = 12) -> list[tuple[float, str]]:
    """"systemd-analyze blame": (seconds, unit) - the slowest first."""
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*(.+?)\s+(\S+\.\w+)\s*$", line)
        secs = parse_seconds(m.group(1)) if m else None
        if m and secs is not None:
            out.append((secs, m.group(2)))
    out.sort(key=lambda x: -x[0])
    return out[:limit]


def boot_blame(limit: int = 12) -> list[tuple[float, str]]:
    """Which services took longest at the last start."""
    try:
        res = subprocess.run(["systemd-analyze", "blame", "--no-pager"], capture_output=True, text=True, timeout=20,
                             env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_blame(res.stdout, limit) if res.returncode == 0 else []


def gpu_names() -> list[str]:
    if not shutil.which("lspci"):
        return []
    try:
        out = subprocess.run(["lspci"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    gpus = []
    for line in out.splitlines():
        if " VGA " in line or "3D controller" in line or "Display controller" in line:
            gpus.append(line.split(": ", 1)[-1].strip())
    return gpus


def plasma_version() -> str:
    for tool in ("plasmashell",):
        if shutil.which(tool):
            try:
                out = subprocess.run([tool, "--version"], capture_output=True, text=True, timeout=5).stdout
                return out.strip().split()[-1]
            except (OSError, subprocess.TimeoutExpired, IndexError):
                pass
    return ""


def disk_root() -> tuple[int, int]:
    try:
        u = shutil.disk_usage("/")
        return u.total, u.free
    except OSError:
        return 0, 0


def summary() -> dict[str, str]:
    from novaos.common.widgets import human_size

    rel = os_release()
    total, free = disk_root()
    return {
        "os": rel.get("PRETTY_NAME", "NovaOS"),
        "base": "Debian " + rel.get("DEBIAN_BASE", "13 (trixie)"),
        "kernel": platform.release(),
        "desktop": ("KDE Plasma " + plasma_version()).strip(),
        "session": os.environ.get("XDG_SESSION_TYPE", "").capitalize() or "–",
        "cpu": cpu_model(),
        "memory": human_size(memory_total()),
        "gpu": ", ".join(gpu_names()) or "–",
        "disk": f"{human_size(free)} / {human_size(total)}",
        "hostname": socket.gethostname(),
    }


EDITION_FILE = "/usr/share/novaos/edition"   # novaos-2; novaos-3 has edition-3 next to it


def edition(path: str | None = None) -> int:
    """The NovaOS generation on this computer: 4 after "NovaOS 4 Beta holen" (package novaos-4), 3 after "NovaOS 3 holen" (novaos-3),
    2 after "NovaOS 2 holen" (novaos-2), else 1."""
    path = path or EDITION_FILE
    for name in (path + "-4", path + "-3", path):
        try:
            with open(name, encoding="utf-8") as fh:
                return int(fh.read().strip().split(".")[0])
        except (OSError, ValueError):
            continue
    return 1
