from copy import deepcopy
import unittest

from check_papers import KEYS
from merge import merge
from profiles import ORCID
from sources import datacite, orcid
import json


def work():
    return {"author": [{"given": "Binyang", "family": "Liu", "ORCID": "https://orcid.org/" + ORCID},
                       {"given": "Other", "family": "Person"}],
            "title": ["An example in <i>astronomy</i>"], "type": "journal-article", "DOI": "10.9999/Test",
            "published-online": {"date-parts": [[2025, 7, 14]]}, "volume": "5", "page": "82",
            "short-container-title": ["A&amp;A"]}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.catalog = [{"key": key, "items": []} for key in KEYS]
        self.paper = {"authors": ["Binyang Liu", "Other Person"], "date": "2025-01-31",
                      "title": "An example in astronomy", "arxiv": "2501.12345"}
        self.ids = {"2501.12345": self.paper}
        self.works = {"10.9999/test": work()}
        self.msg = []

    def run_merge(self, data, works, ids, profiles=None):
        return merge(data, works, ids, profiles or [], self.msg.append)

    def test_new_journal_idempotent(self):
        updated = self.run_merge(self.catalog, self.works, self.ids)
        p = updated[0]["items"][0]
        self.assertEqual((p["arxiv"], p["venue"]), ("2501.12345", "A&A 5, 82"))
        self.assertFalse(updated[1]["items"])
        self.assertEqual(self.run_merge(updated, self.works, self.ids), updated)

    def test_different_orcid_rejected(self):
        self.works["10.9999/test"]["author"][0]["ORCID"] = "0000-0000-0000-0000"
        self.assertEqual(self.run_merge(self.catalog, self.works, {}), self.catalog)

    def test_name_alone_rejected(self):
        del self.works["10.9999/test"]["author"][0]["ORCID"]
        self.assertEqual(self.run_merge(self.catalog, self.works, self.ids), self.catalog)

    def test_new_preprint_with_scholar(self):
        updated = self.run_merge(self.catalog, {}, self.ids, [{"title": self.paper["title"], "source": "Google Scholar"}])
        self.assertEqual(updated[1]["items"][0]["arxiv"], "2501.12345")

    def test_promote_after_title_change(self):
        previous = self.run_merge(self.catalog, {}, self.ids, [{"title": self.paper["title"]}])
        previous[1]["items"][0]["arxiv"] += "v2"
        self.paper["doi"] = "10.9999/test"
        self.works["10.9999/test"]["title"] = ["An entirely different title"]
        updated = self.run_merge(previous, self.works, self.ids)
        self.assertEqual(updated[0]["items"][0]["arxiv"], "2501.12345v2")
        self.assertFalse(updated[1]["items"])

    def test_no_downgrade_or_overwrite(self):
        previous = self.run_merge(self.catalog, self.works, self.ids)
        previous[0]["items"][0]["authors"] = "Binyang Liu (corresponding author)"
        self.assertEqual(previous, self.run_merge(previous, {}, self.ids))

    def test_order_backfill(self):
        newer = deepcopy(self.works["10.9999/test"])
        newer.update({"DOI": "10.9999/newer", "title": ["Another sample"],
                      "published-online": {"date-parts": [[2025, 9, 3]]}})
        self.works["10.9999/newer"] = newer
        updated = self.run_merge(self.catalog, self.works, {})
        self.assertEqual([p["doi"] for p in updated[0]["items"]], ["10.9999/newer", "10.9999/test"])

    def test_orcid_arxiv_identifier(self):
        doc = {"group": [{"external-ids": {"external-id": [{"external-id-type": "doi",
                "external-id-relationship": "self", "external-id-value": "10.48550/ARXIV.2501.12345"}]},
                "work-summary": [{"title": {"title": {"value": "Example"}}}]}]}
        self.assertEqual(list(orcid(lambda *a, **kw: json.dumps(doc)))[0]["arxiv"], "2501.12345")

    def test_datacite_link(self):
        doc = {"meta": {"total": 1}, "data": [{"id": "10.48550/arxiv.2501.12345", "attributes": {
            "creators": [{"givenName": "Bin-Yang", "familyName": "Liu"}],
            "dates": [{"date": "2025-01-31", "dateType": "Submitted"}],
            "titles": [{"title": "Example"}],
            "relatedIdentifiers": [{"relatedIdentifier": "10.9999/TEST", "relatedIdentifierType": "DOI",
                                    "relationType": "IsVersionOf"}]}}]}
        self.assertEqual(list(datacite(lambda url: json.dumps(doc)))[0]["doi"], "10.9999/test")
