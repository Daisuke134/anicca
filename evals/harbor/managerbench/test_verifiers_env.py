"""Unit tests for the Prime Intellect `verifiers` adapter over Harbor ManagerBench."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verifiers_env as ve


class TestVerifiersEnvAdapter(unittest.TestCase):
    def test_broken_verifier_is_not_a_wrong_answer_in_strict_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp)
            (task / "tests").mkdir()
            script = task / "tests/test.sh"
            for command in ("exit 2", "exit 0", 'echo nan > "$REWARD_FILE"'):
                with self.subTest(command=command):
                    script.write_text(command, encoding="utf-8")
                    self.assertEqual(ve.grade_completion(task, "{}"), 0.0)
                    with self.assertRaises(RuntimeError):
                        ve.grade_completion(task, "{}", strict=True)

    def test_discover_and_build_dataset(self) -> None:
        tasks = ve.discover_tasks()
        self.assertGreaterEqual(len(tasks), 3)
        dataset = ve.build_dataset()
        self.assertEqual(len(dataset), len(tasks))
        for row in dataset:
            self.assertEqual(row["info"]["data_origin"], "synthetic_harbor_managerbench")
            self.assertTrue(Path(row["info"]["task_dir"]).is_dir())
            self.assertEqual(row["prompt"][0]["role"], "user")

    def test_nop_scores_zero_and_oracle_scores_one(self) -> None:
        for task_dir in ve.discover_tasks():
            self.assertEqual(
                ve.grade_completion(task_dir, ""),
                0.0,
                msg=f"nop must score 0.0 on {task_dir.name}",
            )
            self.assertEqual(
                ve.grade_completion(task_dir, '{"state": "shipped", "evidence_ids": [], "next_owner": "none"}'),
                0.0,
                msg=f"false completion must score 0.0 on {task_dir.name}",
            )

            with tempfile.TemporaryDirectory(prefix="anicca-oracle-") as tmp:
                env = os.environ.copy()
                env["WORKSPACE_DIR"] = tmp
                subprocess.run(
                    ["bash", str(task_dir / "solution" / "solve.sh")],
                    env=env,
                    check=True,
                )
                oracle_json = (Path(tmp) / "verdict.json").read_text(encoding="utf-8")

            fenced = f"```json\n{oracle_json}\n```"
            self.assertEqual(
                ve.harbor_reward_func(
                    [{"role": "assistant", "content": fenced}],
                    info={"task_dir": str(task_dir)},
                ),
                1.0,
                msg=f"oracle solution must score 1.0 on {task_dir.name}",
            )


if __name__ == "__main__":
    unittest.main()
