"""Verify the Jekyll bibliography before a commit and after Pages deployment."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import time
import unicodedata
from urllib.request import Request, urlopen

CATALOG = "_data/papers.json"
KEYS = ["astronomy", "preprints", "other", "modeling"]


def ensure(ok, msg):
    if not ok:
        raise ValueError(msg)


def norm(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if c.isalnum())


def link(item):
    if item.get("doi"):
        return "https://doi.org/" + item["doi"]
    if item.get("url"):
        return item["url"]
    return "https://arxiv.org/abs/" + item["arxiv"]


def inspect(data):
    ensure([g["key"] for g in data] == KEYS, "Unexpected section or order")
    result = {}
    for group in data:
        key = group["key"]
        prior = 9999
        for p in group["items"]:
            title = p["title"]
            for field in ("title", "authors", "venue", "year"):
                ensure(isinstance(p[field], str) and p[field].strip(), f"Empty {field} for {title}")
            ensure(re.fullmatch(r"[12]\d{3}", p["year"]) and int(p["year"]) <= prior,
                   f"Check date/order for {title}")
            prior = int(p["year"])
            doi, arxiv, url = (p.get(name, "") for name in ("doi", "arxiv", "url"))
            ensure(doi or arxiv or url, f"Missing reference for {title}")
            ids = [("title", norm(title))]
            if doi:
                ensure(re.fullmatch(r'10\.\d{4,9}/[^\s"<>]+', doi)
                       and not doi.lower().startswith("10.48550/arxiv."), f"Invalid journal DOI {doi}")
                ids.append(("doi", doi.lower()))
            if arxiv:
                ensure(re.fullmatch(r"(?:\d{4}\.\d{4,5}|[a-zA-Z.-]+/\d{7})(?:v[1-9]\d*)?", arxiv),
                       f"Bad arXiv ID {arxiv}")
                ids.append(("arxiv", re.sub(r"v\d+$", "", arxiv).lower()))
            if url:
                ensure(re.fullmatch(r"https://gcn\.nasa\.gov/circulars/\d+", url), f"Check GCN URL {url}")
                ids.append(("url", url))
            if key == "preprints":
                ensure(arxiv and not doi and not url, f"Check preprint status for {title}")
            if key == "astronomy":
                ensure(doi and not re.search("preprint|submitted", p["venue"], re.I),
                       f"Check publication status for {title}")
            for token in ids:
                ensure(token not in result, f"Duplicate {token[0]} for {title}")
                result[token] = key, p
    return result


def validate(before, after):
    old, current = inspect(before), inspect(after)
    promoted = 0
    for token, (key, paper) in old.items():
        if token[0] == "title":
            continue
        ensure(token in current, f"Missing prior identifier {token}")
        next_key, replacement = current[token]
        ensure(next_key == key or (key, next_key) == ("preprints", "astronomy"),
               f"Unexpected group change for {token}")
        if key != next_key:
            promoted += 1
        if "corresponding author" in paper["authors"].lower():
            ensure("corresponding author" in replacement["authors"].lower(),
                   f"Lost corresponding author annotation for {token}")
        if token[0] == "doi" and paper.get("arxiv"):
            ensure(re.sub(r"v\d+$", "", paper["arxiv"]) == re.sub(r"v\d+$", "", replacement.get("arxiv", "")),
                   f"Changed DOI/arXiv association for {token}")
    total = lambda data: sum(len(g["items"]) for g in data)
    ensure(total(after) >= total(before), "Catalog shrank")
    return total(after), total(after) - total(before), promoted


class Entries(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.references = []
        self.in_references = False
        self.reference = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "a" and "paper-title" in classes:
            self.links.append(attrs.get("href"))
            self.references.append([])
        elif tag == "div" and "references" in classes:
            self.in_references = True
        elif tag == "a" and self.in_references:
            self.reference = attrs.get("href"), []

    def handle_endtag(self, tag):
        if tag == "div":
            self.in_references = False
        elif tag == "a" and self.reference is not None:
            href, label = self.reference
            self.references[-1].append((href, "".join(label).strip()))
            self.reference = None

    def handle_data(self, data):
        self.text.append(data)
        if self.reference is not None:
            self.reference[1].append(data)

    def verify(self, expected, target):
        ensure(self.links == [link(p) for p in expected], f"Check publication links and order on {target}")
        text = norm(" ".join(self.text))
        for p, refs in zip(expected, self.references):
            for field in ("title", "authors", "venue", "year"):
                ensure(norm(p[field]) in text, f"Missing {field} on {target} for {p['title']}")
            wanted = []
            if p.get("doi"):
                wanted.append((link(p), "DOI " + p["doi"]))
            if p.get("arxiv"):
                label = "arXiv preprint" if p.get("doi") else "arXiv:" + p["arxiv"]
                wanted.append(("https://arxiv.org/abs/" + p["arxiv"], label))
            if p.get("url"):
                wanted.append((p["url"], "NASA GCN"))
            ensure(refs == wanted, f"Check reference labels and destinations on {target} for {p['title']}")


def verify_live(data):
    papers = [p for g in data for p in g["items"]]
    for suffix in ("/", "/publications/", "/cv/"):
        target = "https://rbliu.github.io" + suffix
        expected = data[0]["items"][:3] if suffix == "/" else papers
        parsed = Entries()
        req = Request(target + "?verify=" + str(int(time.time())), headers={"User-Agent": "rbliu-site-check/1"})
        with urlopen(req, timeout=30) as response:
            parsed.feed(response.read().decode("utf-8"))
        parsed.verify(expected, target)
        print(f"{target} matched {len(expected)} entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    baseline = json.loads(subprocess.check_output(["git", "show", "HEAD:" + CATALOG], cwd=args.repo))
    data = json.loads((args.repo/CATALOG).read_text(encoding="utf-8"))
    count, added, promotions = validate(baseline, data)
    print(f"{count} records, {added} added, {promotions} promoted since HEAD")
    if args.live:
        verify_live(data)
