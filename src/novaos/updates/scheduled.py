"""Scheduled updates: check every N days, install at the next restart.

Flow (root parts are started by systemd, see src/data/systemd-system/):

* ``novaos-update-check.timer`` (daily) runs ``nova-scheduled-update check``.
  If the last successful check is older than ``INTERVAL_DAYS`` (default 14,
  ``/etc/novaos/updates.conf``) it refreshes the package lists and downloads
  all updates - Debian packages and system-wide Flatpak apps - without
  installing them. It then writes ``STATE_DIR/prepared`` and points
  ``/system-update`` at it.
* At the next boot systemd sees ``/system-update`` and starts
  ``system-update.target`` instead of the desktop.
  ``novaos-offline-update.service`` installs the downloaded updates (no
  network needed, nothing else running), shows the progress on the boot
  splash and reboots into the updated system.
* A power failure in the middle of an installation: ``novaos-repair.service``
  (``nova-repair``) completes it at the next boot.
* Every user session runs ``nova-updates --notify`` (systemd user timer and
  path unit). It reads the world-readable state files and asks the user to
  restart ("Update available").

Nothing here sends data anywhere except the normal package downloads from
the configured Debian/Flathub sources.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

from novaos.common.i18n import _

CONF = "/etc/novaos/updates.conf"
STATE_DIR = "/var/lib/novaos/updates"
PREPARED = STATE_DIR + "/prepared"
LAST_CHECK = STATE_DIR + "/last-check"
LAST_RESULT = STATE_DIR + "/last-result"
THEN_OFF = STATE_DIR + "/then-off"      # "update and shut down": switch off after the installation (nova-update-now)
SYSTEM_UPDATE = "/system-update"
REPAIR = "/usr/libexec/novaos/nova-repair"
DEFAULTS = {"ENABLED": "yes", "INTERVAL_DAYS": "14", "FLATPAK": "yes"}
DAY = 86400
# The daily timer fires at a random time; without some tolerance a check
# would slip to day 15 whenever it ran a little earlier than two weeks ago.
TOLERANCE = 6 * 3600

APT_OPTS = [
    "-y", "-q",
    "-o", "Dpkg::Options::=--force-confdef",
    "-o", "Dpkg::Options::=--force-confold",
    "-o", "Dpkg::Use-Pty=0",
    "-o", "DPkg::Lock::Timeout=600",
]

# another program is using apt: wait for it, WAIT seconds at most
LOCKED = re.compile(r"^E: (Could not get lock|Unable to lock|Unable to acquire)", re.M)
WAIT, PAUSE = 900, 5

# apt-get -s full-upgrade:
#   Inst libc6 [2.41-12+deb13u4] (2.41-12+deb13u5 Debian:13.3/stable [amd64])
#   Inst linux-image-6.12.60+deb13-amd64 (6.12.60-1 Debian-Security:13/stable-security [amd64])
INST_RE = re.compile(r"^Inst (?P<name>\S+)(?: \[(?P<old>[^\]]*)\])? \((?P<new>\S+) (?P<origin>[^\[)]*)")


# ------------------------------------------------------------------ helpers
def read_config(path: str | None = None) -> dict[str, str]:
    cfg = dict(DEFAULTS)
    try:
        with open(path or CONF, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _sep, value = line.partition("=")
                cfg[key.strip().upper()] = value.strip().strip("\"'")
    except OSError:
        pass
    return cfg


def is_yes(value: str) -> bool:
    return value.strip().lower() in ("yes", "true", "on", "1")


def interval_days(cfg: dict[str, str]) -> int:
    try:
        return max(1, min(365, int(cfg.get("INTERVAL_DAYS", "14"))))
    except ValueError:
        return 14


def is_due(last_check: float | None, now: float, days: int) -> bool:
    if last_check is None or last_check > now + DAY:  # never checked / clock was wrong
        return True
    return now - last_check >= days * DAY - TOLERANCE


def parse_simulation(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        m = INST_RE.match(line.strip())
        if m:
            origin = m["origin"].strip()
            out.append({"name": m["name"], "old": m["old"] or "", "new": m["new"], "origin": origin,
                        "security": "security" in origin.lower()})
    return out


def read_json(path: str) -> dict | None:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def write_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o644)  # every user's notifier reads it
    os.replace(tmp, path)


def read_timestamp(path: str) -> float | None:
    try:
        with open(path, encoding="utf-8") as fh:
            return float(fh.read().strip())
    except (OSError, ValueError):
        return None


def write_timestamp(path: str, value: float) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(f"{value:.0f}\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


# ------------------------------------------------ read-only API (any user)
def pending() -> dict | None:
    """Updates that are downloaded and waiting for a restart."""
    return read_json(PREPARED)


def last_result() -> dict | None:
    return read_json(LAST_RESULT)


def last_check() -> float | None:
    return read_timestamp(LAST_CHECK)


def next_check() -> float | None:
    cfg = read_config()
    if not is_yes(cfg["ENABLED"]):
        return None
    last = last_check()
    return time.time() if last is None else last + interval_days(cfg) * DAY


# ----------------------------------------------------------- root actions
def _env() -> dict[str, str]:
    return dict(os.environ, DEBIAN_FRONTEND="noninteractive", LC_ALL="C.UTF-8",
                PATH="/usr/sbin:/usr/bin:/sbin:/bin")


def _run(cmd: list[str]) -> int:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, env=_env()).returncode


def _apt(args: list[str], report=None) -> subprocess.CompletedProcess:
    """apt-get. By itself it waits only for the lock of dpkg. When another update search is using the package lists or
    the downloads it gives up at once - so try again until that has finished. report(percent, text): how far the
    download is."""
    end = time.monotonic() + WAIT
    while True:
        print("+ apt-get", " ".join(args), flush=True)
        done = _apt_loading(args, report) if report else subprocess.run(
            ["apt-get", *args], env=_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        if done.returncode != 0 or "-s" not in args:
            print(done.stdout, end="", flush=True)
        if done.returncode == 0 or not LOCKED.search(done.stdout) or time.monotonic() > end:
            return done
        print("Waiting for another installation", flush=True)
        time.sleep(PAUSE)


def reached(said: str) -> bool:
    """Has "apt-get update" got the list of at least one source? It also fails when a single source is broken (a wrong
    address, no signature), but everything else has been searched then. Without any list there is no connection."""
    good, bad = set(), set()
    for line in said.splitlines():
        found = re.match(r"(Hit|Get|Err):\d+ (\S+ \S+)", line)
        if found:
            (bad if found[1] == "Err" else good).add(found[2])
    return bool(good - bad)


def _apt_loading(args: list[str], report) -> subprocess.CompletedProcess:
    r, w = os.pipe()
    proc = subprocess.Popen(["apt-get", "-o", f"APT::Status-Fd={w}", *args], env=_env(), pass_fds=(w,), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    os.close(w)
    said: list[str] = []
    log = threading.Thread(target=lambda: said.append(proc.stdout.read()))
    log.start()
    with os.fdopen(r, "r", errors="replace") as status:
        for line in status:   # dlstatus:3:41.7:Retrieving file 3 of 12
            parts = line.rstrip("\n").split(":", 3)
            if len(parts) == 4 and parts[0] == "dlstatus":
                try:
                    report(float(parts[2]), "Download: " + parts[3])
                except ValueError:
                    pass
    log.join()
    return subprocess.CompletedProcess(proc.args, proc.wait(), "".join(said))


class _Report:
    """Lines "PROGRESS 41 Download: ..." for nova-apt-helper (nova-scheduled-update ... --progress)."""

    def __init__(self, on: bool):
        self.on, self.last = on, ""

    def __call__(self, pct: float, text: str) -> None:
        line = f"PROGRESS {pct:.0f} {text}"
        if self.on and line != self.last:
            self.last = line
            print(line, flush=True)

    def part(self, lo: int, hi: int):
        """For one step that takes the bar from lo to hi."""
        return (lambda pct, text: self(lo + (hi - lo) * pct / 100, text)) if self.on else None


def _complete() -> int:
    """Complete an installation that was cut off. Quick if there is none."""
    return _run([REPAIR])


def link_system_update() -> None:
    """Make the next boot install the prepared updates."""
    if os.path.lexists(SYSTEM_UPDATE):
        return  # already requested (by us or e.g. fwupd) - our unit runs either way
    os.symlink(PREPARED, SYSTEM_UPDATE)


def clear_prepared() -> None:
    """Forget prepared updates (installed now, or installed by other means)."""
    try:
        if os.path.islink(SYSTEM_UPDATE) and os.readlink(SYSTEM_UPDATE) == PREPARED:
            os.unlink(SYSTEM_UPDATE)
    except OSError:
        pass
    try:
        os.unlink(PREPARED)
    except FileNotFoundError:
        pass


def tidy_prepared() -> None:
    """After an installation: what is installed already does not wait for the restart any more."""
    info = pending()
    if not info or info.get("install"):       # an ordered edition stays ordered
        return
    sim = _apt(["-s", *APT_OPTS, "--fix-broken", "full-upgrade"])
    if sim.returncode != 0:
        return
    left = parse_simulation(sim.stdout)
    if not left and not info.get("apps"):
        clear_prepared()
    elif len(left) != len(info.get("packages") or []):
        write_json(PREPARED, {**info, "packages": left, "count": len(left) + len(info.get("apps") or []),
                              "security": sum(1 for p in left if p["security"])})


def _system_flatpak_updates() -> list[str]:
    try:
        from novaos.store.flatpak_backend import FlatpakBackend

        return sorted({u.name for u in FlatpakBackend().list_updates() if u.scope == "system"})
    except Exception as exc:  # noqa: BLE001 - no flatpak, offline, ...
        print("flatpak: cannot list updates:", exc, flush=True)
        return []


def check(force: bool = False, install: list[str] | None = None, title: str = "", again: bool = False,
          with_apps: bool = True, progress: bool = False) -> int:
    """Search, download, prepare for the next restart. install: extra packages to put on the
    system at that restart (e.g. ["novaos-3"] for "NovaOS 3 holen"); title for the boot screen.
    again: also when updates are waiting already - newer ones may have come in the meantime."""
    install = list(install or [])
    report = _Report(progress)
    cfg = read_config()
    if not is_yes(cfg["ENABLED"]) and not force and not install:
        print("automatic update check is disabled in", CONF)
        return 0
    if os.path.exists("/run/live/medium"):
        print("live system - not checking for updates")
        return 0
    os.makedirs(STATE_DIR, mode=0o755, exist_ok=True)
    if os.path.exists(PREPARED) and not install:
        if not again:
            link_system_update()
            print("updates are already downloaded and wait for a restart")
            return 0
        waiting = pending() or {}      # a new NovaOS that was ordered stays ordered
        install, title = list(waiting.get("install") or []), waiting.get("title") or ""
    now = time.time()
    days = interval_days(cfg)
    if not force and not is_due(read_timestamp(LAST_CHECK), now, days):
        nxt = time.strftime("%Y-%m-%d", time.localtime(read_timestamp(LAST_CHECK) + days * DAY))
        print(f"next check on {nxt} (every {days} days)")
        return 0

    # A broken source of another program must not stop the updates of NovaOS
    report(2, "Refreshing package lists")
    lists = _apt(["-q", "update"])
    if lists.returncode != 0 and not install and not reached(lists.stdout):
        print("apt-get update failed (offline?) - trying again tomorrow", flush=True)
        return 1
    report(6, "Preparing the update")
    sim = _apt(["-s", *APT_OPTS, "--fix-broken", "full-upgrade"])
    packages = parse_simulation(sim.stdout) if sim.returncode == 0 else []
    if sim.returncode != 0 or (packages and _apt([*APT_OPTS, "--fix-broken", "--download-only", "full-upgrade"],
                                                 report.part(6, 50 if install else 96)).returncode != 0):
        if not install:
            print("downloading the updates failed - trying again tomorrow", flush=True)
            return 1
        packages = []
    if install:
        sim2 = _apt(["-s", *APT_OPTS, "--fix-broken", "install", *install])
        if sim2.returncode != 0:
            return 1
        extra = [p for p in parse_simulation(sim2.stdout) if p["name"] not in {q["name"] for q in packages}]
        packages += extra
        if _apt([*APT_OPTS, "--fix-broken", "--download-only", "install", *install],
                report.part(50 if packages != extra else 6, 96)).returncode != 0:
            print("downloading failed", flush=True)
            return 1
    apps: list[str] = []
    if with_apps and is_yes(cfg["FLATPAK"]) and shutil.which("flatpak"):
        apps = _system_flatpak_updates()
        if apps and _run(["flatpak", "update", "--system", "--no-deploy", "--noninteractive", "-y"]) != 0:
            print("flatpak: download failed - apps are updated next time", flush=True)
            apps = []
    write_timestamp(LAST_CHECK, now)
    if not packages and not apps and not install:
        clear_prepared()
        print("the system is up to date")
        return 0
    write_json(PREPARED, {
        "time": now,
        "count": len(packages) + len(apps),
        "security": sum(1 for p in packages if p["security"]),
        "packages": packages,
        "apps": apps,
        "install": install,
        "title": title,
    })
    link_system_update()
    print(f"{len(packages)} package and {len(apps)} app updates downloaded - installed at the next restart")
    return 0


class Splash:
    """Progress on the Plymouth boot splash (silently does nothing without it)."""

    def __init__(self, title: str = "") -> None:
        self.ok = bool(shutil.which("plymouth")) and \
            subprocess.run(["plymouth", "--ping"], capture_output=True).returncode == 0
        self.last = -1
        self.text = ""
        self.title = title

    def _cmd(self, *args: str) -> None:
        if self.ok:
            subprocess.run(["plymouth", *args], capture_output=True)

    def message(self, text: str) -> None:
        if text != self.text:
            self.text = text
            print(text.replace("\n", " - "), flush=True)
            self._cmd("display-message", "--text=" + text)

    def progress(self, pct: float) -> None:
        """The boot screen shows the percentage itself (ring of lights, novaos.script)."""
        pct = max(0, min(100, int(pct)))
        if pct == self.last:
            return
        self.last = pct
        self._cmd("system-update", f"--progress={pct}")
        doing = _("{title} is being installed").format(title=self.title) if self.title else _("Installing updates")
        self.message(doing + "\n" + _("Please do not turn off the computer"))


def _apt_with_progress(args: list[str], splash: Splash, lo: int, hi: int) -> int:
    r, w = os.pipe()
    proc = subprocess.Popen(["apt-get", *APT_OPTS, "-o", f"APT::Status-Fd={w}", *args], env=_env(), pass_fds=(w,))
    os.close(w)
    with os.fdopen(r, "r", errors="replace") as status:
        for line in status:
            parts = line.rstrip("\n").split(":", 3)
            if len(parts) == 4 and parts[0] == "pmstatus":
                try:
                    splash.progress(lo + (hi - lo) * float(parts[2]) / 100)
                except ValueError:
                    pass
    return proc.wait()


def install_offline() -> int:
    """Runs in system-update.target: install what check() downloaded."""
    # Remove the trigger first: whatever happens, the next boot is a normal one.
    try:
        if os.readlink(SYSTEM_UPDATE) == PREPARED:
            os.unlink(SYSTEM_UPDATE)
    except OSError:
        pass
    info = pending() or {}
    off = os.path.exists(THEN_OFF)
    if off:   # only this one time, also when the power fails now
        os.unlink(THEN_OFF)
    splash = Splash(info.get("title", ""))
    splash.progress(0)
    _complete()   # apt refuses to work after a power failure in the middle of an installation
    errors: list[str] = []
    end = 90 if info.get("apps") else 100
    mid = 0
    if info.get("install"):   # e.g. NovaOS 3: the new packages first, then the other updates
        mid = 70 if end == 100 else 60
        rc = _apt_with_progress(["--no-download", "--fix-broken", "install", *info["install"]], splash, 0, mid)
        if rc != 0:
            errors.append(f"apt-get install {' '.join(info['install'])}: exit code {rc}")
            _complete()
    rc = _apt_with_progress(["--no-download", "--ignore-missing", "--fix-broken", "full-upgrade"], splash, mid, end)
    if rc != 0:
        errors.append(f"apt-get full-upgrade: exit code {rc}")
        _complete()   # leave dpkg in a consistent state in any case
    if info.get("apps") and shutil.which("flatpak"):
        if _run(["flatpak", "update", "--system", "--no-pull", "--noninteractive", "-y"]) != 0:
            errors.append("flatpak update failed")
    splash.progress(100)
    write_json(LAST_RESULT, {"time": time.time(), "ok": not errors, "count": info.get("count", 0),
                             "title": info.get("title"), "errors": errors})
    try:
        os.unlink(PREPARED)
    except FileNotFoundError:
        pass
    if off:
        splash.message(_("Done – the computer switches off now …") if not errors else
                       _("Some updates could not be installed – the computer switches off now …"))
    elif info.get("title") and not errors:
        splash.message(_("{title} is installed – restarting …").format(title=info["title"]))
    else:
        splash.message(_("Updates installed – restarting …") if not errors else
                       _("Some updates could not be installed – restarting …"))
    time.sleep(3)
    os.sync()
    subprocess.run(["systemctl", "poweroff" if off else "reboot", "--no-block"])
    return 0 if off or not errors else 1   # an error would restart the computer (FailureAction)


def status() -> int:
    cfg = read_config()
    fmt = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "-"  # noqa: E731
    print("enabled:      ", cfg["ENABLED"], f"(every {interval_days(cfg)} days)")
    print("last check:   ", fmt(last_check()))
    print("next check:   ", fmt(next_check()))
    p = pending()
    print("prepared:     ", f"{p['count']} updates, waiting for a restart" if p else "none")
    r = last_result()
    print("last install: ", f"{fmt(r.get('time'))} {'ok' if r.get('ok') else 'FAILED'} {r.get('errors') or ''}"
          if r else "-")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    cmd = args[0] if args else "status"
    if cmd == "status":
        return status()
    if os.geteuid() != 0:
        print("must run as root", file=sys.stderr)
        return 1
    if cmd == "check":
        return check(force="--force" in args, again="--again" in args, with_apps="--system" not in args,
                     progress="--progress" in args)
    if cmd == "offline":
        return install_offline()
    if cmd == "edition" and len(args) in (2, 3) and re.fullmatch(r"[1-9][0-9]?", args[1]):
        # "NovaOS 3 holen": download it and everything else, install it at the next restart
        return check(force=True, install=["novaos-" + args[1]], title="NovaOS " + args[1], progress="--progress" in args)
    print("usage: nova-scheduled-update [status|check [--force] [--again] [--system] [--progress]|offline|"
          "edition NUMBER [--progress]]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
