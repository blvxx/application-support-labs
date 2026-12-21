#!/usr/bin/env python3
"""Validate the root catalogue without merging child-project environments."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KINDS = {"python", "python-api", "python-qa", "python-data", "python-postgres", "powershell-html",
         "python-operations", "documentation", "postgresql-sql"}
VALIDATION_MODES = {"automated", "manual"}


def _safe_relative_path(value: Any, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty relative path")
    path = Path(value)
    if (
        path.is_absolute()
        or not path.parts
        or ".." in path.parts
        or path.as_posix() != value
    ):
        raise ValueError(f"{label} is not a normalized repository-relative path: {value!r}")
    return path


def _resolve_inside_root(root: Path, relative_path: Path, label: str) -> Path:
    """Resolve symlinks and reject references that escape the repository."""
    target = (root / relative_path).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"{label} resolves outside the repository")
    return target


def validate_inventory(root: Path, inventory_path: Path) -> list[str]:
    """Return all inventory errors; this function never runs child lab commands."""
    root = root.resolve()
    try:
        inventory_path = inventory_path.resolve()
    except (OSError, RuntimeError) as exc:
        return [f"cannot resolve inventory path: {exc}"]
    if not inventory_path.is_relative_to(root):
        return ["inventory path must be inside the repository"]
    try:
        payload = json.loads(inventory_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read inventory: {exc}"]

    if (
        not isinstance(payload, dict)
        or type(payload.get("schema_version")) is not int
        or payload["schema_version"] != 1
    ):
        return ["inventory must be an object with schema_version = 1"]
    labs = payload.get("labs")
    if not isinstance(labs, list) or not labs:
        return ["inventory.labs must be a non-empty array"]

    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_dirs: set[str] = set()

    for index, lab in enumerate(labs):
        label = f"labs[{index}]"
        if not isinstance(lab, dict):
            errors.append(f"{label} must be an object")
            continue
        lab_id = lab.get("id")
        if not isinstance(lab_id, str) or not SLUG.fullmatch(lab_id):
            errors.append(f"{label}.id must be a lowercase slug")
        elif lab_id in seen_ids:
            errors.append(f"duplicate lab id: {lab_id}")
        else:
            seen_ids.add(lab_id)

        directory_value = lab.get("directory")
        try:
            directory = _safe_relative_path(directory_value, f"{label}.directory")
            directory_text = directory.as_posix()
            if len(directory.parts) != 1:
                errors.append(f"{label}.directory must identify one top-level child folder")
            if directory_text in seen_dirs:
                errors.append(f"duplicate lab directory: {directory_text}")
            seen_dirs.add(directory_text)
            directory_target = _resolve_inside_root(root, directory, f"{label}.directory")
            if (root / directory).is_symlink():
                errors.append(f"{label}.directory must not be a symlink")
            if not directory_target.is_dir():
                errors.append(f"{label}: missing child directory {directory_text}")
        except (ValueError, OSError, RuntimeError) as exc:
            errors.append(str(exc))
            directory_text = ""

        kind = lab.get("kind")
        if not isinstance(kind, str) or kind not in KINDS:
            errors.append(f"{label}.kind is not a supported lab kind")
        if not isinstance(lab.get("environment"), str) or not lab["environment"].strip():
            errors.append(f"{label}.environment must explain the lab boundary")
        mode = lab.get("validation")
        if not isinstance(mode, str) or mode not in VALIDATION_MODES:
            errors.append(f"{label}.validation must be automated or manual")

        commands = lab.get("test_commands")
        if not isinstance(commands, list) or not commands or any(
            not isinstance(command, str) or not command.strip() for command in commands
        ):
            errors.append(f"{label}.test_commands must be a non-empty list of descriptions/commands")

        for field in ("dependencies", "evidence", "workflows"):
            values = lab.get(field)
            if not isinstance(values, list):
                errors.append(f"{label}.{field} must be an array")
                continue
            for value in values:
                try:
                    rel_path = _safe_relative_path(value, f"{label}.{field}")
                    target = _resolve_inside_root(root, rel_path, f"{label}.{field}")
                    if field in {"dependencies", "evidence"} and directory_text:
                        if not rel_path.is_relative_to(directory):
                            errors.append(
                                f"{label}.{field} must stay inside child directory "
                                f"{directory_text}: {value}"
                            )
                        if not target.is_relative_to(directory_target):
                            errors.append(
                                f"{label}.{field} resolves outside child directory "
                                f"{directory_text}: {value}"
                            )
                    if field == "workflows":
                        if rel_path.parts[:2] != (".github", "workflows") or rel_path.suffix not in {".yml", ".yaml"}:
                            errors.append(f"{label}: workflow must be under .github/workflows: {value}")
                        if not target.is_file():
                            errors.append(f"{label}: missing workflow {value}")
                        elif directory_text and directory_text not in target.read_text(encoding="utf-8"):
                            errors.append(f"{label}: workflow does not declare its child path: {value}")
                    elif not target.is_file():
                        noun = {"dependencies": "dependency", "evidence": "evidence"}[field]
                        errors.append(f"{label}: missing {noun} file: {value}")
                except (ValueError, OSError, RuntimeError) as exc:
                    errors.append(str(exc))

        workflow_count = len(lab.get("workflows", [])) if isinstance(lab.get("workflows"), list) else 0
        if mode == "automated" and workflow_count == 0:
            errors.append(f"{label}: automated validation requires at least one child workflow")
        if mode == "manual" and workflow_count:
            errors.append(f"{label}: manual-only lab must not claim automated workflows")

    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    inventory = root / "lab-inventory.json"
    errors = validate_inventory(root, inventory)
    if errors:
        print("LAB INVENTORY FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    payload = json.loads(inventory.read_text(encoding="utf-8"))
    automated = sum(lab["validation"] == "automated" for lab in payload["labs"])
    manual = len(payload["labs"]) - automated
    print(
        f"LAB INVENTORY PASSED: {len(payload['labs'])} labs · "
        f"{automated} independently wired CI labs · {manual} manual-review labs"
    )
    print("Child environments and dependency sets are not installed or combined by this root check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
