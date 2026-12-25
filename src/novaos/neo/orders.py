"""What NovaOS does itself when it is asked in the chat: opening apps, louder, darker, WLAN, screenshot, timer, sums.

Only clear, short orders are taken ("öffne Firefox", "Lautstärke auf 40"); everything else is a question for the model.
Nothing here deletes anything, and switching off or restarting is asked first."""

from __future__ import annotations

import ast
import datetime
import math
import operator
import os
import re
import shutil
import subprocess
import unicodedata
from dataclasses import dataclass, field

from novaos.common.i18n import LANG, _, number

LONGEST = 90                 # characters: a longer text is a question or a job for the model
FILLER = (r"(?:hey|hallo|ok|okay) neo|neo|bitte|(?<!\d )mal(?! \d)|mir|doch|jetzt|kurz|schnell|eben|gleich|einmal|für mich|"
          r"kannst du|könntest du|würdest du|ich möchte|ich will|please|can you|could you|would you|for me|now|just")


@dataclass
class Order:
    kind: str
    args: dict = field(default_factory=dict)


@dataclass
class Done:
    """What the chat shows: a sentence, a sign, and perhaps one button (``then``: an order that button carries out)."""
    text: str
    icon: str
    good: bool = True
    button: str = ""
    then: Order | None = None


def plain(text: str) -> str:
    """Lower case, without polite words and without the full stop at the end."""
    text = unicodedata.normalize("NFC", text).lower().strip()
    text = re.sub(r"[!?.…]+$", "", text).strip()
    text = re.sub(r"[„“”\"«»]", "", text)
    text = re.sub(r",(?!\d)|(?<!\d),", " , ", text)
    text = re.sub(rf"(?<![\w-])(?:{FILLER})(?![\w-])", " ", text)
    return " ".join(text.replace(" , ", ", ").strip(" ,").split())


# ------------------------------------------------------------------ what is meant
OPEN = [r"(?:öffne|starte|open|launch|start|run) (?:(?:die|das|den|the) )?(?:(?:app|programm|anwendung) )?(?P<x>.+?)(?: app)?",
        r"(?:mach|mache) (?:(?:die|das|den) )?(?:app )?(?P<x>.+?) auf", r"(?:(?:die|das|den) )?(?:app )?(?P<x>.+?) (?:öffnen|starten|aufmachen)"]
ON = r"(?P<on>an|ein|on)"
OFF = r"(?P<off>aus|ab|off)"
SWITCH = rf"(?:(?:schalte?|mache?|stelle?|turn|switch) )?(?:(?:das|den|die|the) )?{{0}}(?:modus|mode)? (?:{ON}|{OFF})(?:schalten|stellen|machen|gemacht)?"
SWITCH_EN = rf"(?:turn|switch) (?:{ON}|{OFF}) (?:the )?{{0}}(?: ?mode)?"
SWITCHES = {
    "dark": r"(?:dunkel|dunkler |dunklen |dunkles design|dark|dark ?mode|nacht)", "light": r"(?:hell|heller |hellen |helles design|light|light ?mode)",
    "night": r"(?:nachtlicht|blaulichtfilter|night light|blue light filter)", "wifi": r"(?:wlan|wifi|wi-fi)", "bluetooth": r"(?:bluetooth)",
    "sound": r"(?:ton|sound|lautsprecher|speakers?)", "quiet": r"(?:nicht stören|bitte nicht stören|do not disturb|flugmodus-ruhe)",
}
NUMBER = r"(?P<n>\d{1,3}) ?(?:%|prozent|percent)?"
RULES: list[tuple[str, str]] = [
    ("louder", r"(?:(?:mache?|stelle?) )?(?:(?:es|den ton|die musik|die lautstärke) )?(?:lauter|ton lauter|louder|volume up|turn it up)(?: machen| stellen)?"),
    ("quieter", r"(?:(?:mache?|stelle?) )?(?:(?:es|den ton|die musik|die lautstärke) )?(?:leiser|ton leiser|quieter|volume down|turn it down)(?: machen| stellen)?"),
    ("volume", rf"(?:(?:stelle?|setze?|mache?|set) )?(?:(?:die|the) )?(?:lautstärke|volume|ton) (?:auf |to )?{NUMBER}"),
    ("mute", r"(?:(?:mache?|stelle?) )?(?:den ton )?(?:stumm|leise|lautlos|mute)(?: schalten| machen| stellen)?|(?:schalte )?stumm"),
    ("brighter", r"(?:(?:mache?|stelle?) )?(?:(?:es|den bildschirm|das display) )?(?:heller|brighter)(?: machen| stellen)?|brightness up"),
    ("dimmer", r"(?:(?:mache?|stelle?) )?(?:(?:es|den bildschirm|das display) )?(?:dunkler|darker|dimmer)(?: machen| stellen)?|brightness down"),
    ("bright", rf"(?:(?:stelle?|setze?|mache?|set) )?(?:(?:die|the) )?(?:(?:bildschirm)?helligkeit|brightness) (?:auf |to )?{NUMBER}"),
    ("shot", r"(?:(?:mache?|nimm|take|make) )?(?:(?:ein|einen|ne|a) )?(?:screenshot|bildschirmfoto)(?: machen| aufnehmen| auf)?"),
    ("lock", r"(?:sperre?|lock)(?: (?:den|das|the))?(?: (?:pc|computer|laptop|bildschirm|screen))?|(?:pc|computer|bildschirm) sperren"),
    ("off", r"(?:(?:fahre?|schalte?|mache?) )?(?:(?:den|das) )?(?:pc |computer |laptop |rechner )?(?:herunter|runter|aus|herunterfahren|runterfahren|ausschalten|ausmachen)|shut ?down(?: the)?(?: pc| computer)?|(?:turn|switch) off (?:the )?(?:pc|computer)"),
    ("again", r"(?:(?:starte?|mache?) )?(?:(?:den|das) )?(?:pc |computer |laptop |rechner )?(?:neu ?starten|neustart(?:en)?|neu)|restart(?: the)?(?: pc| computer)?|reboot"),
    ("sleep", r"(?:(?:pc|computer|laptop) )?(?:standby|energie sparen|in den standby|schlafen legen|sleep|suspend)"),
    ("updates", r"(?:suche?|prüfe?|schaue?|check|search|look)(?: (?:nach|auf|for))?(?: neuen)? updates?(?: suchen)?|updates? suchen|gibt es (?:neue )?updates?|are there (?:any )?updates"),
    ("time", r"(?:wie spät ist es|wie viel uhr(?: ist es| haben wir)?|wieviel uhr(?: ist es| haben wir)?|uhrzeit|what time is it|what's the time)"),
    ("date", r"(?:welcher tag ist(?: heute)?|welches datum(?: ist| haben wir)?(?: heute)?|der wievielte ist heute|datum(?: heute)?|what day is (?:it|today)|what's the date(?: today)?)"),
    ("battery", r"(?:wie ?viel akku(?: habe ich| hab ich| ist)?(?: noch)?(?: da)?|akkustand|wie voll ist (?:der|mein) akku|battery(?: level)?|how much battery(?: is left| do i have)?)"),
    ("space", r"(?:wie ?viel (?:speicher(?:platz)?|platz)(?: ist| habe ich| hab ich)?(?: noch)?(?: frei)?|freier speicher(?:platz)?|how much (?:space|storage)(?: is (?:left|free)| do i have(?: left)?)?|free space)"),
    ("timer", r"(?:(?:stelle?|setze?|starte?|mache?|set) )?(?:(?:ein|einen|a|an) )?(?:timer|wecker|kurzzeitwecker)?(?: ?(?:auf|für|in|for|of))? ?(?P<n>\d{1,3}) ?-?(?P<unit>sekunden?|sec(?:ond)?s?|minuten?|min(?:ute)?s?|stunden?|h|hours?)(?: (?:timer|wecker))?"),
    ("remind", r"(?:erinnere?|remind)(?: mich| me)? in (?P<n>\d{1,3}) (?P<unit>sekunden?|seconds?|minuten?|minutes?|stunden?|hours?)(?:,? (?:an|daran,?(?: dass)?|to|that|about) (?P<x>.+))?"),
    ("remind", r"(?:erinnere?|remind)(?: mich| me)? (?:an|to|about) (?P<x>.+) in (?P<n>\d{1,3}) (?P<unit>sekunden?|seconds?|minuten?|minutes?|stunden?|hours?)"),
    ("note", r"(?:notiere?|notiz|schreib(?:e)? auf|merke? dir|note(?: down)?|take a note):? (?P<x>.+)"),
    ("web", r"(?:suche?|google|search|look up)(?: (?:im internet|im web|bei google|the web|online|on the internet))?(?: (?:nach|for))? (?P<x>.+?)(?: (?:im internet|im web|bei google|on the web|online))"),
    ("web", r"(?:suche?|search) (?:im internet|im web|online|bei google|the web|the internet)(?: (?:nach|for))? (?P<x>.+)"),
    ("web", r"google (?:nach |for )?(?P<x>.+)"),
    ("settings", r"(?:(?:öffne|zeige?|open|show)(?: me)? )?(?:(?:die|the) )?(?:einstellungen|settings) (?:für|zu|zum|zur|von|vom|for|of)(?: (?:die|den|das|der|dem|the))? (?P<x>.+)"),
    ("settings", r"(?:öffne|zeige?|open|show)(?: me)? (?:(?:die|the) )?(?P<x>.+?)[- ]?(?:einstellungen|settings)"),
]
HELP = r"(?:(?:hey |hallo )?neo,? )?(?:was kannst du(?: alles)?(?: machen| tun)?(?: für mich)?|was kann ich dich fragen|hilfe|help|what can you do(?: for me)?)[?!. ]*"
_RULES = [(kind, re.compile(rule)) for kind, rule in RULES]


def understand(said: str) -> Order | None:
    """The order in a message, or None: then the model answers."""
    said = said.strip()
    if not said or len(said) > LONGEST or "\n" in said:
        return None
    if re.fullmatch(HELP, said.lower()):
        return Order("help")
    text = plain(said)
    if not text:
        return None
    total = calculate(text)
    if total is not None:
        return Order("sum", {"text": total})
    for name, words in SWITCHES.items():
        for form in (SWITCH, SWITCH_EN):
            hit = re.fullmatch(form.format(words), text)
            if hit:
                on = bool(hit["on"])
                if name in ("dark", "light"):
                    return Order("dark", {"on": on == (name == "dark")})
                return Order(name, {"on": on})
    if re.fullmatch(r"(?:(?:mache?|stelle?|schalte?) )?(?:(?:es|alles|das design|den pc) )?(?:auf )?(?P<x>dunkel|dark|dunkelmodus|dark ?mode)(?: machen| um)?", text):
        return Order("dark", {"on": True})
    if re.fullmatch(r"(?:(?:mache?|stelle?|schalte?) )?(?:(?:es|alles|das design|den pc) )?(?:auf )?(?P<x>hell|light|heller modus|light ?mode)(?: machen| um)?", text):
        return Order("dark", {"on": False})
    for kind, rule in _RULES:
        hit = rule.fullmatch(text)
        if hit:
            args = {k: v for k, v in hit.groupdict().items() if v is not None}
            if "x" in args:
                args["x"] = as_written(said, args["x"])
            if kind == "settings":
                page = settings_page(args["x"])
                if not page:
                    continue
                return Order("settings", {"page": page[0], "title": page[1]})
            return Order(kind, args)
    for rule in OPEN:
        hit = re.fullmatch(rule, text)
        if hit:
            found = program(hit["x"])
            if found:
                return Order("open", found)
    return None


def as_written(said: str, part: str) -> str:
    """The same words as they were typed (with capital letters)."""
    at = said.lower().find(part)
    return said[at:at + len(part)] if at >= 0 else part


# ------------------------------------------------------------------ sums
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _value(node):
    if isinstance(node, ast.Expression):
        return _value(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _value(node.left), _value(node.right)
        if isinstance(node.op, ast.Pow) and (abs(b) > 200 or abs(a) > 1e9):
            raise ValueError
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_value(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "wurzel" and len(node.args) == 1:
        return math.sqrt(_value(node.args[0]))
    raise ValueError


def calculate(text: str) -> str | None:
    """"was ist 15 % von 80" -> "15 % von 80 = 12"."""
    ask = re.sub(r"^(?:was ist|was sind|wie ?viel ist|wie ?viel sind|rechne(?: aus)?|berechne|what is|what's|how much is|calculate)(?: die| the)? ", "", text)
    ask = ask.strip(" =")
    sums = re.sub(r"(?<=\d)\.(?=\d{3}(?:\D|$))", "", ask) if LANG == "de" else re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", ask)
    sums = re.sub(r"(?<=\d),(?=\d)", ".", sums)
    hit = re.fullmatch(r"([\d.]+) ?(?:%|prozent|percent) (?:von|of) ([\d.]+)", sums)
    if hit:
        sums = f"{hit[1]}/100*{hit[2]}"
    sums = re.sub(r"(?:quadrat)?wurzel (?:aus|von) ([\d.]+)|(?:the )?square root of ([\d.]+)", lambda m: f"wurzel({m[1] or m[2]})", sums)
    for word, sign in (("geteilt durch", "/"), ("divided by", "/"), ("durch", "/"), ("mal", "*"), ("times", "*"), ("plus", "+"), ("minus", "-"),
                       ("hoch", "**"), ("×", "*"), ("·", "*"), ("÷", "/"), (":", "/"), ("−", "-"), ("^", "**")):
        sums = sums.replace(word, sign)
    sums = re.sub(r"(?<=\d) ?x ?(?=\d)", "*", sums)
    if not re.fullmatch(r"(?:wurzel|[\d.()+\-*/ ])+", sums) or not re.search(r"\d", sums) or not re.search(r"[+*/]|wurzel|\d ?- ?\d", sums):
        return None
    if re.fullmatch(r"\d{1,2}\.\d{1,2}\.?(?:\d{2,4})?|\d+/\d+/\d+|\d{1,4}-\d{1,2}-\d{1,4}|[\d ()/+-]{9,}", sums) and not re.search(r"[*]|\d [+/-] \d", sums):
        return None                     # a date or a telephone number
    try:
        value = _value(ast.parse(sums.strip(), mode="eval"))
        if isinstance(value, complex) or not math.isfinite(value):
            return None
        shown = f"{value:.10g}"
        if "e" in shown:
            return None
    except ZeroDivisionError:
        return _("You cannot divide by zero.")
    except (ValueError, SyntaxError, OverflowError, RecursionError, MemoryError):
        return None
    whole, _sep, rest = shown.partition(".")
    grouped = f"{int(whole):,}".replace(",", "." if LANG == "de" else ",") if len(whole.lstrip("-")) > 4 else whole
    return f"{ask} = {grouped}{(',' if LANG == 'de' else '.') + rest if rest else ''}"


# ------------------------------------------------------------------ apps and pages
ALIAS = {
    "browser": ["firefox-esr.desktop"], "internet": ["firefox-esr.desktop"], "firefox": ["firefox-esr.desktop"], "nova browser": ["firefox-esr.desktop"],
    "dateien": ["org.kde.dolphin.desktop"], "dateimanager": ["org.kde.dolphin.desktop"], "explorer": ["org.kde.dolphin.desktop"], "files": ["org.kde.dolphin.desktop"],
    "einstellungen": ["org.novaos.Settings.desktop"], "settings": ["org.novaos.Settings.desktop"], "store": ["org.novaos.Store.desktop"],
    "app store": ["org.novaos.Store.desktop"], "spiel": ["org.novaos.Perseid.desktop"], "game": ["org.novaos.Perseid.desktop"],
    "terminal": ["org.kde.konsole.desktop"], "konsole": ["org.kde.konsole.desktop"], "rechner": ["org.kde.kcalc.desktop"],
    "taschenrechner": ["org.kde.kcalc.desktop"], "calculator": ["org.kde.kcalc.desktop"], "notizen": ["org.novaos.Notes.desktop"],
    "kalender": ["org.novaos.Calendar.desktop"], "task manager": ["org.novaos.TaskManager.desktop"], "updates": ["org.novaos.Updates.desktop"],
}


def _apps() -> list:
    from gi.repository import Gio

    return [a for a in Gio.AppInfo.get_all() if a.should_show()]


def program(name: str) -> dict | None:
    """The installed app that is meant: its whole name, or a beginning that only one app has."""
    name = name.strip()
    if len(name) < 2:
        return None
    apps = _apps()
    by_id = {a.get_id(): a for a in apps}
    found = next((by_id[i] for i in ALIAS.get(name, []) if i in by_id), None)
    if found is None:
        titles = [(t.lower(), a) for a in apps for t in {a.get_name() or "", a.get_display_name() or ""} if t]
        for test in (lambda t: t == name, lambda t: t.startswith(name + " ") or t.endswith(" " + name), lambda t: t.startswith(name) and len(name) >= 4):
            hits = {a.get_id(): a for t, a in titles if test(t)}
            if len(hits) == 1 or (hits and test(name)):
                found = next(iter(hits.values()))
                break
            if hits:
                return None
    if found is None:
        return None
    icon = found.get_icon()
    return {"id": found.get_id(), "name": found.get_display_name() or found.get_name(), "icon": icon.to_string() if icon else ""}


def settings_page(words: str) -> tuple[str, str] | None:
    from novaos.settings import model

    hits = model.search(words)
    return (hits[0]["id"], hits[0]["title"]) if hits else None


# ------------------------------------------------------------------ doing it
def _run(*cmd: str, timeout: float = 8) -> bool:
    try:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _start(*cmd: str) -> bool:
    try:
        subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


LEVEL = "@DEFAULT_SINK@"
QUICK = "/usr/libexec/novaos/nova-quick"
UNITS = {"s": 1, "m": 60, "h": 3600}


def seconds(args: dict) -> int:
    unit = args.get("unit", "m")
    return int(args.get("n", 0)) * (3600 if unit[:2] in ("st", "h", "ho") else 1 if unit.startswith("s") else 60)


def spell(sec: int) -> str:
    """90 -> "90 seconds", 300 -> "5 minutes", 7200 -> "2 hours"."""
    if sec % 3600 == 0:
        return _("1 hour") if sec == 3600 else _("{n} hours").format(n=sec // 3600)
    if sec % 60 == 0:
        return _("1 minute") if sec == 60 else _("{n} minutes").format(n=sec // 60)
    return _("{n} seconds").format(n=sec)


def _bright(change) -> int | None:
    """Set the brightness of all screens; ``change`` makes the new value out of the old one (percent)."""
    from novaos.settings import kde
    from novaos.settings.display import BRIGHT, BRIGHT_PATH, Display

    last = None
    for s in Display._bright():
        last = max(3, min(100, round(change(s["value"]))))
        kde.call(BRIGHT, f"{BRIGHT_PATH}/{s['id']}", BRIGHT + ".Display.SetBrightness", "iu", max(1, round(s["max"] * last / 100)), 1)
    return last


def _volume() -> int | None:
    from novaos.kit import output

    hit = re.search(r"(\d+)%", output("pactl", "get-sink-volume", LEVEL, timeout=5))
    return int(hit[1]) if hit else None


def _alarm(sec: int, title: str, text: str) -> bool:
    """A message after some time, also when this window is closed by then."""
    say = ["notify-send", "--app-name", "Neo AI", "--icon", "nova-neo", "--urgency", "critical", title, text]
    if shutil.which("systemd-run") and _run("systemd-run", "--user", "--collect", "--quiet", f"--on-active={sec}s", "--timer-property=AccuracySec=1s", *say):
        return True
    return _start("sh", "-c", 'sleep "$1"; shift; exec "$@"', "neo-timer", str(sec), *say)


def carry_out(order: Order) -> Done:
    """Do it (beside the window) and say what was done."""
    a, on = order.args, bool(order.args.get("on"))
    sorry = Done(_("That did not work on this PC."), "dialog-warning-symbolic", False)
    match order.kind:
        case "sum":
            return Done(a["text"], "accessories-calculator-symbolic")
        case "help":
            return Done(_("I answer questions, write texts and code, and read files you attach. And I control the PC, for example:\nopen Firefox · louder · "
                          "brightness to 60 · make it dark · WLAN off · screenshot · timer 10 minutes · note: buy milk · search for updates"), "nova-neo")
        case "open":
            app = next((x for x in _apps() if x.get_id() == a["id"]), None)
            if app is None or not app.launch([], None):
                return sorry
            return Done(_("{name} is opening.").format(name=a["name"]), a.get("icon") or "system-run-symbolic")
        case "settings":
            _start("nova-settings", "--page", a["page"])
            return Done(_("Here are the settings: {name}").format(name=a["title"]), "configure-symbolic")
        case "louder" | "quieter" | "volume":
            old = _volume()
            if old is None:
                return sorry
            new = int(a["n"]) if order.kind == "volume" else old + (10 if order.kind == "louder" else -10)
            new = max(0, min(100, new))
            _run("pactl", "set-sink-mute", LEVEL, "0")
            good = _run("pactl", "set-sink-volume", LEVEL, f"{new}%")
            return Done(_("Volume: {n} %").format(n=new), "audio-volume-high-symbolic") if good else sorry
        case "mute" | "sound":
            quiet = order.kind == "mute" or not on
            if not _run("pactl", "set-sink-mute", LEVEL, "1" if quiet else "0"):
                return sorry
            return Done(_("The sound is off.") if quiet else _("The sound is on."), "audio-volume-muted-symbolic" if quiet else "audio-volume-high-symbolic")
        case "brighter" | "dimmer" | "bright":
            new = _bright(lambda old: int(a["n"]) if order.kind == "bright" else old + (20 if order.kind == "brighter" else -20))
            if new is None:
                return Done(_("The brightness of this screen can only be changed on the screen itself."), "dialog-information-symbolic", False)
            return Done(_("Brightness: {n} %").format(n=new), "brightness-high-symbolic")
        case "dark":
            _start(QUICK, "dark", "on" if on else "off")
            return Done(_("NovaOS is dark now.") if on else _("NovaOS is light now."), "weather-clear-night-symbolic" if on else "weather-clear-symbolic")
        case "night":
            good = _run(QUICK, "nightlight", "on" if on else "off")
            return Done(_("The night light is on.") if on else _("The night light is off."), "redshift-status-on-symbolic") if good else sorry
        case "wifi":
            good = _run("nmcli", "radio", "wifi", "on" if on else "off")
            return Done(_("WLAN is on.") if on else _("WLAN is off."), "network-wireless-symbolic") if good else sorry
        case "bluetooth":
            good = _run("bluetoothctl", "power", "on" if on else "off")
            return Done(_("Bluetooth is on.") if on else _("Bluetooth is off."), "network-bluetooth-symbolic") if good else sorry
        case "quiet":
            _start("nova-settings", "--page", "notify")
            return Done(_("Here are the settings: {name}").format(name=_("Do not disturb")), "configure-symbolic")
        case "shot":
            return Done(_("Choose the area for the screenshot."), "camera-photo-symbolic") if _start(QUICK, "screenshot") else sorry
        case "lock":
            return Done(_("The screen is locked."), "system-lock-screen-symbolic") if _run("loginctl", "lock-session") else sorry
        case "off" | "again" | "sleep":
            name = {"off": _("Shut down"), "again": _("Restart"), "sleep": _("Standby")}[order.kind]
            icon = {"off": "system-shutdown-symbolic", "again": "system-reboot-symbolic", "sleep": "system-suspend-symbolic"}[order.kind]
            if not a.get("sure"):
                return Done(_("Shall I do that? Save what is open first."), icon, True, name, Order(order.kind, {"sure": True}))
            cmd = {"off": ("/usr/libexec/novaos/nova-power", "off"), "again": ("/usr/libexec/novaos/nova-power", "restart"),
                   "sleep": ("systemctl", "suspend")}[order.kind]
            return Done(_("See you soon!"), icon) if _start(*cmd) else sorry
        case "updates":
            return Done(_("The update center is searching for updates."), "system-software-update-symbolic") if _start("nova-updates") else sorry
        case "time":
            return Done(_("It is {time}.").format(time=datetime.datetime.now().strftime("%H:%M")), "clock-symbolic")
        case "date":
            return Done(_("Today is {date}.").format(date=long_date(datetime.date.today())), "office-calendar-symbolic")
        case "battery":
            return _battery()
        case "space":
            from novaos.neo.models import size

            free = shutil.disk_usage(os.path.expanduser("~"))
            return Done(_("{free} of {whole} are free.").format(free=size(free.free), whole=size(free.total)), "drive-harddisk-symbolic")
        case "timer" | "remind":
            sec = seconds(a)
            if not 0 < sec <= 24 * 3600:
                return Done(_("A timer can run up to 24 hours."), "dialog-information-symbolic", False)
            what = a.get("x", "")
            if not _alarm(sec, what or _("Time is up"), _("Your timer for {time} has ended.").format(time=spell(sec)) if not what else _("You wanted to be reminded.")):
                return sorry
            end = (datetime.datetime.now() + datetime.timedelta(seconds=sec)).strftime("%H:%M")
            return Done(_("I will remind you at {time}: {what}").format(time=end, what=what) if what
                        else _("The timer runs for {time}, until {end}.").format(time=spell(sec), end=end), "alarm-symbolic")
        case "note":
            return _note(a["x"])
        case "web":
            good = _start("firefox-esr", "--search", a["x"])
            return Done(_("The browser is searching for “{what}”.").format(what=a["x"]), "internet-web-browser-symbolic") if good else sorry
    return sorry


DAYS = (_("Monday"), _("Tuesday"), _("Wednesday"), _("Thursday"), _("Friday"), _("Saturday"), _("Sunday"))
MONTHS = (_("January"), _("February"), _("March"), _("April"), _("May"), _("June"), _("July"), _("August"), _("September"), _("October"),
          _("November"), _("December"))


def long_date(day: datetime.date) -> str:
    return _("{weekday}, {month} {day}, {year}").format(weekday=DAYS[day.weekday()], month=MONTHS[day.month - 1], day=day.day, year=day.year)


def _battery(base: str = "/sys/class/power_supply") -> Done:
    def read(name: str, what: str) -> str:
        try:
            with open(os.path.join(base, name, what), encoding="ascii", errors="replace") as fh:
                return fh.read().strip()
        except OSError:
            return ""

    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if read(name, "type") == "Battery" and read(name, "scope") != "Device" and read(name, "capacity").isdigit():
            loading = read(name, "status") in ("Charging", "Full", "Not charging")
            text = _("The battery is at {n} % and is connected to power.") if loading else _("The battery is at {n} %.")
            return Done(text.format(n=read(name, "capacity")), "battery-full-symbolic")
    return Done(_("This PC has no battery."), "battery-missing-symbolic", False)


def _note(text: str) -> Done:
    from novaos.notes.main import NoteStore, notes_dir

    store = NoteStore(notes_dir())
    store.save(store.create(), text[:1].upper() + text[1:] + "\n")
    return Done(_("Written down in Nova Notes: {what}").format(what=text), "accessories-text-editor-symbolic", True, _("Open notes"),
                Order("open", {"id": "org.novaos.Notes.desktop", "name": _("Nova Notes")}))
