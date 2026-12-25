"""NovaOS 4: the changeover of a user from NovaOS 3, the way back, and the files of the new desktop."""

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "packages" / "novaos-4"
SHARE = PKG / "root" / "usr" / "share"
LIBEXEC3 = ROOT / "packages" / "novaos-3" / "root" / "usr" / "libexec" / "novaos"
LOOK4 = PKG / "root" / "usr" / "libexec" / "novaos" / "nova-look-4"


def load(name: str, path: Path):
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        return SourceFileLoader(name, str(path)).load_module()
    finally:
        sys.dont_write_bytecode = before


os.environ["NOVA_LOOK_3"] = str(LIBEXEC3 / "nova-look-3")
look = load("nova_look_4", LOOK4)
back = load("nova_look_back", LIBEXEC3 / "nova-look-back")
Ini = look.Ini

# the desktop of a NovaOS 3 user: taskbar with status icons, a second panel of the user's own, two widgets
LAYOUT = """[Containments][1]
activityId=3f3b
lastScreen=0
plugin=org.kde.plasma.folder
wallpaperplugin=org.kde.image

[Containments][1][Applets][3]
plugin=org.kde.plasma.weather

[Containments][1][Applets][9]
plugin=org.kde.plasma.notes

[Containments][1][Wallpaper][org.kde.image][General]
Image=file:///usr/share/wallpapers/NovaSupernova/

[Containments][11]
plugin=org.kde.plasma.private.systemtray

[Containments][11][Applets][24]
plugin=org.kde.plasma.bluetooth

[Containments][20]
location=3
plugin=org.kde.panel

[Containments][20][Applets][21]
plugin=org.kde.plasma.appmenu

[Containments][6]
location=4
plugin=org.kde.panel

[Containments][6][Applets][10]
plugin=org.kde.plasma.systemtray

[Containments][6][Applets][10][Configuration]
SystrayContainmentId=11

[Containments][6][Applets][7]
plugin=org.kde.plasma.kickoff

[Containments][6][Applets][8]
plugin=org.kde.plasma.icontasks

[Containments][6][Applets][8][Configuration][General]
launchers=applications:firefox-esr.desktop,applications:org.kde.dolphin.desktop,applications:systemsettings.desktop

[Containments][6][Applets][25]
plugin=org.novaos.controlcenter

[ScreenMapping]
itemsOnDisabledScreens=
"""
SHELL = """[PlasmaViews][Panel 6]
floating=1

[PlasmaViews][Panel 6][Defaults]
thickness=58

[PlasmaViews][Panel 20]
floating=0

[Updates]
performed=/usr/share/x/a.js,""" + look.UPDATE_SCRIPT + "\n"
COLOURS = """[Colors:Window]
BackgroundNormal=30,31,36

[General]
ColorScheme=NovaLight
ColorSchemeHash=abc
AccentColor=1,2,3
font=Inter,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1

[KDE]
LookAndFeelPackage=org.novaos.desktop

[Icons]
Theme=breeze

[WM]
activeBackground=1,1,1
"""


def test_the_old_taskbar_makes_room():
    text, pins, panels = look.upgrade_layout(LAYOUT)
    ini = Ini(text)
    assert panels == ["6"]
    # the taskbar and the status icons that belong to it are gone, the user's own panel stays
    assert "[Containments][6]" not in text and "[Containments][11]" not in text
    assert ini.get(("Containments", "20", "Applets", "21"), "plugin") == "org.kde.plasma.appmenu"
    # the NovaOS widget leaves the desktop, the user's note stays
    assert "org.kde.plasma.weather" not in text and "org.kde.plasma.notes" in text
    assert ini.get(("Containments", "1") + look.look3.IMAGE, "Image") == look.WALLPAPER
    # pinned apps in the same order, Neo is new, the settings are the new ones
    assert pins == ["applications:firefox-esr.desktop", "applications:org.novaos.Neo.desktop",
                    "applications:org.kde.dolphin.desktop", "applications:org.novaos.Settings.desktop"]
    assert look.new_pins([]) == [] and look.new_pins(pins) == pins


def test_the_choice_of_the_user_stays():
    own = LAYOUT.replace("file:///usr/share/wallpapers/NovaSupernova/", "file:///home/x/Bilder/urlaub.jpg")
    assert "Image=file:///home/x/Bilder/urlaub.jpg" in look.upgrade_layout(own)[0]
    mine = COLOURS.replace("ColorScheme=NovaLight", "ColorScheme=Dracula").replace("org.novaos.desktop", "org.kde.other")
    kept = look.colours(mine)
    assert "ColorScheme=Dracula" in kept and "AccentColor=1,2,3" in kept and "activeBackground=1,1,1" in kept
    assert "LookAndFeelPackage=org.kde.other" in kept
    frame = "[org.kde.kdecoration2]\nlibrary=org.kde.oxygen\ntheme=Oxygen\n"
    assert look.windows(frame) == frame
    assert "name=oxygen" in look.plasma_theme("[Theme]\nname=oxygen\n")


def test_the_defaults_make_room():
    ini = Ini(look.colours(COLOURS))
    for group, key in ((("General",), "ColorScheme"), (("General",), "AccentColor"), (("KDE",), "LookAndFeelPackage"),
                       (("Icons",), "Theme"), (("WM",), "activeBackground"), (("Colors:Window",), "BackgroundNormal")):
        assert ini.get(group, key) is None, key
    assert ini.get(("General",), "font").startswith("Inter,11")      # the size of the text is the user's choice
    assert "library" not in look.windows("[org.kde.kdecoration2]\nlibrary=org.kde.breeze\ntheme=Breeze\n")
    assert "name=" not in look.plasma_theme("[Theme]\nname=novaos3\n")
    shell = Ini(look.shell_settings(SHELL, ["6"]))
    assert shell.get(("Updates",), "performed") == "/usr/share/x/a.js"    # the script that builds the taskbar runs again
    assert shell.get(("PlasmaViews", "Panel 6"), "floating") is None
    assert shell.get(("PlasmaViews", "Panel 20"), "floating") == "0"


KEYS = """[kwin]
Overview=Meta+W,Meta+W,Overview

[plasmashell]
activate application launcher=Meta\\tAlt+F1,Meta\\tAlt+F1,Launcher
activate widget 26=Meta+A,none,Control center
activate widget 7=none,none,Launcher
"""


def test_the_key_of_the_control_center():
    """Windows key + A belonged to the control center of the old taskbar: Plasma gives it to the new one only if it is free."""
    new = "[Containments][2]\nplugin=org.kde.panel\n\n[Containments][2][Applets][18]\nplugin=org.novaos.controlcenter\n"
    free = look.free_keys(KEYS, new)
    assert "activate widget" not in free and "Overview=Meta+W" in free and "activate application launcher=Meta" in free
    # the first version of NovaOS 4 Beta left the key with the old one: the new one gets it
    stuck = KEYS + "activate widget 18=,none,Control center\n"
    layout, keys = look.give_key(new, look.free_keys(stuck, new))
    assert Ini(layout).get(("Containments", "2", "Applets", "18", "Shortcuts"), "global") == "Meta+A"
    assert Ini(keys).get(("plasmashell",), "activate widget 18") == "Meta+A,none,Control center" and "widget 26" not in keys
    # chosen for something else by the user: stays there
    mine = "[kwin]\nOverview=Meta+W\\tMeta+A,Meta+W,Overview\n"
    assert look.give_key(new, mine) == (new, mine)


def test_the_first_version_gets_only_the_key(home):
    state = home / ".local" / "state" / "novaos"
    state.mkdir(parents=True)
    (state / "look-4").write_text("1\n")
    conf = home / ".config"
    (conf / look.LAYOUT).write_text("[Containments][2]\nplugin=org.kde.panel\n\n[Containments][2][Applets][18]\nplugin=org.novaos.controlcenter\n")
    (conf / "kglobalshortcutsrc").write_text(KEYS)
    before = state_of(home)
    run(LOOK4, home)
    after = state_of(home)
    assert (state / "look-4").read_text().strip() == look.VERSION and not (state / "before-4").exists()
    assert {n for n in after if after[n] != before[n]} == {look.LAYOUT, "kglobalshortcutsrc"}
    assert "[Containments][2][Applets][18][Shortcuts]\nglobal=Meta+A" in after[look.LAYOUT]
    assert look.VERSION in (PKG / "root/etc/xdg/plasma-workspace/env/novaos-4.sh").read_text().split("!=")[1][:3]


def run(script: Path, home: Path) -> None:
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "NOVA_LOOK_3": os.environ["NOVA_LOOK_3"]}
    done = subprocess.run(["python3", "-B", str(script)], env=env, timeout=30, capture_output=True, text=True)
    assert done.returncode == 0 and done.stderr == ""


@pytest.fixture
def home(tmp_path):
    conf = tmp_path / ".config"
    (conf / "kdedefaults").mkdir(parents=True)
    (conf / look.LAYOUT).write_text(LAYOUT)
    (conf / "plasmashellrc").write_text(SHELL.replace("," + look.UPDATE_SCRIPT, ""))
    (conf / "kdeglobals").write_text(COLOURS)
    (conf / "plasmarc").write_text("[Theme]\nname=novaos3\n")
    return tmp_path


def state_of(home: Path) -> dict[str, str]:
    conf = home / ".config"
    return {f.name: f.read_text() for f in conf.iterdir() if f.is_file()}


def test_there_and_back_again(home):
    before = state_of(home)
    run(LOOK4, home)
    state = home / ".local" / "state" / "novaos"
    assert (state / "look-4").read_text().strip() == look.VERSION
    assert (state / "before-4" / look.LAYOUT).read_text() == LAYOUT
    assert not (home / ".config" / "kdedefaults").exists()
    assert "org.novaos.Neo" in (home / ".config" / "novaos-4rc").read_text()
    after = state_of(home)
    assert after[look.LAYOUT] != LAYOUT
    run(LOOK4, home)                                    # once is enough
    assert state_of(home) == after

    # used for a while: Plasma stores its new taskbar, the user picks light colours and an own wallpaper
    conf = home / ".config"
    now = Ini(after[look.LAYOUT])
    now.set(("Containments", "30"), "plugin", "org.kde.panel")
    now.set(("Containments", "30", "Applets", "31"), "plugin", "org.novaos.start")
    now.set(("Containments", "1") + look.look3.IMAGE, "Image", "file:///home/x/Bilder/urlaub.jpg")
    (conf / look.LAYOUT).write_text(now.text())
    (conf / "kdeglobals").write_text("[General]\nColorScheme=QuasarLight\n\n[Icons]\nTheme=NovaQuasar\n")
    (conf / "kwinrc").write_text("[Compositing]\nx=1\n\n[org.kde.kdecoration2]\nlibrary=org.kde.kwin.aurorae\n"
                                 "theme=kwin4_decoration_qml_novaos4\n")
    run(LIBEXEC3 / "nova-look-back", home)
    result = state_of(home)
    assert not (state / "look-4").exists()
    assert result["kdeglobals"] == before["kdeglobals"] and result["plasmarc"] == before["plasmarc"]
    assert result["plasmashellrc"] == before["plasmashellrc"]
    layout = Ini(result[look.LAYOUT])
    assert layout.get(("Containments", "6", "Applets", "7"), "plugin") == "org.kde.plasma.kickoff"
    assert layout.get(("Containments", "1") + look.look3.IMAGE, "Image") == "file:///home/x/Bilder/urlaub.jpg"
    assert result["kwinrc"].strip() == "[Compositing]\nx=1"      # did not exist before: only the frame goes
    assert (state / "from-4" / look.LAYOUT).exists()
    run(LIBEXEC3 / "nova-look-back", home)              # nothing left to do
    assert state_of(home) == result
    # and once more to NovaOS 4: the copy is the one of now
    run(LOOK4, home)
    assert (state / "before-4" / look.LAYOUT).read_text() == result[look.LAYOUT]


def test_way_back_of_a_new_user(tmp_path):
    """Began with NovaOS 4: there is nothing from before, NovaOS 3 builds its default desktop."""
    run(LOOK4, tmp_path)
    conf = tmp_path / ".config"
    conf.mkdir(exist_ok=True)
    (conf / look.LAYOUT).write_text("[Containments][2][Applets][3]\nplugin=org.novaos.start\n")
    (conf / "kdeglobals").write_text("[Colors:View]\na=1\n\n[General]\nColorScheme=QuasarDark\nColorSchemeHash=1\n"
                                     "font=Inter,12\n\n[KDE]\nLookAndFeelPackage=org.novaos.quasar.dark\nSingleClick=false\n")
    (conf / "plasmashellrc").write_text("[Updates]\nperformed=/a.js," + look.UPDATE_SCRIPT + "\n")
    run(LIBEXEC3 / "nova-look-back", tmp_path)
    assert not (conf / look.LAYOUT).exists()
    text = (conf / "kdeglobals").read_text()
    assert "uasar" not in text and "Colors:View" not in text and "font=Inter,12" in text and "SingleClick=false" in text
    assert (conf / "plasmashellrc").read_text() == "[Updates]\nperformed=/a.js\n"


def test_a_copy_is_never_one_of_novaos_4(home):
    """The state folder was deleted while NovaOS 4 runs: the desktop of NovaOS 4 does not become "before"."""
    (home / ".config" / look.LAYOUT).write_text(LAYOUT.replace("org.kde.plasma.kickoff", "org.novaos.start"))
    run(LOOK4, home)
    assert not (home / ".local/state/novaos/before-4").exists()
    assert back.restore_layout("[Containments][1]\nplugin=org.novaos.start\n", "") == ""


@pytest.mark.parametrize("name,script", [("novaos-3", "nova-look-3"), ("novaos-4", "nova-look-4")])
def test_start_hooks(name, script):
    hook = ROOT / "packages" / name / "root/etc/xdg/plasma-workspace/env" / f"{name}.sh"
    text = hook.read_text()
    assert "exit" not in re.sub(r"#.*", "", text)       # it is read in by Plasma: exit would end the login
    assert subprocess.run(["sh", "-n", str(hook)]).returncode == 0
    assert script in text
    if name == "novaos-4":
        assert f'!= {look.VERSION} ]' in text


def test_the_defaults_come_first(tmp_path):
    """XDG_CONFIG_DIRS: NovaOS 4 before /etc/xdg, only once, also if something is set already."""
    hook = (PKG / "root/etc/xdg/plasma-workspace/env/novaos-4.sh").read_text().replace("/usr/share/novaos/config-4", str(tmp_path))
    for before, after in (("", f"{tmp_path}:/etc/xdg"), ("/x:/etc/xdg", f"{tmp_path}:/x:/etc/xdg"),
                          (f"{tmp_path}:/etc/xdg", f"{tmp_path}:/etc/xdg")):
        env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", **({"XDG_CONFIG_DIRS": before} if before else {})}
        got = subprocess.run(["sh", "-c", hook + '\necho "$XDG_CONFIG_DIRS"'], env=env, capture_output=True, text=True).stdout.strip()
        assert got == after


def test_taskbar_files():
    template = SHARE / "plasma/layout-templates/org.novaos.desktop.taskbar"
    meta = json.loads((template / "metadata.json").read_text())
    assert meta["X-Plasma-Shell"] == "plasmashell" and meta["X-Plasma-ContainmentCategories"] == ["panel"]   # else loadTemplate() does nothing
    js = (template / "contents/layout.js").read_text()
    order = re.findall(r'addWidget\("([\w.]+)"\)', js)
    assert order == ["org.kde.plasma.panelspacer", "org.novaos.start", "org.kde.plasma.icontasks", "org.kde.plasma.panelspacer",
                     "org.kde.plasma.systemtray", "org.novaos.controlcenter", "org.kde.plasma.digitalclock", "org.novaos.showdesktop"]
    assert 'panel.location = "bottom"' in js and 'panel.lengthMode = "fill"' in js and "panel.floating = false" in js
    assert 'writeEntry("floating", 0)' in js            # see the comment there: Plasma forgets it otherwise
    for user in (PKG / "look/layout.js", SHARE / "plasma/shells/org.kde.plasma.desktop/contents/updates/novaos-4.js"):
        assert 'loadTemplate("org.novaos.desktop.taskbar")' in user.read_text()
    assert str(SHARE / "plasma/shells/org.kde.plasma.desktop/contents/updates/novaos-4.js").endswith(look.UPDATE_SCRIPT)


def test_every_plasmoid_is_complete():
    for folder in (SHARE / "plasma/plasmoids").iterdir():
        meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        assert meta["KPlugin"]["Id"] == folder.name and meta["KPlugin"]["Description[de]"]
        ui = folder / "contents/ui"
        assert (ui / "main.qml").exists()
        own = {f.stem for f in ui.glob("*.qml")}
        for f in ui.glob("*.qml"):       # an own part that is used exists
            used = set(re.findall(r"^\s*(?:\w+: )?([A-Z]\w+) \{", f.read_text(encoding="utf-8"), re.M))
            assert not {u for u in used if u.startswith(("Start", "Action", "Command", "Session", "Runner"))} - own, f


def test_icons():
    theme = SHARE / "icons/NovaQuasar"
    names = {f.name for f in (theme / "apps").iterdir()}
    for name in ("nova-files", "nova-browser", "nova-store", "nova-settings", "nova-neo", "nova-updates", "novaos"):
        assert name + ".svg" in names
    for f in list(theme.rglob("*.svg")) + list((SHARE / "icons/hicolor").rglob("*.svg")):
        ET.parse(f)                      # follows the links: none is broken
    assert "Inherits=breeze" in (theme / "index.theme").read_text()


def test_colour_schemes():
    for name in ("QuasarDark", "QuasarLight"):
        text = (SHARE / f"color-schemes/{name}.colors").read_text()
        ini = Ini(text)
        assert ini.get(("General",), "ColorScheme") == name and ini.get(("General",), "Name")
        for part in ("Window", "View", "Button", "Selection", "Tooltip", "Complementary", "Header"):
            paper, ink = (ini.get((f"Colors:{part}",), k) for k in ("BackgroundNormal", "ForegroundNormal"))
            assert contrast(paper, ink) >= 4.5, (name, part)
        marked = ("Colors:Selection",)
        for key in ("ForegroundInactive", "ForegroundLink", "ForegroundNegative", "ForegroundNeutral", "ForegroundPositive"):
            assert contrast(ini.get(marked, "BackgroundNormal"), ini.get(marked, key)) >= 3.5, (name, key)


def contrast(a: str, b: str) -> float:
    def light(colour):
        c = [int(x) / 255 for x in colour.split(",")[:3]]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + .05) / (low + .05)


NOT_YET = {"nova-neo"}   # in the start menu already, the program follows


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    stage = tmp_path_factory.mktemp("novaos-4")
    subprocess.run(["cp", "-a", f"{PKG}/root/.", str(stage)], check=True)
    subprocess.run([str(PKG / "build.sh"), str(stage)], check=True,
                   env=dict(os.environ, NOVAOS_ROOT=str(ROOT), NOVAOS_DEB_VERSION="0"))
    return stage


def test_package(built):
    control = (PKG / "DEBIAN/control").read_text(encoding="utf-8")
    assert "novaos-3 (>= @VERSION@)" in control
    assert (built / "usr/share/novaos/edition-4").read_text().strip() == "4"
    release = (built / "usr/lib/novaos/os-release-4").read_text()
    assert 'PRETTY_NAME="NovaOS 4 Beta (Quasar)"' in release and 'VERSION_ID="4"' in release
    for design, scheme in (("org.novaos.quasar.dark", "QuasarDark"), ("org.novaos.quasar", "QuasarLight")):
        base = built / "usr/share/plasma/look-and-feel" / design
        meta = json.loads((base / "metadata.json").read_text(encoding="utf-8"))
        assert meta["KPlugin"]["Id"] == design
        text = (base / "contents/defaults").read_text()
        assert f"ColorScheme={scheme}\n" in text and "Theme=NovaQuasar" in text and "name=novaos4" in text and "@" not in text
        assert (base / "contents/layouts/org.kde.plasma.desktop-layout.js").exists() and (base / "contents/splash/Splash.qml").exists()
    # what the defaults name is in the package
    conf = built / "usr/share/novaos/config-4"
    theme = Ini((conf / "plasmarc").read_text()).get(("Theme",), "name")
    assert (built / "usr/share/plasma/desktoptheme" / theme / "metadata.json").exists()
    frame = Ini((conf / "kwinrc").read_text())
    group = ("org.kde.kdecoration2",)
    assert (built / "usr/share/kwin/decorations" / frame.get(group, "theme") / "contents/ui/main.qml").exists()
    assert "X" in frame.get(group, "ButtonsOnRight") and "M" in frame.get(group, "ButtonsOnLeft")
    assert not list(built.rglob("__pycache__"))


def test_new_apps(built):
    """They belong to NovaOS 4 alone: in novaos-apps they would come to everybody with NovaOS 3."""
    modules = built / "usr/lib/python3/dist-packages/novaos"
    old = (ROOT / "packages/novaos-apps/build.sh").read_text()
    for name in sorted(p.name for p in modules.iterdir()):
        assert f"--exclude 'novaos/{name}'" in old, name
        assert (modules / name / "__init__.py").exists()
        for script in ("postinst", "prerm"):     # compiled when it comes, nothing left when it goes
            loop = (ROOT / "packages/novaos-4/DEBIAN" / script).read_text().split("for app in ")[1].split(";")[0]
            assert name in loop.split(), (name, script)
    for page in (ROOT / "src/novaos/settings/qml").rglob("*.qml"):
        assert (modules / "settings/qml" / page.relative_to(ROOT / "src/novaos/settings/qml")).exists()
    entries = list((built / "usr/share/applications").glob("*.desktop"))
    assert entries
    for entry in entries:
        program = Ini(entry.read_text(encoding="utf-8")).get(("Desktop Entry",), "Exec").split()[0]
        if program not in NOT_YET:
            assert os.access(built / "usr/bin" / program, os.X_OK), program


def test_the_settings_of_the_desktop_step_back(monkeypatch, tmp_path):
    import types
    tool = types.ModuleType("rebrand4")
    exec((ROOT / "packages/novaos-desktop/root/usr/lib/novaos/novaos-rebrand").read_text(), tool.__dict__)
    monkeypatch.setattr(tool, "NOVAOS_4", str(tmp_path / "edition-4"))
    assert tool.mapping()["systemsettings.desktop"][4] is False      # NovaOS 3: in the menu
    (tmp_path / "edition-4").write_text("4")
    assert tool.mapping()["systemsettings.desktop"][4] is True       # NovaOS 4: only behind the new settings app
    assert set(tool.mapping()) == set(tool.MAPPING)


def test_the_look_of_novaos_3_does_not_come_back():
    """The monthly helper of NovaOS 1-3 sets the Plasma theme again; with NovaOS 4 it has to leave it alone."""
    text = (ROOT / "packages/novaos-desktop/root/usr/libexec/novaos/nova-look-update").read_text()
    assert "[ ! -d /usr/share/novaos/config-4 ] || exit 0" in text
