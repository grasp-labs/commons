---
name: Workflow no-data guard
slug: workflow-no-data-guard
domain: workflow
description: Stop a workflow branch, or take another one, when a read or filter returns no rows, using the channel guard (allow_empty, skip cascade) or a choice with a rule and a default branch.
when_to_use: A workflow must stop, or take another branch, when a read or filter returns no rows, or a write, join, SQL or email task ran on an empty frame.
prefer_skills: []
related_tools: [ls, schema, write]
examples: [playbook/workflow/examples/workflow-no-data-guard.json]
---

# Workflow no-data guard

## Goal

A dataset read that returns no rows is still `success`. A dataset write bound to an empty frame succeeds and writes nothing. Nothing stops by itself: put a channel guard on the frame when later work must not run, or a choice when other work must run instead. Payloads for both: `playbook/workflow/examples/workflow-no-data-guard.json`.

## Channel guard

Type `ds.workflow.task.control.condition.channel-guard`, setting `allow_empty` (default false), port `input` (single, optional).

1. Guard: a dependency row to the read (or to the filter that can drop every row), and that task's `success` bound to `input`.
2. Gated tasks: a dependency row to the guard, `condition: all-success`, and their data bound from the guard's `success`. The guard passes the same frame through.

|Guard input|Guard result|
|---|---|
|Frame with rows|`success`, the frame as success content|
|Zero rows, or zero columns|`skipped` (412, `DS_TASK_CONDITION_NOT_MET_ERROR`)|
|`null`: no binding, or the bound channel had no content|`skipped`|
|Empty, with `allow_empty: true`|`success`|

- The skip cascades: every `all-success` task behind the guard is skipped too. Skipped tasks do not fail the job.
- A task that depends on the read and binds the read directly is not gated.
- A task behind the guard with `condition: always` still runs, and its binding to the skipped guard is `null`.
- Guard before a join, an SQL query, or a `$.<column>` reference. A frame with zero columns fails the join (`Both DataFrames must have at least one column to perform a merge.`) and the SQL task (`Need a DataFrame with at least one column`); the reference fails on any empty frame.
- A read over a moving window (variables in `overrides`) returns an empty frame when nothing changed. Guard it to skip the rest of the branch.

## Else branch

Use a choice (`ds.workflow.task.control.condition.choice`) only when another branch must run, for example a mail when there are no rows.

- Bind the read's `success` to port `inputs` with `entry: rows`. Set `expression` to `len({{rows}}) > 0`.
- `choices`: `{type: rule, value: true, downstream: {id, name}}` for the rows branch and `{type: default, downstream: {id, name}}` for the empty branch. `value` keeps its JSON type: `true` is not `"true"`.
- Each branch task needs a dependency row to the choice, not to the read. The read is already an ancestor through the choice. A task that depends on the choice and is named in no selected choice is skipped.
- The choice passes no data: its success content is `null`. Bind branch data from the read, not from the choice.
- An expression error or an unknown `{{key}}` gives no result, and the `default` branch runs (nothing runs when there is no default). The choice still ends `success`, so a typo sends every run down the empty branch. Test the expression on real data.
- A task that joins the branches needs `always` or `any-success` and cannot bind the branch that did not run.

## Playbooks

- `workflow-control`
- `workflow-io`
- `workflow-bindings`
- `workflow-run-conditions`

## Pitfalls

|Symptom|Cause|
|---|---|
|Write or mail ran with no rows|Task bound to the read, or no dependency row to the guard|
|Guard skips although rows exist|Nothing bound to `input`, or the wrong channel bound|
|Empty branch runs on every job|Expression error, or `value` type mismatch, falls to `default`|
|`Input dict values must be pandas DataFrame instances` behind a guard|`always` task bound to a skipped guard|
|Join after the branches is skipped|Its condition is `all-success` or `all-done`|
