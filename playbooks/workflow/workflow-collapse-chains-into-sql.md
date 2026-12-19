---
name: Collapse workflow chains into SQL
slug: workflow-collapse-chains-into-sql
domain: workflow
description: Replace a chain of join, rename, filter, cast, concat and aggregate workflow tasks with one DuckDB sql-query task - table names from binding entry, the task-to-SQL mapping, a status column for valid and invalid rows, and the float-id and empty-frame traps.
when_to_use: A workflow has a long chain of join, rename, filter, or type tasks that should be one SQL task, or an SQL task fails on a missing table, an empty input, or a join that matches nothing.
prefer_skills: []
related_tools: [ls, cat, schema, write, rm]
examples: [playbook/workflow/examples/workflow-collapse-chains-into-sql.json]
---

# Collapse workflow chains into SQL

## Goal

Replace a chain of join, rename, filter, and type tasks with one `ds.workflow.task.operational.transformation.sql-query` task. `settings.query` is DuckDB SQL. Each binding into port `inputs` (map, optional) registers its DataFrame as a table named by `target.entry`. One SQL task returns one table: the query result is its success content.

Payloads: `playbook/workflow/examples/workflow-collapse-chains-into-sql.json`.

## Steps

1. `ls /config/workflows/<uuid>/tasks` and `cat` the chain. Note the frames that enter it and the tasks that consume its end.
2. `write /config/workflows/<uuid>/tasks`: the SQL task, with one binding per entering frame (`channel: success`, its own `entry`).
3. `write /config/maps/workflow-task-dependencies` so each bound producer is an ancestor of the SQL task. The old chain is gone, so that is a row to each entering frame unless some other path remains.
4. Point the consumers' `bindings` and dependency rows at the SQL task.
5. `rm /config/workflows/<uuid>/tasks/<task-uuid>` for each replaced task.

## Rules

- `entry` is the table name: a plain SQL identifier, unique within the task, and not `query` (it collides with the engine argument and the task fails).
- The database is in memory and new for every task. Only bound frames exist; any other name fails with `Catalog Error: Table with name x does not exist!`.
- Every bound value must be a DataFrame with at least one column.
- `query` is rendered only as a whole value. A `#/variables/…` reference inside the SQL text is not substituted, and `str_join` splits SQL on every comma (`workflow-context-references`). Bring a runtime value in as a bound frame instead.
- Valid and invalid rows: one SQL task adds a `status` column, then two small SQL tasks select `status = 'valid'` and the rest from that frame.
- Put a channel guard in front of an email. A dataset write of an empty frame already succeeds and writes nothing (`workflow-no-data-guard`).

## Node to SQL

|Task|SQL|
|---|---|
|join|`LEFT JOIN` or `INNER JOIN` with `ON`|
|rename|`col AS new_name`|
|filter-columns|the `SELECT` list|
|filter-values, query|`WHERE`|
|derived-columns|an expression, or `concat_ws(sep, a, b)`|
|dtypes|`CAST(col AS type)`|
|aggregate|`GROUP BY`|
|concat|`UNION` drops duplicate rows, as concat does by default; `UNION ALL` keeps them. Both match columns by position. `UNION ALL BY NAME` matches by name, as concat does.|
|Several "invalid" filters|one `CASE … END AS status`|

Rows held back for a later run (missing master data, status `postponed`) need an age limit, for example `WHERE created_at >= now() - INTERVAL 14 DAY`. Without it, rows that never become valid are reported on every run.

## Pitfalls

- An id column with an empty cell is often read as float, so `100` becomes `100.0` after `CAST(x AS VARCHAR)` and the join misses. Normalise both sides with `regexp_replace(CAST(x AS VARCHAR), '\.0$', '')`.
- A frame with zero columns (some empty reads) cannot be registered: `Need a DataFrame with at least one column`. Zero rows with columns is fine. Guard the source first (`workflow-no-data-guard`).
- A producer that was skipped, or that is not an ancestor, fails the SQL task at bind time (`Producer task run info not found`); a bound channel without content fails it with `Input dict values must be pandas DataFrame instances` (`workflow-bindings`).
- An SQL error fails the task with the DuckDB message. A failed SQL task has no failure content to bind.

|Symptom|Cause|
|---|---|
|`Table with name x does not exist`|Table name differs from the binding `entry`|
|Join returns no matches|Keys differ as text (`100` against `100.0`)|
|Fewer rows than the concat task gave|`UNION` where `UNION ALL` was needed|
|Columns shifted after a union|Matched by position; use `BY NAME`|

## Playbooks

- `workflow-rows`
- `workflow-combine`
- `workflow-columns`
- `workflow-bindings`
- `workflow-no-data-guard`
