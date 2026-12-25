"""Neo AI: orders to the PC, conversations, the models and the engine."""

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QT_VERSION  # noqa: E402

from novaos.neo import engine, models, orders, talk  # noqa: E402

FIREFOX = {"id": "firefox-esr.desktop", "name": "Firefox ESR", "icon": "firefox-esr"}


@pytest.fixture(autouse=True)
def german(monkeypatch):
    monkeypatch.setattr(orders, "LANG", "de")
    monkeypatch.setattr(orders, "program", lambda name: dict(FIREFOX) if name in ("firefox", "browser") else None)
    monkeypatch.setattr(orders, "settings_page", lambda words: {"bluetooth": ("bluetooth", "B"), "bildschirm": ("display", "D")}.get(words.lower()))


# ------------------------------------------------------------------ orders
@pytest.mark.parametrize("said,kind,args", [
    ("Öffne Firefox", "open", {"id": "firefox-esr.desktop"}),
    ("öffne bitte mal Firefox!", "open", {"id": "firefox-esr.desktop"}),
    ("Kannst du mir bitte Firefox öffnen?", "open", {"id": "firefox-esr.desktop"}),
    ("mach mal den Browser auf", "open", {"id": "firefox-esr.desktop"}),
    ("Hey Neo, starte die App Firefox", "open", {"id": "firefox-esr.desktop"}),
    ("lauter", "louder", {}), ("mach mal leiser", "quieter", {}), ("Lautstärke auf 40 %", "volume", {"n": "40"}),
    ("stell die Lautstärke auf 25", "volume", {"n": "25"}), ("Ton aus", "sound", {"on": False}), ("mach den Ton an", "sound", {"on": True}),
    ("stumm", "mute", {}), ("Helligkeit auf 60 Prozent", "bright", {"n": "60"}), ("heller", "brighter", {}), ("mach es dunkler", "dimmer", {}),
    ("mach es dunkel", "dark", {"on": True}), ("Dunkelmodus an", "dark", {"on": True}), ("Dunkelmodus aus", "dark", {"on": False}),
    ("mach alles hell", "dark", {"on": False}), ("Nachtlicht an", "night", {"on": True}), ("schalte das WLAN aus", "wifi", {"on": False}),
    ("WLAN ausschalten", "wifi", {"on": False}), ("Bluetooth einschalten", "bluetooth", {"on": True}), ("turn off bluetooth", "bluetooth", {"on": False}),
    ("Mach einen Screenshot", "shot", {}), ("Bildschirm sperren", "lock", {}), ("fahr den PC runter", "off", {}), ("PC ausschalten", "off", {}),
    ("starte den PC neu", "again", {}), ("Neustart", "again", {}), ("such nach Updates", "updates", {}), ("Wie spät ist es?", "time", {}),
    ("welcher Tag ist heute?", "date", {}), ("Wie viel Akku habe ich noch?", "battery", {}), ("wie viel Speicher ist noch frei?", "space", {}),
    ("Timer 5 Minuten", "timer", {"n": "5"}), ("stell einen Timer auf 10 Minuten", "timer", {"n": "10"}), ("Set a timer for 10 minutes", "timer", {"n": "10"}),
    ("Erinnere mich in 20 Minuten an die Pizza", "remind", {"n": "20", "x": "die Pizza"}),
    ("notiere: Milch und Brot kaufen", "note", {"x": "Milch und Brot kaufen"}), ("google Wetter Berlin", "web", {"x": "Wetter Berlin"}),
    ("such im Internet nach gebrauchten Fahrrädern", "web", {"x": "gebrauchten Fahrrädern"}), ("Was kannst du?", "help", {}),
    ("öffne die Bluetooth-Einstellungen", "settings", {"page": "bluetooth"}), ("zeig mir die Einstellungen für den Bildschirm", "settings", {"page": "display"}),
])
def test_order(said, kind, args):
    got = orders.understand(said)
    assert got is not None and got.kind == kind
    assert {k: got.args.get(k) for k in args} == args


@pytest.mark.parametrize("said", [
    "Wie öffne ich Firefox?", "Schreib mir eine Einladung", "öffne dich für neue Ideen", "Was ist der Unterschied zwischen WLAN und LAN?",
    "Warum ist mein PC so laut?", "Erklär mir den Dunkelmodus", "Wie viel ist 2026 passiert?", "Schalte in deinem Text das Licht aus", "", "   ",
    "mach mir einen Plan für 10 Minuten Sport", "Öffne Firefox " + "und schreib dann einen sehr langen Text über alles " * 3, "öffne Photoshop",
    "Lösche alle meine Dateien", "Ruf 030 1234-5678 an", "Heute ist der 25.12.2026", "3-4 Leute", "lauter Fragen habe ich", "Bitte",
])
def test_no_order(said):
    got = orders.understand(said)
    assert got is None, got


@pytest.mark.parametrize("said,text", [
    ("Was ist 12 mal 7?", "12 mal 7 = 84"), ("12*7", "12*7 = 84"), ("15% von 80", "15% von 80 = 12"), ("Wie viel ist 100 geteilt durch 8", "100 geteilt durch 8 = 12,5"),
    ("wurzel aus 144", "wurzel aus 144 = 12"), ("(3+4)*2,5", "(3+4)*2,5 = 17,5"), ("1.250 plus 750", "1.250 plus 750 = 2000"), ("2 hoch 10", "2 hoch 10 = 1024"),
    ("250000 * 4", "250000 * 4 = 1.000.000"), ("5 : 0", None),
])
def test_sum(said, text):
    got = orders.understand(said)
    assert got.kind == "sum"
    if text:
        assert got.args["text"] == text
    else:
        assert "=" not in got.args["text"]


@pytest.mark.parametrize("said", ["9**9**9**9", "2 hoch 999999", "25.12.2026", "2026-12-25", "0301234567", "42", "__import__('os')", "a+b"])
def test_no_sum(said):
    assert orders.calculate(orders.plain(said)) is None


def test_switching_off_is_asked_first(monkeypatch):
    began = []
    monkeypatch.setattr(orders, "_start", lambda *cmd: began.append(cmd) or True)
    for kind, last in (("off", "off"), ("again", "restart"), ("sleep", "suspend")):
        done = orders.carry_out(orders.Order(kind))
        assert done.button and done.then.kind == kind and not began, "nothing happens before the button"
        orders.carry_out(done.then)
        assert began.pop()[-1] == last


def test_volume_stays_in_its_limits(monkeypatch):
    ran = []
    monkeypatch.setattr(orders, "_run", lambda *cmd, **kw: ran.append(cmd) or True)
    monkeypatch.setattr(orders, "_volume", lambda: 95)
    orders.carry_out(orders.Order("louder"))
    assert ran[-1][-1] == "100%"
    orders.carry_out(orders.Order("volume", {"n": "400"}))
    assert ran[-1][-1] == "100%"
    monkeypatch.setattr(orders, "_volume", lambda: None)
    assert not orders.carry_out(orders.Order("louder")).good


@pytest.mark.parametrize("args,sec", [({"n": "5", "unit": "minuten"}, 300), ({"n": "30", "unit": "sekunden"}, 30), ({"n": "2", "unit": "stunden"}, 7200),
                                      ({"n": "2", "unit": "h"}, 7200), ({"n": "9", "unit": "min"}, 540), ({"n": "45", "unit": "sec"}, 45)])
def test_seconds(args, sec):
    assert orders.seconds(args) == sec


def test_timer(monkeypatch):
    set_ = []
    monkeypatch.setattr(orders, "_alarm", lambda sec, title, text: set_.append((sec, title)) or True)
    assert orders.carry_out(orders.Order("timer", {"n": "10", "unit": "minuten"})).good and set_[-1][0] == 600
    orders.carry_out(orders.Order("remind", {"n": "1", "unit": "stunde", "x": "die Pizza"}))
    assert set_[-1] == (3600, "die Pizza")
    assert not orders.carry_out(orders.Order("timer", {"n": "99", "unit": "stunden"})).good and len(set_) == 2


def test_battery(tmp_path):
    (tmp_path / "AC").mkdir()
    (tmp_path / "AC" / "type").write_text("Mains\n")
    assert not orders._battery(str(tmp_path)).good
    bat = tmp_path / "BAT0"
    bat.mkdir()
    for name, value in (("type", "Battery"), ("capacity", "73"), ("status", "Discharging")):
        (bat / name).write_text(value + "\n")
    done = orders._battery(str(tmp_path))
    assert done.good and "73" in done.text


# ------------------------------------------------------------------ what is shown
def test_an_answer_never_loads_anything():
    out = talk.tame("a <img src=http://x/y.png> ![pic](http://x/z.png) & `<b>` ``x < y``")
    assert "<img" not in out and "![" not in out and "&lt;img" in out
    assert "`<b>`" in out and "``x < y``" in out      # code is shown as it is


def test_blocks():
    text = "So geht es:\n\n```python\nprint('<b>')\n\nx = 1\n```\nFertig.\n"
    assert talk.blocks(text) == [{"kind": "text", "text": "So geht es:", "lang": ""},
                                 {"kind": "code", "text": "print('<b>')\n\nx = 1", "lang": "python"},
                                 {"kind": "text", "text": "Fertig.", "lang": ""}]
    assert talk.blocks("```\nnoch offen")[0] == {"kind": "code", "text": "noch offen", "lang": ""}      # while it is being written
    assert talk.blocks("") == []


@pytest.mark.parametrize("raw,shown", [
    (r"$$45 \text{ Minuten} / 60 = 0,75$$", "**45 Minuten / 60 = 0,75**"), (r"\(a^2 + b^2 = c^2\)", "a² + b² = c²"), (r"$\frac{90}{0,75} = 120$", "(90) / (0,75) = 120"),
    (r"$x \times 3 = 9$", "x × 3 = 9"), ("Das kostet 5$ oder 7$.", "Das kostet 5$ oder 7$."), ("Preis: $5 und $7", "Preis: $5 und $7"),
])
def test_simple_sums(raw, shown):
    assert talk.simple_sums(raw).strip() == shown


def test_title():
    assert talk.title_of("Hallo\n Welt") == "Hallo Welt"
    long = talk.title_of("Kannst du mir bitte einmal ganz ausführlich erklären, wie das geht?")
    assert long.endswith(" …") and len(long) <= 46


def test_group():
    day = 1798200000
    assert [talk.group(day - d * 86400, day) for d in (0, 1, 3, 30)] == [talk._("Today"), talk._("Yesterday"), talk._("This week"), talk._("Older")]


# ------------------------------------------------------------------ what the model gets
def test_messages_leave_out_orders_and_empty_answers():
    model = models.BY_ID["neo-1"]
    chat = [{"role": "you", "text": "lauter"}, {"role": "neo", "text": "", "order": {"text": "Lautstärke: 60 %"}},
            {"role": "you", "text": "Hallo", "files": [{"name": "a.txt", "text": "ABC"}]}, {"role": "neo", "text": "Hi"}, {"role": "you", "text": "Weiter"}]
    out = talk.messages(chat, model)
    assert [m["role"] for m in out] == ["system", "user", "assistant", "user"]
    assert "a.txt" in out[1]["content"] and "ABC" in out[1]["content"] and "Hallo" in out[1]["content"]
    assert model.name in out[0]["content"] and model.behind in out[0]["content"]      # Neo says honestly what is behind it


def test_only_the_newest_fits():
    lines = [{"role": "user" if i % 2 == 0 else "assistant", "content": str(i) * 100} for i in range(21)]
    out = talk.fitting(lines, 1150)
    assert out[-1] is lines[-1] and out[0]["role"] == "user" and len(out) == 5
    huge = [{"role": "user", "content": "x" * 99999}]
    assert talk.fitting(huge, 650) == huge


def test_files(tmp_path):
    (tmp_path / "a.txt").write_text("Hallo Welt\n\n\n\n\nEnde", encoding="utf-8")
    assert talk.read_file(str(tmp_path / "a.txt")) == {"name": "a.txt", "text": "Hallo Welt\n\nEnde", "cut": False}
    (tmp_path / "b.bin").write_bytes(b"\0\1\2")
    (tmp_path / "leer.txt").write_text("  \n")
    for name in ("b.bin", "leer.txt", "fehlt.txt"):
        with pytest.raises(talk.Failed):
            talk.read_file(str(tmp_path / name))
    (tmp_path / "lang.txt").write_text("Wort " * 9000)
    cut = talk.read_file(str(tmp_path / "lang.txt"))
    assert cut["cut"] and len(cut["text"]) == 16000


def test_docx(tmp_path):
    import zipfile

    with zipfile.ZipFile(tmp_path / "a.docx", "w") as box:
        box.writestr("word/document.xml", "<w:p><w:t>Eins &amp; zwei</w:t></w:p><w:p><w:t>Drei</w:t></w:p>")
    assert talk.read_file(str(tmp_path / "a.docx"))["text"] == "Eins & zwei\nDrei"


# ------------------------------------------------------------------ conversations in files
def test_store(tmp_path):
    store = talk.Store(str(tmp_path / "chats"))
    assert store.list() == []
    for i in (1, 2):
        store.save({"id": f"c{i}", "title": f"T{i}", "changed": 100.0 + i, "lines": [{"role": "you", "text": "ä"}]})
    assert [c["id"] for c in store.list()] == ["c2", "c1"]
    assert store.load("c1")["lines"][0]["text"] == "ä"
    assert (tmp_path / "chats" / "c1.json").stat().st_mode & 0o77 == 0, "only for this user"
    (tmp_path / "chats" / "kaputt.json").write_text("{")
    (tmp_path / "chats" / "fremd.json").write_text("[]")
    assert len(store.list()) == 2 and store.load("kaputt") is None
    store.remove("c1")
    assert [c["id"] for c in store.list()] == ["c2"]


# ------------------------------------------------------------------ models
def test_models_are_named_honestly():
    for m in models.MODELS:
        assert re.fullmatch(r"[0-9a-f]{64}", m.sha256) and re.fullmatch(r"[0-9a-f]{40}", m.rev) and m.size > 5e8
        assert m.behind and m.licence and m.url.startswith("https://huggingface.co/") and m.rev in m.url
    assert len({m.sha256 for m in models.MODELS}) == len(models.MODELS)


def test_advice():
    assert models.advised(16.5) == "neo-1" and models.advised(7.4) == "neo-1" and models.advised(3.8) == "lanev-56"
    small, big = models.BY_ID["lanev-56"], models.BY_ID["neo-pro"]
    assert models.fits(small, 2.0) and not models.fits(big, 4.5) and models.fits(big, 6.0)


@pytest.fixture
def server(tmp_path, monkeypatch):
    """A small web server that knows ranges and can be unreliable."""
    import hashlib
    import http.server

    data = bytes(range(256)) * 12000
    seen = {"ranges": [], "cut": 0, "ignore": False}

    class Files(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            begin = int(re.search(r"bytes=(\d+)-", self.headers.get("Range", "bytes=0-"))[1])
            seen["ranges"].append(begin)
            begin = 0 if seen["ignore"] else begin
            part = data[begin:]
            self.send_response(206 if begin or not seen["ignore"] else 200)
            self.send_header("Content-Length", str(len(part)))
            self.end_headers()
            if seen["cut"]:
                seen["cut"] -= 1
                part = part[:len(part) // 2]
            self.wfile.write(part)

        def log_message(self, *args):
            pass

    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Files)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setattr(models, "SITE", f"http://127.0.0.1:{web.server_port}/{{file}}")
    monkeypatch.setattr(models, "BLOCK", 100_000)
    model = models.Model("probe", "Probe", "", "", "", "r", "v", "probe.gguf", len(data), hashlib.sha256(data).hexdigest(), 1)
    yield model, data, seen
    web.shutdown()


def test_fetch(server):
    model, data, seen = server
    models.fetch(model, lambda n: None, threading.Event())
    assert Path(model.path).read_bytes() == data and models.there(model) and seen["ranges"] == [0]


def test_fetch_goes_on_where_it_was(server):
    model, data, seen = server
    stop = threading.Event()
    with pytest.raises(models.Stopped):
        models.fetch(model, lambda n: stop.set() if n > 500_000 else None, stop)
    half = os.path.getsize(model.path + ".part")
    assert 0 < half < len(data) and not models.there(model)
    models.fetch(model, lambda n: None, threading.Event())
    assert seen["ranges"][-1] == half and Path(model.path).read_bytes() == data


def test_fetch_when_the_line_breaks(server, monkeypatch):
    model, data, seen = server
    seen["cut"] = 2
    waits = []

    class Stop:
        is_set = staticmethod(lambda: False)
        wait = staticmethod(lambda sec: waits.append(sec) and False)

    models.fetch(model, lambda n: None, Stop())
    assert Path(model.path).read_bytes() == data and len(seen["ranges"]) == 3 and len(waits) == 2


def test_fetch_when_the_server_starts_again(server):
    model, data, seen = server
    os.makedirs(models.folder())
    Path(model.path + ".part").write_bytes(data[:300_000])
    seen["ignore"] = True
    models.fetch(model, lambda n: None, threading.Event())
    assert Path(model.path).read_bytes() == data


def test_a_damaged_file_is_never_used(server):
    model, data, _seen = server
    os.makedirs(models.folder())
    Path(model.path + ".part").write_bytes(b"x" * 300_000)
    with pytest.raises(models.Failed):
        models.fetch(model, lambda n: None, threading.Event())
    assert not models.there(model) and os.path.getsize(model.path + ".part") == 0


def test_fetch_needs_room(server, monkeypatch):
    model, _data, seen = server
    monkeypatch.setattr(models.shutil, "disk_usage", lambda path: type("U", (), {"free": 10_000})())
    with pytest.raises(models.Failed):
        models.fetch(model, lambda n: None, threading.Event())
    assert seen["ranges"] == []


# ------------------------------------------------------------------ engine
def test_command_stays_on_this_pc():
    cmd = engine.command("/m.gguf", "/run/x/neo.sock", 3)
    assert cmd[cmd.index("--host") + 1] == "/run/x/neo.sock" and "--offline" in cmd and "--no-ui" in cmd and "--port" not in cmd


def test_threads():
    assert [engine.threads(n) for n in (1, 2, 4, 8, 32)] == [1, 2, 3, 7, 12]


FAKE = r'''#!/usr/bin/env python3
import http.server, json, os, socketserver, sys, time
sock = sys.argv[sys.argv.index("--host") + 1]
model = sys.argv[sys.argv.index("--model") + 1]
if "kaputt" in model:
    print("error: failed to load model", file=sys.stderr); sys.exit(1)
if "voll" in model:
    print("ggml: failed to allocate buffer, not enough memory", file=sys.stderr); sys.exit(1)
class H(http.server.BaseHTTPRequestHandler):
    def address_string(self): return ""
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        said = body["messages"][-1]["content"]
        if said == "zu lang":
            raw = b'{"error": {"message": "the request exceeds the available context size"}}'
            self.send_response(400); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw); return
        self.send_response(200); self.end_headers()
        def out(**delta):
            self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": delta}]}).encode() + b"\n\n"); self.wfile.flush()
        if body["chat_template_kwargs"]["enable_thinking"]: out(reasoning_content="hm")
        if said == "ewig":
            for i in range(200): out(content="x"); time.sleep(0.05)
        if said == "stirb": out(content="x"); os._exit(3)
        for piece in ("Hal", "lo ", "\u00e4"): out(content=piece)
        self.wfile.write(b'data: {"choices": [{"delta": {}, "finish_reason": "stop"}], "timings": {"predicted_n": 3, "predicted_per_second": 9.5}}\n\ndata: [DONE]\n\n')
class S(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
time.sleep(0.2)
S(sock, H).serve_forever()
'''


@pytest.fixture
def neo(tmp_path, monkeypatch):
    program = tmp_path / "llama-server"
    program.write_text(FAKE)
    program.chmod(0o755)
    monkeypatch.setattr(engine, "PROGRAM", str(program))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    e = engine.Engine()
    yield e
    e.end()


def test_engine_answers(neo):
    neo.begin("/gut.gguf")
    neo.ready()
    assert neo.runs("/gut.gguf") and not neo.runs("/anders.gguf")
    said = []
    out = neo.ask([{"role": "user", "content": "Hi"}], True, lambda kind, text: said.append((kind, text)))
    assert said == [("thought", "hm"), ("text", "Hal"), ("text", "lo "), ("text", "ä")]
    assert out == {"why": "stop", "tokens": 3, "speed": 9.5}
    folder = Path(neo._dir)
    assert folder.stat().st_mode & 0o77 == 0, "the socket is only for this user"
    neo.end()
    assert not folder.exists() and not neo.runs("/gut.gguf")


def test_engine_stops_in_the_middle(neo):
    neo.begin("/gut.gguf")
    neo.ready()
    said = []

    def took(kind, text):
        said.append(text)
        if len(said) == 3:
            neo.stop()

    assert neo.ask([{"role": "user", "content": "ewig"}], False, took)["why"] == "stopped"
    assert len(said) < 20
    assert neo.ask([{"role": "user", "content": "Hi"}], False, lambda *a: None)["why"] == "stop"      # and goes on afterwards


@pytest.mark.parametrize("model", ["/kaputt.gguf", "/voll.gguf"])
def test_engine_does_not_start(neo, model):
    neo.begin(model)
    with pytest.raises(engine.Failed) as why:
        neo.ready()
    assert (engine._("There is not enough free memory for this model. Close other apps or choose a smaller model.") == str(why.value)) == ("voll" in model)


def test_engine_says_what_went_wrong(neo):
    neo.begin("/gut.gguf")
    neo.ready()
    with pytest.raises(engine.Failed) as why:
        neo.ask([{"role": "user", "content": "zu lang"}], False, lambda *a: None)
    assert str(why.value) == engine._("This conversation is too long for the model. Start a new chat or attach less.")
    with pytest.raises(engine.Failed):
        neo.ask([{"role": "user", "content": "stirb"}], False, lambda *a: None)


# ------------------------------------------------------------------ the window
WINDOW = r'''
import json, os, sys, time
sys.path.insert(0, {src!r})
from novaos.neo import engine, main, models
from novaos.kit import Window
from novaos.common.app import create_app
engine.PROGRAM = {program!r}
engine.Engine.installed = staticmethod(lambda: True)
app = create_app("org.novaos.Neo", "Neo AI", "nova-neo")
def wait(test, sec=20):
    end = time.time() + sec
    while time.time() < end:
        app.processEvents(); time.sleep(0.01)
        if test(): return True
    return False
from PyQt6.QtCore import qInstallMessageHandler
loud = []
qInstallMessageHandler(lambda kind, where, text: loud.append(text))
w = Window(app, main.QML, main.parts())
main.connect(w)
talk, known, root = w.parts["Talk"], w.parts["Models"], w.root
out = {{"open": root is not None}}
wait(lambda: known.data["ready"])
waits = []
talk.needsModel.connect(lambda: waits.append(1))
main.fulfil(w, "ask:12*7")                      # an order needs no model
wait(lambda: len(talk.lines.rows) == 2 and not talk.state)
out["order"] = talk.lines.rows[-1]["order"]["text"]
main.fulfil(w, "ask:Hallo du")
out["asks for a model"] = len(waits)
os.makedirs(models.folder(), exist_ok=True)
small = models.BY_ID["lanev-56"]
with open(small.path, "wb") as fh: fh.truncate(small.size)
known.came.emit("lanev-56")                     # the model is there: the question is asked now
out["answered"] = wait(lambda: len(talk.lines.rows) == 2 and not talk.state)
out["answer"] = talk.lines.rows[-1]["text"]
out["chats"] = [c["title"] for c in talk.chats]
talk.ask("ewig"); wait(lambda: talk.state == "write"); talk.stop(); wait(lambda: False, 0.3)
out["stopped"] = [talk.lines.rows[-1]["state"], talk.state]
main.fulfil(w, "models"); wait(lambda: False, 0.4)
out["page"] = root.property("page")
root.setProperty("width", 500); wait(lambda: False, 0.4)
talk.fresh(); main.fulfil(w, "ask:Hallo"); wait(lambda: len(talk.lines.rows) == 2 and not talk.state)
talk.remove(talk.here); wait(lambda: False, 0.3)
out["empty again"] = talk.here == ""
talk.close()
out["loud"] = [t for t in loud if ".qml" in t]
print("RESULT " + json.dumps(out)); sys.stdout.flush(); os._exit(0)
'''


@pytest.mark.alone
@pytest.mark.skipif(QT_VERSION < 0x060800, reason="NovaOS has Qt 6.8")
def test_window(tmp_path):
    program = tmp_path / "llama-server"
    program.write_text(FAKE)
    program.chmod(0o755)
    env = {**os.environ, "HOME": str(tmp_path), "XDG_DATA_HOME": str(tmp_path / "data"), "XDG_CONFIG_HOME": str(tmp_path / "conf"),
           "XDG_RUNTIME_DIR": str(tmp_path), "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software", "LANG": "C.UTF-8"}
    res = subprocess.run([sys.executable, "-B", "-c", WINDOW.format(src=str(ROOT / "src"), program=str(program))], capture_output=True, text=True,
                         timeout=90, env=env, cwd=tmp_path)
    line = next((x for x in res.stdout.splitlines() if x.startswith("RESULT ")), None)
    assert line, res.stderr[-3000:]
    out = json.loads(line[7:])
    assert out.pop("loud") == []
    assert out == {"open": True, "order": "12*7 = 84", "asks for a model": 1, "answered": True, "answer": "Hallo ä", "chats": ["Hallo du", "12*7"],
                   "stopped": ["stopped", ""], "page": "models", "empty again": True}
