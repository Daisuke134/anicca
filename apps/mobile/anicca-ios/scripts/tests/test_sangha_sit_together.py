"""Contract and regression tests for Sit Together and Friend Streak (Buddhist edition)."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"
V13 = APP / "V13"
ELDER = V13 / "Elder"
LANGS = ("ko", "ja", "en", "es", "fr", "de", "ptBR")

PRESSURE = re.compile(
    r"\b(?:last chance|limited[- ]time|act (?:now|fast)|don['’]t miss out|hurry(?=!|,| up| before)"
    r"|(?:lose|losing|break|breaking) your streak)\b"
    r"|連続記録が(?:途切|消え|失)|お急ぎ|お見逃しなく|残りわずか",
    re.I,
)


class SanghaSitTogetherTests(unittest.TestCase):
    def test_all_sangha_files_and_supabase_migration_exist(self):
        for rel in (
            "SanghaPractice.swift",
            "SanghaStore.swift",
            "SanghaRealtimeClient.swift",
            "SanghaWords.swift",
            "SanghaView.swift",
        ):
            self.assertTrue((ELDER / rel).is_file(), f"missing {rel}")
        self.assertTrue((ROOT / "docs/sangha-supabase-migration.sql").is_file())
        self.assertTrue((ROOT / "aniccaiosTests/SanghaPracticeTests.swift").is_file())

    @staticmethod
    def _extract_t6_calls(source: str) -> list[str]:
        calls = []
        idx = 0
        marker = "L10n.t6("
        while True:
            start = source.find(marker, idx)
            if start == -1:
                break
            pos = start + len(marker)
            depth = 1
            in_str = False
            escaped = False
            while pos < len(source) and depth > 0:
                ch = source[pos]
                if in_str:
                    if escaped:
                        escaped = False
                    elif ch == "\\":
                        escaped = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                pos += 1
            calls.append(source[start + len(marker) : pos - 1])
            idx = pos
        return calls

    def test_all_words_cover_seven_locales_and_avoid_shaming_copy(self):
        words = (ELDER / "SanghaWords.swift").read_text(encoding="utf-8")
        self.assertIsNone(PRESSURE.search(words), "SanghaWords must never use streak-loss or pressure copy")
        self.assertNotIn("L10n.t(", words, "Use 7-language L10n.t6 everywhere")
        calls = self._extract_t6_calls(words)
        self.assertGreaterEqual(len(calls), 25, "Expected all Sangha copy to be localized")
        for call in calls:
            for lang in LANGS:
                self.assertIn(f"{lang}:", call, f"Missing {lang} in L10n.t6 block: {call[:60]}")

    def test_menu_wires_sangha_without_breaking_existing_friend_invite_row(self):
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        self.assertIn("ElderFriendInviteRow()", menu)
        self.assertIn('accessibilityIdentifier("v13-menu-friend")', menu)
        self.assertIn("SanghaView()", menu)
        self.assertIn('accessibilityIdentifier("v13-menu-sangha")', menu)

    def test_deep_link_routing_and_account_erasure_are_wired(self):
        root = (V13 / "V13Root.swift").read_text(encoding="utf-8")
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        tabs = (V13 / "MainTabsView.swift").read_text(encoding="utf-8")
        self.assertIn("SanghaLink.parse(url)", root)
        self.assertIn("pendingSanghaURL", root)
        self.assertIn("pendingSanghaURL", room)
        self.assertIn("openPendingSangha()", room)
        self.assertIn("guard act == nil, !showMenu, !showPlans, !plansAfterMenu", room)
        self.assertIn("SanghaView(initialURL:", room)
        self.assertIn('sanghaSuffix = ".sangha"', tabs)
        self.assertIn("defaults.removeObject(forKey: key + sanghaSuffix)", tabs)
        seven_drops = (ROOT / "scripts/tests/test_seven_drops.py").read_text(encoding="utf-8")
        self.assertIn("enum SanghaLink", seven_drops)
        self.assertIn("pendingSanghaURL", seven_drops)

    def test_realtime_client_has_no_hardcoded_secrets_and_degrades_honestly(self):
        client = (ELDER / "SanghaRealtimeClient.swift").read_text(encoding="utf-8")
        self.assertNotRegex(client, r"sb_publishable_|sb_secret_|eyJhbGciOi", "No hardcoded keys in public repo")
        self.assertIn("SUPABASE_URL", client)
        self.assertIn("SUPABASE_PUBLISHABLE_KEY", client)
        self.assertIn("realtime:sangha-sit-together", client)
        self.assertIn("phx_join", client)
        self.assertIn("presence_state", client)
        self.assertIn("presence_diff", client)
        self.assertIn(".localOnly", (ELDER / "SanghaPractice.swift").read_text(encoding="utf-8"))

    def test_sit_together_reuses_real_elder_sitting_and_practice_logging(self):
        view = (ELDER / "SanghaView.swift").read_text(encoding="utf-8")
        self.assertIn("ElderSitting(plan)", view)
        self.assertIn("ElderStage(", view)
        self.assertIn("ElderRecord.endSitting(", view)
        self.assertIn("ElderRecord.practised(.sit", view)
        self.assertIn("store.recordTogetherSit()", view)
        self.assertIn("if early {\n            onFinished(false)\n        }", view)
        self.assertIn("FriendStreakBoard.maxFriends", view)
        self.assertIn("AstryxButtonStyle(variant: .primary)", view)
        self.assertIn("AstryxSelectableStyle(", view)
        self.assertIn(".astryxField()", view)
        self.assertIn(".astryxCard()", view)


if __name__ == "__main__":
    unittest.main()
