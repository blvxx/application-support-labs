# AGENTS.md — Project Factory

## Purpose
Maintain the project generator that creates independent engineering labs and registers them in the root catalogue.

## Contracts
- Keep the generator dependency-free; optional packages belong only to generated child projects.
- The root inventory schema remains version 1 unless a deliberate migration updates the validator, tests and documentation together.
- Every generated automated lab must contain a workflow under .github/workflows with a path filter naming its child directory.
- Every generated lab must be registered in lab-inventory.json and docs/LAB-INVENTORY.md.
- Keep the human inventory row between PROJECT_FACTORY_ROWS_START and PROJECT_FACTORY_ROWS_END.
- Use the exact same slug for the child directory, inventory ID and workflow filename.
- Do not overwrite existing folders/files or create paths outside the repository.
- Reject newlines and pipe characters in title/description inputs before inserting them into Markdown.
- Use atomic writes and rollback if a multi-file write fails.
- Never push commits or perform Git operations from the generator.
- Never add root-level dependencies for a generated child project.

## Template changes
- Keep template metadata, generated files, inventory kind, dependencies, commands and evidence together in TEMPLATE_SPECS.
- Every template needs project-specific tests, a matching path-scoped workflow and explicit local verification commands.
- Add regression tests before adding a template to SUPPORTED_TEMPLATES.
- Update scripts/validate_lab_inventory.py when a new inventory kind is introduced.
- Keep API and browser fixtures local and deterministic. Do not call production systems.
- Do not place real secrets, production endpoints, private customer data or real operational logs in template files.

## Verification
From the repository root:

```bash
python -m unittest discover -s tools/project_factory/tests -v
python -m unittest discover -s tests/lab_inventory -v
python scripts/validate_lab_inventory.py
```

The Project Factory workflow runs the generator suite. Root inventory validation remains a separate check.
