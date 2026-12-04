from __future__ import annotations

import json
from contextlib import nullcontext
from types import SimpleNamespace

from bs4 import BeautifulSoup

from website_downloader.crawler import CrawlOptions, crawl_site
from website_downloader.render import RenderedPage
from website_downloader.static import prepare_static_html


def test_static_snapshot_removes_runtime_but_keeps_data_and_content() -> None:
    soup = BeautifulSoup(
        """
        <html><head>
          <script src="app.js" type="module"></script>
          <script>window.location = '/';</script>
          <script type="application/ld+json">{"name": "Docs"}</script>
          <script type="application/json; charset=utf-8">{"page": 1}</script>
          <script type="application/json" src="config.json"></script>
          <link rel="modulepreload" href="chunk.js">
          <link rel="preload" as="script" href="app.js">
          <link rel="icon" href="icon.png">
        </head><body onload="boot()">
          <a href="/about" onclick="route(event)">About</a>
          <a href=" JavaScript:openMenu()">Menu</a>
          <button onclick="submit()">Submit</button>
          <pre>onclick="example()"</pre>
        </body></html>
        """,
        "html.parser",
    )
    prepare_static_html(soup)
    assert [json.loads(script.string) for script in soup.find_all("script")] == [
        {"name": "Docs"},
        {"page": 1},
    ]
    assert [link["href"] for link in soup.find_all("link")] == ["icon.png"]
    assert soup.find("a")["href"] == "/about"
    assert not soup.find_all("a")[1].has_attr("href")
    assert not any(attr.startswith("on") for tag in soup.find_all(True) for attr in tag.attrs)
    assert soup.pre.get_text() == 'onclick="example()"'


def test_static_snapshot_opens_navigation_lists_without_revealing_other_content() -> None:
    soup = BeautifulSoup(
        """
        <nav><ul hidden aria-hidden="true" style="display:none !important; color:red">
          <li><a href="/docs/">Docs</a><ol style="height:0; opacity:0"><li>Child</li></ol></li>
        </ul></nav>
        <div role="navigation"><ul hidden><li>Other menu</li></ul></div>
        <main hidden><ul style="display:none"><li>Unrelated content</li></ul></main>
        """,
        "html.parser",
    )
    prepare_static_html(soup)
    first = str(soup)
    prepare_static_html(soup)
    assert str(soup) == first
    for menu in soup.select("nav ul, nav ol, [role=navigation] ul"):
        assert "hidden" not in menu.attrs and "aria-hidden" not in menu.attrs
        assert "display: block !important" in menu["style"]
        assert "height: auto !important" in menu["style"]
    assert "color:red" in soup.nav.ul["style"]
    assert soup.main.has_attr("hidden")
    assert soup.main.ul["style"] == "display:none"


def test_static_snapshot_keeps_async_stylesheets_applied() -> None:
    soup = BeautifulSoup(
        """
        <link rel="stylesheet" href="angular.css" media="print" data-beasties-media="screen">
        <link rel="stylesheet" href="async.css" media="print" onload="this.media='all'">
        <link rel="preload" as="style" href="preloaded.css" onload="this.rel='stylesheet'">
        <link rel="stylesheet" href="print.css" media="print">
        """,
        "html.parser",
    )
    prepare_static_html(soup)
    angular, async_css, preloaded, print_css = soup.find_all("link")
    assert angular["media"] == "screen" and "data-beasties-media" not in angular.attrs
    assert async_css["media"] == "all" and "onload" not in async_css.attrs
    assert preloaded["rel"] == ["stylesheet"] and "as" not in preloaded.attrs
    assert print_css["media"] == "print"


def test_static_crawl_discovers_pages_and_styles_without_downloading_runtime(local_site, tmp_path):
    base, site = local_site
    path = site / "index.html"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            '<a href="/about.html">About</a>',
            '<nav><ul hidden style="display:none"><li>'
            '<a href="/about.html" onclick="route(event)">About</a></li></ul></nav>',
        ),
        encoding="utf-8",
    )
    output = tmp_path / "static"
    report = output / "crawl.json"
    stats = crawl_site(
        CrawlOptions(start_url=base, root=output, max_pages=2, static_html=True, manifest=report)
    )
    assert stats.pages_written == 2 and stats.errors == 0
    html = BeautifulSoup((output / "index.html").read_bytes(), "html.parser")
    assert html.nav.a["href"] == "about.html"
    assert "hidden" not in html.nav.ul.attrs
    assert not html.find("script", src=True)
    assert not (output / "assets" / "app.js").exists()
    assert (output / "assets" / "extra.css").is_file()
    assert (output / "img" / "logo.png").read_bytes() == (site / "img" / "logo.png").read_bytes()
    assets = json.loads(report.read_text(encoding="utf-8"))["assets"]
    assert not any(row["url"].endswith("app.js") for row in assets)


def test_static_snapshot_runs_after_optional_rendering(local_site, monkeypatch, tmp_path):
    base, _ = local_site
    calls = []

    def fetch(url):
        calls.append(url)
        return RenderedPage(
            '<h1>Rendered content</h1><a href="/about.html">About</a>'
            '<script src="/runtime.js"></script>',
            200,
            {"content-type": "text/html"},
        )

    renderer = SimpleNamespace(fetch=fetch)
    monkeypatch.setattr(
        "website_downloader.crawler.PlaywrightRenderer", lambda **kwargs: nullcontext(renderer)
    )
    output = tmp_path / "rendered"
    stats = crawl_site(
        CrawlOptions(start_url=base, root=output, max_pages=2, render_js=True, static_html=True)
    )
    assert calls == [base, base + "about.html"]
    assert stats.pages_written == 2
    html = (output / "index.html").read_text(encoding="utf-8")
    assert "Rendered content" in html and 'href="about.html"' in html
    assert "runtime.js" not in html


def test_update_switches_snapshot_mode_and_then_reuses_the_matching_cache(
    conditional_site, tmp_path
):
    base, site = conditional_site
    path = site / "index.html"
    path.write_text(path.read_text() + "<script>window.booted=true</script>", encoding="utf-8")
    output = tmp_path / "updated"

    def crawl(static):
        return crawl_site(
            CrawlOptions(start_url=base, root=output, max_pages=1, update=True, static_html=static)
        )

    assert crawl(False).pages_written == 1
    assert "window.booted" in (output / "index.html").read_text()
    # Simulate a pre-feature cache, whose missing static_html field means False.
    cache_path = output / ".website-downloader-cache.json"
    cache = json.loads(cache_path.read_text())
    for entry in cache["entries"].values():
        entry.pop("static_html", None)
    cache_path.write_text(json.dumps(cache), encoding="utf-8")
    assert crawl(True).pages_written == 1
    assert "window.booted" not in (output / "index.html").read_text()
    assert crawl(True).pages_cached == 1
    assert crawl(False).pages_written == 1
    assert "window.booted" in (output / "index.html").read_text()
    assert crawl(False).pages_cached == 1
