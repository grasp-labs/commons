---
title: Know your data first
---
# Exercise: which cost centres exist?

`preview` the transactions dataset: its partition columns are `owner_id`
and `glObject1DbId` (cost centre).

```sql
WITH t AS (
  SELECT glObject1DbId, period_year
  FROM gold."<transactions-id>"
  WHERE _valid_to IS NULL        -- current rows only
),
cc AS (
  SELECT dbId, code, description
  FROM gold."<costcentres-id>"
  WHERE _valid_to IS NULL
)
SELECT t.glObject1DbId, cc.code, cc.description,
       count(*) AS lines,
       min(period_year) AS first_year,
       max(period_year) AS last_year
FROM t LEFT JOIN cc ON cc.dbId = t.glObject1DbId
GROUP BY ALL
ORDER BY lines DESC;
```

<!-- ds-course-column:2 type=markdown -->

## What the real lake showed

- **A large block of lines has no cost centre.** They live in the
  partition `glObject1DbId=__HIVE_DEFAULT_PARTITION__` and read as NULL.
  A cost-centre filter never shows them to anyone. Decide on purpose
  who may: usually finance, with exactly that value in its grant.
- **Some rows carried period years decades ahead.** Check data quality
  before you trust any filter.
- Forgetting `_valid_to IS NULL` on a dataset with history counts every
  old version of a row.

## Joined data

Timesheets have **no cost-centre column**; the region only comes from a
join to employees. A partition filter cannot limit them by region.
