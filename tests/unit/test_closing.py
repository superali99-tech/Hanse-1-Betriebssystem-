"""Closing the window of a Nova app: a clean end, and an installation is never cut off."""
import glob
import os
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
