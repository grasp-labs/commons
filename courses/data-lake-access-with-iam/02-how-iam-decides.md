---
title: How IAM decides
---
# Users, groups, policies

```mermaid
flowchart LR
  U[User or agent] -->|member of| G[Group]
  G -->|binding| P1[Policy]
  G -->|binding| P2[Policy]
  P1 --> S[Statement: effect, actions, resources, conditions]
  S -->|checked on every call| F[(Fetch)]
```

- **Group**: a role, such as *Region East* or *Data product owners*.
- **Policy**: a reusable set of statements. Built-in policies come with
  the platform; your tenant writes its own.
- **Binding**: attaches a policy to a group. Policies never attach to a
  person directly.

<!-- ds-course-column:2 type=markdown -->

## Three rules decide every request

1. **Default deny**: no matching allow, no access.
2. **Deny wins** over every allow, from any group.
3. Statement order does not matter.

The token says **who** (`sub`: the user's email, or an app's
`client_id`). IAM says **what**.

> Give policies to role groups, not people. One person's exception is a
> group of one, so there is still a single place to audit.
