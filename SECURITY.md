# Security Policy

Report suspected vulnerabilities privately through GitHub's security reporting feature when enabled. Do not publish production logs, customer tickets, credentials, personal data or exploit details in public issues.

Operational safety rules:
- Diagnostic scripts are read-only unless a lab explicitly documents a disposable write scenario.
- Never silently kill processes, restart services, modify permissions, delete files or change network configuration.
- Use synthetic account IDs, tickets, hostnames, metrics and logs.
- SQL diagnostics should be read-only; any write example must be clearly isolated and reversible.
- Redact secrets and personal information from screenshots and copied command output.
