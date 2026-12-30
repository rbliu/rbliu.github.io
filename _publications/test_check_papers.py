"""Offline regression tests. Never write synthetic data into the site."""
from copy import deepcopy
import unittest
from check_papers import Entries, KEYS, validate


def entry(n):
    return dict(year="2026", title=f"Example {n}", authors="A. Example",
                venue="Preprint", arxiv=f"2612.{n:05}")


def promote(p):
    return dict(p, title=p["title"]+" revised", doi="10.9999/example", venue="Example 22")


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.old = [{"key": name, "items": []} for name in KEYS]
        self.old[1]["items"].append(entry(1))
        self.new = deepcopy(self.old)

    def test_no_change(self):
        self.assertEqual(validate(self.old, self.new), (1, 0, 0))

    def test_new_publication(self):
        self.new[0]["items"].append(promote(entry(2)))
        self.assertEqual(validate(self.old, self.new), (2, 1, 0))

    def test_promotion(self):
        paper = self.new[1]["items"].pop()
        self.new[0]["items"].append(dict(promote(paper), arxiv=paper["arxiv"]+"v2"))
        self.assertEqual(validate(self.old, self.new), (1, 0, 1))

    def test_duplicate_preprint_version(self):
        self.new[1]["items"].append(dict(entry(2), arxiv="2612.00001v3"))
        with self.assertRaisesRegex(ValueError, "Duplicate arxiv"):
            validate(self.old, self.new)

    def test_duplicate_doi(self):
        self.new[0]["items"].extend([promote(entry(2)), dict(promote(entry(3)), doi="10.9999/EXAMPLE")])
        with self.assertRaisesRegex(ValueError, "Duplicate doi"):
            validate(self.old, self.new)

    def test_duplicate_title(self):
        self.new[1]["items"].append(dict(entry(2), title="EXAMPLE — 1"))
        with self.assertRaisesRegex(ValueError, "Duplicate title"):
            validate(self.old, self.new)

    def test_deletion(self):
        self.new[1]["items"] = [entry(4)]
        with self.assertRaisesRegex(ValueError, "Missing prior identifier"):
            validate(self.old, self.new)

    def test_preprint_doi_is_not_journal_doi(self):
        self.new[0]["items"].append(dict(promote(entry(5)), doi="10.48550/arXiv.2612.00005"))
        with self.assertRaisesRegex(ValueError, "Invalid journal DOI"):
            validate(self.old, self.new)


class PublishedLinkTests(unittest.TestCase):
    def test_journal_and_preprint_links(self):
        article = promote(entry(1))
        markup = """
            <a class="paper-title" href="https://doi.org/10.9999/example">Example 1 revised</a>
            <p>2026 A. Example · Example 22</p>
            <div class="references">
              <a href="https://doi.org/10.9999/example">DOI 10.9999/example</a>
              <a href="https://arxiv.org/abs/2612.00001">arXiv preprint</a>
            </div>"""
        def check(html):
            page = Entries()
            page.feed(html)
            page.verify([article], "test page")

        check(markup)
        for wrong in (
            markup.replace("DOI 10.9999/example", "DOI"),
            markup.replace("DOI 10.9999/example", "DOI 10.48550/arXiv.2612.00001"),
            markup.replace('example">DOI', 'wrong">DOI'),
            markup.replace("abs/2612.00001", "abs/2612.00002"),
        ):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "reference labels"):
                check(wrong)


if __name__ == "__main__":
    unittest.main()
