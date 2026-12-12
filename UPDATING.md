# How the daily update works

These are the standing instructions for the scheduled daily update of the India–US Trade Deal Clock. The scheduled task only points here, so changing this file changes how every future update runs.

The clock lives in two places, and both get the same update:

- **Live site:** this repo (`yuvrajkhetan/india-us-deal-clock`). GitHub Pages serves `index.html` from `main` at https://yuvrajkhetan.github.io/india-us-deal-clock/. The owner has authorised the update to commit and push data updates to `main`.
- **Claude artifact:** https://claude.ai/artifact/51F4z3LDJLMLLi7cGQ5MWY

## What the clock measures

How close India and the US are to formally **signing** the first tranche (interim agreement) of their Bilateral Trade Agreement. It is shown Doomsday-style as minutes to midnight (estimate 0% = 60 minutes, 100% = midnight = signing), plus the chance of signing within 30, 60 and 90 days.

Every number is computed by the page's script from the data in `data/model.json`. `scripts/build_share.py` checks that file, copies it into `index.html` (the `<script type="application/json" id="model">` block), then regenerates the share image and pre-rendered content. The update only edits `data/model.json` and then runs the build. Never edit the JSON block in `index.html` by hand: the build overwrites it. Do not change the page design, weights, calibration, intent settings or scoring code.

## Source policy

The owner's instruction: use primary or tier 1 sources wherever possible, so the record is complete and can be trusted.

- **Primary (best):** official government pages and documents: pib.gov.in, mea.gov.in, commerce.gov.in, pmindia.gov.in, whitehouse.gov, ustr.gov, state.gov, commerce.gov, trade.gov, treasury.gov, federalregister.gov, congress.gov, supremecourt.gov, and other .gov, .gov.in or .nic.in sites; parliamentary answers (sansad.in); officials' verified social media posts.
- **Tier 1 secondary:** Reuters, AP, AFP, Bloomberg (including Bloomberg Government), Financial Times, Wall Street Journal, New York Times, Washington Post, BBC, Politico, CNBC, The Economist, Nikkei Asia; PTI, ANI (aninews.in), The Hindu, BusinessLine, Indian Express, Hindustan Times, Times of India, Economic Times, Mint, Business Standard, NDTV, AIR News (newsonair.gov.in), DD News.
- For an official statement, action, document or date, link the **primary** source when one exists; otherwise the tier 1 report.
- Use any other outlet only if no primary or tier 1 source covers the item **and** it is an official's on-record statement quoted directly. Never use another outlet as the only basis for an obstacle, stage, target or key event.
- Never use aggregators, blogs, brokerage or market-tips sites, law-firm or consultancy notes, or outlets re-reporting second hand.
- **Completeness:** search these sources systematically, not just with one general web search. Run several searches per topic naming the outlets or official sites (e.g. "site:pib.gov.in", "site:ustr.gov", "Reuters", "Business Standard"); WebSearch's `allowed_domains` filter can also be used, but if it errors, fall back to plain searches and keep only results from the lists above. Check the official readouts of any meeting or call you add.
- Never invent or guess a URL. Only use URLs seen in search results or fetched pages.

## Steps

1. Attach and clone this repo (owner `yuvrajkhetan`, repo `india-us-deal-clock`, push access). Open `data/model.json` and note its `asOf` date. If `asOf` is already today's date (India time) on `origin/main`, today's update has already run: stop and say so.
2. Research news from `asOf` to today, following the source policy. Topics: the India-US trade deal and BTA first tranche; statements by Goyal, the Commerce Secretary, Jaishankar, Modi, Trump, Greer/USTR, Rubio, the White House and the US Ambassador; US tariffs on India; Section 301 cases involving India; Russian oil and India-US relations; negotiating rounds. Use only dated reports. Do not re-add inputs already in the JSON.
3. Add new inputs to `data/model.json` following these rules exactly. Keep every list in date order: insert each new entry in its place rather than appending it at the end (`stages`, `engagements`, `signals` and `keyEvents` by `date`, `blockers` by `start`, `targets` by `set`). Three factors: Progress (stages), Obstacles (blockers), and Intent (built automatically from signals, engagements and missed targets).
   - **signals:** on-record statements by leaders, ministers, negotiators or officials about the deal. Score each statement **at face value**; do not second-guess tactics or audience. −2 hostile, −1 negative/cautious/conditional, +1 positive, +2 "very close"/closing/signing announced. Use 0 only for truly neutral or evenly mixed statements. A postponed or cancelled negotiating round is also recorded here with score −1. Use the official's own words, not a journalist's paraphrase. Fields: `date`, `who`, `score`, `text` (short; quotes under 15 words), `src`.
   - **engagements:** formal negotiating rounds, ministerial meetings on the deal, leaders' calls or meetings (each counts +1). Fields: `date` (last day), `label`, `src`.
   - **targets:** any new official target date for signing. Fields: `set`, `due`, `label`, `src`. A missed target counts −2 automatically the day after it passes.
   - **blockers** (obstacles): new live obstacles with a start date; set `end` when resolved. Severity: 40 if either side suspends talks; 25 for a punitive measure, a dated threat, or the legal basis of the deal being struck down; 15 for a core unresolved issue or a legal/policy review still pending (e.g. tariff law in flux, a pending US investigation); 5 for a side irritant. Name policy items "Policy uncertainty: ...". Fields: `name`, `short`, `severity`, `start`, `end`, `src`. `short` is a plain name for the Obstacles breakdown on the page, without a "Policy uncertainty:" or "Dated threat:" prefix (e.g. "Proposed 25% Section 301 overcapacity tariff").
   - **stages:** append only if the stage moves up the ladder (95 signing date fixed, 100 signed). If the first tranche is formally signed, set `signed` to the signing date and add a stage with score 100.
   - **keyEvents:** add only for a major turning point in the talks, such as a new tariff, an agreed framework or a missed deadline, so the list stays short. Fields: `date`, `title` (1 to 4 words), `text` (one full sentence), `src`.
4. Set `asOf` to today's date (YYYY-MM-DD, India time). No em dashes in any text. Run `python3 scripts/check_data.py` and fix everything it reports. It checks that the JSON is valid, every field is spelt right, dates are real and in order and not after `asOf`, scores and severities use the allowed values, stages only move up, links are `https://`, and there are no em dashes or duplicate entries.
5. From the repo root run `python3 scripts/build_share.py`. It runs the same checks and stops if they fail, copies the data into `index.html`, and stops with the page's own error message if the page's script fails; fix the cause, never work around it. It renders `og.png` (the 1200×630 image shown when the link is shared), rewrites the share tags, and writes the computed page content into `index.html` so search engines see it without running JavaScript. Open `og.png` and check the number and date look right.
6. Commit `data/model.json`, `index.html`, `og.png` and `sitemap.xml` with a message like "Daily data update, <date>" and push to `main`. If the push is rejected because `main` moved, pull with rebase and check step 1 again before retrying.
7. Republish the artifact. Run `python3 scripts/build_artifact.py`. It builds `artifact.html` from the rebuilt `index.html` (same code, wording and data; only the fonts load from Google Fonts) and stops with an error if the result shows different text from `index.html` or scrolls sideways on a phone. Then read the artifact (Artifact tool, action "read", URL above; a publish without this read is refused) and publish `artifact.html` to the same URL with no icon. Never edit the artifact's saved copy by hand or paste only the data into it: `index.html` is the single source, so every change to the page reaches the artifact on the next run. `artifact.html` is not committed.
8. Write a 2-3 line summary for the owner: new estimate, minutes to midnight and chances, and the main inputs added with their sources. If nothing new happened, still update `asOf` in both places, rerun step 5, push, and say "No new inputs today". If any input had to rely on a source outside the primary and tier 1 lists, name it. If the repo push fails, still do step 7 and say plainly that the live site was not updated and why. If step 5 or step 7's check fails, do not publish the artifact; leave it as it is and say why.

## Formulas (for the summary)

- Intent = 50 + 25 × Σ(w·v) / (Σw + 3), over all events up to today, where v is the event score and w = 0.5^(age in days / 30)
- Estimate = 50% Progress + 30% Obstacles + 20% Intent
- Minutes to midnight = 60 × (100% − Estimate)
- 90-day chance = 1 / (1 + exp(−(Estimate − 70) / 6)); 30- and 60-day chance = 1 − (1 − p90)^(days / 90)

Style: plain language a general reader can follow, and no em dashes. Write `keyEvents` text, obstacle `short` names and stage labels as plain words or full sentences, not headline shorthand. Explain or avoid acronyms; the page's glossary already covers BTA, USTR, Section 301, IEEPA, the Graham Act and PERM. Write dates in text as "25 January 2027".
