# Coding agent integrations

## Codex plugin

The Commons plugin bundles the portable service/tool skills and an authenticated
production MCP connection. It uses the supported Codex compatibility manifest
`.codex-plugin/plugin.json`, `.mcp.json`, and a native marketplace catalog at
`.agents/plugins/marketplace.json`. Shared skills are copied during the build;
there is one authored skill source. The existing Claude package stays separate.

Prerequisites: a local Codex client with `plugin` commands and HTTP MCP header
helper support, and an installed AIC CLI that provides `aic` and
`commons-mcp-headers` on the client's `PATH`. Ask the platform team for the AIC
CLI. Run setup in your own terminal:

```bash
aic login --env prod
python3 install.py codex --plugin
```

The installer registers this local marketplace and installs `commons@commons`
through `codex plugin marketplace add` and `codex plugin add`. Keep the checkout
available for marketplace refreshes. Plugin installation is user-scoped;
`--plugin --project` is rejected. Normal `python3 install.py codex` continues to
install skills only, without adding MCP or plugins. Avoid installing both copies
of the same skills. Remove any previously installed Commons skills you no longer
want using your client's supported skill management.

Restart the client after installing or updating. Check `/mcp` in the Codex UI
for the Commons connection. Manage the package with `codex plugin list`,
`codex plugin marketplace list`, and `codex plugin remove commons@commons`.
For a local package update, rebuild or refresh the checkout, then run the
installer again and restart the client. No public directory submission or
workspace-wide deployment is performed by this installer.

Authentication runs inside the client's `http_headers_helper`. The helper
reuses the existing AIC authentication/session refresh implementation, validates
the selected environment, and returns the Authorization header to the MCP
transport. Codex refreshes helper headers after an authentication failure as
documented by its MCP client. Sign in again in your own terminal if the session
cannot be refreshed. The package contains no credentials and creates no token
configuration file. Never run the header helper in a conversation, paste its
output, read session caches, or export a token into the agent's shell for setup.
The helper protocol emits credentials and is for the client process only.

The packaged connection selects production and prompts for every tool. To work
against development, disable the production plugin in your trusted project's
`.codex/config.toml` and add an explicit development connection:

```toml
[plugins."commons@commons"]
enabled = false

[mcp_servers.commons_dev]
url = "https://grasp-daas.com/api/ai-gateway-dev/v1/mcp"
http_headers_helper = "commons-mcp-headers --env dev"
default_tools_approval_mode = "prompt"
```

Run `aic login --env dev` in your own terminal and restart the client. Keep the
URL and helper environment paired. Header helpers require local execution;
remote executors and hosted web sessions are outside this integration's scope.
The AIC executable, its dependencies, and its session must exist on the machine
that runs the helper.

Claude's `headersHelper`, `userConfig`, `PreToolUse` hooks and `data_access`
setting are not transplanted into this package. There is no equivalent local
Commons safety hook here. Prompts, skill text, tool approvals and heuristic
hooks are not an authoritative data-access boundary. IAM, tenant policy and
gateway enforcement must authorize access and changes. A process running as
the same OS user may still be able to read that user's credential storage;
the helper does not provide OS-level isolation.

## T3 Code

T3 exposes skills and MCP through its selected provider and environment. Its
published composer guide says to restart the agent session after changing
skills, plugins or MCP servers. Use **Restart agent session** from the command
palette; the next message starts the provider with the refreshed setup.

For a Codex provider, configure the supported Codex package or MCP connection
on the environment machine using that provider account's documented setup.
The AIC helper must resolve on that machine's provider `PATH`. Accounts or
remote environments can have different homes and credentials. Confirm Commons
is present in the provider's tool list before using it; a skill appearing in the
composer alone does not establish MCP connectivity. Cursor can continue using
the portable skills installer and its existing MCP setup.

No independent T3 plugin manifest or repository-install contract was verified.
This release supplies no invented T3 manifest, installer target, or edits to
T3's internal settings. Availability of this local Codex package inside a
particular T3 provider session remains unverified; a separate T3 plugin is not
claimed. T3's own MCP server lets other clients control T3 and is a different
integration direction from giving a T3 provider access to Commons.

## Verification sources

Checked 2026-11-20 against installed `codex-cli 0.169.0` (`plugin --help`,
`plugin marketplace add --help`, `plugin add --help`, and offline configuration
parsing). These establish the local CLI surface, not end-to-end account access.

- [OpenAI plugin packaging and marketplace format](https://developers.openai.com/plugins/build/plugins)
- [OpenAI MCP configuration, header helpers and approval modes](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
- [OpenAI plugin loader](https://github.com/openai/codex/blob/main/codex-rs/core-plugins/src/loader.rs)
- [T3 commands, skills and session restart](https://github.com/pingdotgg/t3code/blob/main/docs/user/composer.md)
- [T3 Codex provider](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-codex.md)

Offline package, installer and helper tests use fixtures only. No client account
installation, authenticated MCP call, inference, or T3 account change is part
of this verification.
