---
name: Tripletex provider
slug: provider-tripletex
domain: provider
description: Configure the Tripletex linked service (consumer and employee tokens exchanged for a session) and read-only tripletex datasets addressed by a packaged product_name or a custom read.path, with offset and date-window paging and incremental reads.
when_to_use: Use when connecting Tripletex, picking a product such as customer, ledger_posting or balance_sheet, reading an endpoint that is not packaged, landing Tripletex data through a pipeline, or diagnosing a rejected session token or an invalid read settings combination.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-tripletex.json]
---
# Tripletex provider

## Goal

Read Tripletex accounting data. The linked service holds two long-lived tokens and exchanges them for a session on connect; the dataset names what to read. Read-only. Payloads: `playbook/provider/examples/provider-tripletex.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.tripletex`|`consumer_token`, `employee_token` (required); `client_id` (`"0"`); `host` (`https://tripletex.no/v2`); `session_token_ttl_days` (1)|
|Dataset|`ds.resource.dataset.tripletex`|`product_name`, or `read.path` with `read.fields`, `read.pagination`, `read.changed_since`|

- Both tokens are `@{get_secret, <vault key>}`.
- Do not send `serializer`; the API rejects it. `deserializer` is optional; the default flattens nested objects with `_` (`account.id` becomes `account_id`).
- create, update, upsert, delete, purge, list and rename raise `NotSupportedError`.

## Session

- Every connect creates a new session token from the two tokens, valid `session_token_ttl_days`, and sends `Authorization: Basic base64(client_id:session_token)`.
- `AuthenticationError` "Tripletex rejected the session token exchange: ..." means a wrong or revoked consumer or employee token. A 403 is `AuthorizationError`.

## Packaged products

Set `product_name` and nothing in `read` except `count`, `params` and `date_from`.

|`product_name`|Path|Paging|Incremental|
|---|---|---|---|
|`customer`, `customer_lite`|`customer`|offset|`changedSince`|
|`supplier`, `supplier_lite`, `supplier_bank_accounts_lite`|`supplier`|offset|`changedSince`|
|`department`, `department_lite`|`department`|offset|digest|
|`employee`, `employee_lite`|`employee`|offset|digest|
|`ledger_account`, `ledger_account_lite`|`ledger/account`|offset|digest|
|`ledger_vat_type`|`ledger/vatType`|offset|digest|
|`product`|`product`|offset|digest|
|`project`, `project_lite`|`project`|offset|digest|
|`currency`|`currency`|offset|digest|
|`ledger_posting`|`ledger/posting`|date window|digest per month|
|`balance_sheet`|`balanceSheet`|date window|none|

- `supplier_bank_accounts_lite` returns one row per bank account.
- An unknown name fails with `ReadError` "Unknown Tripletex product".

## Custom path

Leave `product_name` unset and set all of:

|`read` key|Rule|
|---|---|
|`path`|Path after the host, no leading slash, in the form `ledger/account`|
|`fields`|Field names; `{"account": ["id"]}` selects a nested object's fields|
|`pagination`|`offset` or `date_window`|
|`changed_since`|`true` only when the endpoint accepts `changedSince`. Not allowed with `date_window`|
|`explode_columns`|Optional. List-valued fields to turn into one row per element|

## Read options

- `count`: page size, default 5000.
- `params`: extra query parameters on every request.
- `date_from`: date-window reads only. A number of years back from today, as a string (`"2"`); default 3 years. The read walks monthly windows up to today.

## Incremental reads

The dataset supports checkpoints, so a pipeline can run it `incremental` (`pipeline`).

- `changedSince` products store the run's start time after every page succeeded and send it as `changedSince` next time.
- Digest products store Tripletex's `versionDigest`. When nothing changed the read returns no rows; when anything changed it returns the full set again.
- `balance_sheet` re-reads every monthly window on every run.
- The checkpoint is keyed by the requested fields and `params`. Changing either starts a full read.

## Pitfalls

- `product_name` together with `read.path`, `fields`, `pagination`, `changed_since` or `explode_columns` is a `ReadError`, as is `read.path` without `fields`, `pagination` and `changed_since`.
- `date_from` on an offset product is a `ReadError`.
- Do not put `dateFrom` or `dateTo` in `params` for date-window reads; the provider sets them per window.
- An incremental read of a `changedSince` product returns only changed rows, and `ledger_posting` only the months that changed. Publish those with `upsert`, not `replace` (`pipeline`).
