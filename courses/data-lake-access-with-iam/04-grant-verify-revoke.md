---
title: Grant, verify, revoke
---
# Grant

1. Reuse a built-in policy if one fits:
   `find /iam/policies where={"issuer": "public"}`.
2. Otherwise `write /iam/policies` with only the actions needed, the
   narrowest resources, and denies for what must never happen.
3. `write /iam/groups`, then `write /iam/members` with
   `principal_id` = the person's email or the app's `client_id`.
4. `write /iam/maps/group-policies` binds the policy to the group.

<!-- ds-course-column:2 type=markdown -->

# Verify

- `cat /iam/principals/<email>/policies` shows everything one person
  holds, from every group.
- Then make the real call as that person.
- Changes apply within about a minute (policy cache).

# Revoke

- One person: `find /iam/members where={"principal_id": "<email>"}`,
  then `write /iam/members/<id> body={"status": "suspended"}`.
  Reversible.
- A whole group's grant: `rm /iam/maps/group-policies/<id>`.
- Before changing a policy, check its `holder_count`:
  `ls /iam/policies/<id>/principals` lists who it reaches.
