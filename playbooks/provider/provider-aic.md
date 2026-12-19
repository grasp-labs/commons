---
name: AIC provider
slug: provider-aic
domain: provider
description: Configure ds.resource.dataset.aic-gold datasets as pipeline publish targets, and the platform's grasp-cart, grasp-ingress and grasp-file datasets that read through the AWS and HTTP linked services.
when_to_use: Use when creating or changing a gold dataset for a pipeline, choosing its keys, history_mode or publish_mode, or when a cart, ingress or file dataset fails to save or run. Not for querying gold data.
prefer_skills: []
related_tools: [schema, ls, cat, write, query, preview]
examples: [playbook/provider/examples/provider-aic.json]
---
# AIC provider

## Goal

AIC is the platform's own data plane. A gold dataset is the publish target of a pipeline and the name of a lake table. Cart, ingress and file datasets read platform storage. Payloads: `playbook/provider/examples/provider-aic.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Linked service|Operations|
|---|---|---|---|
|Gold|`ds.resource.dataset.aic-gold`|any existing one (see below)|written by the pipeline gold stage|
|Cart|`ds.resource.dataset.grasp-cart`|`ds.resource.linked-service.aws`|read|
|Ingress|`ds.resource.dataset.grasp-ingress`|`ds.resource.linked-service.aws`|read|
|File|`ds.resource.dataset.grasp-file`|`ds.resource.linked-service.http`|read, create|

- `ds.resource.linked-service.aic-identity` and `ds.resource.dataset.aic-file` are rejected on write (`type` invalid).
- The Config API marks cart, ingress and file as deprecated.
- Any other operation on cart, ingress or file fails with `AuthorizationError` 403.
- `serializer` and `deserializer` are rejected on gold, cart and file. Ingress requires both.

## Gold dataset

`write /config/datasets` with `type`, `name`, `status`, `linked_service_id` and `settings`:

|Setting|Rule|
|---|---|
|`primary_key_fields`|Required list. Must not overlap `partition_keys`|
|`history_mode`|Required: `scd2` or `none`|
|`publish_mode`|`upsert` or `replace`. Unset means `upsert`. A run payload can override it|
|`ordering_field`|Optional column|
|`delete_field`|Optional column|
|`partition_keys`|Optional list; empty means unpartitioned|

- The gold stage reads only the dataset id and these settings. It fails when `primary_key_fields` or `history_mode` is missing, or when a key column is also a partition key.
- The API requires `linked_service_id`, but the gold stage never uses it. Each tenant is provisioned with one `ds.resource.linked-service.aic-aws`; find it with `ls /config/linked-services` and point gold datasets at it. Creating a second `aic-aws` is a 409.
- The API does not check the dataset type behind a pipeline's `gold_id`. Only an `aic-gold` row gives the lake table its name in `ls /datasets`.
- How upsert, replace, `scd2`, ordering and deletes merge rows: `pipeline`.

## Reading gold

No workflow, pipeline or clone runtime installs a provider class for `aic-gold`, so an `aic-gold` dataset cannot be the dataset of a workflow task, a pipeline `bronze_id`, or a clone source or target. Read it with `query` or `preview` at `/datasets/gold/<gold-dataset-uuid>`; in SQL the table is `gold."<uuid>"`.

## Cart, ingress and file

|Dataset|Settings|Read returns|
|---|---|---|
|Cart|`owner_id`, `product_group_name`, `product_name` (required); `version` (`"1.0"`); `include_history` (false)|The product's parquet files for that owner. Rows with `_valid_to` set are dropped unless `include_history`. No files is `NotFoundError` 404|
|Ingress|no fields|The JSON stored for this dataset id and the run's session|
|File|`url`, `read`, `create`|File metadata rows, with content when `read.download_file` (default true)|

- Cart and ingress read the platform bucket through an `aws` linked service whose keys can read it (`provider-aws`). The provisioned `aic-aws` linked service has no runtime class and cannot stand in.
- Ingress has no settings fields, yet the API rejects an empty `settings` object. Unknown settings keys are ignored at run time.
- File `read`: `id`, `file_path`, `tags`, `meta`, `status`, `order_by`, `created_at_gte`, `created_at_lte`, `modified_at_gte`, `modified_at_lte`, `limit` (500), `offset` (0).
- File `create`: `file_path`, `content`, `description`, `tags`, `metadata`, `acl`, `status` (`active`), `version` (`1.0.0`).
- File `url` defaults to `https://grasp-daas.com/api/file-dev/v2/file/`. Set it when the target is another environment.
- A file dataset needs an HTTP linked service that authenticates to the platform. Each tenant is provisioned with one, named `tenant internal provisioned http linked service` (OAuth2 client credentials).

## Pitfalls

- `replace` rebuilds the owner's gold data from one run. Use `upsert` unless a full rebuild is intended.
- Cart, ingress and file datasets do not work as `gold_id`: the gold stage fails without `primary_key_fields` and `history_mode`.
- A gold dataset is not listed in `ls /datasets` until a pipeline has published to it. Until then it is only at `/config/datasets`.
