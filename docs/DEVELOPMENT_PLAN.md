# Application Support Labs — development plan

**Plan date:** 2026-12-20

## P0 — establish reliable project-level verification

- [x] Create a root inventory mapping each child project to its dependencies, local test command and CI workflow.
- [x] Add an inventory validator, focused tests and a root CI workflow that checks catalogue integrity without installing or combining child environments.
- [x] Maintain independent CI workflows for each of the seven automated labs; retain explicit manual-review status for documentation/SQL-only labs.
- [x] Publish a human-readable inventory and test it against the machine-readable manifest.
- [ ] Verify all root README project counts, local paths and cross-repository links; keep this review separate from child execution tests.
- [x] Enforce child-local dependency/evidence paths, including symlink resolution, so one lab cannot cite files from another lab.
- [x] Reject malformed inventory schema scalar types and report symlink-resolution loops without crashing the validator; add regression tests.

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

**Definition of done:** each runnable child has an isolated setup/test procedure, inventory evidence stays within its owning child, and every casebook labels synthetic evidence and operational boundaries.

**Root verification boundary:** the root workflow validates the catalogue only. It does not replace the independently configured CI and manual review process for each child.

## Verification snapshot — 20 December 2026

All seven automated labs have a successful child workflow on current main `f4c2b95` or an unchanged child path on its immediately preceding commit. The evidence table in `docs/LAB-INVENTORY.md` records exact run IDs and SHAs.

- L2 9 tests; Data Analytics 9 tests on Python 3.10/3.12; FinTech Support QA 15 tests + Compose smoke; Help Desk 3 Windows checks; Incident Operations 23 tests on Python 3.11/3.12; Production Simulator 5 tests; Support Engineering 6 tests.
- JUnit artifacts were checked for zero failures and zero errors; the root inventory validator passed on current main.
- Child workflow configurations now support manual dispatch where missing and have bounded job timeouts. Manual-review casebook/SQL labs remain manual and are not represented as automated suites.
