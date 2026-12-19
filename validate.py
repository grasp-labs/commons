#!/usr/bin/env python3
"""Validate the generated public Commons repository without dependencies."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEXT_SUFFIXES = {".json", ".md", ".py", ".sh", ".toml", ".txt", ".yaml", ".yml"}
PATTERN_FILE = ROOT / "private-reference-pattern.txt"
INTERNAL_REFERENCE = re.compile(
    PATTERN_FILE.read_text(encoding="utf-8").strip(),
    re.IGNORECASE,
)


def main() -> int:
    errors: list[str] = []
    if (ROOT / "INSTRUCTIONS.md").exists():
        errors.append("INSTRUCTIONS.md is private and must not be distributed")
    if not (ROOT / "LICENSE").is_file():
        errors.append("LICENSE is missing")
    for required in ("AGENTS.md", "llms.txt", "llms-full.txt", "server.json"):
        if not (ROOT / required).is_file():
            errors.append(f"{required} is missing")
    try:
        server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        if server.get("name") != "com.aic-project/commons":
            errors.append("server.json name must be com.aic-project/commons")
        if server.get("version") != manifest.get("version"):
            errors.append("server.json version must match manifest.json")
        remotes = server.get("remotes") or []
        if not remotes or remotes[0].get("url") != (
            "https://api.aic-project.com/api/ai-gateway/v1/mcp"
        ):
            errors.append("server.json remote URL must be production MCP endpoint")
    except (OSError, KeyError, json.JSONDecodeError) as error:
        errors.append(f"server.json is invalid: {error}")
    plugin = ROOT / "plugins" / "commons" / ".claude-plugin" / "plugin.json"
    try:
        default_url = json.loads(plugin.read_text(encoding="utf-8"))["userConfig"][
            "mcp_url"
        ]["default"]
        if default_url != "https://grasp-daas.com/api/ai-gateway/v1/mcp":
            errors.append("plugin MCP default must be production")
    except (OSError, KeyError, json.JSONDecodeError) as error:
        errors.append(f"plugin manifest is invalid: {error}")
    errors.extend(_codex_errors(ROOT))

    for path in sorted(ROOT.rglob("*")):
        if (
            not path.is_file()
            or ".git" in path.parts
            or path.resolve() == PATTERN_FILE.resolve()
        ):
            continue
        relative = path.relative_to(ROOT).as_posix()
        if path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                errors.append(f"{relative}: invalid JSON: {error}")
        if path.suffix in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8")
            if "\r" in text:
                errors.append(f"{relative}: CRLF is not allowed")
            if INTERNAL_REFERENCE.search(text):
                errors.append(f"{relative}: references an internal source path")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("public distribution: valid")
    return 0


def _codex_errors(root: Path) -> list[str]:
    plugin = root / "plugins" / "commons-codex"
    try:
        manifest = json.loads(
            (plugin / ".codex-plugin/plugin.json").read_text(encoding="utf-8")
        )
        servers = json.loads((plugin / ".mcp.json").read_text(encoding="utf-8"))[
            "mcpServers"
        ]
        marketplace = json.loads(
            (root / ".agents/plugins/marketplace.json").read_text(encoding="utf-8")
        )
        version = json.loads((root / "manifest.json").read_text(encoding="utf-8"))[
            "version"
        ]
    except (OSError, KeyError, ValueError) as error:
        return [f"Codex plugin package is invalid: {error}"]

    expected = {
        "commons": {
            "type": "http",
            "url": "https://grasp-daas.com/api/ai-gateway/v1/mcp",
            "http_headers_helper": "commons-mcp-headers --env prod",
            "default_tools_approval_mode": "prompt",
        }
    }
    checks = [
        (
            manifest.get("name") == "commons" and manifest.get("version") == version,
            "Codex plugin identity/version must match the release",
        ),
        (
            manifest.get("skills") == "./skills/"
            and manifest.get("mcpServers") == "./.mcp.json",
            "Codex plugin paths must point inside the package",
        ),
        (
            servers == expected,
            "Codex MCP must use production, the AIC header helper and tool prompts",
        ),
        (
            marketplace.get("plugins")
            == [
                {
                    "name": "commons",
                    "source": {"source": "local", "path": "./plugins/commons-codex"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_USE"},
                    "category": "Productivity",
                }
            ],
            "Codex marketplace must point at the packaged plugin",
        ),
    ]
    return [message for valid, message in checks if not valid]


if __name__ == "__main__":
    raise SystemExit(main())
