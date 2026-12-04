from __future__ import annotations

import re

from bs4 import BeautifulSoup

_DATA_SCRIPT_TYPES = {"application/json", "application/ld+json"}
_NAV_SELECTORS = "nav ul, nav ol, [role='navigation'] ul, [role='navigation'] ol"
_NAV_STYLE = (
    "display: block !important; height: auto !important; max-height: none !important; "
    "visibility: visible !important; opacity: 1 !important; overflow: visible !important;"
)


def prepare_static_html(soup: BeautifulSoup) -> None:
    """Freeze a page's DOM for local navigation, without its application runtime.

    This is a presentation transform, not an HTML security sanitizer. Render
    client-only pages before calling it; the crawler still discovers references
    and rewrites URLs from the resulting snapshot afterwards.
    """
    for script in list(soup.find_all("script")):
        script_type = str(script.get("type", "")).split(";", 1)[0].strip().lower()
        if script_type not in _DATA_SCRIPT_TYPES or script.has_attr("src"):
            script.decompose()

    for link in list(soup.find_all("link")):
        rel = link.get("rel", [])
        if isinstance(rel, str):
            rel = rel.split()
        rel = {value.lower() for value in rel}
        if "modulepreload" in rel or (
            "preload" in rel and str(link.get("as", "")).lower() == "script"
        ):
            link.decompose()
            continue

        # Prerendered Angular pages defer CSS until an inline script restores
        # this media value. Retain the styles when that script is removed.
        if "stylesheet" in rel and link.has_attr("data-beasties-media"):
            link["media"] = link.attrs.pop("data-beasties-media")
        onload = str(link.get("onload", ""))
        if "stylesheet" in rel and re.search(r"\bmedia\s*=\s*(['\"])all\1", onload):
            link["media"] = "all"
        if (
            "preload" in rel
            and str(link.get("as", "")).lower() == "style"
            and re.search(r"\brel\s*=\s*(['\"])stylesheet\1", onload)
        ):
            link["rel"] = ["stylesheet"]
            link.attrs.pop("as", None)

    for tag in soup.find_all(True):
        for attr in list(tag.attrs):
            if attr.lower().startswith("on") or (
                attr.lower() in {"href", "xlink:href"}
                and str(tag[attr]).strip().lower().startswith("javascript:")
            ):
                del tag[attr]

    lists = soup.select(_NAV_SELECTORS)
    for nav_list in lists:
        nav_list.attrs.pop("hidden", None)
        nav_list.attrs.pop("aria-hidden", None)
        # Inline !important declarations can override the fallback stylesheet;
        # append after those declarations so collapsed lists really open.
        original_style = str(nav_list.get("style", "")).rstrip("; ")
        if _NAV_STYLE.rstrip(";") not in original_style:
            nav_list["style"] = f"{original_style}; {_NAV_STYLE}".lstrip("; ")

    if lists and soup.find("style", attrs={"data-website-downloader": "static-navigation"}) is None:
        style = soup.new_tag("style", attrs={"data-website-downloader": "static-navigation"})
        style.string = f"{_NAV_SELECTORS} {{ {_NAV_STYLE} }}"
        (soup.head if soup.head is not None else soup).append(style)
