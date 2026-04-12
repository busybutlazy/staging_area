#!/usr/bin/env python3
import json
import os
import re
import sys
from pathlib import Path


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason
        }
    }))
    sys.exit(0)


def normalize_path(path_str: str, cwd: str) -> str:
    p = Path(path_str)
    if not p.is_absolute():
        p = Path(cwd) / p
    try:
        return str(p.resolve())
    except Exception:
        return str(p)


def extract_candidate_paths(
    tool_name: str, tool_input: dict, cwd: str
) -> list[str]:
    candidates = []

    for key in ("file_path", "path", "target_file"):
        value = tool_input.get(key)
        if isinstance(value, str):
            candidates.append(normalize_path(value, cwd))

    for key in ("file_paths", "paths"):
        value = tool_input.get(key)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    candidates.append(normalize_path(item, cwd))

    if tool_name == "Bash":
        command = tool_input.get("command", "")
        quoted = re.findall(r'["\']([^"\']+)["\']', command)
        for item in quoted:
            if "/" in item or item.startswith("."):
                candidates.append(normalize_path(item, cwd))

    return list(dict.fromkeys(candidates))


def is_sensitive_path(abs_path: str, project_dir: str) -> bool:
    rel = os.path.relpath(abs_path, project_dir)
    rel = rel.replace("\\", "/")

    forbidden_prefixes = [
        ".env",
        "secrets/",
        "storage/private/",
    ]

    if rel == ".env":
        return True
    if rel.startswith(".env."):
        return True

    return any(rel.startswith(prefix) for prefix in forbidden_prefixes)


def is_forbidden_edit_path(abs_path: str, project_dir: str) -> bool:
    rel = os.path.relpath(abs_path, project_dir).replace("\\", "/")
    return rel.startswith(
        "storage/uploads/"
    ) or is_sensitive_path(
        abs_path, project_dir
    )


def check_bash(command: str) -> str | None:
    cmd = command.strip()

    forbidden_patterns = [
        (r"\bcurl\b", "禁止使用 curl。"),
        (r"\bwget\b", "禁止使用 wget。"),
        (r"\bgit\s+push\b", "禁止直接執行 git push。"),
        (r"\brm\s+-rf\b", "禁止執行 rm -rf。"),
    ]

    for pattern, reason in forbidden_patterns:
        if re.search(pattern, cmd):
            return reason

    install_patterns = [
        r"\bnpm\s+install\b",
        r"\bnpm\s+add\b",
        r"\bpnpm\s+install\b",
        r"\bpnpm\s+add\b",
        r"\byarn\s+install\b",
        r"\byarn\s+add\b",
        r"\bpip\s+install\b",
        r"\bpython\s+-m\s+pip\s+install\b",
        r"\buv\s+pip\s+install\b",
    ]
    for pattern in install_patterns:
        if re.search(pattern, cmd):
            return "禁止直接在本機安裝專案依賴，請改用 Docker。"

    local_run_patterns = [
        r"\bnpm\s+run\b",
        r"\bpnpm\s+run\b",
        r"\byarn\s+run\b",
        r"\bpytest\b",
        r"\bpython\s+-m\s+pytest\b",
    ]
    for pattern in local_run_patterns:
        if re.search(
            pattern, cmd
        ) and "docker compose" not in cmd and "docker-compose" not in cmd:
            return "專案相關執行請優先在 Docker 內進行，不要直接在本機跑 npm/pytest。"

    return None


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        sys.exit(0)

    data = json.loads(raw)
    tool_name = data.get("tool_name", "")
    tool_input = data.get("tool_input", {}) or {}
    cwd = data.get("cwd", os.getcwd())
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR", cwd)

    # Path-based guard
    candidate_paths = extract_candidate_paths(tool_name, tool_input, cwd)

    if tool_name == "Read":
        for abs_path in candidate_paths:
            if is_sensitive_path(abs_path, project_dir):
                deny(f"禁止讀取敏感檔案或目錄：{abs_path}")

    if tool_name in {"Edit", "Write"}:
        for abs_path in candidate_paths:
            if is_forbidden_edit_path(abs_path, project_dir):
                deny(f"禁止修改此路徑：{abs_path}")

    # Bash guard
    if tool_name == "Bash":
        command = tool_input.get("command", "")
        reason = check_bash(command)
        if reason:
            deny(reason)

    sys.exit(0)


if __name__ == "__main__":
    main()
