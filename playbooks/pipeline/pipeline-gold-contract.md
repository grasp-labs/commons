---
name: Pipeline gold contract
slug: pipeline-gold-contract
domain: pipeline
description: The settings of a ds.resource.dataset.aic-gold dataset (publish_mode, primary_key_fields, ordering_field, delete_field, history_mode, partition_keys) and how the gold stage merges, versions, deletes and rejects rows with them.
when_to_use: Use when the user sets publish_mode, primary key, ordering, delete, history_mode, SCD2 or partition_keys on an aic-gold dataset, asks how to read SCD2 rows, or a gold stage fails with DS_STAGE_GOLD_SCHEMA_DRIFT.
prefer_skills: []
related_tools: [write, cat, query]
examples: [playbook/pipeline/examples/pipeline-gold-contract.json]
---
# Pipeline gold contract

## Goal

Identity, ordering, deletes, history and partitioning are authored once, in `settings` of the gold dataset, not on the pipeline.

> Silver defines what a row means. Gold defines what a row does to dataset state.

## Settings

`write /config/datasets` with `type` `ds.resource.dataset.aic-gold`. Payload: `playbook/pipeline/examples/pipeline-gold-contract.json`. Linked service: `provider-aic`.

|Setting|Required|Meaning|
|---|---|---|
|`primary_key_fields`|yes|Ordered list of key columns. Must not overlap `partition_keys`|
|`history_mode`|yes|`scd2` or `none`|
|`publish_mode`|no|`upsert` or `replace`. Unset means `upsert`. A run can override it|
|`ordering_field`|no|Column that decides which row is newer|
|`delete_field`|no|Boolean column; true means delete this key|
|`partition_keys`|no|Extra partition columns. Unset means `[]`. Never list `owner_id`|

ds-config does not check these keys; a missing required one fails the gold stage. There is no `schema_id`: the output columns of the silver `SELECT` are the gold schema.

## Merge rules (`upsert`)

Rows of one silver file that share a key collapse to one first: the highest `ordering_field`, else the last row.

|Incoming row|`history_mode: none`|`history_mode: scd2`|
|---|---|---|
|New key|Insert|Insert an open row|
|Existing key, newer|Overwrite in place|Close the open row, insert a new open row|
|Existing key, not newer|No-op|No-op|
|`delete_field` true, key exists|Row is physically removed|Open row is closed, no new row|
|`delete_field` true, key missing|No-op|No-op|

"Newer" with `ordering_field`: the incoming value is greater than the stored one. Equal or lower is a no-op; a null on either side counts as newer. Without `ordering_field`: any non-key column differs.

## SCD2 columns

- Gold adds `_valid_from` and `_valid_to`. `_valid_from` is the commit time of the run that wrote the row. `_valid_to` is null while the row is open, then the commit time of the run that closed it. They are publish times, not `ordering_field` values.
- At most one open row exists per key.
- Every gold row also carries `_uid`, `_tenant_id` and `_system_time`. Silver must not output any of these five names.

Read `/datasets/gold/<gold-dataset-uuid>` with `query`:

|Want|Filter|
|---|---|
|Current state|`_valid_to IS NULL`|
|As published at time T|`_valid_from <= T AND (_valid_to IS NULL OR _valid_to > T)`|
|Full history|none|

## `replace`

`replace` discards everything stored for the run's owner in this dataset and writes the run's rows as the new state. Other owners are untouched. The contract check below does not run.

## Contract changes

Under `upsert`, gold compares each run with what the owner already has stored and rejects it with 409 `DS_STAGE_GOLD_SCHEMA_DRIFT` before writing when:

- `primary_key_fields` or `history_mode` differs from the stored data
- a column was added to or removed from the silver output
- a column type changed
- `delete_field` is set but the column is missing from the silver output (also on the first run)

To apply such a change, run once per owner with `publish_mode: replace` and `load_mode: snapshot` (`pipeline-load-and-publish`). That rebuilds the owner's data from that run alone.

## Pitfalls

- SCD2 history holds what was published and when. A backfill stamps the run's time, not the source's.
- Without `ordering_field` a late, older row overwrites a newer one whenever it differs.
- A cast added in silver changes a column type and triggers drift on the next run.
- An owner publishing for the first time has no stored contract; its first run sets it.
