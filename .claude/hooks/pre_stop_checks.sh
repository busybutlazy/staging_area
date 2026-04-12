#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$PROJECT_DIR"

CHANGED_FILES="$(git diff --name-only -- frontend backend tests 2>/dev/null || true)"
UNTRACKED_FILES="$(git ls-files --others --exclude-standard frontend backend tests 2>/dev/null || true)"
ALL_CHANGED="$(printf "%s\n%s\n" "$CHANGED_FILES" "$UNTRACKED_FILES" | sed '/^$/d' | sort -u)"

if [[ -z "$ALL_CHANGED" ]]; then
  exit 0
fi

FRONTEND_CHANGED=0
BACKEND_CHANGED=0

if echo "$ALL_CHANGED" | grep -q '^frontend/'; then
  FRONTEND_CHANGED=1
fi

if echo "$ALL_CHANGED" | grep -q '^backend/'; then
  BACKEND_CHANGED=1
fi

LOG_FILE="$PROJECT_DIR/.claude/hooks/hook.log"

log() {
  echo "$1" >&2
  echo "$1" >> "$LOG_FILE"
}

log "========================================"
log "[hook] Stop: pre_stop_checks"
log "[hook] 時間: $(date '+%Y-%m-%d %H:%M:%S')"
log "========================================"

FAILURES=()

if [[ "$FRONTEND_CHANGED" -eq 1 ]]; then
  log "[hook] frontend 有變更，執行 build 檢查..."
  if docker compose ps --status running frontend >/dev/null 2>&1; then
    docker compose exec frontend npm run build || FAILURES+=("frontend build failed")
  else
    docker compose run --rm frontend npm run build || FAILURES+=("frontend build failed")
  fi
  log "[hook] frontend 檢查完成"
fi

if [[ "$BACKEND_CHANGED" -eq 1 ]]; then
  log "[hook] backend 有變更，執行 pytest..."
  if docker compose ps --status running backend >/dev/null 2>&1; then
    docker compose exec backend pytest -q || FAILURES+=("backend tests failed")
  else
    docker compose run --rm backend pytest -q || FAILURES+=("backend tests failed")
  fi
  log "[hook] backend 檢查完成"
fi

if [[ "${#FAILURES[@]}" -gt 0 ]]; then
  REASON="$(printf '%s; ' "${FAILURES[@]}")"
  python3 -c "
import json, sys
print(json.dumps({
    'decision': 'block',
    'reason': 'Stop blocked because validation failed: ' + sys.argv[1]
}))" "$REASON"
  exit 0
fi

exit 0