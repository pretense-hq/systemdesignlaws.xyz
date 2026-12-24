#!/usr/bin/env python3
"""Copy recent-posts.json into the inline fallback <script id="recent-posts-data"> in index.html.

The page renders the inline JSON first and then fetches ./recent-posts.json, so both
must carry the same posts. Exits 1 (and leaves index.html untouched) when the JSON
has no posts or the fallback tag is missing.
"""
import json
import re
import sys
from pathlib import Path

TAG = re.compile(r'(<script type="application/json" id="recent-posts-data">)(.*?)(</script>)', re.S)


def refresh(index_html: str, posts: list) -> str:
    if not posts:
        raise ValueError("refusing to embed an empty post list")
    if not TAG.search(index_html):
        raise ValueError('index.html has no <script id="recent-posts-data"> fallback tag')
    payload = json.dumps({"posts": posts}, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")  # keep the JSON from closing the script tag
    return TAG.sub(lambda m: m.group(1) + payload + m.group(3), index_html, count=1)


def main(json_path="recent-posts.json", html_path="index.html") -> int:
    try:
        posts = json.loads(Path(json_path).read_text())["posts"]
        html = Path(html_path).read_text()
        new = refresh(html, posts)
    except (OSError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if new != html:
        Path(html_path).write_text(new)
        print(f"Embedded {len(posts)} posts in {html_path}")
    else:
        print("Embedded fallback already current")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
