import os
import re
import subprocess
import sys

from novaos.locale.de import MESSAGES

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def test_all_strings_translated():
    res = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "extract-strings.py"), "--missing", "de"],
                         capture_output=True, text=True)
    assert res.returncode == 0, "untranslated strings:\n" + res.stdout


def test_placeholders_preserved():
    for src, dst in MESSAGES.items():
        assert set(re.findall(r"\{\w+\}", src)) == set(re.findall(r"\{\w+\}", dst)), src
        assert re.findall(r"%\d", src) == sorted(re.findall(r"%\d", dst)), src


def test_amount(monkeypatch):
    from novaos.common import i18n
    texts = ("1 update available", "{n} updates available")
    assert [i18n.amount(n, *texts) for n in (0, 1, 2)] == ["0 updates available", "1 update available", "2 updates available"]
    monkeypatch.setattr(i18n, "_catalog", MESSAGES)
    assert [i18n.amount(n, *texts) for n in (1, 21)] == ["1 Update verfügbar", "21 Updates verfügbar"]
