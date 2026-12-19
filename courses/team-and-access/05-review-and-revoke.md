---
title: Review and revoke
---
# Review and revoke

- Each access group shows its **member** and **policy** counts, and each
  policy how many groups hold it. Check them before changing a policy that
  many people hold.
- **Suspend** a member, group or policy to revoke access reversibly.
- **Deleting** a group removes its members and bindings; deleting a policy
  removes its bindings. Suspend first when unsure.
- Changes reach every service within about a minute.

<!-- ds-course-column:2 type=markdown -->

## What reviews find

- **IAM rights on a business group.** A policy with `iam:*` lets its
  members rewrite their own access. Keep it with administrators only.
- **Deny overlaps.** A person in two groups loses whatever either group
  denies. Check everything one person holds before blaming a policy.
- **Dead policies.** A policy held by no group, or whose resources match
  nothing, only confuses the next reviewer. Delete it.

**Checklist**

- [ ] Colleagues invited and MFA on
- [ ] One access group per role
- [ ] Each group holds narrow policies
- [ ] Exceptions are named groups of one, reviewed like any other
- [ ] No `iam:*` outside administrator groups

Next: **Data lake access with IAM and Fetch**, then **Your AI profile**.
