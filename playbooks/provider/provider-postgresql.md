---
name: PostgreSQL provider
slug: provider-postgresql
domain: provider
description: Configure the PostgreSQL linked service (connection URI and pool) and single-table postgresql datasets, covering read, create, update, upsert, delete and purge with identity columns.
when_to_use: Use when connecting a PostgreSQL database, reading or loading a table, updating, upserting or deleting rows by key, cloning into PostgreSQL, or diagnosing identity-column, duplicate-key and missing-table errors.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-postgresql.json]
---
# PostgreSQL provider

## Goal

One linked service per database; one dataset per table. There is no raw SQL: a dataset reads or writes exactly one table. Payloads: `playbook/provider/examples/provider-postgresql.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.postgresql`|`uri` (required); `pool_size` (5), `max_overflow` (10), `pool_timeout` (30), `pool_recycle` (3600)|
|Dataset|`ds.resource.dataset.postgresql`|`table` (required); `schema` (`public`); `read`, `create`, `update`, `upsert`, `delete`, `purge`|

- `uri` is `postgresql://user:password@host:5432/db[?sslmode=require]`. It holds the password, so store the whole URI in the vault and write `"uri": "@{get_secret, <vault key>}"`.
- Connect opens a connection. Bad credentials give `AuthenticationError`; anything else `ConnectionError`.
- Do not send `serializer` or `deserializer`; the API rejects them.
- `list` and `rename` raise `NotSupportedError`. No checkpoint support, so a pipeline over this dataset must run `snapshot`.

## Read

`read`: `columns`, `filters`, `order_by`, `limit`.

- `filters` is equality only, combined with AND. No ranges, OR or joins: put that logic in a view and point `table` at the view.
- `order_by` takes column names, ascending. A `["col", "desc"]` pair does not survive JSON config and fails the read.
- `limit` must be above 0, else `ReadError` 400.
- Missing table: `ReadError` 404. Unknown column: the error details list `missing_columns` and `available_columns`.

## Writes

|Op|Settings|Behaviour|
|---|---|---|
|create|`create.index` (false), `create.primary_key` (false), `create.primary_key_columns`|Append only. Creates the table from the frame's dtypes when missing, then loads all rows in one transaction. Output is the input|
|update|`update.identity_columns`|One `UPDATE` per row, matched on the identity columns, all in one transaction|
|upsert|`upsert.identity_columns`|`INSERT ... ON CONFLICT (identity columns) DO UPDATE`|
|delete|`delete.identity_columns`|One `DELETE` per row, matched on the identity columns|
|purge|`purge.drop_table` (false), `purge.cascade` (false)|Deletes all rows (a missing table is a no-op), or drops the table|

- update, upsert and delete fail with status 400 when their settings block is absent: "Missing update settings. Configure settings.update.identity_columns."
- The identity columns must be in the input and in the table. Two input rows with the same identity values fail the call: "Duplicate identity rows found."
- upsert needs a UNIQUE constraint or unique index on exactly the identity columns, or PostgreSQL rejects the statement.
- update needs at least one non-identity column: "No non-identity columns provided for update."
- Rows that match nothing are skipped without an error. The output is the rows the database actually changed, so compare its row count with the input.
- Empty input is a no-op for every write.
- Duplicates and missing columns in update, upsert and delete are reported with status 500, so a workflow task retries them.

## Table creation

- A created table gets `INTEGER` or `BIGINT` for ints, `FLOAT`, `BOOLEAN`, `TIMESTAMP` for datetimes, and `varchar(255)` for everything else.
- `create.primary_key` with `create.primary_key_columns` applies only when the table is created.

## With compute blocks

- Workflow (`workflow-io`): `create` sends the whole input in one call. `update`, `upsert` and `delete` default to one row per call; raise `batch_size` for speed.
- Clone (`clone`): the source is read in full every run. `overwrite` purges, then creates. `delta` also calls update and delete, so set `update.identity_columns` and `delete.identity_columns` on the target dataset to the clone's `id_column`.

## Pitfalls

- `schema` and `table` are separate settings. Do not write `schema.table` into `table`.
- A rerun of create duplicates rows. To reload, purge then create, or use upsert.
- `purge.drop_table` is set on the dataset, not per call. Keep a drop dataset apart from a row-cleanup dataset.
- Text longer than 255 characters fails the load into a table the provider created.
