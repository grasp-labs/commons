---
name: Pipeline load and publish modes
slug: pipeline-load-and-publish
domain: pipeline
description: How load_mode (snapshot or incremental) and publish_mode (upsert or replace) are stored, overridden for one run through strategy_policy, and how bronze checkpoints and empty reads behave.
when_to_use: Use when the user asks about load_mode, publish_mode, snapshot versus incremental, upsert versus replace, a per-run strategy override, or the bronze checkpoint of a pipeline.
prefer_skills: []
related_tools: [run, status, cat]
examples: [playbook/pipeline/examples/pipeline-load-and-publish.json]
---
# Pipeline load and publish modes

## Goal

Two knobs with two homes. Gold write style is not a pipeline field.

|Knob|Stored on|Values|Default|Changes|
|---|---|---|---|---|
|`load_mode`|Pipeline `settings.strategy_policy.defaults.load_mode`|`snapshot`, `incremental`|`incremental`|How bronze reads the source|
|`publish_mode`|Gold dataset `settings.publish_mode`|`upsert`, `replace`|`upsert`|How gold writes the dataset|

- `snapshot` reads the whole source and ignores the stored checkpoint.
- `incremental` reads from the stored checkpoint.
- `upsert` merges by key with the gold dataset's ordering, delete and history rules.
- `replace` discards everything stored for the run's owner in that gold dataset and writes this run's rows. Other owners are untouched.

Both modes run bronze, then silver, then gold. Merge rules: `pipeline-gold-contract`.

## Per-run override

`run /config/pipelines/<uuid>` can carry a `payload`. The same run as a ds-message body: `playbook/pipeline/examples/pipeline-load-and-publish.json`.

```json
{"strategy_policy": {"load_mode": "snapshot", "publish_mode": "replace"}}
```

- When a payload is sent, `strategy_policy` needs both keys with valid values. Anything else is a 422 naming the field.
- With no payload the run uses the pipeline's `load_mode` and the gold dataset's `publish_mode`.
- A schedule or event mapping stores its own `settings.strategy_policy` with both keys: `pipeline-triggers`.

Order the router applies:

|Knob|First|Then|Last|
|---|---|---|---|
|`load_mode`|Run `strategy_policy.load_mode`|Pipeline default|`snapshot`|
|`publish_mode`|Run `strategy_policy.publish_mode`|Gold dataset `publish_mode`|`upsert`|

The resolved `load_mode` picks the runtime profile: `snapshot_profile_id` or `incremental_profile_id` (`compute-runtime`).

## Incremental checkpoint

- One checkpoint per pipeline, source dataset id and source dataset `version`.
- The first `incremental` run has no checkpoint and reads the whole source.
- The checkpoint is saved after every successful bronze read, also on `snapshot` runs and empty reads. A `snapshot` run therefore moves the point the next `incremental` run starts from.
- Changing the source dataset's `version` starts a new checkpoint, so the next `incremental` run is a full read.
- A source whose provider cannot checkpoint fails bronze on `incremental` with 422 `DS_STAGE_BRONZE_ERROR`: "Incremental strategy requires a checkpoint-capable provider". Use `snapshot` for it.
- The checkpoint is saved by bronze, before silver and gold. A run that fails at silver or gold has already moved it; an `incremental` rerun does not re-read those rows. Rerun with `load_mode: snapshot`.

## Empty read

Bronze that reads zero rows ends the job as completed with `status_code` 204. Silver and gold do not run, so `replace` deletes nothing. The same holds when the silver `WHERE` removes every row.

## Authoring

1. Set `load_mode` on the pipeline. Do not put `publish_mode` under `settings.strategy_policy.defaults`.
2. Set `publish_mode` on the gold dataset (`pipeline-gold-contract`).
3. Override for one run only when the user names that run.

## Pitfalls

- `replace` with `incremental` leaves the owner with only the rows that changed since the checkpoint. Pair `replace` with `load_mode: snapshot`.
- `replace` is destructive for that owner. Use it only when the user asks for a full rebuild.
- A payload with only `load_mode` or only `publish_mode` is rejected; send both.
