"""Closing the window of a Nova app: a clean end, and an installation is never cut off."""
import glob
import os
import shutil
import subprocess
import sys
import time

import pytest

pytest.importorskip("PyQt6.QtWidgets")

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
HELPER = os.path.join(SRC, "data", "libexec", "nova-apt-helper")


@pytest.fixture
def start(tmp_path):
    """Runs Python code with an own home folder and with stand-ins for notify-send and pkexec."""
    for folder in ("run", "bin"):
        (tmp_path / folder).mkdir(mode=0o700)
    tool(tmp_path / "bin" / "notify-send", f'echo "$@" >> {tmp_path}/messages')
    env = {**os.environ, "HOME": str(tmp_path), "XDG_CONFIG_HOME": str(tmp_path / "config"),
           "XDG_CACHE_HOME": str(tmp_path / "cache"), "XDG_RUNTIME_DIR": str(tmp_path / "run"), "LANGUAGE": "de",
           "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": SRC, "PYTHONDONTWRITEBYTECODE": "1",
           "PATH": f"{tmp_path}/bin:/usr/bin:/bin"}
    running = []

    def run(code):
        running.append(subprocess.Popen([sys.executable, "-c", code], env=env, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True))
        return running[-1]

    yield run
    for p in running:
        p.kill()
        p.communicate()


def tool(path, text):
    path.write_text("#!/bin/sh\n" + text + "\n", encoding="utf-8")
    path.chmod(0o755)


def end(app):
    """Exit code, output and errors; the test display says that it cannot raise windows."""
    out, err = app.communicate(timeout=40)
    return app.returncode, out, "".join(line for line in err.splitlines(True) if "This plugin does not support" not in line)


def messages(tmp_path):
    path = tmp_path / "messages"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


# --------------------------------------------------------------------- a clean end
CLEAN_END = """
import sys, time
from PyQt6.QtCore import QSettings, QTimer
from PyQt6.QtWidgets import QLabel, QMainWindow
from novaos.common import app as nova
from novaos.store import worker

def main():
    app = nova.create_app("org.novaos.Test{n}", "Test", "novaos")
    assert not nova.already_open("org.novaos.Test{n}")
    win = QMainWindow()
    label = QLabel("x")
    win.setCentralWidget(label)
    nova.only_window("org.novaos.Test{n}", win)
    win.show()

    def work(number, progress):
        for i in range(8):
            time.sleep(.05)
            progress(i, "x")
        open("{tmp}/cache-{n}-" + str(number), "w").write("complete")
    for number in range(3):
        worker.run(work, number, with_progress=True, on_progress=lambda p, t: label.setText(t),
                   on_done=lambda r: label.setText("done"))
    settings = QSettings("NovaOS", "test-{n}")

    def close():
        settings.setValue("tour", 3)
        win.close()
    QTimer.singleShot(150, close)
    return nova.run(app)

sys.exit(main())
"""


def test_clean_end(start, tmp_path):
    """Nova Store and Nova Disk crashed each time after their window was closed, others now and then."""
    apps = [start(CLEAN_END.format(tmp=tmp_path, n=n)) for n in range(4)]
    for n, app in enumerate(apps):
        assert end(app) == (0, "", ""), n
        assert "tour=3" in (tmp_path / "config" / "NovaOS" / f"test-{n}.conf").read_text()
        written = sorted(glob.glob(f"{tmp_path}/cache-{n}-*"))
        assert written and all(open(path).read() == "complete" for path in written)
    assert not [f for f in os.listdir(tmp_path / "run") if f.startswith("org.novaos") and not f.endswith(".lock")]


def test_all_apps_end_cleanly():
    apps = [p for p in glob.glob(os.path.join(SRC, "novaos", "*", "main.py")) if "create_app(" in open(p, encoding="utf-8").read()]
    assert len(apps) >= 11
    for path in apps:
        with open(path, encoding="utf-8") as fh:
            code = fh.read()
        assert "return run(app)" in code and "app.exec()" not in code, path


# --------------------------------------------------------------------- Nova Updates
UPDATES = """
import sys
from PyQt6.QtCore import QTimer
from novaos.common import app as nova
from novaos.updates import main as um
um.apt.PKEXEC = um.apt.HELPER = "{tmp}/pkexec"
um.apt.reboot_required = lambda: {restart}
um.UpdatesWindow.check_local = lambda self: None
um.UpdatesWindow.ask_restart = lambda self: (print("restart?", self.isVisible(), flush=True), self.close())
app = nova.create_app("org.novaos.Updates", "Nova Updates", "nova-updates")
win = um.UpdatesWindow()
win.pkg_updates = [1]
win.show()

def step():
    if {when}:
        timer.stop()
        win.close()
        print("visible", win.isVisible(), flush=True)
timer = QTimer()
timer.timeout.connect(step)
timer.start(20)
win.install_all()
sys.exit(nova.run(app))
"""
INSTALL = """echo "PROGRESS 1 Refreshing package lists"; sleep 1; echo "PROGRESS 100 Done"; echo DONE; touch {tmp}/installed"""


@pytest.mark.parametrize("restart", [True, False])
def test_updates_go_on_without_the_window(start, tmp_path, restart):
    tool(tmp_path / "pkexec", INSTALL.format(tmp=tmp_path))
    app = start(UPDATES.format(tmp=tmp_path, restart=restart, when="win.installing"))
    # it comes back with the question, or there is nothing left to do
    assert end(app) == (0, "visible False\n" + ("restart? True\n" if restart else ""), "")
    assert (tmp_path / "installed").exists()
    assert ["Die Installation läuft weiter" in m for m in messages(tmp_path)] == [True, False]
    assert "Updates installiert" in messages(tmp_path)[1]


def test_updates_ask_for_the_restart(start, tmp_path):
    """The usual way: the window stays open until everything is ready."""
    tool(tmp_path / "pkexec", INSTALL.format(tmp=tmp_path))
    assert end(start(UPDATES.format(tmp=tmp_path, restart=True, when="False"))) == (0, "restart? True\n", "")
    assert ["Updates installiert" in m for m in messages(tmp_path)] == [True]


def test_updates_closed_at_the_password(start, tmp_path):
    """Nothing has happened yet, so closing means no."""
    (tmp_path / "pkexec").write_text(f"#!{sys.executable}\nimport time\nopen('{tmp_path}/asked', 'w')\ntime.sleep(2)\n"
                                     f"open('{tmp_path}/installed', 'w')\n")
    (tmp_path / "pkexec").chmod(0o755)
    begin = time.monotonic()
    app = start(UPDATES.format(tmp=tmp_path, restart=True, when=f'__import__("os").path.exists("{tmp_path}/asked")'))
    assert end(app) == (0, "visible False\n", "")
    time.sleep(max(0, begin + 4.5 - time.monotonic()))
    assert not (tmp_path / "installed").exists() and not messages(tmp_path)


# --------------------------------------------------------------------- log out, restart, switch off
ROOT = os.path.dirname(SRC)
WAIT = os.path.join(ROOT, "packages", "novaos-desktop", "root", "etc", "xdg", "plasma-workspace", "shutdown", "novaos-wait.sh")
KSMSERVER = """
from PyQt6.QtCore import QCoreApplication, QObject, pyqtClassInfo, pyqtSlot
from PyQt6.QtDBus import QDBusAbstractAdaptor, QDBusConnection

@pyqtClassInfo("D-Bus Interface", "org.kde.KSMServerInterface")
class Server(QDBusAbstractAdaptor):
    @pyqtSlot(result=bool)
    def isShuttingDown(self):
        return {ends}

app = QCoreApplication([])
thing = QObject()
Server(thing)
bus = QDBusConnection.sessionBus()
assert bus.registerObject("/KSMServer", thing) and bus.registerService("org.kde.ksmserver")
open("{tmp}/ready", "w").close()
app.exec()
"""


@pytest.mark.parametrize("language, title", [("de", "Einen Moment noch"), ("en_US", "One moment")])
@pytest.mark.parametrize("busy", [0, 3])
def test_restart_waits_for_an_installation(tmp_path, language, title, busy):
    """Meanwhile systemd refuses to restart, but KDE Plasma asks only after it has closed the desktop: the
    screen stayed black for ever."""
    tool(tmp_path / "busctl", f"""echo "$@" >> {tmp_path}/asked
[ $(wc -l < {tmp_path}/asked) -gt {busy} ] && echo 's "sleep:handle-lid-switch"' || echo 's "sleep:shutdown"'""")
    tool(tmp_path / "sleep", f"echo slept >> {tmp_path}/slept")
    tool(tmp_path / "notify-send", f'echo "$@" >> {tmp_path}/messages')
    done = subprocess.run([WAIT], env={"PATH": f"{tmp_path}:/usr/bin:/bin", "LANGUAGE": language, "LANG": "C.UTF-8"},
                          timeout=20, capture_output=True, text=True)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    asked = (tmp_path / "asked").read_text().splitlines()
    assert len(asked) == busy + 1 and all(line.endswith("Manager BlockInhibited") for line in asked)
    assert (tmp_path / "slept").exists() == bool(busy)
    assert [title in m for m in messages(tmp_path)] == [True] * bool(busy)


def test_restart_does_not_wait_without_systemd(tmp_path):
    tool(tmp_path / "busctl", "echo 'Failed to connect to bus' >&2; exit 1")
    done = subprocess.run([WAIT], env={"PATH": f"{tmp_path}:/usr/bin:/bin"}, timeout=20, capture_output=True, text=True)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


@pytest.mark.skipif(not shutil.which("dbus-run-session"), reason="no D-Bus here")
@pytest.mark.parametrize("ends", [True, False, None])
def test_knows_that_the_desktop_is_being_closed(start, tmp_path, ends):
    """Asked over the real D-Bus; None: a desktop without this service."""
    (tmp_path / "server.py").write_text(KSMSERVER.format(ends=ends, tmp=tmp_path), encoding="utf-8")
    (tmp_path / "ask.py").write_text("from novaos.common import app as nova\nprint(nova._session_ends())", encoding="utf-8")
    server = "" if ends is None else (f"{sys.executable} {tmp_path}/server.py & s=$!; "
                                      f"until [ -e {tmp_path}/ready ]; do sleep .05; done; ")
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen"}
    done = subprocess.run(["dbus-run-session", "--", "sh", "-c", f"{server}{sys.executable} {tmp_path}/ask.py; kill $s"],
                          env=env, timeout=60, capture_output=True, text=True)
    assert done.stdout.strip() == str(bool(ends)), done.stderr


def test_updates_leave_when_the_desktop_is_closed(start, tmp_path):
    """No "carry on", and no window with a question that comes back for the blink of an eye."""
    tool(tmp_path / "pkexec", INSTALL.format(tmp=tmp_path))
    code = UPDATES.format(tmp=tmp_path, restart=True, when="win.installing")
    app = start(code.replace("win.install_all()", "nova._session_ends = lambda: True\nwin.install_all()"))
    assert end(app) == (0, "visible False\n", "")
    assert (tmp_path / "installed").exists()
    assert not ["läuft weiter" in m for m in messages(tmp_path) if "läuft weiter" in m]


def test_no_text_between_desktop_and_shutdown_screen():
    with open(os.path.join(SRC, "data", "systemd-system", "novaos-quiet-shutdown.service"), encoding="utf-8") as fh:
        unit = fh.read()
    assert "org.freedesktop.login1.Manager EnableWallMessages b false\n" in unit
    assert "\nExecStart=-/usr/bin/busctl " in unit and "\nWantedBy=graphical.target\n" in unit    # "-": never in the way
    for script, command in (("postinst", "enable"), ("prerm", "disable")):
        with open(os.path.join(ROOT, "packages", "novaos-apps", "DEBIAN", script), encoding="utf-8") as fh:
            assert any(f"systemctl {command} " in line and "novaos-quiet-shutdown.service" in line for line in fh)


# --------------------------------------------------------------------- Nova Store
STORE = """
import sys
from unittest.mock import MagicMock
from PyQt6.QtCore import QTimer
from novaos.common import app as nova
from novaos.store import main_window as sm
sm.QMessageBox = MagicMock()
sm.system_apps.load = lambda german: []
app = nova.create_app("org.novaos.Store", "Nova Store", "nova-store")
c = MagicMock(ratings_enabled=True, auto_update_check=True, scope="system", catalog=[], installed={{}}, updates=[],
              last_update_check=None, busy=True, ratings={{}})
c.app_for = lambda key: MagicMock() if key == "org.gimp.GIMP" else None
c.app_for("org.gimp.GIMP")
win = sm.StoreWindow(c)
win.show()

def finished(key, ok, message, busy):
    c.busy = busy
    win._done_while_closed(key, ok, message)
    win._op_finished(key, ok, message)
    print(key, "visible" if win.isVisible() else "closed", sm.QMessageBox.warning.call_count, flush=True)

QTimer.singleShot(100, win.close)
QTimer.singleShot(200, lambda: print("closed", not win.isVisible(), flush=True))
{steps}
QTimer.singleShot(8000, lambda: print("still running", flush=True) or app.exit(9))
sys.exit(nova.run(app))
"""


def test_store_goes_on_without_the_window(start, tmp_path):
    app = start(STORE.format(steps="QTimer.singleShot(300, lambda: finished('__all__', True, '', True))\n"
                                   "QTimer.singleShot(400, lambda: finished('__unused__', True, '', False))"))
    assert end(app) == (0, "closed True\n__all__ closed 0\n__unused__ closed 0\n", "")     # and then the program ends
    told = messages(tmp_path)
    assert len(told) == 3 and "Die Installation läuft weiter" in told[0]
    assert "Updates installiert" in told[1] and "Laufzeitumgebungen entfernt" in told[2]


def test_store_comes_back_when_something_failed(start, tmp_path):
    app = start(STORE.format(steps="QTimer.singleShot(300, lambda: finished('org.x', False, 'No space', False))\n"
                                   "QTimer.singleShot(600, win.close)"))
    assert end(app) == (0, "closed True\norg.x visible 1\n", "")


# --------------------------------------------------------------------- Nova Disk
DISK = """
import sys
from PyQt6.QtCore import QTimer
from novaos.common import app as nova
from novaos.disk import main as dm
dm.PKEXEC = "{tmp}/pkexec"
app = nova.create_app("org.novaos.Disk", "Nova Disk", "nova-disk")
win = dm.DiskWindow()
win.show()
win.fill_sources()
win.fill_sources = lambda: None      # the drives of this computer do not matter here
win.source.clear()
win.source.addItem("USB", "/dev/sdx")
win.target.setText("{tmp}/found")

def step():
    if win.rescuing and win.isVisible() and not win.property("closed"):
        win.setProperty("closed", True)
        win.close()
        print("visible", win.isVisible(), flush=True)
    elif win.property("closed") and win.isVisible():
        timer.stop()
        print("back", win.rescue_msg.text(), flush=True)
        win.close()
timer = QTimer()
timer.timeout.connect(step)
timer.start(20)
win.start_rescue()
sys.exit(nova.run(app))
"""


def test_rescue_goes_on_without_the_window(start, tmp_path):
    (tmp_path / "found").mkdir()
    tool(tmp_path / "pkexec", 'echo STARTED; sleep 1; mkdir "$4/recup_dir.1"; echo x > "$4/recup_dir.1/f1.jpg"; echo "DONE 0 1"')
    app = start(DISK.format(tmp=tmp_path))
    assert end(app) == (0, "visible False\nback ✓ 1 Datei gerettet.\n", "")
    assert len(messages(tmp_path)) == 1 and "Die Suche läuft weiter" in messages(tmp_path)[0]


# --------------------------------------------------------------------- the helper that works as root
RUN_HELPER = """
import os, sys, types
helper = types.ModuleType("nova_apt_helper")
exec(compile(open({helper!r}).read(), "nova-apt-helper", "exec"), helper.__dict__)
helper.ENV["PATH"] = {bin!r} + ":/usr/bin:/bin"
helper.REPAIR = {bin!r} + "/nova-repair"
helper.os.geteuid = lambda: 0
helper.leave_session = lambda: None
from novaos.updates import scheduled
scheduled.clear_prepared = lambda: open({tmp!r} + "/cleared", "w").close()
sys.argv = ["nova-apt-helper", *{args!r}]
sys.exit(helper.main())
"""
APT = """echo "apt-get $@" >> {tmp}/calls
for a in "$@"; do case "$a" in APT::Status-Fd=*) fd=${{a#*=}};; esac; done
for i in 1 2 3 4 5; do
    echo "Unpacking part $i ..."
    [ -z "$fd" ] || eval "echo pmstatus:novaos-base:$((i * 20)):Unpacking novaos-base >&$fd"
    sleep .1
done
echo "completed" >> {tmp}/calls"""


@pytest.mark.parametrize("args, count", [(["refresh"], 3), (["install", "novaos-browser"], 3)])
def test_helper_waits_for_another_search(start, tmp_path, args, count):
    """apt itself waits only for the lock of dpkg, not for those of the package lists and the downloads."""
    tool(tmp_path / "bin" / "apt-get", f"""echo x >> {tmp_path}/calls
[ $(wc -l < {tmp_path}/calls) -ge {count} ] && exit 0
echo 'E: Could not get lock /var/lib/apt/lists/lock. It is held by process 10 (apt-get)'; exit 100""")
    tool(tmp_path / "bin" / "nova-repair", "exit 0")
    code = RUN_HELPER.format(helper=HELPER, bin=str(tmp_path / "bin"), tmp=str(tmp_path), args=args)
    app = start(code.replace("sys.argv = [", "helper.PAUSE = .05\nsys.argv = [", 1))
    out, err = app.communicate(timeout=30)
    assert (app.returncode, err) == (0, "") and out.endswith("DONE\n") and "ERROR" not in out
    assert out.count("Waiting for another installation") == count - 1


@pytest.mark.parametrize("other, code", [("Hit:1 https://deb.debian.org/debian trixie InRelease", 0), ("", 100)])
def test_search_with_a_broken_source(start, tmp_path, other, code):
    """The source of another program is wrong: everything else has been searched, that is no error of the search."""
    (tmp_path / "said").write_text(other + "\nGet:2 https://claude.example stable InRelease [5,120 B]\n"
                                   "Err:2 https://claude.example stable InRelease\nE: The repository is not signed.\n")
    tool(tmp_path / "bin" / "apt-get", f"cat {tmp_path}/said; exit 100")
    app = start(RUN_HELPER.format(helper=HELPER, bin=str(tmp_path / "bin"), tmp=str(tmp_path), args=["refresh"]))
    out, err = app.communicate(timeout=30)
    assert (app.returncode, err) == (code, "") and ("ERROR apt-get update failed" in out) is bool(code)
    assert out.endswith("DONE\n") is (code == 0) and "Err:2 https://claude.example" in out


@pytest.mark.parametrize("said, errors", [
    ("+ apt-get update\nE: old\n+ apt-get install novaos-3\nE: You don't have enough free space in /var/cache/apt/archives/.",
     ["ERROR E: You don't have enough free space in /var/cache/apt/archives/."]),
    ("something else", ["ERROR NovaOS 3 could not be prepared (exit code 1)"])])
def test_helper_names_the_reason(start, tmp_path, said, errors):
    tool(tmp_path / "bin" / "nova-repair", "exit 0")
    (tmp_path / "said").write_text(said + "\n")
    tool(tmp_path / "bin" / "scheduled", f"cat {tmp_path}/said; exit 1")
    code = RUN_HELPER.format(helper=HELPER, bin=str(tmp_path / "bin"), tmp=str(tmp_path), args=["edition", "3"])
    app = start(code.replace("sys.argv = [", f"helper.SCHEDULED = '{tmp_path}/bin/scheduled'\nsys.argv = [", 1))
    out, err = app.communicate(timeout=30)
    assert (app.returncode, err) == (1, "") and [line for line in out.splitlines() if line.startswith("ERROR")] == errors


@pytest.mark.parametrize("args, steps", [
    (["upgrade"], ["update", "nova-repair", "--fix-broken full-upgrade", "autoremove --purge"]),
    (["install", "novaos-browser"], ["nova-repair", "install novaos-browser"])])
def test_helper_goes_on_without_the_window(start, tmp_path, args, steps):
    """Before, it ended at the next message ("Broken pipe") with half the packages unpacked, and from
    then on apt refused every installation."""
    tool(tmp_path / "bin" / "apt-get", APT.format(tmp=tmp_path))
    tool(tmp_path / "bin" / "nova-repair", f'echo "nova-repair" >> {tmp_path}/calls\necho "Setting up novaos-base (1) ..."')
    app = start(RUN_HELPER.format(helper=HELPER, bin=str(tmp_path / "bin"), tmp=str(tmp_path), args=args))
    first = [app.stdout.readline() for _ in range(3)]
    assert first[0].startswith("PROGRESS 1 ") and "PROGRESS 2 Completing an interrupted installation\n" in first
    app.stdout.close()                    # the window is gone
    app.stderr.close()
    assert app.wait(timeout=30) == 0
    calls = (tmp_path / "calls").read_text().splitlines()
    done = [c for c in calls if c != "completed"]
    assert len(done) == len(steps) and all(step in call for step, call in zip(steps, done))
    assert calls.count("completed") == len([c for c in done if c.startswith("apt-get")]) and calls[-1] == "completed"
    assert (tmp_path / "cleared").exists() == (args == ["upgrade"])
