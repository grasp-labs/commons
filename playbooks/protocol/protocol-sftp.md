---
name: "SFTP protocol"
slug: protocol-sftp
domain: protocol
description: "Configure ds.resource.linked-service.sftp and ds.resource.dataset.sftp (ds-protocol-sftp-py-lib) to read, create, upsert, list, rename and purge files in a remote folder by name or fnmatch pattern."
when_to_use: "Use when a workflow lands or fetches files over SFTP, or when debugging an SFTP connect failure (host key fingerprint, private key, authentication), an empty read, a 409 on create or a rename on a .sftp resource."
prefer_skills: []
related_tools: [ls, cat, schema, write]
examples: [playbook/protocol/examples/protocol-sftp.json]
---
# SFTP protocol

## Goal

`ds.resource.linked-service.sftp` holds host and credentials. `ds.resource.dataset.sftp` addresses files in one remote folder by name or pattern. Payloads: `playbook/protocol/examples/protocol-sftp.json`.

## Types

|Kind|`type`|Settings|
|---|---|---|
|Linked service|`ds.resource.linked-service.sftp`|`host`, `username` (required). `port` (22), `password`, `private_key`, `passphrase`, `timeout`, `host_key_validation` (true), `host_key_fingerprint`|
|Dataset|`ds.resource.dataset.sftp`|`folder_path`, `file_name` (required). `list.download` (false). `rename.new_folder_path`, `rename.new_file_name`, `rename.overwrite` (false)|

The dataset record also needs `serializer` and `deserializer`: the API requires both for this type (`provider-serde`). The serializer output is the file body; the deserializer parses each file read.

## Linked service

- `password`, `private_key` and `passphrase` are vault references: `@{get_secret, /ds/vault/...}`. A private key is used before a password.
- `private_key` is the PEM text of an RSA key; `passphrase` decrypts it. Any other key fails with `Unable to load RSA private key`.
- `host_key_validation` is on by default and then needs `host_key_fingerprint`: the base64-encoded MD5 fingerprint of the server's host key. Without it connect fails with `Host key validation is enabled but no fingerprint was provided.`
- With validation on, every connect failure is a `ConnectionError` `Failed to connect to <host> with host key validation: ...`, a wrong fingerprint or a wrong password included. Read the tail of the message.
- With validation off any host key is accepted, and bad credentials raise `AuthenticationError` `Failed to authenticate towards <host>`.

## Operations

|Method|Behaviour|
|---|---|
|`read`|Matches `file_name` as an fnmatch pattern in `folder_path` (not recursive), deserializes every match and concatenates the rows. No match: empty frame. Missing folder: `ReadError` 404.|
|`create`|Writes the serializer output to `folder_path/file_name` and creates missing folders. Existing file: `CreateError` 409. Empty input: nothing written.|
|`upsert`|As create, but overwrites an existing file.|
|`purge`|Deletes every file matching the pattern. No match is success.|
|`list`|One row per match: `file_name`, `file_path`, `file_uri`, `content_type`, `file_size`, `user_id`, `group_id`, `file_permissions`, `last_accessed_time`, `last_modified_time`. `list.download: true` adds `content` as bytes. Missing folder: `ListError` 404.|
|`rename`|Moves `folder_path/file_name` to `rename.new_folder_path/new_file_name`. Does not create the target folder. Existing target: `RenameError` 409 unless `rename.overwrite`. Missing source: 404.|
|`update`, `delete`|`NotSupportedError`.|

There is no checkpoint support. Every read parses all matching files again.

## Playbooks

- `provider-connections`, `provider-datasets` and `provider-serde` for the record shapes
- `workflow-io` for the IO tasks and `batch_size`
- `workflow-no-data-guard` for a read or list that returns nothing

## Pitfalls

- Credentials stay on the linked service. `folder_path` and `file_name` stay on the dataset.
- A pattern that matches nothing succeeds with an empty frame. Guard the next step.
- One call writes one file. A create task with `batch_size` above 0 fails with 409 on its second batch. An upsert task defaults to `batch_size: 1` and overwrites the file once per row, leaving only the last row. Set `batch_size: 0` for both.
- Upsert replaces the file. It never appends or merges rows.
- `file_name` is a pattern only for read, list and purge. Create, upsert and rename use it literally, and a wildcard in `rename.new_file_name` is `RenameError` 400.
- All files of one read go through the same deserializer and are concatenated, so match files of one shape.
- Update and delete are unsupported. Remove files with purge and move processed files with rename.
- A read does not record which files it has seen. Purge or rename them after a successful run, or the next run reads them again.
