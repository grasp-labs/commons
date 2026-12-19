---
name: Runtime profiles and runtime settings
slug: compute-runtime
domain: compute
description: Executor, network mode, timeout, memory, cpu and retry for compute blocks, as runtime profiles referenced by a pipeline and as inline settings on a workflow or clone.
when_to_use: Use when the user asks about executor, network mode, vpn, timeout, memory, cpu, retry or runtime profiles on a pipeline, workflow or clone, or a config write fails on one of those fields.
prefer_skills: []
related_tools: [write, schema, cat]
examples: [playbook/compute/examples/compute-runtime.json]
---
# Runtime profiles and runtime settings

## Goal

Runtime is where and how long a job runs: executor, network, timeout, memory, retry. A pipeline points at two runtime profiles by id. A workflow and a clone carry the same knobs inline in `settings`.

## Pipeline: runtime profiles

A pipeline record requires both ids:

|Id|Used when|
|---|---|
|`snapshot_profile_id`|the run's `load_mode` resolves to `snapshot`|
|`incremental_profile_id`|the run's `load_mode` resolves to `incremental`|

- The resolved profile governs all three stages of that run. A run whose profile is missing or has no `memory_mb` fails with status 400 before bronze starts.
- A profile is the tenant's own or one published by the platform.
- The profile is read when the run is requested, so an edit applies to the next run of every pipeline that references it. To change one pipeline, create a new profile and repoint that pipeline.
- A profile that a pipeline references cannot be deleted.
- A profile holds no schema, key or `publish_mode`.

Profile fields are flat. Example: `playbook/compute/examples/compute-runtime.json`.

|Field|Rule|Default|
|---|---|---|
|`name`, `status`|Required| |
|`executor`|`lambda` or `fargate`|`lambda`|
|`network_mode`|`public`, `nat`, `vpn`, `static_ip`|`public`|
|`timeout`|Seconds, at least 1; at most 900 on `lambda`|900|
|`memory_mb`|On `lambda`: 256, 512, 1024, 2048, 4096, 8192, 10240|4096|
|`cpu`|On `lambda` fixed by `memory_mb`: 256→128, 512→256, 1024→512, 2048→1024, 4096→2048, 8192→4096, 10240→6144; filled when omitted. On `fargate` required and checked against `memory_mb`|by memory|
|`retry_max_attempts`|At least 1|3|
|`retry_backoff_seconds`|At least 1|1|
|`issuer`|`public` publishes the profile; platform tenant only| |

Network per stage: bronze, the stage that reads the source, receives the profile as authored. For silver and gold the router sets the network to `public`, whatever the profile says. For a source behind a VPN the pipeline also stores `vpn_connection_id`, the id of a `/config/vpn-connections` record.

Create a profile with `write /config/runtime-profiles`.

## Workflow and clone: inline settings

These live in `settings` on `/config/workflows` and `/config/clones`. `schema /config/workflows` returns the workflow shape.

|Field|Workflow|Clone|
|---|---|---|
|`executor`|Required: `lambda` or `fargate`|Optional: `lambda` (default) or `fargate`|
|`network.mode`|Required: `public`, `nat`, `vpn`, `static_ip`; with `fargate` only `nat` or `static_ip`|Required: `public`, `nat`, `vpn`, `static_ip`|
|`timeout`|Required, seconds; at most 900 on `lambda`, 86400 on `fargate`|Not a clone setting|
|`retry`|Optional `max_attempts`, `backoff_seconds`, each 0 or more|Required: `max_attempts` 0-100, `backoff_seconds` 0-10800|
|Running jobs|`max_concurrent_jobs` 1-100, default 1; `null` is rejected|One per clone; later fires queue|

A clone stores `vpn_connection_id` beside `settings`. How retries are spent is in `workflow` and `clone`.

## Pitfalls

|Symptom|Cause|
|---|---|
|Profile saved with default network or retry|Nested `network.mode` or `retry.max_attempts` was sent. Unknown keys are ignored; use `network_mode`, `retry_max_attempts`, `retry_backoff_seconds`|
|`cpu` rejected on a `lambda` profile|It must equal the value paired with `memory_mb`; omit it|
|`timeout` rejected|Over 900 on `lambda`|
|`executor` rejected|Only `lambda` and `fargate` are accepted|
|Workflow `network.mode` rejected|`fargate` accepts only `nat` or `static_ip`|
|Bronze fails with 422 `Missing required runtime policy field`|The bronze stage did not accept the profile shape. Not fixable in the profile; escalate|

## Playbooks

- `pipeline-load-and-publish` for how `load_mode` is resolved
- `workflow`, `clone`
