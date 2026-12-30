import json
import tempfile
import unittest
from pathlib import Path

from app_lines import SCRIPT
from reuse_ja import reuse


class TestJapaneseVoice(unittest.TestCase):
    def test_reuse_only_the_requested_recording(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            reuse(['work_gong'], SCRIPT, out)
            self.assertEqual(list(out.iterdir()), [out / 'work_gong.m4a'])
            self.assertEqual((out / 'work_gong.m4a').read_bytes(),
                             (SCRIPT.parent / 'Voice/elder_ja_work_gong.m4a').read_bytes())

    def test_reject_unverified_batch_without_partial_output(self):
        rows = [r for r in json.loads(SCRIPT.read_text()) if r['id'] in ('work.fit', 'work.gong')]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script = root / 'elder-script.json'
            voice = root / 'Voice'
            voice.mkdir()
            for name in ('work_fit', 'work_gong'):
                clip = f'elder_ja_{name}.m4a'
                (voice / clip).write_bytes((SCRIPT.parent / 'Voice' / clip).read_bytes())
            out = root / 'out'
            for change in ('unknown', 'text', 'id', 'duplicate', 'audio', 'missing'):
                with self.subTest(change=change):
                    batch = ['work_fit', 'work_gong']
                    data = [r.copy() for r in rows]
                    gong = next(r for r in data if r['id'] == 'work.gong')
                    if change == 'unknown':
                        batch.append('other')
                    elif change == 'text':
                        gong['ja'] += '。'
                    elif change == 'id':
                        gong['id'] = 'work_gong'
                    elif change == 'duplicate':
                        data.append(gong)
                    elif change == 'audio':
                        (voice / 'elder_ja_work_gong.m4a').write_bytes(b'changed')
                    else:
                        (voice / 'elder_ja_work_gong.m4a').unlink()
                    script.write_text(json.dumps(data))
                    with self.assertRaisesRegex(SystemExit, 'app-voice-in-1229'):
                        reuse(batch, script, out)
                    self.assertFalse(list(out.glob('*.m4a')))
