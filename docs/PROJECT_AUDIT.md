# Application Support Labs — project audit

**Audit date:** 2026-12-17

## Current shape
A collection of nine support/operations case studies: L2 diagnostics, data analytics, a fintech API sandbox, game support casebook, help-desk workflows, incident investigation, production incident simulation, Linux support and support operations analytics.

## Strengths
- Wide coverage of realistic L1/L2 support tasks and technical handover.
- Mix of executable tools, SQL, synthetic logs, runbooks and communication templates.
- Clear separation between runnable labs and documented casebooks.
- The L2 lab combines correlation IDs, log evidence, PostgreSQL diagnostics and incident reporting.
- Privacy and synthetic-data boundaries are documented in the root README.

## Gaps and risks
1. Child projects have different toolchains and test requirements; there is no assumption-safe root install/test command.
2. Some casebooks are documentation-only while others have code; the difference must remain explicit.
3. Root status and test summaries can drift from nested project contents.
4. Sample p95/5xx/SLA figures must remain clearly illustrative, not production SLO claims.
5. Read-only diagnostics and safe recovery boundaries need to be preserved in every script/runbook.

## Priority
Establish per-child verification and status metadata, then deepen the flagship L2 and incident labs rather than increasing the number of small casebooks.
