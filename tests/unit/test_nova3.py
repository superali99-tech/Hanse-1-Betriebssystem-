"""NovaOS 3: the card "NovaOS 3 holen", the package and the design setup for each user."""

import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PKG = os.path.join(ROOT, "packages", "novaos-3")
SCRIPT = os.path.join(PKG, "root", "usr", "libexec", "novaos", "nova-look-3")


def load():
    loader = importlib.machinery.SourceFileLoader("nova_look_3", SCRIPT)
    spec = importlib.util.spec_from_loader("nova_look_3", loader)
    mod = importlib.util.module_from_spec(spec)
    import sys
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = before
    return mod


look = load()

# a NovaOS 2 user after the second login: widgets in the top left corner (names as Plasma writes them)
LAYOUT = """[ActionPlugins][0]
RightButton;NoModifier=org.kde.contextmenu

[Containments][1]
ItemGeometries-1920x1080=Applet-2:0,0,416,288,0;Applet-3:0,288,208,208,0;Applet-4:0,495.77,192,224,0;Applet-5:0,495.77,192,208,0;
ItemGeometriesHorizontal=Applet-2:0,0,416,288,0;Applet-3:0,288,208,208,0;
activityId=3f3b
lastScreen=0
plugin=org.kde.plasma.folder
wallpaperplugin=org.kde.image

[Containments][1][Applets][2]
plugin=org.kde.plasma.calendar

[Containments][1][Applets][3]
plugin=org.kde.plasma.weather

[Containments][1][Applets][4]
plugin=org.kde.plasma.systemmonitor.cpu

[Containments][1][Applets][4][Configuration][Appearance]
title=Gesamt-CPU-Auslastung

[Containments][1][Applets][5]
plugin=org.kde.plasma.systemmonitor.memory

[Containments][1][Applets][5][Configuration][Sensors]
highPrioritySensorIds=["memory/physical/used"]

[Containments][1][Wallpaper][org.kde.image][General]
Image=file:///usr/share/wallpapers/NovaNebula/

[Containments][11]
plugin=org.kde.plasma.private.systemtray

[Containments][11][Applets][24]
plugin=org.kde.plasma.bluetooth

[Containments][6]
location=4
plugin=org.kde.panel

[Containments][6][Applets][10]
plugin=org.kde.plasma.systemtray

[Containments][6][Applets][10][Configuration]
SystrayContainmentId=11

[Containments][6][Applets][7]
plugin=org.kde.plasma.kickoff

[Containments][6][General]
AppletOrder=7;10

[ScreenMapping]
itemsOnDisabledScreens=
"""


def test_ini_keeps_everything():
    assert look.Ini(LAYOUT).text() == LAYOUT
    ini = look.Ini("")
    ini.set(("Theme",), "name", "x")
    assert ini.text() == "[Theme]\nname=x\n"
    ini.set(("Theme",), "name", "y")
    ini.set(("Other",), "a", "b")
    ini.set(("Other", "Sub"), "c", "d")
    assert ini.text() == "[Theme]\nname=y\n\n[Other]\na=b\n\n[Other][Sub]\nc=d\n"
    ini.remove(("Other",), itself=False)
    assert ini.text() == "[Theme]\nname=y\n\n[Other]\na=b\n"
    ini.remove(("Other",))
    assert ini.text() == "[Theme]\nname=y\n"


def test_layout_upgrade():
    ini = look.Ini(look.upgrade_layout(LAYOUT))
    # the control center: a free id, at the end of the taskbar, Windows key + A
    new = ("Containments", "6", "Applets", "25")
    assert ini.get(new, "plugin") == look.CONTROL_CENTER
    assert ini.get(new + ("Shortcuts",), "global") == "Meta+A"
    assert ini.get(("Containments", "6", "General"), "AppletOrder") == "7;10;25"
    assert ini.get(("Containments", "1") + look.IMAGE, "Image") == look.WALLPAPER
    # the widgets go back to the right edge: on the screen, not on top of each other
    spots = [tuple(int(v) for v in m) for m in re.findall(
        r"Applet-(\d+):(\d+),(\d+),(\d+),(\d+),0;", ini.get(("Containments", "1"), "ItemGeometries-1920x1080"))]
    assert sorted(s[0] for s in spots) == [2, 3, 4]
    # one widget "Nova System" instead of the two of Plasma for processor and memory
    assert ini.get(("Containments", "1", "Applets", "4"), "plugin") == look.SYSTEM
    assert "[Applets][5]" not in ini.text() and "CPU-Auslastung" not in ini.text()
    for i, x, y, w, h in spots:
        assert x % 16 == y % 16 == 0 and x > 1000 and x + w <= 1920 and y + h <= 1080 - 80
        for j, x2, y2, w2, h2 in spots:
            assert i == j or x + w <= x2 or x2 + w2 <= x or y + h <= y2 or y2 + h2 <= y
    # nothing else changed, and a second run changes nothing
    assert "SystrayContainmentId=11" in ini.text() and ini.text().startswith("[ActionPlugins][0]")
    assert look.upgrade_layout(ini.text()) == ini.text()


def test_layout_upgrade_respects_the_user():
    own = (LAYOUT.replace("file:///usr/share/wallpapers/NovaNebula/", "file:///home/x/Bilder/urlaub.jpg")
           .replace("Applet-2:0,0,416,288,0;", "Applet-2:640,320,416,288,0;"))
    ini = look.Ini(look.upgrade_layout(own))
    assert ini.get(("Containments", "1") + look.IMAGE, "Image") == "file:///home/x/Bilder/urlaub.jpg"
    assert "Applet-2:640,320" in ini.get(("Containments", "1"), "ItemGeometries-1920x1080")
    # one more widget: the user arranged the desktop
    more = LAYOUT.replace("[Containments][11]\n", "[Containments][1][Applets][9]\nplugin=org.kde.plasma.notes\n\n[Containments][11]\n", 1)
    assert "Applet-2:0,0,416,288" in look.upgrade_layout(more) and look.SYSTEM not in look.upgrade_layout(more)
    # no taskbar at all: nothing to add the control center to
    assert look.CONTROL_CENTER not in look.upgrade_layout("[Containments][1]\nplugin=org.kde.plasma.folder\n")


def test_places_match_the_default_layout():
    """nova-look-3 (existing users) and the default layout (new users) put the widgets to the same places."""
    with open(os.path.join(ROOT, "packages", "novaos-desktop", "root", "usr", "share", "plasma", "look-and-feel",
                           "org.novaos.desktop", "contents", "layouts", "org.kde.plasma.desktop-layout.js")) as fh:
        js = fh.read()
    assert '["org.novaos.system", x, 336, 480, 208]' in js and '["org.kde.plasma.calendar", x, 32, 480, 288]' in js
    big = look.Ini(look.upgrade_layout(LAYOUT)).get(("Containments", "1"), "ItemGeometries-1920x1080")
    small = look.Ini(look.upgrade_layout(LAYOUT.replace("1920x1080", "1366x768"))).get(
        ("Containments", "1"), "ItemGeometries-1366x768")
    assert big == "Applet-2:1408,32,480,288,0;Applet-4:1408,336,480,208,0;Applet-3:1408,560,480,240,0;"
    assert small == "Applet-2:848,32,480,288,0;Applet-4:848,336,480,208,0;Applet-3:592,32,240,240,0;"


def test_windows_key_a():
    one, two = look.Ini("[activities]\na=Standard\n"), look.Ini("[activities]\na=Standard\nb=Arbeit\n")
    plasma = "[plasmashell]\nnext activity=Meta+A,none,Zwischen Aktivitäten wechseln\nx=Meta+X,none,X\n"
    ini = look.Ini(plasma)
    assert look.free_shortcut(ini, one)
    assert ini.text() == plasma.replace("Meta+A,none", "none,none")
    ini = look.Ini(plasma)   # activities in use: their key stays
    assert not look.free_shortcut(ini, two) and ini.text() == plasma
    ini = look.Ini(plasma.replace("Meta+A", "Meta+F9"))   # a key of the user's own choice
    assert not look.free_shortcut(ini, one)
    ini = look.Ini("")   # new user
    assert look.free_shortcut(ini, look.Ini("")) and "next activity=none,none," in ini.text()


def run_script(home) -> None:
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
    assert subprocess.run(["python3", "-B", SCRIPT], env=env, timeout=30).returncode == 0


@pytest.mark.parametrize("theme,after", [("novaos", "novaos3"), (None, "novaos3"), ("breeze-dark", "novaos3"),
                                         ("oxygen", "oxygen")])
def test_look_once_per_user(tmp_path, theme, after):
    conf = tmp_path / ".config"
    conf.mkdir()
    (conf / look.LAYOUT).write_text(LAYOUT)
    if theme:
        (conf / "plasmarc").write_text(f"[Theme]\nname={theme}\n\n[Wallpapers]\nusersWallpapers=\n")
    run_script(tmp_path)
    ini = look.Ini((conf / "plasmarc").read_text())
    assert ini.get(("Theme",), "name") == after
    lock = look.Ini((conf / "kscreenlockerrc").read_text())
    assert lock.get(("Greeter",) + look.IMAGE, "Image") == look.WALLPAPER
    state = tmp_path / ".local" / "state" / "novaos"
    assert (state / "layout-before-novaos3").read_text() == LAYOUT
    assert look.CONTROL_CENTER in (conf / look.LAYOUT).read_text()
    # from now on only the choice of the user counts
    (conf / look.LAYOUT).write_text(LAYOUT)
    (conf / "plasmarc").write_text("[Theme]\nname=default\n")
    run_script(tmp_path)
    assert (conf / look.LAYOUT).read_text() == LAYOUT and "name=default" in (conf / "plasmarc").read_text()


def test_new_user(tmp_path):
    """No layout yet: the NovaOS default layout brings the control center itself."""
    run_script(tmp_path)
    assert not (tmp_path / ".config" / look.LAYOUT).exists()
    assert "name=novaos3" in (tmp_path / ".config" / "plasmarc").read_text()
    for d in ("org.novaos.desktop", "org.novaos.desktop.dark"):
        with open(os.path.join(ROOT, "packages", "novaos-desktop", "root", "usr", "share", "plasma", "look-and-feel", d,
                               "contents", "layouts", "org.kde.plasma.desktop-layout.js"), encoding="utf-8") as fh:
            js = fh.read()
        assert 'knownWidgetTypes.indexOf("org.novaos.controlcenter")' in js and 'globalShortcut = "Meta+A"' in js
        assert '"ItemGeometries-"' in js   # otherwise the widgets jump to the top left corner


def test_start_hook():
    hook = os.path.join(PKG, "root", "etc", "xdg", "plasma-workspace", "env", "novaos-3.sh")
    with open(hook) as fh:
        text = fh.read()
    assert "exit" not in re.sub(r"#.*", "", text)      # it is read in by Plasma: exit would end the login
    assert f'!= {look.VERSION} ]' in text               # the same version as in the script
    assert subprocess.run(["sh", "-n", hook]).returncode == 0


def test_plasmoid_files():
    plasmoids = os.path.join(PKG, "root", "usr", "share", "plasma", "plasmoids")
    for name in (look.CONTROL_CENTER, look.SYSTEM):
        with open(os.path.join(plasmoids, name, "metadata.json"), encoding="utf-8") as fh:
            assert json.load(fh)["KPlugin"]["Id"] == name
        assert os.path.exists(os.path.join(plasmoids, name, "contents", "ui", "main.qml"))
    base = os.path.join(plasmoids, look.CONTROL_CENTER)
    ui = os.path.join(base, "contents", "ui")
    with open(os.path.join(ui, "main.qml"), encoding="utf-8") as fh:
        main = fh.read()
    parts = re.findall(r'source: "(services/\w+\.qml)"', main)
    assert len(parts) >= 10 and all(os.path.exists(os.path.join(ui, p)) for p in parts)
    helper = re.search(r'helper: "([^"]+)"', main).group(1)
    assert os.access(os.path.join(PKG, "root", helper.lstrip("/")), os.X_OK)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    stage = tmp_path_factory.mktemp("novaos-3")
    subprocess.run(["cp", "-a", os.path.join(PKG, "root") + "/.", str(stage)], check=True)
    subprocess.run([os.path.join(PKG, "build.sh"), str(stage)], check=True,
                   env=dict(os.environ, NOVAOS_ROOT=ROOT, NOVAOS_DEB_VERSION="0"))
    return stage


def test_package(built):
    with open(os.path.join(PKG, "DEBIAN", "control"), encoding="utf-8") as fh:
        control = fh.read()
    assert "novaos-2 (>= @VERSION@)" in control
    assert (built / "usr/share/novaos/edition-3").read_text().strip() == "3"
    rel = (built / "usr/lib/novaos/os-release-3").read_text()
    assert 'PRETTY_NAME="NovaOS 3 (Supernova)"' in rel and 'VERSION_ID="3"' in rel
    theme = built / "usr/share/plymouth/themes/novaos3"
    assert (theme / "novaos3.script").exists() and (theme / "logo.png").exists() and (theme / "wordmark.png").exists()
    # the global themes with the look of NovaOS 3, put in place with diversions
    with open(os.path.join(PKG, "DEBIAN", "preinst")) as fh:
        preinst = fh.read()
    with open(os.path.join(PKG, "DEBIAN", "postrm")) as fh:
        postrm = fh.read()
    for d in ("org.novaos.desktop", "org.novaos.desktop.dark"):
        base = built / "usr/share/plasma/look-and-feel" / d / "contents"
        text = (base / "defaults").read_text()
        assert "[plasmarc][Theme]\nname=novaos3\n" in text and "Image=NovaSupernova" in text
        assert (base / "splash/Splash.qml").exists()
        files = [os.path.relpath(p, base) for p in base.rglob("*") if p.is_file()]
        assert sorted(files) == ["defaults", "splash/Splash.qml"]
        assert d in preinst and d in postrm and all(f in preinst and f in postrm for f in files)
    assert not list(built.rglob("__pycache__"))


def test_card_comes_from_the_package(monkeypatch):
    ed = pytest.importorskip("novaos.updates.editions")
    with open(os.path.join(PKG, "DEBIAN", "control"), encoding="utf-8") as fh:
        control = fh.read().replace("@VERSION@", "0.1.1.200")
    calls = {"pkgnames": "novaos-apps\nnovaos-2\nnovaos-3\nnovaos-browser\n", "show": control}
    monkeypatch.setattr(ed, "_apt_cache", lambda *a: calls[a[0]])
    monkeypatch.setattr(ed, "policy", lambda name: ("", "0.1.1.200"))
    monkeypatch.setattr(ed, "german", lambda: True)
    for here in (1, 2):   # also from NovaOS 1 directly to the newest one
        monkeypatch.setattr(ed, "edition", lambda here=here: here)
        new = ed.available()
        assert new.name == "NovaOS 3" and "Supernova" in new.tagline and len(new.points) == 3
        assert "Kontrollzentrum" in new.points[0]
    assert "Control center" in ed.describe(3, control, False).points[0]
    monkeypatch.setattr(ed, "edition", lambda: 3)
    assert ed.available() is None
    monkeypatch.setattr(ed, "edition", lambda: 2)
    monkeypatch.setattr(ed, "policy", lambda name: ("", ""))   # named somewhere, but not in the channel
    assert ed.available() is None


def test_card_is_free_after_a_cancelled_password_question(monkeypatch):
    qt = pytest.importorskip("PyQt6.QtWidgets")
    um = pytest.importorskip("novaos.updates.main")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = qt.QApplication.instance() or qt.QApplication([])
    monkeypatch.setattr(um.UpdatesWindow, "check_local", lambda self: None)
    win = um.UpdatesWindow()
    win._show_edition(um.editions.Edition(3, "", []))
    button = win.edition_card.button
    ready = button.text()
    win._busy(True, "…")
    win.edition_card.set_busy(True)
    assert not button.isEnabled() and button.text() != ready
    win._helper_done(126, None)   # pkexec: cancelled
    assert button.isEnabled() and button.text() == ready
    win.deleteLater()
    app.processEvents()
