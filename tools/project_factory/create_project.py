#!/usr/bin/env python3
"""Create an isolated engineering lab and register it in the root inventory."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MARKER_START = "<!-- PROJECT_FACTORY_ROWS_START -->"
MARKER_END = "<!-- PROJECT_FACTORY_ROWS_END -->"

TEMPLATE_SPECS: dict[str, dict[str, Any]] = {
    "python-lab": {
        "kind": "python",
        "environment": "isolated Python 3.12 standard-library project; no shared root dependencies",
        "human_environment": "Python 3.12 standard library; isolated child project",
        "dependencies": [],
        "test_commands": [
            "python -m unittest discover -s {slug}/tests -v",
            "python {slug}/src/app.py",
        ],
        "human_validation": "python -m unittest discover -s {slug}/tests -v",
        "evidence": [
            "{slug}/README.md",
            "{slug}/AGENTS.md",
            "{slug}/src/app.py",
            "{slug}/tests/test_app.py",
        ],
        "files": {
            "README.md": "README.md.tmpl",
            "AGENTS.md": "AGENTS.md.tmpl",
            ".gitignore": "gitignore.tmpl",
            "src/app.py": "src/app.py.tmpl",
            "tests/test_app.py": "tests/test_app.py.tmpl",
        },
    },
    "fastapi-lab": {
        "kind": "python-api",
        "environment": "isolated Python 3.12 FastAPI project; install only {slug}/requirements.txt",
        "human_environment": "FastAPI + pytest; dependencies isolated in requirements.txt",
        "dependencies": ["{slug}/requirements.txt"],
        "test_commands": [
            "python -m pip install -r {slug}/requirements.txt",
            "python -m pytest -q {slug}/tests",
            "python {slug}/src/smoke_check.py",
        ],
        "human_validation": "install child requirements, run pytest and the API smoke check",
        "evidence": [
            "{slug}/README.md",
            "{slug}/AGENTS.md",
            "{slug}/requirements.txt",
            "{slug}/src/app.py",
            "{slug}/src/smoke_check.py",
            "{slug}/tests/test_app.py",
        ],
        "files": {
            "README.md": "README.md.tmpl",
            "AGENTS.md": "AGENTS.md.tmpl",
            ".gitignore": "gitignore.tmpl",
            "requirements.txt": "requirements.txt.tmpl",
            "src/app.py": "src/app.py.tmpl",
            "src/smoke_check.py": "src/smoke_check.py.tmpl",
            "tests/test_app.py": "tests/test_app.py.tmpl",
        },
    },
    "playwright-lab": {
        "kind": "python-qa",
        "environment": "isolated Python 3.12 browser QA project; install pytest-playwright and Chromium only in the child environment",
        "human_environment": "pytest + Playwright/Chromium; dependencies isolated in requirements.txt",
        "dependencies": ["{slug}/requirements.txt"],
        "test_commands": [
            "python -m pip install -r {slug}/requirements.txt",
            "python -m playwright install chromium",
            "python -m pytest -q {slug}/tests",
        ],
        "human_validation": "install child requirements, install Chromium and run pytest",
        "evidence": [
            "{slug}/README.md",
            "{slug}/AGENTS.md",
            "{slug}/requirements.txt",
            "{slug}/src/index.html",
            "{slug}/tests/test_ui.py",
        ],
        "files": {
            "README.md": "README.md.tmpl",
            "AGENTS.md": "AGENTS.md.tmpl",
            ".gitignore": "gitignore.tmpl",
            "requirements.txt": "requirements.txt.tmpl",
            "src/index.html": "src/index.html.tmpl",
            "tests/test_ui.py": "tests/test_ui.py.tmpl",
        },
    },
}
SUPPORTED_TEMPLATES = tuple(TEMPLATE_SPECS)


class FactoryError(ValueError):
    """Raised when a project cannot be created without violating repository rules."""


def discover_repository_root(start: Path | None = None) -> Path:
    """Find a repository root by its inventory and human-readable catalogue."""
    start = (start or Path.cwd()).resolve()
    candidates = (start, *start.parents)
    for candidate in candidates:
        if (
            (candidate / "lab-inventory.json").is_file()
            and (candidate / "docs" / "LAB-INVENTORY.md").is_file()
            and (candidate / "tools" / "project_factory" / "templates").is_dir()
        ):
            return candidate
    raise FactoryError(
        "cannot find repository root; pass --root with a directory containing "
        "lab-inventory.json and docs/LAB-INVENTORY.md"
    )


def _single_line(value: str, label: str, *, minimum: int, maximum: int) -> str:
    if not isinstance(value, str):
        raise FactoryError(f"{label} must be text")
    value = value.strip()
    if not minimum <= len(value) <= maximum:
        raise FactoryError(f"{label} must contain between {minimum} and {maximum} characters")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise FactoryError(f"{label} must be a single line without control characters")
    if "|" in value:
        raise FactoryError(f"{label} must not contain '|' because it is added to a Markdown table")
    return value


def validate_project_inputs(slug: str, title: str, description: str, template: str) -> tuple[str, str, str]:
    slug = slug.strip() if isinstance(slug, str) else ""
    if not SLUG_PATTERN.fullmatch(slug) or len(slug) > 60:
        raise FactoryError(
            "slug must be a lowercase hyphenated name, for example api-health-lab"
        )
    if template not in TEMPLATE_SPECS:
        raise FactoryError(
            f"unsupported template {template!r}; available: {', '.join(SUPPORTED_TEMPLATES)}"
        )
    title = _single_line(title, "title", minimum=3, maximum=80)
    description = _single_line(description, "description", minimum=10, maximum=180)
    return slug, title, description


def _safe_target(root: Path, relative: str) -> Path:
    root = root.resolve()
    relative_path = Path(relative)
    if (
        relative_path.is_absolute()
        or not relative_path.parts
        or ".." in relative_path.parts
        or relative_path.as_posix() != relative
    ):
        raise FactoryError(f"generated path is not a normalized relative path: {relative}")

    candidate = root
    for part in relative_path.parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise FactoryError(f"generated path must not use symlinks: {relative}")

    target = candidate.resolve()
    if not target.is_relative_to(root):
        raise FactoryError(f"generated path escapes repository root: {relative}")
    return target


def _load_template(template_root: Path, filename: str) -> str:
    path = (template_root / filename).resolve()
    if not path.is_relative_to(template_root.resolve()) or not path.is_file():
        raise FactoryError(f"template file is missing or unsafe: {filename}")
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise FactoryError(f"cannot read template {filename}: {type(exc).__name__}") from None


def _render(content: str, replacements: dict[str, str]) -> str:
    for key, value in replacements.items():
        content = content.replace("{{" + key + "}}", value)
    unresolved = re.findall(r"\{\{[A-Z_]+\}\}", content)
    if unresolved:
        raise FactoryError(f"template contains unresolved placeholders: {', '.join(unresolved)}")
    return content


def build_lab_entry(slug: str, template: str = "python-lab") -> dict[str, Any]:
    """Build the machine-readable inventory entry from template metadata."""
    spec = TEMPLATE_SPECS[template]
    workflow = f".github/workflows/{slug}.yml"
    return {
        "id": slug,
        "directory": slug,
        "kind": spec["kind"],
        "environment": spec["environment"].format(slug=slug),
        "dependencies": [value.format(slug=slug) for value in spec["dependencies"]],
        "validation": "automated",
        "test_commands": [value.format(slug=slug) for value in spec["test_commands"]],
        "workflows": [workflow],
        "evidence": [value.format(slug=slug) for value in spec["evidence"]],
    }


def _update_inventory(root: Path, entry: dict[str, Any]) -> str:
    inventory_path = root / "lab-inventory.json"
    try:
        payload = json.loads(inventory_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise FactoryError("lab-inventory.json is missing or contains invalid JSON") from None

    if (
        not isinstance(payload, dict)
        or type(payload.get("schema_version")) is not int
        or payload.get("schema_version") != 1
        or not isinstance(payload.get("labs"), list)
    ):
        raise FactoryError("lab-inventory.json must use schema_version 1 and contain a labs array")

    for existing in payload["labs"]:
        if not isinstance(existing, dict):
            raise FactoryError("lab-inventory.json contains a malformed lab entry")
        if existing.get("id") == entry["id"]:
            raise FactoryError(f"lab id already exists: {entry['id']}")
        if existing.get("directory") == entry["directory"]:
            raise FactoryError(f"lab directory already exists: {entry['directory']}")

    payload["labs"].append(entry)
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _update_human_inventory(root: Path, entry: dict[str, Any], title: str, template: str) -> str:
    path = root / "docs" / "LAB-INVENTORY.md"
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        raise FactoryError("docs/LAB-INVENTORY.md is missing or unreadable") from None

    if content.count(MARKER_START) != 1 or content.count(MARKER_END) != 1:
        raise FactoryError(
            "docs/LAB-INVENTORY.md must contain exactly one PROJECT_FACTORY_ROWS_START "
            "and PROJECT_FACTORY_ROWS_END marker"
        )

    before, remainder = content.split(MARKER_START, 1)
    rows, after = remainder.split(MARKER_END, 1)
    if rows.strip() and entry["directory"] in rows:
        raise FactoryError(f"lab is already listed in the human-readable inventory: {entry['directory']}")

    spec = TEMPLATE_SPECS[template]
    workflow = entry["workflows"][0]
    command = spec["human_validation"].format(slug=entry["directory"])
    row = (
        f"| {title} | {entry['directory']}/ | {spec['human_environment']} | "
        f"{command} | {workflow} |"
    )
    updated_rows = rows.rstrip()
    updated_rows = (updated_rows + "\n" if updated_rows else "\n") + row + "\n"
    return before + MARKER_START + updated_rows + MARKER_END + after


def build_project_files(
    root: Path,
    slug: str,
    title: str,
    description: str,
    template: str = "python-lab",
) -> dict[str, str]:
    """Render the project tree and its path-scoped GitHub Actions workflow."""
    if template not in TEMPLATE_SPECS:
        raise FactoryError(f"unsupported template {template!r}")
    template_root = Path(__file__).resolve().parent / "templates" / template
    replacements = {
        "SLUG": slug,
        "TITLE": title,
        "TITLE_HTML": html.escape(title, quote=True),
        "TITLE_PY": json.dumps(title, ensure_ascii=False),
        "DESCRIPTION": description,
    }
    files: dict[str, str] = {}
    for destination, source in TEMPLATE_SPECS[template]["files"].items():
        rendered = _render(_load_template(template_root, source), replacements)
        files[f"{slug}/{destination}"] = rendered

    workflow = _render(_load_template(template_root, "workflow.yml.tmpl"), replacements)
    files[f".github/workflows/{slug}.yml"] = workflow
    return files


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as stream:
            temporary_name = stream.name
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def _write_transaction(root: Path, files: dict[str, str]) -> None:
    targets = {relative: _safe_target(root, relative) for relative in files}
    originals: dict[str, bytes | None] = {}
    for relative, target in targets.items():
        originals[relative] = target.read_bytes() if target.exists() else None

    created_directories: set[Path] = set()
    for target in targets.values():
        parent = target.parent
        while parent != root and not parent.exists():
            created_directories.add(parent)
            parent = parent.parent

    written: list[str] = []
    try:
        for relative, target in targets.items():
            _atomic_write(target, files[relative].encode("utf-8"))
            written.append(relative)
    except Exception:
        for relative in reversed(written):
            target = targets[relative]
            original = originals[relative]
            try:
                if original is None:
                    target.unlink(missing_ok=True)
                else:
                    _atomic_write(target, original)
            except OSError:
                pass
        for directory in sorted(created_directories, key=lambda item: len(item.parts), reverse=True):
            try:
                directory.rmdir()
            except OSError:
                pass
        raise


def create_project(
    root: Path,
    slug: str,
    title: str,
    description: str,
    template: str = "python-lab",
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Create the child project, workflow and both inventory registrations."""
    root = root.resolve()
    if not (root / "lab-inventory.json").is_file():
        raise FactoryError("repository root is missing lab-inventory.json")
    if not (root / "docs" / "LAB-INVENTORY.md").is_file():
        raise FactoryError("repository root is missing docs/LAB-INVENTORY.md")

    slug, title, description = validate_project_inputs(slug, title, description, template)
    entry = build_lab_entry(slug, template)
    new_files = build_project_files(root, slug, title, description, template)

    project_directory = _safe_target(root, slug)
    if project_directory.exists():
        raise FactoryError(f"project directory already exists: {slug}")
    workflow_path = _safe_target(root, entry["workflows"][0])
    if workflow_path.exists():
        raise FactoryError(f"workflow already exists: {entry['workflows'][0]}")
    for relative in new_files:
        if _safe_target(root, relative).exists():
            raise FactoryError(f"refusing to overwrite existing file: {relative}")

    inventory_content = _update_inventory(root, entry)
    human_inventory_content = _update_human_inventory(root, entry, title, template)
    planned_files = dict(new_files)
    planned_files["lab-inventory.json"] = inventory_content
    planned_files["docs/LAB-INVENTORY.md"] = human_inventory_content

    summary = {
        "status": "dry-run" if dry_run else "created",
        "id": slug,
        "directory": slug,
        "template": template,
        "workflow": entry["workflows"][0],
        "files": sorted(planned_files),
        "inventory_entry": entry,
    }
    if not dry_run:
        _write_transaction(root, planned_files)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create an isolated lab from a repository template and register it in inventory"
    )
    parser.add_argument("--slug", help="lowercase directory/id, e.g. api-health-lab")
    parser.add_argument("--title", help="human-readable project title")
    parser.add_argument("--description", help="one-line project purpose")
    parser.add_argument("--template", default="python-lab", choices=SUPPORTED_TEMPLATES)
    parser.add_argument("--root", type=Path, help="repository root; auto-detected by default")
    parser.add_argument("--dry-run", action="store_true", help="show planned paths without writing files")
    parser.add_argument("--list-templates", action="store_true", help="list available project templates")
    args = parser.parse_args(argv)

    if args.list_templates:
        print("\n".join(SUPPORTED_TEMPLATES))
        return 0
    if not args.slug or not args.title or not args.description:
        parser.error("--slug, --title and --description are required unless --list-templates is used")

    try:
        root = args.root.resolve() if args.root else discover_repository_root()
        summary = create_project(
            root,
            args.slug,
            args.title,
            args.description,
            args.template,
            dry_run=args.dry_run,
        )
    except (FactoryError, OSError, RuntimeError) as exc:
        print(f"Project creation failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if args.dry_run:
        print("Dry run only: no files were written.")
    else:
        print("Project created. Run the generated test command, inspect the diff, then commit and push.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
