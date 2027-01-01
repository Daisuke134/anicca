"""The approved experience (anicca-ops team/app-spec) from the moment a practice starts until it ends."""
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ELDER = APP / "aniccaios/V13/Elder"
ROWS = {r["id"]: r for r in json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))}


def read(name):
    return (ELDER / f"{name}.swift").read_text(encoding="utf-8")


def between(source, left, right):
    return source.split(left, 1)[1].split(right, 1)[0]


class ElderExperience(unittest.TestCase):
    def test_a_sit_is_noticed_rung_and_stopped_with_one_button(self):
        sit = between(read("ElderPractices"), "struct ElderSitView", "/// はじめは一つだけ受け取る")
        running = between(sit, "// 最中", ".task { await sitting.begin() }")
        self.assertIn('Button(ui("noticed"), action: notice)', running)
        self.assertIn("ElderButtonStyle(big: true)", running)
        self.assertEqual(running.count('Button(ui("stophere"), action: halt)'), 1)
        for gone in ('ui("stop")', 'ui("pauseit")', "sitting.pause()"):
            self.assertNotIn(gone, sit)
        # A phone call still pauses the sit, so there is a way to go on.
        self.assertIn('if sitting.paused {', running)
        self.assertIn('Button(ui("goon"), action: sitting.resume)', running)
        self.assertIn("record.recordWorkNotices(own: notices.own, called: notices.called)", sit)
        voice = read("ElderVoice")
        self.assertIn("for second in [0] + bells + [total]", voice)
        self.assertIn('bells = sit.kind == "rest" ? [] : ElderPath.sitBells(', voice)

    def test_the_end_of_a_sit_says_the_time_and_the_returns(self):
        practices = read("ElderPractices")
        end = between(practices, "if sitting.phase == .finished {", "// 最中")
        self.assertIn("title: togetherLine(", end)
        self.assertIn("returnedLine(", end)
        footer = end.split("} footer: {", 1)[1]
        # One button to go on, and at most one more.
        self.assertRegex(footer, r"if goesOn, let onMore \{[^}]+\}[^}]*else if !early, plan\.full > plan\.minutes")

    def test_stopping_early_leads_straight_home(self):
        room = read("ElderRoomView")
        self.assertIn("guard !early else { return finish() }", between(room, "private func afterSit(", "\n    }"))
        self.assertIn("if early { finish() } else { afterTaste() }", room)
        self.assertIn("practised = reachedEnd", read("ElderWorks"))

    def test_the_clock_goes_on_after_the_chosen_length(self):
        self.assertIn("more: true, before: plan.before + plan.minutes", read("ElderRoomView"))
        self.assertIn("open ? Int(sitting.elapsed) + plan.before * 60", read("ElderPractices"))

    def test_sound_works(self):
        works = read("ElderWorks")
        self.assertIn("let preparation = listens ? 1.5 : 0.0", works)
        self.assertNotIn('"stop"', works)
        self.assertIn("ElderButtonStyle(big: true)", works)
        self.assertIn('title: listens ? ui("mindpath") : walks ? together : ui("returned")', works)
        # Two minutes of noticing never shows a clock: it would hurry the person.
        self.assertIn("note: listens || walks ? remaining : nil", works)
        self.assertIn("ring: open || !(listens || walks) ? nil", works)
        # With the voice off the work can be opened, and it asks for the sound before it starts.
        intro = between(works, "case .intro:", "case .running:")
        self.assertIn("if listens, !voice {", intro)
        self.assertIn('Button(ui("voiceon")) { ElderVoice.shared.toggle() }', intro)
        self.assertEqual(ROWS["work.notice"]["ja"], "目は、開けたまま。心がそれたと気づいたら、押す。ときどき、鐘が鳴るよ。")
        # One sound every five seconds, always, and the words before it say so. No draw decides the spacing.
        self.assertIn("if listens { beats = ElderBeats() }", works)
        self.assertNotIn("jitter", works)
        self.assertEqual(ROWS["ui.gongwork"]["ja"], "五秒ごとに、ポンと鳴る。鳴ったら、すぐ押す。おくれたら、ゴーンと鳴るよ。")
        for lang, five in {"en": "every five seconds", "es": "Cada cinco segundos", "fr": "Toutes les cinq secondes", "de": "Alle fünf Sekunden",
                           "pt-BR": "A cada cinco segundos", "ko": "오 초마다"}.items():
            self.assertIn(five, ROWS["ui.gongwork"][lang])
        self.assertEqual(ROWS["ui.eyesopen"]["ja"], "目は、開けたまま")

    def test_every_big_button_can_be_found_without_looking(self):
        self.assertIn("minHeight: big ? AstryxTokens.size.touch * 3 : AstryxTokens.size.touch", read("ElderArt"))
        self.assertIn("static let big = make(26, .title)", read("ElderArt"))

    def test_coming_back_is_one_breath_and_then_a_sit(self):
        room = read("ElderRoomView")
        back = between(room, "case .back:\n", "case .hundred where")
        self.assertIn('button: ui("last.breath")', back)
        self.assertIn("self.act = .backBreath", back)
        self.assertIn("if sits { sitOneMinute() } else { start(plan()) }", back)
        self.assertIn("record.notice()", back)
        breath = between(read("ElderDay"), "struct ElderOneBreathView", "\n}\n")
        self.assertIn("6.5", breath)
        self.assertIn('say("ui.last.inout")', breath)

    def test_every_vessel_of_the_path_is_drawn(self):
        """Seven days a bowl, a hundred a jar, three hundred a well, a thousand a river, and then the sea."""
        art = read("ElderArt")
        self.assertIn("case bowl, jar, well, river, sea", art)
        drawing = between(art, "struct Drawing: Shape", "private struct Water: Shape")
        outlines = {v: between(drawing, f"case (.{v}, .silhouette):", "            case ") for v in ("bowl", "jar", "well", "river", "sea")}
        self.assertEqual(len(set(outlines.values())), 5)
        # Every place that draws the water draws it in the vessel of that number of days.
        for name in ("ElderPractices", "ElderShare", "ElderDay"):
            for call in re.findall(r"ElderJarArt\([^\n]+", read(name)):
                self.assertIn("vessel: ", call)

    def test_the_ten_o_clock_breath_has_the_menu_and_no_refusal(self):
        """Founder, 2027-01-01: before a practice starts there is the menu at the top left, and no "not now"."""
        come = between(read("ElderDay"), "struct ElderLastBreathView", "case .breathing:")
        self.assertNotIn("notnow", come)
        self.assertIn("ElderStartBar(onMenu: onMenu)", come)
        self.assertIn("ElderLastBreathView(onMenu: openMenu,", read("ElderRoomView"))

    def test_a_hard_time_is_two_arrows_a_breath_and_a_talk(self):
        hard = between(read("ElderPractices"), "struct ElderHardView", "struct ElderLearnedView")
        order = [hard.index(x) for x in ('ui("hard.come")', 'ui("hard.arrows")', 'ui("hard.breath")')]
        self.assertEqual(order, sorted(order))
        self.assertIn("ElderOneBreathView", hard)
        self.assertIn('Button(ui("listen")) { step = .teaching }', hard)
        self.assertIn('$0.id == "night"', hard)
        self.assertEqual(ROWS["ui.hard.arrows"]["ja"], "痛みは、一本目の矢。「どうして、わたしだけ」が、二本目の矢。")

    def test_a_long_talk_ends_with_enough_and_goes_on(self):
        talks = read("ElderLongTalks")
        for name, words in {"walk": "ひとつ、くよくよに気づいたら、それで十分。", "gift": "だれかひとりに、やさしい言葉を渡したら、それで十分。",
                            "lute": "一度、肩の力をぬけたら、それで十分。", "bowl": "電話を見る前に、息をひとつ。それで十分。",
                            "drop": "小さな善いことを、ひとつ。それで十分。", "raft": "いらない物を、ひとつ置いたら、それで十分。"}.items():
            self.assertEqual(ROWS["ui.longend." + name]["ja"], words)
        self.assertIn('["walk", "gift", "lute", "bowl", "drop", "raft"]', talks)
        end = between(talks, "struct ElderLongEndView", "\n}\n")
        self.assertIn("static let wait = 12", end)
        self.assertIn('ui("longnext")', end)
        self.assertIn('ui("longstop")', end)
        # The screen may be off while walking: the next talk still begins.
        self.assertIn("ElderVoice.shared.hold()", end)
        self.assertIn("if self.goesOn { ElderVoice.shared.hold() }", talks)

    def test_a_bedtime_talk_grows_dark_and_ends_in_the_dark(self):
        self.assertIn("dim: talk.id == \"night\" ?", read("ElderLongTalks"))
        room = read("ElderRoomView")
        self.assertIn("flows: true, carries: true, darkens: true", between(room, "case .bedtime:\n", "case .lastBreath:"))
        self.assertIn("ElderDarkView(onDone: finish)", room)
        self.assertIn("static let sleep = Color(red: 0.027, green: 0.024, blue: 0.047)", read("ElderArt"))   # #07060c

    def test_the_bell_is_the_elders_and_sells_nothing(self):
        bell = read("OneTapBellView")
        self.assertNotIn("ShareLink", bell)
        self.assertNotIn("AstryxButtonStyle", bell)
        self.assertIn("ElderPanel(title: word)", bell)
        self.assertIn("ElderInk.lamp", bell)

    def test_the_new_lines_are_spoken_as_they_are_shown(self):
        # The first words of a sit go in front of the guide, and only when this language has them recorded.
        self.assertIn("ElderPath.hint(sit.kind).flatMap { ElderVoice.url($0) == nil ? nil : $0 }", read("ElderVoice"))
        self.assertIn("if let hint { ids.insert(hint, at: 0) }", read("ElderPath"))
        hard = between(read("ElderPractices"), "struct ElderHardView", "struct ElderLearnedView")
        self.assertIn(".task(id: turn) { ElderVoice.shared.say(spoken) }", hard)
        self.assertIn('ElderVoice.shared.say("ui.longend." + talk.id)', read("ElderLongTalks"))

    def test_the_sound_works_are_in_the_menu_with_the_voice_off(self):
        menu = (APP / "aniccaios/V13/MenuSheet.swift").read_text(encoding="utf-8")
        works = between(menu, "func works(", "\n    }\n")
        self.assertIn('onWork("beat")', works)
        self.assertIn('onWork("gong")', works)
        self.assertNotIn("isEnabled", works)


if __name__ == "__main__":
    unittest.main()
