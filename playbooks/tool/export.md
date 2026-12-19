---
name: "export"
slug: export
domain: tool
description: "Playbook for the export tool: saving a plot visual, a report or a table as Excel, PDF, PNG, SVG, CSV, JSON or Parquet, choosing the source, CSV options for Excel in Nordic locales, bulk exports past 100,000 rows, and collecting a running export."
when_to_use: "A user wants a file to download, share or put in a board pack: Excel or PDF of a visual or a report, an image of a chart, or the rows as CSV, JSON or Parquet."
prefer_skills: []
related_tools: [export, plot, report, query, inspect, ls]
examples: []
---

`export` turns a visual, a report or a table into a stored file. It runs no model
and changes no number: the file holds exactly the source's values, and
the same source gives the same bytes. The result is a `/files/<uuid>`
reference (`artifact_file_id`), never inline bytes.

## Source: exactly one

- `path` to a `plot` visual: `xlsx` or `pdf` for the whole visual; `png`
  or `svg` for one chart block; `csv`, `json` or `parquet` for one
  block's table. `block` picks which (default: the first that fits).
- `path` to a `report`: `xlsx` or `pdf` only, the whole report.
- `path` to a `query` result file: `xlsx`, `csv`, `json`, `parquet`.
- `sql` + `paths`, as for `query` and under its SQL rules (no `range` or
  `generate_series`): the same table formats, any size. One plain sheet,
  no charts or outline; for a formatted workbook, `plot` first.
- `data`: only a table you genuinely hold.

A table becomes a PDF or an image by plotting it first (`block: table`).
Export never re-runs a visual's statements: the file shows what the chat
showed.

## Formats

- `xlsx`: numbers as numbers with formats, report outline, variance
  formulas, native charts, a lineage sheet.
- `pdf`: A4, the visual's charts and tables, title and period on the
  first page, a lineage appendix. A report opens with its summary and
  contents, then a page per section; `pdf: {sections: flow}` runs short
  sections on. At most 2,000 rows per table, 4,000 across a report.
- `png` / `svg`: `image: {width, scale, theme}` for Slack, Teams, email.
- `csv`: `{delimiter, decimal, header, quote, null, line_ending, bom}`.
  **For Excel in nb, da, sv or pl**: `delimiter: ";"`, `decimal: ","`,
  `bom: true`. `formula_safe` stays on unless the user needs raw cells.
- `json`: `shape: records | ndjson`; decimals are exact strings by
  default (`decimals: number` only when the user asks).
- `parquet`: typed and exact, for other tools and data products.

`filename` without extension; the default is title and period.

## Bulk: past 100,000 rows

Only `sql` + `paths` go past the inline ceiling. The export then runs in
the background:

- A result with `status: running` is not a failure. Tell the user it is
  in progress and call `export` again **with the same arguments** a
  little later; that collects the file. Do not change arguments, or a
  second export starts.
- Excel stops at 1,048,576 rows; past it, use `csv` or `parquet`.
- Very large results (past 64 MiB of Parquet) are refused with a key to
  split by: export per year, per company, and so on.
- `unauthenticated` asks the user to sign in again, then repeat.

## Rules

- Row order is the source's: add an `ORDER BY` over a unique key for a
  reproducible file.
- Each call stores a new file under `exports/`, deleted after 7 days;
  `ls`, `info` and `rm` apply. Repeating a running bulk export collects the same one.
- It runs under the user's access: a dataset or file they cannot read
  fails like one that does not exist.
- `validation` names the argument and the fix
  (`format: pdf needs a plot visual; plot this table with block table
  first`); fix the call in one step.
