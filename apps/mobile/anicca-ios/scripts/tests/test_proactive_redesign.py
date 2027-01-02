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

        self.assertIn("AVAudioPlayer(data: data)", voice)
        for old in ("planVoiceCacheURL", "cachedPlanVoiceURL", "cachePlanVoice", "elder-plan-voice"):
            self.assertNotIn(old, voice + stage_swift)
        self.assertIn("urlCache = nil", chat_swift)
        self.assertIn("planVoiceSession.data(for: req)", chat_swift)
        self.assertIn("current.planId == planID", stage_swift)
        self.assertIn("current.sermon == said", stage_swift)
        self.assertIn("AppState.shared.chatGeneration == generation", stage_swift)
        self.assertIn("memory.lotRevision == revision", stage_swift)
        self.assertIn("private, no-store", http_api_py)
        self.assertIn("private, no-store", manager_js)
        self.assertIn('case planId = "plan_id"', path_swift)
        self.assertIn("func elderPlanVoice(planID: String", chat_swift)
        self.assertIn(r'manager/elder-plan/\(planID)/voice', chat_swift)
        self.assertIn("planID: made?.planId", room_swift)
        self.assertIn("let base = ManagerConfig.baseURL", stage_swift)
        self.assertIn("ChatClient(baseURL: base).elderPlanVoice(planID: planID", stage_swift)
        self.assertIn("ElderVoice.shared.playPlanAudio(data)", stage_swift)
        self.assertIn("def say_voice_client(", elder_plan_py)
        self.assertIn("CREATE TABLE IF NOT EXISTS plan_voice", elder_plan_py)
        self.assertIn("def get_voice(self, owner, plan_id):", elder_plan_py)
        self.assertIn("@api.get('/elder-plan/{plan_id}/voice')", http_api_py)
        self.assertIn("router.get('/elder-plan/:planId/voice'", manager_js)

    def test_last_sermon_line_waits_for_playback_only_on_auto_advance(self):
        stage = (ELDER / "ElderStage.swift").read_text()
        voice = (ELDER / "ElderVoice.swift").read_text()
        timer = stage.split("let wait = ElderVoice.shared.say(id, text: text)")[1].split(".onDisappear")[0]
        self.assertIn("index == said.count - 1", timer)
        self.assertLess(timer.index("await ElderVoice.shared.waitForPlanAudio()"), timer.index("advance()"))
        self.assertIn("while !Task.isCancelled, playingPlanAudio", voice)
        self.assertIn("sound.isPlaying", voice)
        self.assertIn(".onTapGesture { advance() }", stage)

    def test_first_week_away_gets_a_different_call_every_day(self):
        """Founder, 2027-01-01: "i dont get so many notifications and i cant come back to app"."""
        import re
        path = (ELDER / "ElderPath.swift").read_text(encoding="utf-8")
        away = re.findall(r'\((\d+), "([^"]+)", [^)]+\)', path.split("static let away:", 1)[1].split("static let bellDays", 1)[0])
        self.assertEqual([int(day) for day, _ in away[:7]], list(range(2, 9)))
        self.assertEqual(len({line for _, line in away[:7]}), 7)
        planner = (V13 / "OnboardingState.swift").read_text(encoding="utf-8")
        # iOS keeps 64 pending requests. Leave room for the calls, the last call and the renewal notices.
        self.assertIn("bells.prefix(max(0, 59 - calls.count)) + calls", planner)

    def test_a_sermon_is_never_silent(self):
        """Founder, 2027-01-01: "Picture a grower" had words but no voice. A made sermon waits for its voice, or a recorded one is told."""
        stage = (ELDER / "ElderStage.swift").read_text(encoding="utf-8")
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        timer = stage.split('.task(id: "\\(index) \\(carried) \\(planID ?? "")")', 1)[1].split(".onDisappear", 1)[0]
        self.assertLess(timer.index("if awaitingVoice { return onSilent() }"), timer.index("ElderVoice.shared.say("))
        self.assertIn("guard !awaitingVoice else { return }", stage.split("private func advance()", 1)[1][:120])
        self.assertIn("onSilent: { spare = ElderPath.sermon(record.memory) }", room)
        self.assertIn("$0.heard(spare ?? name, spare == nil ? made : nil, on: key)", room)

    def test_standing_from_the_menu_offers_both_lengths(self):
        room = (ELDER / "ElderRoomView.swift").read_text()
        self.assertIn('guard kind != "stand" else { act = .length(', room)
        self.assertIn('default: return "ui.howlong"', room)
        length = room.split("case .length(let plan):\n", 1)[1].split("case .deed:", 1)[0]
        self.assertEqual(length.count("Button("), 2)   # this long, or until I stop. The way out is the menu.
        self.assertIn("ElderStartBar(onMenu: openMenu)", length)
        self.assertLess(length.index("elder-length-usual"), length.index("elder-length-until"))

    def test_every_practice_in_the_menu_has_somewhere_to_go(self):
        """Founder, 2027-01-01: every practice is in the menu, and starts with one tap."""
        import re
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        works = menu.split("private func works(", 1)[1].split("// MARK:", 1)[0]
        kinds = re.findall(r'onWork\("(\w+)"\)', works)
        self.assertEqual(len(kinds), len(set(kinds)))
        self.assertEqual(works.count("section("), 4)
        handled = set(re.findall(r'guard kind != "(\w+)"', (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")))
        self.assertEqual(set(kinds) - handled, {"notice", "fit", "beat", "gong"})   # the works with their own first screen
        self.assertTrue({"today", "long", "bedtime", "sit", "walk", "stand", "kind", "everyday", "deed", "mirror", "hard"} <= set(kinds))
        # Rows the approved experience does not have (2027-01-02, CHECK-1.15.21 row 83).
        self.assertFalse({"sermons", "heard", "stroll", "week"} & set(kinds))

    def test_a_sermon_ends_with_one_thing_to_keep_in_mind_then_todays_practice(self):
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        sermon = room.split("private struct SermonView", 1)[1].split("private struct PlaceView", 1)[0]
        self.assertIn('tag: ui("mindtoday")', sermon)
        self.assertIn('Button(ui("gotit"), action: onSit)', sermon)
        self.assertLess(sermon.index("let precept ="), sermon.index("heard()\n                minding"))
        self.assertIn("onSit: { start(plan()) }", room)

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
        self.assertIn("deedAcknowledgedDay", deed_section)
        self.assertIn("record.acknowledgeDeed(", deed_section)
        self.assertIn("record.completeDeed(", deed_section)
        self.assertIn("elder-deed-confirm", deed_section)
        for wrong in ("record.practice", ".practised(.deed)", ".deeds[", "deed.done", "deed.given"):
            self.assertNotIn(wrong, deed_section)
        self.assertIn("!today.deedAcknowledged", (ELDER / "ElderPath.swift").read_text())
        # A notice about the good deed always opens the good deed, also after OK. It never stops at home (成田さん 2027-01-01).
        pending = (ELDER / "ElderRoomView.swift").read_text().split('if key?.hasPrefix("nudge.")', 1)[1].split("act = .deed", 1)[0]
        self.assertNotIn("return", pending)

    def test_hard_now_is_buddhist_first_and_help_is_in_the_menu(self):
        """Two arrows, a breath, a talk, with no phone line on the path (成田さん, 2027-01-01 12:24). Help stays one row in the menu and in the chat."""
        practices = (ELDER / "ElderPractices.swift").read_text(encoding="utf-8")
        hard_section = practices.split("struct ElderHardView")[1].split("struct ElderLearnedView")[0]
        self.assertIn("case grounding, teaching }", hard_section)
        self.assertIn('ElderScript.ids("sermon.arrows")', hard_section)
        self.assertNotIn("crisis", hard_section.lower())
        menu = (ELDER.parent / "MenuSheet.swift").read_text(encoding="utf-8")
        rows = menu.split('"hard") { onWork("hard") }')[1]
        self.assertTrue(rows.lstrip().startswith("helpRow"), "help sits right under the hard moment")
        self.assertIn("else { ElderMenuGroup { helpRow } }", menu)
        self.assertIn('accessibilityIdentifier("v13-menu-help")', menu)
        self.assertIn("CrisisSupportCard()", menu.split("private var help: some View")[1].split("private var contract")[0])
        self.assertIn("CrisisSupportCard()", (ELDER.parent / "ChatView.swift").read_text(encoding="utf-8"))
        # Visiting support (including from a negative check-in) is not practice.
        self.assertIn("record.remember { $0.hardDay = ElderRecord.dayKey() }", hard_section)
        self.assertNotIn("record.notice(", hard_section)
        self.assertIn("if !early, plan.full > plan.minutes, record.memory.mayOfferDeep(on: ElderRecord.dayKey())", practices)
        self.assertIn("!stone && record.memory.mayOfferDeep(on: ElderRecord.dayKey())", practices)

    def test_work_notices_update_home_noticed_count(self):
        """Menu-launched and home-launched awareness works must increment Home's Noticed count on completion."""
        works = (ELDER / "ElderWorks.swift").read_text(encoding="utf-8")
        record = (ELDER / "ElderRecord.swift").read_text(encoding="utf-8")
        self.assertIn("record.recordWorkNotices(own: notices.own, called: notices.called)", works)
        self.assertIn("func recordWorkNotices(own: Int, called: Int)", record)
        self.assertIn("$0.aware = min(999, ($0.aware ?? 0) + total)", record)

    def test_notice_toggle_describes_reminders(self):
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        toggle = menu.split('accessibilityIdentifier("v13-menu-proactive")', 1)[0].rsplit("Toggle(", 1)[-1]
        self.assertIn("ReminderPlanner.setPaused(!enabled)", toggle)
        self.assertIn('en: "Reminders from Anicca"', toggle)

    def test_long_sermons_restored_in_menu_and_daily_proactive_slot(self):
        """Menu exposes the long talks, today's talk and standing. Home hands over today's talk in the morning and one long talk a day."""
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        day = (ELDER / "ElderDay.swift").read_text(encoding="utf-8")
        self.assertIn('onWork("long")', menu)
        self.assertIn('case .long: main(ui("listen")) { startLongTalk() }', room)
        self.assertIn('onWork("stand")', menu)
        self.assertIn("ElderSermonCatalogView", room)
        self.assertIn('onWork("today")', menu)
        self.assertIn('case .sermon: main(ui("listen")) { act = sermon }', room)
        self.assertIn("struct ElderSermonCatalogView", day)

    def test_night_metta_uses_traditional_fixed_phrases(self):
        """Night metta script (sit.kind.*) includes traditional Buddhist metta phrases in JA and EN."""
        items = {x["id"]: x for x in json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))}
        ja_all = " ".join(items[f"sit.kind.{i}"]["ja"] for i in (1, 2, 3, 4))
        en_all = " ".join(items[f"sit.kind.{i}"]["en"] for i in (1, 2, 3, 4))
        self.assertIn("生きとし生けるものが幸せでありますように", ja_all)
        self.assertIn("May all living beings be happy", en_all)
        # The words of 2026-12-31 are recorded, so nothing is held back any more.
        self.assertNotIn("\"sit.kind.1\"", (ELDER / "ElderVoice.swift").read_text())

    def test_the_seat_notification_goes_straight_to_sitting(self):
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        opened = room.split("private func readOpenedWord()", 1)[1].split("private func markMoneyDay", 1)[0]
        seat = opened.split('hasPrefix("seat") == true', 1)[1].split("return", 1)[0]
        self.assertIn("record.today.minutes == 0", seat)
        self.assertIn("start(plan())", seat)

    def test_every_screen_the_elder_speaks_on_has_a_voice(self):
        """Founder, 2027-01-01: the guided practices must all have a voice. Words on a stage are said, in every language."""
        import re
        ids = set()
        for path in sorted(ELDER.glob("*.swift")):
            code = path.read_text(encoding="utf-8")
            for name in re.findall(r'ElderStage\([^\n]*text: ui\("([a-z0-9.]+)"\)', code):
                self.assertIn(f'say("ui.{name}")', code, f"{path.name}: ui.{name} is shown and never said")
                ids.add("ui." + name)
        ids |= {"ui.today.stroll", "ui.kindline", "ui.sitline", "ui.howlong", "ui.gongwork", "ui.drift.feel", "ui.drift.think"}
        ids |= {"sit.kind.1", "sit.kind.2", "sit.kind.3", "sit.kind.4"}
        for lang in ("ja", "en", "es", "fr", "de", "pt-BR", "ko"):
            for name in sorted(ids):
                with self.subTest(lang=lang, line=name):
                    self.assertTrue((ELDER / f"Voice/elder_{lang}_{name.replace('.', '_')}.m4a").exists())


if __name__ == "__main__":
    unittest.main()
