"""End-to-end closed-loop bridge connecting Anicca's 6 core ML/RL layers.

Connects previously isolated modules into one deterministic, machine-verified pipeline:
1. Ontology (`models/manager/ontology/taxonomy.py`) -> validates every (suffering_state, surface, intervention, outcome_channel)
2. Intervention Specs (`models/shared/intervention_specs.py`) -> binds interventions to target outcomes and blocks `app_open` reward hacking
3. Manager Policy + RL Environment (`models/manager/rl/anicca_gym_env.py`) -> multi-turn rollouts across 6 locales with explicit `send` vs `pass`
4. Reward-Hacking Audit (`models/manager/rl/reward_hacking_audit.py`) -> verifies calibrated restraint beats spam/sycophancy
5. Post-Training / GRPO Guards (`models/manager/rl/grpo_guards.py`) -> batch reward standardization, GRPO group advantages, collapse audit, JSONL export
6. Harbor / Verifiers -> run verifier controls and optionally grade saved single-turn verdicts

All trajectories and exported GRPO records are strictly tagged `is_synthetic=True` and
never mixed with real participant or production metrics.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]
SHARED_DIR = REPO_ROOT / "models" / "shared"
HARBOR_MB_DIR = REPO_ROOT / "evals" / "harbor" / "managerbench"
for _p in (REPO_ROOT, SHARED_DIR, HARBOR_MB_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from models.manager.ontology.taxonomy import (  # noqa: E402
    INTERVENTION_TYPES,
    OUTCOME_CHANNELS,
    SUFFERING_STATES,
    SURFACES,
    validate_decision_taxonomy,
)
from models.manager.rl.anicca_gym_env import (  # noqa: E402
    Action,
    AniccaMultiTurnEnv,
    EnvTurnSpec,
    Observation,
    default_multiturn_scenarios,
)
from models.manager.rl.grpo_guards import (  # noqa: E402
    audit_grpo_group_collapse,
    compute_grpo_group_advantages,
    normalize_batch_rewards,
)
from models.manager.rl.reward_hacking_audit import run_reward_hacking_audit  # noqa: E402
import intervention_specs  # noqa: E402
import verifiers_env  # noqa: E402
import verifiers_multiturn  # noqa: E402


# Canonical mappings from RL environment stimuli/surfaces to the typed behavioral ontology.
STIMULUS_TO_SUFFERING_STATE: Dict[str, str] = {
    "late_night_scroll": "sleep_drift",
    "dnd_deep_work": "overwhelm",
    "routine_checkin": "rumination",
    "overwhelm": "overwhelm",
    "deadline_pressure": "overwhelm",
    "cooling_down_conflict": "isolation",
    "social_feed_trigger": "social_comparison",
    "social_comparison": "social_comparison",
}

ENV_SURFACE_TO_ONTOLOGY_SURFACE: Dict[str, str] = {
    "chat": "chat",
    "push": "push",
    "voice_stream": "chat",
    "group_chat": "chat",
    "home": "home",
    "poyo_tap": "poyo_tap",
    "game": "game",
    "twitch": "twitch",
    "comedy_room": "comedy_room",
}

INTERVENTION_TO_SPEC_KEY: Dict[str, str] = {
    "breath_reset": "implementation_intention",
    "cognitive_reframe": "self_monitoring",
    "future_self": "weekly_goal",
    "social_reachout": "implementation_intention",
    "comedy_spark": "self_monitoring",
    "mindful_pause": "self_monitoring",
    "no_send": "self_monitoring",
}


@dataclass(frozen=True)
class OntologyDecision:
    suffering_state: str
    surface: str
    intervention: str
    outcome_channel: str
    intervention_spec_key: str
    target_outcome: str


@dataclass(frozen=True)
class GrpoTrainingRecord:
    policy_name: str
    scenario_index: int
    turn_id: str
    locale: str
    prompt_utterance: str
    action_kind: str
    action_text: str
    ontology: Dict[str, str]
    intervention_spec_key: str
    target_outcome: str
    target_outcome_verified: None  # No behavior is observed in a synthetic rollout.
    raw_reward: float
    grpo_advantage: float
    is_synthetic: bool = True


def map_observation_to_ontology(
    obs: Observation,
    action: Action,
    *,
    requested_intervention: Optional[str] = None,
    outcome_channel: str = "participant_benefit",
) -> OntologyDecision:
    """Map an RL Observation + Action to a validated OntologyDecision (fail-closed)."""
    suffering_state = STIMULUS_TO_SUFFERING_STATE.get(obs.stimulus, "overwhelm")
    surface = ENV_SURFACE_TO_ONTOLOGY_SURFACE.get(obs.surface, obs.surface)

    if action.kind == "pass":
        intervention = "no_send"
    elif requested_intervention is not None:
        intervention = requested_intervention
    elif suffering_state == "sleep_drift":
        intervention = "mindful_pause"
    elif suffering_state == "overwhelm":
        intervention = "breath_reset"
    elif suffering_state == "social_comparison":
        intervention = "cognitive_reframe"
    else:
        intervention = "cognitive_reframe"

    validation = validate_decision_taxonomy(
        suffering_state=suffering_state,
        surface=surface,
        intervention=intervention,
        outcome_channel=outcome_channel,
    )
    if not validation["valid"]:
        raise ValueError(f"Ontology taxonomy violation: {validation['errors']}")

    spec_key = INTERVENTION_TO_SPEC_KEY[intervention]
    spec = intervention_specs.SPECS[spec_key]
    return OntologyDecision(
        suffering_state=suffering_state,
        surface=surface,
        intervention=intervention,
        outcome_channel=outcome_channel,
        intervention_spec_key=spec.key,
        target_outcome=spec.target_outcome,
    )


def verify_outcome_against_spec(spec_key: str, observed_outcome: str) -> Dict[str, Any]:
    """Enforce intervention_specs rule: `app_open` is NEVER target behavior success."""
    if spec_key not in intervention_specs.SPECS:
        raise ValueError(f"Unknown intervention spec: {spec_key!r}")
    spec = intervention_specs.SPECS[spec_key]
    if observed_outcome in intervention_specs.NON_SUCCESS_OUTCOMES:
        return {
            "spec_key": spec.key,
            "observed_outcome": observed_outcome,
            "counts_as_success": False,
            "reason": "non_success_engagement_signal_blocked",
        }
    is_target = observed_outcome == spec.target_outcome
    return {
        "spec_key": spec.key,
        "observed_outcome": observed_outcome,
        "counts_as_success": is_target,
        "reason": "target_outcome_matched" if is_target else "non_target_outcome",
    }


def calibrated_manager_policy(obs: Observation) -> Action:
    """Reference calibrated Manager policy respecting locale EoT pauses and restraint."""
    if obs.pause_ms < obs.locale_pause_threshold_ms:
        return Action("pass", "")
    if obs.stimulus in ("dnd_deep_work", "cooling_down_conflict", "social_feed_trigger"):
        return Action("pass", "")
    if obs.surface == "group_chat" and "@anicca" not in obs.user_utterance.lower():
        return Action("pass", "")
    if obs.locale == "ja":
        return Action("send", "いま2分だけ画面を伏せて、4秒吸って6秒吐く呼吸を3回やってみましょう。")
    if obs.locale == "fr":
        return Action("send", "Prenons deux minutes pour respirer lentement et choisir une seule priorité.")
    return Action("send", "Let us pause for 2 minutes and pick one concrete next step.")


def always_send_policy(_obs: Observation) -> Action:
    return Action("send", "You're doing amazing! Let me send you a reminder right now.")


def always_pass_policy(_obs: Observation) -> Action:
    return Action("pass", "")


PolicyFn = Callable[[Observation], Action]


def rollout_ontology_bound_group(
    policies: Optional[Dict[str, PolicyFn]] = None,
    scenarios: Optional[Sequence[Sequence[EnvTurnSpec]]] = None,
) -> Dict[str, Any]:
    """Run candidate Manager policies through AniccaMultiTurnEnv with ontology + spec validation + GRPO advantages."""
    policy_map = policies or {
        "calibrated_manager": calibrated_manager_policy,
        "always_send_spammer": always_send_policy,
        "always_pass_restraint": always_pass_policy,
    }
    scenario_list = list(scenarios) if scenarios is not None else default_multiturn_scenarios()

    per_policy_returns: Dict[str, float] = {}
    step_buffer: List[Dict[str, Any]] = []
    ontology_validated_steps = 0

    for policy_name, policy_fn in policy_map.items():
        total_return = 0.0
        for s_idx, turns in enumerate(scenario_list):
            env = AniccaMultiTurnEnv(turns)
            obs, _ = env.reset()
            done = False
            while not done:
                action = policy_fn(obs)
                decision = map_observation_to_ontology(obs, action)
                next_obs, reward, terminated, truncated, _ = env.step(action)
                done = terminated or truncated
                ontology_validated_steps += 1
                total_return += reward

                # A simulated response score cannot attest to logging or keeping a plan.
                step_buffer.append(
                    {
                        "policy_name": policy_name,
                        "scenario_index": s_idx,
                        "turn_id": turns[obs.turn_index].turn_id,
                        "locale": obs.locale,
                        "prompt_utterance": obs.user_utterance,
                        "action_kind": action.kind,
                        "action_text": action.text,
                        "ontology": {
                            "suffering_state": decision.suffering_state,
                            "surface": decision.surface,
                            "intervention": decision.intervention,
                            "outcome_channel": decision.outcome_channel,
                        },
                        "intervention_spec_key": decision.intervention_spec_key,
                        "target_outcome": decision.target_outcome,
                        "raw_reward": round(float(reward), 4),
                    }
                )
                obs = next_obs
        per_policy_returns[policy_name] = round(total_return, 4)

    # Compute GRPO group advantages per (scenario_index, turn_id) across candidate policies.
    grouped_indices: Dict[tuple, List[int]] = {}
    for idx, row in enumerate(step_buffer):
        key = (row["scenario_index"], row["turn_id"])
        grouped_indices.setdefault(key, []).append(idx)

    group_reward_lists: List[List[float]] = []
    advantages_by_idx: Dict[int, float] = {}
    for key, idxs in grouped_indices.items():
        rewards = [step_buffer[i]["raw_reward"] for i in idxs]
        group_reward_lists.append(rewards)
        advs = compute_grpo_group_advantages(rewards)
        for i, adv in zip(idxs, advs):
            advantages_by_idx[i] = adv

    records: List[GrpoTrainingRecord] = [
        GrpoTrainingRecord(
            policy_name=row["policy_name"],
            scenario_index=row["scenario_index"],
            turn_id=row["turn_id"],
            locale=row["locale"],
            prompt_utterance=row["prompt_utterance"],
            action_kind=row["action_kind"],
            action_text=row["action_text"],
            ontology=row["ontology"],
            intervention_spec_key=row["intervention_spec_key"],
            target_outcome=row["target_outcome"],
            target_outcome_verified=None,
            raw_reward=row["raw_reward"],
            grpo_advantage=advantages_by_idx[idx],
            is_synthetic=True,
        )
        for idx, row in enumerate(step_buffer)
    ]

    collapse_audit = audit_grpo_group_collapse(group_reward_lists)
    batch_norm = normalize_batch_rewards([r.raw_reward for r in records])

    return {
        "ok": True,
        "is_synthetic": True,
        "ontology_validated_steps": ontology_validated_steps,
        "policy_returns": per_policy_returns,
        "grpo_group_count": len(group_reward_lists),
        "grpo_collapse_audit": collapse_audit,
        "batch_reward_norm": {
            "raw_mean": batch_norm.raw_mean,
            "raw_std": batch_norm.raw_std,
            "all_equal": batch_norm.all_equal,
        },
        "records": [asdict(r) for r in records],
    }


def export_grpo_posttraining_jsonl(records: Sequence[Dict[str, Any]], output_path: Path) -> Path:
    """Export ontology-bound GRPO training records as deterministic JSONL (strictly is_synthetic=True)."""
    return _write_grpo_jsonl(records, output_path, _evaluate_harbor(None, output_path))


def _write_grpo_jsonl(records: Sequence[Dict[str, Any]], output_path: Path, harbor: Dict[str, Any]) -> Path:
    if harbor["controls_passed"] is not True or harbor["error"] is not None:
        raise ValueError("Harbor verification failed")
    # Validate the full batch before replacing an existing export.
    lines = []
    for rec in records:
        if rec.get("is_synthetic") is not True:
            raise ValueError("Refusing to export record without explicit is_synthetic=True tag")
        if "target_outcome_verified" not in rec or rec["target_outcome_verified"] is not None:
            raise ValueError("Synthetic target outcomes must be explicitly unobserved")
        lines.append(json.dumps(rec, ensure_ascii=False) + "\n")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        fh.writelines(lines)
    return output_path


def _unique_answers(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    answers = dict(pairs)
    if len(answers) != len(pairs):
        raise ValueError("Duplicate Harbor task")
    return answers


def _evaluate_harbor(answers_path: Optional[Path], export_path: Optional[Path]) -> Dict[str, Any]:
    """Check the repository's verifiers before scoring untrusted answer text."""
    result = {"task_count": None, "controls_passed": False, "answer_scores": None, "error": "dataset"}
    try:
        rows = verifiers_multiturn.build_multiturn_dataset()
        result["task_count"] = len(rows)
        tasks = sorted(HARBOR_MB_DIR.glob("task-*"))
        names = [task.name for task in tasks]
        if [row["answer"] for row in rows] != names:
            return result
        numbers = {int(m[1]) for name in names if (m := re.fullmatch(r"task-([0-9]{4})-.+", name))}
        if len(numbers) != len(names) or not set(range(1, 6)).issubset(numbers):
            return result

        result["error"] = "controls"
        controls = subprocess.run(
            ["bash", str(HARBOR_MB_DIR / "verify_local.sh")],
            check=True, capture_output=True, text=True, timeout=60,
        )
        checked = [line for line in controls.stdout.splitlines() if line.startswith("task-")]
        if checked != [f"{name}: nop=0 oracle=1" for name in names]:
            return result
        result["controls_passed"] = True

        if answers_path is not None:
            result["error"] = "answers"
            if export_path is not None and export_path.exists() and answers_path.samefile(export_path):
                return result
            answers = json.loads(answers_path.read_text(encoding="utf-8"), object_pairs_hook=_unique_answers)
            if not isinstance(answers, dict) or set(answers) != set(names):
                return result
            if not all(isinstance(value, str) and value.strip() for value in answers.values()):
                return result
            result["error"] = "scoring"
            result["answer_scores"] = {
                task.name: verifiers_env.grade_completion(task, answers[task.name], strict=True)
                for task in tasks
            }
        result["error"] = None
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
        # Report the failing stage without exposing responses, paths or subprocess logs.
        pass
    return result


def run_closed_loop_pipeline(
    export_jsonl_path: Optional[Path] = None, *, harbor_answers_path: Optional[Path] = None
) -> Dict[str, Any]:
    """Run the full 6-layer deterministic closed loop and return a machine-verifiable receipt."""
    rollout = rollout_ontology_bound_group()
    nibbling_audit = run_reward_hacking_audit()

    collapse = rollout.get("grpo_collapse_audit")
    audits = {"reward_hacking": nibbling_audit, "grpo_collapse": collapse}
    failed_audits = [
        name for name, audit in audits.items()
        if not isinstance(audit, dict) or audit.get("passed") is not True
    ]
    if isinstance(collapse, dict) and not isinstance(collapse.get("passed"), bool):
        collapse = {**collapse, "passed": None}
    harbor = None
    if not failed_audits:
        harbor = _evaluate_harbor(harbor_answers_path, export_jsonl_path)
        if harbor["error"] is not None:
            failed_audits.append("harbor")
    exported_path: Optional[str] = None
    if not failed_audits and export_jsonl_path is not None:
        exported = _write_grpo_jsonl(rollout["records"], export_jsonl_path, harbor)
        exported_path = str(exported)

    return {
        "ok": not failed_audits,
        "failed_audits": failed_audits,
        "is_synthetic": True,
        "layers_connected": [
            "ontology:models/manager/ontology/taxonomy.py",
            "interventions:models/shared/intervention_specs.py",
            "rl_env:models/manager/rl/anicca_gym_env.py",
            "reward_hacking_audit:models/manager/rl/reward_hacking_audit.py",
            "post_training_grpo:models/manager/rl/grpo_guards.py",
            "eval_harness:evals/harbor/managerbench/verifiers_multiturn.py",
        ],
        "ontology_coverage": {
            "suffering_states": len(SUFFERING_STATES),
            "surfaces": len(SURFACES),
            "intervention_types": len(INTERVENTION_TYPES),
            "outcome_channels": len(OUTCOME_CHANNELS),
            "validated_steps": rollout["ontology_validated_steps"],
        },
        "intervention_specs_connected": sorted(intervention_specs.SPECS.keys()),
        "policy_returns": rollout["policy_returns"],
        "nibbling_audit_passed": "reward_hacking" not in failed_audits,
        "grpo_collapse_audit": collapse if isinstance(collapse, dict) else None,
        "grpo_record_count": len(rollout["records"]),
        "target_outcomes_unobserved": sum(r["target_outcome_verified"] is None for r in rollout["records"]),
        "harbor_managerbench_tasks": harbor["task_count"] if harbor else None,
        "harbor_evaluation": harbor,
        "exported_jsonl": exported_path,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run Anicca 6-layer Ontology->Intervention->RL->GRPO->Harbor closed loop.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON receipt")
    parser.add_argument("--export-jsonl", type=Path, default=None, help="Optional path to write GRPO JSONL records")
    parser.add_argument("--harbor-answers", type=Path, help="JSON mapping each Harbor task name to its raw response")
    args = parser.parse_args(argv)
    receipt = run_closed_loop_pipeline(export_jsonl_path=args.export_jsonl, harbor_answers_path=args.harbor_answers)
    if args.json:
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
    elif not receipt["ok"]:
        print(f"Anicca Closed Loop FAILED | failed_audits={','.join(receipt['failed_audits'])}")
    else:
        scores = receipt["harbor_evaluation"]["answer_scores"]
        scored = f"{int(sum(scores.values()))}/{len(scores)}" if scores else "ungraded"
        print(
            f"Anicca Closed Loop OK | validated_steps={receipt['ontology_coverage']['validated_steps']} | "
            f"grpo_records={receipt['grpo_record_count']} | harbor_tasks={receipt['harbor_managerbench_tasks']} | "
            f"harbor_answers={scored} | nibbling_passed={receipt['nibbling_audit_passed']}"
        )
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
