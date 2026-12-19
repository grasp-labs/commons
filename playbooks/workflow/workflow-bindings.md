---
name: Workflow bindings and ports
slug: workflow-bindings
domain: workflow
description: Wire data between workflow tasks with bindings - task-ref and variable sources, success and failure channels, single, list and map ports, entry keys, dependency rows, and the errors raised at bind time.
when_to_use: User is wiring workflow data between tasks, ports, bindings, dependency edges, channels, single list or map ports, or asks why an input is empty or a task fails on its bindings.
prefer_skills: []
related_tools: [schema, write]
examples: [playbook/workflow/examples/workflow-bindings.json]
---

# Workflow bindings and ports

## Goal

Scheduling and dataflow are separate. The runtime never infers an input value from an upstream task.

|Edge|Written as|Intent|
|---|---|---|
|Control|`write /config/maps/workflow-task-dependencies` `{workflow_task_id, dependency_id}`|`workflow_task_id` waits on `dependency_id`. No data moves.|
|Data|`bindings` list on the task|The only way a port receives a value.|

A task record has no `upstream` field; the runtime derives it from the dependency rows. A binding adds no control edge and an edge fills no port. Write order: `playbook/workflow/examples/workflow-bindings.json`.

## Producer must have run

Nothing checks a binding when the task is written. A `task-ref` resolves when the consumer starts. The producer must be an ancestor: walk dependency rows back from the consumer. The scheduler waits on direct rows only, and that wait follows the path. `TaskA -> TaskB -> TaskC`: TaskC may bind TaskA, because TaskB waited for TaskA. A row from TaskC to TaskA changes nothing. A binding adds no row. No path, and the consumer can start first and fails with `Producer task run info not found`.

The same error: skipped, not selected, or `breakpoint: true`. The scheduler stores no run, and another row does not create one. A task on `always`, or `any-success` beside a sibling that ran, must not bind it. A channel guard that skips itself did run: its `success` binds `null`.

`condition` reads only direct rows. An `any-failure` handler still names each watched task; that row carries no data (`workflow-run-conditions`). A choice branch binds the producer the choice already waits on (`workflow-control`).

## Port kind

Port names and kinds come from the task registry.

|Kind|Several bindings to one port|Value the task sees|
|---|---|---|
|`single`|No: `Duplicate binding for port 'x'`|One value. `target.entry` is rejected.|
|`list`|Yes, in binding order|A list. Unbound is `[]`. `target.entry` is rejected.|
|`map`|Yes, each with a unique `target.entry`|A dict keyed by `entry`. Unbound is `{}`.|

A required port that is unbound, or bound `null`, fails with `missing required input port bindings: ['x']`. A port the task does not declare fails with `Binding port 'x' not declared on task`. Binding errors fail the consumer task at run time, not the write. Tasks without ports ignore `bindings`.

|`channel`|Value|
|---|---|
|`success` (default when omitted)|Producer success content|
|`failure`|Producer error content|

An arm the producer did not produce binds `null`, for example `failure` of a successful task. In a map or list port the `null` reaches the task, which fails with `Input dict values must be pandas DataFrame instances` or `Input must be a list of pandas DataFrame instances`. Metadata is not a channel: read it with `#/tasks/<uuid>/metadata` (`workflow-context-references`).

## Wire shape

Task output into a named SQL input:

```json
{"source": {"kind": "task-ref", "channel": "success", "ref": {"id": "<producer-uuid>", "name": "<producer-name>"}},
 "target": {"kind": "port", "port": "inputs", "entry": "orders"}}
```

Job variable into a port (no `channel`):

```json
{"source": {"kind": "variable", "name": "payload"}, "target": {"kind": "port", "port": "payload"}}
```

A variable source is stored as `#/variables/<name>` and rendered at bind time. An unknown name fails with `Context reference not found`.

## Ports that matter

|Task|Port|Kind|
|---|---|---|
|create, update, delete, upsert|`input`|single, required|
|join|`left`, `right`|single, required|
|concat|`inputs`|list, required|
|sql-query|`inputs`|map, optional. `entry` is the SQL table name.|
|python|`inputs`|map, optional. `entry` is the `main(**kwargs)` name.|
|choice|`inputs`|map, optional. `entry` is the `{{key}}` in the expression.|
|email|`named_inputs`|map, optional. `entry` names the attachment.|
|input source|`payload`|single, required|
|channel guard|`input`|single, optional|
|other transforms (rename, dtypes, filter-values, aggregate, ...)|`input`|single, required|
|read, list, rename dataset, purge, sleep, collect-errors|none|settings only|

`schema /config/workflows/<uuid>/tasks` with a `type` returns that task's settings. It does not list ports or `bindings`.

## Playbooks

- `workflow-run-conditions`
- `workflow-context-references`
- `workflow-no-data-guard`

## Pitfalls

|Symptom|Cause|
|---|---|
|`Producer task run info not found`|No path to the producer, or it was skipped, not selected, or stopped at a breakpoint|
|`MAP collection port 'inputs' requires target.entry.`|Map binding without `entry`|
|`target.entry is only valid for MAP kind ports`|`entry` on a single port|
|`Duplicate map entry 'k' for port 'inputs'`|Two bindings share an `entry`|
|Input is `[]` or `{}`|No binding on a list or map port|
