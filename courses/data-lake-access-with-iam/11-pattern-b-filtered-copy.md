---
title: 'Pattern B: filtered copy'
---
# A dataset per audience

A second Prism reads the same source, keeps only the region in its silver
SQL, and publishes its own gold dataset:

```sql
SELECT dbId, glObject1DbId, period_year, amount
FROM bronze
WHERE glObject1DbId IN (50600, 50610, 50620, 50630, 50640, 50690)
```

List every column you publish; silver rejects `SELECT *`. Grant
`fetch:query` on `gold/<transactions-east-id>`. No conditions.

## Prove the copy is complete

```sql
WITH f AS (SELECT dbId, amount FROM gold."<transactions-id>"
           WHERE _valid_to IS NULL
             AND glObject1DbId IN (50600, 50610, 50620, 50630, 50640, 50690)),
     i AS (SELECT dbId, amount FROM gold."<transactions-east-id>"
           WHERE _valid_to IS NULL)
SELECT (SELECT count(*) FROM f) AS filtered_main,
       (SELECT count(*) FROM i) AS copy,
       (SELECT count(*) FROM f ANTI JOIN i USING (dbId)) AS missing,
       (SELECT count(*) FROM i ANTI JOIN f USING (dbId)) AS extra,
       round((SELECT sum(amount) FROM f) - (SELECT sum(amount) FROM i), 2) AS amount_diff;
```

Real result: equal counts, 0 missing, 0 extra, amount difference 0.00.

<!-- ds-course-column:2 type=markdown -->

## Choose

| | A: partition filter | B: filtered copy |
|---|---|---|
| Policy | Condition with an id list | Plain allow on one dataset |
| Storage | Nothing extra | One more Prism and dataset |
| Risk | A missing id | The copy lagging its source |
| Survives a deny on the main dataset | No | Yes |

## Joined data

Silver SQL cannot `JOIN`, so neither pattern gives timesheets a region
inside a Prism. Use a source that already carries the employee's cost
centre, or deny timesheets to regional groups.
