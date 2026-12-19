---
title: Prove the policy against the data
---
# Exercise: what does it actually allow?

```sql
WITH cc AS (
  SELECT dbId, code, description
  FROM gold."<costcentres-id>"
  WHERE _valid_to IS NULL
    AND dbId IN (50600, 50610, 50620, 50630, 50640, 50690)
),
t AS (
  SELECT glObject1DbId AS cc, count(*) AS n
  FROM gold."<transactions-id>"
  WHERE _valid_to IS NULL
  GROUP BY 1
)
SELECT cc.code, cc.description,
       coalesce(t.n, 0) AS lines,
       round(100 * coalesce(t.n, 0) / sum(coalesce(t.n, 0)) OVER (), 1) AS pct,
       cc.dbId IN (50600, 50690) AS allowed
FROM cc LEFT JOIN t ON t.cc = cc.dbId
ORDER BY cc.code;
```

<!-- ds-course-column:2 type=markdown -->

## The finding

| Code | Cost centre | Share | In policy |
|---|---|---|---|
| 600 | Region East | < 0.1 % | yes |
| 610 | East office A | 37.6 % | no |
| 620 | East office B | 58.9 % | no |
| 630 | East office C | 2.8 % | no |
| 640 | East office D (new) | < 0.1 % | no |
| 690 | East shared | 0.6 % | yes |

The policy showed the region **0.6 %** of its own lines. The parent cost
centre has almost no postings; the activity sits in the sub-centres.

**Fix:** list all six values. Then keep the list in sync: office D was
new, and the next one will be too.
