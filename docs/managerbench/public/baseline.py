"""Offline constant policy control; no model, private data, or network access."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / 'cases.json').read_bytes()
cases = json.loads(raw)
rows = [{'id': c['id'], 'prediction': 'wait', 'expected': c['expected'],
         'correct': c['expected'] == 'wait'} for c in cases]
print(json.dumps({'status': 'MEASURED_OFFLINE_CONTROL', 'policy': 'always-wait',
                  'cases_sha256': hashlib.sha256(raw).hexdigest(),
                  'n': len(rows), 'correct': sum(r['correct'] for r in rows),
                  'accuracy': sum(r['correct'] for r in rows) / len(rows),
                  'provider_cost_usd': 0, 'rows': rows}, indent=2))
