"""Exercise the actual pre-configuration check without launching a simulator."""
import os
from pathlib import Path
import subprocess
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = (ROOT / ".github/workflows/ios-gate07-hosted.yml").read_text()


class Revision(unittest.TestCase):
    def test_source_matches_dispatch_before_config(self):
        before = WORKFLOW.split("- name: Materialize existing E2E configuration")[0]
        self.assertIn("github.repository == 'Daisuke134/anicca' && github.ref == 'refs/heads/main'", before)
        self.assertIn("ref: ${{ github.sha }}", before)
        self.assertNotIn("inputs.", WORKFLOW)
        self.assertEqual(before.count('shasum -a 256 "$'), 3)
        script = textwrap.dedent(before.split("run: |", 1)[1].split("      - name:", 1)[0])
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        for sha in (head, "0" * 40):
            result = subprocess.run(["bash", "-c", script], cwd=ROOT, text=True,
                                    capture_output=True, env=dict(os.environ, GITHUB_SHA=sha))
            self.assertEqual(result.returncode == 0, sha == head)
            self.assertEqual(result.stdout.strip(), f"APP_SHA={head}" if sha == head else "")


if __name__ == "__main__":
    unittest.main()
