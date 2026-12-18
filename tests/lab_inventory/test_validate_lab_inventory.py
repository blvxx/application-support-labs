from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_lab_inventory import validate_inventory  # noqa: E402


class LabInventoryTests(unittest.TestCase):
    def test_repository_inventory_is_consistent(self) -> None:
        errors = validate_inventory(ROOT, ROOT / "lab-inventory.json")
        self.assertEqual(errors, [])

    def test_schema_version_must_be_an_integer_not_bool_or_float(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inventory = root / "lab-inventory.json"
            for schema_version in (True, 1.0):
                with self.subTest(schema_version=schema_version):
                    inventory.write_text(
                        json.dumps({"schema_version": schema_version, "labs": []}),
                        encoding="utf-8",
                    )
                    errors = validate_inventory(root, inventory)
                    self.assertEqual(
                        errors,
                        ["inventory must be an object with schema_version = 1"],
                    )

    def test_unhashable_kind_and_validation_values_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "sample-lab").mkdir()
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "sample",
                        "directory": "sample-lab",
                        "kind": ["python"],
                        "environment": "isolated",
                        "dependencies": [],
                        "validation": {"mode": "manual"},
                        "test_commands": ["manual review"],
                        "workflows": [],
                        "evidence": [],
                    }
                ],
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")

            errors = validate_inventory(root, inventory)

        self.assertTrue(any("kind is not a supported lab kind" in error for error in errors))
        self.assertTrue(any("validation must be automated or manual" in error for error in errors))

    def test_symlink_loop_is_reported_instead_of_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            loop = root / "sample-lab"
            loop.symlink_to(loop, target_is_directory=True)
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "sample",
                        "directory": "sample-lab",
                        "kind": "documentation",
                        "environment": "manual review",
                        "dependencies": [],
                        "validation": "manual",
                        "test_commands": ["manual review"],
                        "workflows": [],
                        "evidence": [],
                    }
                ],
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")

            errors = validate_inventory(root, inventory)

        self.assertTrue(errors)
        self.assertTrue(any("sample-lab" in error for error in errors))

    def test_duplicate_ids_missing_evidence_and_unmapped_workflow_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "sample-lab").mkdir()
            (root / ".github" / "workflows").mkdir(parents=True)
            workflow = root / ".github" / "workflows" / "sample.yml"
            workflow.write_text("paths:\n  - sample-lab/**\n", encoding="utf-8")
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "sample",
                        "directory": "sample-lab",
                        "kind": "python",
                        "environment": "isolated",
                        "dependencies": [],
                        "validation": "automated",
                        "test_commands": ["python -m unittest"],
                        "workflows": [".github/workflows/sample.yml"],
                        "evidence": ["sample-lab/missing_test.py"]
                    },
                    {
                        "id": "sample",
                        "directory": "sample-lab",
                        "kind": "python",
                        "environment": "isolated",
                        "dependencies": [],
                        "validation": "automated",
                        "test_commands": ["python -m unittest"],
                        "workflows": [".github/workflows/sample.yml"],
                        "evidence": []
                    }
                ]
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")
            errors = validate_inventory(root, inventory)

        self.assertTrue(any("duplicate lab id" in error for error in errors))
        self.assertTrue(any("duplicate lab directory" in error for error in errors))
        self.assertTrue(any("missing evidence file: sample-lab/missing_test.py" in error for error in errors))

    def test_symlink_cannot_escape_repository_for_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary, tempfile.TemporaryDirectory() as outside:
            root = Path(temporary)
            (root / "sample-lab").mkdir()
            outside_evidence = Path(outside) / "external-test.py"
            outside_evidence.write_text("# external evidence\n", encoding="utf-8")
            (root / "evidence-link.py").symlink_to(outside_evidence)

            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "sample",
                        "directory": "sample-lab",
                        "kind": "documentation",
                        "environment": "manual review",
                        "dependencies": [],
                        "validation": "manual",
                        "test_commands": ["manual review"],
                        "workflows": [],
                        "evidence": ["evidence-link.py"]
                    }
                ]
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")
            errors = validate_inventory(root, inventory)

        self.assertTrue(any("resolves outside the repository" in error for error in errors))

    def test_automated_labs_need_workflow_and_manual_labs_cannot_claim_one(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "automated").mkdir()
            (root / "manual").mkdir()
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "automated",
                        "directory": "automated",
                        "kind": "python",
                        "environment": "isolated",
                        "dependencies": [],
                        "validation": "automated",
                        "test_commands": ["python -m unittest"],
                        "workflows": [],
                        "evidence": []
                    },
                    {
                        "id": "manual",
                        "directory": "manual",
                        "kind": "documentation",
                        "environment": "manual review",
                        "dependencies": [],
                        "validation": "manual",
                        "test_commands": ["manual review"],
                        "workflows": [".github/workflows/ghost.yml"],
                        "evidence": []
                    }
                ]
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")
            errors = validate_inventory(root, inventory)

        self.assertTrue(any("automated validation requires" in error for error in errors))
        self.assertTrue(any("missing workflow" in error for error in errors))
        self.assertTrue(any("manual-only lab" in error for error in errors))


    def test_dependency_and_evidence_paths_cannot_reference_another_lab(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "lab-one").mkdir()
            (root / "lab-two").mkdir()
            foreign_file = root / "lab-two" / "shared.txt"
            foreign_file.write_text("not local to lab-one", encoding="utf-8")
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "lab-one",
                        "directory": "lab-one",
                        "kind": "documentation",
                        "environment": "manual review",
                        "dependencies": ["lab-two/shared.txt"],
                        "validation": "manual",
                        "test_commands": ["manual review"],
                        "workflows": [],
                        "evidence": ["lab-two/shared.txt"],
                    }
                ],
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")
            errors = validate_inventory(root, inventory)

        self.assertTrue(any("dependencies must stay inside child directory lab-one" in error for error in errors))
        self.assertTrue(any("evidence must stay inside child directory lab-one" in error for error in errors))

    def test_symlink_cannot_cross_from_one_lab_into_another(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = root / "lab-one"
            second = root / "lab-two"
            first.mkdir()
            second.mkdir()
            foreign_file = second / "evidence.txt"
            foreign_file.write_text("synthetic evidence", encoding="utf-8")
            (first / "evidence-link.txt").symlink_to(foreign_file)
            payload = {
                "schema_version": 1,
                "labs": [
                    {
                        "id": "lab-one",
                        "directory": "lab-one",
                        "kind": "documentation",
                        "environment": "manual review",
                        "dependencies": [],
                        "validation": "manual",
                        "test_commands": ["manual review"],
                        "workflows": [],
                        "evidence": ["lab-one/evidence-link.txt"],
                    }
                ],
            }
            inventory = root / "lab-inventory.json"
            inventory.write_text(json.dumps(payload), encoding="utf-8")
            errors = validate_inventory(root, inventory)

        self.assertTrue(any("evidence resolves outside child directory lab-one" in error for error in errors))

    def test_human_readable_inventory_matches_machine_manifest(self) -> None:
        document_path = ROOT / "docs" / "LAB-INVENTORY.md"
        self.assertTrue(document_path.is_file())
        document = document_path.read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "lab-inventory.json").read_text(encoding="utf-8"))

        for lab in manifest["labs"]:
            self.assertIn(lab["id"], document)
            self.assertIn(lab["directory"], document)
            for workflow in lab["workflows"]:
                self.assertIn(workflow, document)


if __name__ == "__main__":
    unittest.main()
