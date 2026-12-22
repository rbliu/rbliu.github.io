"""Public metadata lookups. No HTML, executable data or raw responses are published."""
from datetime import date
from html import unescape
import json
import re
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

from profiles import ORCID
from check_papers import norm

CROSSREF = "https://api.crossref.org/works"
LAST = {}


def get(url, headers=None):
    host = urlsplit(url).hostname
    request = Request(url, headers={"User-Agent": "rbliu-publications/1.0 (+https://rbliu.github.io/)",
                                    **(headers or {})})
    for attempt in range(2):
        if host == "api.crossref.org":
            time.sleep(max(0, LAST.get(host, 0) + 1.1 - time.monotonic()))
        LAST[host] = time.monotonic()
        try:
            with urlopen(request, timeout=35) as response:
                result = response.read(16_000_001)
                if len(result) > 16_000_000:
                    raise ValueError("Response too large")
                return result
        except HTTPError as exc:
            if attempt or exc.code not in (502, 503, 504) or "arxiv.org" in host:
                raise
            time.sleep(4)


def plain(value):
    return " ".join(unescape(re.sub(r"</?[a-zA-Z][^>]*>", "", value)).split())


def journal_doi(value):
    value = re.sub(r"^(?:https?://(?:dx\.)?doi.org/|doi:\s*)", "", value.strip().lower())
    if re.fullmatch(r"10\.\d{4,9}/[-._;()/:a-z0-9+]+", value) and not value.startswith("10.48550/"):
        return value
    return ""


def orcid(get):
    url = f"https://pub.orcid.org/v3.0/{ORCID}/works"
    groups = json.loads(get(url, headers={"Accept": "application/json"}))["group"]
    for group in groups:
        summary = group["work-summary"][0]
        title = summary["title"]["title"]["value"]
        for entry in group["external-ids"]["external-id"]:
            value = entry.get("external-id-value") or ""
            if entry.get("external-id-type") == "doi" and entry.get("external-id-relationship") == "self":
                if value.lower().startswith("10.48550/arxiv."):
                    yield {"title": title, "arxiv": value[15:]}
                elif journal_doi(value):
                    yield {"title": title, "doi": journal_doi(value)}


def datacite(get):
    """arXiv's own metadata deposits provide an independent path to the Atom feed."""
    params = {"client-id": "arxiv.content",
              "query": 'creators.name:"Liu, Binyang" OR creators.name:"Liu, Bin-Yang"',
              "page[size]": 100, "fields[dois]": "titles,creators,dates,relatedIdentifiers"}
    for page in range(1, 11):
        if page > 1:
            params["page[number]"] = page
        data = json.loads(get("https://api.datacite.org/dois?" + urlencode(params)))
        for work in data["data"]:
            match = re.fullmatch(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", work["id"], re.I)
            if not match:
                continue
            attrs = work["attributes"]
            people = attrs["creators"]
            authors = [f"{p.get('givenName', '')} {p.get('familyName', '')}".strip() or p["name"]
                       for p in people]
            if not any(norm(name) == "binyangliu" for name in authors):
                continue
            submitted = [d["date"][:10] for d in attrs["dates"] if d["dateType"] == "Submitted"]
            if not submitted:
                continue
            doi = next((journal_doi(r["relatedIdentifier"]) for r in attrs.get("relatedIdentifiers", [])
                        if r["relationType"] == "IsVersionOf" and r["relatedIdentifierType"] == "DOI"), "")
            yield dict(arxiv=match[1], authors=authors, title=plain(attrs["titles"][0]["title"]),
                       date=min(submitted), doi=doi)
        if page * 100 >= data["meta"]["total"]:
            return


def crossref_list(get, params):
    params = {**params, "select": "DOI,title,author,type,published,published-online,container-title,"
              "short-container-title,volume,page,article-number"}
    return json.loads(get(CROSSREF + "?" + urlencode(params)))["message"]["items"]


def by_orcid(get):
    return crossref_list(get, {"filter": "orcid:" + ORCID, "rows": 200})


def by_title(get, title):
    return crossref_list(get, {"query.title": title[:260], "filter": "type:journal-article", "rows": 4})


def by_doi(get, doi):
    item = json.loads(get(CROSSREF + "/" + quote(doi, safe="/")))["message"]
    if journal_doi(item["DOI"]) != doi:
        raise ValueError("Different DOI in Crossref response")
    return item


def published(work):
    for field in ["published-online", "published", "published-print"]:
        parts = work.get(field, {}).get("date-parts", [[]])[0]
        if parts:
            return date(*(parts + [1, 1])[:3]).isoformat()
    return ""


def names(work):
    return [f"{p.get('given', '')} {p.get('family', '')}".strip() or p.get("name", "")
            for p in work.get("author", [])]


def work_title(work):
    return plain((work.get("title") or [""])[0])
