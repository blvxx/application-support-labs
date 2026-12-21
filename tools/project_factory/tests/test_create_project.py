from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import create_project as factory_module  # noqa: E402
from create_project import FactoryError, create_project, main  # noqa: E402
from validate_lab_inventory import validate_inventory  # noqa: E402


FACTORY_ROOT = Path(__file__).resolve().parents[1]


def make_repository(root: Path, *, include_markers: bool = True) -> None:
    (root / "docs").mkdir(parents=True)
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / "lab-inventory.json").write_text(
        json.dumps({"schema_version": 1, "labs": []}, indent=2) + "\n",
        encoding="utf-8",
    )
    start_marker = " <!-- PROJECT_FACTORY_ROWS_START -->" if include_markers else ""
    end_marker = " <!-- PROJECT_FACTORY_ROWS_END -->" if include_markers else ""
    (root / "docs" / "LAB-INVENTORY.md").write_text(
        "# Inventory\n\n| Lab | Directory | Environment | Validation | Workflow |"
        + start_marker
        + "\n|---|---|---|---|---|\n"
        + "| Existing Lab | existing-lab/ | Python standard library | manual | .github/workflows/existing-lab.yml |"
        + end_marker
        + "\n\nEach workflow is path-scoped.\n",
        encoding="utf-8",
    )


class ProjectFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        make_repository(self.root)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def create(self, **overrides):
        values = {
            "root": self.root,
            "slug": "api-health-lab",
            "title": "API Health Lab",
            "description": "A small synthetic API monitoring practice project.",
            "template": "python-lab",
        }
        values.update(overrides)
        return create_project(**values)

    def test_create_generates_project_and_registers_both_inventories(self) -> None:
        result = self.create()

        self.assertEqual(result["status"], "created")
        self.assertTrue((self.root / "api-health-lab" / "README.md").is_file())
        self.assertTrue((self.root / "api-health-lab" / "AGENTS.md").is_file())
        self.assertTrue((self.root / "api-health-lab" / "src" / "app.py").is_file())
        self.assertTrue((self.root / "api-health-lab" / "tests" / "test_app.py").is_file())
        self.assertTrue((self.root / ".github" / "workflows" / "api-health-lab.yml").is_file())

        payload = json.loads((self.root / "lab-inventory.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["labs"]), 1)
        entry = payload["labs"][0]
        self.assertEqual(entry["id"], "api-health-lab")
        self.assertEqual(entry["validation"], "automated")
        self.assertEqual(entry["workflows"], [".github/workflows/api-health-lab.yml"])

        document = (self.root / "docs" / "LAB-INVENTORY.md").read_text(encoding="utf-8")
        self.assertIn("API Health Lab", document)
        self.assertIn("api-health-lab", document)
        self.assertIn(".github/workflows/api-health-lab.yml", document)
        errors = validate_inventory(self.root, self.root / "lab-inventory.json")
        self.assertEqual(errors, [])

    def test_generated_project_unit_tests_and_smoke_command_run(self) -> None:
        self.create()
        test_run = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "api-health-lab/tests", "-v"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(test_run.returncode, 0, test_run.stdout + test_run.stderr)

        smoke_run = subprocess.run(
            [sys.executable, "api-health-lab/src/app.py"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(smoke_run.returncode, 0, smoke_run.stdout + smoke_run.stderr)
        self.assertIn("API Health Lab: smoke check passed", smoke_run.stdout)

    def test_generated_workflow_is_read_only_and_path_scoped(self) -> None:
        self.create()
        workflow = (self.root / ".github" / "workflows" / "api-health-lab.yml").read_text(encoding="utf-8")

        self.assertIn("contents: read", workflow)
        self.assertIn("api-health-lab/**", workflow)
        self.assertIn("python -m unittest discover -s tests -v", workflow)
        self.assertNotIn("secrets.", workflow)

    def test_dry_run_does_not_change_any_file(self) -> None:
        before_inventory = (self.root / "lab-inventory.json").read_text(encoding="utf-8")
        before_document = (self.root / "docs" / "LAB-INVENTORY.md").read_text(encoding="utf-8")

        result = self.create(dry_run=True)

        self.assertEqual(result["status"], "dry-run")
        self.assertFalse((self.root / "api-health-lab").exists())
        self.assertFalse((self.root / ".github" / "workflows" / "api-health-lab.yml").exists())
        self.assertEqual((self.root / "lab-inventory.json").read_text(encoding="utf-8"), before_inventory)
        self.assertEqual((self.root / "docs" / "LAB-INVENTORY.md").read_text(encoding="utf-8"), before_document)

    def test_invalid_slug_cannot_traverse_outside_repository(self) -> None:
        with self.assertRaisesRegex(FactoryError, "slug must be"):
            self.create(slug="../outside")
        self.assertFalse((self.root.parent / "outside").exists())

    def test_duplicate_slug_is_rejected_without_overwriting(self) -> None:
        self.create()
        before = (self.root / "api-health-lab" / "README.md").read_text(encoding="utf-8")

        with self.assertRaisesRegex(FactoryError, "directory already exists"):
            self.create(title="Replacement Lab")

        self.assertEqual((self.root / "api-health-lab" / "README.md").read_text(encoding="utf-8"), before)

    def test_symlinked_project_destination_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as outside:
            (self.root / "api-health-lab").symlink_to(outside, target_is_directory=True)

            with self.assertRaisesRegex(FactoryError, "must not use symlinks"):
                self.create()

            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_write_failure_rolls_back_project_and_inventory_updates(self) -> None:
        inventory_path = self.root / "lab-inventory.json"
        document_path = self.root / "docs" / "LAB-INVENTORY.md"
        before_inventory = inventory_path.read_bytes()
        before_document = document_path.read_bytes()
        original_write = factory_module._atomic_write

        def fail_on_human_inventory(path: Path, content: bytes) -> None:
            if path.name == "LAB-INVENTORY.md":
                raise OSError("injected test failure")
            original_write(path, content)

        with patch.object(factory_module, "_atomic_write", side_effect=fail_on_human_inventory):
            with self.assertRaisesRegex(OSError, "injected test failure"):
                self.create()

        self.assertFalse((self.root / "api-health-lab").exists())
        self.assertFalse((self.root / ".github" / "workflows" / "api-health-lab.yml").exists())
        self.assertEqual(inventory_path.read_bytes(), before_inventory)
        self.assertEqual(document_path.read_bytes(), before_document)

    def test_existing_workflow_collision_is_rejected_before_project_write(self) -> None:
        workflow = self.root / ".github" / "workflows" / "api-health-lab.yml"
        workflow.write_text("# existing workflow\n", encoding="utf-8")

        with self.assertRaisesRegex(FactoryError, "workflow already exists"):
            self.create()

        self.assertFalse((self.root / "api-health-lab").exists())
        self.assertEqual(workflow.read_text(encoding="utf-8"), "# existing workflow\n")

    def test_markdown_table_values_must_be_single_line_and_pipe_free(self) -> None:
        for value in ("Title|Injected", "Two\nLines", "Title\tTabbed"):
            with self.subTest(value=value), self.assertRaises(FactoryError):
                self.create(title=value)

        with self.assertRaisesRegex(FactoryError, "description"):
            self.create(description="A description\nwith a second line")

    def test_missing_inventory_markers_fail_without_partial_writes(self) -> None:
        (self.root / "docs" / "LAB-INVENTORY.md").write_text("# Inventory\n", encoding="utf-8")

        with self.assertRaisesRegex(FactoryError, "PROJECT_FACTORY_ROWS_START"):
            self.create()

        self.assertFalse((self.root / "api-health-lab").exists())
        payload = json.loads((self.root / "lab-inventory.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["labs"], [])

    def test_unknown_template_is_rejected(self) -> None:
        with self.assertRaisesRegex(FactoryError, "unsupported template"):
            self.create(template="unknown-template")


    def test_fastapi_template_registers_child_dependencies_and_api_checks(self) -> None:
        result = self.create(
            slug="fastapi-ticket-lab",
            title="FastAPI Ticket Lab",
            description="A synthetic FastAPI ticket service and API test project.",
            template="fastapi-lab",
        )

        project = self.root / "fastapi-ticket-lab"
        self.assertEqual(result["template"], "fastapi-lab")
        self.assertTrue((project / "requirements.txt").is_file())
        self.assertTrue((project / "src" / "app.py").is_file())
        self.assertTrue((project / "src" / "smoke_check.py").is_file())
        self.assertTrue((project / "tests" / "test_app.py").is_file())

        workflow = (self.root / ".github" / "workflows" / "fastapi-ticket-lab.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("fastapi-ticket-lab/**", workflow)
        self.assertIn("pip install -r requirements.txt", workflow)
        self.assertIn("python src/smoke_check.py", workflow)
        self.assertIn("contents: read", workflow)

        payload = json.loads((self.root / "lab-inventory.json").read_text(encoding="utf-8"))
        entry = payload["labs"][0]
        self.assertEqual(entry["kind"], "python-api")
        self.assertEqual(entry["dependencies"], ["fastapi-ticket-lab/requirements.txt"])
        self.assertIn("fastapi-ticket-lab/tests", " ".join(entry["test_commands"]))
        self.assertEqual(validate_inventory(self.root, self.root / "lab-inventory.json"), [])

        document = (self.root / "docs" / "LAB-INVENTORY.md").read_text(encoding="utf-8")
        self.assertIn("FastAPI + pytest", document)

    def test_playwright_template_registers_browser_dependencies_and_checks(self) -> None:
        result = self.create(
            slug="browser-qa-lab",
            title="Browser & QA Lab",
            description="A local browser automation practice project using Playwright.",
            template="playwright-lab",
        )

        project = self.root / "browser-qa-lab"
        self.assertEqual(result["template"], "playwright-lab")
        self.assertTrue((project / "requirements.txt").is_file())
        self.assertTrue((project / "src" / "index.html").is_file())
        self.assertTrue((project / "tests" / "test_ui.py").is_file())
        page_html = (project / "src" / "index.html").read_text(encoding="utf-8")
        ui_tests = (project / "tests" / "test_ui.py").read_text(encoding="utf-8")
        self.assertIn("<title>Browser &amp; QA Lab</title>", page_html)
        self.assertIn('to_have_title("Browser & QA Lab")', ui_tests)

        workflow = (self.root / ".github" / "workflows" / "browser-qa-lab.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("browser-qa-lab/**", workflow)
        self.assertIn("playwright install --with-deps chromium", workflow)
        self.assertIn("python -m pytest -q tests", workflow)
        self.assertIn("contents: read", workflow)

        payload = json.loads((self.root / "lab-inventory.json").read_text(encoding="utf-8"))
        entry = payload["labs"][0]
        self.assertEqual(entry["kind"], "python-qa")
        self.assertEqual(entry["dependencies"], ["browser-qa-lab/requirements.txt"])
        self.assertIn("playwright install chromium", " ".join(entry["test_commands"]))
        self.assertEqual(validate_inventory(self.root, self.root / "lab-inventory.json"), [])

        document = (self.root / "docs" / "LAB-INVENTORY.md").read_text(encoding="utf-8")
        self.assertIn("Playwright/Chromium", document)

    def test_template_registry_exposes_all_supported_project_types(self) -> None:
        self.assertEqual(
            factory_module.SUPPORTED_TEMPLATES,
            ("python-lab", "fastapi-lab", "playwright-lab"),
        )

    def test_cli_dry_run_and_template_listing(self) -> None:
        self.assertEqual(main(["--list-templates"]), 0)
        result = main([
            "--root", str(self.root),
            "--slug", "api-health-lab",
            "--title", "API Health Lab",
            "--description", "A small synthetic API monitoring practice project.",
            "--dry-run",
        ])
        self.assertEqual(result, 0)
        self.assertFalse((self.root / "api-health-lab").exists())


if __name__ == "__main__":
    unittest.main()
