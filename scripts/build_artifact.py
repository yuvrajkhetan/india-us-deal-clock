#!/usr/bin/env python3
"""Build the Claude artifact's page from index.html, and check it matches the site.

Run from anywhere, after scripts/build_share.py:
    python3 scripts/build_artifact.py [--out PATH]

index.html is the only source for the artifact. This script copies its styles,
markup, data and script into one file (artifact.html at the repo root unless
--out says otherwise) with these differences, which the artifact needs:

- fonts load from Google Fonts, because the repo's font files are not published with it;
- the share tags, icons, structured data and visitor counter are left out;
- the pre-rendered page content between <!-- bake:ID --> markers is left out,
  since the page's script draws it on load.

The file has no <!doctype>, <html>, <head> or <body> tags: the artifact service
wraps the page in its own when it is published.

It then opens index.html and the new file side by side in headless Chromium at
phone width and stops with an error if either page fails, if the artifact
scrolls sideways, or if the two pages show different text.
"""
import argparse
import pathlib
import re
import tempfile

from build_share import ROOT, INDEX, launch, open_page, serve, sync_playwright

GOOGLE_FONTS = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Public+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Oswald:wght@400;500;600&display=swap">"""


def between(text, start, end):
    i = text.find(start)
    j = text.find(end, i + len(start))
    if i < 0 or j < 0:
        raise SystemExit(f"index.html: could not find {start!r} ... {end!r}")
    return text[i + len(start):j]


def build(src):
    title = re.search(r"<title>.*?</title>", src)
    head_style = re.search(r"<style>\n(.*?)</style>\n</head>", src, re.S)
    if not title or not head_style:
        raise SystemExit("index.html: could not find the <title> or the <style> block in <head>")
    base_css = "\n".join(line for line in head_style.group(1).splitlines()
                         if line.strip() and not line.startswith("@font-face"))

    body = between(src, "<body>\n", "</body>")
    # Leave out the visitor counter (it only runs on the live site anyway) and the baked content.
    cut = body.find("<!-- Visitor counts")
    if cut >= 0:
        body = body[:cut]
    body = re.sub(r"<!--bake:(\w+)-->.*?<!--/bake:\1-->", "", body, flags=re.S)
    body = re.sub(r"^[ \t]*<!--.*?-->[ \t]*\n", "", body, flags=re.M | re.S)
    if "<!--" in body:
        raise SystemExit("index.html: an HTML comment was left in the artifact page; update build_artifact.py")
    if "@font-face" in body or "fonts/" in body:
        raise SystemExit("index.html: the body refers to the repo's font files, which the artifact does not have")

    return "\n".join([
        title.group(0),
        '<meta name="claude:viewport-fit-sides" content="cover">',
        GOOGLE_FONTS,
        "<style>\n" + base_css + "\n</style>",
        body.rstrip() + "\n",
    ])


def check(page_html):
    """Render index.html and the artifact page at phone width; their text must match."""
    with tempfile.TemporaryDirectory() as tmp:
        # Local stand-in for the artifact service's wrapper, so the check runs in standards mode.
        wrapped = pathlib.Path(tmp) / "artifact.html"
        wrapped.write_text('<!doctype html><html><head><meta charset="utf-8">'
                           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                           "</head><body>\n" + page_html + "</body></html>", encoding="utf-8")
        server = serve()
        phone = {"width": 390, "height": 900}
        try:
            with sync_playwright() as p:
                browser = launch(p)
                site = open_page(browser, f"http://127.0.0.1:{server.server_port}/index.html", phone, "#events li")
                art = open_page(browser, wrapped.as_uri(), phone, "#events li")
                site_text = site.inner_text(".wrap")
                art_text = art.inner_text(".wrap")
                overflow = art.evaluate("document.documentElement.scrollWidth > innerWidth")
                browser.close()
        finally:
            server.shutdown()
    if overflow:
        raise SystemExit("The artifact page scrolls sideways at phone width.")
    if site_text != art_text:
        a, b = site_text.splitlines(), art_text.splitlines()
        first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        raise SystemExit("The artifact page shows different text from index.html, from line "
                         f"{first + 1}:\n  site:     {a[first] if first < len(a) else '(end)'}\n"
                         f"  artifact: {b[first] if first < len(b) else '(end)'}")
    return site_text


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "artifact.html"), help="where to write the page (default: artifact.html)")
    args = ap.parse_args()
    page_html = build(INDEX.read_text(encoding="utf-8"))
    text = check(page_html)
    out = pathlib.Path(args.out)
    out.write_text(page_html, encoding="utf-8")
    updated = next((line for line in text.splitlines() if line.startswith("Updated ")), "")
    print(f"Wrote {out} ({len(page_html.encode()):,} bytes). It matches index.html. {updated}")
