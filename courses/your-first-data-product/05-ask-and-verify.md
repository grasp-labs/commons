---
title: Ask and verify
---
# Ask and verify

Your gold dataset is in **Datalake → Catalog**. Ask about it in the chat:
*"How many invoices did we send last month?"*

- Every number the AI gives comes from a query it ran. Ask to see the SQL.
- Check row counts and keys against the source once.
- Add a **schedule** only after the numbers match.

**Checklist**

- [ ] Credential in the vault, linked service and dataset created
- [ ] Key, history and ordering field decided
- [ ] One successful run, stages read
- [ ] Counts reconciled with the source

Next: **Automate your work**.
