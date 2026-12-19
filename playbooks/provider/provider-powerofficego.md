---
name: PowerOffice Go provider
slug: provider-powerofficego
domain: provider
description: Configure the PowerOffice Go linked service (application key, client key, subscription key) and read-only powerofficego datasets addressed by data_product, with paging, field selection, filters and incremental reads.
when_to_use: Use when connecting a PowerOffice Go client, reading a resource such as TrialBalance or Customers, landing it through a pipeline, or diagnosing an auth failure, an empty read or a load that repeats rows.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-powerofficego.json]
---
# PowerOffice Go provider

## Goal

Read PowerOffice Go API resources. The linked service authenticates one PowerOffice client (company); the dataset names the resource. Read-only. Payloads: `playbook/provider/examples/provider-powerofficego.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.powerofficego`|`application_key`, `client_id`, `subscription_key` (all required)|
|Dataset|`ds.resource.dataset.powerofficego`|`data_product` (required), `read`|

Do not send `serializer` or `deserializer`; the API rejects them.

## Linked service

|Setting|Rule|
|---|---|
|`application_key`|The integration's application key. `@{get_secret, <vault key>}`|
|`client_id`|The client key of the PowerOffice client to read. `@{get_secret, <vault key>}`|
|`subscription_key`|The API subscription key. `@{get_secret, <vault key>}`|
|`host`|Default `https://goapi.poweroffice.net/`|
|`api_version`|Default `v2`|
|`token_endpoint`|Default `https://goapi.poweroffice.net/OAuth/Token`|

- Connect requests a token from `token_endpoint` with `Authorization: Basic base64(application_key:client_id)` and the header `Ocp-Apim-Subscription-Key`, then sends the bearer token on every request.
- Leave `headers`, `auth_type` and `oauth2` unset. When `headers` is set the provider no longer builds those two headers.
- One linked service reads one client. For several companies, write one linked service per client key and reuse the application and subscription secrets.
- The three keys are this provider's whole auth. A generic `client_id` and `client_secret` pair is not used.

## Dataset

- `data_product` is the resource path after `/<api_version>/`, used as written: `TrialBalance`, `Customers`. It is not checked before the request.
- Three names map to nested paths: `SupplierLedgerStatement` (`SupplierLedger/Statement`), `CustomerLedgerStatement` (`CustomerLedger/Statement`), `ClientAdminClient` (`ClientAdmin/Clients`).

|`read` key|Default|Effect|
|---|---|---|
|`page_size`|20000|Sent as `PageSize`|
|`fields`|all|Sent as `Fields`, comma-joined. `LastChangedDateTimeOffset` is added to the request and dropped from the output unless listed|
|`filters`|none|Each key is sent as a query parameter, as written. Use the API's own parameter names|

- Paging follows the `X-Pagination` response header until it has no `nextPageLink`. A 204 or a missing header ends the read.
- Nested keys in a record are joined with `_` in the output columns.
- create, update, upsert, delete, purge, list and rename raise `NotSupportedError`.

## Incremental reads

The dataset supports checkpoints, so a pipeline can run it `incremental` (`pipeline`).

- A completed read stores the greatest `LastChangedDateTimeOffset` seen. The next read sends it as `lastChangedDateTimeOffsetGreaterThan`.
- A resource whose rows carry no `LastChangedDateTimeOffset` stores no watermark, so every run reads everything.
- A failed read returns no rows, and a pipeline saves no checkpoint from it. The next run repeats the same window.
- A workflow read task passes no checkpoint, so it always reads everything.

## Failures

|Symptom|Cause|
|---|---|
|`ReadError` "Error occurred while fetching data: ..."|Any request or parse failure, including a `data_product` the API does not know. `details` names `failed_page` and `last_successful_page`|
|Token request rejected|Wrong application key, client key or subscription key, or `headers` was set|
|Empty frame|The first page returned 204|
|Rows repeat every run|The resource has no `LastChangedDateTimeOffset`, or the pipeline runs `snapshot`|

## Pitfalls

- `data_product` is an API path, not a table name and not SQL.
- All three keys are secrets. Store each with `write /vault` and reference it; never write a key in plain text.
- The watermark only moves after a completed read.
