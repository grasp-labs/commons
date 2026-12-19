---
name: Azure Storage provider
slug: provider-azure
domain: provider
description: Configure the Azure storage-account linked service and its azure-blob and azure-table datasets, covering read, create, update, upsert, delete and purge and the batch limits of Azure Table.
when_to_use: Use when connecting an Azure storage account, reading or writing a blob or a table, cloning into Azure storage, or when a table write fails on batch size, partition or missing PartitionKey and RowKey.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-azure.json]
---
# Azure Storage provider

## Goal

One storage-account linked service; data is addressed as a blob or as a table. Payloads: `playbook/provider/examples/provider-azure.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.azure-storage-account`|`account_name` (required), then `access_key`, or `tenant_id` + `client_id` + `client_secret`|
|Blob|`ds.resource.dataset.azure-blob`|`container_name` (required), `blob_name`, `prefix`, `create`, `purge`|
|Table|`ds.resource.dataset.azure-table`|`table_name` (required), `read.query_filter`, `create`, `purge`|

- `access_key` and `client_secret` are `@{get_secret, <vault key>}`. The access key wins when both forms are set.
- Neither form set: `AuthenticationError` "Access Key, or Tenant ID, Client ID and Client Secret, are required for Azure authentication."
- Connect only builds clients; it sends nothing. A bad key or name shows up on the first read or write.

|Op|Blob|Table|
|---|---|---|
|read|yes|yes|
|create|yes|yes|
|update|no|yes, merges|
|upsert|no|yes, replaces|
|delete|no|yes|
|purge|yes|yes|
|list, rename|no|no|

"no" raises `NotSupportedError`. Neither type supports checkpoints, so a pipeline over them must run `snapshot`.

## Blob

- `serializer` and `deserializer` are required siblings of `settings`: `{"format": ..., "kwargs": {...}}` with `csv`, `json`, `parquet`, `xml`, `semi-structured-json` or `binary`. `kwargs` go to the pandas reader or writer.
- read: `blob_name` reads one blob. Otherwise `prefix` reads every blob under it and concatenates them. Neither set: `ReadError` "Either blob name or prefix must be provided for reading."
- create: needs `blob_name`. The whole input becomes one blob. `create.overwrite_blob_if_exists` (true) and `create.new_container` (true, creates the container).
- purge: `purge.delete_container` true deletes the container. Otherwise it deletes `blob_name`. With only `prefix` it removes nothing and still succeeds.
- CSV output writes floats with two decimals unless `serializer.kwargs.float_format` is set.

## Table

- Do not send `serializer` or `deserializer`; the API rejects them.
- read: all entities, or `read.query_filter` (OData, e.g. `PartitionKey eq 'NO'`). Output includes `Timestamp`.
- Every write frame needs `PartitionKey` and `RowKey` columns (cast to string), else `ValidationError` 400.
- One call is one Azure transaction: at most 100 entities, all in one partition. The provider does not split it.
- create: creates the table when missing, then inserts. An existing entity fails the whole call.
- update merges the given properties into the entity. upsert replaces the entity, so properties missing from the input are removed.
- delete matches on `PartitionKey` and `RowKey`. A 404 from Azure is logged and the call still succeeds.
- purge: `purge.delete_table` false lists every entity and deletes them in one transaction, which fails past 100 entities or one partition. `true` drops the table; the next create recreates it and retries while Azure reports the table as being deleted (`create.retries_number` 10, `create.sleep_seconds_between_retries` 30).

## Batching by block

|Caller|Default|Set|
|---|---|---|
|Workflow `create` task|whole input in one call|`batch_size` 100 or less for a table|
|Workflow `update`, `upsert`, `delete` task|one row per call|leave, or raise to 100 or less|
|Clone|1000 rows per call|table target: `batch_size` 100 or less. Blob target: `0`|

- Batches are cut by row count, not by partition. Sort the frame by `PartitionKey`, and make sure no batch spans two partitions.
- A clone purges the target first. For a table with more than 100 entities set `purge.delete_table` true.
- A blob target must get the whole frame in one call: each call overwrites the same blob.
- Clone `delta` needs update and delete, so it works on a table and not on a blob. See `clone`, `workflow-io`.

## Pitfalls

- Blob and table are different dataset types with different settings. Do not mix them.
- The format lives in `serializer` and `deserializer`, not in `settings`.
- `purge.delete_container` removes every blob in the container, not just this dataset's.
- Upsert is not a patch. Use update to change some properties.
