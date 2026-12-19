---
name: "Provider serde"
slug: provider-serde
domain: provider
description: "Choose the serializer and deserializer blocks on a dataset record: the formats csv, json, parquet, xml, semi-structured-json and binary, their pandas kwargs, which dataset types require, allow or forbid the blocks, and the SerializationError and DeserializationError cases."
when_to_use: "Use when choosing how a dataset turns a frame into a payload or a payload into a frame (format, kwargs or a provider serializer), or when a dataset write is rejected for a serializer or deserializer, or a read returns one row, wrong columns or a DeserializationError."
prefer_skills: []
related_tools: [ls, cat, schema, write]
examples: [playbook/provider/examples/provider-serde.json]
---
# Provider serde

## Goal

`serializer` and `deserializer` sit on the dataset record beside `settings`. The serializer turns the write frame into the payload the backend stores. The deserializer turns a backend payload into the DataFrame on `output`. The dataset method calls them. Blocks: `playbook/provider/examples/provider-serde.json`.

## Record

Each block is `{"format": ..., "kwargs": {...}}`. `format` is required and `kwargs` is an object. The API accepts `csv`, `json`, `parquet`, `xml`, `semi-structured-json` and `binary`. Any other value, `excel` included, fails validation on `serializer.format` or `deserializer.format`.

The dataset type decides whether the blocks are allowed:

|Rule|Dataset types|
|---|---|
|Both required|`sftp`, `azure-blob`, `graphql`|
|Both optional|`http`, `soap`|
|Deserializer optional, serializer forbidden|`tripletex`|
|Both forbidden|`postgresql`, `microsoft-sql`, `azure-table`, `xledger`, `powerofficego`, `unimicro`, `simployer`, `aic-gold`|

The record never names a class; the dataset type picks it. The class default applies only when the key is absent. A `null` block stays null and a method that needs it fails. The API returns an unset block as `null`, so set the blocks you rely on explicitly.

## Pandas pair

`PandasSerializer` and `PandasDeserializer` run for HTTP, SOAP, SFTP and Azure blob. `kwargs` go to the pandas call.

|`format`|Serializer|Deserializer|
|---|---|---|
|`csv`|`to_csv`; `float_format` defaults to `%.2f`|`read_csv`|
|`json`|`to_json`|`read_json`|
|`semi-structured-json`|`to_json`|`json.loads`, then `json_normalize`|
|`parquet`|`to_parquet`|`read_parquet`|
|`xml`|`to_xml`|`read_xml`|
|`binary`|one cell as bytes: `column` (`binary`), `row` (`0`)|one-row frame, payload in `column` (`binary`)|

- CSV: `to_csv` writes the index unless `index` is false. `sep` sets the delimiter on both sides.
- JSON: `to_json` is column-oriented by default; `orient: "records"` gives a row list.
- `semi-structured-json`: `record_path` names the repeating element, a key or a list of keys. Without it one object is one row.
- Binary: a text cell or text payload needs `encoding`.
- The deserializer accepts bytes, a string, a dict or a list.

## Who calls them

|Dataset|Default|What runs|
|---|---|---|
|`http`|Pandas `json` for both|Deserializer on a non-empty response body. The serializer is unused: create sends `settings.data` and `settings.json`.|
|`soap`|Deserializer Pandas `semi-structured-json`|Deserializer on the SOAP response.|
|`sftp`|Pandas `json` for both|Serializer output is the file body. Read runs the deserializer on each matched file.|
|`azure-blob`|Pandas `json` for both|Create uploads the serializer output. Read runs the deserializer on the blob bytes. An empty frame returns before serialize.|
|`graphql`|`GraphqlDeserializer`|Read calls `deserialize_graphql`, which unwraps `data`, a single object or Relay `edges`. The pandas JSON reader does not run.|
|`tripletex`|`json` with `orient: records`; `semi-structured-json` with `sep: _`|Set when the block is absent or null.|
|`azure-table`, `xledger`|Own classes|Assigned when the dataset is built. A stored block cannot change them.|

The shared deserializers never report a next page (`get_next` is false); Xledger's does.

## Errors

- A non-DataFrame into the Pandas serializer: `SerializationError` `Expected pd.DataFrame`.
- A payload the reader cannot parse: `DeserializationError` `Failed to deserialize <format> data: ...`.
- Binary: a missing `column`, a `row` out of range, text without `encoding`.
- SOAP read with a null deserializer: `ReadError` `No deserializer configured for SOAP dataset`.
- Azure blob create with a null serializer: `CreateError` `Data serializer must be provided for creation.` (400).
- A paginated HTTP read with a null deserializer: `ReadError` `Paginate requires dataset.deserializer`.

## Playbooks

- `provider-datasets` for the method that calls the serde and the empty-frame rule
- `workflow-io` for the frame the task assigns before the method runs
- `protocol-http`, `protocol-soap`, `protocol-sftp`, `provider-azure` for each type's payload shape

## Pitfalls

- The default `json` deserializer suits a flat array. For a wrapped or nested body use `semi-structured-json` with `record_path`.
- A block on a type that forbids it is rejected at save: `<type> should not have a serializer`.
