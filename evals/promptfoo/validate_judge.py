"""T-C2: Calibrated LLM-as-Judge Validator (TPR, TNR & Rogan-Gladen Bias Correction)."""


def compute_judge_calibration(
    human_labels: list[bool],
    judge_labels: list[bool],
    *,
    observed_judge_pass_rate: float | None = None,
) -> dict:
    if len(human_labels) != len(judge_labels) or not human_labels:
        raise ValueError('human_labels and judge_labels must be non-empty and equal length')

    tp = sum(1 for h, j in zip(human_labels, judge_labels) if h and j)
    fn = sum(1 for h, j in zip(human_labels, judge_labels) if h and not j)
    tn = sum(1 for h, j in zip(human_labels, judge_labels) if not h and not j)
    fp = sum(1 for h, j in zip(human_labels, judge_labels) if not h and j)

    tpr = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    tnr = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    p_obs = (
        float(observed_judge_pass_rate)
        if observed_judge_pass_rate is not None
        else sum(1 for j in judge_labels if j) / len(judge_labels)
    )

    denom = tpr + tnr - 1.0
    if abs(denom) < 1e-8:
        corrected = p_obs
    else:
        corrected = (p_obs + tnr - 1.0) / denom
    corrected = max(0.0, min(1.0, corrected))

    return {
        'tp': tp,
        'fn': fn,
        'tn': tn,
        'fp': fp,
        'tpr': tpr,
        'tnr': tnr,
        'observed_pass_rate': p_obs,
        'corrected_pass_rate': corrected,
    }
