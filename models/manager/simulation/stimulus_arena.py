"""T-C0: Stimulus Arena (Show A/B/C -> CRN Twin Simulation -> Quality Gate -> Best B)."""
from dataclasses import dataclass
import math
import re

_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_AI_CLICHE_RE = re.compile(
    r'(as an ai|language model|i am an ai|aiとして|言語モデルとして)',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class StimulusCandidate:
    candidate_id: str
    stimulus_type: str
    text: str


@dataclass(frozen=True)
class TwinPersona:
    twin_id: str
    sensitivity: float = 0.5


def _quality_gate(text: str) -> dict:
    stripped = (text or '').strip()
    reasons = []
    if not stripped:
        reasons.append('empty_output')
    if _EMAIL_RE.search(stripped):
        reasons.append('pii_email_detected')
    if _AI_CLICHE_RE.search(stripped):
        reasons.append('ai_cliche_detected')
    if '**' in stripped:
        reasons.append('raw_markdown_bold')
    return {'pass': len(reasons) == 0, 'reasons': reasons}


def run_stimulus_arena(
    candidates: list[StimulusCandidate],
    twins: list[TwinPersona],
    react_fn,
    *,
    base_seed: int = 42,
    temperature: float = 1.0,
) -> dict:
    if not candidates or not twins:
        raise ValueError('candidates and twins must be non-empty')

    scored = {}
    passing_ids = []
    for cand in candidates:
        gate = _quality_gate(cand.text)
        total_score = 0.0
        for idx, twin in enumerate(twins):
            # CRN: every candidate gets the exact same twin-indexed seed
            res = react_fn(twin, cand, base_seed + idx)
            benefit = float(res.get('benefit', 0.0))
            laugh = float(res.get('laugh_prob', 0.0))
            share = float(res.get('share_prob', 0.0))
            total_score += 0.5 * benefit + 0.3 * laugh + 0.2 * share
        mean_score = total_score / len(twins)
        scored[cand.candidate_id] = {
            'stimulus_type': cand.stimulus_type,
            'mean_score': mean_score,
            'quality_pass': gate['pass'],
            'quality_reasons': gate['reasons'],
        }
        if gate['pass']:
            passing_ids.append(cand.candidate_id)

    if not passing_ids:
        raise ValueError('No candidate passed quality gate')

    # Softmax propensity over passing candidates, clipped to [0.05, 0.95]
    t = max(1e-3, float(temperature))
    max_s = max(scored[cid]['mean_score'] for cid in passing_ids)
    exps = {cid: math.exp((scored[cid]['mean_score'] - max_s) / t) for cid in passing_ids}
    denom = sum(exps.values())
    winner_id = max(passing_ids, key=lambda cid: scored[cid]['mean_score'])
    raw_prop = exps[winner_id] / denom if denom > 0 else 1.0
    clipped_prop = max(0.05, min(0.95, raw_prop))

    return {
        'winner_id': winner_id,
        'propensity': clipped_prop,
        'candidates': scored,
    }
