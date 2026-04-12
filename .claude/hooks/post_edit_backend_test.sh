#!/usr/bin/env bash
set -euo pipefail

PAYLOAD="$(cat)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"

TARGET_PATH="$(python3 - <<'PY'
import json, sys
data = json.load(sys.stdin)
tool_input = data.get("tool_input", {}) or {}
print(tool_input.get("file_path", ""))
PY
<<< "$PAYLOAD")"

if [[ -z "$TARGET_PATH" ]]; then
  exit 0
fi

case "$TARGET_PATH" in
  *backend/*)
    ;;
  *)
    exit 0
    ;;
esac

echo "[hook] backend file changed: $TARGET_PATH"
echo "[hook] running backend tests in Docker..."

cd "$PROJECT_DIR"

if docker compose ps --status running backend >/dev/null 2>&1; then
  docker compose exec backend pytest -q
else
  docker compose run --rm backend pytest -q
fi