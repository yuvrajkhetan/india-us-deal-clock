# India–US Trade Deal Clock

A Doomsday-style clock showing how close India and the US are to signing the first part of their Bilateral Trade Agreement.

Live page: https://yuvrajkhetan.github.io/india-us-deal-clock/

## How it works

The data lives in `data/model.json`: dated, sourced statements, meetings, deadlines, obstacles and stages of the talks. The page's script turns it into a deal score out of 100, the time on the clock, the chances of signing and the history chart. A scheduled task adds new items every day by following [UPDATING.md](UPDATING.md).

## Checking and building

Check the data:

```bash
python3 scripts/check_data.py
```

It lists every problem it finds: misspelt or missing fields, impossible or out-of-order dates, scores or severities outside the allowed values, links that are not `https://`, em dashes and duplicate entries.

Build the page:

```bash
python3 scripts/build_share.py
```

This runs the same check, copies the data into `index.html`, and regenerates three things:

- `og.png`, the image shown when the link is shared
- the share tags in `index.html`
- a pre-rendered copy of the page content, so search engines that do not run JavaScript still see the clock

If the page's script fails, the build stops and shows the error. The build needs Playwright for Python, which it installs from `requirements.txt` if it is missing. If Chromium is already installed at `/opt/pw-browsers/chromium` (as in Claude's cloud sessions), or at the path set in `CHROMIUM_PATH`, the build uses that browser instead of downloading Playwright's own.

Build the copy for the Claude artifact:

```bash
python3 scripts/build_artifact.py
```

This writes `artifact.html` from `index.html`, with fonts from Google Fonts, and checks that it shows exactly the same text as the site. The daily update publishes that file to the artifact, so the artifact always runs the same code as the site.

The fonts in `fonts/` are used under the SIL Open Font License.
