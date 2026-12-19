---
title: Connect a source
---
# Connect a source

A **linked service** is how Commons reaches one system: its address and how
to log in.

1. Store the credential in **Management → Vault**.
2. **Resources → Linked services**: choose the type (Xledger, Tripletex,
   PowerOffice Go, PostgreSQL, HTTP and more) and refer to the vault secret.
   Never paste a secret into the form.
3. Add a **dataset** under it: what to read, such as one ERP entity or one
   table.

One system, one linked service. Look before you create a second.

Commons does not test the vault reference when you save. If the first run
says the secret is not found, check the reference.
