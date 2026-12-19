---
name: Pipeline owner and retention
slug: pipeline-owner-retention
domain: pipeline
description: How a pipeline's owner_id becomes the owner partition of the gold dataset, how partition_keys relate to it, what artifact_policy retention does to bronze and silver files, and what remains when a pipeline is deleted.
when_to_use: Use when the user asks about owner_id on a pipeline, several owners in one gold dataset, partition keys, bronze or silver retention, ttl, or what survives a pipeline delete.
prefer_skills: []
related_tools: [write, ls, cat, query]
examples: []
---
# Pipeline owner and retention

## Goal

Know which owner a run writes for, how long the intermediate files are kept, and what is left when the pipeline record is removed.

## Owner

- `owner_id` on the pipeline is the id of an owner record. Create one with `write /config/owners`: `name`, `status` and `type` are required; `settings` and `external_id` are optional.
- A run started for that pipeline carries the owner, and gold writes under `owner_id=<owner-uuid>` in the gold dataset. This is the first partition level of every gold dataset.
- Rows are isolated per owner: merges, the stored contract and `replace` each act on one owner's data only.
- Several pipelines may share one `gold_id`. With different owners each writes its own partition. To add an owner to a gold dataset, create another pipeline with that `owner_id` and the same `gold_id`; the dataset itself does not change.
- Two pipelines with the same owner and the same `gold_id` write the same partition and merge by key.
- The owner is not a column in the gold files. It is a path segment, and `query` on `/datasets/gold/<gold-dataset-uuid>` returns it as the column `owner_id`. Filter on it to read one owner.
- An owner that a pipeline references cannot be deleted.

## Partition keys

`partition_keys` on the gold dataset are extra levels below the owner: `owner_id=<owner-uuid>/<key>=<value>/`.

- Do not list `owner_id`. Gold adds it itself.
- A partition key cannot also be in `primary_key_fields`; the gold stage fails.
- The key columns must be in the silver output.
- Partitions are the only columns lake access can be restricted by
  (`ds-fetch`): a grant pins `owner_id=<owner>` or `resource.path[3]`, the
  first key. Put the access attribute (company, cost centre, department)
  first, and never reorder keys once data exists: old files keep the old
  layout, so path rules and denies stop matching.
- A null key is stored as `<key>=__HIVE_DEFAULT_PARTITION__`; grant it on
  purpose or nobody sees those rows.

## Zones

> Bronze and silver are per-run and disposable. Gold is the published dataset, keyed by dataset id, not pipeline id.

|Zone|Location in the tenant bucket|Lifetime|
|---|---|---|
|Bronze|`datalake/bronze/<pipeline-uuid>/<job-uuid>/`|Source-shaped parquet of one run. Tagged `ttl=<bronze_retention_days>`|
|Silver|`datalake/silver/<pipeline-uuid>/<job-uuid>/`|Output of the silver `SELECT` for one run, read by gold. Tagged `ttl=<silver_retention_days>`|
|Gold|`datalake/gold/<gold-dataset-uuid>/data/owner_id=<owner-uuid>/`|Durable|

`ls /datasets` browses what exists. One run's files: `/datasets/<bronze|silver>/<pipeline-uuid>/<job-uuid>`.

## Retention

`settings.artifact_policy` on the pipeline:

|Field|Values|Default|
|---|---|---|
|`bronze_retention_days`|`7d`, `14d`, `30d`, `90d`, `180d`, `365d`, `730d`, `1095d`, `1460d`, `1825d`, `2190d`, `2555d`, `2920d`, `3285d`|`180d`|
|`silver_retention_days`|same list|`180d`|

- The value is a string with the `d` suffix. A day count that is not in the list is rejected.
- Each stage writes the value as the object tag `ttl` on the files it stores.
- Retention covers bronze and silver only. Gold has no retention setting.

## Checkpoints

The incremental checkpoint is stored outside the bronze files, per pipeline and source dataset. Expired bronze files do not reset it, and a new pipeline on the same source starts without one.

## Deleting a pipeline

- Deleting the pipeline record does not touch gold data: it is stored under the gold dataset id.
- The gold dataset, the source dataset, the owner, both runtime profiles and the VPN connection cannot be deleted while a pipeline references them. Delete the pipeline first.
- A new pipeline can point at the same `gold_id`. With the same owner it continues the stored data, and the stored contract still applies: same key, same `history_mode`, same columns and types (`pipeline-gold-contract`).

## Pitfalls

- A query on a gold dataset reads the files of every owner in it as one table. Filter on `owner_id`, and give every owner the same columns and types.
- Changing a pipeline's `owner_id` does not move data. Later runs write a new owner partition and the old one stays as it was.
- Short silver retention does not affect gold; gold has already copied the rows.
