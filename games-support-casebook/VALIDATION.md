# Games Support Casebook — Validation

The casebook is documentation-only, so CI does not pretend to run a game or a support platform. Instead it runs a deterministic quality gate over the Markdown source.

## Checks

The validator checks:
- The six expected case IDs exist exactly once.
- Every case includes a player message, simulated priority, English first response, triage, decision/escalation, internal note/handover and privacy/security boundary.
- Each handover names an owner and a next-update field.
- Each privacy boundary mentions password, one-time-code, recovery-phrase and payment-card protection.
- The README index contains every case ID.
- Relative Markdown links resolve to files inside the project.
- The priority guide covers P1–P4, credential safety and the handover checklist.

## Run locally

From the repository root:

```bash
python games-support-casebook/scripts/validate_casebook.py --casebook-dir games-support-casebook
python -m unittest discover -s games-support-casebook/tests -v
```

To save machine-readable evidence:

```bash
python games-support-casebook/scripts/validate_casebook.py --casebook-dir games-support-casebook --json-output games-support-casebook/reports/casebook-validation.json
```

The validator uses only Python's standard library. CI uploads the JSON quality report. Structural checks are not a substitute for editorial review or a real employer's policy review.
