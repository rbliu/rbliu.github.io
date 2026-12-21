"""Read the three MPC minor-planet lists using their discovery columns.

Python 3.9+, standard library only. No network or filesystem writes on import.
Run with a directory containing Atens.html, Apollos.html and Amors.html.
"""
from __future__ import annotations

import argparse
import csv
import html
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

FILES = {"Atens.html": "Aten", "Apollos.html": "Apollo", "Amors.html": "Amor"}
# All three files use the same fixed-width format. Do not infer discovery dates
# from designations (e.g. 4788 P-L), orbit references or orbital epochs.
DISCOVERY = re.compile(r"(\d{4} \d{2} \d{2})  ([a-zA-Z0-9]{3})  (\S.*)")
PRE = re.compile(r"<pre\b[^>]*>(.*?)</pre\s*>", re.IGNORECASE | re.DOTALL)
TITLE = re.compile(r"List Of (Aten|Apollo|Amor) Minor Planets", re.IGNORECASE)
HEADER = "Discovery date, site and discoverer(s)"


def parse_file(path: str | Path) -> list[dict]:
    """Return one row per asteroid. 'line' is 1-based in the original file."""
    path = Path(path)
    content = path.read_text(encoding="utf-8-sig")
    bodies = [m for m in PRE.finditer(content) if HEADER in m[1]]
    titles = {s.title() for s in TITLE.findall(content)}
    if len(bodies) != 1 or len(titles) != 1 or "</html>" not in content.lower():
        raise ValueError(f"{path}: incomplete or unrecognized MPC list")
    family = titles.pop()
    if family != FILES.get(path.name, family):
        raise ValueError(f"{path}: unexpected {family} data")
    body = bodies[0]
    start = content.count("\n", 0, body.start(1)) + 1
    rows = []
    header_seen = False
    seen = set()
    for number, line in enumerate(body[1].split("\n"), start):
        if not line.strip():
            continue
        location = f"{path}:{number}"
        if not header_seen:
            if not (line.startswith("Designation (and name)") and
                    "Prov. Des." in line and line.rstrip().endswith(HEADER)):
                raise ValueError(f"{location}: missing expected MPC column labels")
            header_seen = True
            continue
        designation = line[27:40].strip()
        repeat = line[169:183].strip()
        match = DISCOVERY.fullmatch(line[183:])
        if not designation or designation != repeat or not match:
            raise ValueError(f"{location}: invalid fields or shifted MPC row: {line!r}")
        if designation in seen:
            raise ValueError(f"{location}: duplicate designation {designation}")
        seen.add(designation)
        when, code, name = match.groups()
        try:
            discovered = date.fromisoformat(when.replace(" ", "-"))
        except ValueError as error:
            raise ValueError(f"{location}: invalid discovery date {when}") from error
        rows.append({
            "id": designation,
            "date": discovered.isoformat(),
            "st": code,
            "pr": html.unescape(name.strip()),
            "type": family,
            "line": number,
        })
    if not rows:
        raise ValueError(f"{path}: no MPC records")
    return rows


def parse_all(directory: str | Path) -> list[dict]:
    """Reject cross-file duplicates, e.g. from non-simultaneous releases."""
    directory = Path(directory)
    rows = [r for filename in FILES for r in parse_file(directory / filename)]
    duplicates = [key for key, n in Counter(r["id"] for r in rows).items() if n > 1]
    if duplicates:
        raise ValueError(f"Overlapping MPC lists. Re-fetch together: {duplicates[:10]}")
    return rows


def write_audit(rows: list[dict], path: str | Path) -> None:
    """Summarize source strings unchanged, including name variants and truncation."""
    dates = defaultdict(list)
    total = Counter(r["st"] for r in rows)
    for r in rows:
        dates[r["st"], r["pr"]].append(r["date"])
    keys = sorted(dates, key=lambda k: (-total[k[0]], k[0], -len(dates[k]), k[1]))
    with Path(path).open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t", lineterminator="\n")
        writer.writerow(["st", "pr", "count", "first_date", "last_date", "station_count"])
        for st, pr in keys:
            values = dates[st, pr]
            writer.writerow([st, pr, len(values), min(values), max(values), total[st]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--audit", type=Path, help="write UTF-8 station audit TSV")
    args = parser.parse_args()
    records = parse_all(args.directory)
    if args.audit:
        write_audit(records, args.audit)
    discovery_dates = [r["date"] for r in records]
    print(f"{len(records)} objects, {len({r['st'] for r in records})} stations, "
          f"{min(discovery_dates)} to {max(discovery_dates)}")
