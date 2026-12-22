"""Monthly publication refresh. Only writes the validated Jekyll data file."""
import argparse
import json
import os
from pathlib import Path

from arxiv_source import arxiv
from check_papers import CATALOG, norm, validate
from merge import aid, doi, merge
from profiles import scholar, ads
from sources import by_doi, by_orcid, by_title, datacite, get, orcid, work_title

ROOT = Path(__file__).resolve().parents[1]


def collect(before, report):
    def attempt(name, fn):
        try:
            rows = list(fn())
            report(f"{name} returned {len(rows)} records")
            return rows
        except Exception as exc:
            detail = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            report(f"{name} unavailable ({detail})")
            return []

    old = [p for group in before for p in group["items"]]
    existing = {doi(p) for p in old if doi(p)}
    titles = {norm(p["title"]) for p in old}
    drafts = before[1]["items"]
    profiles = []
    for name, fn in [("ORCID", orcid), ("Google Scholar", scholar), ("ADS", ads)]:
        for p in attempt(name, lambda: fn(get)):
            profiles.append(dict(p, source=name))
    direct = attempt("Crossref ORCID", lambda: by_orcid(get))
    works = {doi(w): w for w in direct if doi(w)}
    deposits = attempt("DataCite arXiv", lambda: datacite(get))
    preprints = {aid(p): p for p in deposits}
    try:
        submitted, warnings = arxiv(get, [p["arxiv"] for p in drafts])
        report(f"arXiv returned {len(submitted)} records")
        for warning in warnings:
            report(warning)
        for p in submitted:
            key = aid(p)
            if not p.get("doi"):
                p["doi"] = preprints.get(key, {}).get("doi", "")
            preprints[key] = p
    except Exception as exc:
        report("arXiv unavailable (" + type(exc).__name__ + ")")

    if not (direct or profiles or preprints):
        raise RuntimeError("No source returned any records")
    if not preprints:
        report("Warning: no arXiv author metadata, preprint discovery is incomplete")
    # Only follow journal DOIs from authority records and explicit preprint links.
    for p in profiles + list(preprints.values()):
        d = doi(p)
        if d and d not in existing and d not in works:
            for w in attempt("Crossref " + d, lambda: [by_doi(get, d)]):
                works[d] = w

    # Also find papers with no DOI linked in arXiv (including all existing drafts).
    old_ids = {aid(p) for p in old if aid(p)}
    titles.update(norm(p["title"]) for a, p in preprints.items() if a in old_ids)
    pending = {norm(p["title"]): p["title"] for p in drafts}
    for p in list(preprints.values()) + profiles:
        title = norm(p["title"])
        if title and title not in titles and doi(p) not in existing and aid(p) not in old_ids:
            pending[title] = p["title"]
    queries = 0
    for title, query in pending.items():
        if title in {norm(work_title(w)) for w in works.values()}:
            continue
        if queries >= 35:
            report("Review remaining leads: Crossref title search budget reached")
            break
        queries += 1
        try:
            for record in by_title(get, query):
                if norm(work_title(record)) == title and doi(record):
                    works.setdefault(doi(record), record)
        except Exception as exc:
            report("Crossref title lookup unavailable (" + type(exc).__name__ + ")")
    report(f"Crossref title searches: {queries}")
    if not works:
        raise RuntimeError("No Crossref records, cannot verify journal publications")
    # Preserve correct ordering among backfilled articles from the same year.
    years = {str((w.get("published-online") or w.get("published") or {}).get("date-parts", [[""]])[0][0])
             for d, w in works.items() if d not in existing}
    for p in before[0]["items"]:
        d = doi(p)
        if p["year"] in years and d and d not in works and not p.get("date"):
            for w in attempt("Crossref " + d, lambda: [by_doi(get, d)]):
                works[d] = w
    result = merge(before, works, preprints, profiles, report)
    found = [p for group in result for p in group["items"]]
    for p in profiles:
        if norm(p["title"]) not in titles and not any((doi(p) and doi(p) == doi(x)) or (aid(p) and aid(p) == aid(x))
                   or norm(p["title"]) == norm(x["title"]) for x in found):
            report("Unmatched " + p["source"] + " lead: " + p["title"][:160])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Save validated changes")
    args = parser.parse_args()
    path = ROOT / CATALOG
    before = json.loads(path.read_text(encoding="utf-8"))
    validate(before, before)
    log = []

    def report(message):
        line = " ".join(str(message).split()).replace(chr(96), "'")
        print("  - " + line, flush=True)
        log.append(line)

    try:
        result = collect(before, report)
        count, added, promoted = validate(before, result)
        report(f"{count} records, {added} new, {promoted} promoted")
        if result != before and args.write:
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            tmp.replace(path)
            report("Saved validated changes")
        elif result == before:
            report("Catalog unchanged")
        else:
            report("Dry run only")
    except Exception as exc:
        report("Refresh stopped: " + str(exc))
        raise
    finally:
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
                out.write("### Publication refresh\n\n" + "\n".join("    " + s for s in log) + "\n")


if __name__ == "__main__":
    main()
