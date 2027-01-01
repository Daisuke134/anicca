import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import app_voice

RATE = 24000


def said(hz):
    """A second of a buzzing voice at one height."""
    t = np.arange(RATE) / RATE
    return sum(np.sin(2 * np.pi * hz * k * t) / k for k in range(1, 9)) * .1


def test_a_deep_man_with_the_right_words_is_not_the_elder():
    assert app_voice.judged({'same': 1.0}, said(146), RATE, 'ko')['same'] == 0


def test_the_elder_keeps_the_score():
    assert app_voice.judged({'same': .97}, said(216), RATE, 'ko') == {'same': .97}
    assert app_voice.judged({'same': .97}, said(320), RATE, 'ja') == {'same': .97}


def test_the_earlier_japanese_monk_does_not_come_out_by_mistake(monkeypatch):
    monkeypatch.delenv('EARLIER_MONK', raising=False)
    monkeypatch.setattr(sys, 'argv', ['app_voice.py', 'ja', 'lines.json', 'out'])
    with pytest.raises(SystemExit, match='earlier monk'):
        app_voice.main()


def test_the_sample_is_the_elder_and_not_the_earlier_monk():
    import subprocess

    import pitch
    here = Path(__file__).parent / 'voices'
    hear = lambda f: pitch.elder(np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', here / f, '-ac', '1', '-ar', str(pitch.RATE), '-f', 'f32le', '-'],
                                                              capture_output=True, check=True).stdout, np.float32), 'en')
    assert not hear('elder-1227-en.flac')
    assert hear('app-en.flac')


def test_every_asked_line_is_in_the_script_in_its_language(tmp_path):
    """A ui line can be asked for as well: on 2027-01-02 twelve of them got a voice."""
    import json
    import subprocess
    import sys
    from pathlib import Path
    here = Path(__file__).resolve().parent
    for lang, names in json.loads((here / 'again.json').read_text()).items():
        out = tmp_path / f'{lang}.json'
        subprocess.run([sys.executable, here / 'app_lines.py', lang, '0', '1', out, here / 'again.json'], check=True)
        assert sorted(json.loads(out.read_text())) == sorted(names)
