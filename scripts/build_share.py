#!/usr/bin/env python3
"""Put data/model.json on the page, then regenerate the link-preview image and dated metadata.

Run from anywhere after updating data/model.json:
    python3 scripts/build_share.py

It first checks data/model.json (see scripts/check_data.py) and stops if
anything is wrong. It then copies the data into index.html's
<script type="application/json" id="model"> block, serves the site locally, opens index.html#og in headless Chromium,
screenshots the 1200x630 share card to og.png, then rewrites the share tags
(between <!-- share:start --> and <!-- share:end -->), the structured-data
dateModified, and sitemap.xml with the current reading and date.

It also bakes the computed content (the reading, chances, inputs, events and
scoring) into index.html between <!-- bake:ID --> markers, so search engines
and AI crawlers that do not run JavaScript still see the full page. The page's
script replaces this content on load, so visitors see no difference.
"""
import functools
import html
import http.server
import pathlib
import re
import json
import os
import subprocess
import sys
import threading

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError:
    # Fresh machines (including each scheduled run's new cloud container) lack the Python package.
    # Install the pinned version from requirements.txt once, then carry on. Only the package is
    # installed: the browser comes from CHROMIUM below, or from `playwright install chromium`.
    reqs = pathlib.Path(__file__).resolve().parent.parent / "requirements.txt"
    print("Playwright for Python is not installed; installing it from requirements.txt ...", flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "-r", str(reqs)])
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright

import check_data

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://yuvrajkhetan.github.io/india-us-deal-clock/"
INDEX = ROOT / "index.html"
IMAGE = ROOT / "og.png"
# A preinstalled Chromium to use instead of the browser build the Python Playwright package expects.
# Claude's cloud containers have one here; set CHROMIUM_PATH to point elsewhere. If the path does not
# exist, Playwright's own browser is used as normal.
CHROMIUM = os.environ.get("CHROMIUM_PATH", "/opt/pw-browsers/chromium")
BAKE_IDS = ["asof", "watch", "headline", "odds", "deltas", "midnight",
            "inputs", "tip", "events", "factors", "methodTable", "scale"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def inline_model(model):
    """Copy the model into index.html's JSON block, which the page's script reads.

    Every "<" is written as \\u003c (it can only occur inside JSON strings), so no
    text in the data can end the <script> element early.
    """
    body = json.dumps(model, indent=1, ensure_ascii=False).replace("<", "\\u003c")
    text = INDEX.read_text(encoding="utf-8")
    text, n = re.subn(r'(<script type="application/json" id="model">\n).*?(\n</script>)',
                      lambda mo: mo.group(1) + body + mo.group(2), text, flags=re.S)
    if n != 1:
        raise SystemExit('<script type="application/json" id="model"> block not found in index.html')
    INDEX.write_text(text, encoding="utf-8")


def open_page(browser, url, viewport, ready):
    """Open a page and wait for it to render, stopping with the page's own error if its script fails."""
    page = browser.new_page(viewport=viewport)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(url)  # waits for the load event, by which time the page's script has run
    if not errors:
        try:
            page.wait_for_selector(ready, timeout=15000)
        except PlaywrightTimeout:
            errors.append(f"timed out waiting for {ready}")
    if errors:
        raise SystemExit(f"The page failed to render ({url}):\n  " + "\n  ".join(errors))
    return page


def launch(playwright):
    if os.path.exists(CHROMIUM):
        return playwright.chromium.launch(executable_path=CHROMIUM)
    return playwright.chromium.launch()


def render():
    server = serve()
    base = f"http://127.0.0.1:{server.server_port}/index.html"
    try:
        with sync_playwright() as p:
            browser = launch(p)
            page = open_page(browser, base + "#og", {"width": 1200, "height": 630}, "#ogcard")
            page.evaluate("document.fonts.ready.then(() => true)")
            page.wait_for_timeout(300)
            share = page.evaluate("window.__share")
            page.screenshot(path=str(IMAGE), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            page = open_page(browser, base, {"width": 1280, "height": 900}, "#events li")
            baked = page.evaluate("""ids => Object.fromEntries(ids.map(id => [id, document.getElementById(id).innerHTML]))""", BAKE_IDS)
            baked["watch:label"] = page.get_attribute("#watch", "aria-label")
            browser.close()
    finally:
        server.shutdown()
    return share, baked


def bake(text, baked):
    """Write rendered content between the bake markers so it is readable without JavaScript."""
    for i in BAKE_IDS:
        body = baked[i].replace("<!--", "").replace("-->", "")
        text, n = re.subn(rf"<!--bake:{i}-->.*?<!--/bake:{i}-->",
                          lambda _: f"<!--bake:{i}-->{body}<!--/bake:{i}-->", text, flags=re.S)
        if n != 1:
            raise SystemExit(f"bake marker for #{i} not found in index.html")
    label = html.escape(baked["watch:label"] or "", quote=True)
    text, n = re.subn(r'(id="watch" role="img")(?: aria-label="[^"]*")?', rf'\1 aria-label="{label}"', text)
    if n != 1:
        raise SystemExit("#watch not found in index.html")
    return text


def write_tags(share, baked):
    minutes = share["minutes"]
    unit = "minute" if minutes == 1 else "minutes"
    title = f"India–US Trade Deal Clock: {minutes} {unit} to midnight"
    desc = (f"{share['p90']}% chance the first tranche of the India–US trade deal "
            f"is signed within 90 days. Updated {share['asOfText']}.")
    version = share["asOf"].replace("-", "")
    img = f"{SITE}og.png?v={version}"
    e = lambda s: html.escape(s, quote=True)
    block = "\n".join([
        "<!-- share:start -->",
        f'<meta name="description" content="{e(desc)}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="India–US Trade Deal Clock">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{SITE}">',
        f'<meta property="og:image" content="{img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{e(f"Clock face showing {minutes} {unit} to midnight")}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{img}">',
        "<!-- share:end -->",
    ])
    text = INDEX.read_text(encoding="utf-8")
    text, n = re.subn(r"<!-- share:start -->.*?<!-- share:end -->", lambda _: block, text, flags=re.S)
    if n != 1:
        raise SystemExit("share markers not found in index.html")
    text = re.sub(r'"dateModified": "[0-9-]*"', f'"dateModified": "{share["asOf"]}"', text)
    text = bake(text, baked)
    INDEX.write_text(text, encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{SITE}</loc><lastmod>{share['asOf']}</lastmod></url>\n"
        "</urlset>\n", encoding="utf-8")
    return title, desc


if __name__ == "__main__":
    model, problems = check_data.load()
    if problems:
        print(f"Not building: {len(problems)} problem(s) in data/model.json:")
        for problem in problems:
            print(f"  - {problem}")
        raise SystemExit(1)
    inline_model(model)
    share, baked = render()
    title, desc = write_tags(share, baked)
    print(f"og.png updated: {title}\n{desc}")
