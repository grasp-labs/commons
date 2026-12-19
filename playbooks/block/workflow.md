---
name: Workflow compute block
slug: workflow
domain: block
description: Author and run a workflow end to end - workflow, tasks, dependency edges, bindings, variables, triggers, retries, and job status.
when_to_use: Use when building, wiring, triggering or debugging a workflow (a DAG of tasks over datasets), or deciding how a workflow should start and pass runtime values.
prefer_skills: []
related_tools: [write, run, status, info, ls, cat, find]
examples: [playbook/block/examples/workflow.json, playbook/block/examples/workflow-webhook-intake.json, playbook/block/examples/workflow-fan-out.json, playbook/block/examples/workflow-monthly-report.json]
---
# Workflow compute block

A workflow is a DAG of registry tasks run as one job by the workflow manager. When a task runs and what data it gets are separate; the runtime never infers an input from an upstream task. Full payloads: `playbook/block/examples/workflow.json`, `workflow-webhook-intake.json`, `workflow-fan-out.json`, `workflow-monthly-report.json`.

|Edge|Written as|Intent|
|---|---|---|
|Control|Dependency row|When the task may run. No data moves.|
|Data|`bindings` on the task|The only way a port receives a value.|

## Authoring order

1. `write /config/workflows` with `name`, `status`, `settings`. Required settings: `timeout` (≥1; max 900 on `lambda`, 86400 on `fargate`), `notify`, `compute_engine: pandas`, `executor` (`lambda`|`fargate`), `network.mode` (`public`|`nat`|`vpn`|`static_ip`; `fargate` only `nat`|`static_ip`), `variables` (object). Optional `retry` {`max_attempts`, `backoff_seconds`}, `max_concurrent_jobs` 1-100 (default 1).
2. `write /config/workflows/<uuid>/tasks` per task: `name`, `status`, `type`, `version` (`1.0.0`), `settings`, `condition` and `severity` (both required), `bindings`, plus `dataset_id` for IO tasks.
3. `write /config/maps/workflow-task-dependencies` per edge: `workflow_task_id` waits on `dependency_id`.
4. `info /config/workflows/<uuid>` to review it before the first `run`.

Config does not check `type`, `version` or task `settings`; an unknown `(type, version)` or bad settings fails the whole job at start, before any task runs.

## Author rules

- Prefer registry tasks. The sql-query and python tasks are the escape hatches.
- IO tasks need an existing dataset (`dataset_id`) on an existing linked service.
- A bound producer must be an ancestor, direct or through a chain. A binding adds no row, unchecked at write time. No path fails with `Producer task run info not found`. Do not bind a skipped, unselected, or breakpoint task.
- `condition` reads the status of the direct upstream tasks only: `all-success`, `any-success`, `all-failure`, `any-failure`, `all-done`, `always`. Not met → `skipped`, which fails `all-success` downstream.
- `severity`: the job fails if any `critical` task fails; `minor` failures are tolerated.
- Placeholders are whole-string values in task settings: `#/variables/<name>`, `#/tasks/<uuid>/success/$.…`, `@{fn, args}`. A missing path fails the task. `payload` is the trigger body (`run` payload or webhook body).
- Dataset incremental checkpoints are not persisted between runs, so every read starts fresh. Drive windows with variables in IO task `settings.overrides`, e.g. `"from": "#/variables/payload/$.from"`.

## Playbooks

Open one when its topic blocks you.

- Wiring: `workflow-bindings` (sources, ports, `entry`), `workflow-run-conditions` (condition, severity, failure paths), `workflow-context-references` (`#/`, `$.`, `@{…}`)
- Patterns: `workflow-no-data-guard`, `workflow-collapse-chains-into-sql`
- Tasks: `workflow-io`, `workflow-columns`, `workflow-rows`, `workflow-combine`, `workflow-python`, `workflow-control`, `workflow-functional`
- Sources: the `protocol-*` and `provider-*` playbooks
- Workflow, pipeline or clone: `compute-choose-job`. Executor and network: `compute-runtime`

## Triggers

- `run /config/workflows/<uuid>` (optional `payload`): manual, one job per fire.
- Schedule: `write /config/schedules` with exactly one of `cron` (5-field) or `rate` (`rate(1 hour|day|week|month|year)`), then `write /config/maps/workflow-schedules` {`workflow_id`, `schedule_id`}. Only `active` workflows and schedules fire; cron is matched in UTC and `timezone`, `start_at`, `end_at` do not gate dispatch.
- Event: `write /config/events` (`type: webhook`) plus `/config/maps/workflow-events`. The body arrives as `payload`. Setup: `event`.

## Execution and status

- The dispatcher queues per workflow and runs at most `max_concurrent_jobs` at once; extra fires wait in `queued`.
- `retry.max_attempts` = extra attempts after a failed job, each a new job with the same `request_id`. They start immediately (`backoff_seconds` is ignored) and without the original `payload`.
- `settings.timeout` bounds the job; a task `settings.timeout` bounds one task.
- Track with `status /state/jobs/<id>`; `cat` it for per-task results and `details.errors`.

## Pitfalls

|Symptom|Cause|
|---|---|
|`Producer task run info not found`|No path to the producer, or the producer stored no run|
|`Pipeline scheduling made no progress`|Dependency cycle|
|Edge silently ignored|Dependency points at a task of another workflow|
|Failure email never arrives|Config stores `notify.email`, the manager reads `notify.emails`; use an email task|
|Schedule never fires|Workflow or schedule not `active`, or cron written for local time|
