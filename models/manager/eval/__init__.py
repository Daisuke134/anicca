"""Off-policy Doubly-Robust causal evaluation and propensity-preserving intervention selection."""
from models.manager.eval.dr_offpolicy import (
    estimate_binary_ate,
    evaluate_policy_promotion,
)
from models.manager.eval.selector import select_intervention

__all__ = [
    'estimate_binary_ate',
    'evaluate_policy_promotion',
    'select_intervention',
]
