"""Daily words: tailored, sourced, localized and safe for a lock screen."""
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios/V13"
LOCALES = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")
THEMES = ("worry", "anger", "regret", "clinging", "lonely")


class DailyWords(unittest.TestCase):
    def setUp(self):
        self.words = json.loads((V13 / "daily-words.json").read_text())
        self.swift = (V13 / "DailyWords.swift").read_text()

    def test_the_name_of_the_page_does_not_replace_the_names_of_its_buttons(self):
        page = (Path(__file__).resolve().parents[2] / "aniccaios/V13/DailyWords.swift").read_text()
        self.assertIn('.accessibilityElement(children: .contain)\n        .accessibilityIdentifier("v13-daily")', page)

    def test_empty_plan_distinguishes_the_separate_night_reminder(self):
        empty = self.swift.split("if plan?.bells.isEmpty == true {", 1)[1].split("ForEach(", 1)[0]
        copy = dict(re.findall(r'(ja|en|es|fr|de|ptBR): "([^"]+)"', empty))
        # An empty AI schedule does not turn off the separate last-call preference.
        for locale, hour, setting in [
            ("ja", "夜10時", "別"), ("en", "10 pm", "separate"),
            ("es", "22:00", "aparte"), ("fr", "22 h", "séparément"),
            ("de", "22 Uhr", "getrennt"), ("ptBR", "22h", "à parte"),
        ]:
            with self.subTest(locale=locale):
                self.assertIn(hour, copy[locale])
                self.assertIn(setting, copy[locale])

    def test_enough_words_for_a_week_without_repeats(self):
        count = Counter(word["theme"] for word in self.words)
        # One themed word, a midday question or shared word, and an evening look back each day.
        self.assertEqual(count, {**{theme: 7 for theme in THEMES}, "common": 14, "aware": 7, "review": 7})
        self.assertEqual(len({word["id"] for word in self.words}), len(self.words))
        enum = self.swift.split("enum DailyWordTheme", 1)[1].split("var id:", 1)[0]
        for theme in THEMES:
            self.assertIn(theme, enum)
        # The person picks a worry. The other groups are chosen by the time of day.
        for group in ("aware", "review", "common"):
            self.assertNotIn(group, enum)
            self.assertIn(f'"{group}"', self.swift)

    def test_evening_words_cover_all_three_practices(self):
        evening = " ".join(word["ja"] for word in self.words if word["theme"] == "review")
        for practice in ("五戒", "善い", "瞑想"):
            self.assertIn(practice, evening)
        korean = " ".join(word["ko"] for word in self.words if word["theme"] == "review")
        for practice in ("오계", "선행", "명상"):
            self.assertIn(practice, korean)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_korean_words_and_notification_use_the_selected_language(self):
        state = (V13 / "OnboardingState.swift").read_text()
        self.assertNotRegex(self.swift, r"L10n\.t6\(\s*ja:")
        self.assertIn("content.body = word.text", state)
        # The bell's own title comes from the script; without one it falls back to the elder's name.
        self.assertIn('content.title = title.isEmpty ? L10n.t("アニッチャ", "Anicca", ko: "아니짜") : title', state)
        script = json.loads((V13 / "Elder/elder-script.json").read_text(encoding="utf-8"))
        titles = [x for x in script if x["id"].startswith("ui.call.")]
        self.assertGreaterEqual(len(titles), 6)
        for title in titles:
            self.assertRegex(title["ko"], "[가-힣]", title["id"])
        self.assertIn('ko: "매일의 한마디"', self.swift)
        empty = self.swift.split("if plan?.bells.isEmpty == true {", 1)[1].split("ForEach(", 1)[0]
        self.assertRegex(empty, r'ko: "[^"]*정기[^"]*밤 10시[^"]*따로[^"]*"')
        self.assertIn('ko: text', state.split("if action == .later {", 1)[1].split("let again", 1)[0])
        ai_toggle = self.swift.split("Toggle(isOn: $lets)", 1)[1].split('accessibilityIdentifier("v13-daily-ai")', 1)
        self.assertEqual(len(ai_toggle), 2)
        self.assertIn('ko: "AI로 매일 나에게 맞는 알림 시간 정하기"', ai_toggle[0])
        self.assertIn("ElderBellList.note", ai_toggle[0])
        self.assertIn("ElderBellList.sentTo", ai_toggle[0])
        locale = (V13 / "OnboardingConfig.swift").read_text().split("enum L10n {", 1)[1].split("\n}", 1)[0]
        line = (V13 / "Elder/ElderPath.swift").read_text().split("enum ElderScript", 1)[0]
        models = self.swift[self.swift.index("struct DailyWord:"):self.swift.index("struct DailyWordPlan:")]
        bridge = state.split("private static func word(", 1)[1].split("\n    }", 1)[0]
        source = line + "\nenum L10n {" + locale + "\n}\n" + models + "\nfunc word(" + bridge + "\n}\n"
        run = subprocess.run(["swift", "-", str(V13 / "daily-words.json"), str(V13 / "Elder/elder-script.json")],
                             input=source + """
let words = try JSONDecoder().decode([DailyWord].self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
let lines = try JSONDecoder().decode([ElderLine].self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2])))
for tag in ["ko", "ko-KR", "ko_KR"] {
    L10n.lang = L10n.resolveLocale(tag)
    precondition(L10n.lang == "ko" && words.count == 63)
    precondition(words.allSatisfy { $0.text == $0.ko && !$0.text.isEmpty })
    precondition(DailyWordTheme.worry.label.contains("걱정"))
    precondition(words.first { $0.ref == "Dhp 5" }?.source == "법구경 5")
    precondition(lines.allSatisfy { word($0, theme: "bell").text == $0.ko })
}
L10n.lang = "ja"
precondition(words.allSatisfy { $0.text == $0.ja })
""", text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr[:1200])

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_a_bell_only_brings_words_the_elder_can_say(self):
        """Founder, 2027-01-01: whatever a notification opens is said aloud. A language without recordings of the 63 words
        gets recorded lines of the script instead, and never a silent one."""
        state = (V13 / "OnboardingState.swift").read_text()
        # Both the bell and its preview choose from the words that have a voice, and so does the word of the day's talk.
        self.assertIn("words.word(at: fire, calendar: calendar, seed: seed, in: spokenWords)", state)
        self.assertIn("seed: DailyWordPlan.seed(for: owner), in: ReminderPlanner.spokenWords)", self.swift)
        self.assertIn("spokenWords.first { $0.id == id } ?? ElderScript.notice(id)", state)
        path = (V13 / "Elder/ElderPath.swift").read_text()
        locale = (V13 / "OnboardingConfig.swift").read_text().split("enum L10n {", 1)[1].split("\n}", 1)[0]
        models = self.swift[self.swift.index("struct DailyWord:"):self.swift.index("struct DailyWordPlan:")]
        bridge = state.split("private static func word(", 1)[1].split("\n    }", 1)[0]
        spoken = state.split("    /// 鐘で届けてよい言葉。", 1)[1].split("\n    }\n", 1)[0].split("\n", 1)[1]
        script = path.split("enum ElderScript {", 1)[1].split("\n}\n", 1)[0]
        choose = self.swift[self.swift.index("    func word(at fire: Date"):self.swift.index("    /// 同じ日に全員が")]
        source = (path.split("enum ElderScript", 1)[0] + "\nenum L10n {" + locale + "\n}\n" + models + "\nenum ElderScript {" + script + "\n}\n"
                  + "enum Planner {\nstatic func word(" + bridge + "\n}\n" + spoken + "\n}\n}\n"
                  + "struct Plan { let theme: DailyWordTheme; let minutes: [Int]; static let eveningStart = 17 * 60\n" + choose + "}\n")
        voices = sorted(f.stem for f in (V13 / "Elder/Voice").glob("elder_*.m4a"))
        with tempfile.NamedTemporaryFile("w", suffix=".json") as names:
            json.dump(voices, names)
            names.flush()
            run = subprocess.run(["swift", "-", str(V13 / "daily-words.json"), str(V13 / "Elder/elder-script.json"), names.name],
                                 input=source + """
func data(_ n: Int) -> Data { try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[n])) }
let all = try JSONDecoder().decode([DailyWord].self, from: data(1)), lines = ElderScript.decode(data(2))
let voices = Set(try JSONDecoder().decode([String].self, from: data(3)))
var calendar = Calendar(identifier: .gregorian); calendar.timeZone = TimeZone(identifier: "Asia/Tokyo")!
for lang in ["ja", "en", "es", "fr", "de", "pt-BR", "ko"] {
    L10n.lang = lang
    func recorded(_ id: String) -> Bool { voices.contains("elder_\\(lang)_" + id.replacingOccurrences(of: ".", with: "_")) }
    let words = Planner.spoken(all, lines: lines, recorded: recorded)
    for theme in DailyWordTheme.allCases {
        for minutes in [[480], [480, 1200], [480, 750, 1020, 1200]] {
            var before = ""
            for day in 1...14 {
                for minute in minutes {
                    let fire = calendar.date(from: DateComponents(year: 2027, month: 1, day: day, hour: minute / 60, minute: minute % 60))!
                    guard let word = Plan(theme: theme, minutes: minutes).word(at: fire, calendar: calendar, seed: 5, in: words) else { fatalError("no word \\(lang)") }
                    precondition(recorded("word." + word.id) || recorded(word.id), "silent \\(lang) \\(word.id)")
                    precondition(word.text != before, "twice in a row \\(lang) \\(word.id)")
                    before = word.text
                    // Opening it finds the recording again from the text of the notification.
                    if !recorded("word." + word.id) {
                        let key = lines.values.first { ElderScript.isCall($0.id) && $0.text == word.text }?.id
                        precondition(key == word.id && ElderScript.opening(key, word: word.text, in: lines, recorded: recorded).id == word.id)
                    }
                }
            }
        }
    }
    // Once the 63 are recorded in a language, they are what the bell brings.
    precondition(Planner.spoken(all, lines: lines) { _ in true } == all)
}
""", text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr[:1600])

    def test_every_language_has_its_recordings(self):
        # One recording switches a language from the short calls to the daily words, and only recorded words ring.
        # Four takes did not pass the listening check, so those four words stay silent until they are made again.
        left_out = {"de": {"clinging-2"}, "ja": {"common-8"}, "ko": {"common-3"}, "pt-BR": {"lonely-6"}}
        ids = {word["id"] for word in self.words}
        for locale in LOCALES:
            start = f"elder_{locale}_word_"
            made = {f.stem.removeprefix(start) for f in (V13 / "Elder/Voice").glob(start + "*.m4a")}
            self.assertEqual(ids - made, left_out.get(locale, set()), locale)
            self.assertFalse(made - ids, locale)

    def test_every_word_is_complete_and_short_in_each_language(self):
        for locale in LOCALES:
            texts = [word[locale] for word in self.words]
            self.assertEqual(len(set(texts)), len(texts), locale)
            for word in self.words:
                with self.subTest(word=word["id"], locale=locale):
                    self.assertTrue(0 < len(word[locale]) <= (32 if locale == "ja" else 70))
                    if locale != "ja":
                        self.assertNotRegex(word[locale], r"[ぁ-んァ-ヶ一-龠]")

    def test_every_bell_call_and_renewal_notice_fits_the_banner(self):
        """An iPhone banner shows two lines. The founder saw a longer text cut off with "…" on 2026-12-27."""
        rows = {row["id"]: row for row in json.loads((V13 / "Elder/elder-script.json").read_text())}
        path = (V13 / "Elder/ElderPath.swift").read_text()
        ids = set(re.findall(r'"((?:bell|away|home)\.[a-z0-9]+)"', path)) | {"offer.ending", "offer.renew", "last", "seat"}
        away = path.split("static let away:", 1)[1].split("static let bellDays", 1)[0]
        ids.update(re.findall(r'\(\d+,\s*"([^"]+)"', away))
        self.assertIn("gone.3", ids)
        self.assertGreaterEqual(len(ids), 11)
        # Today's menu: a sermon's first line in the morning, a question about it in the evening.
        sermons = {key.split(".")[1] for key in rows if key.startswith("sermon.")}
        ids.update([f"sermon.{name}.1" for name in sermons] + [f"recall.{name}" for name in sermons])
        for key in ids:
            row = rows.get("ui.push." + key) or rows[key]
            for locale in LOCALES:
                with self.subTest(line=key, locale=locale):
                    self.assertTrue(0 < len(row[locale]) <= (32 if locale == "ja" else 70), row[locale])
        for path in ("V13/OnboardingState.swift", "Onboarding/PaywallIntroSteps.swift"):
            source = (APP / "aniccaios" / path).read_text()
            for body in re.findall(r"content\.body = (.+)", source):
                self.assertTrue("ElderScript.notice(" in body or body == "word.text", body)
        self.assertNotIn("ElderScript.lines[", (V13 / "OnboardingState.swift").read_text())

    def test_the_last_call_neither_hurries_nor_speaks_of_losing(self):
        rows = [next(r for r in json.loads((V13 / "Elder/elder-script.json").read_text()) if r["id"] == "ui.push.last")]
        rows += json.loads((V13 / "Elder/last-call.json").read_text())
        for row in rows:
            with self.subTest(line=row["id"]):
                self.assertNotRegex(row["ja"], r"失|なくな|途切|切れ|消え|まだ間に合|急|今すぐ|連続|日目|！")
                self.assertNotRegex(row["en"], r"(?i)streak|lose|lost|miss|hurry|last chance|before it|row|!")

    def test_the_elder_decides_and_nothing_is_left_to_choose(self):
        self.assertNotIn("v13-daily-theme-", self.swift)
        self.assertNotIn("elder-times-self", self.swift)
        # Only someone who set times in an older version still sees the switch that hands them over.
        self.assertIn("byHand = saved?.own != nil", self.swift)
        self.assertLess(self.swift.index("if byHand {"), self.swift.index('accessibilityIdentifier("v13-daily-auto")'))
        # Data goes to AI companies only after a yes, and a no is not asked again every day.
        self.assertIn("record.remember { $0.lots = false }", self.swift)

    def test_times_kept_from_an_older_version_stay_between_five_and_half_past_nine(self):
        self.assertIn("in: pickable(index), displayedComponents: .hourAndMinute", self.swift)
        self.assertIn("minutes = ElderPath.move(index,", self.swift)
        # A time saved by an older version is shown and saved as it is.
        self.assertIn("_minutes = State(initialValue: plan.minutes)", self.swift)
        menu = (V13 / "MenuSheet.swift").read_text()
        self.assertIn('accessibilityIdentifier("v13-menu-last-call")', menu)

    def test_times_chosen_by_hand_stay_and_are_never_sent(self):
        self.assertIn("var own: [Int]? { auto == true ? nil : minutes }", self.swift)
        self.assertIn("ElderPath.minutes(chosen: saved?.own,", self.swift)
        self.assertIn('accessibilityIdentifier("v13-daily-auto")', self.swift)
        replace = (V13 / "OnboardingState.swift").read_text().split("private static func replace(", 1)[1]
        self.assertIn("let elder = saved?.own == nil ? ElderPath.bells(", replace)
        # A theme picked by hand stays on the device too: its words are reported only as "theme".
        self.assertIn('text: line.theme == saved?.theme.rawValue ? "theme" : line.id', replace)

    def test_every_word_names_the_teaching_it_is_based_on(self):
        for word in self.words:
            self.assertRegex(word["ref"], r"^(Dhp|MN|SN|AN|DN|Snp|Iti) \d+(\.\d+)?$")
        for collection in {word["ref"].split()[0] for word in self.words}:
            self.assertIn(f'"{collection}": "', self.swift)

    def test_no_promise_pressure_or_claim_of_quoting(self):
        for word in self.words:
            with self.subTest(word=word["id"]):
                self.assertNotRegex(word["ja"], r"ブッダは言|必ず|絶対|治|しなければ|すべき|連続")
                self.assertNotRegex(word["en"], r"(?i)buddha said|guarantee|cure|must |streak|don't miss")

    def test_person_chooses_and_can_stop(self):
        menu = (V13 / "MenuSheet.swift").read_text()
        self.assertIn('accessibilityIdentifier("v13-menu-daily")', menu)
        self.assertIn('accessibilityIdentifier("v13-menu-proactive")', menu)
        save = self.swift.split("private func save() async", 1)[1].split("\n    }", 1)[0]
        self.assertLess(save.index("plan.save(for: owner)"), save.index("requestAuthorizationIfNeeded()"))
        self.assertLess(save.index("guard granted"), save.index("scheduleNextDays()"))

    def test_chat_never_asks_the_person_to_choose(self):
        chat = (V13 / "ChatView.swift").read_text()
        self.assertNotIn("DailyWordsInvite", chat + self.swift)
        self.assertNotIn("DailyWordsView", chat)


class CrisisHelp(unittest.TestCase):
    def test_help_is_on_device_and_never_behind_the_free_limit(self):
        chat = (V13 / "ChatView.swift").read_text()
        crisis = (V13 / "CrisisSupport.swift").read_text()
        self.assertNotRegex(crisis, r"URLSession|UserDefaults|Analytics")
        send = chat.split("private func send(editor:", 1)[1].split("private func submit(", 1)[0]
        self.assertLess(send.index("CrisisSupport.matches(text)"), send.index("quotaReached()"))
        self.assertIn("if !urgent { quotaCount() }", send)
        self.assertLess(send.index("crisisMessageID = turn.id"), send.index("submit(turn)"))
        for number in ("0120-279-338", "0120-061-338", '"988"', "116 123"):
            self.assertIn(number, crisis)


if __name__ == "__main__":
    unittest.main()
