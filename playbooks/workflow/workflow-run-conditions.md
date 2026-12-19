---
name: Workflow run conditions
slug: workflow-run-conditions
domain: workflow
description: Decide when a workflow task runs with condition (always, all-done, all-success, any-success, all-failure, any-failure), severity (critical, minor), breakpoint, choice branch selection, and failure paths.
when_to_use: User is setting when a workflow task runs, condition, severity, critical vs minor, all-success, any-failure, or a failure path, or asks why a task was skipped or why the job failed.
prefer_skills: []
related_tools: [schema, write]
examples: [playbook/workflow/examples/workflow-run-conditions.json]
---

# Workflow run conditions

## Goal

`condition` decides whether a task runs once its direct upstream tasks (dependency rows) are terminal. It moves no data: bindings stay explicit (`workflow-bindings`). `condition` and `severity` are both required when a task is created; do not rely on a default.

|`condition`|True when|
|---|---|
|`always`|Always.|
|`all-done`|Every upstream ended `success` or `failure`. A `skipped` or `cancelled` upstream makes it false.|
|`all-success`|Every upstream is `success`. A `skipped` upstream makes it false.|
|`any-success`|At least one upstream is `success`.|
|`all-failure`|Every upstream is `failure`.|
|`any-failure`|At least one upstream is `failure`.|

A task that exceeds its `settings.timeout` ends `failure`. A dataset write with some failed batches also ends `failure` (`workflow-io`).

## Order of checks

1. `breakpoint: true`: the task is `cancelled` (499, `DS_TASK_BREAKPOINT_ERROR`) and never runs.
2. No upstream: the task runs. Its `condition` is not evaluated.
3. Wait until every direct upstream is terminal. `any-failure` does not fire while another upstream is still running.
4. Branch selection: if an upstream choice selected tasks and this one is not among them, it is skipped, also with `always`.
5. `condition` against the upstream statuses.

Not met means status `skipped` (412, `DS_TASK_CONDITION_NOT_MET_ERROR`, `Condition not met`). Skips cascade: below a `skipped` upstream only `always` is true; `all-success`, `all-done` and `any-failure` are all false.

A task can pass its condition and still fail on its bindings. A path makes the producer finished (`workflow-bindings`); `condition` still reads only the direct rows.

## Severity

|`severity`|Effect|
|---|---|
|`critical`|A `failure` of this task fails the job.|
|`minor`|A `failure` is tolerated. The job can still end `success`.|

- The job is `failure` when any `critical` task ended `failure`, or the job itself timed out. `skipped` and `cancelled` tasks do not fail it.
- Severity does not change the condition table. A failed `minor` upstream still makes `all-success` false downstream.
- A handler does not clear a failure. A `critical` task that failed fails the job even when an `any-failure` task ran after it. Make the task `minor` when the handler makes the failure acceptable.
- `status /state/jobs/<id>` shows the job; its `details.errors` lists the failed tasks.

## Failure paths

Error handling is graph structure, not a task setting:

|Need|Wiring|
|---|---|
|Notify on failure|Email task with a dependency row to every watched task, `condition: any-failure`, `severity: minor`|
|Act on failed rows|Bind `channel: failure` of a dataset write. Only dataset writes put rows there; a failed transform binds `null`.|
|Run on either outcome|`all-done` on a task behind tasks that ran, `always` when one of them may be skipped|
|Error text in a setting|`#/tasks/<uuid>/result/$.error.message` of a task that failed (`workflow-context-references`)|

Do not use collect-errors as the failure report: it returns an empty frame (`workflow-functional`).

## Branching

`ds.workflow.task.control.condition.choice` has `settings.expression` and `settings.choices[]` of `{type, downstream: {id, name}, value}`, `type` being `rule` or `default`. Every task that depends on the choice and is not selected is skipped. A selected task still evaluates its own `condition`. A task that joins branches needs `always` or `any-success`, and cannot bind the branch that did not run. Details: `workflow-control`.

Full payloads: `playbook/workflow/examples/workflow-run-conditions.json`.

## Playbooks

- `workflow-bindings`
- `workflow-control`
- `workflow-no-data-guard`
- `workflow-functional`
- `workflow-io`

## Pitfalls

|Symptom|Cause|
|---|---|
|Task `skipped`, `Condition not met`|An upstream was skipped or failed under `all-success`, or a choice did not select it|
|Job `failure` although the handler ran|The failed task is `critical`|
|`any-failure` handler never runs|Its upstream was `skipped`, not `failure`|
|First task ignores its `condition`|It has no dependency row, so it always runs|
|Task `cancelled`|`breakpoint: true`|
|`Pipeline scheduling made no progress`|Dependency cycle|
