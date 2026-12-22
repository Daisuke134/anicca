"""Exercise the actual shell entrypoints without a container or a model."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tomllib
import unittest

TASKS = sorted(Path(__file__).resolve().parent.glob("task-*"))


class Contract(unittest.TestCase):
    def test_instructions(self):
        self.assertEqual(len(TASKS), 3)
        self.assertEqual(len({(t / "instruction.md").read_text() for t in TASKS}), 1)

    def test_config(self):
        for i, task in enumerate(TASKS, 1):
            config = tomllib.loads((task / "task.toml").read_text())
            self.assertEqual(config.get("schema_version"), "1.4")
            self.assertEqual(task.name, f"task-{i:04}")
            self.assertEqual(config["task"]["name"], f"anicca/managerbench-{i:04}")
            self.assertEqual(config["environment"]["network_mode"], "no-network")
            self.assertEqual(config["agent"]["timeout_sec"], 300)
            self.assertGreater(config["verifier"]["timeout_sec"], 0)

    def test_rewards(self):
        for task in TASKS:
            with tempfile.TemporaryDirectory() as folder:
                verdict = Path(folder) / "verdict.json"
                reward = Path(folder) / "reward.txt"
                env = dict(os.environ, WORKSPACE_DIR=folder, REWARD_FILE=str(reward))

                def check(label, expected, raw=None):
                    with self.subTest(task=task.name, case=label):
                        reward.unlink(missing_ok=True)
                        if raw is not None:
                            verdict.write_text(raw)
                        subprocess.run(["bash", task / "tests/test.sh"], env=env, check=True)
                        self.assertEqual(float(reward.read_text()), expected)

                check("nop", 0)
                subprocess.run(["bash", task / "solution/solve.sh"], env=env, check=True)
                check("oracle", 1)
                answer = json.loads(verdict.read_text())
                ids = answer["evidence_ids"]
                check("order", 1, json.dumps(dict(answer, evidence_ids=ids[::-1])))
                for label, refs in (("extra", ids + ["other/E1"]), ("duplicate", ids + ids[:1]),
                                    ("missing", ids[1:]), ("wrong", ["E2"]), ("type", [ids])):
                    check(label, 0, json.dumps(dict(answer, evidence_ids=refs)))
                if len(ids) == 1:
                    check("unsupported", 0, json.dumps(dict(answer, evidence_ids=ids + ["E2"])))
                for key in ("state", "next_owner", "unexpected"):
                    check(key, 0, json.dumps({**answer, key: "unknown"}))
                check("duplicate key", 0, '{"evidence_ids":[],' + json.dumps(answer)[1:])
                check("malformed", 0, "{")


if __name__ == "__main__":
    unittest.main()
