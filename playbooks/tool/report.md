---
name: "report"
slug: report
domain: tool
description: "Playbook for the report tool: gathering plot visuals into one report with a title, a summary and a section per visual, writing grounded text with placeholders instead of numbers, fixing refusals, and exporting the report as one PDF or workbook."
when_to_use: "A user wants a report, a business review or a board pack that answers several questions at once, as one document or one PDF or Excel file. Plot each question first; one visual alone goes straight to export."
prefer_skills: []
related_tools: [report, plot, export, inspect]
examples: []
---

`report` gathers `plot` visuals into one document: a title, a summary,
and a section per visual with a heading and text. It runs no model and
computes nothing: you write the text, and every number, date and label
in it is a placeholder that `report` fills from the visuals.

## Sequence

1. `plot` each question (revenue over time, top customers, costs
   against budget, the P&L, …). Quote figures from each `text`.
2. `report {title, summary, sections: [{heading, visual, text?}]}`.
3. `export {path: <report>, format: pdf | xlsx}`.

## Arguments

- `title`: up to 200 characters.
- `summary`: what the report finds, first: two to six sentences.
- `sections`: 1–20, each `{heading, visual, text?}`. `heading` is the
  question the section answers; `visual` a `/files/<uuid>` plot visual,
  each at most once. Without `text`, the section takes its visual's
  description.

## Grounded text

Never write a number, date or label yourself. Use `inspect`'s
placeholders, formatted as the visual formats them:

| Placeholder | Renders |
|---|---|
| `{{t0.3.amount}}`, `{{t0.3.variance:budget}}` | one cell |
| `{{row:t0.3}}` | the row's keys: `salaries` |
| `{{share:A:B}}` | `A / B` as a percent |
| `{{diff:A:B}}` | `A − B` |
| `{{period.from}}`, `{{period.to}}` | the period |

- A section's text names its own visual unqualified, another section's
  as `{{s1.t0.0.amount}}`.
- The summary always names the section: `{{s2.t0.4.amount}}`.
- Read the row indexes from the visual (`cat /files/<visual>/content`,
  `tables.t0.rows`) or ask `inspect`; never guess them.
- Written-out figures (`4,100`, `7.9%`, `March`) are refused. All
  refusals come back in one `validation`, each prefixed with where it is
  (`summary`, `sections[2].text`) and naming the placeholder to use: fix
  them all in one call. Nothing is stored until all text grounds.

## Result

`{report, text, sections}`: `report` is `/files/<uuid>`
(`application/vnd.grasp.report+json`), `text` the filled summary. Each
section keeps a copy of its visual, so the report stays the same after
a visual changes; re-plot and call `report` again to update it.

## Export

- `pdf`: title, summary and contents first, then a page per section;
  `pdf: {sections: flow}` runs short sections on. At most 4,000 table
  rows across the report.
- `xlsx`: a `Summary` sheet linking each section, its sheets named from
  the headings, one `Lineage` sheet.
- Any other format is refused: export a section's visual for an image
  or a data file.

## Limits

20 sections, 4,000 characters of text each, 16 MB per report.
