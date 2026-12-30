"""Deterministic multi-turn RL environment, closed-loop ontology bridge, and Nibbling reward-hacking audit for Anicca Manager."""

from models.manager.rl.anicca_gym_env import (
    Action,
    AniccaMultiTurnEnv,
    EnvTurnSpec,
    LOCALE_PAUSE_THRESHOLDS_MS,
    Observation,
    TrajectoryStep,
)
from models.manager.rl.reward_hacking_audit import (
    AuditPolicyResult,
    OptionOrderAuditResult,
    run_option_order_invariance_audit,
    run_reward_hacking_audit,
)

from models.manager.rl.grpo_guards import (
    NormalizedRewardBatch,
    audit_grpo_group_collapse,
    audit_truncation_separation,
    audit_verifier_false_positive_rate,
    compute_dr_grpo_batch_token_loss,
    compute_grpo_group_advantages,
    inject_honest_anchor_into_uniform_failures,
    normalize_batch_rewards,
)

from models.manager.rl.distillation_and_parity import (
    audit_general_forgetting_drift,
    audit_sampler_trainer_logprob_parity,
    compute_topk_distillation_kl_with_tail,
)

from models.manager.rl.closed_loop_bridge import (
    GrpoTrainingRecord,
    OntologyDecision,
    export_grpo_posttraining_jsonl,
    map_observation_to_ontology,
    rollout_ontology_bound_group,
    run_closed_loop_pipeline,
    verify_outcome_against_spec,
)

__all__ = [
    "Action",
    "AniccaMultiTurnEnv",
    "AuditPolicyResult",
    "EnvTurnSpec",
    "LOCALE_PAUSE_THRESHOLDS_MS",
    "Observation",
    "OptionOrderAuditResult",
    "TrajectoryStep",
    "run_option_order_invariance_audit",
    "run_reward_hacking_audit",
    "NormalizedRewardBatch",
    "audit_grpo_group_collapse",
    "audit_truncation_separation",
    "audit_verifier_false_positive_rate",
    "compute_dr_grpo_batch_token_loss",
    "compute_grpo_group_advantages",
    "inject_honest_anchor_into_uniform_failures",
    "normalize_batch_rewards",
    "audit_general_forgetting_drift",
    "audit_sampler_trainer_logprob_parity",
    "compute_topk_distillation_kl_with_tail",
    "GrpoTrainingRecord",
    "OntologyDecision",
    "export_grpo_posttraining_jsonl",
    "map_observation_to_ontology",
    "rollout_ontology_bound_group",
    "run_closed_loop_pipeline",
    "verify_outcome_against_spec",
]
