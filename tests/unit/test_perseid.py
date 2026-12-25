"""The game PERSEID: STERNENFALL in NovaOS 4 (packages/novaos-perseid): its window, its files, its package."""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
PACK = ROOT / "packages/novaos-perseid"
PROGRAM = PACK / "root/usr/bin/nova-perseid"

RUN = """
import importlib.machinery, importlib.util, sys
from PyQt6.QtCore import QTimer
loader = importlib.machinery.SourceFileLoader("perseid", sys.argv[1])
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("perseid", loader))
sys.dont_write_bytecode = True
loader.exec_module(m)
m.GAME = sys.argv[2]
class Game(m.Game):
    def __init__(self, full):
        super().__init__(full)
        self.page.titleChanged.connect(self.told)
        QTimer.singleShot(25000, self.close)
    def told(self, title):
        if title.startswith("T:"):
            print(title, flush=True)
            QTimer.singleShot(0, self.close)
m.Game = Game
sys.argv = ["nova-perseid", "--window"]
sys.exit(m.main())
"""
PAGE = """<script>
(async () => {
  const j = await (await fetch('assets/a.json')).json(), was = localStorage.getItem('k');
  let net = 'open', out = 'open';
  try { await fetch('https://example.org/'); } catch { net = 'closed'; }
  try { if (!(await fetch('../secret.txt')).ok) out = 'closed'; } catch { out = 'closed'; }
  localStorage.setItem('k', j.v);
  document.title = ['T', was, j.v, net, out, isSecureContext].join(':');
})();
</script>"""


@pytest.mark.alone
def test_window(tmp_path):
    """Files of the game yes, other files and the internet no; what the game saves is still there the next time."""
    pytest.importorskip("PyQt6.QtWebEngineWidgets")
    game = tmp_path / "game"
    (game / "assets").mkdir(parents=True)
    (game / "index.html").write_text(PAGE)
    (game / "assets/a.json").write_text('{"v": 7}')
    (tmp_path / "secret.txt").write_text("x")
    env = {**os.environ, "HOME": str(tmp_path), "XDG_DATA_HOME": str(tmp_path / "data"), "XDG_CACHE_HOME": str(tmp_path / "cache"),
           "QT_QPA_PLATFORM": "offscreen", "QTWEBENGINE_DISABLE_SANDBOX": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    said = []
    for _i in range(2):
        res = subprocess.run([sys.executable, "-c", RUN, str(PROGRAM), str(game)], env=env, capture_output=True, text=True, timeout=60)
        assert res.returncode == 0, res.stderr[-1500:]
        said += [line for line in res.stdout.splitlines() if line.startswith("T:")]
    assert said == ["T::7:closed:closed:true", "T:7:7:closed:closed:true"]
    assert (tmp_path / "data/novaos/perseid").is_dir()


def test_files_of_the_game_only(tmp_path):
    pytest.importorskip("PyQt6.QtWebEngineWidgets")
    loader = importlib.machinery.SourceFileLoader("perseid_files", str(PROGRAM))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("perseid_files", loader))
    kept, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = kept
    game = tmp_path / "game"
    game.mkdir()
    (game / "index.html").write_text("x")
    (tmp_path / "secret").write_text("x")
    (game / "link").symlink_to(tmp_path / "secret")
    assert module.file_of("/", str(game)) == module.file_of("/index.html", str(game)) == str(game / "index.html")
    for path in ("/../secret", "//../secret", "/link", "/missing", "/.", "/../game"):
        assert module.file_of(path, str(game)) == "", path


def build(tmp_path, **env):
    stage = tmp_path / "stage"
    stage.mkdir(exist_ok=True)
    return subprocess.run([str(PACK / "build.sh"), str(stage)], capture_output=True, text=True,
                          env={"PATH": os.environ["PATH"], "NOVAOS_ROOT": str(ROOT), "NOVAOS_DEB_VERSION": "1", **env}), stage


def test_package(tmp_path):
    game = tmp_path / "game"
    (game / "assets").mkdir(parents=True)
    (game / "index.html").write_text("x")
    assert build(tmp_path, NOVAOS_PERSEID_GAME=str(game))[0].returncode == 1      # without the licences: no
    (game / "lizenzen.txt").write_text("x")
    res, stage = build(tmp_path, NOVAOS_PERSEID_GAME=str(game))
    assert res.returncode == 0 and (stage / "usr/share/novaos-perseid/game/index.html").is_file()
    for name in ("main.ts", "schluessel.jks", ".env", "package.json"):            # source code and keys never
        (game / "assets" / name).write_text("x")
        assert build(tmp_path, NOVAOS_PERSEID_GAME=str(game))[0].returncode == 1, name
        (game / "assets" / name).unlink()


def test_menu_entry():
    entry = (PACK / "root/usr/share/applications/org.novaos.Perseid.desktop").read_text(encoding="utf-8")
    assert "\nExec=nova-perseid\n" in entry and "\nIcon=nova-perseid\n" in entry and "\nStartupWMClass=org.novaos.Perseid\n" in entry
    for size in (48, 64, 128, 256):
        assert (PACK / f"root/usr/share/icons/hicolor/{size}x{size}/apps/nova-perseid.png").read_bytes()[:4] == b"\x89PNG"


@pytest.mark.parametrize("name", ["novaos-neo", "novaos-perseid"])
def test_goes_with_novaos_4(name):
    """Own version number (not loaded again with every update) and the mark that takes it away with NovaOS 4."""
    fields = dict(line.split(": ", 1) for line in (ROOT / "packages" / name / "DEBIAN/control").read_text(encoding="utf-8").splitlines()
                  if ": " in line and line[0] != " ")
    assert fields["Nova-Edition"] == "4" and "@" not in fields["Version"] and fields["Version"][0].isdigit()
    assert name in (ROOT / "packages/novaos-4/DEBIAN/control").read_text(encoding="utf-8")
    skipped = (ROOT / "tools/build-iso.sh").read_text(encoding="utf-8")
    assert name in skipped and "novaos-4" in skipped


def test_only_the_built_game_is_here():
    """The source code of the game is in a repository of its own; the licences of what it uses come with it."""
    game = os.path.join(ROOT, "packages", "novaos-perseid", "game")
    files = [os.path.relpath(os.path.join(at, n), game) for at, _dirs, names in os.walk(game) for n in names]
    assert "index.html" in files and "lizenzen.txt" in files
    assert not [f for f in files if f.endswith((".ts", ".map", ".jks", ".py", ".env")) or os.path.basename(f).startswith((".", "package"))]
