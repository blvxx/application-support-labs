# Support Operations Analytics — Metric Dictionary

All records and outcomes in this case study are synthetic. The definitions below describe the SQL in this repository, not a universal service policy.

## Grain and time boundaries

| Output | Grain | Time basis |
|---|---|---|
| Weekly volume/backlog | Calendar week | created_at for intake; resolved_at for completed work |
| SLA performance | Priority | Elapsed time from ticket creation to first response or resolution |
| Agent workload | Agent | Current assignment in the fixture; resolution-time aggregates include resolved tickets only |
| Resolution time | Priority | Resolved tickets only |
| Backlog age | Priority | Tickets whose resolved_at is NULL at query execution |
| Data quality | Named invariant | Current fixture rows |

Timestamps are stored as timestamptz and the seed data uses UTC. Week starts follow PostgreSQL date_trunc('week', ...) semantics (Monday).

## SLA definitions

| Priority | First-response target | Resolution target |
|---|---:|---:|
| P1 | 60 minutes | 8 hours |
| P2 | 60 minutes | 24 hours |
| P3 | 240 minutes | 72 hours |
| P4 | 240 minutes | 120 hours |

First-response SLA denominator: tickets in that priority with a non-NULL first_response_at. Tickets without a first response are excluded, not automatically treated as an SLA breach.

Resolution SLA denominator: tickets in that priority with a non-NULL resolved_at. Unresolved tickets are excluded. Report counts alongside percentages so the denominator remains visible.

## Workload and resolution

- assigned_total counts tickets assigned to an agent, including unresolved tickets.
- active_queue counts assigned tickets with resolved_at IS NULL.
- tickets_reopened counts tickets whose reopened_count is greater than zero; it is not the sum of reopen events.
- Average and median resolution time include resolved tickets only.
- p90 is the 90th percentile of elapsed hours for resolved tickets. It is not a guarantee or an SLA target.

Agent workload is context, not a productivity ranking. Ticket complexity, working hours, shift coverage, handoffs and reopen effort are not modeled.

## Backlog

Backlog means resolved_at IS NULL at query execution. Age bands are mutually exclusive: under 24 hours, 24–72 hours, and 72 hours or more. The bands should sum to the backlog count for each priority.

This query is a current snapshot. It is not a historical daily backlog trend; that would require ticket status events or stored daily snapshots. NOW() makes age values depend on execution time, so compare snapshots only when their timestamps are known.

## Data-quality gate

The fixture gate verifies the expected number of agents/tickets and checks that response/resolution timestamps follow ticket creation, resolved tickets have a first response, and status values agree with the presence of resolved_at.

The CSV validator additionally reconciles report totals:
- 20 created tickets.
- 18 tickets with a recorded first response.
- 13 resolved tickets.
- 7 active backlog tickets.
- Five data-quality checks, each with zero failures.

These totals are regression expectations for this fixed synthetic seed, not industry benchmarks.
