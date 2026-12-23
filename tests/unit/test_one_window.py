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
{start}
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
nova.ANSWER_MS = {answer_ms}
print(nova.already_open("org.novaos.Test"))
"""
AT_ONCE = """
import time
from PyQt6.QtWidgets import QApplication, QWidget
from novaos.common import app as nova
app = QApplication([])
time.sleep(max(0, {go} - time.time()))
if nova.already_open("org.novaos.Test"):
    print("ended", flush=True)
else:
    win = QWidget()
    nova.only_window("org.novaos.Test", win)
    win.show()
    print("window", flush=True)
    app.exec()
"""


def first_code(start="", setup=""):
    return FIRST.format(start=start, setup=setup)


def second_code(answer_ms="nova.ANSWER_MS"):
    return SECOND.format(answer_ms=answer_ms)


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
    first = python(first_code(setup="nova.to_front = lambda w, real=nova.to_front: (real(w), "
                                    "print('minimized' if w.isMinimized() else 'in front', flush=True))"))
    assert first.stdout.readline() == "ready\n"
    for _ in range(2):   # as often as wanted
        assert python(second_code()).communicate(timeout=20)[0] == "True\n"
        assert first.stdout.readline() == "in front\n"
    first.kill()         # a crash leaves the socket behind: the app starts again
    first.wait()
    again = python(first_code())
    assert again.stdout.readline() == "ready\n"
    assert python(second_code()).communicate(timeout=20)[0] == "True\n"


def test_slow_computer(python):
    """In the virtual computer the window answered after more than two seconds and three were open."""
    first = python(first_code(start="import time; print('starting', flush=True); time.sleep(3)",
                              setup="QTimer.singleShot(0, lambda: time.sleep(3))"))
    assert first.stdout.readline() == "starting\n"
    second = python(second_code())     # clicked again before the first window is there
    third = python(second_code())
    assert second.communicate(timeout=20)[0] == third.communicate(timeout=20)[0] == "True\n"
    assert first.poll() is None


def test_starts_at_the_same_moment(python):
    code = AT_ONCE.format(go=time.time() + 1.5)
    five = [python(code) for _ in range(5)]
    assert sorted(p.stdout.readline() for p in five) == ["ended\n"] * 4 + ["window\n"]


def test_window_that_hangs_does_not_block_the_app(python):
    first = python(first_code(setup="import time; print('ready', flush=True); time.sleep(12)"))
    assert first.stdout.readline() == "ready\n"
    start = time.monotonic()
    assert python(second_code(answer_ms=1500)).communicate(timeout=20)[0] == "False\n"
    assert time.monotonic() - start < 6


@pytest.mark.parametrize("app", ["taskmanager", "updates"])
def test_apps_with_one_window(app):
    with open(os.path.join(SRC, "novaos", app, "main.py"), encoding="utf-8") as fh:
        code = fh.read()
    main = code[code.index("\ndef main("):]
    app_id = main.split('create_app("')[1].split('"')[0]
    assert main.index(f'already_open("{app_id}")') < main.index(f'only_window("{app_id}", win)') < main.index("win.show()")
