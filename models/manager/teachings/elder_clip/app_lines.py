"""Lines the app needs a voice for: ``python3 app_lines.py LANG SHARD OF OUT.json``. Shard 0 is the sample people hear first.

``python3 app_lines.py check LANG IN.json WAVS`` writes down what was heard, so a wrong or cut-off line shows.
"""
import difflib
import json
import re
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[4] / 'apps/mobile/anicca-ios/aniccaios/V13/Elder/elder-script.json'
SAMPLE = ('first.hello', 'first.breath', 'first.in', 'first.out', 'first.drop', 'first.promise')


def lines(lang, shard, of):
    spoken = [x for x in json.loads(SCRIPT.read_text()) if not x['id'].startswith(('ui.', 'w.', 'l.'))]
    first = [x for x in spoken if x['id'] in SAMPLE]
    rest = [x for x in spoken if x['id'] not in SAMPLE]
    chosen = first if shard == 0 else rest[shard - 1::of - 1]
    return {x['id'].replace('.', '_'): x[lang] for x in chosen}


def check(lang, source, folder):
    from faster_whisper import WhisperModel
    model = WhisperModel('small', device='cpu', compute_type='int8')
    plain = lambda text: re.sub(r'[^\w ]', '', text.lower())
    result = {}
    for name, text in json.loads(Path(source).read_text()).items():
        heard = ' '.join(s.text for s in model.transcribe(f'{folder}/{name}.wav', language=lang[:2])[0]).strip()
        result[name] = {'text': text, 'heard': heard,
                        'same': round(difflib.SequenceMatcher(None, plain(text), plain(heard)).ratio(), 2)}
        print(result[name]['same'], name, '|', text, '|', heard, flush=True)
    Path(folder, 'heard.json').write_text(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check(*sys.argv[2:5])
    else:
        lang, shard, of, out = sys.argv[1:5]
        Path(out).write_text(json.dumps(lines(lang, int(shard), int(of)), ensure_ascii=False))
