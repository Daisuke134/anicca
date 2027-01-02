"""Daily Theravada liturgy (Three Refuges, Short Paritta Chanting, Dedication of Merit):
every verse has canonical Pali scripture citations, bundled Elder voice audio (ja/en,
gated per language by hasBundledAudio()), optional menu access, and immediate
pause/stop controls without non-Elder TTS."""
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ELDER = APP / "aniccaios/V13/Elder"
VOICE = ELDER / "Voice"
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")
VOICED_LANGS = ("ja", "en")


class ElderLiturgyContractTests(unittest.TestCase):
    def test_three_canonical_sections_and_scripture_sources(self):
        data = json.loads((ELDER / "elder-liturgy.json").read_text(encoding="utf-8"))
        sections = data["sections"]
        self.assertEqual([s["id"] for s in sections], ["refuge", "paritta", "merit"])
        for sec in sections:
            self.assertTrue(sec["ref"].strip(), sec["id"])
            self.assertTrue(sec["source_url"].startswith("https://suttacentral.net/"), sec["id"])
            for lang in LANGS:
                self.assertTrue(sec["title"][lang].strip(), (sec["id"], lang))
                self.assertTrue(sec["source_label"][lang].strip(), (sec["id"], lang))
            self.assertGreaterEqual(len(sec["lines"]), 3, sec["id"])
            for line in sec["lines"]:
                self.assertTrue(line["ref"].strip(), line["id"])
                self.assertTrue(line["pali"].strip(), line["id"])
                for lang in LANGS:
                    self.assertTrue(line[lang].strip(), (line["id"], lang))
                # English and European translations must never leak Japanese characters.
                for non_ja in ("en", "es", "fr", "de", "pt-BR"):
                    self.assertNotRegex(line[non_ja], r"[\u3040-\u30ff\u4e00-\u9fff]", (line["id"], non_ja))

    def test_ja_and_en_have_bundled_elder_voice_audio(self):
        data = json.loads((ELDER / "elder-liturgy.json").read_text(encoding="utf-8"))
        lines = [line for sec in data["sections"] for line in sec["lines"]]
        self.assertEqual(len(lines), 10)
        missing = []
        too_small = []
        for lang in VOICED_LANGS:
            for line in lines:
                fname = f"elder_{lang}_{line['id'].replace('.', '_')}.m4a"
                p = VOICE / fname
                if not p.exists():
                    missing.append(fname)
                elif p.stat().st_size < 10_000:
                    too_small.append((fname, p.stat().st_size))
                else:
                    header = p.read_bytes()[:16]
                    self.assertIn(b"ftyp", header, f"Invalid M4A header in {fname}")
        self.assertEqual(missing, [], f"Missing Elder voice files: {missing[:10]}")
        self.assertEqual(too_small, [], f"Suspiciously small Elder voice files: {too_small[:10]}")

    def test_optional_menu_wiring_stop_anytime_and_no_system_tts(self):
        menu = (APP / "aniccaios/V13/MenuSheet.swift").read_text(encoding="utf-8")
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        liturgy_swift = (ELDER / "ElderLiturgy.swift").read_text(encoding="utf-8")

        self.assertIn('if ElderLiturgy.shared.hasBundledAudio() { destination(ElderLiturgy.title, "liturgy") { onWork("liturgy") } }', menu)
        self.assertIn('guard kind != "liturgy" else { liturgyAfterMenu = true; return }', room)
        self.assertIn("ElderLiturgyView(onDone: { showLiturgy = false })", room)

        for identifier in (
            "elder-liturgy-play-all",
            "elder-liturgy-close",
            "elder-liturgy-pause",
            "elder-liturgy-stop",
            "elder-liturgy-done",
        ):
            self.assertIn(identifier, liturgy_swift)

        self.assertIn(".onDisappear { player.stop() }", liturgy_swift)
        self.assertIn("MPRemoteCommandCenter.shared()", liturgy_swift)
        self.assertIn("AVAudioSession.interruptionNotification", liturgy_swift)
        self.assertIn("private func completePlayback()", liturgy_swift)

        pbxproj = (APP / "aniccaios.xcodeproj/project.pbxproj").read_text(encoding="utf-8")
        self.assertIn("ElderLiturgyTests.swift in Sources", pbxproj)

        for forbidden in ("AVSpeechSynthesizer", "AVSpeechUtterance", "AVSpeechSynthesisVoice", "NSSpeechSynthesizer"):
            self.assertNotIn(forbidden, liturgy_swift)


if __name__ == "__main__":
    unittest.main()
