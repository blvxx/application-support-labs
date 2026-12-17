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


if __name__ == "__main__":
    unittest.main()
