---
title: Triggers and runs
---
# Triggers and runs

| Trigger | Starts a run |
|---|---|
| **Manual** | When you press run, or ask the AI to |
| **Schedule** | On a cron or a rate, such as every day. **Cron is UTC** |
| **Webhook** | When another system calls an event URL |

Create schedules in **Orchestration → Schedules** and events in
**Orchestration → Events**, then attach them. Both the job and the schedule
must be `active`.

Read every new run in **Monitor → Job statuses**: status, stages, and the
rows it moved.

**Checklist**

- [ ] Simplest block chosen
- [ ] One manual run in dev, result read
- [ ] Schedule in UTC, or event attached
- [ ] Failure notification confirmed

Next: **Organise team knowledge**.
