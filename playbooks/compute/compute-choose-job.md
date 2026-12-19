---
name: Choose a compute block
slug: compute-choose-job
domain: compute
description: Decide whether a data job is a pipeline, a workflow or a clone, from what each block reads, writes and accepts per run.
when_to_use: Use when the user is unsure whether to build a pipeline, a workflow or a clone for a data job, or asks for one kind where another fits.
prefer_skills: []
related_tools: [ls, cat, write, run]
examples: []
---
# Choose a compute block

## Goal

Pipeline, workflow and clone are three different compute blocks. Pick one before writing config.

## Decision

|Need|Use|Why|
|---|---|---|
|Land one source as a durable, queryable gold dataset with keyed merges or history|Pipeline|Fixed stages bronze → silver → gold: one source dataset (`bronze_id`), one SQL `SELECT`, one `ds.resource.dataset.aic-gold` target (`gold_id`)|
|Several steps, several sources, branches, notifications|Workflow|A task graph: dependency edges order the tasks, `bindings` carry the data|
|Copy or sync one dataset into another with column renames and casts|Clone|`source_id` → `target_id`; `settings.conflict_policy` is `overwrite` or `delta`|

## Quick tests

- Primary-key merge, SCD2 history, or one gold dataset shared by several owners → pipeline. Gold write style is `publish_mode` (`upsert` or `replace`).
- "If X fails notify, else write Y", a join, a second source, or per-run parameters → workflow.
- "Keep B in sync with A" → clone. Write style is `conflict_policy`. The first `delta` run purges the target and loads every row.
- A clone or workflow cannot publish gold. Their runtimes install no provider for `aic-gold`, so that dataset cannot be a clone source or target or a task dataset (`provider-aic`). Only the pipeline gold stage writes it.
- A pipeline is not a task graph. Its silver step is one `SELECT` over one relation with no joins or aggregates.

## How the three differ

|Aspect|Pipeline|Workflow|Clone|
|---|---|---|---|
|Runtime|Two runtime profiles by id|Inline `settings`|Inline `settings`|
|Running jobs|One per pipeline; later fires queue|`max_concurrent_jobs` (1-100, default 1)|One per clone; later fires queue|
|Per-run payload|Only `strategy_policy` with `load_mode` and `publish_mode`|Any JSON|Ignored|
|Result|Gold dataset at `/datasets/gold/<gold-dataset-uuid>`|What its tasks write|Rows in the target dataset|

## Tools

- Config: `write /config/pipelines`, `write /config/workflows`, `write /config/clones`.
- Start: `run /config/<pipelines|workflows|clones>/<uuid>`.
- Results of any block: `status /state/jobs/<job-uuid>`. Finding one block's jobs: `ds-state`.

## Playbooks

- `pipeline`, then `pipeline-stages`, `pipeline-silver-sql`, `pipeline-gold-contract`, `pipeline-load-and-publish`, `pipeline-owner-retention`, `pipeline-triggers`
- `workflow`, then `workflow-bindings`, `workflow-run-conditions`, `workflow-context-references` and the task playbooks
- `clone`
- `compute-runtime`
