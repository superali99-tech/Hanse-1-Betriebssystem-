"""The update center of NovaOS 4: what it reads, what it starts, and that every page opens in every state."""

import gzip
import os
import re
import subprocess
import time
import types
import xml.etree.ElementTree as ET

import pytest

pytest.importorskip("PyQt6.QtQml")
pytest.importorskip("PyQt6.QtQuick")

from PyQt6.QtCore import QT_VERSION, QSettings, qInstallMessageHandler  # noqa: E402

from novaos.updater import apps, areas, helper, history, main, system  # noqa: E402
from novaos.updates import scheduled  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NOVA4 = os.path.join(ROOT, "packages/novaos-4/root")
NOW = 1_800_000_000.0
KEEP = []


@pytest.fixture
def qt(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    KEEP.append(app)
    return app


def until(app, done, seconds=10):
    end = time.monotonic() + seconds
    while not done() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)
    assert done()


# ------------------------------------------------------------------ how long, from where
@pytest.mark.parametrize("percent,seconds,said", [
    (5, 100, ""), (50, 3, ""), (100, 60, ""), (50, 20, "less than a minute left"), (50, 60, "about 1 minute left"),
    (25, 60, "about 3 minutes left"), (10, 1200, "more than an hour left")])
def test_time_that_is_left(percent, seconds, said, monkeypatch):
    monkeypatch.setattr(helper, "_", lambda text: text)
    monkeypatch.setattr(helper, "amount", lambda n, one, many: one if n == 1 else many.format(n=n))
    assert helper.left(percent, seconds) == said


def test_servers_that_did_not_answer():
    said = ["Hit:1 http://deb.debian.org/debian trixie InRelease", "Get:2 https://example.org/a x [3 kB]", "Ign:3 https://gone.example/b InRelease",
            "Err:4 https://gone.example/b InRelease", "Err:5 https://gone.example/c InRelease", "Reading package lists..."]
    assert helper.sources(said) == (2, ["gone.example"])
    assert helper.sources([]) == (0, [])


# ------------------------------------------------------------------ history
LOG = """
Start-Date: 2026-12-20  10:00:00
Commandline: apt-get install vlc
Install: vlc:amd64 (3.0.21-1), vlc-data:amd64 (3.0.21-1, automatic)
End-Date: 2026-12-20  10:00:30

Start-Date: 2026-12-21  09:00:00
Commandline: /usr/bin/unattended-upgrade
Upgrade: libssl3t64:amd64 (3.5.1-1, 3.5.1-1+deb13u1), openssl:amd64 (3.5.1-1, 3.5.1-1+deb13u1)
End-Date: 2026-12-21  09:00:20

Start-Date: 2026-12-22  12:00:00
Commandline: apt-get -y -q --no-download --fix-broken install novaos-3
Install: novaos-3:amd64 (0.1.1.140)
Upgrade: novaos-apps:amd64 (0.1.1.102, 0.1.1.140)
End-Date: 2026-12-22  12:02:00

Start-Date: 2026-12-22  12:03:00
Commandline: apt-get -y -q --no-download --ignore-missing --fix-broken full-upgrade
Upgrade: libc6:amd64 (2.41-1, 2.41-2), tzdata:amd64 (2026a, 2026b)
End-Date: 2026-12-22  12:05:00

Start-Date: 2026-12-23  08:00:00
Commandline: apt-get full-upgrade
Upgrade: novaos-apps:amd64 (0.1.1.140, 0.1.1.141)
Error: Sub-process /usr/bin/dpkg returned an error code (1)
End-Date: 2026-12-23  08:00:10

Start-Date: 2026-12-24  08:00:00
Commandline: apt-get -y remove novaos-4 novaos-neo
Remove: novaos-4:amd64 (0.1.1.150), novaos-neo:amd64 (1.0)
End-Date: 2026-12-24  08:00:30
"""


def test_history_of_the_system(monkeypatch):
    monkeypatch.setattr(history, "_", lambda text: text)
    monkeypatch.setattr(history, "amount", lambda n, one, many: one if n == 1 else many.format(n=n))
    found = history.system(LOG)
    assert [(e["title"], e["text"], e["big"], e["failed"]) for e in found] == [
        ("Went back from NovaOS 4", "", False, False),
        ("NovaOS 0.1.1.141", "Not everything could be installed.", False, True),
        ("NovaOS 3 installed", "4 parts of the system", True, False),       # both steps of the restart are one update
        ("Security updates", "libssl3t64, openssl", False, False)]          # an app that was installed is no update
    assert history.system("") == [] and history.system("Start-Date: nonsense\nUpgrade: a:all (1, 2)") == []


def test_old_logs_come_first(tmp_path):
    (tmp_path / "new").write_text("new")
    with gzip.open(tmp_path / "old.gz", "wt") as fh:
        fh.write("old")
    assert history.read_logs((str(tmp_path / "new"), str(tmp_path / "old.gz"), str(tmp_path / "missing"))) == "old\n\nnew"


def test_history_of_the_apps(tmp_path, monkeypatch):
    path = str(tmp_path / "state" / "apps.json")
    monkeypatch.setattr(history, "APPS", path)
    monkeypatch.setattr(history, "LOGS", ())
    assert history.apps() == []
    for i in range(90):
        history.remember([{"id": f"org.example.A{i}", "title": f"App {i}", "version": "1", "time": NOW + i, "icon": "/x.png", "theme": "t"}])
    assert len(history.apps()) == 80 and history.apps()[0]["title"] == "App 89"
    line = history.timeline(NOW + 100)[0]
    assert (line["title"], line["app"], line["failed"]) == ("App 89", "/x.png,t,org.example.A89", False)
    for broken in ("", "{", '{"a": 1}', '[1, null, {"title": "x"}]'):
        (tmp_path / "state" / "apps.json").write_text(broken)
        assert history.apps() == []


def test_days(monkeypatch):
    monkeypatch.setattr(history, "_", lambda text: text)
    assert [history.day(NOW - d * 86400, NOW) for d in (0, 1, 3)] == ["Today", "Yesterday", "3 days ago"]
    assert re.fullmatch(r"\d\d/\d\d/\d{4}", history.day(NOW - 40 * 86400, NOW))
    assert re.fullmatch(r"\d\d/\d\d/\d{4}", history.day(NOW + 5 * 86400, NOW))      # the next search is in the future
    assert history.moment(None) == "never" and history.moment(NOW, NOW).startswith("Today, ")


# ------------------------------------------------------------------ what is in an update
@pytest.mark.parametrize("package,area", [
    ("linux-image-6.12.60+deb13-amd64", "kernel"), ("firmware-iwlwifi", "kernel"), ("novaos-apps", "novaos"), ("firefox-esr", "browser"),
    ("firefox-esr-l10n-de", "browser"), ("libgl1-mesa-dri", "graphics"), ("mesa-vulkan-drivers", "graphics"), ("libglib2.0-0t64", "base"),
    ("plasma-workspace", "desktop"), ("libkf6coreaddons6", "desktop"), ("pipewire", "sound"), ("network-manager", "network"),
    ("libreoffice-core", "office"), ("cups", "print"), ("vlc", "media"), ("openssl", "safety"), ("libc6", "base"), ("tzdata", "more")])
def test_areas(package, area):
    assert areas.area(package) == area


def test_restart_only_when_it_is_needed():
    for one in ("linux-image-6.12.60+deb13-amd64", "libc6", "plasma-workspace", "novaos-4", "novaos-desktop", "novaos-base"):
        assert areas.needs_restart(["firefox-esr", one]), one
    assert not areas.needs_restart(["firefox-esr", "novaos-apps", "novaos-browser", "novaos-neo", "vlc", "tzdata", "libreoffice-core"])
    assert not areas.needs_restart([])


def test_summary():
    found = areas.summary(["libc6", "novaos-apps", "firefox-esr", "novaos-4", "tzdata"])
    assert [(a["key"], a["count"]) for a in found] == [("novaos", 2), ("browser", 1), ("base", 1), ("more", 1)]
    assert all(a["title"] and a["icon"] for a in found) and set(areas.names()) == {a[0] for a in areas.AREAS} | {"more"}


SHOW = """Package: novaos-apps
Version: 0.1.1.150
Architecture: all
Size: 1000
Description-en: NovaOS system applications
 more
Nova-News: Neues eins
 Neues zwei
Nova-News-En: News one
 News two

Package: libc6
Version: 1:2.41-2
Architecture: amd64
Size: 500
Description: GNU C Library
"""


def test_size_of_what_is_still_to_load(tmp_path, monkeypatch):
    monkeypatch.setattr(system, "output", lambda *cmd, **kw: SHOW)
    packages = [{"name": "novaos-apps", "new": "0.1.1.150"}, {"name": "libc6:amd64", "new": "1:2.41-2"}]
    assert system.details(packages, str(tmp_path)) == 1500
    assert [p["about"] for p in packages] == ["NovaOS system applications", "GNU C Library"]
    (tmp_path / "libc6_1%3a2.41-2_amd64.deb").write_text("")
    assert system.details(packages, str(tmp_path)) == 1000
    assert system.details([], str(tmp_path)) == 0
    monkeypatch.setattr(system.editions, "german", lambda: True)
    assert system.news() == ["Neues eins", "Neues zwei"]
    monkeypatch.setattr(system.editions, "german", lambda: False)
    assert system.news() == ["News one", "News two"]


@pytest.mark.parametrize("packages,prepared,reboot,want", [
    ([], None, False, "fresh"), ([], None, True, "restart"), ([1], None, False, "found"), ([1], None, True, "found"),
    ([1], {"count": 1}, False, "ready"), ([1], {"count": 1}, True, "ready")])
def test_state(packages, prepared, reboot, want):
    assert system.state(packages, prepared, reboot) == want


def test_what_was_installed_in_the_meantime_does_not_wait(monkeypatch):
    """Updating Nova Browser on the page of the apps can bring the rest of NovaOS along."""
    for name, value in (("waiting", lambda: []), ("output", lambda *c, **k: ""), ("edition_card", lambda e: {}), ("is_live_session", lambda: False)):
        monkeypatch.setattr(system, name, value)
    monkeypatch.setattr(system.apt, "reboot_required", lambda: True)
    monkeypatch.setattr(system.scheduled, "last_result", lambda: {"ok": False})
    for prepared, state in (({"count": 3}, "restart"), ({"count": 1, "install": ["novaos-5"], "title": "NovaOS 5"}, "ready"), ({"count": 1, "apps": ["x"]}, "ready")):
        monkeypatch.setattr(system.scheduled, "pending", lambda prepared=prepared: prepared)
        found = system.Updates.read(types.SimpleNamespace(_lists=lambda: NOW, _problem=""))
        assert found["state"] == state and not found["failed"]
        assert set(found) | {"ready"} == set(system.Updates.empty(None))


# ------------------------------------------------------------------ the apps
def flat(ref, title="", version="1.0", scope="system"):
    return types.SimpleNamespace(ref=ref, name=ref.split("/")[1], title=title, version=version, scope=scope)


NEWS = "<p>This version:</p><ul><li>First &amp; best</li><li>Second <em>thing</em></li></ul>"


def test_rows():
    updates = [flat("app/org.b/x86_64/stable", "Beta"), flat("app/org.a/x86_64/stable", "alpha", "2.0"), flat("runtime/org.r/x86_64/1"),
               flat("runtime/org.s/x86_64/1", scope="user")]
    infos = {"org.b": types.SimpleNamespace(version="1.1", release_timestamp=int(NOW), release_notes=NEWS, icon_path="/b.png"),
             "org.a": types.SimpleNamespace(version="2.0", release_timestamp=0, release_notes="", icon_path=None)}
    a, b, blocks = apps.rows(updates, infos, {"app/org.b/x86_64/stable": 5_000_000})
    assert (a["title"], a["old"], a["new"], a["date"], a["size"], a["short"]) == ("alpha", "2.0", "", "", "", "")   # the catalog knows no newer one
    assert (b["new"], b["icon"], b["short"], b["refs"]) == ("1.1", "/b.png", "First & best  ·  Second thing", ["app/org.b/x86_64/stable"])
    assert "MB" in b["size"] and b["date"]
    assert blocks["id"] == apps.BLOCKS and blocks["scopes"] == {"runtime/org.r/x86_64/1": "system", "runtime/org.s/x86_64/1": "user"}
    assert apps.rows([], {}, {}) == []
    keys = set(a)
    assert keys == set(b) and keys <= set(blocks) and set(apps.nova_rows()[0] if apps.nova_rows() else keys) == keys


@pytest.mark.parametrize("html,plain", [("", ""), ("<p>One.</p><p>Two.</p>", "One.  ·  Two."), ("Just text", "Just text"), (NEWS, "First & best  ·  Second thing")])
def test_news_in_one_line(html, plain):
    assert apps.short(html) == plain


def test_icon_of_an_app(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    base = tmp_path / ".local/share/flatpak/exports/share/icons/hicolor"
    assert apps.picture("org.a", "user") == ""
    for size, name in (("64x64", "org.a.png"), ("128x128", "org.a.png"), ("256x256", "org.b.png"), ("scalable", "org.b.svg")):
        os.makedirs(base / size / "apps", exist_ok=True)
        (base / size / "apps" / name).write_text("")
    assert apps.picture("org.a", "user").endswith("128x128/apps/org.a.png")
    assert apps.picture("org.b", "user").endswith("scalable/apps/org.b.svg")


@pytest.mark.parametrize("said,yes", [("u 1\n", True), ("u 3\n", True), ("u 2\n", False), ("u 4\n", False), ("", False)])
def test_internet_of_a_phone(said, yes, monkeypatch):
    monkeypatch.setattr(apps, "output", lambda *cmd, **kw: said)
    assert apps.metered() is yes


class Store:
    """Stands in for Flatpak."""

    def __init__(self, updates, bad=()):
        self.updates, self.bad, self.done = updates, bad, []

    def list_updates(self):
        return [u for u in self.updates if u.ref not in self.done]

    def appstream_dir(self, scope):
        return "/missing"

    def update_appstream(self, scope):
        return True

    def has_remote(self, scope):
        return True

    def remote_details(self, ref, scope):
        return types.SimpleNamespace(download_size=1000)

    def update(self, refs, scope, progress=None):
        if progress:
            progress(40, "Downloading")
        if set(refs) & set(self.bad):
            raise RuntimeError("no space")
        self.done += refs


@pytest.fixture
def mine(tmp_path, monkeypatch):
    """Own settings and an own history."""
    conf = QSettings(str(tmp_path / "conf.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(apps, "settings", lambda: conf)
    monkeypatch.setattr(history, "APPS", str(tmp_path / "apps.json"))
    monkeypatch.setattr(apps, "metered", lambda: False)
    monkeypatch.setattr(apps, "nova_rows", lambda: [])
    return conf


def test_apps_by_themselves(mine, monkeypatch):
    store = Store([flat("app/org.a/x86_64/stable", "Alpha"), flat("app/org.b/x86_64/stable", "Beta"), flat("runtime/org.r/x86_64/1")],
                  bad=["app/org.b/x86_64/stable"])
    monkeypatch.setattr(apps, "backend", lambda: store)
    monkeypatch.setattr(apps, "metered", lambda: True)
    assert apps.background(NOW) == [] and not store.done              # over the internet of a phone: nothing
    monkeypatch.setattr(apps, "metered", lambda: False)
    assert apps.background(NOW) == ["Alpha"]                           # Beta fails and does not stop the others
    assert store.done == ["app/org.a/x86_64/stable", "runtime/org.r/x86_64/1"]
    assert [(e["id"], e["auto"]) for e in history.apps()] == [("org.a", True)]
    store.done.clear()
    assert apps.background(NOW + 3600) == []                           # once a day
    mine.setValue("auto_apps", False)
    assert apps.background(NOW + 2 * 86400) == []
    mine.setValue("auto_apps", True)
    assert apps.background(NOW + 2 * 86400) == ["Alpha"]
    monkeypatch.setattr(apps, "backend", lambda: None)
    assert apps.background(NOW + 9 * 86400) == []


def test_apps_one_after_the_other(qt, mine, monkeypatch):
    store = Store([flat("app/org.a/x86_64/stable", "Alpha"), flat("app/org.b/x86_64/stable", "Beta", scope="user"), flat("runtime/org.r/x86_64/1")],
                  bad=["app/org.b/x86_64/stable"])
    monkeypatch.setattr(apps, "backend", lambda: store)
    part, ended = apps.AppUpdates(), []
    part.finished.connect(lambda good, bad: ended.append((good, bad)))
    part.refresh()
    until(qt, lambda: part.data["ready"])
    assert part.data["count"] == 2 and len(part.data["updates"]) == 3
    part.update("missing")
    assert not part.busy
    part.updateAll()
    assert part.jobs["org.a"]["state"] == "run" and part.jobs["org.b"]["state"] == "wait" and part.busy
    part.forget(apps.BLOCKS)
    assert apps.BLOCKS not in part.jobs
    until(qt, lambda: ended)
    assert ended == [(1, 1)] and part.jobs["org.a"]["state"] == "done"
    assert part.jobs["org.b"] == {"state": "failed", "percent": 0, "text": "no space"}
    store.bad = ()
    part.update("org.b")                                               # try again
    until(qt, lambda: len(ended) == 2)
    assert ended[1] == (1, 0) and store.done == ["app/org.a/x86_64/stable", "app/org.b/x86_64/stable"]
    until(qt, lambda: len(history.apps()) == 2)
    part.tidy()
    until(qt, lambda: part.data["count"] == 0)
    assert part.jobs == {}


# ------------------------------------------------------------------ the helper
def fake_pkexec(tmp_path, body):
    path = tmp_path / "pkexec"
    path.write_text("#!/bin/sh\necho \"$@\" >> " + str(tmp_path / "asked") + "\n" + body)
    path.chmod(0o755)
    return str(path)


@pytest.mark.parametrize("args,asked", [
    (["refresh"], "/usr/libexec/novaos/nova-update-now search"), (["prepare"], "/usr/libexec/novaos/nova-update-now prepare"),
    (["upgrade"], "/usr/libexec/novaos/nova-update-now install"), (["edition", "5"], "/usr/libexec/novaos/nova-apt-helper edition 5"),
    (["leave", "4"], "/usr/libexec/novaos/nova-apt-helper leave 4"), (["install", "novaos-browser"], "/usr/libexec/novaos/nova-apt-helper install novaos-browser")])
def test_password_only_where_there_is_something_to_choose(qt, tmp_path, monkeypatch, args, asked):
    monkeypatch.setattr(helper.apt, "PKEXEC", fake_pkexec(tmp_path, "echo 'LOG x'\necho 'PROGRESS 40 Download: Retrieving file 1 of 2'\necho 'PROGRESS 100 Done'\necho DONE\n"))
    h, done, seen = helper.Helper(), [], []
    h.changed.connect(lambda: seen.append(h.job.get("percent")))
    assert h.run("load", args, done.append) and h.busy
    assert not h.run("load", args, done.append)                       # one at a time
    until(qt, lambda: done)
    assert done == [True] and h.job == {} and not h.busy and h.log == ["x"] and h.errors == []
    assert 40 in seen and (tmp_path / "asked").read_text().strip() == asked


def test_helper_that_fails(qt, tmp_path, monkeypatch):
    h = helper.Helper()
    for body, errors in (("exit 126\n", 0), ("echo 'ERROR E: something'\nexit 100\n", 1), ("exit 3\n", 1)):
        done = []
        monkeypatch.setattr(helper.apt, "PKEXEC", fake_pkexec(tmp_path, body))
        h.run("install", ["upgrade"], done.append)
        until(qt, lambda: done)
        assert done == [False] and len(h.errors) == errors             # the closed password question is no error
    done = []
    monkeypatch.setattr(helper.apt, "PKEXEC", str(tmp_path / "missing"))
    h.run("install", ["upgrade"], done.append)
    until(qt, lambda: done)
    assert done == [False] and not h.busy


@pytest.fixture
def now(tmp_path):
    """nova-update-now with its own folders."""
    text = open(f"{NOVA4}/usr/libexec/novaos/nova-update-now", encoding="utf-8").read()
    os.makedirs(tmp_path / "updates")
    said = tmp_path / "helper"
    said.write_text(f"#!/bin/sh\necho \"$@\" >> {tmp_path}/said\n")
    said.chmod(0o755)
    text = text.replace("/usr/libexec/novaos/nova-apt-helper", str(said)).replace("/var/lib/novaos/updates", str(tmp_path / "updates"))
    script = tmp_path / "now"
    script.write_text(text.replace("/system-update", str(tmp_path / "system-update")))
    return lambda *args: subprocess.run(["sh", str(script), *args], capture_output=True, text=True).returncode


def test_update_now_offers_no_choice(now, tmp_path):
    assert [now(a) for a in ("search", "prepare", "install")] == [0, 0, 0]
    assert (tmp_path / "said").read_text().split() == ["refresh", "prepare", "upgrade"]
    for wrong in ((), ("search", "x"), ("edition",), ("remove",), ("install;reboot",), ("--help",)):
        assert now(*wrong) == 2, wrong
    assert (tmp_path / "said").read_text().split() == ["refresh", "prepare", "upgrade"]


def test_restart_off_and_later(now, tmp_path):
    prepared, link, off = tmp_path / "updates/prepared", tmp_path / "system-update", tmp_path / "updates/then-off"
    assert now("restart") == 0 and not os.path.lexists(link)           # nothing waits
    prepared.write_text("{}")
    assert now("restart") == 0 and os.readlink(link) == str(prepared) and not off.exists()
    assert now("off") == 0 and off.exists() and link.exists()
    assert now("later") == 0 and not off.exists() and not os.path.lexists(link) and prepared.exists()
    os.symlink("/elsewhere", link)                                     # e.g. fwupd: stays as it is
    assert now("later") == 0 and os.readlink(link) == "/elsewhere"
    assert now("restart") == 0 and os.readlink(link) == "/elsewhere"


@pytest.mark.parametrize("wish,first,question,last", [
    ("update-restart", "restart", "org.kde.Shutdown.logoutAndReboot", "reboot"), ("update-off", "off", "org.kde.Shutdown.logoutAndReboot", "reboot"),
    ("restart", "later", "org.kde.LogoutPrompt.promptReboot", "reboot"), ("off", "later", "org.kde.LogoutPrompt.promptShutDown", "poweroff")])
@pytest.mark.parametrize("answers,waiting", [(True, True), (False, True), (True, False)])
def test_power(tmp_path, wish, first, question, last, answers, waiting):
    for name, code in (("pkexec", 0), ("dbus-send", int(not answers)), ("systemctl", 0)):
        tool = tmp_path / name
        tool.write_text(f"#!/bin/sh\necho {name} \"$@\" >> {tmp_path}/said\nexit {code}\n")
        tool.chmod(0o755)
    text = open(f"{NOVA4}/usr/libexec/novaos/nova-power", encoding="utf-8").read().replace("/var/lib/novaos/updates", str(tmp_path))
    if waiting:
        (tmp_path / "prepared").write_text("{}")
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}")
    assert subprocess.run(["sh", "-c", text, "nova-power", wish], env=env).returncode == 0
    said = (tmp_path / "said").read_text().splitlines()
    if waiting:
        assert said.pop(0) == "pkexec /usr/libexec/novaos/nova-update-now " + first
    assert said[0].startswith("dbus-send --session") and said[0].endswith(question)
    assert said[1:] == ([] if answers else ["systemctl " + last])      # the desktop does not answer
    assert subprocess.run(["sh", "-c", text, "nova-power", "x"], env=env, capture_output=True).returncode == 2


def test_no_password_only_for_the_person_in_front_of_the_pc():
    tree = ET.parse(f"{NOVA4}/usr/share/polkit-1/actions/org.novaos.updates.now.policy")
    action, = tree.findall("action")
    assert action.get("id") == "org.novaos.updates.now"
    assert {e.tag: e.text for e in action.find("defaults")} == {"allow_any": "auth_admin", "allow_inactive": "auth_admin", "allow_active": "yes"}
    path = action.findtext("annotate")
    assert path == helper.NOW and os.access(NOVA4 + path, os.X_OK) and os.access(NOVA4 + system.POWER, os.X_OK)
    other = open(os.path.join(ROOT, "src/data/polkit/org.novaos.updates.policy"), encoding="utf-8").read() \
        if os.path.exists(os.path.join(ROOT, "src/data/polkit/org.novaos.updates.policy")) else ""
    assert "<allow_active>yes" not in other


# ------------------------------------------------------------------ in the background
@pytest.fixture
def state(tmp_path, monkeypatch):
    d = tmp_path / "updates"
    for name, path in (("STATE_DIR", d), ("PREPARED", d / "prepared"), ("LAST_CHECK", d / "last-check"), ("LAST_RESULT", d / "last-result"),
                       ("THEN_OFF", d / "then-off"), ("SYSTEM_UPDATE", tmp_path / "system-update"), ("CONF", tmp_path / "updates.conf")):
        monkeypatch.setattr(scheduled, name, str(path))
    (tmp_path / "updates.conf").write_text("FLATPAK=no\n")
    return tmp_path


def fake_apt(monkeypatch, packages):
    """apt-get that knows these packages; returns the commands."""
    ran = []

    def run(cmd, **_kw):
        ran.append(cmd)
        text = "".join(f"Inst {p} [1] (2 NovaOS [all])\n" for p in packages) if "-s" in cmd else ""
        return subprocess.CompletedProcess(cmd, 0, text)
    monkeypatch.setattr(scheduled.subprocess, "run", run)
    monkeypatch.setattr(scheduled, "_apt_loading", lambda args, report: report(50, "Download: Retrieving file 1 of 2") or run(["apt-get", *args]))
    return ran


def test_search_again_while_updates_wait(state, monkeypatch, capsys):
    ran = fake_apt(monkeypatch, ["libc6"])
    assert scheduled.check(force=True, with_apps=False) == 0 and scheduled.pending()["count"] == 1
    ran.clear()
    assert scheduled.check(force=True) == 0 and not ran                # what waits, waits: the timer does not load it again
    capsys.readouterr()
    fake_apt(monkeypatch, ["libc6", "tzdata"])
    assert scheduled.check(force=True, again=True, with_apps=False, progress=True) == 0
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith("PROGRESS")]
    assert said[0] == "PROGRESS 2 Refreshing package lists" and "PROGRESS 51 Download: Retrieving file 1 of 2" in said
    assert scheduled.pending()["count"] == 2 and os.path.lexists(scheduled.SYSTEM_UPDATE)
    fake_apt(monkeypatch, [])                                          # installed by another program in the meantime
    assert scheduled.check(force=True, again=True, with_apps=False) == 0
    assert scheduled.pending() is None and not os.path.lexists(scheduled.SYSTEM_UPDATE)


def test_an_ordered_novaos_stays_ordered(state, monkeypatch):
    ran = fake_apt(monkeypatch, ["novaos-5"])
    assert scheduled.check(force=True, install=["novaos-5"], title="NovaOS 5") == 0
    assert scheduled.check(force=True, again=True, with_apps=False) == 0
    assert (scheduled.pending()["install"], scheduled.pending()["title"]) == (["novaos-5"], "NovaOS 5")
    assert sum("install" in c and "--download-only" in c for c in ran) == 2


@pytest.mark.parametrize("left,info,want", [
    ([], {"packages": [{}, {}]}, None), (["libc6"], {"packages": [{}, {}]}, 1), ([], {"packages": [{}], "apps": ["org.a"]}, 1),
    (["libc6"], {"packages": [{}], "apps": ["org.a"]}, 7),             # nothing has changed
    ([], {"packages": [{}], "install": ["novaos-5"]}, 7)])
def test_what_is_installed_does_not_wait_any_more(state, monkeypatch, left, info, want):
    fake_apt(monkeypatch, left)
    scheduled.tidy_prepared()                                          # nothing waits: nothing happens
    scheduled.write_json(scheduled.PREPARED, {"count": 7, **info})
    scheduled.link_system_update()
    scheduled.tidy_prepared()
    assert (scheduled.pending() or {}).get("count") == want
    assert os.path.lexists(scheduled.SYSTEM_UPDATE) is (want is not None)


@pytest.mark.parametrize("off", [True, False])
def test_install_and_switch_off(state, monkeypatch, off):
    steps = []
    monkeypatch.setattr(scheduled, "_run", lambda cmd: 0)
    monkeypatch.setattr(scheduled, "_apt_with_progress", lambda args, *_a: 0)
    monkeypatch.setattr(scheduled.subprocess, "run", lambda cmd, **_kw: steps.append(" ".join(cmd)))
    monkeypatch.setattr(scheduled.time, "sleep", lambda s: None)
    monkeypatch.setattr(scheduled.shutil, "which", lambda name: None)
    scheduled.write_json(scheduled.PREPARED, {"count": 1})
    if off:
        open(scheduled.THEN_OFF, "w").close()
    assert scheduled.install_offline() == 0
    assert steps == ["systemctl poweroff --no-block" if off else "systemctl reboot --no-block"]
    assert not os.path.exists(scheduled.THEN_OFF)                      # only this one time


# ------------------------------------------------------------------ the window
def test_no_part_hides_something_of_its_base():
    from novaos.kit import Part
    own = {"_data", "_todo", "_lock", "_busy", "_came", "_work", "_work_off", "_take", "do", "show", "refresh"}
    for part in (system.Updates, apps.AppUpdates, main.History):
        assert not own & set(vars(part)), part


@pytest.mark.parametrize("args,page", [([], ""), (["--page", "apps"], "apps"), (["--page=history"], "history"), (["--page", "x"], ""), (["--page"], ""), (["apps"], "")])
def test_page(args, page):
    assert main.page(args) == page


PACKAGES = [{"name": "novaos-apps", "old": "1", "new": "2", "origin": "", "security": False, "about": "NovaOS system applications"},
            {"name": "libssl3t64", "old": "1", "new": "2", "origin": "", "security": True, "about": "Secure Sockets Layer toolkit"}]
STATES = {
    "fresh": {"next": "Today"}, "found": {"count": 2, "packages": PACKAGES, "security": 1, "sizeText": "9 MB", "news": ["One", "Two"], "failed": True},
    "ready": {"count": 2, "title": "NovaOS 5"}, "restart": {"problem": "No connection"}, "live": {},
}
CARD = {"number": 5, "name": "NovaOS 5", "tagline": "Everything new", "points": ["a", "b"], "picture": ""}


@pytest.mark.alone
@pytest.mark.skipif(QT_VERSION < 0x060800, reason="NovaOS has Qt 6.8")
def test_every_page_opens_in_every_state(qt, mine, monkeypatch, tmp_path):
    from PyQt6 import sip

    from novaos import kit
    monkeypatch.setenv("HOME", str(tmp_path))
    given = {}
    monkeypatch.setattr(system.Updates, "read", lambda self: {**self.empty(), **given})
    monkeypatch.setattr(main.History, "read", lambda self: {"entries": [
        {"time": NOW, "title": "NovaOS 4 installed", "text": "9 parts", "failed": False, "big": True, "app": "", "day": "Today", "clock": "10:00"},
        {"time": NOW, "title": "Drawing", "text": "1.2", "failed": True, "big": False, "app": "/x,org.a", "day": "Yesterday", "clock": "11:00"}]})
    store = Store([flat("app/org.a/x86_64/stable", "Alpha"), flat("runtime/org.r/x86_64/1")])
    monkeypatch.setattr(apps, "backend", lambda: store)
    monkeypatch.setattr(apps, "catalog", lambda folder, names: {"org.a": types.SimpleNamespace(
        version="2", release_timestamp=int(NOW), release_notes=NEWS * 4, icon_path=None)})
    history.remember([{"id": "org.b", "title": "Beta", "version": "3", "time": NOW, "auto": True}])
    said = []
    before = qInstallMessageHandler(lambda kind, where, text: said.append(text))
    try:
        made = main.parts()
        window = kit.Window(qt, main.QML, made)
        assert window.root is not None, said
        main.connect(window)
        updates = made["Updates"]

        def look(times=12):
            for _ in range(times):
                qt.processEvents()

        for name in main.PAGES:
            window.root.open(name)
            look()
            assert window.root.property("page") == name
        until(qt, lambda: made["AppUpdates"].data["ready"] and made["Log"].data["ready"])
        window.root.open("system")
        for width in (1020, 600):
            window.root.setProperty("width", width)
            for state_, values in STATES.items():
                for card in ({}, CARD):
                    given.clear()
                    given.update(state=state_, card=card, checked="Today, 10:00", name="NovaOS 4 Beta", code="Quasar", build="1", here=["x"],
                                 edition=4, days=5, areas=areas.summary([p["name"] for p in values.get("packages", [])]), **values)
                    updates.refresh()
                    until(qt, lambda: updates.data["state"] == state_ and updates.data["card"] == card)
                    look()
            for kind in ("search", "load", "install", "edition", "leave", "set"):
                for percent in (-1, 0, 55, 100):
                    updates.helper._show(kind=kind, percent=percent, text="Loading", left="about 1 minute left")
                    look(4)
            updates.helper._job = {}
            updates.helper.changed.emit()
        window.root.open("apps")
        look()
        made["AppUpdates"].updateAll()
        until(qt, lambda: not made["AppUpdates"].busy)
        look()
        assert made["AppUpdates"].jobs["org.a"]["state"] == "done"
        kit.QThreadPool.globalInstance().waitForDone(5000)
        qt.processEvents()
        window.root.close()
        qt.removeTranslator(window.texts)
        sip.delete(window.engine)
    finally:
        qInstallMessageHandler(before)
    bad = [t for t in said if re.search(r"\.qml|QML|Error|undefined|assign", t)]
    assert not bad, "\n".join(bad)


def test_the_window_stays_until_the_work_is_done(qt, monkeypatch):
    """Closed while something is installed: it is hidden, a message says so, and it comes back only with a reason."""
    shown, said = [], []
    updates = types.SimpleNamespace(installing=True, finished=types.SimpleNamespace(connect=lambda f: said.append(f)))
    own = types.SimpleNamespace(busy=False, finished=types.SimpleNamespace(connect=lambda f: said.append(f)))
    window = types.SimpleNamespace(parts={"Updates": updates, "AppUpdates": own, "Log": types.SimpleNamespace(refresh=lambda: None)},
                                   root=types.SimpleNamespace(isVisible=lambda: False),
                                   system=types.SimpleNamespace(going_on=None, back=lambda show: shown.append(show)))
    monkeypatch.setattr(main, "notify", lambda title, text, icon: said.append(title))
    main.connect(window)
    system_done, apps_done = said[:2]
    del said[:]
    assert window.system.going_on()[0]
    updates.installing = False
    assert window.system.going_on() is None
    system_done("load", True)
    assert shown == [True] and len(said) == 1                          # ready: the choice to restart is in the window
    system_done("install", True)
    assert shown == [True, False] and len(said) == 2
    system_done("install", False)
    apps_done(2, 0)
    apps_done(1, 1)
    assert shown == [True, False, True, False, True] and len(said) == 3


# ------------------------------------------------------------------ in the packages
def test_the_package_says_what_is_new():
    build = open(os.path.join(ROOT, "packages/novaos-apps/build.sh"), encoding="utf-8").read()
    code = re.search(r"<<'EOT'\n(.*?)\nEOT\n", build, re.S)[1]
    out = subprocess.run(["python3", "-", os.path.join(ROOT, "src/data/whatsnew-pc.txt")], input=code, capture_output=True, text=True, check=True).stdout
    from novaos.store.system_apps import parse_fields

    fields = parse_fields(out)
    german, english = fields["Nova-News"].splitlines(), fields["Nova-News-En"].splitlines()
    assert 1 <= len(german) == len(english) <= 8 and not any("|" in line for line in german + english)
    assert "control.more" in open(os.path.join(ROOT, "tools/build-debs.sh"), encoding="utf-8").read()


def test_timer_of_the_apps():
    folder = f"{NOVA4}/usr/lib/systemd/user"
    link = f"{folder}/timers.target.wants/nova-app-updates.timer"
    assert os.path.islink(link) and os.path.exists(link)
    service = open(f"{folder}/nova-app-updates.service", encoding="utf-8").read()
    assert "ExecStart=/usr/bin/nova-updates --apps\n" in service and "ConditionUser=!@system" in service


@pytest.mark.parametrize("nova4", [True, False])
def test_the_store_leads_to_the_update_center(monkeypatch, nova4):
    from novaos.store import main_window

    ran, went = [], []
    monkeypatch.setattr(main_window.importlib.util, "find_spec", lambda name: nova4 or None)
    monkeypatch.setattr(main_window.subprocess, "Popen", lambda cmd, **kw: ran.append(cmd))
    monkeypatch.setattr(main_window.QTimer, "singleShot", lambda ms, then: then())
    line = lambda key: types.SimpleNamespace(data=lambda role: key)  # noqa: E731
    before = line("home")
    window = types.SimpleNamespace(c=types.SimpleNamespace(catalog=[1]), search=types.SimpleNamespace(text=lambda: ""), updates_page="page",
                                   nav=types.SimpleNamespace(setCurrentItem=went.append), _fill_updates=lambda: went.append("fill"),
                                   _set_page=went.append)
    window._updates_elsewhere = lambda prev: main_window.StoreWindow._updates_elsewhere(window, prev)
    main_window.StoreWindow._nav_changed(window, line("updates"), before)
    assert ran == ([["nova-updates", "--page", "apps"]] if nova4 else [])
    assert went == ([before] if nova4 else ["fill", "page"])
