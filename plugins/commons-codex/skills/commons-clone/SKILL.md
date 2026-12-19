---
name: commons-clone
description: Build, run and debug Commons clones. Source and target datasets, conflict policies (overwrite/delta), mappings, batching, triggers, and job status. Use when copying provider-backed data between datasets outside a medallion pipeline, or when a clone run fails.
---

# Build a Commons clone

A clone copies rows from a **source dataset** to a **target dataset** with optional
column mappings. Prefer this over a workflow when the job is “sync these two
provider datasets”. Prefer a pipeline (`commons-datalake`) when you need bronze →
silver → gold with SCD2 history.

Config `https://grasp-daas.com/api/config[-dev]/v3`; tools under `/config/clones`.

## Anatomy

| Part | REST | Tool path |
|---|---|---|
| Clone | `/clone/` | `/config/clones/<id>` |
| Source / target | `/dataset/` (+ `/linked-service/`) | `/config/datasets`, `/config/linked-services` |
| Trigger map | `/map/clone-schedule/`, `/map/clone-event/` | `/config/maps/clone-{schedules,events}` |
| Run now | `ds-message` topic `ds.clone..job.requested.v1` | `run {path: "/config/clones/<id>"}` |
| Status | `ds-state` `/cb-job/` | `status /state/jobs/<job_id>` |

Topology: `ds-message` → `ds-clone-dispatcher` → `ds-clone-service` →
`ds-clone-lifecycle` → completed/failed topics. One running job per clone config.

## Confirm first

Source and target dataset types, identity column (if delta), whether a full replace
is acceptable, network needs (`public` | `nat` | `vpn` | `static_ip`), and executor
(`lambda` short | `fargate` long/heavy). VPN requires a `vpn_connection_id` on the
clone.

Providers must implement the methods the policy needs — see `commons-provider`
and the clone-service `PROVIDER_COMPATIBILITY` doc.

## Clone settings

Required create fields: `name`, `status`, `source_id`, `target_id`, `settings`.
Call `schema {path: "/config/clones"}` before writing.

| Setting | Intent |
|---|---|
| `conflict_policy` | `overwrite` (default) or `delta` |
| `id_column` | Required for `delta`; row identity across runs |
| `batch_size` | Rows per target CRUD call (worker default `1000`) |
| `mappings.columns` | Per source column: `{target, type, default?}` |
| `network.mode` | `public` \| `nat` \| `vpn` \| `static_ip` |
| `executor` | `lambda` \| `fargate` \| `ecs` (dispatcher) |
| `retry` | Optional `{max_attempts, backoff_seconds}` |

Mapping `type` values: `string`, `int64`, `float64`, `boolean`, `datetime64[ns]`,
`object`, `category`.

### Conflict policies

| Policy | Behaviour | Target methods |
|---|---|---|
| `overwrite` | Purge target once, then batch `create` all mapped rows; save File API snapshot `{config_id}.parquet` | `purge`, `create` |
| `delta` | Diff source against previous snapshot on `id_column`; batch `create` / `update` / `delete` only changes. First run (no snapshot) falls back to purge + full reload | `create`, `update`, `delete` (+ `purge` on first/full reload) |

Delta job reports include `diff: {added, updated, deleted}`.

## Example: PostgreSQL → PostgreSQL (overwrite)

1. Linked services + datasets for source and target (`commons-config`, vault refs only).
2. Create the clone in **dev**:

   ```json
   {"name": "pg-objectvalues-copy", "status": "active",
    "source_id": "<source dataset>", "target_id": "<target dataset>",
    "settings": {
      "batch_size": 100000,
      "conflict_policy": "overwrite",
      "id_column": "id",
      "executor": "lambda",
      "network": {"mode": "public"},
      "mappings": {"columns": {
        "id": {"target": "id", "type": "int64"},
        "name": {"target": "name", "type": "string", "default": ""}
      }}
    }}
   ```

3. `run {path: "/config/clones/<id>"}` → `status` until terminal (`commons-state`).
4. On failure, read the job result; do not re-run blindly. Snapshots live in the
   File API as `{clone_id}.parquet`.
5. Add schedule or webhook (`commons-config`, `commons-ingress`). Promote reviewed
   JSON to prod.

## Local prototype

```bash
cd ds-clone-service && uv sync --all-extras --dev
uv run python examples/clone_datalake_postgresql.py
```

Edit templates under `examples/data/`. In the clone-service and
clone-dispatcher repos: `PROVIDER_COMPATIBILITY`, `LIFECYCLE`, and
`EVENT_CONTRACTS`.

## Checklist

- [ ] Source can `read`; target supports the policy’s write methods.
- [ ] `delta` has a stable `id_column` present after mappings.
- [ ] No literal credentials in linked-service settings (`commons-vault`).
- [ ] VPN clones set `vpn_connection_id` and `network.mode: vpn`.
- [ ] Dev run succeeded before prod; inactive clone **or** inactive trigger = no runs.

Not a medallion pipeline: no silver SQL, no gold SCD2. For that use `commons-datalake`.
