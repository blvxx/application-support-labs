# Contributing

This repository is an index of independent support, incident, data and QA labs. Select one child lab and follow its own setup.

1. Read AGENTS.md, README.md and the selected child project's README/runbook.
2. Keep dependencies and test commands inside the selected child directory.
3. Use synthetic tickets, users, logs, metrics and incident timelines only.
4. Keep operational scripts read-only by default and make side effects explicit.
5. Tests should cover normal behavior, failure paths and safety constraints.
6. Label assumptions, hypotheses and confirmed facts separately in incident analysis.
7. Update root README and lab inventory when a child's scope or commands change.
8. Never commit credentials, private customer logs, local databases or generated test output.
