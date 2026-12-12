# India–US Trade Deal Clock

A Doomsday-Clock-style estimate of how close India and the US are to signing the first tranche of their Bilateral Trade Agreement.

Live page: https://yuvrajkhetan.github.io/india-us-deal-clock/

All figures are computed in the browser from the data in `data/model.json`, which the build copies into `index.html`. The data is refreshed daily with new dated, sourced inputs; the update follows [UPDATING.md](UPDATING.md).

## Building

```bash
python3 scripts/check_data.py
```

checks `data/model.json` (valid fields and dates, date order, allowed scores and severities, https links, no em dashes) and lists every problem it finds.

## Link preview

`python3 scripts/build_share.py` (needs Playwright for Python, which it installs from `requirements.txt` if missing) runs the same checks, copies `data/model.json` into `index.html`, and regenerates `og.png`, the share tags and the pre-rendered page content (so crawlers that skip JavaScript still see the readings). It stops with the page's own error if the page's script fails. If a Chromium is preinstalled at `/opt/pw-browsers/chromium` (as in Claude's cloud containers) or at the path in `CHROMIUM_PATH`, it uses that browser instead of Playwright's own. Fonts in `fonts/` are used under the SIL Open Font License.
