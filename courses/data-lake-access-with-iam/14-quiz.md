---
title: Quiz
---
# Check yourself

1. Why can a partition filter not limit timesheets by region?
2. A person holds `DatalakeRegionEast` and `DatalakeNoTransactions`.
   What do they see in the transactions dataset?
3. Why did the East policy show only 0.6 % of the region's lines?
4. Which actions let someone see a dataset exists without reading it?
5. A group has `fetch:export` on the whole lake and `fetch:query` on one
   region. What can it export?
6. Two people run the same SQL and get different totals. Is that a bug?
7. Rows with no cost centre: which partition value grants them?
8. Why put the access key first in `partition_keys` and never reorder it?

<!-- ds-course-column:2 type=markdown -->

## Answers

1. Timesheets have no cost-centre column; the region only comes from a
   join, and silver SQL cannot join.
2. Nothing. Deny wins.
3. The sub-cost-centres were missing from the allowed list.
4. `fetch:listDataset`, and `fetch:getDataset` for columns.
5. Only that region. An export needs `fetch:query` too and returns rows
   both grants allow.
6. No. Fetch hides files outside each person's grants before the query.
7. `glObject1DbId=__HIVE_DEFAULT_PARTITION__`.
8. Policies pin `resource.path[N]`. A reorder shifts every position, and
   denies silently stop matching new files.
