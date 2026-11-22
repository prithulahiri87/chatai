#!/usr/bin/env python3
"""Deny shell commands that would print secrets. Allow every other command."""

import json
import re
import sys

_SECRET = re.compile(
    r"(?:^|[\s'\"=/])(?:\.env\b|password_hash|OPENAI_API_KEY|POSTGRES_PASSWORD)",
    re.IGNORECASE,
)


def main() -> None:
    raw = sys.stdin.read()
    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        data = {}
    command = str(data.get("command") or "")
    if _SECRET.search(command):
        print(
            json.dumps(
                {
                    "permission": "deny",
                    "user_message": "That command can print a secret, so it was blocked.",
                    "agent_message": "Do not read .env, password hashes, or API keys. Use environment variables without printing them.",
                }
            )
        )
        return
    print(json.dumps({"permission": "allow"}))


if __name__ == "__main__":
    main()
