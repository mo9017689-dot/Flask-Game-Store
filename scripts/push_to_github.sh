#!/usr/bin/env bash
# Create a public GitHub repo and push master. Run once: gh auth login
set -euo pipefail
cd "$(dirname "$0")/.."

REPO_NAME="${1:-Flask-Game-Store}"

if ! command -v gh >/dev/null 2>&1; then
  echo "Install GitHub CLI: brew install gh"
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "Log in first: gh auth login"
  exit 1
fi

if git remote get-url origin >/dev/null 2>&1; then
  echo "Remote origin already set. Pushing..."
  git push -u origin master
else
  gh repo create "$REPO_NAME" --public --source=. --remote=origin --push
fi

echo "Done. Open: $(gh repo view --web 2>/dev/null || echo "https://github.com/YOUR_USER/$REPO_NAME")"
