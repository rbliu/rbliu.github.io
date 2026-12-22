"""Identity checks and conservative merges for the personal bibliography."""
from copy import deepcopy
from datetime import date
from difflib import SequenceMatcher
import re

from check_papers import norm, validate
from profiles import ORCID
from sources import journal_doi, plain, names, published, work_title


def aid(p):
    return re.sub(r"v\d+$", "", p.get("arxiv", ""))


def doi(p):
    return journal_doi(p.get("DOI") or p.get("doi") or "")


def collaborators(authors):
    return {norm(a) for a in authors if len(a.split()) >= 2 and len(a.split()[0]) > 1
            and norm(a) != "binyangliu"}


def author_line(authors):
    first = authors[0].strip()
    if norm(first) == "binyangliu":
        first = "Binyang Liu"
    if not first:
        raise ValueError("No first author")
    if len(authors) <= 3:
        return ", ".join([first] + authors[1:])
    return first + " et al."


def preprint(p):
    return dict(year=p["date"][:4], date=p["date"], authors=author_line(p["authors"]),
                title=plain(p["title"]), venue="Preprint", arxiv=aid(p))


def article(work):
    journal = work.get("short-container-title") or work.get("container-title")
    when = published(work)
    if not journal or not when or not doi(work) or not work_title(work):
        raise ValueError("Incomplete journal metadata")
    venue = plain(journal[0])
    volume = work.get("volume")
    page = work.get("page") or work.get("article-number")
    if volume:
        venue += " " + str(volume)
    if page:
        venue += ", " + str(page)
    return dict(year=when[:4], date=when, title=work_title(work), venue=venue,
                authors=author_line(names(work)), doi=doi(work))


def similar(a, b):
    a, b = norm(a), norm(b)
    return a == b or (min(len(a), len(b)) >= 22 and SequenceMatcher(None, a, b).ratio() >= .89)


def identity(work, trusted_dois):
    """An unrelated researcher also publishes under the same full name."""
    for person, name in zip(work.get("author", []), names(work)):
        orcid = person.get("ORCID", "").rstrip("/").split("/")[-1]
        if orcid == ORCID:
            return True
        if norm(name) == "binyangliu" and not orcid:
            if doi(work) in trusted_dois or any("purplemountainobservatory" in norm(a.get("name", ""))
                                                for a in person.get("affiliation", [])):
                return True
    return False


def merge(data, works, arxiv, profiles, report):
    """Only mutate the copy, so a failed validation never truncates the input file."""
    result = deepcopy(data)
    journals, drafts = (g["items"] for g in result[:2])
    original = [p for g in result for p in g["items"]]
    known_ids = {aid(p) for p in original if aid(p)}
    known_dois = {doi(p) for p in original if doi(p)}
    official = {doi(p) for p in profiles if p.get("source") in ("ORCID", "ADS") and doi(p)}
    profile_titles = {norm(p["title"]) for p in profiles}
    linked = {aid(p): doi(p) for p in profiles if aid(p) and doi(p)}
    dates = {d: published(w) for d, w in works.items()}
    peers = set()
    for p in arxiv.values():
        if aid(p) in known_ids:
            peers |= collaborators(p["authors"])
    for d, w in works.items():
        if d in known_dois:
            peers |= collaborators(names(w))

    # Article IDs can come from an explicit arXiv/ADS relation or an exact title.
    # A similar title alone is insufficient to merge distinct papers in a series.
    accepted = {}
    for a, paper in arxiv.items():
        title = norm(paper["title"])
        if not title or not re.fullmatch(r"\d{4}\.\d{4,5}", a):
            continue
        if not any(norm(x) == "binyangliu" for x in paper["authors"]):
            continue
        if a in known_ids or title in profile_titles or any(
            "purplemountainobservatory" in norm(x) for x in paper.get("affiliations", [])
        ) or len(peers & collaborators(paper["authors"])) >= 2 or any(
            identity(w, official) and (doi(w) == doi(paper) or norm(work_title(w)) == title)
            for w in works.values()
        ):
            accepted[a] = paper
        else:
            report("Review authorship for arXiv " + a)
        if doi(paper):
            linked[a] = doi(paper)
    for p in drafts:
        accepted.setdefault(aid(p), p)

    for d, w in works.items():
        if not d or d in known_dois or w.get("type") != "journal-article":
            continue
        title = work_title(w)
        hits = {a for a, p in accepted.items() if linked.get(a) == d or norm(title) == norm(p["title"])}
        hits.update(aid(p) for p in drafts if norm(p["title"]) == norm(title))
        if len(hits) > 1 or any(linked.get(a, d) != d for a in hits):
            report("Review conflicting preprint links for " + d)
            continue
        a = next(iter(hits), "")
        if not identity(w, official):
            full_name = any(norm(n) == "binyangliu" for n in names(w))
            conflict = any(p.get("ORCID") and norm(n) == "binyangliu"
                           for p, n in zip(w.get("author", []), names(w)))
            if not (a and full_name and not conflict and
                    (a in known_ids or linked.get(a) == d or norm(title) in profile_titles or
                     len(peers & collaborators(names(w))) >= 2)):
                report("Review author identity for " + d)
                continue
        existing = next((p for p in drafts if a and aid(p) == a), None)
        if any(p is not existing and ((a and aid(p) == a) or similar(title, p["title"]))
               for p in journals + drafts):
            report("Review possible duplicate journal article " + d)
            continue
        try:
            item = article(w)
        except (ValueError, IndexError):
            report("Review incomplete journal record " + d)
            continue
        if item["date"] > date.today().isoformat():
            report("Await publication date for " + d)
            continue
        if a:
            item["arxiv"] = existing["arxiv"] if existing else a
        if existing:
            drafts.remove(existing)
            if "corresponding author" in existing["authors"].lower():
                item["authors"] = existing["authors"]
            report("Published arXiv " + a + " as " + d)
        else:
            report("Added article " + d)
        journals.append(item)

    for a, p in accepted.items():
        if a in known_ids or any(aid(x) == a for x in journals):
            continue
        matches = [x for x in journals if doi(x) == linked.get(a) or norm(x["title"]) == norm(p["title"])]
        if len(matches) == 1:
            if not aid(matches[0]) and linked.get(a, doi(matches[0])) == doi(matches[0]):
                matches[0]["arxiv"] = a
                report("Linked arXiv " + a + " to " + doi(matches[0]))
            else:
                report("Review existing journal link for arXiv " + a)
            continue
        if matches or any(similar(x["title"], p["title"]) for x in journals + drafts):
            report("Review possible duplicate arXiv " + a)
            continue
        if linked.get(a):
            report("Review journal metadata for arXiv " + a)
            continue
        drafts.append(preprint(p))
        report("Added preprint arXiv " + a)

    if result != data:
        for section, old in zip(result[:2], data[:2]):
            if section["items"] != old["items"]:
                def order(p):
                    if aid(p) and not doi(p):
                        return p["year"], aid(p)
                    return p["year"], p.get("date") or dates.get(doi(p), "")
                section["items"].sort(key=order, reverse=True)
    validate(data, result)
    return result
