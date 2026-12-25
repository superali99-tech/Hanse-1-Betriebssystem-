#!/usr/bin/env python3
"""Builds the NovaOS website (static HTML, no external requests, works offline and online).

    python3 website/build.py OUTDIR [--version 0.1.1.101]

Pages: index.html, updates/index.html, updates/<version>.html, updates/aktuell.html (the
newest update), anleitungen/index.html, anleitungen/<slug>.html. Every link is relative and
names its file (…/index.html), so the site works from file:// in Nova Browser
(/usr/share/novaos/website, package novaos-browser) and on GitHub Pages.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import random
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content as C  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SITE = os.path.dirname(os.path.abspath(__file__))
E = html.escape


# ------------------------------------------------------------------ helpers
def edition_of(version: str) -> str:
    try:
        n = int(version.split(".")[-1])
    except ValueError:
        return "NovaOS 4"
    return "NovaOS 4" if n >= 145 else "NovaOS 3" if n >= 103 else "NovaOS 2" if n >= 98 else "NovaOS"


def build_day() -> str:
    """The day of the build (SOURCE_DATE_EPOCH: the same page again from the same sources)."""
    stamp = os.environ.get("SOURCE_DATE_EPOCH")
    day = datetime.datetime.fromtimestamp(int(stamp), datetime.timezone.utc) if stamp else datetime.datetime.now()
    return day.strftime("%d.%m.%Y")


def resolve_updates(version: str) -> list[dict]:
    out = []
    for u in C.UPDATES:
        u = dict(u)
        if u["version"] == "auto":
            u["version"] = version or "neu"
        if u["date"] == "auto":
            u["date"] = build_day()
        out.append(u)
    return out


def icon(key: str, rel: str, cls: str = "ico") -> str:
    return f'<img class="{cls}" src="{rel}assets/icons/{key}{os.path.splitext(C.ICONS[key])[1]}" alt="" loading="lazy">'


def shot(key: str, rel: str, alt: str, cls: str = "shot") -> str:
    ext = os.path.splitext(C.SHOTS[key])[1]
    return f'<img class="{cls}" src="{rel}assets/shots/{key}{ext}" alt="{E(alt)}" loading="lazy">'


def chips(tags: list[str]) -> str:
    return "".join(f'<span class="chip">{E(t)}</span>' for t in tags)


def page(title: str, body: str, rel: str, active: str, description: str) -> str:
    nav = [("index.html", "Start", "start"), ("index.html#neu", "NovaOS 4 Beta", "nova4"), ("updates/index.html", "Neuigkeiten", "updates"),
           ("anleitungen/index.html", "Anleitungen", "guides"), ("index.html#download", "Download", "download")]
    links = "".join(f'<a href="{rel}{h}" class="{"on" if k == active else ""}">{t}</a>' for h, t, k in nav)
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(description)}">
<meta name="color-scheme" content="dark light">
<link rel="icon" href="{rel}assets/icons/novaos.svg">
<link rel="stylesheet" href="{rel}assets/style.css">
<script>try{{var t=localStorage.getItem("nova-theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head>
<body>
<header class="nav" id="nav">
  <a class="brand" href="{rel}index.html">{icon("novaos", rel, "brand-ico")}<span>Nova<b>OS</b></span></a>
  <nav class="links" id="links">{links}</nav>
  <div class="nav-actions">
    <a class="nav-install nova-only" href="novaos-app:install-website" title="NovaOS als App installieren – immer in der Taskleiste">Als App installieren</a>
    <button class="theme" id="theme" type="button" aria-label="Hell oder dunkel">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9z"/></svg>
    </button>
    <button class="burger" id="burger" type="button" aria-label="Menü"><span></span><span></span></button>
  </div>
</header>
<main>
{body}
</main>
<footer class="foot">
  <div class="foot-in">
    <div class="foot-brand">{icon("novaos", rel, "brand-ico")}<div><b>NovaOS</b><br><span>Schnell, schön und frei – auf Basis von Debian 13 und KDE Plasma.</span></div></div>
    <div class="foot-links">
      <a href="{rel}updates/index.html">Neuigkeiten</a>
      <a href="{rel}anleitungen/index.html">Anleitungen</a>
      <a href="{C.RELEASES}">Download</a>
      <a href="{C.GITHUB}">Quelltext</a>
    </div>
  </div>
  <p class="fine">© 2026 NovaOS Project · Diese Seite lädt nichts aus dem Internet nach und setzt keine Cookies.</p>
</footer>
<script src="{rel}assets/site.js"></script>
</body>
</html>
"""


# ------------------------------------------------------------------ start page
def build_index(updates: list[dict]) -> str:
    rel = ""
    latest = updates[0]
    beta = next(u for u in updates if u["title"].startswith("NovaOS 4 Beta „"))
    hl = "".join(f'<li>{icon(k, rel)}<div><b>{E(t)}</b><span>{E(d)}</span></div></li>' for k, t, d in latest["highlights"][:3])
    everything = "".join(f'<div class="panel reveal"><h3>{E(name)}</h3><ul class="checks">' + "".join(f"<li>{E(x)}</li>" for x in items)
                         + "</ul></div>" for name, items in beta["groups"] if "wissen" not in name)
    know = "".join(f"<li>{E(x)}</li>" for name, items in beta["groups"] if "wissen" in name for x in items)
    guides = "".join(f'''<a class="guide-card reveal" href="anleitungen/{g["slug"]}.html">
        {icon(g["icon"], rel, "ico-lg")}<h3>{E(g["title"])}</h3><p>{E(g["summary"])}</p><span class="more">Lesen →</span></a>'''
                     for g in C.GUIDES[:4])
    faq = "".join(f'<details class="faq reveal"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in C.FAQ)
    body = f"""
<section class="top">
  <img class="top-bg" src="{rel}assets/shots/quasar.jpg" alt="">
  <div class="top-in">
    <span class="top-state not-4 reveal">Jetzt zum Ausprobieren · kostenlos</span>
    <span class="top-state only-4 reveal">✓ Auf diesem PC installiert</span>
    <h1 class="reveal">NovaOS <span>4</span> <em>Beta</em></h1>
    <p class="top-name reveal">Quasar</p>
    <p class="top-lead reveal">Alles neu: Taskleiste, Startmenü, Einstellungen und Updates. Dazu Neo AI und ein eigenes Spiel.</p>
    <div class="cta reveal">
      <a class="btn light" href="index.html#neu">Das ist alles neu</a>
      <a class="btn ghost not-4" href="anleitungen/novaos-4.html">NovaOS 4 Beta holen</a>
      <a class="btn ghost only-4" href="anleitungen/index.html">Anleitungen</a>
    </div>
    <a class="install-app nova-only reveal" href="novaos-app:install-website">{icon("novaos", rel)}<span><b>Als App installieren</b>
      Immer in der Taskleiste – ein Klick, fertig</span></a>
  </div>
</section>

<section class="sec" id="neu">
  <div class="sec-head reveal"><h2>Neu in NovaOS 4 Beta</h2></div>
  <div class="bento">
    <article class="tile t-full reveal">
      <div class="tile-text wide-text"><h3>Taskleiste und Startmenü</h3>
      <p>Die Taskleiste geht unten über die ganze Breite. Windows-Taste drücken und einfach lostippen: Das Startmenü findet Apps, Dateien und
      Einstellungen und rechnet sogar.</p>
      <a class="more" href="anleitungen/startmenue.html">So funktioniert es →</a></div>
      {shot("start4", rel, "Der Desktop von NovaOS 4 Beta mit Startmenü und Taskleiste", "full-shot")}
    </article>
    <article class="tile t-half reveal">
      <div class="tile-text"><h3>Einstellungen</h3>
      <p>Alles in einem Fenster, mit Suche. Hell oder dunkel, zehn Farben und viele Hintergrundbilder.</p></div>
      {shot("settings4", rel, "Die neuen Einstellungen", "tile-shot")}
    </article>
    <article class="tile t-half reveal">
      <div class="tile-text"><h3>Updates</h3>
      <p>Das System lädt im Hintergrund und installiert beim Neustart. Apps aktualisieren sich von selbst.</p></div>
      {shot("updates4", rel, "Das neue Update-Center", "tile-shot")}
    </article>
    <article class="tile t-wide reveal">
      <div class="tile-text">{icon("neo", rel, "ico-lg")}<h3>Neo AI</h3>
      <p>Frag etwas, lass dir einen Text schreiben oder sag „Lautstärke auf 45“. Neo denkt auf deinem PC: ohne Internet,
      und deine Fragen verlassen ihn nicht.</p>
      <a class="more" href="anleitungen/neo-ai.html">Neo AI einrichten →</a></div>
      {shot("neo4", rel, "Neo AI beantwortet eine Frage", "tile-shot")}
    </article>
    <article class="tile t-tall reveal">
      <div class="tile-text"><h3>Kontrollzentrum</h3>
      <p>WLAN, Bluetooth, Helligkeit und Lautstärke: ein Klick neben der Uhr oder Windows-Taste + A.</p></div>
      {shot("control4", rel, "Das Kontrollzentrum von NovaOS 4 Beta", "corner-shot")}
    </article>
    <article class="tile t-full game reveal">
      {shot("perseid4", rel, "Das Spiel PERSEID: STERNENFALL", "game-shot")}
      <div class="tile-text">{icon("perseid", rel, "ico-lg")}<h3>PERSEID: STERNENFALL</h3>
      <p>Das Spiel von NovaOS ist eingebaut: ein Superhelden-Abenteuer mit offener Stadt, sechs Kapiteln und deutscher Sprachausgabe.
      Mit Tastatur und Maus oder mit Controller.</p></div>
    </article>
    <article class="tile t-half reveal">
      <div class="tile-text"><h3>Hell und dunkel</h3>
      <p>Neue Symbole, Fenster und Farben. „Quasar“ gibt es für den Tag und für die Nacht.</p></div>
      <div class="split">{shot("start4", rel, "NovaOS 4 Beta mit dunklem Design", "")}{shot("day4", rel, "NovaOS 4 Beta mit hellem Design", "light-half")}</div>
    </article>
    <article class="tile t-half dark reveal">
      <div class="tile-text"><h3>Start und Anmeldung</h3>
      <p>Neuer Startbildschirm, neuer Anmeldebildschirm und ein Willkommens-Fenster, das dir alles zeigt.</p></div>
      {shot("boot4", rel, "Der Startbildschirm von NovaOS 4 Beta", "fill-shot")}
    </article>
  </div>
</section>

<section class="sec">
  <div class="sec-head reveal"><h2>Alles, was neu ist</h2></div>
  <div class="all-new">{everything}</div>
  <div class="callout warn reveal"><b>Gut zu wissen</b><ul>{know}</ul></div>
  <p class="center not-4 reveal"><a class="btn primary" href="anleitungen/novaos-4.html">NovaOS 4 Beta holen</a></p>
</section>

<section class="sec">
  <a class="latest reveal" href="updates/aktuell.html">
    <div class="latest-head"><span class="badge">Neuestes Update</span><span class="ver">{E(edition_of(latest["version"]))} · Build {E(latest["version"])}</span></div>
    <h2>{E(latest["title"])}</h2>
    <p>{E(latest["tagline"])}</p>
    <ul class="hl">{hl}</ul>
    <span class="btn primary">Alle Details ansehen</span>
  </a>
</section>

<section class="sec">
  <div class="sec-head reveal"><h2>Lieber ohne Beta?</h2></div>
  <a class="older reveal" href="anleitungen/novaos-3.html">
    <img src="{rel}assets/shots/supernova.jpg" alt="" loading="lazy">
    <div><h3>NovaOS 3 „Supernova“</h3><p>Die fertige Version mit Kontrollzentrum und schnellerem Start.</p><span class="more">NovaOS 3 holen →</span></div>
  </a>
</section>

<section class="sec">
  <div class="sec-head reveal"><h2>Und das gehört dazu</h2></div>
  <div class="bento">
    <article class="tile reveal"><div class="tile-text">{icon("disk", rel, "ico-lg")}<h3>Nova Disk</h3>
      <p>Sieh, was deine Festplatte füllt, und rette gelöschte Fotos, Videos und Dokumente.</p>
      <a class="more" href="anleitungen/dateien-retten.html">So rettest du Dateien →</a></div></article>
    <article class="tile reveal"><div class="tile-text">{icon("store", rel, "ico-lg")}<h3>Nova Store</h3>
      <p>Tausende Apps und Web-Apps wie Claude, ChatGPT und WhatsApp.</p>
      <a class="more" href="anleitungen/apps.html">Apps installieren →</a></div></article>
    <article class="tile reveal"><div class="tile-text">{icon("browser", rel, "ico-lg")}<h3>Nova Browser</h3>
      <p>Privat und schnell: blockiert Tracker, nur HTTPS – mit dieser Website eingebaut.</p></div></article>
  </div>
</section>

<section class="sec">
  <div class="sec-head reveal"><h2>Anleitungen</h2><p>Schritt für Schritt erklärt.</p></div>
  <div class="guides">{guides}</div>
  <p class="center reveal"><a class="btn ghost" href="anleitungen/index.html">Alle Anleitungen</a></p>
</section>

<section class="sec" id="download">
  <div class="sec-head reveal"><h2>Hol dir NovaOS</h2></div>
  <div class="dl">
    <a class="dl-card reveal" href="{C.RELEASES}">{icon("install", rel, "ico-lg")}<h3>NovaOS für deinen PC</h3>
      <p>ISO-Datei für einen USB-Stick – 64-Bit-PCs mit UEFI oder BIOS. NovaOS 4 Beta holst du danach als Update.</p><span class="more">Zum Download →</span></a>
    <a class="dl-card reveal" href="anleitungen/aktualisieren.html">{icon("updates", rel, "ico-lg")}<h3>Schon installiert?</h3>
      <p>Hol dir das neueste Update in Nova Updates.</p><span class="more">So geht's →</span></a>
  </div>
</section>

<section class="sec narrow">
  <div class="sec-head reveal"><h2>Häufige Fragen</h2></div>
  {faq}
</section>
"""
    return page("NovaOS 4 Beta – alles neu", body, rel, "start",
                "NovaOS 4 Beta „Quasar“: neue Taskleiste, neues Startmenü, neue Einstellungen, neue Updates, Neo AI und das Spiel PERSEID: STERNENFALL.")


# ------------------------------------------------------------------ updates
def build_updates_index(updates: list[dict]) -> str:
    rel = "../"
    items = []
    for i, u in enumerate(updates):
        new = '<span class="badge">Neu</span>' if i == 0 else ""
        items.append(f"""<a class="tl-item reveal" href="{E(u['version'])}.html">
      <div class="tl-dot"></div>
      <div class="tl-meta"><span class="ver">Build {E(u['version'])}</span><span class="date">{E(u['date'])}</span></div>
      <div class="tl-card">{shot(u["image"], rel, u["title"], "tl-shot") if u.get("image") and u["title"].startswith("NovaOS ") else ""}<div class="tl-top">{new}{chips(u['tags'])}</div>
        <h3>{E(u['title'])}</h3><p>{E(u['tagline'])}</p><span class="more">Alle Details →</span></div>
    </a>""")
    body = f"""
<section class="page-hero">
  <div class="stars s1"></div><div class="orb o1"></div><div class="orb o2"></div>
  <div class="page-hero-in"><span class="eyebrow reveal">Neuigkeiten</span><h1 class="reveal">Was ist neu in NovaOS</h1>
  <p class="lead reveal">Alle Updates mit allen Details – das neueste zuerst.</p></div>
</section>
<section class="sec narrow"><div class="timeline">{''.join(items)}</div></section>
"""
    return page("Neuigkeiten – NovaOS", body, rel, "updates", "Alle NovaOS-Updates mit allen Details.")


def build_update(u: dict, prev_u: dict | None, next_u: dict | None) -> str:
    rel = "../"
    hl = "".join(f'<div class="hl-card reveal">{icon(k, rel, "ico-lg")}<h3>{E(t)}</h3><p>{E(d)}</p></div>'
                 for k, t, d in u["highlights"])
    groups = u.get("groups") or [("", u["changes"])]      # a long list has headings
    changes = "".join((f"<h3>{E(name)}</h3>" if name else "") + '<ul class="checks">' + "".join(f"<li>{E(c)}</li>" for c in items)
                      + "</ul>" for name, items in groups)
    link = (f'<div class="cta reveal"><a class="btn primary" href="{rel}{u["link"][0]}">{E(u["link"][1])}</a></div>'
            if u.get("link") else "")
    steps = "".join(f'<li><span class="num">{i}</span><p>{s}</p></li>'
                    for i, s in enumerate(C.INSTALL_UPDATE + u.get("install_more", []), 1))
    img = f'<div class="update-shot reveal">{shot(u["image"], rel, u["title"])}</div>' if u.get("image") else ""
    pager = '<nav class="pager">'
    if next_u:
        pager += f'<a href="{E(next_u["version"])}.html"><span>← Neueres Update</span><b>{E(next_u["title"])}</b></a>'
    else:
        pager += "<span></span>"
    if prev_u:
        pager += f'<a class="r" href="{E(prev_u["version"])}.html"><span>Älteres Update →</span><b>{E(prev_u["title"])}</b></a>'
    pager += "</nav>"
    body = f"""
<section class="page-hero update-hero">
  <div class="stars s1"></div><div class="orb o1"></div><div class="orb o3"></div>
  <div class="page-hero-in">
    <a class="crumb reveal" href="index.html">← Alle Neuigkeiten</a>
    <span class="eyebrow reveal">{E(edition_of(u['version']))} · Build {E(u['version'])} · {E(u['date'])}</span>
    <h1 class="reveal">{E(u['title'])}</h1>
    <p class="lead reveal">{E(u['tagline'])}</p>
    <div class="tags reveal">{chips(u['tags'])}</div>{link}
  </div>
</section>
<section class="sec">
  {img}
  <div class="sec-head reveal"><h2>Highlights</h2></div>
  <div class="hl-grid">{hl}</div>
</section>
<section class="sec narrow">
  <div class="two">
    <div class="panel reveal"><h2>Alle Änderungen</h2>{changes}</div>
    <div class="panel reveal"><h2>So installierst du das Update</h2><ol class="steps compact">{steps}</ol>
      <a class="more" href="../anleitungen/aktualisieren.html">Ausführliche Anleitung →</a></div>
  </div>
  {pager}
</section>
"""
    return page(f"{u['title']} – NovaOS Build {u['version']}", body, rel, "updates", u["tagline"])


# ------------------------------------------------------------------ guides
def build_guides_index() -> str:
    rel = "../"
    cards = "".join(f'''<a class="guide-card reveal" href="{g["slug"]}.html">{icon(g["icon"], rel, "ico-lg")}
      <h3>{E(g["title"])}</h3><p>{E(g["summary"])}</p><span class="time">{E(g["time"])}</span></a>''' for g in C.GUIDES)
    faq = "".join(f'<details class="faq reveal"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in C.FAQ)
    body = f"""
<section class="page-hero">
  <div class="stars s1"></div><div class="orb o2"></div><div class="orb o3"></div>
  <div class="page-hero-in"><span class="eyebrow reveal">Hilfe</span><h1 class="reveal">Anleitungen</h1>
  <p class="lead reveal">Von der Installation bis zur Datenrettung – Schritt für Schritt.</p></div>
</section>
<section class="sec"><div class="guides all">{cards}</div></section>
<section class="sec narrow"><div class="sec-head reveal"><h2>Häufige Fragen</h2></div>{faq}</section>
"""
    return page("Anleitungen – NovaOS", body, rel, "guides", "Anleitungen für NovaOS: NovaOS 4 Beta, Startmenü, Neo AI, Updates, Installation, WLAN, Dateien retten.")


def build_guide(g: dict) -> str:
    rel = "../"
    steps = "".join(f'<li class="reveal"><span class="num">{i}</span><div><h3>{E(t)}</h3><p>{d}</p></div></li>'
                    for i, (t, d) in enumerate(g["steps"], 1))
    warn = f'<div class="callout warn reveal"><b>Wichtig</b><p>{E(g["warning"])}</p></div>' if g.get("warning") else ""
    tips = ("<div class=\"callout tip reveal\"><b>Tipps</b><ul>" + "".join(f"<li>{t}</li>" for t in g["tips"]) + "</ul></div>"
            if g.get("tips") else "")
    img = f'<div class="update-shot reveal">{shot(g["image"], rel, g["title"])}</div>' if g.get("image") else ""
    others = "".join(f'<a class="mini reveal" href="{o["slug"]}.html">{icon(o["icon"], rel)}<span>{E(o["title"])}</span></a>'
                     for o in C.GUIDES if o["slug"] != g["slug"])[:4000]
    body = f"""
<section class="page-hero guide-hero">
  <div class="stars s1"></div><div class="orb o1"></div><div class="orb o2"></div>
  <div class="page-hero-in">
    <a class="crumb reveal" href="index.html">← Alle Anleitungen</a>
    <div class="guide-title reveal">{icon(g["icon"], rel, "ico-xl")}<div><h1>{E(g["title"])}</h1>
    <p class="lead">{E(g["summary"])}</p><span class="chip">⏱ {E(g["time"])}</span></div></div>
  </div>
</section>
<section class="sec narrow">
  {warn}
  <ol class="steps">{steps}</ol>
  {img}
  {tips}
  <div class="sec-head reveal"><h2>Weitere Anleitungen</h2></div>
  <div class="minis">{others}</div>
</section>
"""
    return page(f"{g['title']} – Anleitung – NovaOS", body, rel, "guides", g["summary"])


# ------------------------------------------------------------------ assets
def stars(n: int, w: int, h: int, seed: int) -> str:
    rnd = random.Random(seed)
    return ", ".join(f"{rnd.randint(0, w)}px {rnd.randint(0, h)}px rgba(255,255,255,{rnd.choice((0.35, 0.55, 0.8, 1))})"
                     for _ in range(n))


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def build(out: str, version: str = "") -> list[str]:
    updates = resolve_updates(version)
    if os.path.isdir(out):
        shutil.rmtree(out)
    files = []

    def put(rel: str, text: str) -> None:
        write(os.path.join(out, rel), text)
        files.append(rel)

    put("index.html", build_index(updates))
    put("updates/index.html", build_updates_index(updates))
    for i, u in enumerate(updates):
        put(f"updates/{u['version']}.html", build_update(u, updates[i + 1] if i + 1 < len(updates) else None,
                                                        updates[i - 1] if i > 0 else None))
    put("updates/aktuell.html", build_update(updates[0], updates[1] if len(updates) > 1 else None, None))
    put("anleitungen/index.html", build_guides_index())
    for g in C.GUIDES:
        put(f"anleitungen/{g['slug']}.html", build_guide(g))

    with open(os.path.join(SITE, "style.css"), encoding="utf-8") as fh:
        css = fh.read()
    css = css.replace("/*STARS1*/", stars(140, 2400, 1400, 1)).replace("/*STARS2*/", stars(60, 2400, 1400, 2))
    put("assets/style.css", css)
    shutil.copyfile(os.path.join(SITE, "site.js"), os.path.join(out, "assets", "site.js"))
    files.append("assets/site.js")
    for key, src in C.ICONS.items():
        ext = os.path.splitext(src)[1]
        dst = os.path.join(out, "assets", "icons", key + ext)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, src), dst)
        files.append(f"assets/icons/{key}{ext}")
    for key, src in C.SHOTS.items():
        ext = os.path.splitext(src)[1]
        dst = os.path.join(out, "assets", "shots", key + ext)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, src), dst)
        files.append(f"assets/shots/{key}{ext}")
    return files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--version", default=os.environ.get("NOVAOS_DEB_VERSION", ""))
    args = ap.parse_args()
    files = build(args.out, args.version)
    print(f"NovaOS website: {len(files)} files in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
