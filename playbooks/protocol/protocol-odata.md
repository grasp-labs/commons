---
name: "OData protocol"
slug: protocol-odata
domain: protocol
description: "Read an OData entity set with ds.resource.linked-service.http and ds.resource.dataset.http: query options in params, $skip/$top offset pagination, a semi-structured-json deserializer, and the OData features the HTTP dataset cannot do."
when_to_use: "Use when the user integrates an OData API (HTTP-shaped) for entity reads, looks for an OData dataset or linked-service type, or an OData read returns one row, only the first page, or stops early."
prefer_skills: []
related_tools: [ls, cat, schema, write]
examples: [playbook/protocol/examples/protocol-odata.json]
---
# OData protocol

## Goal

There is no OData resource type. The API's type enums have none and no runtime registers one, so an OData service is read with `ds.resource.linked-service.http` and `ds.resource.dataset.http`. Connection and auth follow `protocol-http`. This playbook is the recipe on top. Payloads: `playbook/protocol/examples/protocol-odata.json`.

## Recipe

|Concern|Where it goes|
|---|---|
|Host, auth, shared headers|HTTP linked service: `host`, `auth_type` and its block, `headers`.|
|Entity set|Dataset `url`, the full entity-set URL. `{name}` placeholders are filled from `path_params`.|
|Query options|Dataset `params`. Keys such as `$select`, `$filter`, `$orderby` and `$expand` are sent as given.|
|Rows|`deserializer` with `format: semi-structured-json` and `kwargs.record_path` set to the array key of the response.|
|Paging|`read.pagination` with `strategy: offset`, `offset.offset_param: "$skip"`, `offset.limit_param: "$top"`, `offset.page_size`, and `items_path` set to the same array key.|

The option names and the array key (`value` in OData v4 JSON) are the service's conventions, not platform settings. Check one real response before saving the dataset.

## How paging behaves

- Each page is one request with the two parameters added to `params`. The offset advances by the number of items found at `items_path`.
- The read stops on an empty page or a page shorter than `page_size`. If the service caps a page below `page_size`, the first page already looks short and the read stops with partial data and no error. Set `page_size` at or below the service's page limit.
- `items_path` only drives paging. Each page body still goes through the deserializer, so keep `record_path`.
- `items_path` defaults to `data`. Left unchanged it finds no items and the read stops after one page.
- `max_pages` bounds the loop. Exceeding it is a `ReadError` 400 `Pagination exceeded max_pages=...`.
- Without `read.pagination` the read is one request and returns only what the service sends first.

## Not supported

- Following `@odata.nextLink`. The `cursor` strategy sends the cursor as a parameter on the same `url`; it cannot request a new URL.
- `@odata.count` as a total. `cursor_path`, `total_path` and `items_path` split on `.`, so a key that contains a dot cannot be addressed.
- A `$filter` built from a watermark. `read.incremental` injects the bare watermark value as one parameter, and ds-workflow-manager does not keep the checkpoint between runs. For a moving window, pass the whole `params` object through the read task's `settings.overrides`.
- Writes by entity key. The HTTP dataset has only `read` and `create`, one request each, with the body from `settings.json` or `settings.data`. Update, upsert and delete raise `NotSupportedError`.
- `ds-protocol-odata-py-lib`. It registers no type and no runtime installs it.

## Playbooks

- `protocol-http` for auth types, transport, pagination settings and failures
- `provider-connections` and `provider-datasets` for the two records
- `provider-serde` for `record_path` and the deserializer formats
- `workflow-io` for read-task `overrides`

## Pitfalls

- The dataset type is `ds.resource.dataset.http` and the linked service is `ds.resource.linked-service.http`. There is no OData const to pick.
- Without `record_path` the whole response object becomes one row. The default `json` deserializer does not unwrap it either.
- A task override replaces all of `params`, so repeat `$select` and the other options in the override.
- A `$.column` string is not resolved in a read task; the option value is sent as written.
- Auth stays on the linked service. The entity path and query options stay on the dataset.
