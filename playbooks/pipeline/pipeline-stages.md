---
name: Pipeline stages
slug: pipeline-stages
domain: pipeline
description: What the bronze, silver and gold stages of a pipeline job each read, do and write, which dataset belongs to which stage, and how an empty or failed stage ends the job.
when_to_use: Use when the user asks what bronze, silver or gold means, which dataset belongs on which stage, where a stage's output is stored, or why a job stopped before gold.
prefer_skills: []
related_tools: [status, cat, ls, preview, query]
examples: []
---
# Pipeline stages

## Goal

A pipeline job always runs bronze, then silver, then gold. The stages are parts of one pipeline record, not separate config. None can be disabled, reordered or run alone, whatever started the job.

> Silver defines what a row means. Gold defines what a row does to dataset state.

## Stage map

|Stage|Reads from the pipeline|Does|Writes|
|---|---|---|---|
|Bronze|`bronze_id` (the source dataset and its linked service), the run's `load_mode`|Reads the source through its provider: everything on `snapshot`, from the stored checkpoint on `incremental`. Saves the checkpoint after a successful read|Source-shaped parquet under `datalake/bronze/<pipeline-uuid>/<job-uuid>/`|
|Silver|`transform.sql_query`, `transform.non_null_columns`|Runs one DuckDB `SELECT` over this run's bronze rows, named `bronze`. Stateless|Parquet under `datalake/silver/<pipeline-uuid>/<job-uuid>/`|
|Gold|`settings` of the `gold_id` dataset, the run's `publish_mode`|Merges the silver rows into the stored dataset by primary key: insert, update, no-op or delete|Parquet under `datalake/gold/<gold-dataset-uuid>/data/owner_id=<owner-uuid>/`|

`bronze_id` is the source dataset. `gold_id` is a `ds.resource.dataset.aic-gold` dataset. There is no silver dataset record.

## What each stage decides

|Stage|Decides|Never decides|
|---|---|---|
|Bronze|How much of the source is read, the checkpoint|Keys, history, published state|
|Silver|Column names, types, row filter, null checks|Joins, aggregates, `_valid_from` and `_valid_to`, anything about stored gold rows|
|Gold|Identity, ordering, deletes, history, partitions, upsert or replace|How the source is read|

## How a job ends

- Job status: `queued`, `running`, `completed`, `failed`. Stage status: `requested`, `dispatched`, `completed`, `failed`.
- Bronze reads no rows: bronze returns 204 with no artifact, the job completes, silver and gold do not run.
- Silver returns no rows: silver returns 204, the job completes, gold does not run and stored gold rows are untouched.
- A stage that fails while running fails the job. Later stages do not run.
- Job `result`: code `DS_JOB_COMPLETED` or `DS_JOB_FAILED`. `status_code` 204 means it ended on a no-data stage. 206 means bronze stopped on a source error after reading some rows; those rows went on to silver and gold and the checkpoint moved. On failure `details.errors` lists `"<stage>: <message>"`.

Read the job with `status /state/jobs/<job-uuid>` or `cat /state/jobs/<job-uuid>`. A finished job's `result.stages` holds, per stage, `status`, `attempt_no`, `artifact` and the stage's own `result`. The gold result's `details.publish.metrics` reports `rows_inserted`, `rows_updated`, `rows_closed`, `rows_noop`.

## Lifetime

|Layer|Keyed by|Lifetime|
|---|---|---|
|Bronze|Pipeline and job|Disposable. Each object is tagged `ttl=<bronze_retention_days>`|
|Silver|Pipeline and job|Disposable. Tagged `ttl=<silver_retention_days>`|
|Gold|Gold dataset and owner|Durable. Not keyed by pipeline, so deleting the pipeline record leaves the gold data in place|

Query one run's bronze or silver at `/datasets/<bronze|silver>/<pipeline-uuid>/<job-uuid>` and gold at `/datasets/gold/<gold-dataset-uuid>`.

## Playbooks

- `pipeline-silver-sql`
- `pipeline-gold-contract`
- `pipeline-load-and-publish`
- `pipeline-owner-retention`

## Pitfalls

- ds-config does not check the type of `gold_id` or `bronze_id`. A `gold_id` dataset without `primary_key_fields` and `history_mode` in its `settings` fails at the gold stage.
- Silver sees only this run's bronze rows. It cannot compare against earlier runs or gold.
- A no-data job is `completed`, not `failed`. Check the `status_code` before assuming gold was updated.
