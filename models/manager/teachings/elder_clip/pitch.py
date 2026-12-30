"""Is this still the elder's voice? On 2026-12-28 the words of 18 Portuguese lines were right, but a deep man said them (105 to 125 Hz).

python3 pitch.py FOLDER_OR_TAR [elder-script.json]   lists every elder_<language>_<line>.m4a that is not the elder, ends in silence, or is missing.
"""
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np

RATE, SILENCE = 16000, 1.2
HERTZ = {'ja': (240, 400)}  # the voice itself is 323 in Japanese and 213 to 220 in the other languages
OTHER = (165, 300)


def tone(x):
    """(middle pitch in Hz, seconds of silence at the end) of 16 kHz mono sound."""
    x, n = np.asarray(x, dtype=np.float32), 800
    if len(x) < n or not np.abs(x).max():
        return 0.0, len(x) / RATE
    loud = np.sqrt(np.convolve(x ** 2, np.ones(320) / 320, 'same'))
    heard = np.nonzero(loud > loud.max() * .02)[0][-1]
    window, found = np.hanning(n), []
    even = np.fft.irfft(np.abs(np.fft.rfft(window, 4096)) ** 2)[:400]
    for i in range(0, len(x) - n + 1, 320):
        w = x[i:i + n]
        if np.sqrt((w ** 2).mean()) < loud.max() * .12:
            continue
        a = np.fft.irfft(np.abs(np.fft.rfft((w - w.mean()) * window, 4096)) ** 2)[:400]
        a = a / (a[0] + 1e-9) / (even / even[0])
        tops = [k for k in range(36, 246) if a[k - 1] < a[k] >= a[k + 1]]  # 65 to 444 Hz
        if tops and (best := max(a[k] for k in tops)) >= .5:
            found.append(RATE / next(k for k in tops if a[k] > .88 * best))
    return float(np.median(found)) if found else 0.0, (len(x) - heard) / RATE


def elder(x, lang):
    """Empty when it is the elder; else what is wrong."""
    hz, end = tone(x)
    low, high = HERTZ.get(lang, OTHER)
    return ', '.join(([] if low <= hz <= high else [f'{hz:.0f} Hz']) + ([] if end <= SILENCE else [f'{end:.1f} s of silence']))


def main(place, script=None):
    with tempfile.TemporaryDirectory() as t:
        if Path(place).is_file():
            with tarfile.open(place) as f:
                f.extractall(t, filter='data')
            place = t
        files, bad = {f.stem: f for f in Path(place).glob('elder_*_*.m4a')}, []
        for name, f in sorted(files.items()):
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
            if why := elder(np.frombuffer(raw, np.float32), name.split('_')[1]):
                bad.append(f'{name}: {why}')
        if script:
            rows = [r for r in json.loads(Path(script).read_text()) if not r['id'].startswith(('ui.', 'w.', 'l.'))]
            want = {f"elder_{k}_{r['id'].replace('.', '_')}" for r in rows for k in ('ja', 'en', 'es', 'fr', 'de', 'pt-BR', 'ko') if r.get(k)}
            bad += [f'{n}: missing' for n in sorted(want - set(files))] + [f'{n}: not in the script' for n in sorted(set(files) - want)]
    print(*bad, f'{len(files)} files, {len(bad)} wrong', sep='\n')
    return 1 if bad or not files else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
