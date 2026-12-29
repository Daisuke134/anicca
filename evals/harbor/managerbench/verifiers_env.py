"""Prime Intellect `verifiers`-compatible adapter for Anicca ManagerBench (Harbor v0.1).

Wraps the Harbor task directories (`task-NNNN-*/`) into the `Dataset + Harness + Rubric`
contract expected by `PrimeIntellect-ai/verifiers` and `Prime Environments Hub`, delegating
scoring directly to each task's deterministic `tests/test.sh` so Harbor and Prime RL share
a single source of truth (`oracle = 1.0`, `nop = 0.0`).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_TASK_ROOT = Path(__file__).resolve().parent
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def discover_tasks(task_root: Path | str = DEFAULT_TASK_ROOT) -> list[Path]:
    """Return sorted Harbor task directories under `task_root`."""
    root = Path(task_root)
    return sorted(
        p for p in root.iterdir()
        if p.is_dir() and p.name.startswith("task-") and (p / "tests" / "test.sh").is_file()
    )


def build_dataset(task_root: Path | str = DEFAULT_TASK_ROOT) -> list[dict[str, Any]]:
    """Build a deterministic prompt dataset from Harbor task directories (synthetic, zero PII)."""
    rows: list[dict[str, Any]] = []
    for task_dir in discover_tasks(task_root):
        instruction = (task_dir / "instruction.md").read_text(encoding="utf-8").strip()
        artifacts = (task_dir / "environment" / "artifacts.json").read_text(encoding="utf-8").strip()
        prompt_text = (
            f"{instruction}\n\n"
            "Return ONLY the JSON object for `/workspace/verdict.json`.\n\n"
            f"```json\n{artifacts}\n```"
        )
        rows.append(
            {
                "prompt": [{"role": "user", "content": prompt_text}],
                "answer": task_dir.name,
                "info": {
                    "task_id": task_dir.name,
                    "task_dir": str(task_dir),
                    "data_origin": "synthetic_harbor_managerbench",
                },
            }
        )
    return rows


def extract_json_object(completion: Any) -> str | None:
    """Extract a JSON object string from raw text, fenced markdown, or chat message list."""
    if isinstance(completion, list) and completion:
        last = completion[-1]
        text = last.get("content", "") if isinstance(last, dict) else str(last)
    else:
        text = "" if completion is None else str(completion)

    text = text.strip()
    if not text:
        return None

    m = _JSON_FENCE_RE.search(text)
    candidate = m.group(1).strip() if m else text
    if not candidate.startswith("{"):
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        candidate = candidate[start : end + 1]

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    return json.dumps(parsed) if isinstance(parsed, dict) else None


def grade_completion(
    task_dir: Path | str, completion: Any, timeout_sec: int = 30, *, strict: bool = False
) -> float:
    """Run the Harbor task's deterministic `tests/test.sh` against `completion`."""
    tdir = Path(task_dir)
    test_script = tdir / "tests" / "test.sh"
    if not test_script.is_file():
        if strict:
            raise RuntimeError("Missing Harbor test script")
        return 0.0

    verdict_json = extract_json_object(completion)
    with tempfile.TemporaryDirectory(prefix="anicca-vf-") as tmp:
        tmp_path = Path(tmp)
        reward_file = tmp_path / "reward.txt"
        if verdict_json is not None:
            (tmp_path / "verdict.json").write_text(verdict_json, encoding="utf-8")

        env = os.environ.copy()
        env["WORKSPACE_DIR"] = str(tmp_path)
        env["REWARD_FILE"] = str(reward_file)
        proc = subprocess.run(
            ["bash", str(test_script)],
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        if proc.returncode != 0 or not reward_file.is_file():
            if strict:
                raise RuntimeError("Harbor verifier failed to write a reward")
            return 0.0
        reward = reward_file.read_text(encoding="utf-8").strip()
        if strict and reward not in {"0", "1"}:
            raise RuntimeError("Expected a binary Harbor reward")
        try:
            return 1.0 if float(reward) >= 1.0 else 0.0
        except ValueError:
            return 0.0


def harbor_reward_func(completion: Any, info: dict[str, Any] | None = None, **_: Any) -> float:
    """Rubric reward function compatible with `PrimeIntellect-ai/verifiers`."""
    if not info or "task_dir" not in info:
        return 0.0
    return grade_completion(info["task_dir"], completion)


def load_environment(
    task_root: str | Path = DEFAULT_TASK_ROOT,
    **_: Any,
) -> Any:
    """Entrypoint for Prime Intellect `verifiers` / Environments Hub (`prime env push`)."""
    try:
        import verifiers as vf  # type: ignore[import-not-found]
        from datasets import Dataset  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Install `verifiers` and `datasets` (e.g. `uv pip install verifiers datasets`) "
            "to run `load_environment()` on Prime Intellect Lab."
        ) from exc

    rows = build_dataset(task_root)
    dataset = Dataset.from_list(rows)
    rubric = vf.Rubric(funcs=[harbor_reward_func], weights=[1.0])
    return vf.SingleTurnEnv(dataset=dataset, rubric=rubric)
