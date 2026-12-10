"""T-C1: Unified Zero-PII Trace Ingestor for X Posts, Paywall Events & App Companion Turns."""
import json
from pathlib import Path
import re

_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_PHONE_RE = re.compile(r'\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)\d{3,4}[-.\s]?\d{4}\b')

_SOURCE_TO_PILLAR = {
    'x_post': 'socials',
    'paywall_event': 'revenue',
    'companion_turn': 'product',
}


def scrub_pii(text: str) -> str:
    cleaned = _EMAIL_RE.sub('[REDACTED_EMAIL]', text or '')
    cleaned = _PHONE_RE.sub('[REDACTED_PHONE]', cleaned)
    return cleaned.strip()


def normalize_trace(record: dict) -> dict:
    source = str(record.get('source') or '').strip()
    if source not in _SOURCE_TO_PILLAR:
        raise ValueError(f'Unknown trace source: {source!r}')
    return {
        'source': source,
        'pillar': _SOURCE_TO_PILLAR[source],
        'text': scrub_pii(str(record.get('text') or '')),
        'outcome': dict(record.get('outcome') or {}),
        'is_synthetic': bool(record.get('is_synthetic', False)),
    }


def ingest_traces_to_jsonl(records: list[dict], output_path: Path | str) -> int:
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(normalize_trace(r), ensure_ascii=False) for r in records]
    target.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')
    return len(lines)
