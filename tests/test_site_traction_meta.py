"""Traction guards (Dec 24, 2026): share preview, canonical, JSON-LD, UTM on newsletter links,
and the quiet-week branch cleanup in the launchd job."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text()
JOB = (ROOT / "scripts" / "launchd" / "weekly_recent_posts.sh").read_text()


class SiteMeta(unittest.TestCase):
    def test_og_image_file_exists_and_is_referenced(self):
        self.assertIn('property="og:image" content="https://systemdesignlaws.xyz/og-image.png"', HTML)
        self.assertIn('name="twitter:image"', HTML)
        png = (ROOT / "og-image.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        w, h = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
        self.assertEqual((w, h), (1200, 630))

    def test_canonical_points_to_apex(self):
        self.assertIn('<link rel="canonical" href="https://systemdesignlaws.xyz/">', HTML)

    def test_json_ld_parses(self):
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', HTML, re.S)
        self.assertIsNotNone(m)
        data = next(n for n in json.loads(m.group(1))["@graph"] if n["@type"] == "WebSite")
        self.assertEqual(data["url"], "https://systemdesignlaws.xyz/")

    def test_every_newsletter_link_is_tagged(self):
        links = re.findall(r'href="(https://newsletter\.systemdesignlaws\.xyz[^"]*)"', HTML)
        # Floor only guards against an empty match; the homepage carries 5 subscribe links.
        self.assertGreaterEqual(len(links), 5)
        for url in links:
            self.assertIn("utm_source=sdl_site", url, url)


class QuietWeekCleanup(unittest.TestCase):
    def test_never_force_deletes_a_branch(self):
        self.assertNotRegex(JOB, r"git branch -D\b")
        self.assertNotIn("--force", JOB)
        self.assertNotIn("worktree prune", JOB)

    def test_worktree_removed_before_branch_delete(self):
        quiet = JOB.split('echo "No new posts; no PR."', 1)[1].split("exit 0", 1)[0]
        self.assertIn('git worktree remove "$WT"', quiet)
        self.assertIn('git branch -d "$BRANCH"', quiet)
        self.assertLess(quiet.index("git worktree remove"), quiet.index("git branch -d"))


if __name__ == "__main__":
    unittest.main()
