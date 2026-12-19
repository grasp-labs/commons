---
slug: charts-reports-exports
title: "Charts, reports and exports from your data"
summary: "Three new tools: plot draws charts and tables from the lakehouse, report gathers them into one document, and export saves any of them as Excel, PDF, images or data files, including bulk exports."
status: active
release_stage: update
published_at: "2026-11-29"
audiences: [users, developers, administrators, managers]
services: [ds-tools, ds-fetch, ds-config]
owner: ds-tools
cta:
  label: "Read the service guide"
  url: "https://github.com/grasp-labs/commons/blob/main/book/ai-commons.pdf"
---

# Charts, reports and exports from your data

Ask for "revenue by month against budget" or "the P&L for Q3" and the assistant
now answers with a stored visual, not a table typed out in chat.

- **`plot`** runs one SQL statement against your datasets and binds the rows to
  a chart or a table, optionally against a budget or last year. Every number is
  computed by the engine; none passes through the model.
- **`report`** gathers several visuals into one document with a title, a
  summary and a section per question. Numbers in its text are placeholders
  filled from the visuals, so the prose cannot drift from the figures.
- **`export`** saves a visual, a report or a table as Excel (native charts and
  formulas), PDF, PNG, SVG, CSV, JSON or Parquet. The file holds exactly what
  the chat showed.

Results past 100,000 rows export in the background through ds-fetch. Each
tenant's data tier caps how many run per hour and at once: starter allows 100
per hour and 10 at a time; administrators can move a tenant to pro, enterprise
or unlimited.
