# Project Factory

Create independent support and engineering labs from versioned templates. The factory generates a project skeleton, a child-specific GitHub Actions workflow and both root inventory registrations.

The generator itself uses only Python's standard library. Optional packages are installed only inside the generated child project. It does not create GitHub repositories, push commits or modify sibling projects.

## Choose a template

| Template | Use it for | Generated checks |
|---|---|---|
| `python-lab` | Small scripts, diagnostics and standard-library exercises | unittest + executable smoke check |
| `fastapi-lab` | REST API practice, request validation and API contracts | pytest + FastAPI TestClient smoke check |
| `playwright-lab` | Browser UI automation against a local page | pytest + Playwright/Chromium |

List the current templates:

```powershell
py tools/project_factory/create_project.py --list-templates
```

## Create a project

Preview first with `--dry-run`. The generator does not write files during a preview.

### Standard Python project

```powershell
py tools/project_factory/create_project.py --slug log-parser-lab --title "Log Parser Lab" --description "A synthetic application log parsing and troubleshooting exercise." --template python-lab --dry-run
```

### FastAPI project

```powershell
py tools/project_factory/create_project.py --slug api-contract-lab --title "API Contract Lab" --description "A synthetic REST API for practicing request validation and contract tests." --template fastapi-lab --dry-run
```

### Playwright browser QA project

```powershell
py tools/project_factory/create_project.py --slug browser-qa-lab --title "Browser QA Lab" --description "A local browser automation exercise with deterministic UI behavior." --template playwright-lab --dry-run
```

Remove `--dry-run` to create the project. Every generated project includes:

- `README.md` and `AGENTS.md` with runnable instructions and boundaries.
- Starter source, tests and a child-local dependency file when needed.
- A path-scoped workflow under `.github/workflows/` with read-only repository permissions.
- An entry in `lab-inventory.json` and a row in `docs/LAB-INVENTORY.md`.

## Verify the generated project

Use the exact commands printed in the generated inventory entry. Typical commands:

```powershell
# Standard library
py -m unittest discover -s log-parser-lab/tests -v
py log-parser-lab/src/app.py

# FastAPI
py -m pip install -r api-contract-lab/requirements.txt
py -m pytest -q api-contract-lab/tests
py api-contract-lab/src/smoke_check.py

# Playwright
py -m pip install -r browser-qa-lab/requirements.txt
py -m playwright install chromium
py -m pytest -q browser-qa-lab/tests

# Root catalogue checks
py -m unittest discover -s tests/lab_inventory -v
py scripts/validate_lab_inventory.py
```

Review the generated diff, then commit and push it to `main` using the usual Git workflow. The factory deliberately does not push automatically.

## Safety and consistency rules

- Slugs are lowercase hyphenated names and must be unique.
- The factory never overwrites an existing child folder or workflow.
- Generated paths are resolved and checked to remain inside the repository.
- Titles/descriptions are single-line and pipe-free to protect Markdown table structure.
- The JSON inventory and human-readable inventory markers must both be valid before any write begins.
- File updates are written atomically. If a write fails, newly created files are removed and existing inventory files are restored.
- Dependencies remain inside the child project. The factory never modifies root requirements.
- Browser automation defaults to a local static page; API examples use deterministic in-memory responses.
- All example data must be synthetic. Never include customer data, production logs, secrets or credentials.

The factory tests use temporary repository trees; they do not write demonstration projects into this live repository. Each real project created later receives its own independent CI run.
