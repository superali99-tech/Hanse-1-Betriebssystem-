"""Nova Task Manager and Nova Updates have one window: a second start brings it to the front."""
import os
import subprocess
import sys
import time

import pytest

pytest.importorskip("PyQt6.QtWidgets")

SRC = os.path.join(os.path.dirname(__file__), "..", "..", "src")
FIRST = """
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QWidget
from novaos.common import app as nova
app = QApplication([])
assert not nova.already_open("org.novaos.Test")
win = QWidget()
nova.only_window("org.novaos.Test", win)
win.showMinimized()
{setup}
print("ready", flush=True)
QTimer.singleShot(15000, app.quit)
app.exec()
"""
SECOND = """
from PyQt6.QtWidgets import QApplication
from novaos.common import app as nova
app = QApplication([])
print(nova.already_open("org.novaos.Test"))
"""


@pytest.fixture
def python(tmp_path):
    runtime = tmp_path / "run"
    runtime.mkdir(mode=0o700)
    env = {**os.environ, "XDG_RUNTIME_DIR": str(runtime), "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": SRC,
           "PYTHONDONTWRITEBYTECODE": "1"}
    running = []

    def start(code):
        running.append(subprocess.Popen([sys.executable, "-c", code], env=env, stdout=subprocess.PIPE, text=True))
        return running[-1]

    yield start
    for p in running:
        p.kill()
        p.wait()
        p.stdout.close()


def test_second_start_shows_the_open_window(python):
    first = python(FIRST.format(setup="nova.to_front = lambda w, real=nova.to_front: (real(w), "
                                      "print('minimized' if w.isMinimized() else 'in front', flush=True))"))
    assert first.stdout.readline() == "ready\n"
    for _ in range(2):   # as often as wanted
        assert python(SECOND).communicate(timeout=20)[0] == "True\n"
        assert first.stdout.readline() == "in front\n"
    first.kill()         # a crash leaves the socket behind: the app starts again
    first.wait()
    again = python(FIRST.format(setup=""))
    assert again.stdout.readline() == "ready\n"
    assert python(SECOND).communicate(timeout=20)[0] == "True\n"


def test_window_that_hangs_does_not_block_the_app(python):
    first = python(FIRST.format(setup="import time; print('ready', flush=True); time.sleep(12)"))
    assert first.stdout.readline() == "ready\n"
    start = time.monotonic()
    assert python(SECOND).communicate(timeout=20)[0] == "False\n"
    assert time.monotonic() - start < 6


@pytest.mark.parametrize("app", ["taskmanager", "updates"])
def test_apps_with_one_window(app):
    with open(os.path.join(SRC, "novaos", app, "main.py"), encoding="utf-8") as fh:
        code = fh.read()
    main = code[code.index("\ndef main("):]
    app_id = main.split('create_app("')[1].split('"')[0]
    assert main.index(f'already_open("{app_id}")') < main.index(f'only_window("{app_id}", win)') < main.index("win.show()")
