---
title: The knowledge graph
---
# The knowledge graph

**Knowledge graph** holds **nodes** (things), **edges** (relations) and
**evidence** (where a fact came from).

- Node types: `company`, `person`, `document`, `asset`, `event`, `fact`,
  `location`. For your own kinds, use a type plus `kind` in its properties,
  such as `asset` with `kind: product`.
- Names are unique. Search before you add, and give nodes a stable
  **external id** (organisation number, URL) so repeated imports land on the
  same node.
- Edges: `owns`, `is_subsidiary_of`, `derived_from`, `is_basis_for`,
  `issued_by`, `identical_to`, `alias_of`.
- Attach **evidence** so answers can cite their source.

When you update a node, keep its summary. Deleting a node deletes all its
relations; close it instead when history matters.
