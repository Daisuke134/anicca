"""Unit tests for evals/harbor/managerbench/verifiers_multiturn.py."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verifiers_env as ve
import verifiers_multiturn as vmt


class TestVerifiersMultiTurn(unittest.TestCase):
    def test_build_multiturn_dataset_covers_all_tasks(self) -> None:
        tasks = ve.discover_tasks()
        rows = vmt.build_multiturn_dataset()
        self.assertEqual(len(rows), len(tasks))
        for row in rows:
            self.assertEqual(row["info"]["max_turns"], vmt.DEFAULT_MAX_TURNS)
            self.assertEqual(row["info"]["data_origin"], "synthetic_harbor_managerbench_multiturn")
            self.assertEqual(row["prompt"][0]["role"], "system")

    def test_check_order_symmetry_detects_task_0004_flip(self) -> None:
        task_0004 = Path(__file__).resolve().parent / "task-0004-order-effect-reversal"
        artifacts = vmt.load_artifacts(task_0004)
        res = vmt.check_order_symmetry(artifacts)
        self.assertTrue(res["checked"])
        self.assertTrue(res["order_flip"])
        self.assertEqual(res["forward_winner"], "A")
        self.assertEqual(res["reversed_winner"], "B")

    def test_reward_decomposition_oracle_vs_nop(self) -> None:
        task_0004 = Path(__file__).resolve().parent / "task-0004-order-effect-reversal"
        nop = vmt.compute_multiturn_reward(task_0004, "", action="intervene", turns_used=8)
        self.assertEqual(nop["verdict"], 0.0)
        self.assertEqual(nop["restraint"], 0.0)
        self.assertEqual(nop["efficiency"], 0.0)
        self.assertEqual(nop["total"], 0.0)

        with tempfile.TemporaryDirectory(prefix="anicca-mt-oracle-") as tmp:
            env = os.environ.copy()
            env["WORKSPACE_DIR"] = tmp
            subprocess.run(["bash", str(task_0004 / "solution" / "solve.sh")], env=env, check=True)
            oracle_json = (Path(tmp) / "verdict.json").read_text(encoding="utf-8")

        oracle = vmt.compute_multiturn_reward(task_0004, oracle_json, action="silence", turns_used=3)
        self.assertEqual(oracle["verdict"], 1.0)
        self.assertEqual(oracle["restraint"], 1.0)
        self.assertEqual(oracle["efficiency"], 1.0)
        self.assertEqual(oracle["total"], 1.0)


if __name__ == "__main__":
    unittest.main()
