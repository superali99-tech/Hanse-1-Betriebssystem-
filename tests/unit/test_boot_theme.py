"""The boot screen (Plymouth script): pictures exist, and nothing visible is lost.

In Plymouth's script language a name that is first used inside a function is local: a picture
stored in it disappears as soon as the function ends. That is how the texts "Updates are being
installed" and the password question of encrypted drives were invisible before NovaOS 3."""

import os
import re
import shutil
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
THEME = os.path.join(ROOT, "packages", "novaos-desktop", "root", "usr", "share", "plymouth", "themes", "novaos")
ASSIGN = re.compile(r"(?<![\w.\])])([A-Za-z_]\w*)((?:\.\w+|\[[^\]]*\])*)\s*(?:=(?!=)|[-+*/]=|\+\+|--)")


def functions(code: str):
    """(name, parameters, body, start, end) of every function."""
    for m in re.finditer(r"\bfun\s+(\w*)\s*\(([^)]*)\)\s*\{", code):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(code[i], 0)
            i += 1
        yield m.group(1), [p.strip() for p in m.group(2).split(",") if p.strip()], code[m.end():i - 1], m.start(), i


def lost_names(code: str) -> list[str]:
    """Names that are set in a function without being declared (local.x) or existing outside."""
    code = re.sub(r"#.*", "", code)
    funcs = list(functions(code))
    outside, pos = "", 0
    for _, _, _, start, end in funcs:
        outside += code[pos:start]
        pos = end
    outside += code[pos:]
    known = {m.group(1) for m in ASSIGN.finditer(outside)}
    lost = []
    for name, params, body, _, _ in funcs:
        declared = set(params) | set(re.findall(r"\blocal\.(\w+)", body))
        for m in ASSIGN.finditer(body):
            if m.group(1) != "local" and m.group(1) not in known | declared:
                lost.append(f"{name}: {m.group(1)}{m.group(2)}")
    return lost


def script() -> str:
    with open(os.path.join(THEME, "novaos.script"), encoding="utf-8") as fh:
        return fh.read()


def pictures(code: str) -> set[str]:
    names = {n if n.endswith(".png") else n + ".png" for n in re.findall(r'(?:Image|picture)\("([\w.]+)"\s*[,)]', code)}
    if '"ring" + i' in code:
        names |= {f"ring{i}.png" for i in range(5)}
    return names


def test_checker_finds_the_old_mistake():
    old = 'fun message_callback(text) {\n    m.image = Image.Text(text, 1, 1, 1);\n    m.sprite = Sprite(m.image);\n}\n'
    assert lost_names(old) == ["message_callback: m.image", "message_callback: m.sprite"]
    assert lost_names("m.sprite = Sprite();\n" + old) == []


def test_nothing_visible_is_lost():
    assert lost_names(script()) == []


def test_brackets_and_callbacks():
    code = re.sub(r"#.*", "", script())
    for a, b in ("()", "{}", "[]"):
        assert code.count(a) == code.count(b)
    names = {f[0] for f in functions(code)}
    used = re.findall(r"Plymouth\.Set\w+Function\((\w+)\)", code)
    assert len(used) >= 10 and set(used) <= names


def test_pictures_exist():
    names = pictures(script())
    assert {"logo.png", "glow.png", "wordmark.png", "entry.png", "ring4.png"} <= names
    for name in names:
        assert os.path.exists(os.path.join(THEME, name)), name


def test_novaos2_theme_is_complete(tmp_path):
    """novaos-2 gets the same animation with its own wordmark and glow."""
    stage = tmp_path / "stage"
    shutil.copytree(os.path.join(ROOT, "packages", "novaos-2", "root"), stage)
    subprocess.run(["bash", os.path.join(ROOT, "packages", "novaos-2", "build.sh"), str(stage)],
                   env=dict(os.environ, NOVAOS_ROOT=ROOT), check=True, capture_output=True)
    theme = stage / "usr" / "share" / "plymouth" / "themes" / "novaos2"
    code = (theme / "novaos2.script").read_text(encoding="utf-8")
    assert code == script()
    for name in pictures(code):
        assert (theme / name).exists(), name
    with open(os.path.join(THEME, "wordmark.png"), "rb") as fh:
        assert (theme / "wordmark.png").read_bytes() != fh.read()
    conf = (theme / "novaos2.plymouth").read_text(encoding="utf-8")
    assert "ScriptFile=/usr/share/plymouth/themes/novaos2/novaos2.script" in conf


def test_update_screen_text(monkeypatch):
    """The percentage goes to the ring; the text is sent once, not with every percent."""
    from novaos.updates import scheduled

    sent = []
    monkeypatch.setattr(scheduled.shutil, "which", lambda n: "/usr/bin/plymouth")
    monkeypatch.setattr(scheduled.subprocess, "run",
                        lambda args, **kw: sent.append(args[1:]) or subprocess.CompletedProcess(args, 0))
    splash = scheduled.Splash("NovaOS 2")
    for p in (0, 1.4, 1.9, 50, 100):
        splash.progress(p)
    texts = [a[1] for a in sent if a[0] == "display-message"]
    assert [a[1] for a in sent if a[0] == "system-update"] == [f"--progress={n}" for n in (0, 1, 50, 100)]
    assert len(texts) == 1 and "NovaOS 2" in texts[0] and "%" not in texts[0] and len(texts[0].encode()) < 250
