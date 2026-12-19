---
name: Pipeline triggers
slug: pipeline-triggers
domain: pipeline
description: How a pipeline job is started manually with run, by a schedule mapping or by an event mapping, which strategy_policy each start carries, and how fires queue.
when_to_use: Use when the user asks how a pipeline starts (schedule, manual or webhook), whether a trigger skips a stage, or why a scheduled pipeline did not fire.
prefer_skills: []
related_tools: [run, status, ls, write, cat]
examples: [playbook/pipeline/examples/pipeline-triggers.json]
---
# Pipeline triggers

## Goal

Manual, schedule and webhook starts all run the same job: bronze, then silver, then gold. No trigger skips, disables or reorders a stage. A webhook does not turn the pipeline into a one-stage ingest.

## Triggers

|Trigger|What starts the job|Where its strategy is authored|
|---|---|---|
|Manual|`run /config/pipelines/<uuid>` with a mapped `owner_id`, a publish to ds-message on the pipeline's topic|Optional payload `{"strategy_policy": {...}}`; without it the stored modes apply|
|Schedule|A `/config/maps/pipeline-schedules` row|`settings.strategy_policy` on the row; ds-config queues each scheduled job with it|
|Webhook|A `/config/maps/pipeline-events` row|`settings.strategy_policy` on the row|

Modes and their order: `pipeline-load-and-publish`.

## Manual

- The pipeline needs a `topic_id`. The pipeline topic is `ds.pipeline..job.requested.v2`.
- `run /config/pipelines/<uuid>` with `owner_id` and optional `payload`. The owner must be mapped to the pipeline in `/config/maps/pipeline-owners`, and the caller needs `config:getPipeline` on the pipeline and `config:getOwner` on the owner. See `run`.
- Without the tool: `POST /api/message/v1/message/<topic>/` with `{"id": "<pipeline uuid>", "owner_id": "<owner uuid>", "payload": {...}}`. Body: `playbook/pipeline/examples/pipeline-load-and-publish.json`. See `ds-message`.
- Every publish is a new job. Do not publish again because the job is not visible yet.

## Schedule

1. `write /config/schedules` with exactly one of `cron` (5 fields) or `rate` (`rate(1 hour|day|week|month|year)`), as in `workflow`.
2. `write /config/maps/pipeline-schedules`. Payload: `playbook/pipeline/examples/pipeline-triggers.json`.

|Field|Rule|
|---|---|
|`pipeline_id`, `schedule_id`|Required|
|`settings.strategy_policy.load_mode`|Required: `snapshot` or `incremental`|
|`settings.strategy_policy.publish_mode`|Required: `upsert` or `replace`|
|`owner_id`|Optional|

- A row fires only when the pipeline and the schedule are both `active` and the pipeline has a `topic_id`.
- Cron is matched per minute in UTC.
- At most one job is queued per pipeline per minute. Two schedules that match the same minute start one job.

## Webhook

- `write /config/maps/pipeline-events` with `{pipeline_id, event_id, settings}`, the same `settings` rule as a schedule mapping. The event, its secret and its URL: `event`.
- A webhook is only a trigger. Bronze reads the source dataset (`bronze_id`); the request body is not loaded into bronze.

## Queueing and retries

- One job runs per pipeline. A start that arrives while a job is running is stored as `queued` and begins when the running job ends.
- A stage is retried only when dispatching it fails with a transient error (429 or 5xx). A stage that fails while running fails the job.
- Follow a job with `status /state/jobs/<job-uuid>`. Finding one pipeline's jobs: `ds-state`.

## Pitfalls

|Symptom|Cause|
|---|---|
|Schedule never fires|Pipeline or schedule not `active`, no `topic_id`, or cron written for local time|
|Mapping rejected on `settings.strategy_policy`|One of the two modes is missing or misspelled|
|Second manual start seems ignored|It is `queued` behind the running job|
|Webhook data is not in gold|The body is not ingested; the source dataset is read|
