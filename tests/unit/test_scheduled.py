import os
import subprocess

import pytest

from novaos.updates import scheduled

DAY = 86400

SIM = """NOTE: This is only a simulation!
Reading package lists...
Calculating upgrade...
The following packages will be upgraded:
  libc6 tzdata
Inst libc6 [2.41-12+deb13u4] (2.41-12+deb13u5 Debian:13.3/stable [amd64])
Inst linux-image-6.12.60+deb13-amd64 (6.12.60-1 Debian-Security:13/stable-security [amd64])
Inst tzdata [2026a-0+deb13u1] (2026b-0+deb13u1 Debian:13.3/stable-updates [all])
Conf libc6 (2.41-12+deb13u5 Debian:13.3/stable [amd64])
"""


@pytest.fixture
def state(tmp_path, monkeypatch):
    d = tmp_path / "updates"
    monkeypatch.setattr(scheduled, "STATE_DIR", str(d))
    monkeypatch.setattr(scheduled, "PREPARED", str(d / "prepared"))
    monkeypatch.setattr(scheduled, "LAST_CHECK", str(d / "last-check"))
    monkeypatch.setattr(scheduled, "LAST_RESULT", str(d / "last-result"))
    monkeypatch.setattr(scheduled, "SYSTEM_UPDATE", str(tmp_path / "system-update"))
    monkeypatch.setattr(scheduled, "CONF", str(tmp_path / "updates.conf"))
    return tmp_path


def test_parse_simulation():
    pk = scheduled.parse_simulation(SIM)
    assert [p["name"] for p in pk] == ["libc6", "linux-image-6.12.60+deb13-amd64", "tzdata"]
    assert pk[0]["old"] == "2.41-12+deb13u4" and pk[0]["new"] == "2.41-12+deb13u5"
    assert pk[1]["old"] == "" and pk[1]["security"] and not pk[0]["security"]
    assert scheduled.parse_simulation("0 upgraded, 0 newly installed") == []


def test_due_every_14_days():
    now = 1_800_000_000.0
    assert scheduled.is_due(None, now, 14)                       # never checked
    assert not scheduled.is_due(now - 13 * DAY, now, 14)
    assert scheduled.is_due(now - 14 * DAY, now, 14)
    assert scheduled.is_due(now - 14 * DAY + 3600, now, 14)      # daily timer jitter
    assert scheduled.is_due(now + 30 * DAY, now, 14)             # clock was wrong


def test_config(state):
    assert scheduled.read_config()["INTERVAL_DAYS"] == "14"      # defaults without file
    (state / "updates.conf").write_text("# comment\nENABLED=no\nINTERVAL_DAYS = \"7\"\nFLATPAK=yes\n")
    cfg = scheduled.read_config()
    assert not scheduled.is_yes(cfg["ENABLED"]) and scheduled.interval_days(cfg) == 7
    assert scheduled.interval_days({"INTERVAL_DAYS": "x"}) == 14
    assert scheduled.interval_days({"INTERVAL_DAYS": "0"}) == 1
    assert scheduled.next_check() is None                        # disabled


def test_shipped_config_is_valid():
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    cfg = scheduled.read_config(os.path.join(root, "src", "data", "etc", "novaos", "updates.conf"))
    assert scheduled.is_yes(cfg["ENABLED"]) and scheduled.interval_days(cfg) == 14


def test_prepared_and_trigger(state):
    assert scheduled.pending() is None
    scheduled.write_json(scheduled.PREPARED, {"count": 3, "packages": [], "apps": []})
    assert oct(os.stat(scheduled.PREPARED).st_mode & 0o777) == "0o644"   # readable by all users
    scheduled.link_system_update()
    assert os.readlink(scheduled.SYSTEM_UPDATE) == scheduled.PREPARED
    scheduled.link_system_update()                                      # idempotent
    assert scheduled.pending()["count"] == 3
    scheduled.clear_prepared()
    assert scheduled.pending() is None and not os.path.lexists(scheduled.SYSTEM_UPDATE)


def test_clear_keeps_foreign_trigger(state):
    os.symlink("/var/lib/fwupd/pending.cap", scheduled.SYSTEM_UPDATE)   # e.g. a firmware update
    scheduled.clear_prepared()
    assert os.path.islink(scheduled.SYSTEM_UPDATE)


def test_timestamps(state):
    assert scheduled.last_check() is None
    scheduled.write_timestamp(scheduled.LAST_CHECK, 1_800_000_000)
    assert scheduled.last_check() == 1_800_000_000
    assert scheduled.next_check() == 1_800_000_000 + 14 * DAY


def test_units_reference_existing_paths():
    root = os.path.join(os.path.dirname(__file__), "..", "..", "src", "data")
    with open(os.path.join(root, "systemd-system", "novaos-offline-update.service")) as fh:
        unit = fh.read()
    assert "ConditionPathExists=" + "/var/lib/novaos/updates/prepared" in unit
    assert "/usr/libexec/novaos/nova-scheduled-update offline" in unit
    with open(os.path.join(root, "systemd", "nova-update-notifier.path")) as fh:
        assert "PathChanged=/var/lib/novaos/updates/prepared" in fh.read()
    assert scheduled.PREPARED == "/var/lib/novaos/updates/prepared"


@pytest.mark.parametrize("args, status, waiting, apt, linked", [
    ("boot", "ok novaos-base", False, [], False),
    ("boot", "ok novaos-base", True, [], True),              # NovaOS 3 was being installed: the next restart does the rest
    ("boot", "reinstreq novaos-3", True, ["novaos-3"], True),
    ("", "reinstreq novaos-3\nok bash\nreinstreq novaos-apps", True, ["novaos-3 novaos-apps"], False)])
def test_repair_after_a_power_failure(tmp_path, args, status, waiting, apt, linked):
    """dpkg completes what was cut off. A package that was cut off in the middle of its files has to be
    installed again, and apt does not do that by itself ("very bad inconsistent state")."""
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    with open(os.path.join(root, "src", "data", "libexec", "nova-repair"), encoding="utf-8") as fh:
        script = fh.read()
    for path, stand_in in (("/usr/sbin:/usr/bin:/sbin:/bin", f"{tmp_path}:/usr/bin:/bin"),
                           (scheduled.PREPARED, f"{tmp_path}/prepared"), (scheduled.SYSTEM_UPDATE, f"{tmp_path}/system-update")):
        assert path in script
        script = script.replace(path, stand_in)
    for name, text in (("nova-repair", script), ("dpkg", f'#!/bin/sh\necho "dpkg $@" >> {tmp_path}/log\nexit 1\n'),
                       ("dpkg-query", f'#!/bin/sh\necho "{status}"\n'),
                       # the packages are not in the cache any more: then with the internet
                       ("apt-get", f'#!/bin/sh\necho "apt-get $@" >> {tmp_path}/log\ncase "$@" in *--no-download*) exit 100;; esac\n')):
        (tmp_path / name).write_text(text, encoding="utf-8")
        (tmp_path / name).chmod(0o755)
    if waiting:
        (tmp_path / "prepared").write_text("{}")
    subprocess.run([tmp_path / "nova-repair", *args.split()], check=True)
    log = (tmp_path / "log").read_text().splitlines()
    assert log[0].startswith("dpkg --configure -a")
    assert len(log) == 1 + 2 * len(apt)
    for call, offline in zip(log[1:], (True, False)):
        assert call.endswith("--fix-broken --reinstall install " + apt[0]) and ("--no-download" in call) == offline
    assert os.path.islink(tmp_path / "system-update") == linked


def test_repair_service():
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    with open(os.path.join(root, "src", "data", "systemd-system", "novaos-repair.service"), encoding="utf-8") as fh:
        unit = fh.read().splitlines()
    for line in ("ConditionDirectoryNotEmpty=|/var/lib/dpkg/updates", "ConditionPathExists=|" + scheduled.PREPARED,
                 f"ExecStart={scheduled.REPAIR} boot", "WantedBy=multi-user.target"):
        assert line in unit
    with open(os.path.join(root, "packages", "novaos-apps", "DEBIAN", "postinst"), encoding="utf-8") as fh:
        assert "systemctl enable novaos-repair.service" in fh.read()
    with open(os.path.join(root, "packages", "novaos-apps", "build.sh"), encoding="utf-8") as fh:
        assert '"$STAGE' + scheduled.REPAIR + '"' in fh.read()


@pytest.mark.parametrize("failing", [False, True])
def test_installation_at_the_restart(state, monkeypatch, failing):
    """First what a power failure has cut off - apt refuses to work until then -, NovaOS 3, then the rest."""
    steps = []
    monkeypatch.setattr(scheduled, "_run", lambda cmd: steps.append(" ".join(cmd)) or 0)
    monkeypatch.setattr(scheduled, "_apt_with_progress", lambda args, *_a: steps.append("apt " + " ".join(args)) or int(failing))
    monkeypatch.setattr(scheduled.subprocess, "run", lambda cmd, **_kw: steps.append(" ".join(cmd)))
    monkeypatch.setattr(scheduled.time, "sleep", lambda s: None)
    monkeypatch.setattr(scheduled.shutil, "which", lambda name: None)
    scheduled.write_json(scheduled.PREPARED, {"count": 1, "install": ["novaos-3"], "title": "NovaOS 3"})
    scheduled.link_system_update()
    assert scheduled.install_offline() == int(failing)
    repaired = [scheduled.REPAIR]
    assert steps == [*repaired, "apt --no-download --fix-broken install novaos-3", *repaired * failing,
                     "apt --no-download --ignore-missing --fix-broken full-upgrade", *repaired * failing,
                     "systemctl reboot --no-block"]
    assert scheduled.last_result()["ok"] is not failing and scheduled.last_result()["title"] == "NovaOS 3"
    assert not os.path.lexists(scheduled.SYSTEM_UPDATE) and scheduled.pending() is None


def test_check_with_extra_install(state, monkeypatch):
    """"NovaOS 3 holen": the extra package is downloaded and noted for the restart, even when
    the automatic search is off and nothing else is to update."""
    (state / "updates.conf").write_text("ENABLED=no\nFLATPAK=no\n")
    ran = []
    monkeypatch.setattr(scheduled, "_run", lambda cmd: ran.append(cmd) or 0)

    class Res:
        returncode = 0
        stderr = ""

        def __init__(self, out):
            self.stdout = out

    def fake_run(cmd, **kw):
        if "install" in cmd:
            return Res("Inst novaos-3 (0.1.1.120 NovaOS [all])\nInst testdisk (7.2-1 Debian:13.3/stable [amd64])\n")
        return Res("0 upgraded, 0 newly installed")

    monkeypatch.setattr(scheduled.subprocess, "run", fake_run)
    assert scheduled.check(install=["novaos-3"], title="NovaOS 3") == 0
    info = scheduled.pending()
    assert info["install"] == ["novaos-3"] and info["title"] == "NovaOS 3"
    assert [p["name"] for p in info["packages"]] == ["novaos-3", "testdisk"]
    assert any("--download-only" in c and "novaos-3" in c for c in ran)
    assert os.readlink(scheduled.SYSTEM_UPDATE) == scheduled.PREPARED
    # without the extra package a disabled search does nothing
    scheduled.clear_prepared()
    assert scheduled.check() == 0 and scheduled.pending() is None


@pytest.mark.parametrize("args,expected", [
    (["edition", "3"], ["novaos-3"]),
    (["edition", "12"], ["novaos-12"]),
    (["edition"], None),
    (["edition", "0"], None),
    (["edition", "3;reboot"], None),
    (["edition", "../x"], None),
])
def test_edition_command(state, monkeypatch, args, expected):
    called = []
    monkeypatch.setattr(scheduled.os, "geteuid", lambda: 0)
    monkeypatch.setattr(scheduled, "check", lambda **kw: called.append(kw) or 0)
    assert scheduled.main(args) == (0 if expected else 2)
    assert [c["install"] for c in called] == ([expected] if expected else [])
