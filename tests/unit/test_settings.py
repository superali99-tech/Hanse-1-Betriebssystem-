"""The settings app of NovaOS 4: what the programs of the system write is understood, and every page opens."""

import json
import os
import re

import pytest

pytest.importorskip("PyQt6.QtQml")
pytest.importorskip("PyQt6.QtQuick")

from PyQt6.QtCore import QT_VERSION, qInstallMessageHandler  # noqa: E402

from novaos.settings import apps, bluetooth, device, display, kde, look, model, network, person, power, sound  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGES = os.path.join(ROOT, "src/novaos/settings/qml/pages")
KEEP = []


# ------------------------------------------------------------------ files of the desktop
def test_settings_files_of_the_desktop(tmp_path):
    text = "a=1\n[Group][Below]\nkey[$e]=$HOME/x\nname[de]=Hallo\n# no=thing\n[Other][$i]\non=true\n"
    found = kde.parse(text)
    assert found[()] == {"a": "1"}
    assert found[("Group", "Below")] == {"key": "$HOME/x", "name[de]": "Hallo"}
    assert found[("Other",)] == {"on": "true"}
    for name, value in (("system", "1"), ("look", "2"), ("own", "")):
        os.makedirs(tmp_path / name)
        (tmp_path / name / "xrc").write_text(f"[G]\nk={value}\n{name}=yes\n" if value else "[G]\nown=yes\n")
    conf = kde.Conf("xrc", [str(tmp_path / n) for n in ("system", "look", "own", "missing")])
    assert conf.get("G", "k") == "2" and conf.yes("G", "own", False) and conf.yes("G", "system", False)
    assert conf.num("G", "own", 7) == 7 and conf.get("H", "k", "x") == "x"


# ------------------------------------------------------------------ search
@pytest.mark.parametrize("word,page", [("wlan", "network"), ("dunkel", "look"), ("taskleiste", "look"), ("hintergrund", "look"),
                                       ("lautstärke", "sound"), ("helligkeit", "display"), ("skalierung", "display"), ("passwort", "account"),
                                       ("papierkorb", "storage"), ("drucker", "bluetooth"), ("update", "update"), ("maus", "mouse"),
                                       ("sprache", "time"), ("lupe", "access"), ("autostart", "autostart"), ("firewall", "privacy")])
def test_search_finds_the_page(word, page, monkeypatch):
    from novaos.locale.de import MESSAGES
    say = lambda text: MESSAGES.get(text, text)  # noqa: E731 - the search works in the language of the computer
    pages = [(i, say(t), *rest) for i, t, *rest in model.PAGES]
    monkeypatch.setattr(model, "PAGES", pages)
    monkeypatch.setattr(model, "IDS", {p[0]: p for p in pages})
    monkeypatch.setattr(model, "FIND", [(i, say(t), say(m)) for i, t, m in model.FIND])
    found = model.search(word)
    assert page in [f["id"] for f in found[:4]], found


def test_search_never_fails():
    for text in [*"abcdefghijklmnopqrstuvwxyzäöüß-., ", "", "   ", "ab", "%", "x" * 200, "e", "re", "ein aus"]:
        for f in model.search(text):
            assert f["title"] and f["id"] in model.IDS


def test_every_page_is_there():
    files = {f.removesuffix(".qml") for f in os.listdir(PAGES)}
    assert files == set(model.IDS), files ^ set(model.IDS)
    assert {ident for ident, *_ in model.FIND} <= set(model.IDS)
    opened = set()
    for f in files:
        with open(os.path.join(PAGES, f + ".qml"), encoding="utf-8") as fh:
            opened |= set(re.findall(r'window\.open\("(\w+)"\)', fh.read()))
    assert opened <= files, opened - files


# ------------------------------------------------------------------ what programs write
def test_networks():
    assert network.profiles("Heimnetz:u1:802-11-wireless:yes\nCafé\\: oben:u2:802-11-wireless:no\nKabel:u3:802-3-ethernet:yes\n") == [
        {"name": "Heimnetz", "uuid": "u1", "auto": True}, {"name": "Café: oben", "uuid": "u2", "auto": False}]
    assert network.links("wlp1s0:wifi:connected:Heimnetz\nenp2s0:ethernet:unavailable:\n")[0] == {
        "device": "wlp1s0", "type": "wifi", "state": "connected", "name": "Heimnetz"}
    shown = network.details("IP4.ADDRESS[1]:192.168.0.20/24\nIP4.GATEWAY:192.168.0.1\nIP4.DNS[1]:1.1.1.1\nIP4.DNS[2]:9.9.9.9\nIP6.GATEWAY:--\n")
    assert [d["text"] for d in shown] == ["192.168.0.20", "192.168.0.1", "1.1.1.1, 9.9.9.9"]


def test_sound_devices_and_apps():
    volume = {"front-left": {"value_percent": "40%"}, "front-right": {"value_percent": "45%"}}
    sinks = [{"name": "hdmi", "description": "HDMI", "volume": volume, "mute": True, "properties": {}},
             {"name": "built-in", "description": "Audio", "volume": volume, "mute": False, "properties": {}, "active_port": "h",
              "ports": [{"name": "s", "description": "Lautsprecher"}, {"name": "h", "description": "Kopfhörer", "type": "Headphones"}]},
             {"name": "built-in.monitor", "description": "x", "volume": volume, "properties": {}}]
    found = sound.devices(sinks, "built-in")
    assert [d["value"] for d in found] == ["hdmi", "built-in"]
    assert found[1]["on"] and found[1]["volume"] == 45 and found[1]["text"].startswith("Kopfhörer")
    assert found[0]["icon"] == "monitor-symbolic" and found[1]["icon"] == "audio-headphones-symbolic"
    playing = sound.apps([{"index": 7, "volume": volume, "mute": False, "properties": {"application.name": "Firefox"}},
                          {"index": 8, "volume": volume, "properties": {"media.role": "event"}}])
    assert [a["name"] for a in playing] == ["Firefox"]


def screen(**more) -> str:
    modes = [{"id": "1", "size": {"width": 2560, "height": 1600}, "refreshRate": 165.02}, {"id": "2", "size": {"width": 2560, "height": 1600},
             "refreshRate": 60.0}, {"id": "3", "size": {"width": 1920, "height": 1200}, "refreshRate": 60.0}]
    out = {"id": 65, "name": "eDP-1", "connected": True, "enabled": True, "priority": 1, "modes": modes, "currentModeId": "2",
           "preferredModes": ["1"], "scale": 1.5, "rotation": 1, "pos": {"x": 0, "y": 0}}
    return json.dumps({"features": 7, "outputs": [{**out, **more}, {"id": 66, "name": "HDMI-A-1", "connected": False}]})


def test_screens():
    found = display.screens(screen())
    assert len(found) == 1 and found[0]["scalable"] and found[0]["scale"] == 150 and found[0]["width"] == 2560
    assert [s["value"] for s in found[0]["sizes"]] == ["1", "3"] and [r["value"] for r in found[0]["rates"]] == ["1", "2"]
    assert found[0]["rate"] == "2" and found[0]["title"] == display.title({"name": "eDP-1"})
    off = display.screens(screen(enabled=False, currentModeId=""))[0]   # a second screen that is switched off
    assert off["on"] is False and off["rates"] == [] and off["size"] == ""
    assert display.screens("") == [] and display.clock("600") == "06:00"


def test_battery():
    values = {"IsPresent": True, "Type": 2, "State": 2, "TimeToEmpty": 11400, "Percentage": 81.6, "EnergyRate": 8.04}
    shown = power.battery(values, [{"EnergyFull": 45, "EnergyFullDesign": 50, "ChargeCycles": 120}])
    assert (shown["percent"], shown["state"], shown["health"], shown["cycles"]) == (82, "discharging", 90, 120)
    assert power.battery({"IsPresent": False, "Type": 2}, []) == {"there": False}   # a computer without a battery
    assert "3" in power.duration(11400) and "10" in power.duration(11400)


def test_bluetooth_devices():
    objects = {"/org/bluez/hci0": {"org.bluez.Adapter1": {"Powered": True, "Alias": "PC"}},
               "/a": {"org.bluez.Device1": {"Adapter": "/org/bluez/hci0", "Alias": "Buds", "Paired": True, "Connected": True, "Icon": "audio-headset"},
                      "org.bluez.Battery1": {"Percentage": 70}},
               "/b": {"org.bluez.Device1": {"Adapter": "/org/bluez/hci0", "Name": "Box", "Alias": "Box", "RSSI": -50}},
               "/c": {"org.bluez.Device1": {"Adapter": "/org/bluez/hci0", "Alias": "11-22-33", "RSSI": -40}}}
    found = bluetooth.parse(objects)
    assert found["mine"][0]["battery"] == 70 and found["mine"][0]["on"]
    assert [n["name"] for n in found["near"]] == ["Box"]        # no name: nobody would know what it is
    assert bluetooth.parse({})["there"] is False


def test_look(tmp_path):
    assert look.hexa("47,123,246") == look.BLUE and look.hexa("#E7468C") == "#e7468c" and look.hexa("") == ""
    images = tmp_path / "NovaQuasar/contents/images"
    os.makedirs(images)
    (images / "1920x1080.jpg").write_bytes(b"x")
    (tmp_path / "NovaQuasar/metadata.json").write_text('{"KPlugin": {"Name": "Nova Quasar"}}')
    os.makedirs(tmp_path / "Empty/contents")
    (tmp_path / "a.png").write_bytes(b"x")
    assert [w["name"] for w in look.wallpapers([str(tmp_path)])] == ["Nova Quasar", "a"]
    layout = kde.Conf("x", [])
    layout.groups = kde.parse("[Containments][1]\nplugin=org.kde.plasma.folder\n[Containments][1][Wallpaper][org.kde.image][General]\n"
                              "Image=file:///usr/share/wallpapers/NovaQuasar/\n")
    assert look.current_wallpaper(layout) == "/usr/share/wallpapers/NovaQuasar"


def test_accent_colour_is_stored(monkeypatch):
    """The program of the desktop only shows it: without the entry the next change to light or dark would lose it."""
    written, called = [], []
    monkeypatch.setattr(kde, "write", lambda f, g, k, v, notify=True: written.append((k, v)))
    monkeypatch.setattr(look, "output", lambda *cmd, **kw: called.append(cmd) or "")
    look.paint("#e7468c")
    assert ("AccentColor", "231,70,140") in written and called[-1][-1] == "#e7468c"
    look.paint(look.BLUE)
    assert ("AccentColor", None) in written and called[-1][0] == "plasma-apply-colorscheme" and "--accent-color" not in called[-1]


def test_names_of_computers(tmp_path):
    def named(**files):
        for f in ("sys_vendor", "product_name", "product_version"):
            (tmp_path / f).write_text(files.get(f, "") + "\n")
        return device.model(str(tmp_path) + "/")
    assert named(sys_vendor="LENOVO", product_name="82XM", product_version="IdeaPad Slim 5") == "Lenovo IdeaPad Slim 5"
    assert named(sys_vendor="Dell Inc.", product_name="XPS 13 9310") == "Dell XPS 13 9310"
    assert named(sys_vendor="To Be Filled By O.E.M.", product_name="To Be Filled By O.E.M.") == ""


def test_folders_are_emptied_but_links_stay(tmp_path):
    precious = tmp_path / "precious"
    trash = tmp_path / "trash"
    os.makedirs(precious)
    os.makedirs(trash / "sub")
    (precious / "photo").write_text("x")
    (trash / "sub/f").write_text("x")
    os.symlink(precious, trash / "link")
    device.empty_folder(str(trash))
    assert os.listdir(trash) == [] and (precious / "photo").exists()
    os.symlink(precious, tmp_path / "other")
    device.empty_folder(str(tmp_path / "other"))
    assert (precious / "photo").exists()


def test_time_zones_and_languages():
    found = person.zones("Africa/Abidjan\nAmerica/Argentina/Buenos_Aires\nEurope/Berlin\nEtc/GMT\nUTC\n")
    assert [z["value"] for z in found] == ["Africa/Abidjan", "America/Argentina/Buenos_Aires", "Europe/Berlin", "UTC"]
    assert "Buenos Aires" in found[1]["text"]
    assert {x["value"] for x in person.languages("C\nC.utf8\nde_DE.utf8\nen_US.utf8\nPOSIX\n")} == {"de_DE.UTF-8", "en_US.UTF-8"}


def test_autostart(tmp_path):
    own, system = tmp_path / "own", tmp_path / "system"
    os.makedirs(own)
    os.makedirs(system)
    app = "[Desktop Entry]\nName={0}\nExec=x\nIcon=i\n"
    (system / "a.desktop").write_text(app.format("A"))
    (system / "part.desktop").write_text(app.format("Part") + "X-KDE-autostart-phase=1\n")
    (system / "gnome.desktop").write_text(app.format("G") + "OnlyShowIn=GNOME;\n")
    (own / "a.desktop").write_text("[Desktop Entry]\nHidden=true\n")
    (own / "b.desktop").write_text(app.format("B"))
    assert [(a["id"], a["on"], a["own"]) for a in apps.autostart(str(own), str(system))] == [("a.desktop", False, False), ("b.desktop", True, True)]


def test_no_part_hides_something_of_its_base():
    """Once ``_lock`` was a function of a part and the lock of its base at the same time."""
    from novaos.kit import Part
    own = {"_data", "_todo", "_lock", "_busy", "_came", "_work", "_take", "do", "show", "refresh"}
    for m in (apps, bluetooth, device, display, look, network, person, power, sound):
        for value in vars(m).values():
            if isinstance(value, type) and issubclass(value, Part) and value is not Part:
                assert not own & set(vars(value)), value


# ------------------------------------------------------------------ the window
@pytest.mark.alone
@pytest.mark.skipif(QT_VERSION < 0x060800, reason="NovaOS has Qt 6.8")
def test_every_page_opens(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("HOME", str(tmp_path))
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication

    from novaos import kit
    from novaos.settings import main
    for m in (kit, apps, device, display, look, network, person, power, sound, kde):   # no program of the system is asked
        if hasattr(m, "output"):
            monkeypatch.setattr(m, "output", lambda *cmd, **kw: "")
    monkeypatch.setattr(device.Storage, "read", lambda self: {**self.empty(), "weighed": True})
    said = []
    before = qInstallMessageHandler(lambda kind, where, text: said.append(text))
    try:
        app = QApplication.instance() or QApplication([])
        KEEP.append(app)   # QtQuick does not survive a second application in the same process
        made = main.parts()
        window = kit.Window(app, main.QML, made)
        assert window.root is not None, said
        for ident in model.IDS:
            window.root.open(ident)
            for _ in range(20):
                app.processEvents()
            assert window.root.property("page") == ident
        kit.QThreadPool.globalInstance().waitForDone(5000)
        app.processEvents()
        window.root.close()
        app.removeTranslator(window.texts)
        sip.delete(window.engine)   # before the parts it uses (an app just ends, see novaos.common.app.run)
    finally:
        qInstallMessageHandler(before)
    bad = [t for t in said if re.search(r"\.qml|QML|Error|undefined|assign", t)]
    assert not bad, "\n".join(bad)
