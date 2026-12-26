"""Build data/suttas.jsonl.gz from a checkout of suttacentral/bilara-data (branch `published`).

    python3 -m models.manager.teachings.build PATH_TO_BILARA_DATA

Only Bhikkhu Sujato's English translations are read. SuttaCentral dedicates them to
the public domain (CC0 1.0). No text by Ajahn Chah or any other modern teacher is included.
"""
import collections
import gzip
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).parent / 'data' / 'suttas.jsonl.gz'
LIMIT = 900


def _order(path):
    return [(0, int(x)) if x.isdigit() else (1, x) for x in re.split(r'(\d+)', path.name) if x]


def _split(text):
    """Keep passages short enough for a prompt, cutting only between sentences."""
    part = ''
    for sentence in re.split(r'(?<=[.!?”])\s+', text):
        if part and len(part) + len(sentence) > LIMIT:
            yield part
            part = ''
        part = (part + ' ' + sentence).strip()
    if part:
        yield part


def passages(root):
    seen = set()
    files = sorted((root / 'translation/en/sujato/sutta').rglob('*.json'), key=_order)
    if not files:
        raise SystemExit('no Sujato translations found under ' + str(root))
    for path in files:
        rows = json.loads(path.read_text())
        heads = [v.strip() for k, v in rows.items() if ':0.' in k and v.strip()]
        paragraphs = collections.OrderedDict()
        for key, value in rows.items():
            uid, segment = key.split(':', 1)
            if segment.split('.')[0] != '0' and value.strip():
                section = segment.rsplit('.', 1)[0] if '.' in segment else ''
                paragraphs.setdefault((uid, section), []).append(re.sub(r'<[^>]+>', '', value).strip())
        block = None
        blocks = []
        for (uid, section), lines in paragraphs.items():
            text = ' '.join(lines)
            if block and block[0] == uid and len(block[2]) + len(text) <= LIMIT:
                block[2] += ' ' + text
            else:
                block = [uid, section, text]
                blocks.append(block)
        for uid, section, text in blocks:
            for part in _split(text):
                # Stock passages repeat across the canon. Keep the first place they appear.
                if len(part) >= 40 and part not in seen:
                    seen.add(part)
                    yield {'uid': uid, 'section': section, 'title': heads[-1] if heads else '', 'text': part}


def main():
    rows = [json.dumps(row, ensure_ascii=False) for row in passages(Path(sys.argv[1]))]
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, 'wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=9, mtime=0) as out:
        out.write(('\n'.join(rows) + '\n').encode())
    print(len(rows), 'passages', OUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
