"""Edition article pages (Dec 24, 2026): every page is reachable from the sitemap and
the /articles/ index, carries a canonical URL on the apex, and appears exactly once."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://" + (ROOT / "CNAME").read_text().strip()
FILES = sorted((ROOT / "articles").glob("sdl-edition-*/*/index.html"))
MOVED = [p for p in FILES if 'http-equiv="refresh"' in p.read_text()]
PAGES = [p for p in FILES if p not in MOVED]


class EditionArticles(unittest.TestCase):
    def test_pretense_description_names_claude_code(self):
        old = re.compile(r"AI coding request|before an AI request|(?:proxy|guard) for AI coding")
        files = [*FILES, ROOT / "index.html", ROOT / "articles" / "index.html", ROOT / "llms.txt"]
        self.assertEqual([], [f.relative_to(ROOT).as_posix() for f in files if old.search(f.read_text())])

    def test_pages_exist(self):
        self.assertGreaterEqual(len(PAGES), 30)

    def test_each_page_canonical_matches_its_path(self):
        for p in PAGES:
            rel = p.parent.relative_to(ROOT).as_posix()
            self.assertIn(f'<link rel="canonical" href="{ORIGIN}/{rel}/">', p.read_text(), rel)

    def test_sitemap_and_index_list_every_page_once(self):
        locs = [e.text for e in ET.parse(ROOT / "sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        page = (ROOT / "articles" / "index.html").read_text()
        idx = re.sub(r'<section class="hl">.*?</section>', "", page, flags=re.S)  # the carousel repeats lead articles
        self.assertNotEqual(idx, page)
        for p in PAGES:
            url = f"{ORIGIN}/{p.parent.relative_to(ROOT).as_posix()}/"
            self.assertEqual(locs.count(url), 1, url)
            self.assertEqual(idx.count(f'href="{url}"'), 1, url)

    def test_moved_pages_forward_to_a_real_article_and_stay_unlisted(self):
        self.assertEqual(len(MOVED), 9)
        listed = (ROOT / "sitemap.xml").read_text() + (ROOT / "articles" / "index.html").read_text()
        for p in MOVED:
            to = re.search(r'content="0; url=/(articles/[^"]+/)"', p.read_text()).group(1)
            self.assertIn(ROOT / to / "index.html", PAGES, p)
            self.assertNotIn(p.parent.relative_to(ROOT).as_posix() + "/", listed)

    def test_articles_carry_zero_interview_prep(self):
        for p in PAGES + [ROOT / "articles" / "index.html"]:
            self.assertNotRegex(p.read_text().lower(), r"interview|in 45 minutes", p)
            self.assertNotRegex(p.read_text(), r"[\s>]Say:|line to say|cost points", p)
            self.assertNotRegex(p.read_text(), r"<(h[1-6]|summary|strong|figcaption)[^>]*>\s*(What|Why|How|Where|Who|When|Which)\b", p)

    def test_every_page_carries_the_site_icon(self):
        for f in ("favicon.svg", "favicon-48.png", "apple-touch-icon.png"):
            self.assertTrue((ROOT / f).stat().st_size > 100, f)
        for p in FILES + [ROOT / "index.html", ROOT / "articles" / "index.html"]:
            t = p.read_text()
            self.assertEqual((t.count('href="/favicon.svg"'), t.count('rel="apple-touch-icon"')), (1, 1), p)

    def test_plain_words(self):
        for p in PAGES + [ROOT / "index.html", ROOT / "articles" / "index.html"]:
            t = re.sub(r"<(style|script)\b.*?</\1>", "", p.read_text(), flags=re.S).lower()
            self.assertNotRegex(t, r"stand-in|harmless|useless|stateless|cookieless|leaked ai key", p)

    def test_zero_em_dashes_and_banned_claims(self):
        for p in PAGES:
            t = p.read_text()
            self.assertNotIn("\u2014", t, p)
            self.assertIsNone(re.search(r"\b(redacts|certified|patent|uptime guarantee)\b", t, re.I), p)

    def test_homepage_links_to_articles(self):
        self.assertIn('href="/articles/"', (ROOT / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
