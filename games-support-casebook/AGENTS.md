# AGENTS.md — Games Support Casebook

## Project purpose
A documentation-only portfolio casebook with fictional game-support scenarios. It demonstrates player communication, evidence collection, prioritisation, safe triage and L1/L2 escalation. It is not a real support knowledge base or an employer policy.

## Content rules
- Keep all players, account references, match IDs, purchases and events fictional.
- Never include real player data, contact details, account identifiers, credentials or private moderation evidence.
- Every case must include a fictional player message, simulated priority, English first response, triage, a decision or escalation path, an internal handover note and a privacy/security boundary.
- Handover notes must separate confirmed facts from reported or unverified information and name the next owner plus next-update field.
- Do not ask for passwords, one-time codes, recovery phrases, full payment-card details or unrestricted device/network data.
- Keep P1–P4 definitions consistent with the guide and treat sample priorities as illustrative.
- Do not promise refunds, compensation, ban reversals, enforcement outcomes or response times without explicit authority/published policy.
- Treat credible real-world safety threats as urgent and follow the appropriate safety escalation path; do not ask users to investigate or confront other players.
- Keep README case links valid and make sure every case ID is present in the case index.

## Validation
From the repository root:

```bash
python games-support-casebook/scripts/validate_casebook.py --casebook-dir games-support-casebook
python -m unittest discover -s games-support-casebook/tests -v
```

The GitHub Actions workflow runs the structural/privacy/link validator and its unit tests. These automated checks do not replace editorial review of tone, policy nuance or the accuracy of future scenarios.
