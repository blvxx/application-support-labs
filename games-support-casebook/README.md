# Games Support Casebook

A practical **simulated** casebook for player-facing game support. It demonstrates how to clarify a player's issue, assess urgency, collect safe evidence, communicate clearly, decide when to escalate and leave a useful handover.

> **Portfolio scope:** all players, game names, order references and events in this casebook are fictional. These are practice scenarios, not real customer tickets, employer policies or claims of commercial support experience.

## Support workflow

1. **Acknowledge** the player's problem without blaming them or making promises.
2. **Scope impact** — one player, one platform, a region or a wider service.
3. **Verify safely** using the approved account-verification workflow. Never request a password, one-time code, recovery phrase or full payment-card details.
4. **Collect evidence** — game/platform, region, time and timezone, client version, order reference, error code and reproduction steps.
5. **Check** known incidents, service status and relevant account/transaction records.
6. **Resolve or escalate** within documented permissions; state what happens next and when the player will receive an update.
7. **Close the loop** with the outcome, evidence, remaining risk and a concise internal note.

## Case index

| Case | Priority in this simulation | Main skill |
|---|---|---|
| [GS-001 — Purchase not credited](cases.md#gs-001--purchase-not-credited) | P2; P1 if widespread | Payment triage and transaction reconciliation |
| [GS-002 — Suspected account compromise](cases.md#gs-002--suspected-account-compromise) | P1 | Security-first handling and restricted access |
| [GS-003 — Cannot log in after update](cases.md#gs-003--cannot-log-in-after-update) | P2 | Reproduction, platform checks and escalation |
| [GS-004 — High ping and disconnects](cases.md#gs-004--high-ping-and-disconnects) | P2/P3 by impact | Network troubleshooting and evidence |
| [GS-005 — Ban appeal](cases.md#gs-005--ban-appeal) | P2 | Neutral communication and policy-based review |
| [GS-006 — Toxicity / abusive behavior report](cases.md#gs-006--toxicity--abusive-behavior-report) | P2; P1 for credible immediate threats | Safety, evidence preservation and moderation escalation |

## What each case contains

- Player-facing first response in English.
- Minimum safe information to collect.
- Support-side checks and decision path.
- Escalation boundary and next-update wording.
- Internal ticket note / handover example.

[Open all six case walkthroughs](cases.md) · [Priority, communication and handover guide](priority-and-communication.md)

## Skills demonstrated

Player communication · ticket triage · prioritisation · incident awareness · payment and account troubleshooting · evidence collection · escalation · English support writing · internal documentation.

## Boundaries

The example priorities and response targets are illustrative only; a real support team must follow its own published policy and contractual SLA. Support must not bypass account security, reverse enforcement decisions without authority, promise refunds or compensation without approval, or request secrets from players.


## Automated documentation QA

Run the structural, privacy and local-link validator from the repository root:

```bash
python games-support-casebook/scripts/validate_casebook.py --casebook-dir games-support-casebook
python -m unittest discover -s games-support-casebook/tests -v
```

The validator requires all six case IDs and checks seven required sections per case, owner/next-update fields in handovers, credential/privacy reminders, the README index and relative Markdown links. CI uploads a JSON quality report. This validates document structure; it does not replace editorial review of tone or a real company's policies. See [validation details](VALIDATION.md).

A project-specific [AGENTS.md](AGENTS.md) records the content and privacy rules.

## CI evidence

[Successful Games Support Casebook validation](https://github.com/blvxx/application-support-labs/actions/runs/50722322758) · Tested revision: `be5da46`. The workflow validated all six cases, seven required sections per case, ten local Markdown links and three Markdown files. All seven validator unit tests passed, and the JSON quality report was uploaded as an artifact.
