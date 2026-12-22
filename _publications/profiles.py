"""Optional sources of publication leads. Neither source certifies authorship."""

import json
import os
import re
from html.parser import HTMLParser
from urllib.parse import urlencode


SCHOLAR_URL = (
    "https://scholar.google.com/citations?user=WcBNVcEAAAAJ"
    "&hl=en&sortby=pubdate&pagesize=100&oe=UTF-8"
)
ADS_URL = "https://api.adsabs.harvard.edu/v1/search/query"
ORCID = "0000-0002-0561-7937"


class _ScholarProfile(HTMLParser):
    def __init__(self):
        super().__init__()
        self.name = ""
        self.rows = []
        self.row = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        classes = (props.get("class") or "").split()
        if props.get("id") == "gsc_prf_in":
            self.field = ("name", tag)
        elif tag == "tr" and "gsc_a_tr" in classes:
            self.row = {}
        elif self.row is not None:
            if tag == "a" and "gsc_a_at" in classes:
                self.field = ("title", tag)
            elif tag == "td" and "gsc_a_y" in classes:
                self.field = ("year", tag)

    def handle_data(self, data):
        if self.field:
            key, _ = self.field
            if key == "name":
                self.name += data
            elif self.row is not None:
                self.row[key] = self.row.get(key, "") + data

    def handle_endtag(self, tag):
        if self.field and self.field[1] == tag:
            self.field = None
        if tag == "tr" and self.row is not None:
            title = " ".join(self.row.get("title", "").split())
            year = self.row.get("year", "").strip()
            if title:
                lead = {"title": title}
                if re.fullmatch(r"[0-9]{4}", year):
                    lead["year"] = year
                self.rows.append(lead)
            self.row = None


def scholar(get):
    """Read only the public profile's first page, newest first."""
    parser = _ScholarProfile()
    try:
        parser.feed(get(SCHOLAR_URL).decode("utf-8"))
        parser.close()
    except Exception as exc:
        raise RuntimeError("Google Scholar public profile unavailable") from exc
    if " ".join(parser.name.split()).casefold() != "binyang liu" or not parser.rows:
        raise RuntimeError("Google Scholar profile missing, blocked or format changed")
    return parser.rows


class _TitleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _ads_lead(doc):
    titles = doc.get("title") or []
    if not titles:
        return None
    parser = _TitleText()
    parser.feed(titles[0])
    parser.close()
    title = " ".join("".join(parser.parts).split())
    if not title:
        return None
    lead = {"title": title}
    year = str(doc.get("year", "")).strip()
    if re.fullmatch(r"[0-9]{4}", year):
        lead["year"] = year
    for doi in doc.get("doi") or []:
        if doi.lower().startswith("10.") and not doi.lower().startswith("10.48550/arxiv."):
            lead["doi"] = doi.strip()
            break
    for identifier in doc.get("identifier") or []:
        match = re.fullmatch(r"arxiv:(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v\d+)?", identifier, re.I)
        if match:
            lead["arxiv"] = match[1]
            break
    return lead


def ads(get):
    """Use only the documented ADS API and the author's persistent identifier."""
    token = os.environ.get("ADS_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("NASA ADS skipped: ADS_API_TOKEN is not configured")
    query = urlencode({
        "q": f'orcid:"{ORCID}"',
        "fl": "title,doi,identifier,year",
        "sort": "date desc",
        "rows": 100,
    })
    try:
        data = get(f"{ADS_URL}?{query}", headers={"Authorization": f"Bearer {token}"})
        docs = json.loads(data)["response"]["docs"]
        if not isinstance(docs, list):
            raise ValueError
        leads = [lead for doc in docs if (lead := _ads_lead(doc))]
    except Exception:
        # Transport errors may contain request headers.
        raise RuntimeError("NASA ADS request failed or response was invalid") from None
    if not leads:
        raise RuntimeError("NASA ADS returned no titles for the configured ORCID")
    return leads
