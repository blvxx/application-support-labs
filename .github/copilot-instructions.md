# Copilot Instructions — Application Support Labs

Read AGENTS.md, root README.md and the selected child README/runbook before changing code. The repository is a collection of separate labs, not one deployable application.

## Operational boundaries
- Work within one child lab unless a cross-lab change is requested.
- Keep diagnostic commands read-only by default. Never silently stop processes, restart services, delete data, change permissions or edit network settings.
- SQL diagnostics should be read-only unless the lab explicitly uses a disposable dataset.
- Use synthetic logs, tickets, account identifiers, hosts and datasets only.
- Incident reports must separate observation, hypothesis, confirmed cause and unverified assumptions.
- Example KPIs, p95 values, SLA outcomes and timelines are illustrative, not production SLOs.
- Do not claim real client incidents, live deployments or business impact without evidence.

## Verification
Use the selected child's dependency file and commands. Report the exact child lab and tests run; a single child suite is not whole-repository verification. Run root inventory/static checks when paths, dependencies or published evidence change.
