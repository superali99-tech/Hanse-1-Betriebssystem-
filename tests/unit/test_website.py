"""The NovaOS website: every page builds, every link inside works, nothing is loaded from the internet."""

import importlib.util
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


def load_builder():
    spec = importlib.util.spec_from_file_location("site_build", os.path.join(ROOT, "website", "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_site_builds_and_links_work(tmp_path):
    b = load_builder()
    out = tmp_path / "site"
    files = b.build(str(out), "0.1.1.200")
    pages = [f for f in files if f.endswith(".html")]
    assert {"index.html", "updates/index.html", "updates/aktuell.html", "anleitungen/index.html"} <= set(pages)
    assert "updates/0.1.1.200.html" in pages          # the newest update gets the build number
    for u in b.C.UPDATES[1:]:
        assert f"updates/{u['version']}.html" in pages
    for g in b.C.GUIDES:
        assert f"anleitungen/{g['slug']}.html" in pages
    for page in pages:
        text = (out / page).read_text(encoding="utf-8")
        # no scripts, styles, images or fonts from elsewhere (works offline, nothing tracked)
        assert not re.search(r'<(script|link|img)[^>]+(src|href)="https?:', text), page
        for ref in re.findall(r'(?:href|src)="([^"]+)"', text):
            if ref.startswith(("http://", "https://", "#", "mailto:", "novaos-app:")):
                continue
            target = os.path.normpath(os.path.join(out, os.path.dirname(page), ref.split("#")[0]))
            assert os.path.isfile(target), f"{page}: broken link {ref}"
        assert "auto" not in re.findall(r"Build ([\w.]+)", text)
        assert ">auto<" not in text and "· auto" not in text
    start = (out / "index.html").read_text(encoding="utf-8")
    assert "NovaOS <span>4</span> <em>Beta</em>" in start and "anleitungen/novaos-3.html" in start and "anleitungen/novaos-4.html" in start
    # everything that is new in NovaOS 4 Beta is on the start page, not only a selection
    beta = next(u for u in b.C.UPDATES if u["title"].startswith("NovaOS 4 Beta „"))
    for _name, items in beta["groups"]:
        for item in items:
            assert b.E(item) in start, item
    # links to a place on the page lead to a place that is there
    for page in pages:
        text = (out / page).read_text(encoding="utf-8")
        for ref in re.findall(r'href="([^"]*#[^"]+)"', text):
            if ref.startswith("http"):
                continue
            name, spot = ref.split("#")
            target = out / os.path.dirname(page) / name if name else out / page
            assert f'id="{spot}"' in target.read_text(encoding="utf-8"), f"{page}: {ref}"
    # an icon has the ending of what it is
    for icon in (out / "assets" / "icons").iterdir():
        data = icon.read_bytes()
        assert data.startswith(b"\x89PNG") if icon.suffix == ".png" else b"<svg" in data, icon
    newest = (out / "updates" / "aktuell.html").read_text(encoding="utf-8")
    assert "NovaOS 4 · Build 0.1.1.200" in newest and b.E(b.C.UPDATES[0]["title"]) in newest


def test_edition_and_day_of_an_update(monkeypatch):
    b = load_builder()
    assert [b.edition_of(v) for v in ("0.1.1.97", "0.1.1.98", "0.1.1.102", "0.1.1.120", "0.1.1.140", "0.1.1.150", "neu")] == [
        "NovaOS", "NovaOS 2", "NovaOS 2", "NovaOS 3", "NovaOS 3", "NovaOS 4", "NovaOS 4"]
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1767225600")
    assert b.build_day() == "01.01.2026"
    assert b.resolve_updates("0.1.1.120")[0]["date"] == "01.01.2026"
    # only the newest one may be "auto"
    assert all(u["version"] != "auto" and u["date"] != "auto" for u in b.C.UPDATES[1:])


def test_browser_start_page_points_into_the_site(tmp_path):
    with open(os.path.join(ROOT, "packages", "novaos-browser", "root", "etc", "firefox", "policies",
                           "policies.json"), encoding="utf-8") as fh:
        pol = json.load(fh)["policies"]
    prefix = "file:///usr/share/novaos/website/"
    urls = [pol["Homepage"]["URL"]] + [m["url"] for m in pol["ManagedBookmarks"]
                                       if "url" in m and not m["url"].startswith("novaos-app:")]
    assert pol["Handlers"]["schemes"]["novaos-app"]["ask"] is False   # "als App installieren" without a question
    b = load_builder()
    out = tmp_path / "site"
    b.build(str(out), "")
    for url in urls:
        assert url.startswith(prefix)
        assert (out / url[len(prefix):]).is_file(), url


def test_update_details_url(tmp_path):
    import pytest

    um = pytest.importorskip("novaos.updates.main")
    assert um.update_details_url(str(tmp_path)).startswith("https://")      # not installed: online
    (tmp_path / "updates").mkdir()
    (tmp_path / "updates" / "aktuell.html").write_text("<html></html>")
    assert um.update_details_url(str(tmp_path)) == f"file://{tmp_path}/updates/aktuell.html"
