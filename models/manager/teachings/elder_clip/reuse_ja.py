"""Reuse Japanese lines verified against the app-voice-in-1229 delivery."""
import hashlib
import json
import sys
from pathlib import Path

from app_lines import SCRIPT

# SHA-256 of ID, NUL, Japanese script, NUL and the delivered m4a (see iOS elder spec).
VERIFIED = {
    'work.fit': '363d288d7a2f4c240e957283d198edff8acf7493f23ef76a140ef8b006ea46c7',
    'work.gong': '0428475f1281b0f428fc1df5097ed56513f441c11d7c1e3075f249e152e78d7a',
}
HANDOFF = '日本語の台本の版と行IDを app-voice-in-1229 担当に渡し、add_lines.py での制作と照合を依頼してください。'


def reuse(names, script, out):
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names) or len(set(names)) != len(names):
        raise SystemExit(f'Invalid Japanese request. {HANDOFF}')
    if not script.is_file():
        raise SystemExit(f"Missing script. {HANDOFF}")
    rows = json.loads(script.read_text())
    clips = {}
    for name in names:
        matches = [r for r in rows if r['id'].replace('.', '_') == name]
        if len(matches) != 1 or matches[0]['id'] not in VERIFIED:
            raise SystemExit(f'Unverified line {name!r}. {HANDOFF}')
        row = matches[0]
        path = script.parent / 'Voice' / f'elder_ja_{name}.m4a'
        if not path.is_file() or not isinstance(row.get('ja'), str):
            raise SystemExit(f'Missing audio or text for {name}. {HANDOFF}')
        audio = path.read_bytes()
        prefix = (row['id'] + '\0' + row['ja'] + '\0').encode()
        if hashlib.sha256(prefix + audio).hexdigest() != VERIFIED[row['id']]:
            raise SystemExit(f'Script or recording changed for {name}. {HANDOFF}')
        clips[name] = audio

    out.mkdir(parents=True, exist_ok=True)
    for name, audio in clips.items():
        (out / f'{name}.m4a').write_bytes(audio)
    print(f'日本語の確認済み音声を{len(clips)}件再利用。新規生成なし。')


if __name__ == '__main__':
    reuse(json.loads(Path(sys.argv[1]).read_text()).get('ja', []), SCRIPT, Path(sys.argv[2]))
