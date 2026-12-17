# Application Support Labs — development plan

**Plan date:** 2026-12-17

## P0 — establish reliable project-level verification
- [ ] Create a root inventory mapping each child project to its dependencies, local test command and CI workflow.
- [ ] Add a script/CI matrix that runs each executable child independently.
- [ ] Label documentation-only casebooks separately from runnable tools.
- [ ] Verify root README counts, project paths and cross-repository links.

## P1 — strengthen flagship support evidence
- [ ] L2 lab: add structured test fixtures for missing correlation IDs, clock skew and incomplete logs.
- [ ] Incident lab: add a timeline/evidence contract separating observations from hypotheses and confirmed facts.
- [ ] Fintech sandbox: add failure-injection tests for webhook replay, DB outage and invalid signatures.
- [ ] Help Desk lab: test that diagnostic scripts are read-only and produce user-safe output.

## P2 — consistent operations
- [ ] Standardize runbook sections: symptoms, scope, commands, expected output, escalation, rollback and evidence.
- [ ] Add per-lab data provenance and synthetic-data notice.
- [ ] Ensure scripts redact tokens, emails and request bodies from logs.
- [ ] Add a small shared issue/incident report template.

## P3 — portfolio curation
- [ ] Pick 3–4 flagship labs and make their demos reproducible in under ten minutes.
- [ ] Archive duplicate or weak scenarios while preserving history.
- [ ] Do not claim real production experience from simulated cases.

**Definition of done:** each runnable child has an isolated setup/test procedure, and every casebook labels synthetic evidence and operational boundaries.
