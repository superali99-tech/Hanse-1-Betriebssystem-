"""NovaOS 3: the card "NovaOS 3 holen", the package and the design setup for each user."""

import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import time
import types
from pathlib import Path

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
    # both also store the places for the other usual screens and display scales
    listed = re.search(r'\("(1280x720[^"]*)"\s*\+ "([^"]*)"\)', js)
    assert listed[1] + listed[2] == look.SCREENS and "[1, 1.25, 1.5, 1.75, 2]" in js
    assert "width >= 1000 && height >= 614" in js
    big = look.Ini(look.upgrade_layout(LAYOUT)).get(("Containments", "1"), "ItemGeometries-1920x1080")
    small = look.Ini(look.upgrade_layout(LAYOUT.replace("1920x1080", "1366x768"))).get(
        ("Containments", "1"), "ItemGeometries-1366x768")
    assert big == "Applet-2:1408,32,480,288,0;Applet-4:1408,336,480,208,0;Applet-3:1408,560,480,240,0;"
    assert small == "Applet-2:848,32,480,288,0;Applet-4:848,336,480,208,0;Applet-3:592,32,240,240,0;"


def test_places_on_other_screens():
    """Another monitor, a new graphics driver, larger text: the widgets are at the right edge, side by side."""
    ini = look.Ini(look.upgrade_layout(LAYOUT))
    group = ("Containments", "1")
    lines = next(lines for name, lines in ini.groups if name == group)
    stored = dict(line.split("=", 1) for line in lines if line.startswith("ItemGeometries"))
    assert stored["ItemGeometriesHorizontal"] == stored["ItemGeometries-1920x1080"]
    # Full HD with 125 % and 150 %, a small laptop with 125 %, 4K with 200 % ...
    for size in ("1536x864", "1280x720", "1093x614", "1366x768", "2560x1440", "1706x960", "1707x960"):
        if size != "1706x960":   # Plasma rounds up
            assert f"ItemGeometries-{size}" in stored
    for key, value in stored.items():
        if key == "ItemGeometriesHorizontal":
            continue
        width, height = (int(n) for n in key.split("-")[1].split("x"))
        spots = [tuple(int(v) for v in m) for m in re.findall(r"Applet-(\d+):(\d+),(\d+),(\d+),(\d+),0;", value)]
        assert len(spots) == 3
        for i, x, y, w, h in spots:
            assert 0 <= x and x + w <= width and y + h <= height - 70, key
            for j, x2, y2, w2, h2 in spots:
                assert i == j or x + w <= x2 or x2 + w2 <= x or y + h <= y2 or y2 + h2 <= y, key
    # places that the user has on another screen stay
    own = LAYOUT.replace("ItemGeometriesHorizontal=", "ItemGeometries-1366x768=Applet-2:16,160,416,288,0;\nItemGeometriesHorizontal=")
    assert "ItemGeometries-1366x768=Applet-2:16,160,416,288,0;\n" in look.upgrade_layout(own)


def novaos_2_places(width, height, tall=256):
    """The default layout of NovaOS 2 (org.kde.plasma.desktop-layout.js), as Plasma stores it."""
    x = 16 * ((width - 512) // 16)
    weather = (x, 608, 480, 240) if height >= 950 else (x - 256, 32, 240, 240)
    spots = {2: (x, 32, 480, 288), 4: (x, 336, 240, tall), 5: (x + 240, 336, 240, tall), 3: weather}
    return "".join("Applet-%d:%d,%d,%d,%d,0;" % (i, *spot) for i, spot in spots.items())


@pytest.mark.parametrize("tall", [256, 208])    # 208: NovaOS 3 was removed and is installed again
def test_widgets_of_a_new_novaos_2_user(tall):
    """Since the places are stored, the widgets of a new user are not in the corner any more."""
    lines = [f"ItemGeometries-{w}x{h}={novaos_2_places(w, h, tall)}" for w, h in sorted(look.usual_sizes())]
    lines += ["ItemGeometriesHorizontal=" + novaos_2_places(1366, 768, tall)]
    layout = re.sub(r"(?m)^ItemGeometries-.*\nItemGeometriesHorizontal=.*$", "\n".join(lines), LAYOUT, count=1)
    assert layout != LAYOUT
    if tall == 256:    # Plasma needs more room for the text of the memory widget on the screen in use
        layout = layout.replace("Applet-5:1088,336,240,", "Applet-5:1088,336,272,")
    ini, group = look.Ini(look.upgrade_layout(layout)), ("Containments", "1")
    same = look.Ini(look.upgrade_layout(LAYOUT.replace("1920x1080", "1366x768")))
    for key in [f"ItemGeometries-{w}x{h}" for w, h in look.usual_sizes()] + ["ItemGeometriesHorizontal"]:
        assert ini.get(group, key) == same.get(group, key), key
    assert ini.get(group + ("Applets", "4"), "plugin") == look.SYSTEM and "[Applets][5]" not in ini.text()
    # one widget moved on the screen in use: the user arranged them, nothing changes
    moved = layout.replace("Applet-5:1088,336,", "Applet-5:16,336,")
    assert moved != layout and look.SYSTEM not in look.upgrade_layout(moved)
    assert "Applet-5:16,336" in look.upgrade_layout(moved)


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
    assert lock.get(("Greeter",) + look.IMAGE, "Image") == look.LOCK_SCREEN
    assert os.path.isfile(os.path.join(PKG, "root", look.LOCK_SCREEN.replace("file:///", "")))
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
        assert sorted(files) == ["defaults", "previews/fullscreenpreview.jpg", "previews/preview.png", "splash/Splash.qml"]
        assert d in preinst and d in postrm and all(f in preinst and f in postrm for f in files)
        assert (Path(ROOT) / "packages/novaos-desktop/root/usr/share/plasma/look-and-feel" / d).is_dir()
    with open(os.path.join(ROOT, "packages/novaos-desktop/root/etc/xdg/kdeglobals"), encoding="utf-8") as fh:
        colours = fh.read()     # the first page of the settings offers these two
    assert "\nDefaultLightLookAndFeel=org.novaos.desktop\nDefaultDarkLookAndFeel=org.novaos.desktop.dark\n" in colours
    assert not list(built.rglob("__pycache__"))
    # login screen: dark round glass, read before the settings of the desktop
    conf = (built / "etc/sddm.conf.d/20-novaos-3.conf").read_text()
    folder = re.search(r"^GreeterEnvironment=XDG_CONFIG_DIRS=/(\S+):/etc/xdg$", conf, re.M)[1]
    assert (built / folder / "plasmarc").read_text() == "[Theme]\nname=novaos3\n"
    colours = (built / folder / "kdeglobals").read_text()
    assert "ColorScheme=NovaDark" in colours and "[Colors:Complementary]" in colours and "Theme=breeze-dark" in colours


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


def test_fonts_are_written_for_qt6():
    """A font with fewer than 16 parts is the old format: 400 would then be the boldest one there is."""
    conf = os.path.join(ROOT, "packages", "novaos-desktop", "root", "etc")
    found = 0
    for name in ("sddm.conf.d/10-novaos.conf", "xdg/kdeglobals"):
        with open(os.path.join(conf, name), encoding="utf-8") as fh:
            for font in re.findall(r"^\w*[fF]ont=(.*)$|^fixed=(.*)$", fh.read(), re.M):
                found += 1
                assert len("".join(font).split(",")) == 16, name
    assert found >= 6


@pytest.fixture
def fake_notify(tmp_path, monkeypatch):
    """A notify-send that fails as often as the file "fail" says, and a desktop that is not ready
    as often as the file "starting" says."""
    um = pytest.importorskip("novaos.updates.main")
    tool = tmp_path / "bin" / "notify-send"
    tool.parent.mkdir()
    tool.write_text(f"""#!/bin/sh
echo "$@" >> {tmp_path}/calls
n=$(cat {tmp_path}/fail 2>/dev/null || echo 0)
[ "$n" -gt 0 ] && {{ echo $((n - 1)) > {tmp_path}/fail; exit 1; }}
echo 7
cat {tmp_path}/answer 2>/dev/null
exit 0
""")
    tool.chmod(0o755)
    bus = tmp_path / "bin" / "busctl"
    bus.write_text(f"""#!/bin/sh
n=$(cat {tmp_path}/starting 2>/dev/null || echo 0)
[ "$n" -gt 0 ] && {{ echo $((n - 1)) > {tmp_path}/starting; exit 1; }}
echo 'as 3 "body" "actions" "inhibitions"'
""")
    bus.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tool.parent}:/usr/bin:/bin")
    pauses = []
    # only the pauses of the notifier itself, not those inside of subprocess
    monkeypatch.setattr(um, "time", types.SimpleNamespace(sleep=pauses.append, time=time.time))
    return um, tmp_path, pauses


def test_notification_waits_for_the_desktop(fake_notify):
    um, folder, pauses = fake_notify
    seen = []
    (folder / "fail").write_text("2")
    (folder / "answer").write_text("open\n")
    assert um._notify("Titel", "Text", {"open": "Ansehen"}, lambda: seen.append(1)) == "open"
    assert seen == [1] and len((folder / "calls").read_text().splitlines()) == 3 and pauses == [0, 15, 30]
    assert "-A open=Ansehen Titel Text" in (folder / "calls").read_text()
    # the desktop is still starting: notify-send would show the message without its button
    (folder / "calls").unlink()
    (folder / "starting").write_text("1")
    pauses.clear()
    assert um._notify("Titel", "Text", {"open": "Ansehen"}) == "open"
    assert len((folder / "calls").read_text().splitlines()) == 1 and pauses == [0, 15]
    # never shown: not remembered as shown either
    (folder / "fail").write_text("99")
    assert um._notify("Titel", "Text", shown=lambda: seen.append(2)) == "" and seen == [1]


def test_new_edition_is_offered_once(fake_notify, monkeypatch):
    um, folder, _pauses = fake_notify

    class Settings(dict):
        def value(self, key, default, type=None):
            return self.get(key, default)

        def setValue(self, key, value):
            self[key] = value

        def sync(self):
            pass

    monkeypatch.setattr(um.editions, "available", lambda: um.editions.Edition(3, "", []))
    monkeypatch.setattr(um, "is_live_session", lambda: False)
    monkeypatch.setattr(um, "_window_open", lambda: False)
    settings = Settings()
    (folder / "fail").write_text("99")
    um._offer_edition(settings)
    assert "edition_offered" not in settings      # the desktop was not ready: again next time
    (folder / "fail").write_text("0")
    um._offer_edition(settings)
    assert settings["edition_offered"] == 3
    calls = (folder / "calls").read_text()
    um._offer_edition(settings)
    assert (folder / "calls").read_text() == calls
    # Nova Updates is open and shows the card: no message on top of it, also not later
    settings.clear()
    monkeypatch.setattr(um, "_window_open", lambda: True)
    um._offer_edition(settings)
    assert settings["edition_offered"] == 3 and (folder / "calls").read_text() == calls


@pytest.mark.parametrize("systemd", [True, False])
def test_window_from_the_notification_survives_the_notifier(tmp_path, monkeypatch, systemd):
    """The notifier is a systemd service: a window that it starts itself would be closed at once,
    together with the service ("Take a look" did nothing on a real computer)."""
    um = pytest.importorskip("novaos.updates.main")
    log = tmp_path / "log"
    for name, code in {"systemd-run": 0 if systemd else 1, "nova-updates": 0}.items():
        (tmp_path / name).write_text(f'#!/bin/sh\necho "{name} $@" >> {log}\nexit {code}\n')
        (tmp_path / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    um._open_window()
    # ExitType: a browser opened from that window stays when the window is closed
    wanted = ["systemd-run --user --collect --quiet --property=ExitType=cgroup nova-updates"] + ([] if systemd else ["nova-updates "])
    for _ in range(50):
        if log.read_text().splitlines() == wanted:
            break
        time.sleep(0.1)
    assert log.read_text().splitlines() == wanted
    source = open(um.__file__, encoding="utf-8").read()
    assert source.count('Popen(["nova-updates"]') == 1    # only the way out in _open_window


@pytest.mark.parametrize("answer", [0, 1])
def test_restart_from_the_notification(tmp_path, monkeypatch, answer):
    """D-Bus starts Plasma's restart dialog for the message and drops it when the sender is gone by
    then ("Restart now" did nothing on a real computer): dbus-send has to wait for the answer."""
    um = pytest.importorskip("novaos.updates.main")
    (tmp_path / "dbus-send").write_text(f'#!/bin/sh\necho "$@" > {tmp_path}/log\nexit {answer}\n')
    (tmp_path / "dbus-send").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    opened = []
    monkeypatch.setattr(um, "_open_window", lambda: opened.append(1))
    um._restart_prompt()
    call = (tmp_path / "log").read_text().split()
    assert "--print-reply" in call and call[-1] == "org.kde.LogoutPrompt.promptReboot"
    assert len(opened) == answer     # without Plasma's dialog the window has a restart button


def test_no_notifier_on_the_login_screen():
    for unit in ("service", "timer", "path"):
        with open(os.path.join(ROOT, "src", "data", "systemd", f"nova-update-notifier.{unit}"), encoding="utf-8") as fh:
            assert "\nConditionUser=!@system\n" in fh.read()


def test_main_button_of_nova_updates(monkeypatch):
    """The button with the colour gradient is the next step, and its symbol is white."""
    qt = pytest.importorskip("PyQt6.QtWidgets")
    um = pytest.importorskip("novaos.updates.main")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = qt.QApplication.instance() or qt.QApplication([])
    monkeypatch.setattr(um.UpdatesWindow, "check_local", lambda self: None)
    win = um.UpdatesWindow()
    buttons = {"check": win.btn_check, "install": win.btn_install, "restart": win.btn_reboot}

    def main_button() -> str:
        names = [name for name, b in buttons.items() if b.objectName() == "NovaPrimary"]
        assert len(names) == 1
        return names[0]

    monkeypatch.setattr(um.scheduled, "last_result", lambda: None)
    monkeypatch.setattr(um.apt, "lists_age_seconds", lambda: None)
    monkeypatch.setattr(um.apt, "reboot_required", lambda: False)
    monkeypatch.setattr(um.scheduled, "pending", lambda: None)
    for pending, restart, expected in ((None, False, "check"), (None, True, "restart"),
                                       ({"title": "NovaOS 3", "count": 1}, False, "restart"),
                                       ({"count": 4}, False, "restart")):
        monkeypatch.setattr(um.apt, "reboot_required", lambda restart=restart: restart)
        monkeypatch.setattr(um.scheduled, "pending", lambda pending=pending: pending)
        win._loaded(([], [], None))
        assert main_button() == expected, (pending, restart)
        assert "nie" not in win.subline.text().split() and "never" not in win.subline.text().split()
    icon = um.white_icon("view-refresh")
    if not icon.isNull():
        image = icon.pixmap(22, 22).toImage()
        colours = {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())
                   if image.pixelColor(x, y).alpha() > 200}
        assert colours == {"#ffffff"}
    # the list disappears after installing: the headline ("Done - please restart") stays in view
    win.resize(900, 420)
    win.show()
    win.activateWindow()
    win._loaded((um.apt.parse_upgradable("libc6/stable 2.41-12 amd64 [upgradable from: 2.41-11]"), [], None))
    win.btn_install.setFocus()
    app.processEvents()
    win._busy(True, "Installing")            # the focus moves on to the list ...
    app.processEvents()
    assert win.tree.hasFocus()
    win._loaded(([], [], None))              # ... and from there to a button below
    app.processEvents()
    assert win.area.verticalScrollBar().maximum() > 0 and win.area.verticalScrollBar().value() == 0
    win.deleteLater()
    app.processEvents()


def in_german(monkeypatch):
    from novaos.common import i18n
    from novaos.locale.de import MESSAGES
    monkeypatch.setattr(i18n, "_catalog", MESSAGES)


@pytest.mark.parametrize("result, expected", [
    ({"title": "NovaOS 3", "count": 1}, "NovaOS 3 ist installiert Alles hat geklappt. Deine Dateien und Apps sind alle da."),
    ({"title": None, "count": 1}, "Updates installiert NovaOS wurde beim letzten Neustart aktualisiert (1 Update)."),
    ({"count": 12}, "Updates installiert NovaOS wurde beim letzten Neustart aktualisiert (12 Updates)."),   # written by NovaOS 2
    ({"title": "NovaOS 3", "count": 1, "ok": False}, "Updates konnten nicht installiert werden Details stehen in"),
])
def test_message_after_the_restart(fake_notify, monkeypatch, tmp_path, result, expected):
    um, folder, _pauses = fake_notify
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "conf"))
    in_german(monkeypatch)
    result = {"time": time.time(), "ok": True, "errors": [], **result}
    monkeypatch.setattr(um.scheduled, "last_result", lambda: result)
    monkeypatch.setattr(um.scheduled, "pending", lambda: None)
    monkeypatch.setattr(um, "_offer_edition", lambda settings: None)
    um.notifier()
    um.notifier()    # only once
    calls = (folder / "calls").read_text().splitlines()
    assert len(calls) == 1 and expected in calls[0], calls


def test_reminder_to_restart(fake_notify, monkeypatch, tmp_path):
    um, folder, _pauses = fake_notify
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "conf"))
    monkeypatch.setattr(um.scheduled, "last_result", lambda: None)
    monkeypatch.setattr(um, "_window_open", lambda: False)
    in_german(monkeypatch)
    texts = []
    for prepared in ({"title": "NovaOS 3", "count": 1}, {"count": 1}, {"count": 12}):
        monkeypatch.setattr(um.scheduled, "pending", lambda prepared=prepared: prepared)
        assert um.notifier() == 0
        texts.append((folder / "calls").read_text().splitlines()[-1])
    assert "NovaOS 3 ist bereit NovaOS 3 wurde heruntergeladen" in texts[0]
    assert "Update verfügbar Ein Update ist bereit. Installiert wird beim Neustart." in texts[1]
    assert "Update verfügbar 12 Updates sind bereit. Installiert" in texts[2]
    # Nova Updates is open and shows the same
    monkeypatch.setattr(um, "_window_open", lambda: True)
    um.notifier()
    assert len((folder / "calls").read_text().splitlines()) == 3


def test_window_open(tmp_path, monkeypatch):
    um = pytest.importorskip("novaos.updates.main")
    tool = tmp_path / "nova-updates"
    tool.write_text("import time\ntime.sleep(20)\n")
    for args, expected in (([], True), (["--notify"], False)):
        proc = subprocess.Popen(["python3", str(tool), *args])
        # only this program counts, not a window that is really open on this computer
        monkeypatch.setattr(um.os, "listdir", lambda _path, pid=proc.pid: ["self", str(pid)])
        try:
            time.sleep(0.2)
            assert um._window_open() is expected
        finally:
            proc.kill()
            proc.wait()
    assert um._window_open() is False


def test_numbers_and_task_manager_in_german():
    from novaos.common.i18n import number
    assert number(1.25, lang="de") in ("1,2", "1,3") and number(0.5, 2, "de") == "0,50" and number(1.5, lang="en") == "1.5"
    tm = pytest.importorskip("novaos.taskmanager.main")
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    assert set(tm.ProcessModel.STATUS) >= {"running", "sleeping", "idle", "stopped", "zombie", "disk-sleep"}
    model = tm.ProcessModel()
    model.refresh()
    assert model.rows and not {row[5] for row in model.rows} & {"sleeping", "disk-sleep", "zombie"}
    page = tm.ProcessesTab()
    for column, title in enumerate(tm.ProcessModel.COLUMNS):
        assert page.view.columnWidth(column) > page.view.fontMetrics().horizontalAdvance(title)
    app.processEvents()


@pytest.mark.parametrize("removed,file", [(True, "plasmarc"), (True, "kdedefaults/plasmarc"), (False, "plasmarc")])
def test_back_to_novaos_2(tmp_path, removed, file):
    """NovaOS 3 was removed: dock design and pictures of NovaOS 2 come back at the next login."""
    share, home, tools = tmp_path / "share", tmp_path / "home", tmp_path / "bin"
    for folder in ("wallpapers/NovaNebula", "plasma/desktoptheme/novaos", "novaos"):
        (share / folder).mkdir(parents=True)
    if not removed:
        (share / "plasma/plasmoids/org.novaos.controlcenter").mkdir(parents=True)
        (share / "wallpapers/NovaSupernova").mkdir()
        (share / "plasma/desktoptheme/novaos3").mkdir()
    (share / "novaos/edition").write_text("2\n")
    state, conf = home / ".local/state/novaos", home / ".config"
    state.mkdir(parents=True)
    (conf / "kdedefaults").mkdir(parents=True)
    tools.mkdir()
    for name, text in {"look-3": "1", "look-edition": "2", "look-version": "4", "look-theme": "novaos"}.items():
        (state / name).write_text(text + "\n")
    (conf / file).write_text("[Theme]\nname=novaos3\n")     # the second one: chosen in the settings
    layout = conf / "plasma-org.kde.plasma.desktop-appletsrc"
    layout.write_text(look.upgrade_layout(LAYOUT))
    for name, text in {"busctl": f'[ "$2" = call ] && echo "$@" >> {tmp_path}/plasma', "kreadconfig6": f"echo '{look.LOCK_SCREEN}'",
                       "kwriteconfig6": f'echo "$@" >> {tmp_path}/lock; exit 1', "plasma-apply-desktoptheme": "exit 1"}.items():
        (tools / name).write_text(f"#!/bin/sh\n{text}\n")
        (tools / name).chmod(0o755)
    script = open(os.path.join(ROOT, "packages/novaos-desktop/root/usr/libexec/novaos/nova-look-update"), encoding="utf-8").read()
    subprocess.run(["sh", "-c", script.replace("/usr/share/", f"{share}/")], timeout=20, check=True,
                   env={"HOME": str(home), "PATH": f"{tools}:/usr/bin:/bin"})
    if removed:
        assert "name=novaos\n" in (conf / file).read_text() and not (state / "look-3").exists()
        plasma = (tmp_path / "plasma").read_text()
        assert '(true && img.indexOf("NovaSupernova") >= 0)' in plasma
        assert 'widgets("org.novaos.system")' in plasma and 'widgets("org.novaos.controlcenter")' in plasma
        assert "NovaNebula" in (tmp_path / "lock").read_text() and (state / "look-edition").read_text() == "2\n"
    else:
        assert "novaos3" in (conf / "plasmarc").read_text() and not (tmp_path / "plasma").exists()
