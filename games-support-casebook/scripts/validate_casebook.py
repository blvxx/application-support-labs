#!/usr/bin/env python3
"""Lint the structure, privacy reminders and internal links in the fictional game-support casebook."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

EXPECTED_CASE_IDS = tuple(f"GS-{number:03d}" for number in range(1, 7))
CASE_HEADER = re.compile(r"^## (GS-\d{3}) — (.+?)\s*$", re.MULTILINE)
LOCAL_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REQUIRED_CASE_PATTERNS = {
    "player message": re.compile(r"^\*\*Player message\*\*\s*$", re.MULTILINE),
    "simulated priority": re.compile(r"^\*\*Simulated priority:\*\*", re.MULTILINE),
    "English first response": re.compile(r"^\*\*First response \(EN\)\*\*\s*$", re.MULTILINE),
    "triage": re.compile(r"^\*\*(?:Safe triage|Triage|Triage checklist)\*\*\s*$", re.MULTILINE),
    "decision or escalation": re.compile(r"^\*\*(?:Decision|Escalation)\*\*\s*$", re.MULTILINE),
    "internal note / handover": re.compile(r"^\*\*Internal note / handover\*\*\s*$", re.MULTILINE),
    "privacy / security boundary": re.compile(r"^\*\*Privacy / security boundary\*\*\s*$", re.MULTILINE),
}
PRIVACY_TERMS = ("password", "one-time", "recovery", "card")
PRIORITY_TERMS = ("P1", "P2", "P3", "P4")


class CasebookValidationError(ValueError):
    """Raised when the casebook does not meet its documented quality contract."""


def _read_markdown(casebook_dir: Path, filename: str) -> str:
    path = casebook_dir / filename
    if not path.is_file():
        raise CasebookValidationError(f"required file is missing: {filename}")
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CasebookValidationError(
            f"cannot read {filename}: {type(exc).__name__}"
        ) from None


def _validate_local_links(casebook_dir: Path, filename: str, content: str) -> int:
    checked = 0
    for target in LOCAL_LINK.findall(content):
        target = target.strip().split(maxsplit=1)[0].strip("<>")
        if not target or target.startswith(("#", "https://", "http://", "mailto:", "tel:")):
            continue
        path_part = target.split("#", 1)[0].split("?", 1)[0]
        if not path_part:
            continue
        checked += 1
        candidate = (casebook_dir / filename).parent / path_part
        if not candidate.resolve().is_file():
            raise CasebookValidationError(
                f"{filename}: local link target does not exist: {path_part}"
            )
    return checked


def validate_casebook(casebook_dir: Path) -> dict[str, Any]:
    casebook_dir = casebook_dir.resolve()
    cases_text = _read_markdown(casebook_dir, "cases.md")
    readme_text = _read_markdown(casebook_dir, "README.md")
    guide_text = _read_markdown(casebook_dir, "priority-and-communication.md")

    headings = list(CASE_HEADER.finditer(cases_text))
    ids = [match.group(1) for match in headings]
    duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
    if duplicates:
        raise CasebookValidationError(
            f"duplicate case IDs: {', '.join(duplicates)}"
        )
    missing_ids = sorted(set(EXPECTED_CASE_IDS) - set(ids))
    unexpected_ids = sorted(set(ids) - set(EXPECTED_CASE_IDS))
    if missing_ids or unexpected_ids:
        details = []
        if missing_ids:
            details.append(f"missing IDs: {', '.join(missing_ids)}")
        if unexpected_ids:
            details.append(f"unexpected IDs: {', '.join(unexpected_ids)}")
        raise CasebookValidationError("; ".join(details))

    for index, match in enumerate(headings):
        start = match.end()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(cases_text)
        case_body = cases_text[start:end]
        case_id = match.group(1)
        for label, pattern in REQUIRED_CASE_PATTERNS.items():
            if not pattern.search(case_body):
                raise CasebookValidationError(
                    f"{case_id}: required section is missing: {label}"
                )

        privacy = re.search(
            r"^\*\*Privacy / security boundary\*\*\s*$([\s\S]*?)(?=^\*\*|\Z)",
            case_body,
            re.MULTILINE,
        )
        if privacy is None:
            raise CasebookValidationError(f"{case_id}: privacy boundary text is empty")
        privacy_text = privacy.group(1).lower()
        missing_terms = [term for term in PRIVACY_TERMS if term not in privacy_text]
        if missing_terms:
            raise CasebookValidationError(
                f"{case_id}: privacy boundary must mention {', '.join(missing_terms)}"
            )

        handover = re.search(
            r"^\*\*Internal note / handover\*\*\s*$([\s\S]*?)(?=^\*\*|\Z)",
            case_body,
            re.MULTILINE,
        )
        if handover is None or not re.search(
            r"(?i)\b(?:owner|next owner)\s*:", handover.group(1)
        ):
            raise CasebookValidationError(
                f"{case_id}: handover must name an owner or next owner"
            )
        if not re.search(r"(?i)\bnext update due\s*:", handover.group(1)):
            raise CasebookValidationError(
                f"{case_id}: handover must include a next-update field"
            )

        if case_id not in readme_text:
            raise CasebookValidationError(
                f"README.md: case index is missing {case_id}"
            )

    if not all(term in guide_text for term in PRIORITY_TERMS):
        raise CasebookValidationError(
            "priority-and-communication.md must define P1, P2, P3 and P4"
        )
    if "Handover checklist" not in guide_text:
        raise CasebookValidationError(
            "priority-and-communication.md is missing the handover checklist"
        )
    if "password" not in guide_text.lower() or "one-time" not in guide_text.lower():
        raise CasebookValidationError(
            "priority-and-communication.md must include credential-safety guidance"
        )

    local_links = 0
    for filename, content in (
        ("README.md", readme_text),
        ("cases.md", cases_text),
        ("priority-and-communication.md", guide_text),
    ):
        local_links += _validate_local_links(casebook_dir, filename, content)

    return {
        "status": "passed",
        "cases_checked": len(headings),
        "case_ids": ids,
        "required_sections_per_case": len(REQUIRED_CASE_PATTERNS),
        "local_links_checked": local_links,
        "markdown_files_checked": 3,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--casebook-dir", type=Path, required=True)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args(argv)

    try:
        report = validate_casebook(args.casebook_dir)
    except (OSError, CasebookValidationError) as exc:
        print(f"Casebook validation failed: {exc}", file=sys.stderr)
        return 1

    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.json_output:
        try:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"Cannot write casebook report: {type(exc).__name__}", file=sys.stderr)
            return 1
    print(
        f"CASEBOOK VALIDATION PASSED: {report['cases_checked']} cases · "
        f"{report['local_links_checked']} local links · "
        f"{report['markdown_files_checked']} Markdown files"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
