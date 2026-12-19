---
name: Visma Business NXT provider
slug: provider-visma-bnxt
domain: provider
description: Read Visma Business NXT through its GraphQL service with an OAuth2 ds.resource.linked-service.http linked service and ds.resource.dataset.http datasets that POST one query, including company discovery and general-ledger balances for a pipeline.
when_to_use: Use when connecting Visma Business NXT, finding the company number a query needs, reading general-ledger balances, or landing them through a pipeline. There is no Visma dataset or linked-service type.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-visma-bnxt.json]
---
# Visma Business NXT provider

## Goal

Visma Business NXT has no provider library and no `visma` type. Reach its GraphQL service with the HTTP protocol types: one linked service for the tenant's Visma Connect client, one dataset per query. Payloads: `playbook/provider/examples/provider-visma-bnxt.json`. Type details: `protocol-http`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.http`|`host` `https://business.visma.net`, `auth_type` `OAuth2`, `headers` `{"Accept": "application/json"}`, `oauth2`|
|Dataset|`ds.resource.dataset.http`|`method` `POST`, `url` `https://business.visma.net/api/graphql-service`, `json` `{query, variables}`|

`oauth2`:

|Key|Value|
|---|---|
|`token_endpoint`|`https://connect.visma.com/connect/token`|
|`client_id`|The Visma Connect client id|
|`client_secret`|`@{get_secret, <vault key>}`|
|`scope`|`business-graphql-service-api:access-group-based`|

Connect requests a client-credentials token from `token_endpoint` and sends it as a bearer token.

## Dataset

- `json.query` is the GraphQL document; `json.variables` its variables. Both are stored on the dataset as written.
- Give the dataset a `deserializer` of format `semi-structured-json` whose `kwargs.record_path` leads to the row list, with `sep` `_` to flatten nested objects. A read needs no `serializer`.
- Company data sits under `useCompany(no: $companyNo)`. `companyNo` is declared `Int!`, so write it as a number. One dataset reads one company.
- The balance query reads `generalLedgerBalance(first: <n>, filter: {...}) { items { ... } }`. Its rows are at `data.useCompany.generalLedgerBalance.items`.
- A joined field is a nested object: `joinup_GeneralLedgerAccount { name }` becomes the column `joinup_GeneralLedgerAccount_name`.

## Finding the company number

|Query|Returns|
|---|---|
|`availableCustomers(first: $first) { items { name vismaNetCustomerId } }`|The customers the client can open|
|`availableCompanies(first: $first, customerNo: $customerNo) { items { name vismaNetCompanyId vismaNetCustomerId organizationNo } }`|That customer's companies|

`vismaNetCompanyId` is the value `useCompany(no:)` takes. `customerNo` is declared `Long!`.

## Account balances through a pipeline

- Bronze: the HTTP dataset with a `generalLedgerBalance` query selecting `accountNo`, `year`, `period`, `flowDomestic` and the account name.
- Gold: a `ds.resource.dataset.aic-gold` dataset (`provider-aic`).
- This dataset has no `read.pagination`, so it supports no checkpoint. Run the pipeline `snapshot`; `incremental` fails in bronze.
- The period filter is part of the query text. Change the query to move the window.
- Config and run: `pipeline`.

## Pitfalls

- GraphQL errors come back as HTTP 200 with an `errors` list. The HTTP dataset does not inspect it; the body goes straight to the deserializer, so check the output when a read looks short or fails on `record_path`.
- The dataset sends one request, so rows beyond `first` are not fetched. Keep the filter narrow enough to fit.
- A POST is retried on 429 and 5xx. That is safe for queries; do not send mutations this way without checking for duplicates.
- A `ds.resource.dataset.graphql` dataset is accepted by the API, but the workflow and pipeline runtimes do not install the GraphQL library. Use the HTTP dataset.
- A dataset stores one fixed company. For many companies write one dataset each; in a workflow, replace `json` through the task's `overrides` (`workflow-io`).
