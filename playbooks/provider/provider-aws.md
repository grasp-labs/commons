---
name: AWS provider
slug: provider-aws
domain: provider
description: Configure the ds.resource.linked-service.aws linked service (account id, access key pair, region) that grasp-cart and grasp-ingress datasets connect through, and tell it apart from the provisioned aic-aws linked service.
when_to_use: Use when creating or fixing an AWS linked service, when a run fails with "Unable to verify AWS account ID", or when deciding whether a dataset can use the aws or the aic-aws linked service.
prefer_skills: []
related_tools: [schema, ls, cat, write]
examples: [playbook/provider/examples/provider-aws.json]
---
# AWS provider

## Goal

An AWS linked service holds one AWS account's static access key. Datasets that read S3 through it store its id. The AWS provider ships a linked service only, no dataset type. Payloads: `playbook/provider/examples/provider-aws.json`. Shared rules: `provider-connections`, `provider-datasets`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.aws`|`account_id`, `access_key_id`, `access_key_secret` (all required); `region` (default `eu-north-1`)|
|Linked service|`ds.resource.linked-service.aic-aws`|Provisioned by the platform, one per tenant. Do not create it|

|Setting|Rule|
|---|---|
|`account_id`|The 12-digit account that owns the key, as a string|
|`access_key_id`|The key id, in plain text|
|`access_key_secret`|`@{get_secret, <vault key>}`. Store the value with `write /vault` first (`ds-vault`)|
|`region`|An AWS region name such as `eu-north-1` or `eu-west-1`|

There are no settings for a session token, a role to assume, or a named profile. Only a long-lived access key pair works.

## What connect does

1. Builds a session from the four settings.
2. Calls STS `GetCallerIdentity` with the key.
3. Compares the returned account with `account_id`.

|Error|Cause|
|---|---|
|`AuthorizationError` "Unable to verify AWS account ID."|STS rejected the call: wrong or disabled key, wrong secret, or a bare vault key written without `@{get_secret, …}`|
|`AuthorizationError` "Unable to verify AWS account ID. `<actual>` does not match expected value: `<expected>`"|The key is valid but belongs to another account. Fix `account_id` or use that account's key|
|`ConnectionError` "No AWS session available. Call connect() first."|A dataset used the linked service before it connected|

The check runs on every connect, so a bad key fails before any data is read.

## Datasets that use it

|Dataset `type`|Playbook|
|---|---|
|`ds.resource.dataset.grasp-cart`|`provider-aic`|
|`ds.resource.dataset.grasp-ingress`|`provider-aic`|

- Both are read-only and read the platform's own bucket, so the key must be allowed to read it.
- No dataset type reads or writes an arbitrary S3 bucket. There is no `ds.resource.dataset.aws` or S3 dataset type to write.
- Azure storage, PostgreSQL and SQL Server have their own linked services: `provider-azure`, `provider-postgresql`, `provider-microsoft`.

## `aws` versus `aic-aws`

|Point|`aws`|`aic-aws`|
|---|---|---|
|Who creates it|You, with `write /config/linked-services`|The platform, when the tenant is provisioned|
|How many|Any number|One per tenant; a second is a 409|
|Settings|As above|`region`, `access_key_id`, `access_key_secret`; no `account_id`|
|Runtime class|Yes, in workflow, pipeline and clone runtimes|None|
|Use|Cart and ingress datasets|The linked service that `aic-gold` datasets point at (`provider-aic`)|

A dataset that a workflow task, pipeline bronze stage or clone executes cannot use `aic-aws`: no runtime can build it.

## Pitfalls

- Never put the secret access key in `settings` as plain text. It belongs in the vault; the linked service holds the reference.
- `account_id` is a string. Keep leading zeros.
- The published schema pattern for `access_key_secret` only matches vault keys in the `aws_ssm` and `ds_secret` stores, while the vault creates `ds_vault` and `aws_ssm` secrets. The Config API does not check settings. If a write is refused on this field, store the secret with `store: aws_ssm`.
- A key from another account passes every check except the account comparison. Read the error text: it prints both account ids.
- Rotating the key: write the new secret value to the same vault secret. The reference keeps working. Update `access_key_id` on the linked service in the same change.
