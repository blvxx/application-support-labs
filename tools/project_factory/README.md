# Project Factory

Create a new, isolated Python support/engineering lab from one versioned template. The factory generates a working project skeleton, a child-specific GitHub Actions workflow and both root inventory registrations.

It uses only Python's standard library. It does not install dependencies, create GitHub repositories, push commits or modify sibling projects.

## Quick start

Run from the repository root:

```powershell
py tools/project_factory/create_project.py --slug api-health-lab --title "API Health Lab" --description "A synthetic API monitoring and troubleshooting practice project."
```

The command creates:

- A top-level child folder with `README.md`, `AGENTS.md`, `src/app.py`, `tests/test_app.py` and `.gitignore`.
- A path-scoped workflow at `.github/workflows/api-health-lab.yml`.
- A machine-readable entry in `lab-inventory.json`.
- A row in the marked section of `docs/LAB-INVENTORY.md`.

The generated workflow runs on Python 3.12, installs no third-party packages and only runs when the new child folder or its workflow changes.

## Safe preview and commands

List templates:

```powershell
py tools/project_factory/create_project.py --list-templates
```

Preview without writing:

```powershell
py tools/project_factory/create_project.py --slug api-health-lab --title "API Health Lab" --description "A synthetic API monitoring and troubleshooting practice project." --dry-run
```

Create and verify:

```powershell
py -m unittest discover -s api-health-lab/tests -v
py api-health-lab/src/app.py
python -m unittest discover -s tests/lab_inventory -v
python scripts/validate_lab_inventory.py
```

Review the generated diff, commit and push it to `main` using the usual Git workflow. The factory deliberately does not push automatically.

## Supported template

### `python-lab`

A standard-library Python project with:
- A tiny executable smoke-check entry point.
- Two starter unit tests.
- Project-level engineering and privacy rules.
- A README with reproducible commands.
- A path-scoped CI workflow with read-only repository permissions.
- Automatic JSON and Markdown inventory registration.

Templates live under `tools/project_factory/templates/`. Add a new template by adding its directory, declaring its files in `TEMPLATE_MAP`, and adding tests before exposing it in `SUPPORTED_TEMPLATES`.

## Safety and consistency rules

- Slugs are lowercase hyphenated names and must be unique.
- The factory never overwrites an existing child folder or workflow.
- Generated paths are resolved and checked to remain inside the repository.
- Titles/descriptions are single-line and pipe-free to protect Markdown table structure.
- The JSON inventory and human-readable inventory markers must both be valid before any write begins.
- File updates are written atomically. If a write fails, newly created files are removed and existing inventory files are restored.
- Dependencies remain inside the child project. The factory template does not modify root requirements.
- All example data must be synthetic. Never include customer data, production logs, secrets or credentials.

The factory's tests create temporary repository trees; they do not write test projects into this live repository.
