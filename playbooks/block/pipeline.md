---
name: Pipeline compute block (Prism datalakehouse)
slug: pipeline
domain: block
description: Configure, run and query a Prism pipeline that lands one source dataset through bronze, silver and gold layers, with snapshot or incremental loads and upsert or replace publishing.
when_to_use: Use when a source must become a governed, queryable gold dataset with history or keyed merges, or when debugging a pipeline job, a stage failure, or a checkpoint that skipped or repeated rows.
prefer_skills: []
related_tools: [write, run, status, ls, cat, query, preview]
examples: [playbook/block/examples/pipeline.json]
---
# Pipeline compute block

A pipeline moves one source dataset through three job stages: **bronze** reads the source into raw parquet, **silver** runs one SQL `SELECT` over it, **gold** merges the result into a curated, queryable gold dataset. Use a workflow for multi-source logic, a clone for a plain copy (`compute-choose-job`).

## Record

Write the record with `write /config/pipelines`. Full example: `playbook/block/examples/pipeline.json`.

|Field|Rule|
|---|---|
|`name`, `status`|Required|
|`owner_id`|The owner whose gold partition this pipeline writes|
|`bronze_id`|The source dataset|
|`gold_id`|A `ds.resource.dataset.aic-gold` dataset. Its `settings` hold key, history, ordering, delete and publish rules|
|`snapshot_profile_id`, `incremental_profile_id`|Runtime profiles; the run's load mode picks one|
|`transform`|`sql_query` and `non_null_columns`|
|`settings`|`strategy_policy.defaults.load_mode`: `snapshot` or `incremental` (default). `artifact_policy`: bronze and silver retention. Optional `notify` `{email, on_failure, on_success}`; at least one flag must be true|
|`vpn_connection_id`|Optional|

## Steps

1. Create what the record points at: the source and gold datasets (`write /config/datasets`), the owner (`write /config/owners`) and two runtime profiles (`write /config/runtime-profiles`).
2. `write /config/pipelines`.
3. Start it: `run /config/pipelines/<uuid>`, optionally with a `payload`. For a schedule, `write /config/schedules`, then `write /config/maps/pipeline-schedules`. For a webhook, `write /config/maps/pipeline-events`.
4. Follow the job: `status /state/jobs/<job-uuid>`; `ls /state/jobs/<job-uuid>/stages` and `cat` one stage for its result.
5. Read the data: `query` and `preview` on `/datasets/gold/<gold-dataset-uuid>` (in SQL: `gold."<uuid>"`) and on one run's `/datasets/<bronze|silver>/<pipeline-uuid>/<job-uuid>`.

## Rules

- Silver is one `SELECT ... FROM bronze [AS b] [WHERE ...]` on DuckDB: no joins, aggregates, `DISTINCT`, `ORDER BY` or `LIMIT`. Every expression except a bare column needs `AS`. A null in a `non_null_columns` output fails the run.
- The gold dataset needs `primary_key_fields` and `history_mode` (`scd2` or `none`). Under `upsert`, a run that changes key, history, columns or types is rejected.
- `snapshot` reads the full source. `incremental` resumes from the stored checkpoint and needs a provider that supports checkpoints. Bronze saves the checkpoint after every successful read, snapshot and empty reads included.
- `upsert` merges by primary key. `replace` rebuilds this owner's data from the run's rows; with `incremental` it drops every row outside the window.
- A run payload is `{"strategy_policy": {"load_mode": "...", "publish_mode": "..."}}` and must carry both keys. Schedule and event mappings store the same object in `settings`.
- One job runs per pipeline; later fires queue. A stage that fails while running fails the job. If bronze or silver produces no rows, the job completes and gold is untouched.

## Playbooks

- `pipeline-stages`: what each stage does, job and stage status, lifetimes
- `pipeline-silver-sql`: accepted and rejected SQL
- `pipeline-gold-contract`: gold dataset settings, merge rules, SCD2, contract changes
- `pipeline-load-and-publish`: modes, per-run override, checkpoint
- `pipeline-owner-retention`: owners, partitions, retention, deleting a pipeline
- `pipeline-triggers`: manual, schedule and webhook starts, queueing
- `compute-runtime`: runtime profiles. `provider-aic`: the gold dataset type

## Pitfalls

|Symptom|Cause|
|---|---|
|Incremental run repeats rows|The previous read failed, so the checkpoint was not saved|
|Incremental run misses rows|A snapshot run moved the checkpoint, or a run failed after bronze had saved it|
|`non_null_columns absent from query result`|Name the output column, not the bronze column|
|Gold rows disappeared|`replace` was used with `incremental`|
|Rows never updated|`ordering_field` not increasing at source|
|Bronze fails on `runtime_policy`|The runtime profile shape is not accepted; escalate|
