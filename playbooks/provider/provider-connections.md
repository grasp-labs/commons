---
name: "Provider connections"
slug: provider-connections
domain: provider
description: "Create, inspect and choose linked services under /config/linked-services: the record fields, the ds.resource.linked-service.* types with their required settings, and which settings take @{get_secret, ...} vault references."
when_to_use: "Use when creating, inspecting or choosing a linked service for a provider or protocol, when a dataset needs a linked_service_id, or when a run fails on connect, authentication or an unresolved secret."
prefer_skills: []
related_tools: [ls, cat, schema, write, rm]
examples: [playbook/provider/examples/provider-connections.json]
---
# Provider connections

## Goal

A linked service is how to connect to one backend: host, auth and credentials. Datasets reference it by `linked_service_id` and never open the connection themselves. An IO task enters the linked service, calls `connect()`, runs one dataset method and closes it. Payloads: `playbook/provider/examples/provider-connections.json`.

## Record

`write /config/linked-services` creates one and returns its `id`.

|Field|Rule|
|---|---|
|`name`, `status`|Required. Use `status: active`.|
|`type`|Required. One of the types below.|
|`settings`|Required, non-empty object.|
|`version`|Set `1.0.0`. The runtime picks the class by `type` and `version`, and every registered class is `1.0.0`.|
|`description`, `tags`, `metadata`, `acl`, `owner_id`|Optional. `owner_id` must be an existing owner.|

`schema /config/linked-services` with `type` returns that type's settings contract. `ls /config/linked-services` finds records; `cat /config/linked-services/<uuid>` reads one.

## Types

Every `type` is `ds.resource.linked-service.<suffix>`.

|Suffix|Required settings|Vault references|
|---|---|---|
|`http`|`host`, `auth_type` and its block|secrets in the block (`protocol-http`)|
|`soap`|`wsdl`, `auth_type` and its block|secrets in the block (`protocol-soap`)|
|`sftp`|`host`, `username`|`password`, `private_key`, `passphrase`|
|`postgresql`|`uri`|`uri`, the whole connection URI|
|`microsoft-sql`|`server`, `database`, `username`, `password`|`password`|
|`azure-storage-account`|`account_name`, plus `access_key` or all of `tenant_id`, `client_id`, `client_secret`|`access_key`, `client_secret`|
|`aws`|`account_id`, `access_key_id`, `access_key_secret`|`access_key_secret`|
|`xledger`|`token`|`token`|
|`powerofficego`|`application_key`, `client_id`, `subscription_key`|all three|
|`unimicro`|`certificate`, `certificate_password`, `client_id`|`certificate`, `certificate_password`|
|`tripletex`|`consumer_token`, `employee_token`|both|

The API also accepts `graphql`, `simployer` and `aic-aws` (one per tenant). ds-workflow-manager installs no class for them. A GraphQL dataset binds an `http` linked service (`protocol-graphql`).

## Secrets

Credentials live only on the linked service, as references: `@{get_secret, /ds/vault/<store>/<tenant_id>/<secret_id>/<dev|prod>}`. Store the value first with `write /vault` and use the returned `key` (`ds-vault`).

- ds-workflow-dispatcher substitutes the placeholder inside any string setting when it dispatches the run. A key with no secret fails the run with `Secret not found: <key>`.
- A bare `/ds/vault/...` key is not substituted and reaches the backend as that literal string.
- Nothing checks the reference when the record is saved.

## Contract

- Settings say how to connect, not what a connection means.
- Unknown settings keys are not rejected. The API stores `settings` as given and the runtime ignores keys the type does not define, so a misspelled optional key silently falls back to its default. A missing required key fails when the run builds the resource (`DS_DESERIALIZATION_ERROR`), as does an unknown `type` or `version`.
- A failed connect raises, it never returns a half-open handle: `ConnectionError` (503), `AuthenticationError` (401), `AuthorizationError` (403).
- The API does not check that a dataset's type fits its linked service's type. A mismatch surfaces only in the run.
- `rm` of a linked service is refused with 409 `conflict` while any dataset references it.

## Playbooks

- `provider-datasets` for the dataset record that references the linked service
- `protocol-http`, `protocol-soap`, `protocol-sftp`, `protocol-graphql`, `protocol-odata` for protocol settings
- `provider-postgresql`, `provider-microsoft`, `provider-azure`, `provider-aws`, `provider-xledger`, `provider-powerofficego`, `provider-tripletex` for backend settings
- `ds-vault` to create and rotate the secret; `ds-config` for create and delete order

## Pitfalls

- A dataset stores `linked_service_id`. It never embeds the linked-service object or a credential.
- `write /config/linked-services` always creates. Look with `ls` first so one backend does not get two records.
- Settings differ per backend (`uri`, `host` plus token, `account_name`): fetch the typed schema or the matching playbook instead of copying another type's keys.
