---
title: Governance review
---
# Findings from a real review

1. **Privilege escalation.** A regional group held an "admin except data
   lake" policy that still included `iam:*`. Leaving out `fetch:*` does
   not help: `iam:*` lets members edit their own policies and grant
   themselves the lake. Keep `iam:*` off business and regional groups.
2. **Dead policy.** A policy with 0 holders named a region inside the
   CRN's region field (`crn:…:*:*:East:*:**`). The region field is
   empty in every CRN, so it matched nothing. Delete or rewrite.
3. **Mixed CRN styles.** `crn:aic::fetch::dataset:…` next to
   `crn:<tenant-id>:*:fetch::dataset:…`. Both work in their own tenant;
   pick `aic` so a policy reads the same everywhere.
4. **One-person groups** holding policies directly. Move them into role
   groups.

<!-- ds-course-column:2 type=markdown -->

## Review checklist

- [ ] Metadata (list, describe) separated from content (query, export)
- [ ] Partition id lists proven against the data with SQL
- [ ] Null partitions granted or withheld on purpose
- [ ] Access keys first in `partition_keys`, never reordered
- [ ] Joined data covered by a copy or a deny, not a partition filter
- [ ] No `iam:*` on business or regional groups
- [ ] Deny overlaps checked for every group a person is in
- [ ] Dead policies found: `ls /iam/policies` shows `holder_count`
- [ ] Queries on history datasets filter `_valid_to IS NULL`
- [ ] Results with fewer than 5 people hidden
