"""Lines the app needs a voice for: ``python3 app_lines.py LANG SHARD OF OUT.json``. Shard 0 is the sample people hear first.

A fifth argument names a file ``{"fr": ["first_in"]}``: only those lines are taken.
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


def ear(lang):
    """Hears a sound file and says how close it is to the text, 0 to 1. The name may be written the way it is said."""
    from math import gcd

    import soundfile
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    model = WhisperModel('small', device='cpu', compute_type='int8')

    def hear(path, text, said=''):
        # Read here, not by faster-whisper: its reader broke with PyAV's newest version (run 53155185351, 2027-01-01).
        sound, rate = soundfile.read(path, dtype='float32', always_2d=True)
        sound = resample_poly(sound.mean(1), 16000 // gcd(rate, 16000), rate // gcd(rate, 16000)).astype('float32')
        heard = ' '.join(s.text for s in model.transcribe(sound, language=lang[:2])[0]).strip()
        return {'text': text, 'heard': heard, 'same': max(close(text, heard), close(said or text, heard))}
    return hear


def close(text, heard):
    plain = lambda s: ' '.join(re.sub(r'[^\w ]', ' ', s.lower()).split())
    return round(difflib.SequenceMatcher(None, plain(text), plain(heard)).ratio(), 2)


if __name__ == '__main__':
    lang, shard, of, out = sys.argv[1:5]
    chosen = lines(lang, int(shard), int(of))
    if len(sys.argv) > 5:  # only the lines named in this file, shared out evenly
        again = sorted(json.loads(Path(sys.argv[5]).read_text()).get(lang, []))
        every = {x['id'].replace('.', '_'): x[lang] for x in json.loads(SCRIPT.read_text()) if x.get(lang)}  # ui lines have a voice too
        chosen = {name: every[name] for name in again[int(shard)::int(of)]}
    Path(out).write_text(json.dumps(chosen, ensure_ascii=False))
