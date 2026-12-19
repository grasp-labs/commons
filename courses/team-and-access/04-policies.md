---
title: Policies
---
# Grant only what is needed

**Management → Access Policies**. A policy is a list of statements:

| Part | Example |
|---|---|
| **Effect** | `allow` or `deny` |
| **Actions** | `file:getFile`, `file:listFile`, or `file:*` |
| **Resources** | `crn:aic:*:file::file:reports/**` |

Three rules decide every request:

1. **Default deny**: no matching allow, no access.
2. **Deny wins** over any allow, from any group the person is in.
3. Statement order does not matter.

Start with a built-in policy if one fits; they are maintained for you.
Otherwise start narrow: read-only, one service, one path. Pick actions
from the action search; never invent them.

<!-- ds-course-column:2 type=markdown -->

## Example: a project folder without its secrets

```json
{"name": "ProjectXReadExceptSecrets", "status": "active",
 "statements": [
  {"sid": "ReadProjectX", "effect": "allow",
   "actions": ["file:listFile", "file:getFile", "file:getFileContent"],
   "resources": ["crn:aic:*:file::file:projectx/**"]},
  {"sid": "NoSecrets", "effect": "deny",
   "actions": ["file:*"],
   "resources": ["crn:aic:*:file::file:projectx/secrets/**"]}]}
```

Bind it to the access group *projectx-team*.

A policy grants the capability; each file's sharing (owners and viewers)
still decides who sees that file.

Data lake access by region, cost centre or owner: **Data lake access with
IAM and Fetch**.
