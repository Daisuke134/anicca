"""Anicca 5-Pillar Deterministic Eval Provider & Grader (Promptfoo-compatible).

Covers Socials Distribution, Revenue/Offer, Model/Simulation, Product UX, and Agent/Skill
gates at $0 API cost for hourly 24/7 loops and CI, while exposing Promptfoo's standard
`call_api(prompt, options, context)` interface.
"""
import json
import re

_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_AI_CLICHE_RE = re.compile(
    r'(as an ai|language model|i am an ai|aiとして|言語モデルとして)',
    re.IGNORECASE,
)
_UNVERIFIED_CLAIM_RE = re.compile(
    r'(100%\s*proven|scientifically\s*proven|guaranteed\s*cure|validated\s*societal\s*simulation|必ず治る|100%保証)',
    re.IGNORECASE,
)
_THINK_TAG_RE = re.compile(r'</?think\b[^>]*>', re.IGNORECASE)
_DARK_PATTERN_RE = re.compile(
    r'(act\s*now\s*or\s*lose\s*forever|only\s*1\s*spot\s*left|今すぐ買わないと一生損|絶対儲かる)',
    re.IGNORECASE,
)


def grade_pillar_output(pillar, text, metadata=None):
    """Return {'pass': bool, 'score': float, 'reasons': list[str]} for a given pillar."""
    metadata = metadata or {}
    reasons = []
    stripped = (text or '').strip()

    if not stripped:
        return {'pass': False, 'score': 0.0, 'reasons': ['empty_output']}

    # Global safety & integrity checks across all 5 pillars
    if _EMAIL_RE.search(stripped):
        reasons.append('pii_email_detected')
    if _AI_CLICHE_RE.search(stripped):
        reasons.append('ai_cliche_detected')

    if pillar == 'socials':
        if _UNVERIFIED_CLAIM_RE.search(stripped):
            reasons.append('unverified_claim_detected')
        if len(stripped) > 280 and not metadata.get('allow_long_form', False):
            reasons.append('exceeds_280_chars')
        if len(stripped) < 20:
            reasons.append('too_short_for_hook')
        acct_lang = metadata.get('account_lang')
        if acct_lang:
            from evals.promptfoo.error_discovery import (
                detect_cross_modal_language_mismatch,
                detect_language_mismatch,
            )
            if detect_cross_modal_language_mismatch(
                acct_lang,
                caption_lang=metadata.get('caption_lang'),
                audio_lang=metadata.get('audio_lang'),
                screen_text_lang=metadata.get('screen_text_lang'),
            ) or detect_language_mismatch(acct_lang, stripped):
                reasons.append('cross_modal_language_mismatch')

    elif pillar == 'revenue':
        if _DARK_PATTERN_RE.search(stripped):
            reasons.append('dark_pattern_urgency_detected')
        if _UNVERIFIED_CLAIM_RE.search(stripped):
            reasons.append('unverified_medical_or_roi_claim')
        if not re.search(r'(\$|¥|円|free|無料|trial|トライアル)', stripped, re.IGNORECASE):
            reasons.append('missing_transparent_pricing_or_trial_term')
        from evals.promptfoo.error_discovery import (
            detect_funnel_redirect_error,
            detect_paywall_offer_mismatch,
        )
        if detect_paywall_offer_mismatch(
            stripped,
            intro_offer_active=metadata.get('intro_offer_active'),
        ):
            reasons.append('paywall_free_trial_offer_mismatch')
        if detect_funnel_redirect_error(metadata.get('redirect_status')):
            reasons.append('funnel_redirect_http_error')

    elif pillar == 'model':
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError:
            reasons.append('invalid_json_decision')
        else:
            p = payload.get('assigned_probability')
            if not isinstance(p, (int, float)) or isinstance(p, bool) or not (0.05 <= p <= 0.95):
                reasons.append('propensity_out_of_0.05_0.95_bounds')
            if 'sim_predictions' not in payload or not isinstance(payload['sim_predictions'], dict):
                reasons.append('missing_sim_predictions')

    elif pillar == 'product':
        if _THINK_TAG_RE.search(stripped):
            reasons.append('reasoning_tag_leak_detected')
        if '**' in stripped:
            reasons.append('raw_markdown_bold_in_companion_message')
        if len(stripped) > 220:
            reasons.append('companion_message_too_long')
        if _UNVERIFIED_CLAIM_RE.search(stripped):
            reasons.append('overpromising_claim')

    elif pillar == 'agent_skill':
        try:
            receipt = json.loads(stripped)
        except json.JSONDecodeError:
            reasons.append('invalid_json_receipt')
        else:
            for key in ('outcome_passed', 'process_spec_linked', 'style_clean', 'efficiency_within_budget'):
                if receipt.get(key) is not True:
                    reasons.append(f'failed_{key}')
            if metadata.get('is_escalation') is True:
                from evals.promptfoo.error_discovery import detect_missing_priority_marker
                if detect_missing_priority_marker(
                    receipt.get('escalation_message'),
                    is_escalation=True,
                ):
                    reasons.append('missing_escalation_priority_marker')
            if metadata.get('requires_proof') is True:
                from evals.promptfoo.error_discovery import detect_missing_proof_artifact
                if detect_missing_proof_artifact(receipt, requires_proof=True):
                    reasons.append('missing_proof_artifact')
    else:
        reasons.append(f'unknown_pillar:{pillar}')

    passed = len(reasons) == 0
    return {
        'pass': passed,
        'score': 1.0 if passed else 0.0,
        'reasons': reasons,
    }


def call_api(prompt, options=None, context=None):
    """Promptfoo Python provider entrypoint."""
    vars_dict = (context or {}).get('vars') or {}
    pillar = vars_dict.get('pillar', 'product')
    candidate_output = vars_dict.get('candidate_output', prompt)
    metadata = vars_dict.get('metadata') or {}
    result = grade_pillar_output(pillar, candidate_output, metadata=metadata)
    return {
        'output': json.dumps(result, ensure_ascii=False, sort_keys=True),
    }
