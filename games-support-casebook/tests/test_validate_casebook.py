import tempfile
import unittest
from pathlib import Path

from scripts.validate_casebook import CasebookValidationError, validate_casebook


def write_casebook(root: Path) -> None:
    (root / "cases.md").write_text(
        "# Cases\n\n" + "\n".join(
            f"""## GS-{number:03d} — Example case {number}

**Player message**

> A fictional player reports an issue.

**Simulated priority:** P2.

**First response (EN)**

> Thanks for reporting this. I will check the available evidence.

**Safe triage**

- Check the approved support records.

**Escalation**

Route the verified facts to the correct team.

**Internal note / handover**

Summary: synthetic case. Owner: Support. Next update due: [time].

**Privacy / security boundary**

Do not request passwords, one-time codes, recovery phrases or full payment-card details.
"""
            for number in range(1, 7)
        ),
        encoding="utf-8",
    )
    (root / "README.md").write_text(
        "# Casebook\n\n" + "\n".join(
            f"- [GS-{number:03d}](cases.md#gs-{number:03d})"
            for number in range(1, 7)
        ) + "\n",
        encoding="utf-8",
    )
    (root / "priority-and-communication.md").write_text(
        "# Priorities\n\nP1 P2 P3 P4\n\n## Handover checklist\n\n"
        "Never request a password or one-time code.\n",
        encoding="utf-8",
    )


class CasebookValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.casebook_dir = Path(self.temp_dir.name)
        write_casebook(self.casebook_dir)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_casebook_passes_all_checks(self):
        report = validate_casebook(self.casebook_dir)

        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["cases_checked"], 6)
        self.assertEqual(report["required_sections_per_case"], 7)
        self.assertEqual(report["local_links_checked"], 6)
        self.assertEqual(report["markdown_files_checked"], 3)

    def test_missing_handover_section_fails(self):
        path = self.casebook_dir / "cases.md"
        content = path.read_text(encoding="utf-8")
        content = content.replace("**Internal note / handover**", "**Internal note**", 1)
        path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "internal note / handover"):
            validate_casebook(self.casebook_dir)

    def test_missing_privacy_term_fails(self):
        path = self.casebook_dir / "cases.md"
        content = path.read_text(encoding="utf-8").replace("one-time codes", "temporary tokens")
        path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "one-time"):
            validate_casebook(self.casebook_dir)

    def test_duplicate_case_id_fails(self):
        path = self.casebook_dir / "cases.md"
        content = path.read_text(encoding="utf-8").replace(
            "## GS-006 — Example case 6",
            "## GS-005 — Duplicate case 6",
        )
        path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "duplicate case IDs"):
            validate_casebook(self.casebook_dir)

    def test_missing_case_from_readme_index_fails(self):
        path = self.casebook_dir / "README.md"
        content = path.read_text(encoding="utf-8").replace("- [GS-004]", "- [CASE-004]")
        path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "README.md"):
            validate_casebook(self.casebook_dir)

    def test_broken_local_link_fails(self):
        path = self.casebook_dir / "README.md"
        links = []
        for number in range(1, 7):
            target = "missing.md" if number == 1 else f"cases.md#gs-{number:03d}"
            links.append(f"- [GS-{number:03d}]({target})")
        path.write_text("# Casebook\n\n" + "\n".join(links) + "\n", encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "local link target"):
            validate_casebook(self.casebook_dir)

    def test_priority_guide_must_keep_all_priorities_and_handover_checklist(self):
        path = self.casebook_dir / "priority-and-communication.md"
        path.write_text("# Priorities\n\nP1 P2 P3\n", encoding="utf-8")

        with self.assertRaisesRegex(CasebookValidationError, "P1, P2, P3 and P4"):
            validate_casebook(self.casebook_dir)


if __name__ == "__main__":
    unittest.main()
