"""Prime Environments Hub package entrypoint for Anicca ManagerBench (20% public split)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import verifiers_env, verifiers_multiturn

PACKAGE_NAME = "anicca-managerbench"
ENVIRONMENT_ID = "anicca/managerbench-public-v0"
PUBLIC_SPLIT = "public-20pct"


def load_environment(mode: str = "multiturn", **kwargs: Any) -> Any:
    """Load the Prime verifiers environment for ManagerBench.

    Args:
        mode: "multiturn" (default, 4-turn 4-tool protocol with 3-part deterministic reward)
              or "single_turn" (single-turn Harbor verifier adapter).
        **kwargs: Forwarded directly to the underlying loader.
    """
    if mode == "single_turn":
        return verifiers_env.load_environment(**kwargs)
    if mode == "multiturn":
        return verifiers_multiturn.load_environment(**kwargs)
    raise ValueError(f"Unsupported mode: {mode!r} (expected 'multiturn' or 'single_turn')")


def get_hub_manifest() -> dict[str, Any]:
    """Return a deterministic manifest of the packaged 20% public ManagerBench tasks."""
    tasks = verifiers_env.discover_tasks()
    return {
        "package_name": PACKAGE_NAME,
        "environment_id": ENVIRONMENT_ID,
        "split": PUBLIC_SPLIT,
        "deterministic_reward": True,
        "llm_judge": False,
        "task_count": len(tasks),
        "task_ids": [t.name for t in tasks],
        "pyproject_present": (Path(__file__).resolve().parent / "pyproject.toml").is_file(),
    }


__all__ = ["load_environment", "get_hub_manifest", "PACKAGE_NAME", "ENVIRONMENT_ID", "PUBLIC_SPLIT"]
