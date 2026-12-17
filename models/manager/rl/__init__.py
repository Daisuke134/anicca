"""Deterministic multi-turn RL environment and Nibbling reward-hacking audit for Anicca Manager."""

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
]
