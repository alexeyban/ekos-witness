#!/usr/bin/env python3
"""Browser screenshots in a persistent Playwright context ($DEMO/.browser-profile), 1920x1080.

As a CLI:   web_shot.py URL OUT.png [--wait-text TEXT] [--click TEXT ...]
                         [--zoom 1.7] [--scroll-to TEXT | --center TEXT]
--zoom enlarges a page whose content column is narrow (text too small at 1920x1080);
--scroll-to puts an element with that exact text at the top, --center in the middle.
As a module: `with browser() as page: shot(page, url, out)` for scripted steps.
Every shot waits for network idle plus 1 s.
"""
import argparse
import contextlib
import os
from pathlib import Path

import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provenance import sidecar  # noqa: E402

PROFILE = Path(os.environ.get("DEMO", ".")) / ".browser-profile"


@contextlib.contextmanager
def browser(headless=True):
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            str(PROFILE), headless=headless, viewport={"width": 1920, "height": 1080},
            device_scale_factor=1, color_scheme="dark")
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            yield page
        finally:
            ctx.close()


def settle(page, timeout=30000):
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass  # long-polling pages never go fully idle
    page.wait_for_timeout(1000)


def shot(page, url, out, wait_text=None, clicks=(), timeout=60000, zoom=None,
         scroll_to=None, center=None):
    if url:
        page.goto(url, timeout=timeout)
    if wait_text:
        page.get_by_text(wait_text).first.wait_for(timeout=timeout)
    for c in clicks:
        page.get_by_text(c, exact=True).first.click()
        settle(page)
    settle(page)
    if zoom:
        page.evaluate(f"document.body.style.zoom = '{zoom}'")
        page.wait_for_timeout(500)
    target = scroll_to or center
    if target:
        block = "start" if scroll_to else "center"
        page.get_by_text(target, exact=True).first.evaluate(
            f"e => e.scrollIntoView({{block: '{block}'}})")
        if scroll_to:
            page.evaluate("window.scrollBy(0, -24)")
        page.wait_for_timeout(800)
    page.screenshot(path=out)
    sidecar(out, kind="web", url=url, final_url=page.url, title=page.title(), clicks=list(clicks or []),
            zoom=zoom, scroll_to=scroll_to, center=center)
    print(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--wait-text")
    ap.add_argument("--click", action="append", default=[])
    ap.add_argument("--zoom")
    ap.add_argument("--scroll-to")
    ap.add_argument("--center")
    a = ap.parse_args()
    with browser() as page:
        shot(page, a.url, a.out, a.wait_text, a.click, zoom=a.zoom, scroll_to=a.scroll_to,
             center=a.center)


if __name__ == "__main__":
    main()
