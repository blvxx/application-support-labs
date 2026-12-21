# AGENTS.md — Project Factory

## Purpose
Maintain the standard-library project generator that creates independent child labs and registers them in the root catalogue.

## Contracts
- Keep the first template dependency-free and isolated.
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
- Keep placeholder names explicit: SLUG, TITLE, TITLE_PY and DESCRIPTION.
- Each template needs a generated-project smoke test and a path-scoped CI workflow.
- Add regression tests before adding a template to SUPPORTED_TEMPLATES.
- Do not place real secrets, production endpoints, private customer data or real operational logs in template files.

## Verification
From the repository root:

```bash
python -m unittest discover -s tools/project_factory/tests -v
```

The workflow .github/workflows/project-factory.yml runs the same suite. Root inventory validation remains a separate check.
