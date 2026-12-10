#!/usr/bin/env python3
"""Dagster run-page shots, each in a fresh browser context.

    dagster_run_shots.py RUN_ID OUT_DIR [--url http://127.0.0.1:3000] [--prefix shot-]
                         [--logs step:my_asset_step --logs step:dbt_step ...]

Writes PREFIX1.png (step graph enlarged, the succeeded-steps list open), then one PNG per
--logs filter (the event log maximised, filtered by Dagster's own `?logs=` query), then a last
PNG of the end of the whole log (where a final health/summary step usually reports).

Why it is built this way (all found the hard way):
- the UI keeps pane toggles in localStorage, so the same click opens one run and closes the
  next — a fresh context per shot makes every click deterministic;
- typing into the log filter box gets mangled by its autocomplete; `?logs=step:<key>` does not;
- a "Join the Dagster community" dialog appears in fresh contexts: Skip is clicked if shown;
- the two toggles are at fixed positions in a 1920x1080 viewport (graph: 1713,80; log: 1891,420);
  if a Dagster upgrade moves them, take one exploratory screenshot and adjust.
"""
import argparse
from urllib.parse import quote

from playwright.sync_api import sync_playwright


def settle(p):
    try:
        p.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass  # the run page long-polls
    p.wait_for_timeout(1500)


def fresh(pw, url):
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1,
                   color_scheme="dark")
    p.goto(url)
    settle(p)
    skip = p.get_by_role("button", name="Skip")
    if skip.count():
        skip.first.click()
        settle(p)
    return b, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("out_dir")
    ap.add_argument("--url", default="http://127.0.0.1:3000")
    ap.add_argument("--prefix", default="shot-")
    ap.add_argument("--logs", action="append", default=[],
                    help="a log filter, e.g. step:bronze__orders (repeatable)")
    a = ap.parse_args()
    run = f"{a.url.rstrip('/')}/runs/{a.run_id}"
    n = 1
    with sync_playwright() as pw:
        b, p = fresh(pw, run)
        p.mouse.click(1713, 80)          # enlarge the step graph
        settle(p)
        succeeded = p.get_by_text("Succeeded (", exact=False)
        if succeeded.count():
            succeeded.first.click()
            settle(p)
        p.screenshot(path=f"{a.out_dir}/{a.prefix}{n}.png")
        b.close()
        for f in a.logs:
            n += 1
            b, p = fresh(pw, f"{run}?logs={quote(f)}")
            p.mouse.click(1891, 420)     # maximise the log
            settle(p)
            p.screenshot(path=f"{a.out_dir}/{a.prefix}{n}.png")
            b.close()
        n += 1
        b, p = fresh(pw, run)
        p.mouse.click(1891, 420)
        settle(p)
        p.screenshot(path=f"{a.out_dir}/{a.prefix}{n}.png")
        b.close()
    print(f"{n} shot(s) in {a.out_dir}")


if __name__ == "__main__":
    main()
