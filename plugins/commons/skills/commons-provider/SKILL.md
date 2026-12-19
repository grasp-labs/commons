---
name: commons-provider
description: Author and verify Commons resource providers. Bootstrap from ds-common-python-template, then implement the hard linked-service and dataset contracts from ds-resource-plugin-py-lib. Covers resource.yaml, ds.providers/ds.protocols entry points, schema alignment, and clone/pipeline method needs. Use when creating or changing a ds-provider-* or ds-protocol-* library, or when a compute block fails on a backend plugin.
---

# Author a Commons resource provider

Compute workers never embed vendor SDKs ad hoc. A **provider** library implements the
plugin contract in `ds-resource-plugin-py-lib` so clone, workflow, and pipeline can
resolve linked services and datasets by type.

**Hard requirement:** implementations must follow the linked-service and
dataset contracts in `ds-resource-plugin-py-lib` (`LINKED_SERVICE_CONTRACT.md`,
`DATASET_CONTRACT.md`) exactly. Control-plane summaries
(`contracts/resources/{linked-service,dataset}.md`) are secondary; the plugin
docs win on conflict.

## Bootstrap (new package)

Every new public Python package — including every new provider — starts from
`ds-common-python-template` (CI, Makefile, uv, pre-commit, PyPI layout):

1. Create the empty GitHub repo (`ds-provider-<name>-py-lib` or
   `ds-protocol-<name>-py-lib`).
2. Clone the template, point `origin` at the new repo, run `./setup-template.sh`
   (fills project/module names, author, and related placeholders).
3. Add provider deps: `ds-resource-plugin-py-lib`, `ds-common-logger-py-lib`,
   `ds-common-serde-py-lib`.
4. Mimic a close sibling for provider layout (`resource.yaml`,
   `linked_service/`, `dataset/`, entry points) — e.g. `ds-provider-mock-py-lib`,
   `ds-provider-postgresql-py-lib`, or `ds-protocol-http-py-lib`.
5. Implement against the linked-service and dataset contracts (next sections).
   Do not invent a parallel API.

## Family

| Kind | Repo prefix | Entry-point group |
|---|---|---|
| Backend | `ds-provider-*-py-lib` | `ds.providers` |
| Transport / adapter | `ds-protocol-*-py-lib` | `ds.protocols` |

Same linked-service + dataset model either way. Inventory:
`platform/platform.yaml`.

## Provider layout (after template)

```text
src/<pkg>/
  resource.yaml
  linked_service/<name>.py
  dataset/<name>.py
  py.typed
pyproject.toml   # entry point + package-data for resource.yaml
tests/
```

### `resource.yaml`

```yaml
package-name: example
name: example
description: Example provider
linked_service:
  - name: Example
    type: ds.resource.linked-service.example
    version: 1.0.0
    description: …
    class_name: ds_provider_example_py_lib.linked_service.example.ExampleLinkedService
dataset:
  - name: Example
    type: ds.resource.dataset.example
    version: 1.0.0
    description: …
    class_name: ds_provider_example_py_lib.dataset.example.ExampleDataset
```

Types: `ds.resource.{linked-service|dataset}.<lowercase-hyphen-name>`.

### Package / entry points (`pyproject.toml`)

```toml
[project]
name = "ds-provider-example-py-lib"
version = "0.1.0a1"
dependencies = [
  "ds-resource-plugin-py-lib>=0.1.0rc2,<1.0.0",
  "ds-common-logger-py-lib>=0.1.0a5,<1.0.0",
  "ds-common-serde-py-lib>=0.1.0b1,<1.0.0",
]

[project.entry-points."ds.providers"]   # or "ds.protocols" for protocol libs
example = "ds_provider_example_py_lib"

[tool.setuptools.package-data]
ds_provider_example_py_lib = ["resource.yaml", "py.typed"]
```

`resource.yaml` `version` is the resource type version (stay on `1.0.0` until the
type shape breaks); package semver in `pyproject.toml` is independent.
`ResourceClient` discovers both entry-point groups, loads each package’s
`resource.yaml`, and constructs classes via `deserialize()`.

## Hard rules (contracts)

Read and obey the full contract docs before writing code. The tables below are
a checklist, not a substitute.

### Linked service (`LinkedService` subclass)

Owns credentials and connection lifecycle. Datasets never call `connect()`.

| Member | Intent |
|---|---|
| `connection` | Established client; `ConnectionError` if not connected |
| `connect()` | Establish / re-establish; raise on failure |
| `test_connection()` | `(bool, reason)` — do **not** raise for expected failure |
| `close()` | Idempotent cleanup; context-manager `__exit__` calls it |

Settings configure *how* to connect, never method intent. Mark secrets with
`field(metadata={"mask": True})`.

### Dataset (`TabularDataset` / `Dataset` subclass)

Caller connects the linked service; dataset uses `self.linked_service.connection`.

| Method | Intent | Notes |
|---|---|---|
| `read` | Full configured scope → `self.output` | |
| `create` / `update` / `upsert` / `delete` | Act on `self.input` only | Atomic per call; empty input = no-op |
| `purge` | Empty configured target | Idempotent; ignores `input` |
| `list` / `rename` / `close` | Discover / rename / release | |

Return `None`; put data on `output`, metadata on `operation`. Wrap backend errors in
shared resource exceptions. Unsupported methods raise `NotSupportedError`. Never
mutate `input`. Never split oversized batches inside the provider — declare capacity
and let the caller batch (`batch_size` in clone).

### Schema ↔ dataclass alignment

- Exposed fields = schema properties; `additionalProperties: false`.
- Internal fields (`_connection`, caches, clients): `init=False`, not in schema.
- Schema-valid payload **must** `deserialize()` successfully.
- Document exposed vs internal fields in the package README (see mock provider).

## What each compute block needs

| Block | Typical methods |
|---|---|
| Clone `overwrite` | source `read`; target `purge` + `create` |
| Clone `delta` | source `read`; target `create` + `update` + `delete` (+ `purge` on first run) |
| Pipeline bronze | source `read` (+ optional checkpoint / pagination) |
| Workflow IO tasks | whichever dataset ops the task type binds |

Clone calling patterns: clone-service `PROVIDER_COMPATIBILITY` doc.

## Implementation loop

1. Bootstrap from `ds-common-python-template` (`./setup-template.sh`) if this is
   a new repo; otherwise work in the existing package.
2. Align layout with the closest sibling provider/protocol package.
3. Implement linked service + dataset **per the plugin contracts**; keep settings lean.
4. Register `resource.yaml` + entry point; `uv sync` and prove discovery:

   ```python
   from ds_resource_plugin_py_lib.common.resource.client import ResourceClient

   client = ResourceClient.get_instance()
   assert ("ds.resource.linked-service.example", "1.0.0") in {
       (i.type, i.version) for i in client.linked_services.values()
   }
   ```

5. Offline compliance (when available in the plugin lib):

   ```python
   from ds_resource_plugin_py_lib.testing import DatasetComplianceSuite


   class TestExampleCompliance(DatasetComplianceSuite):
       def make_dataset(self): ...
       def sample_rows(self): ...
   ```

6. Package tests for connect/read/write against mocks; no live credentials in CI.
7. Wire into workers that should load it; for pipeline e2e without a live backend use
   `ds-provider-mock-py-lib`.
8. Tenant config still stores vault refs only (`commons-vault`); types appear as
   `ds.resource.*` in `commons-config` / `commons-datalake` / `commons-clone`.

## Do not

- Skip `ds-common-python-template` and hand-roll package/CI layout for a new public lib.
- Deviate from `LINKED_SERVICE_CONTRACT.md` / `DATASET_CONTRACT.md`.
- Put raw credentials in examples committed to git.
- Change method intent via settings flags.
- Call `linked_service.connect()` from inside dataset methods.
- Invent a parallel plugin mechanism outside `ds.providers` / `ds.protocols`.

## Checklist

- [ ] New package started from `ds-common-python-template` (or inherited its layout).
- [ ] Linked-service and dataset contracts from `ds-resource-plugin-py-lib` satisfied.
- [ ] `resource.yaml` types and `class_name` paths resolve.
- [ ] Correct entry-point group (`ds.providers` vs `ds.protocols`).
- [ ] Schema and exposed dataclass fields match; internals excluded.
- [ ] Unsupported ops raise `NotSupportedError`.
- [ ] Clone/pipeline method matrix covered for the intended use.
- [ ] Credentials masked; tenant configs use vault references.
