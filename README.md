# Commons

Official AI Commons material for people and coding agents.

## Claude Code

```bash
claude plugin marketplace add grasp-labs/commons
claude plugin install commons@commons
```

The Claude plugin includes the Commons skills, MCP connection, authentication
helper and safety hook.

## Codex plugin

With the AIC CLI installed and available on your client's PATH, run in your own
terminal:

```bash
aic login --env prod
python3 install.py codex --plugin
```

This installs a native Codex plugin with the shared skills and authenticated
production Commons MCP access. See [integration setup](INTEGRATIONS.md) for
prerequisites, development configuration, updates and T3 support limits.

## Portable Cursor and Codex skills

Clone this repository, then install the portable skills:

```bash
python3 install.py cursor
python3 install.py codex
```

Use `--project <path>` to install into one project instead of your user profile.

## Agent and LLM discovery

- `AGENTS.md` — Orientation, endpoints, and safety rules for Codex, Cursor, Gemini CLI, and other coding agents
- `llms.txt` — Concise platform, service, tool, skill, playbook, and course index
- `llms-full.txt` — Complete single-file text reference for LLM ingestion
- `server.json` — Official MCP Registry manifest for `https://api.aic-project.com/api/ai-gateway/v1/mcp`

## What's new

See [NEWS.md](NEWS.md) for reviewed platform announcements. Preview features
are labelled explicitly and link back to their service guidance.

## Learning material

- `book/ai-commons.pdf` — Book of Commons
- `courses/` — Course sources and course manifests
- `playbooks/` — Authored guidance published for Commons gateway models

Examples and helpers target production unless they explicitly select another
environment. Writes still require valid credentials, IAM permission, and
explicit approval.

This repository is generated from governed AI Commons sources. Pull requests
are not merged here; report content issues to the platform team. Report
security issues as described in `SECURITY.md`.

Copyright © 2026 AI Commons. Proprietary; see `LICENSE`.
