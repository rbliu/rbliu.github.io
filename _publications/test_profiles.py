import json
import os
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

if __package__:
    from .profiles import ads, scholar
else:
    from profiles import ads, scholar


PROFILE = b"""
<div id="gsc_prf_in">Binyang Liu</div>
<table>
<tr class="gsc_a_tr"><td><a class="gsc_a_at">Stars &amp; <i>galaxies</i></a></td>
<td class="gsc_a_y"><span>2026</span></td></tr>
<tr class="gsc_a_tr"><td><a class="gsc_a_at">Older paper</a></td>
<td class="gsc_a_y"></td></tr>
</table>
"""


class ScholarTests(unittest.TestCase):
    def test_one_public_page_newest_first(self):
        get = Mock(return_value=PROFILE)
        self.assertEqual(scholar(get), [
            {"title": "Stars & galaxies", "year": "2026"},
            {"title": "Older paper"},
        ])
        get.assert_called_once()
        url = urlsplit(get.call_args.args[0])
        self.assertEqual(url.netloc, "scholar.google.com")
        self.assertTrue(url.query.startswith("user=WcBNVcEAAAAJ&"))
        self.assertEqual(parse_qs(url.query)["sortby"], ["pubdate"])
        self.assertEqual(parse_qs(url.query)["oe"], ["UTF-8"])
        self.assertNotIn("cstart", url.query)

    def test_blocked_wrong_author_or_no_rows(self):
        for page in [b"CAPTCHA", PROFILE.replace(b"Binyang", b"Other"),
                     b'<div id="gsc_prf_in">Binyang Liu</div>']:
            with self.assertRaisesRegex(RuntimeError, "Google Scholar"):
                scholar(Mock(return_value=page))

    def test_network_error(self):
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            scholar(Mock(side_effect=TimeoutError))


@patch.dict(os.environ, {"ADS_API_TOKEN": "test-only"})
class AdsTests(unittest.TestCase):
    def test_optional_token(self):
        del os.environ["ADS_API_TOKEN"]
        get = Mock()
        with self.assertRaisesRegex(RuntimeError, "ADS_API_TOKEN"):
            ads(get)
        get.assert_not_called()

    def test_author_query_and_metadata(self):
        docs = [
            {"title": ["H<sub>2</sub> &amp; dust"], "year": 2026,
             "doi": ["10.48550/arXiv.2601.01234", "10.1234/paper"],
             "identifier": ["some bibcode", "arXiv:2601.01234v2"]},
            {"title": ["Archive"], "identifier": ["arXiv:astro-ph/0601234"]},
            {"title": []},
        ]
        get = Mock(return_value=json.dumps({"response": {"docs": docs}}).encode())
        self.assertEqual(ads(get), [
            {"title": "H2 & dust", "year": "2026", "doi": "10.1234/paper",
             "arxiv": "2601.01234"},
            {"title": "Archive", "arxiv": "astro-ph/0601234"},
        ])
        get.assert_called_once()
        url = urlsplit(get.call_args.args[0])
        self.assertEqual(url.netloc, "api.adsabs.harvard.edu")
        self.assertNotIn("test-only", url.query)
        self.assertIn("0000-0002-0561-7937", parse_qs(url.query)["q"][0])
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer test-only")

    def test_invalid_or_empty(self):
        for page in [b"error", b"{}", b'{"response":{"docs":[]}}']:
            with self.assertRaisesRegex(RuntimeError, "NASA ADS"):
                ads(Mock(return_value=page))

    def test_network_error_does_not_echo_token(self):
        with self.assertRaises(RuntimeError) as caught:
            ads(Mock(side_effect=OSError("Bearer test-only")))
        self.assertNotIn("test-only", str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)


if __name__ == "__main__":
    unittest.main()
