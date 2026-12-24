"""Edition article pages (Dec 24, 2026): every page is reachable from the sitemap and
the /articles/ index, carries a canonical URL on the apex, and appears exactly once."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://" + (ROOT / "CNAME").read_text().strip()
PAGES = sorted(p for p in (ROOT / "articles").glob("sdl-edition-*/*/index.html"))


class EditionArticles(unittest.TestCase):
    def test_pages_exist(self):
        self.assertGreaterEqual(len(PAGES), 30)

    def test_each_page_canonical_matches_its_path(self):
        for p in PAGES:
            rel = p.parent.relative_to(ROOT).as_posix()
            self.assertIn(f'<link rel="canonical" href="{ORIGIN}/{rel}/">', p.read_text(), rel)

    def test_sitemap_and_index_list_every_page_once(self):
        locs = [e.text for e in ET.parse(ROOT / "sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        idx = (ROOT / "articles" / "index.html").read_text()
        for p in PAGES:
            url = f"{ORIGIN}/{p.parent.relative_to(ROOT).as_posix()}/"
            self.assertEqual(locs.count(url), 1, url)
            self.assertEqual(idx.count(f'href="{url}"'), 1, url)

    def test_zero_em_dashes_and_banned_claims(self):
        for p in PAGES:
            t = p.read_text()
            self.assertNotIn("\u2014", t, p)
            self.assertIsNone(re.search(r"\b(redacts|certified|patent|uptime guarantee)\b", t, re.I), p)

    def test_homepage_links_to_articles(self):
        self.assertIn('href="/articles/"', (ROOT / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
