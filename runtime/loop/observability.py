"""R-4: Loop Observability (5-metric telemetry + auto-halt) & OpenAI 4-Axis Skill Eval."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class LoopCycleMetric:
    cycle_id: str
    ratchet_kept: bool
    ci_passed: bool
    tokens_used: int
    duration_sec: float
    verifier_tpr: float | None = None
    verifier_tnr: float | None = None
    dr_ci95_lower: float | None = None


def append_cycle_metric(log_path: Path | str, metric: LoopCycleMetric) -> None:
    target = Path(log_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('a', encoding='utf-8') as f:
        f.write(json.dumps(asdict(metric), ensure_ascii=False) + '\n')


def summarize_loop_health(
    log_path: Path | str,
    *,
    min_verifier_accuracy: float = 0.75,
    min_ci_pass_rate: float = 0.80,
) -> dict:
    target = Path(log_path)
    if not target.exists():
        return {
            'total_cycles': 0,
            'ratchet_keep_rate': 0.0,
            'ci_pass_rate': 0.0,
            'avg_tokens_per_cycle': 0.0,
            'avg_duration_sec': 0.0,
            'avg_verifier_tpr': None,
            'avg_verifier_tnr': None,
            'latest_dr_ci95_lower': None,
            'halt_recommended': False,
            'halt_reasons': [],
        }

    rows = [json.loads(line) for line in target.read_text(encoding='utf-8').splitlines() if line.strip()]
    n = len(rows)
    if n == 0:
        return {
            'total_cycles': 0,
            'ratchet_keep_rate': 0.0,
            'ci_pass_rate': 0.0,
            'avg_tokens_per_cycle': 0.0,
            'avg_duration_sec': 0.0,
            'avg_verifier_tpr': None,
            'avg_verifier_tnr': None,
            'latest_dr_ci95_lower': None,
            'halt_recommended': False,
            'halt_reasons': [],
        }

    keep_rate = sum(1 for r in rows if r.get('ratchet_kept')) / n
    ci_rate = sum(1 for r in rows if r.get('ci_passed')) / n
    avg_tokens = sum(float(r.get('tokens_used', 0)) for r in rows) / n
    avg_dur = sum(float(r.get('duration_sec', 0.0)) for r in rows) / n

    tprs = [float(r['verifier_tpr']) for r in rows if r.get('verifier_tpr') is not None]
    tnrs = [float(r['verifier_tnr']) for r in rows if r.get('verifier_tnr') is not None]
    avg_tpr = sum(tprs) / len(tprs) if tprs else None
    avg_tnr = sum(tnrs) / len(tnrs) if tnrs else None

    drs = [float(r['dr_ci95_lower']) for r in rows if r.get('dr_ci95_lower') is not None]
    latest_dr = drs[-1] if drs else None

    halt_reasons = []
    if (avg_tpr is not None and avg_tpr < min_verifier_accuracy) or (
        avg_tnr is not None and avg_tnr < min_verifier_accuracy
    ):
        halt_reasons.append('low_verifier_accuracy')
    if ci_rate < min_ci_pass_rate:
        halt_reasons.append('low_ci_pass_rate')

    return {
        'total_cycles': n,
        'ratchet_keep_rate': keep_rate,
        'ci_pass_rate': ci_rate,
        'avg_tokens_per_cycle': avg_tokens,
        'avg_duration_sec': avg_dur,
        'avg_verifier_tpr': avg_tpr,
        'avg_verifier_tnr': avg_tnr,
        'latest_dr_ci95_lower': latest_dr,
        'halt_recommended': len(halt_reasons) > 0,
        'halt_reasons': halt_reasons,
    }


def evaluate_skill_4axes(
    *,
    outcome_pass: bool,
    process_pass: bool,
    style_pass: bool,
    efficiency_pass: bool,
) -> dict:
    """Score an agent skill across OpenAI's 4 systematic axes."""
    axes = {
        'outcome': bool(outcome_pass),
        'process': bool(process_pass),
        'style': bool(style_pass),
        'efficiency': bool(efficiency_pass),
    }
    passed = sum(1 for v in axes.values() if v)
    failed = [k for k, v in axes.items() if not v]
    return {
        'axes': axes,
        'overall_score': passed / 4.0,
        'all_pass': len(failed) == 0,
        'failed_axes': failed,
    }
