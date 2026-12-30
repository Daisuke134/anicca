import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
ELDER = ROOT / "aniccaios" / "V13" / "Elder"
V13 = ROOT / "aniccaios" / "V13"
VOICE = ELDER / "Voice"
BUNDLED_LANGS = ("ja", "en", "ko", "es", "fr", "de", "pt-BR")


class ProactiveWorkRedesignTests(unittest.TestCase):
    def test_audio_presence_checklist_all_scripted_lines_have_audio(self):
        """Every non-UI scripted line in elder-script.json must have a non-empty .m4a audio file in all bundled languages."""
        items = json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))
        spoken = [x for x in items if not x["id"].startswith("ui.")]
        self.assertGreater(len(spoken), 200)
        missing = []
        empty = []
        for lang in BUNDLED_LANGS:
            for item in spoken:
                fname = f"elder_{lang}_{item['id'].replace('.', '_')}.m4a"
                p = VOICE / fname
                if not p.exists():
                    missing.append(fname)
                elif p.stat().st_size == 0:
                    empty.append(fname)
        self.assertEqual(missing, [], f"Missing audio files for scripted lines: {missing[:20]}")
        self.assertEqual(empty, [], f"Zero-byte audio files found: {empty[:20]}")

    def test_no_non_elder_tts_in_app_target(self):
        """No AVSpeechSynthesizer or any non-elder system TTS may be referenced in active app target files; legacy DuetAudio must remain uninstantiated."""
        forbidden = (
            "AVSpeechSynthesizer",
            "AVSpeechUtterance",
            "AVSpeechSynthesisVoice",
            "NSSpeechSynthesizer",
        )
        hits = []
        duet_refs = []
        for swift_file in sorted((ROOT / "aniccaios").rglob("*.swift")):
            rel = str(swift_file.relative_to(ROOT))
            text = swift_file.read_text(encoding="utf-8")
            if rel != "aniccaios/V13/DuetAudio.swift":
                for token in forbidden:
                    if token in text:
                        hits.append(f"{rel}:{token}")
                if "DuetAudio" in text:
                    duet_refs.append(rel)
        self.assertEqual(hits, [], f"Forbidden non-elder TTS found in app target: {hits}")
        self.assertEqual(duet_refs, [], f"Legacy DuetAudio must not be referenced by active app target files: {duet_refs}")

    def test_dynamic_sermon_uses_elder_voice_pipeline_no_robotic_fallback(self):
        """Dynamic AI-generated sermon lines (plan.*) fetch and play server-synthesized elder voice (.m4a), never another voice."""
        repo_root = ROOT.parents[2]
        voice = (ELDER / "ElderVoice.swift").read_text(encoding="utf-8")
        path_swift = (ELDER / "ElderPath.swift").read_text(encoding="utf-8")
        chat_swift = (V13 / "ChatClient.swift").read_text(encoding="utf-8")
        stage_swift = (ELDER / "ElderStage.swift").read_text(encoding="utf-8")
        room_swift = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        elder_plan_py = (repo_root / "models" / "manager" / "product" / "elder_plan.py").read_text(encoding="utf-8")
        http_api_py = (repo_root / "models" / "manager" / "product" / "http_api.py").read_text(encoding="utf-8")
        manager_js = (repo_root / "products" / "anicca-products" / "apps" / "api" / "src" / "routes" / "manager.js").read_text(encoding="utf-8")

        self.assertIn("func playPlanAudio(url: URL)", voice)
        self.assertIn("cachedPlanVoiceURL(planID:", voice)
        self.assertIn("cachePlanVoice(_ data: Data, planID:", voice)
        self.assertIn('case planId = "plan_id"', path_swift)
        self.assertIn("func elderPlanVoice(planID: String", chat_swift)
        self.assertIn(r'manager/elder-plan/\(planID)/voice', chat_swift)
        self.assertIn("planID: made?.planId", room_swift)
        self.assertIn("let base = ManagerConfig.baseURL", stage_swift)
        self.assertIn("ChatClient(baseURL: base).elderPlanVoice(planID: planID", stage_swift)
        self.assertIn("ElderVoice.shared.playPlanAudio(url:", stage_swift)
        self.assertIn("def say_voice_client(", elder_plan_py)
        self.assertIn("CREATE TABLE IF NOT EXISTS plan_voice", elder_plan_py)
        self.assertIn("def get_voice(self, owner, plan_id):", elder_plan_py)
        self.assertIn("@api.get('/elder-plan/{plan_id}/voice')", http_api_py)
        self.assertIn("router.get('/elder-plan/:planId/voice'", manager_js)

    def test_home_removes_choose_the_length(self):
        """Home screen must not show the redundant 'Choose the length' button."""
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        self.assertNotIn("elder-sit-length", room)
        self.assertNotIn("Choose the length", room)
        self.assertNotIn("choosingLength", room)

    def test_good_deed_is_ok_only_without_alternative_picking(self):
        """ElderDeedView must use a single OK acknowledgment with no 'Another' alternative button."""
        practices = (ELDER / "ElderPractices.swift").read_text(encoding="utf-8")
        deed_section = practices.split("struct ElderDeedView")[1].split("struct ElderMirrorView")[0]
        self.assertIn("elder-deed-ok", deed_section)
        self.assertNotIn("elder-deed-another", deed_section)
        self.assertNotIn("elder-deed-later", deed_section)

    def test_hard_now_is_buddhist_first_with_crisis_safety_net(self):
        """ElderHardView responds Buddhist-first (grounding + teaching) while keeping CrisisSupportCard as explicit safety net."""
        practices = (ELDER / "ElderPractices.swift").read_text(encoding="utf-8")
        hard_section = practices.split("struct ElderHardView")[1].split("struct ElderLearnedView")[0]
        self.assertIn("case grounding, teaching, crisis", hard_section)
        self.assertIn('ElderScript.ids("sermon.arrows")', hard_section)
        self.assertIn("elder-hard-crisis", hard_section)
        self.assertIn("CrisisSupportCard()", hard_section)
        self.assertIn("record.notice()", hard_section)

    def test_work_notices_update_home_noticed_count(self):
        """Menu-launched and home-launched awareness works must increment Home's Noticed count on completion."""
        works = (ELDER / "ElderWorks.swift").read_text(encoding="utf-8")
        record = (ELDER / "ElderRecord.swift").read_text(encoding="utf-8")
        self.assertIn("record.recordWorkNotices(own: notices.own, called: notices.called)", works)
        self.assertIn("func recordWorkNotices(own: Int, called: Int)", record)
        self.assertIn("$0.aware = min(999, ($0.aware ?? 0) + total)", record)

    def test_long_sermons_restored_in_menu_and_daily_proactive_slot(self):
        """Menu exposes all 14 elder sermons + standing meditation; Home has a daily proactive sermon slot."""
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        day = (ELDER / "ElderDay.swift").read_text(encoding="utf-8")
        self.assertIn('onWork("sermons")', menu)
        self.assertIn('onWork("stand")', menu)
        self.assertIn("ElderSermonCatalogView", room)
        self.assertIn("elder-daily-sermon", room)
        self.assertIn("struct ElderSermonCatalogView", day)

    def test_night_metta_uses_traditional_fixed_phrases(self):
        """Night metta script (sit.kind.*) includes traditional Buddhist metta phrases in JA and EN."""
        items = {x["id"]: x for x in json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))}
        ja_all = " ".join(items[f"sit.kind.{i}"]["ja"] for i in (1, 2, 3))
        en_all = " ".join(items[f"sit.kind.{i}"]["en"] for i in (1, 2, 3))
        self.assertIn("生きとし生けるものが幸せでありますように", ja_all)
        self.assertIn("May all beings be happy", en_all)


if __name__ == "__main__":
    unittest.main()
