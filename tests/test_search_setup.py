"""Search and answer-engine setup: structured data, llms.txt and card tags match the pages (Dec 28, 2026)."""
import html
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://systemdesignlaws.xyz/"
LOCS = re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text())


def page(url):
    return (ROOT / url[len(ORIGIN):] / "index.html").read_text()


def graph(text):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
    assert len(blocks) == 1, len(blocks)
    return {n["@type"]: n for n in json.loads(blocks[0])["@graph"]}


class SearchSetup(unittest.TestCase):
    def test_every_page_has_its_own_head(self):
        seen = set()
        for u in LOCS:
            t = page(u)
            for tag in ("og:title", "og:description", "og:image", "og:url", "twitter:card"):
                self.assertIn(tag, t, u)
            self.assertIn(f'<link rel="canonical" href="{u}">', t)
            d = re.search(r'name="description" content="([^"]+)"', t)[1]
            self.assertNotIn(d, seen, u)
            seen.add(d)

    def test_structured_data_matches_the_page(self):
        self.assertTrue({"WebSite", "Blog", "Person", "Organization"} <= set(graph(page(ORIGIN))))
        self.assertIn("CollectionPage", graph(page(ORIGIN + "articles/")))
        dated = 0
        for u in LOCS[2:]:
            t = page(u)
            a = graph(t)["Article"]
            self.assertEqual(a["url"], u)
            self.assertEqual(a["headline"], html.unescape(re.search(r"<title>([^<]+)", t)[1]).replace(" | SystemDesignLaws.xyz", ""))
            if "datePublished" in a:  # left out until the page has reached main, so no page claims a date it lacks
                self.assertRegex(a["datePublished"], r"^202\d-\d\d-\d\d$", u)
                dated += 1
        self.assertGreaterEqual(dated, 40)

    def test_llms_txt_lists_every_page(self):
        t = (ROOT / "llms.txt").read_text()
        self.assertEqual([u for u in LOCS if f"]({u})" not in t], [])
        self.assertNotIn("in-45-minutes", t)


class StandardsAudit(unittest.TestCase):
    """Fixes from the Dec 28 audit stay in place."""

    def test_pages_have_skip_link_footer_and_rem_text(self):
        for u in LOCS:
            t = page(u)
            self.assertIn('class="skip"', t, u)
            self.assertIn("Content-Security-Policy", t, u)
            self.assertNotRegex(" ".join(re.findall(r"<style>.*?</style>", t, re.S)), r"font-size:[\d.]+px", u)
            if u != ORIGIN:
                self.assertIn('class="ft"', t, u)
            self.assertLessEqual(len(html.unescape(re.search(r"<title>([^<]+)", t)[1])), 70, u)

    def test_every_small_picture_exists(self):
        for u in LOCS:
            for x in re.findall(r"/(articles/img/[\w.-]+)", page(u)):
                self.assertTrue((ROOT / x).exists(), x)

    def test_root_files(self):
        self.assertIn("Contact: mailto:", (ROOT / ".well-known" / "security.txt").read_text())
        self.assertIn("noindex", (ROOT / "404.html").read_text())
        cfg = (ROOT / "_config.yml").read_text()
        self.assertIn("- .well-known", cfg)
        self.assertIn("- newsletter/drafts", cfg)
        self.assertNotIn("newsletter/sent", cfg)
        self.assertFalse((ROOT / ".nojekyll").exists())
        for f in ("404.html", "favicon.ico"):
            self.assertTrue((ROOT / f).exists(), f)
        self.assertEqual((ROOT / "sitemap.xml").read_text().count("<lastmod>"), len(LOCS))


if __name__ == "__main__":
    unittest.main()
