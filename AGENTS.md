# AGENTS.md

Guidance for coding agents and MCP clients working with **AI Commons**.

## Platform endpoints

- **Website:** https://www.aic-project.com
- **MCP server (Streamable HTTP):** `https://api.aic-project.com/api/ai-gateway/v1/mcp`
- **OAuth 2.1 issuer:** `https://auth.grasp-daas.com`
- **Protected-resource metadata (RFC 9728):** `https://api.aic-project.com/.well-known/oauth-protected-resource/api/ai-gateway/v1/mcp`
- **MCP registry manifest:** `server.json`
- **LLM index:** `llms.txt` and `llms-full.txt`

## Safety rules

- Read `skills/commons-safety/SKILL.md` before calling Commons tools or APIs.
- Never print, commit, or place tenant credentials, JWTs, or raw tenant rows in prompts unless the user explicitly allows it.
- Treat writes, public publications, and destructive actions as explicit approval boundaries.

## Installing skills

- **Claude Code:** `claude plugin marketplace add grasp-labs/commons && claude plugin install commons@commons`
- **Cursor:** `python3 install.py cursor` (add `--project <path>` for one repo)
- **Codex:** `python3 install.py codex` (add `--project <path>` for one repo)

## Repository layout

- `skills/` — Portable agent skills (`SKILL.md` per service and workflow).
- `playbooks/` — Tool, service, provider, and compute-block playbooks with examples.
- `courses/` — Structured onboarding course sources.
- `book/ai-commons.pdf` — Book of Commons.
- `news/` and `NEWS.md` — Reviewed platform announcements.

## Available skills

- [`commons`](skills/commons/SKILL.md) — Entry point for AI Commons (Grasp DaaS). Platform map, environments, login and tokens, Commons MCP setup, error codes, and which commons-* skill to load next. Use for any Commons question or task, or when Commons MCP tools fail to connect.
- [`commons-ai-gateway`](skills/commons-ai-gateway/SKILL.md) — ds-ai-gateway, the Commons AI control plane. OpenAI and Anthropic compatible model endpoints on Bedrock and Vertex, the MCP server, tenant LLM profiles, tool grants, approvals, guardrails, external MCP servers, platform skills and playbooks. Use when calling models through Commons, configuring AI policy, connecting MCP clients or registering MCP servers.
- [`commons-clone`](skills/commons-clone/SKILL.md) — Build, run and debug Commons clones. Source and target datasets, conflict policies (overwrite/delta), mappings, batching, triggers, and job status. Use when copying provider-backed data between datasets outside a medallion pipeline, or when a clone run fails.
- [`commons-config`](skills/commons-config/SKILL.md) — ds-config, the Commons source of truth. Resources, list and filter conventions, create and update semantics, linked services, datasets, compute blocks, schedules, events, maps, runtime profiles and LLM policy, plus change events. Use when reading or changing any tenant configuration or scheduling a block.
- [`commons-copilot-agent`](skills/commons-copilot-agent/SKILL.md) — Build a Microsoft Copilot Studio agent that uses the governed AI Commons MCP server to query DS-Fetch data, inspect images in DS File, or extract exact text from PDFs. Use when designing, connecting, granting or testing a Copilot agent against Commons.
- [`commons-datalake`](skills/commons-datalake/SKILL.md) — Build a Commons medallion datalake (pipeline). Linked service, bronze dataset, aic-gold Facet, Prism/pipeline with silver SQL, runtime profiles, triggers, and querying gold. Use when ingesting a source into queryable tables, creating or changing a pipeline/Prism, or explaining bronze → silver → gold.
- [`commons-fetch`](skills/commons-fetch/SKILL.md) — ds-fetch, read-only SQL (DuckDB) over the Commons datalake. Find datasets, name gold, silver and bronze tables, write efficient aggregate queries, and respect limits. Use for any data question against a tenant's lake, via the query tool or the REST API.
- [`commons-file`](skills/commons-file/SKILL.md) — ds-file on Commons. Upload, version, tag, search, download and share files and documents, and read PDFs, images, audio and video with the media tools. Use when storing or reading any file, document or generated artifact on Commons.
- [`commons-iam`](skills/commons-iam/SKILL.md) — ds-iam authorization on Commons. Policies, actions, CRNs, wildcards, the aic tenant placeholder, conditions, groups, members, bindings, managed policies, and debugging 403. Use when granting or checking access, writing a policy, or a call fails with 403.
- [`commons-ingress`](skills/commons-ingress/SKILL.md) — ds-ingress webhooks on Commons. Set up a config event so a sender can start blocks, with the signing secret in vault. Use when setting up, testing or debugging webhook-triggered runs.
- [`commons-knowledge-graph`](skills/commons-knowledge-graph/SKILL.md) — ds-knowledge-graph on Commons. Typed nodes, edges and evidence, hybrid keyword and vector search, RAG retrieval with hop expansion, and how playbooks are indexed. Use when modelling entities, searching knowledge, adding citations or retrieving context for an answer.
- [`commons-message`](skills/commons-message/SKILL.md) — ds-message, the on-demand trigger on Commons. Run a workflow, pipeline or clone now with an optional payload, pick the right topic, and track the resulting job. Use when the user wants to start, re-run or test a compute block.
- [`commons-provider`](skills/commons-provider/SKILL.md) — Author and verify Commons resource providers. Bootstrap from ds-common-python-template, then implement the hard linked-service and dataset contracts from ds-resource-plugin-py-lib. Covers resource.yaml, ds.providers/ds.protocols entry points, schema alignment, and clone/pipeline method needs. Use when creating or changing a ds-provider-* or ds-protocol-* library, or when a compute block fails on a backend plugin.
- [`commons-publish`](skills/commons-publish/SKILL.md) — Publish content to Commons. Playbooks (ds-file plus KG node), courses (BFF /api/web-api/courses), books (ds-file book/ prefix), public site pages (content/site, replacing the Site CMS) and legal policy versions (content/policies), privately or public via safe aic content plan/apply. Use when writing, uploading, updating or making public a playbook, course, book, public site page, or terms, privacy or cookie policy.
- [`commons-safety`](skills/commons-safety/SKILL.md) — Data safety for coding agents using AI Commons. Least-privilege IAM, explicit tool approvals, AI profiles, model routing, keeping PII and secrets out of model context, Claude Code's optional plugin guard, and leak response. Use before any agent touches tenant data or other sensitive material.
- [`commons-state`](skills/commons-state/SKILL.md) — ds-state on Commons. Compute-block job status, pipeline stages, run statistics, and tenant key/value state with TTL. Use when following or debugging a run, listing recent jobs, or storing small state such as checkpoints and flags.
- [`commons-talk-to-data`](skills/commons-talk-to-data/SKILL.md) — Answer natural-language questions over governed Commons datasets with preview, text_to_sql and query. Use when building a conversational data agent, validating generated SQL, or explaining how Commons lets users talk to data.
- [`commons-tools`](skills/commons-tools/SKILL.md) — The 22 Commons tools (ls, find, cat, info, grep, schema, write, rm, run, status, preview, query, text_to_sql, plot, report, export, inspect, extract, transcribe, frames, generate_image, websearch) with their inputs, path model and proven call sequences. Use whenever calling Commons MCP tools or choosing between a tool and a REST call.
- [`commons-vault`](skills/commons-vault/SKILL.md) — ds-vault secrets on Commons. Create, rotate and reference secrets without exposing values, secret references in linked services, events and MCP servers. Use whenever a credential, API key, token or password is involved.
- [`commons-workflow`](skills/commons-workflow/SKILL.md) — Build, run and debug Commons workflows. Workflow settings, task types, bindings, dependencies, triggers, and local prototyping with ds-workflow-manager. Use when creating or editing a workflow or task, wiring a DAG, or when a workflow run fails.
