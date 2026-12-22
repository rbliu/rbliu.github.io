"""Offline tests for arXiv discovery and tracked preprints."""
import unittest
from unittest.mock import Mock, patch

import arxiv_source as source

FEED = b"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:a="http://arxiv.org/schemas/atom">
<entry><id>https://arxiv.org/abs/2501.15018v2</id>
<title>Study of
   Stars &amp; Galaxies</title>
<published>2025-01-25T00:00:00Z</published><updated>2026-02-01T00:00:00Z</updated>
<author><name>Andy Other</name><a:affiliation>Other</a:affiliation></author>
<author><name>Bin-Yang Liu</name><a:affiliation>PMO</a:affiliation></author>
<author><name>Jane Smith</name></author>
<a:doi>https://doi.org/10.1234/journal.12</a:doi></entry>
<entry><author><name>B. Liu</name></author></entry>
</feed>"""
PAGE = b"""<meta name="citation_title" content="Test &amp; Test">
<meta content="Liu, Binyang" name="citation_author">
<meta name="citation_author" content="Smith, Jane">
<meta name="citation_arxiv_id" content="2501.15018">
<meta name="citation_date" content="2025/01/25">
<meta name="citation_doi" content="10.48550/arXiv.2501.15018">"""


@patch.object(source.time, "sleep")
class ArxivTests(unittest.TestCase):
    def test_search_deduplicate_and_metadata(self, sleep):
        get = Mock(return_value=FEED)
        items, warnings = source.arxiv(get, ["2501.15018v1"])
        self.assertEqual(warnings, [])
        self.assertEqual(items, [dict(
            arxiv="2501.15018", title="Study of Stars & Galaxies",
            authors=["Andy Other", "Bin-Yang Liu", "Jane Smith"],
            affiliations=["PMO"], date="2025-01-25", doi="10.1234/journal.12")])
        self.assertEqual(get.call_count, 2)
        self.assertIn("Binyang%20Liu", get.call_args_list[0].args[0])
        self.assertIn("Bin-Yang%20Liu", get.call_args_list[1].args[0])
        sleep.assert_called_once()
        self.assertGreater(sleep.call_args.args[0], 2.9)

    def test_fallback(self, sleep):
        get = Mock(side_effect=[TimeoutError("offline"), b"bad XML", PAGE])
        items, warnings = source.arxiv(get, ["2501.15018v2"])
        self.assertEqual(len(warnings), 2)
        get.assert_called_with("https://arxiv.org/abs/2501.15018")
        self.assertEqual(items, [dict(
            arxiv="2501.15018", title="Test & Test", authors=["Binyang Liu", "Jane Smith"],
            affiliations=[], date="2025-01-25")])

    def test_partial_search_and_mismatched_id(self, sleep):
        get = Mock(side_effect=[FEED, b"<feed/>", PAGE])
        items, warnings = source.arxiv(get, ["2612.28577"])
        self.assertEqual([item["arxiv"] for item in items], ["2501.15018"])
        self.assertEqual(len(warnings), 2)
        self.assertIn("2612.28577", warnings[-1])
