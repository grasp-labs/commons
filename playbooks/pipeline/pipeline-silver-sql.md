---
name: Pipeline silver SQL
slug: pipeline-silver-sql
domain: pipeline
description: The pipeline transform object with sql_query and non_null_columns, the DuckDB SELECT grammar ds-config accepts for the silver stage, and the errors a rejected or failing query returns.
when_to_use: Use when the user writes or fixes a pipeline silver transform, sql_query, non_null_columns or a SELECT from bronze, or a silver stage fails with DS_STAGE_SILVER_SQL_INVALID or DS_STAGE_SILVER_NULL_VIOLATION.
prefer_skills: []
related_tools: [preview, query, status]
examples: []
---
# Pipeline silver SQL

## Goal

Silver is one stateless step. The pipeline's `transform` is `{sql_query, non_null_columns}`, both required. There is no mapping list, no per-field `expr`, no `transform_policy`.

> One DuckDB `SELECT ... FROM bronze [AS alias] [WHERE ...]`. Nothing that combines rows.

## Shape

|Field|Rule|
|---|---|
|`sql_query`|One statement, at most 65536 characters and 5000 tokens. Stored without comments|
|`non_null_columns`|Output names that must not be null; `[]` is valid. Each must be an output column of `sql_query`, no duplicates|

```json
{
  "sql_query": "SELECT CAST(OrderID AS BIGINT) AS order_id, trim(Customer) AS customer FROM bronze WHERE Amount IS NOT NULL",
  "non_null_columns": ["order_id"]
}
```

## Accepted

ds-config parses the query when the pipeline is saved and returns 422 on `transform.sql_query` for anything outside this table.

|Part|Accepted|
|---|---|
|Relation|`FROM bronze` or `FROM bronze AS b`. Lower case, no schema, nothing else|
|Select item|A column (`id`, `b.id`, `"Order ID"`) or an expression with `AS name`|
|Operators|`=`, `<>`, `!=`, `<`, `<=`, `>`, `>=`, `+`, `-`, `*`, `/`, `%`, string concatenation, `AND`, `OR`, `NOT`|
|Predicates|`IS [NOT] NULL`, `IS [NOT] TRUE`, `IS [NOT] FALSE`, `IS [NOT] DISTINCT FROM`, `IN (...)`, `LIKE`, `ILIKE`, `BETWEEN`|
|Conditional|`CASE`, `COALESCE`, `NULLIF`, `GREATEST`, `LEAST`, `ifnull`|
|Cast|`CAST(x AS type)`, `x::type`|
|Types|`TINYINT`, `SMALLINT`, `INTEGER`, `BIGINT`, `REAL`, `FLOAT`, `DOUBLE`, `DECIMAL(p,s)`, `BOOLEAN`, `VARCHAR`, `TEXT`, `DATE`, `TIME`, `TIMESTAMP`, `TIMESTAMPTZ`, `INTERVAL`, `UUID`, `BLOB`|
|Typed literals|`DATE '...'`, `TIMESTAMP '...'`, `INTERVAL '1 day'`|
|String|`upper`, `lower`, `trim`, `ltrim`, `rtrim`, `length`, `substr`, `left`, `right`, `concat`, `concat_ws`, `replace`, `lpad`, `rpad`, `reverse`, `split_part`, `strpos`, `starts_with`, `ends_with`, `regexp_matches`, `SUBSTRING(x FROM n FOR m)`, `POSITION(a IN b)`|
|Math|`abs`, `round`, `floor`, `ceil`, `trunc`, `sign`, `power`, `sqrt`, `mod`, `exp`, `ln`, `log10`|
|Date|`date_part`, `strftime`, `strptime`, `EXTRACT(part FROM x)`|

## Rejected

- `SELECT *`, an expression or alias without `AS`, two outputs with the same name ignoring case.
- `JOIN` and comma joins, subqueries, `WITH`, `UNION`, `INTERSECT`, `EXCEPT`, `DISTINCT`, `GROUP BY`, `HAVING`, `WINDOW`, `OVER`, `QUALIFY`, `ORDER BY`, `LIMIT`, `OFFSET`, `FETCH`.
- Every aggregate and window function, and any function not in the table (`count`, `sum`, `md5`, `now`).
- `TRY_CAST`, `CURRENT_DATE`, casts to `JSON` or array types.
- Outputs named `_valid_from` or `_valid_to`.
- Unquoted DuckDB reserved words as names (`pivot`, `qualify`, `by`, `show`, `at`); quote them.
- Anything but one `SELECT`: a second statement, `CREATE`, `DROP`, `INSERT`, `UPDATE`, `DELETE`.

## At run time

|Outcome|Result|
|---|---|
|Query fails in DuckDB: unknown bronze column, a value that cannot be cast|422 `DS_STAGE_SILVER_SQL_INVALID`, job fails|
|Null in a `non_null_columns` column|422 `DS_STAGE_SILVER_NULL_VIOLATION`, job fails|
|Zero rows returned|204, job completes, gold does not run|

## Alignment

- Nothing checks bronze columns, this SQL and the gold dataset settings against each other when the pipeline is saved.
- Real bronze column names of an earlier run: `preview /datasets/bronze/<pipeline-uuid>/<job-uuid>`.
- Select the gold dataset's `primary_key_fields`, `ordering_field` and `delete_field` under exactly those names.
- The output columns and their types become the gold schema. Changing them later is rejected by gold: `pipeline-gold-contract`.

## Pitfalls

- There is no `TRY_CAST`. One value that does not cast fails the whole stage. Filter such rows in `WHERE` or guard with `CASE` and `regexp_matches`.
- `non_null_columns` takes output names (the alias), not bronze names.
