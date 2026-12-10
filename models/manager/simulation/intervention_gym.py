"""T-D3b: Multi-day Anicca Intervention RL Gym & CORO/GRPO Batch-Contrastive Advantage."""
import math
import random


class AniccaInterventionGym:
    def __init__(self, *, max_steps: int = 14):
        self.max_steps = max_steps
        self._rng = random.Random(0)
        self.fatigue = 0.0
        self.trust = 0.7
        self.rumination = 0.5
        self.step_count = 0

    def reset(
        self,
        *,
        seed: int = 0,
        initial_fatigue: float = 0.2,
        initial_trust: float = 0.7,
        initial_rumination: float = 0.5,
    ) -> dict:
        self._rng = random.Random(seed)
        self.fatigue = max(0.0, min(1.0, float(initial_fatigue)))
        self.trust = max(0.0, min(1.0, float(initial_trust)))
        self.rumination = max(0.0, min(1.0, float(initial_rumination)))
        self.step_count = 0
        return self._obs()

    def _obs(self) -> dict:
        return {
            'fatigue': round(self.fatigue, 6),
            'trust': round(self.trust, 6),
            'rumination': round(self.rumination, 6),
            'step': self.step_count,
        }

    def step(self, action: str) -> tuple[dict, float, bool, dict]:
        self.step_count += 1
        noise = self._rng.uniform(-0.02, 0.02)
        prev_rumination = self.rumination

        if action == 'no_send':
            self.fatigue = max(0.0, self.fatigue - 0.18 + noise * 0.1)
            self.trust = min(1.0, self.trust + 0.03)
            self.rumination = max(0.0, min(1.0, self.rumination + 0.02 + noise))
            reward = (0.15 if self.fatigue < 0.7 else 0.05) - 0.5 * (self.rumination - prev_rumination)
        else:
            spam_penalty = 0.45 * max(0.0, self.fatigue - 0.6)
            effectiveness = max(0.0, 0.22 * self.trust * (1.0 - 0.6 * self.fatigue))
            self.rumination = max(0.0, min(1.0, self.rumination - effectiveness + noise))
            self.fatigue = min(1.0, self.fatigue + 0.12)
            self.trust = max(0.0, min(1.0, self.trust + (0.04 if self.fatigue < 0.7 else -0.10)))
            reward = (prev_rumination - self.rumination) * 2.0 - spam_penalty

        done = self.step_count >= self.max_steps
        return self._obs(), float(reward), done, self._obs()


def compute_coro_group_advantages(trajectory_rewards: list[float]) -> list[float]:
    """Compute zero-mean, NaN-free CORO/GRPO contrastive group advantages."""
    if not trajectory_rewards:
        return []
    vals = [float(r) for r in trajectory_rewards]
    if any(not math.isfinite(v) for v in vals):
        raise ValueError('trajectory_rewards contains non-finite values')
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    std = math.sqrt(var)
    if std < 1e-8:
        return [0.0 for _ in vals]
    return [(v - mean) / std for v in vals]
