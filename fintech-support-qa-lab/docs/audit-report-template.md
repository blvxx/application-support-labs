# API & Webhook Reliability Audit — Report

> Replace all bracketed fields. Use synthetic or client-approved sanitized evidence only. Do not include secrets, authorization headers, raw customer data, or full production payloads.

## 1. Engagement details

| Field | Value |
|---|---|
| Client / project | [Name or internal reference] |
| Integration flow | [System A → System B; business event] |
| Environment | [Staging / sandbox] |
| Review window | [Start — end, timezone] |
| Report version | [Version] |
| Reviewer | [Name / role] |
| Client technical contact | [Name / role] |
| Authorization reference | [Ticket / approval reference] |

## 2. Executive summary

**Overall result:** [No material issue observed / Improvements recommended / Significant reliability risk identified / Inconclusive]

[Summarize the tested flow, the most important observations, and the next decision in plain language.]

### Findings at a glance

| Priority | Count | Interpretation |
|---|---:|---|
| Critical | [0] | [Count] |
| High | [0] | [Count] |
| Medium | [0] | [Count] |
| Low | [0] | [Count] |
| Informational | [0] | [Count] |

Do not treat an untested condition as a passing check.

## 3. Scope and boundaries

### Included
- [One agreed integration flow]
- [Endpoints / webhook event types]
- [Test cases and data categories]
- [Retest, if performed]

### Excluded
- [Production write operations]
- [External provider systems not made available]
- [Load/security/compliance assessments not included]
- [Other exclusions]

### Environment and access
[Describe the staging/sandbox environment, access method at a high level, and any restrictions. Never record credentials or secret values.]

## 4. Method

Describe the evidence sources actually used:

- API contract and documentation: [Reference]
- Request/response checks: [Tool / run reference]
- Webhook delivery or sender logs: [Available / unavailable]
- Persisted state / reconciliation: [Read-only method]
- Automated regression checks: [Command, version, result]
- Time window and timezone: [Details]

## 5. Test coverage

| ID | Scenario | Expected behavior | Actual result | Evidence reference | Status |
|---|---|---|---|---|---|
| T-01 | Valid event | [Expected] | [Observed] | [Evidence ID] | [PASS/FAIL/BLOCKED/NOT TESTED] |
| T-02 | Invalid signature | Request rejected; state unchanged | [Observed] | [Evidence ID] | [Status] |
| T-03 | Duplicate delivery | Same logical event is not applied twice | [Observed] | [Evidence ID] | [Status] |
| T-04 | Event ID reused with different data | Conflict or documented safe behavior | [Observed] | [Evidence ID] | [Status] |
| T-05 | Timeout / retry | [Contract-specific behavior] | [Observed] | [Evidence ID] | [Status] |
| T-06 | Delayed / out-of-order event | [Contract-specific behavior] | [Observed] | [Evidence ID] | [Status] |
| T-07 | Data consistency | Final records match the agreed business rule | [Observed] | [Evidence ID] | [Status] |

Add or remove scenarios to match the agreed scope. A scenario marked BLOCKED or NOT TESTED must not be counted as PASS.

## 6. Findings

Repeat the following block for each finding.

### [F-01] [Concise finding title]

| Attribute | Value |
|---|---|
| Priority | [Critical / High / Medium / Low / Informational] |
| Area | [Contract / Signature / Delivery / Idempotency / Consistency / Diagnostics] |
| Status | [Open / Fixed pending retest / Verified / Accepted risk] |
| Affected flow | [Flow or endpoint] |

**Observation**  
[What was directly observed. Avoid assumptions.]

**Evidence**  
[Sanitized request ID, event ID, timestamp with timezone, response code, test output, or screenshot reference.]

**Reproduction**  
1. [Prerequisite]
2. [Action]
3. [Observed result]

**Expected behavior**  
[Reference the agreed API contract or business rule.]

**Potential impact**  
[Explain the plausible consequence. Label it as potential unless it was directly demonstrated.]

**Recommendation**  
[Smallest actionable change or additional check.]

**Retest result**  
[Not performed / PASS / FAIL, with evidence reference.]

## 7. Limitations and unresolved questions

- [Missing provider delivery logs]
- [Unavailable test case or external dependency]
- [Insufficient event history]
- [Business rule not confirmed]
- [Other limitations]

State explicitly when evidence is insufficient to confirm a root cause, duplicate charge, lost event, or data-loss incident.

## 8. Prioritized action plan

| Priority | Action | Suggested owner | Dependency | Verification |
|---|---|---|---|---|
| [High] | [Action] | [Role] | [Dependency] | [How to verify] |
| [Medium] | [Action] | [Role] | [Dependency] | [How to verify] |

## 9. Retest and closure

| Finding ID | Fix supplied by | Retest date | Result | Evidence |
|---|---|---|---|---|
| [F-01] | [Owner] | [Date] | [PASS/FAIL/NOT RETESTED] | [Reference] |

**Closure statement:** [Summarize what was verified and what remains open.]

## 10. Data handling statement

[Confirm which sanitized artifacts were retained, where they are stored, who has access, and when they will be deleted under the agreed process.]

---

## Reviewer checklist

- [ ] Scope and authorization are recorded.
- [ ] Environment is identified as staging/sandbox.
- [ ] Secrets and personal/customer data are excluded from the report.
- [ ] Observations, hypotheses, and recommendations are clearly separated.
- [ ] Every finding has a reproducible evidence reference or is labelled as unconfirmed.
- [ ] BLOCKED and NOT TESTED checks are not reported as passing.
- [ ] No unsupported claim of production readiness, compliance, or guaranteed risk reduction is made.
