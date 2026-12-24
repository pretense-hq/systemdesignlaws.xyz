import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import refresh_embedded_posts as r  # noqa: E402

HTML = '<p>x</p><script type="application/json" id="recent-posts-data">{"posts":[{"title":"Old"}]}</script><p>y</p>'
POSTS = [{"title": "New </script> post", "url": "https://e.x/p/1", "description": "d"}]


def embedded(html):
    m = re.search(r'id="recent-posts-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


class RefreshEmbeddedPostsTest(unittest.TestCase):
    def test_replaces_inline_posts_with_json_posts(self):
        out = r.refresh(HTML, POSTS)
        self.assertEqual(embedded(out)["posts"], POSTS)
        self.assertTrue(out.startswith("<p>x</p>") and out.endswith("<p>y</p>"))

    def test_escapes_closing_script_tag(self):
        out = r.refresh(HTML, POSTS)
        self.assertEqual(out.count("</script>"), 1)

    def test_refuses_empty_list(self):
        with self.assertRaises(ValueError):
            r.refresh(HTML, [])

    def test_refuses_missing_tag(self):
        with self.assertRaises(ValueError):
            r.refresh("<p>no tag</p>", POSTS)

    def test_main_leaves_html_untouched_on_error(self):
        with tempfile.TemporaryDirectory() as d:
            j, h = Path(d, "p.json"), Path(d, "i.html")
            j.write_text(json.dumps({"posts": []}))
            h.write_text(HTML)
            self.assertEqual(r.main(str(j), str(h)), 1)
            self.assertEqual(h.read_text(), HTML)

    def test_main_writes_posts(self):
        with tempfile.TemporaryDirectory() as d:
            j, h = Path(d, "p.json"), Path(d, "i.html")
            j.write_text(json.dumps({"posts": POSTS, "updated": "z"}))
            h.write_text(HTML)
            self.assertEqual(r.main(str(j), str(h)), 0)
            self.assertEqual(embedded(h.read_text())["posts"], POSTS)


if __name__ == "__main__":
    unittest.main()
