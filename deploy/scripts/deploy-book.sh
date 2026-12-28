#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SOURCE="${SOURCE:-$REPO_ROOT/.publish}"
DEPLOY_USER="${DEPLOY_USER:-deploy}"
DEPLOY_HOST="${DEPLOY_HOST:-dlgrv}"
REMOTE_ROOT="${REMOTE_ROOT:-/var/www/book.dlgrv.com}"
RELEASES="${REMOTE_RELEASES:-$REMOTE_ROOT/releases}"
INDEXNOW="$REPO_ROOT/deploy/scripts/indexnow.py"
INDEXNOW_KEY_FILE="$(find "$REPO_ROOT/deploy/indexnow" -maxdepth 1 -name '*.txt' -type f -print -quit 2>/dev/null || true)"

REMOTE=(ssh "$DEPLOY_USER@$DEPLOY_HOST")

if [[ ! -d "$SOURCE" ]]; then
  echo "Missing artifact dir: $SOURCE (run: make pages-artifact)" >&2
  exit 1
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REMOTE_RELEASE="$RELEASES/$STAMP"

echo "==> rsync $SOURCE/ → $DEPLOY_USER@$DEPLOY_HOST:$REMOTE_RELEASE/"
"${REMOTE[@]}" "mkdir -p '$RELEASES'"
rsync -az --delete "$SOURCE/" "$DEPLOY_USER@$DEPLOY_HOST:$REMOTE_RELEASE/"

PAYLOAD=""
if [[ -n "$INDEXNOW_KEY_FILE" ]]; then
  KEY="$(basename "$INDEXNOW_KEY_FILE" .txt)"
  if ! PREVIOUS="$("${REMOTE[@]}" "python3 - '$REMOTE_ROOT/current'" < "$INDEXNOW")" ||
      ! PAYLOAD="$(python3 "$INDEXNOW" "$SOURCE" "$KEY" <<< "$PREVIOUS")"; then
    PAYLOAD=""
    echo "indexnow: comparison failed (non-fatal)" >&2
  fi
fi

echo "==> activate release (symlink current)"
"${REMOTE[@]}" "ln -sfn '$REMOTE_RELEASE' '$REMOTE_ROOT/current'"
"${REMOTE[@]}" "ls -1dt '$RELEASES'/* 2>/dev/null | tail -n +6 | xargs -r rm -rf" || true

if [[ -n "$PAYLOAD" ]]; then
  echo "==> indexnow: pinging changed URLs"
  if ! curl -sS -f --max-time 30 -X POST "https://api.indexnow.org/indexnow" \
      -H 'Content-Type: application/json; charset=utf-8' \
      -d "$PAYLOAD" >/dev/null; then
    echo "indexnow: ping failed (non-fatal)" >&2
  fi
fi

echo "deploy-book ok: $STAMP"
