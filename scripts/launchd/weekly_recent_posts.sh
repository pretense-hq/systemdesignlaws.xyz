#!/usr/bin/env bash
# Weekly refresh of recent-posts.json + the inline fallback in index.html (TASK-208).
# Local replacement for .github/workflows/update-recent-posts.yml while Actions is
# billing-locked. Opens a PR; never pushes to main, never publishes to Substack.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WT="${TMPDIR:-/tmp}/sdl-recent-posts-wt"
BRANCH="chore/recent-posts-$(date +%Y%m%d-%H%M)"
FEED_URL="https://newsletter.systemdesignlaws.xyz/feed"

# Put the generated files back so a plain "git worktree remove" succeeds. Any other
# change someone left there still makes that command refuse, and nothing is lost.
restore_generated() {
  git -C "$WT" checkout -q HEAD -- recent-posts.json index.html
  rm -f "$WT/feed.xml"
}

cd "$REPO"
git fetch -q origin main
if [ -d "$WT" ]; then restore_generated; git worktree remove "$WT"; fi
git worktree add -q -b "$BRANCH" "$WT" origin/main
trap 'cd "$REPO" && restore_generated && git worktree remove "$WT"' EXIT
cd "$WT"

curl -sfL "$FEED_URL" -o feed.xml
python3 .github/scripts/fetch_recent_posts.py
python3 scripts/refresh_embedded_posts.py
rm -f feed.xml

# The "updated" stamp alone is not a change worth a PR.
if git diff --quiet -- index.html && [ "$(git diff -U0 -- recent-posts.json | command grep -c '^[+-] *"\(title\|url\|description\)"')" = 0 ]; then
  echo "No new posts; no PR."
  # Remove the worktree first (a checked-out branch cannot be deleted), then
  # delete the unchanged branch with -d only (never force).
  trap - EXIT
  cd "$REPO" && restore_generated && git worktree remove "$WT"
  git branch -d "$BRANCH" >/dev/null 2>&1 || echo "branch $BRANCH kept (git branch -d refused)"
  exit 0
fi
git add recent-posts.json index.html
git commit -qm "chore: refresh recent posts from Substack (weekly launchd)"
git push -q -u origin "$BRANCH"
gh pr create --base main --head "$BRANCH" \
  --title "chore: refresh recent posts ($(date +%Y-%m-%d))" \
  --body "Weekly launchd refresh (TASK-208): recent-posts.json + inline fallback in index.html from $FEED_URL. Merge after \`make ci-fast\` is green."
