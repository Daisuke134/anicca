"""Does the search return a fitting sutta for an everyday question?

    python3 -m models.manager.teachings.evaluate

Development questions written by the same author as the topics. The score shows that
the lookup works, not that answers are good or that anyone was helped.
"""
import json
from pathlib import Path

from . import search

CASES = Path(__file__).parent / 'tests' / 'questions.jsonl'


def run(find=search):
    rows = [json.loads(line) for line in CASES.read_text().splitlines()]
    hits, quiet, misses = 0, 0, []
    for row in rows:
        refs = [r['ref'] for r in find(row['question'], 3)]
        good = (any(ref == want or ref.startswith(want + ' ') for ref in refs for want in row['accept'])
                if row['accept'] else not refs)
        if not good:
            misses.append((row['lang'], row['question'], refs))
        elif row['accept']:
            hits += 1
        else:
            quiet += 1
    asked = sum(bool(r['accept']) for r in rows)
    return {'found': hits, 'questions': asked, 'quiet': quiet, 'unrelated_or_crisis': len(rows) - asked, 'misses': misses}


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=1))
