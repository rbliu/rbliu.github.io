"""Fetch MPC's three NEA lists and publish monthly increments through the last closed month."""
from __future__ import annotations
import argparse
import calendar
import json
import re
import sqlite3
import subprocess
import tempfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from mpc_parse import FILES, parse_all

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "nea"
SOURCE = "https://www.minorplanetcenter.net/iau/lists/"
RULES = HERE / "rules.json"
CST = timezone(timedelta(hours=8))
OTHER = ("国际合作", "待核实")


def last_closed(day):
    return day.replace(day=1) - timedelta(days=1)


def fetch(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        url = SOURCE + name
        print("MPC", url, flush=True)
        tmp = directory / (name + ".part")
        subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                        "--proto", "=https", "--compressed", "--connect-timeout", "25",
                        "--max-time", "210", "--retry", "3", "--retry-delay", "15",
                        "--output", str(tmp), url], check=True)
        tmp.replace(directory / name)


def load_sources(directory, cutoff, today):
    releases = {}
    for name in FILES:
        text = (directory / name).read_text(encoding="utf8")
        m = re.search(r"last updated on (\d{4}-\d\d-\d\d)(?:\.\d+)?", text)
        if not m:
            raise ValueError("Missing MPC update stamp: " + name)
        stamp = date.fromisoformat(m[1])
        if stamp < cutoff or stamp > today:
            raise ValueError(f"Invalid MPC release {stamp} for cutoff {cutoff}")
        releases[name] = m[1]
    if len(set(releases.values())) > 1:
        raise ValueError("Inconsistent MPC publication dates, retry all lists together")
    rows = parse_all(directory)
    if any(r["date"] > today.isoformat() for r in rows):
        raise ValueError("Future discovery date")
    if min(r["date"] for r in rows) != "1898-08-13":
        raise ValueError("Check initial historical coverage")
    return releases, rows


def attribute(row, rules):
    st, label = row["st"], row["pr"]
    override = rules["objects"].get(row["id"])
    if override and override["st"] == st:
        return override["region"], "object"
    if label in rules["projects"]:
        return rules["projects"][label], "project"
    station = rules["stations"].get(st)
    if station and label in station["labels"] and station["region"] != "待核实" and station.get("via") != "site":
        return station["region"], "station"
    # Location is the fallback only after all project and object matches.
    if st in rules["site_regions"]:
        return rules["site_regions"][st], "site"
    return "待核实", "unmapped"


def summarize(rows, rules, cutoff, releases):
    by_month, families, pending = Counter(), Counter(), Counter()
    labels = {}
    last = cutoff.isoformat()
    for row in rows:
        region, via = attribute(row, rules)
        row.update(region=region, via=via)
        if row["date"] > last:
            continue
        if region == "待核实":
            pending[(row["st"], row["pr"])] += 1
        key = region + ":" + row["st"]
        labels.setdefault(key, Counter())[row["pr"]] += 1
        by_month[(row["date"][:7], region, row["st"], row["type"])] += 1
        families[row["type"]] += 1
    if not by_month or set(families) != set(FILES.values()):
        raise ValueError("Missing data in one or more families")
    if max(k[0] for k in by_month) != last[:7]:
        raise ValueError("No discoveries in final month. Check for stale source data.")
    months = {}
    for (month, region, st, family), n in sorted(by_month.items()):
        entry = months.setdefault(month, {}).setdefault(region, {}).setdefault(st, [0, 0, 0])
        entry[list(FILES.values()).index(family)] += n
    return {"schema": 1, "rules": rules["version"], "cutoff": last,
            "sources": releases, "total": sum(families.values()), "families": dict(families),
            "first": min(months), "months": months,
            "stations": {k: " / ".join(p for p, _ in c.most_common(3))
                         for k, c in sorted(labels.items())},
            "pending": [[*k, v] for k, v in sorted(pending.items())]}


def rank(data, month, ytd=False):
    counts = Counter()
    for ym, groups in data["months"].items():
        if ym <= month and (not ytd or ym[:4] == month[:4]):
            for group, stations in groups.items():
                counts[group] += sum(sum(v) for v in stations.values())
    return sorted(counts.items(), key=lambda p: (-p[1], p[0]))


def store_snapshot(dbfile, rows, data):
    dbfile.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(dbfile)
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS discovery(
                id TEXT PRIMARY KEY, date TEXT, st TEXT, pr TEXT, type TEXT,
                line INTEGER, region TEXT, via TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS date_region ON discovery(date,region)")
            db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT)")
            db.execute("DELETE FROM discovery")
            db.executemany("INSERT INTO discovery VALUES (:id,:date,:st,:pr,:type,:line,:region,:via)", rows)
            db.executemany("INSERT OR REPLACE INTO metadata VALUES (?,?)",
                           [(k, json.dumps(v, ensure_ascii=False)) for k, v in data.items()
                            if k not in ("stations", "months")])
            check = dict(db.execute("SELECT region, count(*) FROM discovery WHERE date<=? GROUP BY region",
                                    (data["cutoff"],)))
            if check != dict(rank(data, data["cutoff"][:7])):
                raise ValueError("Database and published counts differ")
    finally:
        db.close()


def publish(args, today):
    cutoff = last_closed(today)
    if args.through:
        y, m = map(int, args.through.split("-"))
        requested = date(y, m, calendar.monthrange(y, m)[1])
        if requested > cutoff:
            raise ValueError("Only closed months may be published")
        cutoff = requested
    if not args.offline:
        fetch(args.source)
    releases, rows = load_sources(args.source, cutoff, today)
    rules = json.loads(RULES.read_text(encoding="utf8"))
    data = summarize(rows, rules, cutoff, releases)
    current = rank(data, cutoff.isoformat()[:7])
    if sum(n for _, n in current) != data["total"]:
        raise ValueError("Totals do not reconcile")
    if args.output.exists():
        prior = json.loads(args.output.read_text(encoding="utf8"))
        if prior["cutoff"] > data["cutoff"] or data["total"] < prior["total"] * 0.995:
            raise ValueError("Month rollback or material drop, inspect before publication")
        if min(data["sources"].values()) < max(prior["sources"].values()):
            raise ValueError("Older catalog cannot replace newer one")
    if args.db:
        store_snapshot(args.db, rows, data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".tmp")
    # Keep the per-month dictionaries on separate lines for useful Git diffs.
    head = {k:v for k,v in data.items() if k != "months"}
    encode = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    body = ",\n".join(encode(k) + ":" + encode(v) for k, v in data["months"].items())
    tmp.write_text(encode(head)[:-1] + ',"months":{\n' + body + "\n}}\n", encoding="utf8", newline="\n")
    if json.loads(tmp.read_text(encoding="utf8")) != data:
        raise ValueError("JSON round-trip failed")
    tmp.replace(args.output)
    print(cutoff, data["total"], data["families"], current)
    if data["pending"]:
        print("::warning::Review new or unassigned station/project labels listed in data.json under pending")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Snapshot directory for download or offline replay")
    parser.add_argument("--offline", action="store_true", help="Never download, read --source")
    parser.add_argument("--through", help="Optional YYYY-MM for a historical replay")
    parser.add_argument("--db", type=Path, help="Local SQLite output, includes partial current month")
    parser.add_argument("--output", type=Path, default=SITE / "data.json")
    args = parser.parse_args()
    if args.offline and not args.source:
        parser.error("--offline requires --source")
    with tempfile.TemporaryDirectory() as temp:
        args.source = args.source or Path(temp)
        publish(args, datetime.now(CST).date())


if __name__ == "__main__":
    main()
