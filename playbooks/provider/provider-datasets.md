---
name: "Provider datasets"
slug: provider-datasets
domain: provider
description: "Author dataset records under /config/datasets and predict what read, create, update, upsert, delete, purge, list and rename do with input, output, identity columns, batching and the checkpoint for each ds.resource.dataset.* type."
when_to_use: "Use when the user needs the dataset record, or what create, update, upsert, delete, read, purge, list and rename do with the frame and settings, or when a dataset write fails on validation, NotSupportedError or identity columns."
prefer_skills: []
related_tools: [ls, cat, schema, write]
examples: [playbook/provider/examples/provider-datasets.json]
---
# Provider datasets

## Goal

A dataset is the address and operation scope on one backend: a table, path, URL or entity, plus the settings one method needs. It references a linked service by `linked_service_id`; that record owns the connection and the dataset never calls `connect()`. Payloads: `playbook/provider/examples/provider-datasets.json`.

## Record

`write /config/datasets` needs `name`, `status`, `type`, a non-empty `settings` and `linked_service_id`. Set `version: 1.0.0`. An unknown `linked_service_id` is 400 `linked service does not exist`. `schema /config/datasets` with `type` returns the settings contract. `ls /config/datasets` finds records.

Types are `ds.resource.dataset.<suffix>`. The linked service is `ds.resource.linked-service.<suffix>` with the same suffix, except `azure-blob` and `azure-table`, which use `azure-storage-account`.

|Suffix|Address in `settings`|Serde blocks|
|---|---|---|
|`http`|`url`|optional|
|`soap`|`method`|optional|
|`sftp`|`folder_path`, `file_name`|required|
|`azure-blob`|`container_name`, `blob_name` or `prefix`|required|
|`azure-table`|`table_name`|forbidden|
|`postgresql`|`table`, `schema` (`public`)|forbidden|
|`microsoft-sql`|`table`, `schema`|forbidden|
|`xledger`|`entrypoint`|forbidden|
|`powerofficego`|`data_product`|forbidden|
|`unimicro`|`data_product`, `company_key`|forbidden|
|`tripletex`|`product_name`|deserializer only|

The API enforces the serde column (`serializer` and `deserializer`, see `provider-serde`) but not that the linked service's type fits.

## The call

An IO task sets `input` (a DataFrame) and calls one method; there is no `write()`. Every method returns `None`. Rows land on `output`, and `operation` reports `method`, `success`, `row_count`, `schema`, timing and `error`.

|Method|One call|
|---|---|
|`read()`|One frame on `output`. Paging happens inside the method.|
|`create()`|Writes `input`. PostgreSQL creates a missing table and appends; SFTP and blob write one file.|
|`update()`|Changes rows matched by identity. Never inserts.|
|`upsert()`|Insert or update by identity. PostgreSQL uses `ON CONFLICT`; SFTP overwrites the file.|
|`delete()`|Removes the `input` rows matched by identity.|
|`purge()`|Removes the target's data. No `input`.|
|`list()`|`output` lists discovered resources: SFTP files, SQL Server tables.|
|`rename()`|Renames the resource in settings (SFTP files).|

- An empty `input` makes a write a no-op with no backend call. HTTP `create` never reads `input`; it sends `settings`.
- The provider does not chunk. The IO task splits `input` by `batch_size`, one call per batch: create defaults to 0 (one call), update, upsert and delete to 1 (`workflow-io`). Azure Table submits a batch as one transaction.
- Identity is a setting. PostgreSQL reads `update.identity_columns`, `upsert.identity_columns` and `delete.identity_columns`; a missing block or duplicate identity rows in one `input` raise. Azure Table matches `PartitionKey` and `RowKey`.
- A method the type lacks raises `NotSupportedError` (501): HTTP and SOAP have only read and create; blob has no update, upsert or delete. Other failures raise the method's error (`ReadError`, `CreateError`, `UpsertError`, ...) with the driver exception chained.
- Task `settings.overrides` replace whole top-level `settings` keys for one run.

## Checkpoint

`checkpoint` is a dict on the dataset object, not a setting. Empty means a full read. A type uses it only when `supports_checkpoint` is true, for example HTTP with `read.pagination`, Xledger and Tripletex. ds-workflow-manager and ds-clone-service neither load nor save it, so their reads always start empty; the bronze stage of a pipeline persists it (`pipeline`). HTTP moves its watermark only after a successful read.

## Playbooks

- `provider-connections` for the linked service
- `provider-serde` for `serializer` and `deserializer`
- `workflow-io` for batching, overrides and which method a task calls
- `protocol-<name>` and `provider-<backend>` for one type's settings
- `pipeline-gold-contract` when the type is `ds.resource.dataset.aic-gold`

## Pitfalls

- Credentials stay on the linked service, never in dataset `settings`.
- Create is not retry-safe: PostgreSQL appends again and SFTP fails with 409 on an existing file. Use upsert where the type has it.
- Unknown `settings` keys are stored, then ignored at run time: a misspelled key does nothing.
