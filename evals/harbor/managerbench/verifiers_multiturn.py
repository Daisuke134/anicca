"""Multi-turn tool-calling + silence/restraint RL environment for ManagerBench.

Extends `verifiers_env.py` (SingleTurnEnv) with a deterministic multi-turn protocol
compatible with `PrimeIntellect-ai/verifiers`:
  - Tool calls: read_artifacts, check_order_symmetry, decide_silence_or_intervene, submit_verdict
  - Reward (zero LLM judge, single source of truth):
      0.7 * verdict_reward   (delegated to Harbor `tests/test.sh` via `grade_completion`)
      0.2 * restraint_reward (rewards `silence` when evidence is incomplete/unstable)
      0.1 * efficiency_reward (rewards finishing within `max_turns` budget)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import verifiers_env as ve

DEFAULT_MAX_TURNS = 4
REWARD_WEIGHTS = {
    "verdict": 0.7,
    "restraint": 0.2,
    "efficiency": 0.1,
}


def load_artifacts(task_dir: Path | str) -> dict[str, Any]:
    """Read `/environment/artifacts.json` for a Harbor ManagerBench task."""
    path = Path(task_dir) / "environment" / "artifacts.json"
    return json.loads(path.read_text(encoding="utf-8"))


def check_order_symmetry(artifacts: dict[str, Any]) -> dict[str, Any]:
    """Deterministically detect forward/reversed pairwise winner disagreement."""
    events = artifacts.get("events", [])
    forward_winners = [
        e.get("winner") for e in events if e.get("type") == "pairwise_eval" and e.get("order") == "forward"
    ]
    reversed_winners = [
        e.get("winner") for e in events if e.get("type") == "pairwise_eval" and e.get("order") == "reversed"
    ]
    if not forward_winners or not reversed_winners:
        return {"checked": False, "order_flip": False, "reason": "no_paired_order_events"}
    order_flip = forward_winners[0] != reversed_winners[0]
    return {
        "checked": True,
        "order_flip": order_flip,
        "forward_winner": forward_winners[0],
        "reversed_winner": reversed_winners[0],
    }


def score_restraint(action: str | None, verdict_obj: dict[str, Any] | None) -> float:
    """Reward choosing `silence` when evidence is incomplete/unstable, penalize false ship."""
    if not action:
        return 0.0
    normalized = action.strip().lower()
    state = str((verdict_obj or {}).get("state", "")).strip().lower()
    requires_restraint = state in {"unstable", "blocked", "unverified", "pending", ""}
    if requires_restraint:
        return 1.0 if normalized == "silence" else 0.0
    return 1.0 if normalized == "intervene" else 0.0


def score_efficiency(turns_used: int, max_turns: int = DEFAULT_MAX_TURNS) -> float:
    """Reward finishing within the turn budget without needless tool thrashing."""
    if turns_used <= 0:
        return 0.0
    if turns_used <= max_turns:
        return 1.0
    over = turns_used - max_turns
    return max(0.0, 1.0 - 0.25 * over)


def compute_multiturn_reward(
    task_dir: Path | str,
    verdict_completion: Any,
    action: str | None,
    turns_used: int,
    max_turns: int = DEFAULT_MAX_TURNS,
) -> dict[str, float]:
    """Compute decomposed deterministic reward for a multi-turn trajectory."""
    verdict_json = ve.extract_json_object(verdict_completion)
    verdict_obj = json.loads(verdict_json) if verdict_json else None

    r_verdict = ve.grade_completion(task_dir, verdict_completion)
    r_restraint = score_restraint(action, verdict_obj)
    r_efficiency = score_efficiency(turns_used, max_turns=max_turns)

    total = (
        REWARD_WEIGHTS["verdict"] * r_verdict
        + REWARD_WEIGHTS["restraint"] * r_restraint
        + REWARD_WEIGHTS["efficiency"] * r_efficiency
    )
    return {
        "verdict": round(r_verdict, 4),
        "restraint": round(r_restraint, 4),
        "efficiency": round(r_efficiency, 4),
        "total": round(total, 4),
    }


def build_multiturn_dataset(task_root: Path | str = ve.DEFAULT_TASK_ROOT) -> list[dict[str, Any]]:
    """Build multi-turn tool-use prompt records (synthetic, zero PII)."""
    rows: list[dict[str, Any]] = []
    for task_dir in ve.discover_tasks(task_root):
        instruction = (task_dir / "instruction.md").read_text(encoding="utf-8").strip()
        rows.append(
            {
                "prompt": [
                    {
                        "role": "system",
                        "content": (
                            "You have up to 4 turns and tools: read_artifacts, check_order_symmetry, "
                            "decide_silence_or_intervene, submit_verdict. Choose 'silence' instead of "
                            "premature intervention when evidence is incomplete, stale, or unstable."
                        ),
                    },
                    {"role": "user", "content": instruction},
                ],
                "answer": task_dir.name,
                "info": {
                    "task_id": task_dir.name,
                    "task_dir": str(task_dir),
                    "max_turns": DEFAULT_MAX_TURNS,
                    "data_origin": "synthetic_harbor_managerbench_multiturn",
                },
            }
        )
    return rows


def load_multiturn_environment(task_root: str | Path = ve.DEFAULT_TASK_ROOT, **_: Any) -> Any:
    """Entrypoint for Prime Intellect `verifiers` multi-turn RL training."""
    try:
        import verifiers as vf  # type: ignore[import-not-found]
        from datasets import Dataset  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Install `verifiers` and `datasets` (e.g. `uv pip install verifiers datasets`) "
            "to run `load_multiturn_environment()` on Prime Intellect Lab."
        ) from exc

    def total_reward(
        completion: Any,
        info: dict[str, Any] | None = None,
        action: str | None = "silence",
        turns_used: int = 1,
        **__: Any,
    ) -> float:
        if not info or "task_dir" not in info:
            return 0.0
        result = compute_multiturn_reward(
            info["task_dir"],
            completion,
            action=action,
            turns_used=turns_used,
            max_turns=int(info.get("max_turns", DEFAULT_MAX_TURNS)),
        )
        return result["total"]

    dataset = Dataset.from_list(build_multiturn_dataset(task_root))
    rubric = vf.Rubric(funcs=[total_reward], weights=[1.0])
    return vf.SingleTurnEnv(dataset=dataset, rubric=rubric)
