---
name: "ds-fetch: datalake access"
slug: ds-fetch
domain: service
description: "Playbook for reading the datalake through ds-fetch: gold datasets versus bronze/silver pipeline runs, discovery before SQL, the DuckDB SELECT dialect and function allowlist, row/size/time limits, history rows, caching and freshness, and IAM grants down to owner and partition."
when_to_use: "Answering a question from tenant data in the lakehouse, choosing which dataset or run to read, writing or debugging SQL against /datasets, explaining a fetch error, truncated result or stale number, or granting lake access by dataset, owner or partition and explaining why two users get different rows."
prefer_skills: []
related_tools: [ls, preview, query, text_to_sql, plot, export]
examples: [playbook/service/examples/ds-fetch-access.json, playbook/service/examples/ds-fetch-access-finance.json, playbook/service/examples/ds-fetch-access-pipeline.json]
---

ds-fetch runs read-only SQL over the tenant's Parquet lake. Each tool has
its own playbook (`preview`, `query`, `text_to_sql`).

## What is in the lake

- **Gold dataset**: `/datasets/gold/<dataset-id>`, SQL
  `gold."<dataset-id>"`. Long-lived and deduplicated across runs. Start
  here for business questions.
- **Run**: `/datasets/<bronze|silver>/<pipeline-id>/<job-id>`, SQL
  `silver."<pipeline-id>/<job-id>"`. The files one pipeline job produced.
  A snapshot run is the whole source; an incremental run only the
  changes. Never treat a run as the dataset over time.
- Names contain `-`, so always double-quote the id. IDs are lowercase
  UUIDs. Other layers are not served.
- Gold `key=value` folders are partition columns; `owner_id` is the first
  partition of a gold dataset.
- Gold with history keeps every version of a row. Current rows are
  `_valid_to IS NULL`; `preview` reports this as `history_mode: scd2`
  with a `current_rows_predicate`. Forgetting it inflates every count.

## Sequence

1. Discover: `ls /datasets` (or `/datasets/gold`, `/silver`, `/bronze`).
   The list holds only datasets you are granted.
2. Describe: `preview` each dataset you will read, for columns, types,
   partitions, the exact `sql_ref` and history mode.
3. Query: one statement, all aggregation in SQL. Never compute totals,
   averages or counts from returned rows.
4. Only if you cannot write the SQL, `text_to_sql` drafts it; it does
   not run it.

## SQL rules

- DuckDB dialect. Exactly one `SELECT` or `WITH … SELECT`, at most
  64 KiB. Joins across datasets are fine (up to 10 paths per `query`).
- Reference datasets only by name. Paths, table and series functions
  (`read_parquet`, `range`, `generate_series`, `information_schema`,
  `duckdb_tables()`, settings, `ATTACH`) are rejected as `not_allowed`.
  Build a calendar from the data (`SELECT DISTINCT date_trunc('month', …)`).
- Functions must be on the allowlist: common aggregates, window
  functions, math, string, regex, date/time, list/struct helpers,
  `coalesce`/`ifnull`/`nullif`/`if`. There are no JSON functions.
  `LIMIT … PERCENT` is not allowed.
- Columns are matched by name across files; a column missing from a file
  reads as NULL. If files disagree on a column's type, reading that
  column fails with `invalid_query` until the data is fixed.
- Filter on partition columns and select only needed columns: storage is
  columnar and partition filters skip files.
- Rows have no order without `ORDER BY`.

## Limits

- Inline result: at most 100,000 rows or 8 MiB, then cut and marked
  `truncated`.
- 25 s per query, then `504`: narrow the filter or aggregate more.
- Fair use: 60 queries per minute and 2 concurrent per principal; 1200
  per minute and 40 concurrent per tenant. `429` carries `Retry-After`.
- Past the inline ceiling, `export` with `sql` + `paths` writes the
  whole result to a file (see `export`).

## Freshness and caching

- Results are cached for 5 minutes per tenant, SQL and effective grants;
  new data in a dataset invalidates only queries that read it.
- Data written seconds ago may not be visible yet. Use `query` with
  `fresh: true` to re-list storage and bypass the cache; it is slower.
- If files vanish mid-query (a gold commit), fetch reruns once; still
  missing is `503` with `Retry-After`.

## Access

- IAM filters per file; deny wins. Resource
  `crn:aic::fetch::dataset:gold/<id>/owner_id=<owner>/<key>=<value>/…`
  or `…:<bronze|silver>/<pipeline-id>/<job-id>`. Scope is empty.
- Patterns after `dataset:`: `gold/<id>/owner_id=<o>/**` one owner,
  `gold/<id>/*/department=finance/**` first partition key, any owner,
  `*/<pipeline-id>/*` a pipeline's runs.
- Same SQL, different rows per user; an owner you cannot see gives
  0 rows, not an error. Never assume you see all of a dataset.
- Only partition columns can be restricted; runs are all or nothing.
- `fetch:listDataset`/`getDataset` describe, `fetch:query` reads,
  `fetch:export` also needs `fetch:query`. Managed:
  `FetchReadOnlyAccess`, `FetchGoldReader`, `FetchCatalogueOnly`.
  Examples: `ds-fetch-access` (owner, deny), `-finance`, `-pipeline`.
- Ungranted and missing are both `unknown_dataset`; use `ls /datasets`.

## Errors

| Code | Do |
| --- | --- |
| `syntax_error`, `unknown_column` | Fix the SQL against `preview` columns |
| `unknown_dataset` | Wrong id, unquoted name, or no grant |
| `not_allowed` | Remove the function, path or second statement; for `range` or `generate_series`, derive the series from a dataset |
| `invalid_query` | Type mismatch, often across files; cast or report |
| `resource_limit` | Aggregate earlier, filter partitions |

Outside AI Commons, the Python package `ds-fetch-py-sdk` wraps the same
API (`query`, `validate`, `datasets`, `dataset`).
