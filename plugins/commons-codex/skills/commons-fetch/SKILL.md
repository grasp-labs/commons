---
name: commons-fetch
description: ds-fetch, read-only SQL (DuckDB) over the Commons datalake. Find datasets, name gold, silver and bronze tables, write efficient aggregate queries, and respect limits. Use for any data question against a tenant's lake, via the query tool or the REST API.
---

# ds-fetch

`https://grasp-daas.com/api/fetch[-dev]/v1`. Read-only DuckDB over the tenant's Parquet lake.
You only see datasets, owners and partitions you are granted (see Access).

## Endpoints

| Call | Use |
|---|---|
| `GET /dataset/?layer=gold&name=&search=&limit=` | Datasets: `name`, `columns`, `row_count`, `byte_size`, `partition_columns` |
| `GET /dataset/{name}/` | One dataset |
| `POST /query/validate/` `{"sql"}` | Parse and authorize only |
| `POST /query/` `{"sql"}` | → `{columns, rows, row_count, truncated, elapsed_ms}` |

## Table names

| Layer | SQL name | Notes |
|---|---|---|
| Gold | `gold."<dataset-uuid>"` | Published table. SCD2: current rows `WHERE _valid_to IS NULL` |
| Silver | `silver."<pipeline-id>/<job-id>"` | One run's typed rows |
| Bronze | `bronze."<pipeline-id>/<job-id>"` | One run's raw rows |

Filter runs of one pipeline with `?prism=<pipeline-id>`.

## Limits

One `SELECT` or `WITH … SELECT`; allowlisted functions only (no `range`, `generate_series`,
`read_*`: build a calendar from the data); SQL ≤ 64 KiB; ≤ 25 s (504 after); inline result ≤ 100,000 rows or
8 MiB (then `truncated: true`). Narrow by partition columns and time first.

## Query well

```sql
SELECT date_trunc('month', invoice_date) AS month, count(*) AS n, sum(net) AS net
FROM gold."<uuid>"
WHERE _valid_to IS NULL AND invoice_date >= DATE '2026-01-01'
GROUP BY 1 ORDER BY 1
```

- Aggregate in SQL; return the answer, not the rows. Select named columns, never `*` on personal data.
- Check shape first: `GET /dataset/{name}/` or tool `preview {rows: 0}`.
- Use `validate` before an expensive query.

## Access

Fetch holds no permissions; ds-iam decides. Three layers narrow what a query reads:

1. **Tenant**: the lake root comes from the token's tenant. No SQL or grant reaches another one.
2. **Dataset**: only granted datasets exist in the query session. Ungranted and missing are both
   `unknown_dataset` (404 on `/dataset/{name}/`), so names cannot be probed.
3. **Partition**: each gold file has the path `gold/<id>/owner_id=<owner>/<key>=<value>/…`. Files
   outside your allows, or inside a deny, are dropped before DuckDB reads them. Deny wins.

So:

- The same SQL gives different users different rows. `WHERE owner_id =` an owner you cannot see
  returns 0 rows, not an error.
- IAM filters files, so only partition columns (`owner_id`, gold `partition_keys`) can be
  restricted. To restrict on another column, make it a partition key. Runs are all or nothing.
- Columns never depend on grants; `preview` sizes and row counts cover granted files only.

| Action | Allows |
|---|---|
| `fetch:listDataset` | `GET /dataset/`, tools `ls /datasets`, `text_to_sql` |
| `fetch:getDataset` | `GET /dataset/{name}/`, tool `preview` |
| `fetch:query` | `POST /query/`, tools `query`, `plot`, inline `export`, `preview` sample rows |
| `fetch:export` | `POST /exports/`, bulk `export`. Also needs `fetch:query` on every dataset read; rows are the intersection, re-checked when the export runs |

### Resources

```text
crn:aic::fetch::dataset:gold/<dataset-id>[/owner_id=<owner>[/<key>=<value>/…]]
crn:aic::fetch::dataset:<bronze|silver>/<pipeline-id>/<job-id>
```

- Scope is empty; the owner is in the path. `crn:aic:<owner>:fetch::dataset:**` matches nothing.
- Segments keep path order: `owner_id`, then `partition_keys` as declared. Values match literally
  (`*` inside a value is not a wildcard) with storage escaping: `department=eu%2Fnorth` is one
  segment.
- Conditions: only `resource.path[N]` with `StringEquals`; any other is a 403 before reading.

| Pattern after `dataset:` | Caller sees |
|---|---|
| `**` | Every gold dataset and run |
| `gold/**` | Every gold dataset |
| `gold/<id>` | All of `gold."<id>"` |
| `gold/<id>/owner_id=<owner>/**` | That owner's rows |
| `gold/<id>/*/department=finance/**` | `department=finance` rows, any owner (`department` is the first partition key) |
| `gold/<id>/**/department=finance` | Same, when `department` is the last partition key |
| `*/<pipeline-id>/*` | Every bronze and silver run of that pipeline |
| `silver/<pipeline-id>/<job-id>` | That one run |

### Policies

Managed, bind instead of writing your own where they fit: `FetchReadOnlyAccess` (list, describe and
query the whole lake; no export), `FetchGoldReader` (every action, gold only), `FetchCatalogueOnly`
(list and describe).

Owner and partition grants name tenant dataset ids, so the tenant writes them:

```json
{"name": "AcmeInvoicesReader", "status": "active", "statements": [
  {"sid": "AcmeRows", "effect": "allow",
   "actions": ["fetch:listDataset", "fetch:getDataset", "fetch:query"],
   "resources": ["crn:aic::fetch::dataset:gold/<invoices-id>/owner_id=<acme-owner-id>/**"]},
  {"sid": "NoPeopleData", "effect": "deny", "actions": ["fetch:*"],
   "resources": ["crn:aic::fetch::dataset:gold/<invoices-id>/*/department=people/**"]}]}
```

`SELECT owner_id, department, count(*) FROM gold."<invoices-id>" GROUP BY ALL`:

| Caller | Result |
|---|---|
| `FetchReadOnlyAccess` | Every owner and department |
| `AcmeInvoicesReader` | Acme's rows only, no `people` |
| `FetchCatalogueOnly` | 403, no `fetch:query` grant |
| No grant on the dataset | `unknown_dataset` |

A grant change applies within IAM's 60 s cache; the result cache is keyed by the caller's effective
grants, so cached rows never cross grant sets. Debug: `GET /principal/{sub}/policies/`
(`commons-iam`), then match action and CRN.

## Tools

`ls /datasets/gold` → `preview {path, rows: 0}` (gives `sql_ref`) → `text_to_sql` → `query {paths,
sql, max_rows}` → `plot {sql, paths, block, keys, measures}` → `report` for several visuals → `export {path, format}`. The full
`query` result is stored as a file; only `max_rows` (default 100) come back inline. Past 100,000
rows, `export {sql, paths, format}` writes the whole result.

## Clients

Python `ds-fetch-py-sdk` (includes the `aic-fetch` CLI). Data safety: `commons-safety`.
