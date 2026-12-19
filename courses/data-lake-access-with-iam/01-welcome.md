---
title: Data lake access with IAM and Fetch
---
# Who may read which rows?

For data product owners, administrators and analysts. About 90 minutes,
hands-on SQL.

You will learn to:

- grant access with groups and policies, and take it back;
- separate seeing a dataset from reading it;
- design **Prism partitions** so they become the keys of row-level access;
- prove a policy against the data before you trust it;
- find deny overlaps and privilege escalation in a review.

<!-- ds-course-column:2 type=markdown -->

## Ground rules

- **Grouped numbers only**: no names, emails, row-level amounts or free
  text. Hide groups of fewer than 5 people.
- The examples come from a real ledger lake, anonymised. Replace dataset
  ids, cost-centre ids and policy names with your own.
- Find your ids with `ls /datasets/gold` and `preview`.
- Work in dev first. Every IAM write changes who can see what.
