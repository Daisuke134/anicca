"""Unit tests for Prime Environments Hub packaging of evals/harbor/managerbench."""

from __future__ import annotations

import sys
import tomllib
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import evals.harbor.managerbench as mb_pkg


class TestHubPackage(unittest.TestCase):
    def test_pyproject_toml_valid_and_deterministic(self) -> None:
        pyproject_path = Path(__file__).resolve().parent / "pyproject.toml"
        self.assertTrue(pyproject_path.is_file())
        data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "anicca-managerbench")
        self.assertEqual(data["tool"]["verifiers"]["deterministic_reward"], True)
        self.assertEqual(data["tool"]["verifiers"]["llm_judge"], False)

    def test_hub_manifest_discovers_all_public_tasks(self) -> None:
        manifest = mb_pkg.get_hub_manifest()
        self.assertEqual(manifest["environment_id"], "anicca/managerbench-public-v0")
        self.assertEqual(manifest["deterministic_reward"], True)
        self.assertEqual(manifest["llm_judge"], False)
        self.assertGreaterEqual(manifest["task_count"], 5)
        self.assertTrue(manifest["pyproject_present"])

    def test_load_environment_rejects_unknown_mode(self) -> None:
        with self.assertRaises(ValueError):
            mb_pkg.load_environment(mode="invalid_mode")


if __name__ == "__main__":
    unittest.main()
