#!/usr/bin/env bash
set -euo pipefail

PAYLOAD="$(cat)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"

TARGET_PATH="$(echo "$PAYLOAD" | python3 -c '
import json, sys
data = json.load(sys.stdin)
tool_input = data.get("tool_input", {}) or {}
print(tool_input.get("file_path", ""))
')"

if [[ -z "$TARGET_PATH" ]]; then
  exit 0
fi

case "$TARGET_PATH" in
  *frontend/*)
    ;;
  *)
    exit 0
    ;;
esac

LOG_FILE="$PROJECT_DIR/.claude/hooks/hook.log"

log() {
  echo "$1" >&2
  echo "$1" >> "$LOG_FILE"
}

log "========================================"
log "[hook] PostToolUse: post_edit_frontend_lint"
log "[hook] 觸發檔案: $TARGET_PATH"
log "[hook] 時間: $(date '+%Y-%m-%d %H:%M:%S')"
log "========================================"

cd "$PROJECT_DIR"

if docker compose ps --status running frontend >/dev/null 2>&1; then
  log "[hook] 容器運行中，使用 exec 執行 build..."
  docker compose exec frontend npm run build
  log "[hook] build 完成 ✓"
else
  log "[hook] 容器未啟動，使用 run 執行 build..."
  docker compose run --rm frontend npm run build
  log "[hook] build 完成 ✓"
fi