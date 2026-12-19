---
name: Workflow context references
slug: workflow-context-references
domain: workflow
description: "Write workflow placeholders in task settings and variables: #/variables and #/tasks references, the /$. selector, @{...} builtins with their argument order, render timing, and @{get_secret} vault references."
when_to_use: "User writes workflow placeholders, #/variables, #/tasks, $. path syntax, @{ } builtins, or secret references, or a setting arrives as literal text or fails to resolve."
prefer_skills: []
related_tools: [schema, write]
examples: [playbook/workflow/examples/workflow-context-references.json]
---

# Workflow context references

## Goal

Strings in task `settings` and in `settings.variables` (workflow and task) are rendered at run time, nested objects and lists included. A string is replaced only when the whole value is a reference. Resolution fails loud: a missing variable, task, arm, or path fails the task. There is no silent null.

|Value|Meaning|
|---|---|
|Starts with `#`|Reference: `#/variables/…` or `#/tasks/…`. Anything else fails with `Unsupported context reference root`, so `#FF0000` cannot be a value.|
|Starts with `@{name}` or `@{name, a, b}`|Builtin call. Text after `}` is dropped.|
|Anything else|Literal. `Total: #/variables/x` is not substituted; build it with `str_join`.|

## Roots

|Reference|Value|
|---|---|
|`#/variables/<name>`|Workflow `settings.variables`, variables published by finished tasks, and `run_id`, `session_id`, `pipeline_id`, `tenant_id`, `payload` (the trigger payload)|
|`#/tasks/<uuid>/status`|Task status, for example `success`|
|`#/tasks/<uuid>/success`|Success content (the DataFrame)|
|`#/tasks/<uuid>/failure`|Error content (failed rows of a dataset write)|
|`#/tasks/<uuid>/metadata`|Result metadata|
|`#/tasks/<uuid>/result`|Envelope without content: `status`, `metadata`, and `success` / `error` with `status_code`, `code`, `message`, `details`|

- The task must have run and stored a result. An ancestor path is enough. A skipped, cancelled, or later task fails with `Task context not found for reference`.
- A missing arm fails: `/failure` of a successful task, `/success` of a failed transform.
- Error text of a failed task: `#/tasks/<uuid>/result/$.error.message`.

## `/$.` selector

Append one `/$.` segment (a second one fails); the rest is dot-separated.

|Pattern|Example|
|---|---|
|Object keys|`#/variables/config/$.database.host`|
|List index|`#/variables/payload/$.0.account_id`|
|DataFrame rows|`#/tasks/<uuid>/success/$.rows.0.account_id`|
|First row, one column|`#/tasks/<uuid>/success/$.country`|

`$.rows` turns a DataFrame into a list of row dicts. `$.<column>` fails on an empty frame; guard it (`workflow-no-data-guard`).

## Render timing

- Workflow variables render once at job start, in one pass: one cannot reference another, but can use `payload` and builtins.
- Task settings render just before the task runs. Its own `settings.variables` render after it ran, so they may reference its result, and are then published as `#/variables/<name>` for later tasks. If that render fails, the task ends `failure`.

## Builtins

Arguments split on every comma and are trimmed. One pair of outer quotes is removed; quotes do not protect a comma. A `#/…` argument is resolved, quoted or not. An unknown name fails with `Function 'x' not found.`

|Name|Returns|
|---|---|
|`get_start_date_last_month`, `get_end_date_last_month`|`YYYY-MM-DD` text|
|`get_start_last_month`, `get_end_last_month`|ISO timestamp text|
|`get_last_month_period`|`October 2026`. Args: language (`EN` or `NO`, upper case), then timezone|
|`get_iso_timestamp_now`, `get_unix_timestamp_now`|Now as ISO text, or epoch integer|
|`get_day_of_month`, `get_previous_day_of_month`, `get_hour`, `get_previous_hour`|Integer|
|`get_current_date`|A date object, not text. Prefer `get_iso_timestamp_now` in string settings.|
|`new_uuid4`|Uuid text|
|`str_join`|Arguments concatenated in order, no separator|
|`get_column_as_list`|Args `column`, dataframe: unique values|
|`get_value_from_dataframe`|Args `index`, `column`, dataframe|
|`is_empty`, `is_string_empty`, `is_list_empty`, `is_dict_empty`, `is_dataframe_empty`|Boolean|
|`dataframe_to_json_array`|DataFrame rows as JSON text|
|`json_parse`|JSON text parsed to a value|

Time builtins take an optional IANA timezone as last argument (default `UTC`): `@{get_start_date_last_month, Europe/Oslo}`.

A separator is its own `str_join` argument:

```json
{"path": "@{str_join, #/variables/base, '/', #/variables/name}"}
```

`@{str_join, #/variables/base, #/variables/name, /}` appends the slash last. A comma inside a literal splits it into two arguments and is lost, so `json_parse` cannot take inline JSON with commas.

## Secrets

`@{get_secret, <key>}` is not a builtin. The workflow dispatcher replaces it inside any string of the job before the worker starts; the key has no spaces. Do not put raw credentials in settings, variables, or payloads. See `ds-vault`.
