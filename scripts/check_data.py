#!/usr/bin/env python3
"""Check data/model.json before it goes on the page.

    python3 scripts/check_data.py

Prints every problem it finds and exits with status 1 if there are any.
scripts/build_share.py runs the same checks first and stops if they fail,
so a bad update never reaches index.html.

What it checks:
- the file is valid JSON with the expected fields, and no unknown fields
  (a misspelt key such as "sevrity" would otherwise be silently ignored)
- dates are real YYYY-MM-DD dates, no later than asOf, and asOf is not
  later than today in India
- each list is in date order
- scores and severities use the allowed values, and stages only move up
- stage labels match the page's stage names, signal text reads on from the
  speaker ("says ..."), and target labels read on from "The official target to"
- links start with https://
- no em dashes in any text, and no exact duplicate entries
"""
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "model.json"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# Stage names, as listed in the method table on the page (STAGE_LADDER in index.html).
STAGE_LABELS = {10: "Talks launched", 20: "Scope of talks agreed", 30: "Negotiating rounds under way",
                60: "Framework agreed", 75: "Agreement text almost final",
                85: "Agreement text finished, in legal review",
                90: "Negotiations concluded and announced", 95: "Signing date fixed", 100: "Signed"}
STAGE_SCORES = set(STAGE_LABELS)
SEVERITIES = {5, 15, 25, 40}
SIGNAL_SCORES = {-2, -1, 0, 1, 2}

# list name -> (fields each entry must have, field the list is ordered by)
LISTS = {
    "stages": ({"date", "score", "label", "src"}, "date"),
    "blockers": ({"name", "short", "severity", "start", "end", "src"}, "start"),
    "engagements": ({"date", "label", "src"}, "date"),
    "targets": ({"set", "due", "label", "src"}, "set"),
    "signals": ({"date", "who", "score", "text", "src"}, "date"),
    "keyEvents": ({"date", "title", "text", "src"}, "date"),
}
TOP = {"asOf", "start", "midnight", "signed", "weights", "calibration", "intent"} | set(LISTS)


def parse_date(value):
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def check(model, today=None):
    """Return a list of problems with the model (empty if it is fine)."""
    errors = []
    err = errors.append
    today = today or datetime.datetime.now(IST).date()

    if not isinstance(model, dict):
        return ["the top level must be a JSON object"]
    for key in sorted(TOP - model.keys()):
        err(f"missing top-level field '{key}'")
    for key in sorted(model.keys() - TOP):
        err(f"unknown top-level field '{key}'")

    as_of = parse_date(model.get("asOf"))
    start = parse_date(model.get("start"))
    if as_of is None:
        err(f"asOf {model.get('asOf')!r} is not a YYYY-MM-DD date")
    elif as_of > today:
        err(f"asOf {as_of} is later than today in India ({today})")
    if start is None:
        err(f"start {model.get('start')!r} is not a YYYY-MM-DD date")
    elif as_of and start > as_of:
        err(f"start {start} is later than asOf {as_of}")
    if model.get("signed") is not None:
        signed = parse_date(model["signed"])
        if signed is None:
            err(f"signed {model['signed']!r} must be null or a YYYY-MM-DD date")
        elif as_of and signed > as_of:
            err(f"signed {signed} is later than asOf {as_of}")

    def numbers(name, keys):
        block = model.get(name)
        if not isinstance(block, dict):
            err(f"'{name}' must be an object")
            return {}
        for k in sorted(keys - block.keys()):
            err(f"{name}: missing '{k}'")
        for k in sorted(block.keys() - keys):
            err(f"{name}: unknown field '{k}'")
        for k in keys & block.keys():
            if not isinstance(block[k], (int, float)) or isinstance(block[k], bool):
                err(f"{name}.{k} must be a number")
        return block

    weights = numbers("weights", {"progress", "obstacles", "intent"})
    if weights and all(isinstance(v, (int, float)) for v in weights.values()) and sum(weights.values()) != 100:
        err(f"weights add up to {sum(weights.values())}, not 100")
    cal = numbers("calibration", {"midpoint", "scale", "windowDays"})
    for k in ("scale", "windowDays"):
        if isinstance(cal.get(k), (int, float)) and cal[k] <= 0:
            err(f"calibration.{k} must be greater than 0")
    intent = numbers("intent", {"halfLifeDays", "neutralEvents", "meeting", "missedTarget"})
    if isinstance(intent.get("halfLifeDays"), (int, float)) and intent["halfLifeDays"] <= 0:
        err("intent.halfLifeDays must be greater than 0")

    for name, (required, order_key) in LISTS.items():
        items = model.get(name)
        if not isinstance(items, list):
            err(f"'{name}' must be a list")
            continue
        seen = set()
        previous = None
        for i, item in enumerate(items):
            where = f"{name}[{i}]"
            if not isinstance(item, dict):
                err(f"{where} must be an object")
                continue
            label = item.get("label") or item.get("title") or item.get("name") or item.get("text")
            if isinstance(label, str):
                where += f" ({label[:50]})"
            for k in sorted(required - item.keys()):
                err(f"{where}: missing '{k}'")
            for k in sorted(item.keys() - required):
                err(f"{where}: unknown field '{k}'")

            for k, v in item.items():
                if k in {"date", "start", "set", "due"} or (k == "end" and v is not None):
                    d = parse_date(v)
                    if d is None:
                        err(f"{where}: {k} {v!r} is not a YYYY-MM-DD date")
                    elif as_of and d > as_of and k != "due":
                        err(f"{where}: {k} {d} is later than asOf {as_of}")
                elif k == "src":
                    if not isinstance(v, str) or not v.startswith("https://") or any(c.isspace() for c in v):
                        err(f"{where}: src must be an https:// link with no spaces")
                elif isinstance(v, str) and not v.strip():
                    err(f"{where}: {k} is empty")

            key = json.dumps(item, sort_keys=True)
            if key in seen:
                err(f"{where}: exact duplicate of an earlier entry")
            seen.add(key)

            here = parse_date(item.get(order_key))
            if here and previous and here < previous:
                err(f"{where}: out of date order ({order_key} {here} comes after {previous}); "
                    f"keep '{name}' sorted by {order_key}")
            previous = here or previous

        if name == "stages":
            last = None
            for i, s in enumerate(items):
                score = s.get("score") if isinstance(s, dict) else None
                if score not in STAGE_SCORES:
                    err(f"stages[{i}]: score {score!r} is not one of {sorted(STAGE_SCORES)}")
                elif last is not None and score <= last:
                    err(f"stages[{i}]: score {score} does not move up the ladder from {last}")
                else:
                    last = score
                if score in STAGE_LABELS and s.get("label") != STAGE_LABELS[score]:
                    err(f"stages[{i}]: label must be {STAGE_LABELS[score]!r} for score {score}")
            if items and start and isinstance(items[0], dict) and parse_date(items[0].get("date")) and \
                    parse_date(items[0]["date"]) > start:
                err("stages: the first stage must be dated on or before 'start'")
        elif name == "blockers":
            for i, b in enumerate(items):
                if not isinstance(b, dict):
                    continue
                if b.get("severity") not in SEVERITIES:
                    err(f"blockers[{i}]: severity {b.get('severity')!r} is not one of {sorted(SEVERITIES)}")
                s, e = parse_date(b.get("start")), parse_date(b.get("end"))
                if s and e and e <= s:
                    err(f"blockers[{i}]: end {e} must be after start {s}")
        elif name == "signals":
            for i, s in enumerate(items):
                if isinstance(s, dict) and (s.get("score") not in SIGNAL_SCORES or isinstance(s.get("score"), bool)):
                    err(f"signals[{i}]: score {s.get('score')!r} is not one of -2, -1, 0, 1, 2")
                text = s.get("text") if isinstance(s, dict) else None
                if isinstance(text, str) and not text[:1].islower():
                    err(f"signals[{i}]: text must read on from 'who', starting with a verb such as 'says' ({text[:40]!r})")
        elif name == "targets":
            for i, t in enumerate(items):
                if not isinstance(t, dict):
                    continue
                if isinstance(t.get("label"), str) and not t["label"].startswith("sign "):
                    err(f"targets[{i}]: label must start with 'sign ' (the page shows 'The official target to <label> passes without a deal')")
                s, d = parse_date(t.get("set")), parse_date(t.get("due"))
                if s and d and d < s:
                    err(f"targets[{i}]: due {d} is before set {s}")

    def walk(value, path):
        if isinstance(value, str):
            if "—" in value:
                err(f"{path}: contains an em dash")
        elif isinstance(value, list):
            for i, v in enumerate(value):
                walk(v, f"{path}[{i}]")
        elif isinstance(value, dict):
            for k, v in value.items():
                walk(v, f"{path}.{k}" if path else k)
    walk(model, "")
    return errors


def load():
    """Read data/model.json. Returns (model, problems)."""
    try:
        text = DATA.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, [f"{DATA.relative_to(ROOT)} not found"]
    try:
        model = json.loads(text)
    except json.JSONDecodeError as e:
        return None, [f"{DATA.relative_to(ROOT)} is not valid JSON: {e}"]
    return model, check(model)


def main():
    model, errors = load()
    if errors:
        print(f"{len(errors)} problem(s) in {DATA.relative_to(ROOT)}:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)
    print(f"{DATA.relative_to(ROOT)} looks good (asOf {model['asOf']}).")


if __name__ == "__main__":
    main()
