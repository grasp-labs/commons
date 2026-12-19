---
title: Metadata versus content
---
# Four Fetch actions

| Action | Lets you |
|---|---|
| `fetch:listDataset` | See that a dataset exists |
| `fetch:getDataset` | Read its columns and partitions |
| `fetch:query` | Read the **content** with SQL |
| `fetch:export` | Export content to a file |

An export also needs `fetch:query` on every dataset it reads, and
exports only the rows **both** grants allow. `export` on everything plus
`query` on one region exports that region, nothing more.

<!-- ds-course-column:2 type=markdown -->

# Built-in policies

| Policy | Gives |
|---|---|
| `FetchReadOnlyAccess` | List, describe and query the **whole** lake |
| `FetchGoldReader` | Every action on gold only |
| `FetchCatalogueOnly` | List and describe; no content |

`FetchReadOnlyAccess` is easy to hand out and hard to take back.

> **Key idea:** let people browse the whole catalogue, and query only the
> parts they own. Metadata broadly, content narrowly.
