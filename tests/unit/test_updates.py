import importlib.machinery
import os
import sys
import time
import types

from novaos.updates import apt
from novaos.updates.apt import parse_helper_line, parse_upgradable

APT_OUT = """Listing...
firefox-esr/stable-security 140.16.0esr-1~deb13u1 amd64 [upgradable from: 140.15.0esr-1~deb13u1]
libc6/stable 2.41-12+deb13u5 amd64 [upgradable from: 2.41-12+deb13u4]
tzdata/stable-updates,stable-updates 2026b-0+deb13u1 all [upgradable from: 2026a-0+deb13u1]
"""


def test_parse_upgradable():
    ups = parse_upgradable(APT_OUT)
    assert [u.name for u in ups] == ["firefox-esr", "libc6", "tzdata"]  # security first
    assert ups[0].security and not ups[1].security
    assert ups[0].old == "140.15.0esr-1~deb13u1" and ups[0].new == "140.16.0esr-1~deb13u1"


def test_helper_lines():
    assert parse_helper_line("PROGRESS 42 Unpacking foo\n") == ("progress", 42, "Unpacking foo")
    assert parse_helper_line("ERROR broken")[0] == "error"
    assert parse_helper_line("DONE")[0] == "done"
    assert parse_helper_line("LOG Get:1 http://deb.debian.org")[0] == "log"


def test_whatsnew_reads_german_or_english(tmp_path):
    from novaos.updates.main import whatsnew
    f = tmp_path / "whatsnew-pc.txt"
    f.write_text("# comment\nGlas-Design|Glass design\n\nNur Deutsch\n", encoding="utf-8")
    assert whatsnew(str(f), german=True) == ["Glas-Design", "Nur Deutsch"]
    assert whatsnew(str(f), german=False) == ["Glass design", "Nur Deutsch"]
    assert whatsnew(str(tmp_path / "missing.txt"), german=True) == []
    f.write_text("NovaOS 3 holen|Get NovaOS 3|<3\nGlas-Design|Glass design\n", encoding="utf-8")
    assert whatsnew(str(f), german=True, have=2) == ["NovaOS 3 holen", "Glas-Design"]
    assert whatsnew(str(f), german=False, have=3) == ["Glass design"]


def test_news_of_this_update():
    from novaos.updates.main import whatsnew
    path = os.path.join(os.path.dirname(__file__), "..", "..", "src", "data", "whatsnew-pc.txt")
    with_2, with_3, with_4 = (whatsnew(path, german=True, have=n) for n in (2, 3, 4))
    assert "NovaOS 4 Beta holen" in with_2[0] and "NovaOS 4 Beta holen" in with_3[0]
    assert [n for n in with_2 if "NovaOS 3 holen" in n] and not [n for n in with_3 if "NovaOS 3 holen" in n]
    assert not [n for n in with_4 if " holen“" in n]
    assert not [n for n in with_2 + whatsnew(path, german=False, have=1) if "|" in n or "<" in n]


def test_time_of_the_last_search(tmp_path):
    """The lists carry the date of the file on the server, not the time of the search."""
    from novaos.updates.apt import lists_age_seconds
    (tmp_path / "partial").mkdir()
    (tmp_path / "lock").touch()
    assert lists_age_seconds(str(tmp_path)) is None              # never searched
    now = time.time()
    release = tmp_path / "deb.debian.org_debian_dists_trixie_InRelease"
    release.touch()
    os.utime(release, (now - 40 * 86400,) * 2)
    os.utime(tmp_path / "partial", (now - 600,) * 2)
    assert 595 < lists_age_seconds(str(tmp_path)) < 700
    (tmp_path / "partial").rmdir()
    assert lists_age_seconds(str(tmp_path)) > 39 * 86400
    assert lists_age_seconds(str(tmp_path / "missing")) is None


def test_progress_text_in_german(monkeypatch):
    from novaos.locale.de import MESSAGES

    monkeypatch.setattr(apt, "_", lambda text: MESSAGES[text])
    for english, german in (
        ("Preparing NovaOS 3", "NovaOS 3 wird vorbereitet"),
        ("NovaOS 3 is ready", "NovaOS 3 ist bereit"),
        ("Download: Retrieving file 2 of 7 (3s remaining)", "Datei 2 von 7 wird heruntergeladen"),
        ("Unpacking novaos-3 (all)", "novaos-3 wird entpackt"),
        ("Preparing to configure novaos-3 (all)", "novaos-3 wird eingerichtet"),
        ("Installed novaos-3 (all)", "Installiert: novaos-3"),
        ("Running post-installation trigger libc-bin", "Wird abgeschlossen …"),
        ("Creating the start files", "Startdateien werden erstellt – das kann einen Moment dauern …"),
        ("something new", "something new"),
    ):
        assert apt.progress_text(english) == german


FAKE_APT = """#!{python}
import os, sys, time
fd = int([a for a in sys.argv if a.startswith("APT::Status-Fd=")][0].split("=")[1])
os.write(fd, b"dlstatus:1:50:Retrieving file 1 of 2\\npmstatus:dpkg-exec:0:Running dpkg\\n"
             b"pmstatus:novaos-3:80:Installed novaos-3 (all)\\nbroken line\\npmstatus:x:?:no number\\n")
time.sleep(1)
print("Processing triggers for initramfs-tools (0.148.4) ...", flush=True)
print("update-initramfs: Generating /boot/initrd.img-6.12-amd64", flush=True)
time.sleep(1.5)
os.write(fd, b"pmerror:novaos-3:90:no space left\\n")
sys.exit(3)
"""


def test_helper_reports_at_once(tmp_path, monkeypatch, capsys):
    """Several messages of apt in one go must not wait for the next one, and the last step has a text."""
    path = os.path.join(os.path.dirname(__file__), "..", "..", "src", "data", "libexec", "nova-apt-helper")
    loader = importlib.machinery.SourceFileLoader("nova_apt_helper", path)
    helper = types.ModuleType(loader.name)
    exec(compile(loader.get_data(path), path, "exec"), helper.__dict__)      # no __pycache__ next to the helper
    (tmp_path / "apt-get").write_text(FAKE_APT.format(python=sys.executable), encoding="utf-8")
    (tmp_path / "apt-get").chmod(0o755)
    monkeypatch.setitem(helper.ENV, "PATH", str(tmp_path))
    seen, start = [], time.monotonic()
    monkeypatch.setattr(helper, "out", lambda line: seen.append((time.monotonic() - start, line)))
    assert helper.run_apt(["full-upgrade"], (0, 100)) == 3
    lines = [line for _t, line in seen]
    assert lines == [
        "PROGRESS 25 Download: Retrieving file 1 of 2", "PROGRESS 50 Running dpkg",
        "PROGRESS 90 Installed novaos-3 (all)", "LOG Processing triggers for initramfs-tools (0.148.4) ...",
        "LOG update-initramfs: Generating /boot/initrd.img-6.12-amd64", "PROGRESS 90 Creating the start files",
        "ERROR novaos-3: no space left"]
    times = [t for t, _line in seen]
    assert times[2] - times[0] < .5 and times[6] - times[5] > 1
