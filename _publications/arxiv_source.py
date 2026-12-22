"""Read arXiv's public Atom API. https://info.arxiv.org/help/api/tou.html"""
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
import re
import time
from xml.etree import ElementTree as ET

NAMES = ("Binyang Liu", "Bin-Yang Liu")
API = 'https://export.arxiv.org/api/query?search_query=au:%22{}%22%20AND%20cat:astro-ph.*&max_results=100'
ATOM = '{http://www.w3.org/2005/Atom}'
AX = '{http://arxiv.org/schemas/atom}'


def _id(value):
    match = re.fullmatch(r'(\d{4}\.\d{4,5})(?:v\d+)?', value.rsplit('/', 1)[-1])
    if not match:
        raise ValueError("Invalid arXiv identifier")
    return match[1]


def _match(name):
    return re.sub(r'[-\s‐‑]', '', name.casefold()) == 'binyangliu'


def _record(key, title, authors, submitted, doi, affiliations):
    if not any(map(_match, authors)):
        return None
    if not title.strip():
        raise ValueError("Missing title")
    item = dict(arxiv=_id(key), title=' '.join(title.split()), authors=authors,
                date=date.fromisoformat(submitted[:10].replace('/', '-')).isoformat(),
                affiliations=affiliations)
    doi = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', doi.strip(), flags=re.I)
    if re.fullmatch(r'10\.\d{4,9}/\S+', doi) and not doi.lower().startswith('10.48550/'):
        item['doi'] = doi
    return item


def _atom(entry):
    names, affiliations = [], []
    for author in entry.findall(ATOM+'author'):
        name = ' '.join(author.findtext(ATOM+'name', '').split())
        names.append(name)
        if _match(name):
            affiliations.extend(x.text.strip() for x in author.findall(AX+'affiliation') if x.text)
    return _record(entry.findtext(ATOM+'id', ''), entry.findtext(ATOM+'title', ''), names,
                   entry.findtext(ATOM+'published', ''), entry.findtext(AX+'doi', ''), affiliations)


class _Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = defaultdict(list)

    def handle_starttag(self, tag, attrs):
        if tag == 'meta':
            data = dict(attrs)
            self.values[data.get('name')].append(data.get('content', ''))


def _abstract(body):
    meta = _Metadata()
    meta.feed(body.decode('utf-8'))
    values = meta.values
    authors = []
    for name in values['citation_author']:
        family, _, given = name.partition(',')
        authors.append(' '.join((given + ' ' + family).split()))
    return _record(values['citation_arxiv_id'][0], values['citation_title'][0], authors,
                   values['citation_date'][0], next(iter(values['citation_doi']), ''), [])


def arxiv(get, ids):
    """Collect both author spellings, then check missing tracked papers by ID."""
    records, warnings = {}, []
    last = None

    def fetch(url):
        nonlocal last
        if last is not None:
            time.sleep(max(0, 3.1 - (time.monotonic() - last)))
        last = time.monotonic()
        return get(url)

    for name in NAMES:
        try:
            root = ET.fromstring(fetch(API.format(name.replace(' ', '%20'))))
            entries = root.findall(ATOM+'entry')
            if not entries or root.tag != ATOM+'feed':
                raise ValueError("No Atom entries")
            if len(entries) >= 100:
                warnings.append(f'arXiv {name}: first 100 results only')
            for entry in entries:
                try:
                    if entry.findtext(ATOM+'title','').strip().lower() == 'error':
                        raise ValueError('API error response')
                    item = _atom(entry)
                    if item:
                        records[item['arxiv']] = item
                except ValueError as exc:
                    warnings.append(f'arXiv {name}: {exc}')
        except Exception as exc:
            warnings.append(f'arXiv author search {name}: {exc}')

    for raw in ids:
        try:
            key = _id(raw)
            if key in records:
                continue
            item = _abstract(fetch('https://arxiv.org/abs/' + key))
            if not item or item['arxiv'] != key:
                raise ValueError('Unmatched author or identifier')
            records[key] = item
        except Exception as exc:
            warnings.append(f'arXiv {raw}: {exc}')
    return list(records.values()), warnings
