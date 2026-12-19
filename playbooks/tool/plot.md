---
name: "plot"
slug: plot
domain: tool
description: "Playbook for the plot tool: turning a lakehouse statement or a held table into a stored chart or table visual, keys and measures, marks, row roles for reports, baselines and variances, formats, drill-down, and reading the result."
when_to_use: "A user wants a chart, a table, a report or a comparison against budget or last year, from lakehouse data or a table you hold. Explaining the visual afterwards is inspect's job; gathering several into one document is report's; turning it into Excel, PDF or an image is export's."
prefer_skills: []
related_tools: [plot, query, preview, inspect, report, export, cat]
examples: []
---

`plot` runs one statement, binds its rows to a **chart** or a **table**,
optionally against **baselines**, and stores the result as a visual
file. Every number in it was computed by DuckDB or ds-tools; none
passes through you. Same source and arguments, same file.

## Source: exactly one

- `sql` + `paths`: as for `query`; no `range` or `generate_series`.
  Preview first. `plot` reads the whole result; one ds-fetch cut off
  (100,000 rows or 8 MiB) is refused, so aggregate in the SQL.
- `data`: `{columns: [{name, type}], rows}`, only for a table you
  genuinely hold. **Never copy rows from a `query` result**: pass the
  statement instead.

Aggregate, filter and compute subtotals in the SQL (`GROUP BY ROLLUP`,
`UNION ALL`). `plot` never sums displayed rows.

## Binding

- `block`: `chart` or `table`.
- `keys`: 1–2 columns naming a row: the axis or row label, then the
  series. Unique in the result.
- `measures`: 1–8 numeric columns. Several on a `bar` chart stand side
  by side on one scale.
- `sort`: `keys` (default, time order for dates) or `measure`
  (descending). The SQL's order is not used.
- `order`: a column the rows go by instead of the keys (a line
  number). Not with `sort: measure`.
- `limit`: additive measures only (sums, counts).
- `labels`: name every column the reader sees.
- `verdict`: judge each row in the SQL; it colours the row. One
  measure.

## Charts

`marks`: up to four layers from `bar`, `line`, `area`, `point`, `tick`,
`rule`, `text`, `rect`, `arc`, `boxplot`. The first layer and `text`
draw the measures; later layers draw the baselines when there are any.
`{mark, field}` chooses a field (`baseline:<id>`, `variance:<id>`,
`variance_pct:<id>`).

| Want | Arguments |
|------|-----------|
| ranking | `marks: [bar, text]`, `orient: horizontal`, `sort: measure` |
| trend vs last year | `marks: [bar, line]`, `baselines: [{id: last-year, shift: P1Y}]` |
| bullet vs budget | `marks: [bar, tick]`, a budget baseline |
| waterfall | `marks: [bar]`, `cumulative: true` |
| heat map | two keys, `marks: [rect]` |
| donut | `marks: [arc, text]` |
| scatter | `marks: [point]`, `x: <number or time column>` |
| every row as a point | `row_number() OVER () AS n` in the SQL, `keys: [n, <series>]`, `marks: [point]`, `x` |

`orient`, `stack` (`zero`, `none`, `normalize`) adjust the drawing only.

- With `x`, the first key still names the row. No baselines, `limit`,
  `role`, `level`, `order` or `orient: horizontal`.
- A numeric series key is shaded along a ramp. For distinct colours
  make it text in the SQL: `'c=' || concurrency AS level`.

## Tables and reports

- `layout`: `rows` (a statement), `tiles` (one tile per measure), `list`
  (flags and exceptions), `grid` (key × key).
- A report is a table with `role` (column holding `detail`, `subtotal`,
  `total`) and `level` (outline depth), produced by the SQL. Rows go in
  key order, not the SQL's: name the line number as `order`.

## Baselines

Up to three, each `{id, label?}` plus either `shift` (ISO 8601 duration
back in time: `P1Y`, `P1M`) or its own `sql` + `paths` (e.g. a budget
product). A shift needs `period: {from, to}` and, in the SQL,
`d >= {{from}} AND d < {{to}}` without quotes. Each measure gets the
baseline, `variance` and `variance_pct`; `better: {measure: lower}`
flips the colour for costs. Missing baseline rows stay null and are
said so.

## Formats

`formats: {measure: {style: number|currency|percent, decimals, scale}}`,
`unit` (`NOK`, `h`, `%`). `scale: auto` picks thousands or millions once
per block. Numbers follow the request locale (`en`, `nb`, `da`, `sv`,
`pl`).

## Drill-down

`drill: {sql, paths}`: the records behind one row, with `{{<key>}}`
replaced by that row's key value. A row is then
`/files/<visual>/tables/<t>/rows/<r>`: `query` it (paths only, no sql)
for its records, `inspect` it for questions about it.

## Result

`{visual, text, resolved}`.

- `visual`: `/files/<id>` (also `artifact_file_id`), `version: 2`.
- `text`: the deterministic description. Quote figures from it. A
  figure it does not hold comes from a `query`, never from reading the
  chart: your numbers are checked against tool results.
- `resolved`: every argument with defaults filled in. To change the
  visual, call `plot` again with `resolved` and one field edited.

Then `inspect`, `report` or `export`. Each call stores a new file.

## Limits and failures

- Chart 2,000 rows, or with `x` what the 4 MB file holds (tens of
  thousands of points); table 10,000 rows, 12 series, 4 MB stored.
- `validation` names the argument and the fix; fix the call in one
  step. `timeout`: a statement exceeded the engine's 25 s ceiling;
  narrow the SQL.
- Visuals of version 1 (the old grid) are no longer read; re-plot.
