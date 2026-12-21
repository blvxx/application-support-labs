# Contributing

This repository is an index of independent support, incident, data and QA labs. Select one child lab and follow its own setup.

1. Read AGENTS.md, README.md and the selected child project's README/runbook.
2. For a new standard-library, FastAPI or Playwright lab, start with the matching Project Factory template in tools/project_factory/README.md rather than copying an existing project by hand.
3. Keep dependencies and test commands inside the selected child directory.
4. Use synthetic tickets, users, logs, metrics and incident timelines only.
5. Keep operational scripts read-only by default and make side effects explicit.
6. Tests should cover normal behavior, failure paths and safety constraints.
7. Label assumptions, hypotheses and confirmed facts separately in incident analysis.
8. Update root README and lab inventory when a child's scope or commands change.
9. Never commit credentials, private customer logs, local databases or generated test output.

Before pushing a new project, run its child tests and the root inventory checks. The Project Factory does not commit or push automatically.
