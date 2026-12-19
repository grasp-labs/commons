---
title: Build and run the prism
---
# Build and run the prism

**Orchestration → Prisms**:

1. Pick the source dataset and create the gold dataset with your key,
   history and ordering field.
2. Write the **silver SQL**: one `SELECT ... FROM bronze`, with an `AS` name
   for every computed column. No joins, aggregates or sorting; combine
   sources later in a workflow.
3. Choose the runtime profiles and set the **load mode** explicitly:
   `snapshot` for the first run.
4. Run it once and follow the bronze, silver and gold stages in
   **Monitor → Job statuses**.

If bronze fails on the runtime profile, contact the platform team.
