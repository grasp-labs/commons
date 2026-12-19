---
title: Design the product first
---
# Design the product first

Decide before the first run; these are hard to change once data exists:

- **Primary key**: what makes a row unique, such as `source_system` plus
  `invoice_id`.
- **History**: `scd2` keeps every version of a row; `none` keeps the latest.
- **Ordering field**: a column that increases when a row changes, such as
  `updated_at`.
- **Columns**: business names, each with a meaning.

**Blueprints** will provide ready-made products for the major Nordic ERPs:
employees, projects, cost centers, timesheets, transactions, accounts,
customers, suppliers, invoices and budgets. Until your tenant has them, use
the same names and keys so your product converges with them later.
