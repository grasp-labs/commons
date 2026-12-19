---
name: "ds-iam: access management"
slug: ds-iam
domain: service
description: Grant, review and debug access on AI Commons with ds-iam policies, groups, members and bindings; author CRN patterns and conditions; enforce in services with Decide and Constrain.
when_to_use: Granting or revoking access; writing or reviewing a policy or CRN pattern; checking who holds a policy or what a principal may do; debugging an unexpected 401, 403, 404, 409, 422 or 503; wiring ds-go-iam-middleware into a service.
prefer_skills: []
related_tools: [ls, cat, find, schema, write]
examples: [playbook/service/examples/ds-iam-grant.json, playbook/service/examples/ds-iam-managed-binding.json, playbook/service/examples/ds-iam-revoke.json, playbook/service/examples/ds-iam-file-folder.json, playbook/service/examples/ds-iam-agent-readonly.json]
---

# IAM authorization

The token says who; IAM says what. Default deny, deny beats ask beats
allow, order is irrelevant. Files, secrets and state records also
check their ACL: a policy grants capability, never membership, so even
`*` does not reach a record whose ACL omits you.

## Sequence

1. Action: `find /iam/actions where={"service_name": "<service>"}`.
   Usually `{service}:{operationId}` (`file:getFile`); some operations
   share one action (`fetch:export`). Never invent one.
2. Reuse a managed policy: `find /iam/policies where={"issuer": "public"}`.
   Bindable, not editable.
3. Otherwise `schema /iam/policies`, then `write /iam/policies` with only
   the needed actions, the narrowest resources, and denies for what must
   never happen.
4. `write /iam/groups`, `write /iam/members`, `write
   /iam/maps/group-policies`. `principal_id` is the token `sub` verbatim:
   the user's email, or an app's `client_id`. One person's exception is a
   group of one.
5. Verify: `cat /iam/principals/<sub>/policies`, then the real call.

Every IAM write changes privileges: state what it grants, to whom, before
asking for approval. Blast radius: policy rows carry `holder_count`;
`ls /iam/policies/<uuid>/principals` lists holders.

Examples: `-grant` (new policy, user), `-managed-binding` (public
policy, app client), `-revoke` (offboard), `-file-folder` (deny inside
an allow; ACLs still apply), `-agent-readonly`; all `ds-iam-*`.

## CRN

`crn:{tenant}:{scope}:{service}:{region}:{type}:{resource}`, always seven
fields: `crn:aic:*:*:*:*:**` is the whole tenant; `crn:aic:*` is a 422.

- Tenant is `aic` (the requesting tenant, patterns only) or a UUID, never
  `*`. Another tenant's UUID matches nothing.
- Scope is the owner where the service sets one; `*` is any owner,
  empty is unowned. Region is empty.
- `*` is one field or segment; `**` zero or more segments, resource only.
  No leading or trailing `/`.

| Pattern | Grants |
| --- | --- |
| `crn:aic:*:file::file:reports/**` | Files under `reports/` |
| `crn:aic:*:vault::secret:*` | Every secret |
| `crn:aic:*:config::workflow:*` | Every workflow |
| `crn:aic:*:ai-gateway::mcp-tool:<slug>/<tool>` | One MCP tool |
| `crn:aic::fetch::dataset:gold/<id>/owner_id=<o>/**` | One owner's lake rows (`ds-fetch`) |

## Policy document

`name` (unique per tenant), `status`, and statements with `effect`,
`actions`, `resources`, optional `sid` and `conditions`. Statements max
6144 characters serialized. IAM compiles on write: anything the engine
rejects is a 422.

Conditions: `{operator: {key: [values]}}`. Operators AND, keys AND, a
key's values OR. `String[Not]Equals[IgnoreCase]`, `String[Not]Like`,
`Bool`, `Numeric*`, `Date*`, `[Not]IpAddress`, `Null`, each with optional
`IfExists`. An absent key fails positive operators and passes `Not*`.
`resource.path[N]` reads the Nth resource segment from the resource, so
it cannot be spoofed. Keys are what the service supplies; an unsupported
key fails closed there.

## Records

- Only `active` members, groups and policies count; bindings have none.
  `status: "suspended"` revokes reversibly. Deleting a group cascades its
  members and bindings, deleting a policy its bindings.
- Detach a member: `write /iam/members/<uuid> body={"group_id": null}`.
  A binding cannot be edited: `rm` it and bind the pair you want.
- Tenant comes from the token. Another tenant's row is 404, not 403.
- 409: 5000 groups per tenant, 10 groups per principal, 20 policies per
  group, or a duplicate name, member or binding.
- `issuer: "public"` is platform tenant only; `held_by_everyone` binds all.

## Debug a 403

1. Note the service and operationId of the failing call.
2. `cat /iam/principals/<sub>/policies`: an allow with that action and a
   matching resource? A matching deny? Tenant `aic` or your UUID?
3. Member, group and policy `active`, binding present?
4. Allowed by policy but denied on a file, secret or state record: its
   ACL lists neither you nor `"*"`.
5. Changes apply within the policy cache (60 s default). 503 is "could
   not tell" (IAM down, or a policy that fails to compile).

## Enforcing in a service

`e.Use(authz.Handler())` after auth middleware.

- Point: `iam.Decide(ctx, iam.Request{Action, Resource, Context})`. Check
  `d.Err` before `d.Allowed`. Build CRNs with `crn.Build`; set
  `ResourcePublished` from the stored row only.
- List: `iam.Constrain`, then `sqlfilter.Where` or `pathfilter.Prefixes`
  (subtract the deny globs yourself). On error, do not query. Never loop
  `Decide` over rows.
- Errors: `ErrNoPrincipal`, `ErrTokenRejected` 401; `ErrNoMiddleware`,
  `ErrPrincipalRejected` 500; other errors 503; denied 403. Never
  collapse 403 and 503.
- Cache TTL 60 s, stale up to 30 m on outage. `Evict(tenant,
  principal)` after writes you own.
