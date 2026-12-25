#!/usr/bin/env python3
"""The Astryx check, run on real git changes: what it stops and what it lets through."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent / "gate.py"
APP = "apps/mobile/anicca-ios/aniccaios/V13/"

OLD_SCREEN = """import SwiftUI
struct Old: View {
    var body: some View {
        Text("Hello").padding(17).foregroundStyle(Color.white)
    }
}
"""
GOOD_SCREEN = """import SwiftUI
struct Good: View {
    var body: some View {
        Text("Hello")
            .font(AstryxTokens.font.body)
            .padding(AstryxTokens.space.s4)
            .foregroundStyle(AstryxTokens.color.textPrimary)
    }
}
"""
PAGE = "<html><head>{head}</head><body><p{attr}>Hello</p></body></html>\n"
LINK = '<link rel="stylesheet" href="anicca.tokens.css"><style>p{color:var(--color-text-primary);margin:var(--spacing-4) 0}</style>'
PINS = {"react-dom": "19.2.0", "@astryxdesign/core": "0.7.35"}


class Gate(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "gate@example.invalid")
        self.git("config", "user.name", "gate test")
        self.git("config", "commit.gpgsign", "false")
        self.write(APP + "Old.swift", OLD_SCREEN)
        self.write("site/old.html", PAGE.format(head="<style>p{color:#123456;margin:17px}</style>", attr=""))
        self.commit("start")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, text=True).stdout

    def write(self, path: str, text: str) -> None:
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(text)

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def gate(self, *args: str, repo: Path | None = None, **env: str) -> tuple[int, str]:
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
        done = subprocess.run([sys.executable, str(GATE), "--repo", str(repo or self.repo), *args],
                              capture_output=True, text=True, env={**clean, **env})
        return done.returncode, done.stdout + done.stderr

    def stops(self, *words: str) -> None:
        code, out = self.gate("--base", "main")
        self.assertEqual(code, 1, out)
        for word in words:
            self.assertIn(word, out)

    def passes(self, *words: str) -> None:
        code, out = self.gate("--base", "main")
        self.assertEqual(code, 0, out)
        for word in words:
            self.assertIn(word, out)

    # what it stops

    def test_new_ios_screen_without_astryx(self) -> None:
        self.write(APP + "New.swift", OLD_SCREEN.replace("Old", "New"))
        self.stops("new screen that does not use Astryx", "spacing typed by hand (.padding(17))", "color typed by hand")

    def test_new_value_in_an_old_screen(self) -> None:
        self.write(APP + "Old.swift", OLD_SCREEN.replace('Text("Hello")', 'Text("Hello").font(.system(size: 15))'))
        self.stops("Old.swift:4: text size typed by hand (.system(size:)")

    def test_new_page_without_astryx(self) -> None:
        self.write("site/new.html", PAGE.format(head="<style>p{color:#abcdef;font-size:15px;border-radius:9px}</style>", attr=""))
        self.stops("new screen that does not use Astryx", "#abcdef", "text size", "corner")

    def test_changed_value_in_an_old_page(self) -> None:
        self.write("site/old.html", PAGE.format(head="<style>p{color:#654321;margin:17px}</style>", attr=""))
        self.stops("color typed by hand (color:#654321)")

    def test_raw_button_where_the_app_has_astryx(self) -> None:
        self.write("web/package.json", json.dumps({"dependencies": PINS}))
        self.write("web/src/App.tsx", 'import {Text} from "@astryxdesign/core/Text";\nexport const App = () => <button>Go</button>;\n')
        self.stops("raw <button>", "npx astryx search")

    def test_new_react_app_without_astryx(self) -> None:
        self.write("web/package.json", json.dumps({"dependencies": {"react-dom": "19.2.0"}}))
        self.stops("new React app without @astryxdesign/core")

    def test_kind_of_screen_with_no_row_yet(self) -> None:
        self.write("android/Main.kt", "@Composable fun Main() {}\n")
        self.stops("no row in DESIGN.md yet")

    def test_ways_to_type_a_value_by_hand(self) -> None:
        for css in ("color:white", "background:linear-gradient(red, #000)", "box-shadow:0 1px 2px rgba(0,0,0,.2)",
                    "padding:2em", "margin:0 5vw", "font:16px serif", "border-radius:9px", "--brand:#58CC02"):
            with self.subTest(css):
                self.write("site/old.html", PAGE.format(head="<style>p{color:#123456;margin:17px}</style>", attr=f' style="{css}"'))
                self.stops("typed by hand")

    def test_ways_to_type_a_value_by_hand_in_swift(self) -> None:
        for code in ("Color(\n  red: 0.1, green: 0.2, blue: 0.3)", "Text(x).padding(EdgeInsets(top: 17, leading: 0, bottom: 0, trailing: 0))",
                     "x.clipShape(RoundedRectangle(cornerRadius: 9))", "Text(x).font(.custom(\"Inter\", size: 13))"):
            with self.subTest(code):
                self.write(APP + "Old.swift", OLD_SCREEN + code + "\n")
                self.stops("typed by hand")

    def test_star_rule_is_not_a_comment(self) -> None:
        self.write("site/a.css", "/* var(--color-accent) */\n* {color:var(--color-accent);margin:17px}\n")
        self.stops("site/a.css:2", "spacing")

    def test_own_variable_is_not_astryx(self) -> None:
        self.write("site/new.html", PAGE.format(head="<style>p{color:var(--color-brand)}</style>", attr=""))
        self.stops("new screen that does not use Astryx")

    def test_words_that_push_people(self) -> None:
        for number, text in enumerate(("Last chance to join", "Don’t break your streak!", "Only 3 left", "Offer ends tonight",
                                       "No thanks, I don't want to feel better", "期間限定の早割り価格", "連続記録が途切れます")):
            self.write(f"site/{number}.html", PAGE.format(head=LINK, attr="").replace("Hello", text))
        self.write("App/ja.lproj/Localizable.strings", '"a" = "お見逃しなく";\n')
        code, out = self.gate("--base", "main")
        self.assertEqual((code, out.count("words that push people")), (1, 8), out)

    def test_reason_too_short_to_mean_anything(self) -> None:
        self.write("site/old.html", PAGE.format(head="<style>p{color:#123456;margin:17px}</style>\n<!-- astryx-exception: brand -->\n<hr style='color:#f00'>", attr=""))
        self.stops("#f00")

    # what it lets through

    def test_nothing_changed(self) -> None:
        self.passes("files=0")

    def test_ios_screen_on_astryx(self) -> None:
        self.write(APP + "Good.swift", GOOD_SCREEN)
        self.passes("files=1")

    def test_page_on_astryx(self) -> None:
        self.write("site/new.html", PAGE.format(head=LINK, attr=""))
        self.passes("files=1")

    def test_react_screen_on_astryx(self) -> None:
        self.write("web/package.json", json.dumps({"dependencies": PINS}))
        self.write("web/src/App.tsx", 'import {Button} from "@astryxdesign/core/Button";\nexport const App = () => <Button label="Go" />;\n')
        self.passes("files=1")

    def test_new_words_on_an_old_line(self) -> None:
        self.write(APP + "Old.swift", OLD_SCREEN.replace("Hello", "Good morning"))
        self.passes("files=1")

    def test_old_lines_moved_to_another_file(self) -> None:
        body = OLD_SCREEN.split("\n")[3]
        self.write(APP + "Old.swift", OLD_SCREEN.replace(body, "        Moved()"))
        self.write(APP + "Moved.swift", "import SwiftUI\n// AstryxTokens.color comes next\nstruct Moved: View {\n    var body: some View {\n" + body + "\n    }\n}\n")
        self.passes("files=2")

    def test_recorded_reason(self) -> None:
        self.write(APP + "Old.swift", OLD_SCREEN.replace("    }\n}\n", "        // astryx-exception: the logo has its own fixed green\n        Logo().fill(Color.green)\n    }\n}\n"))
        self.passes("recorded reason", "the logo has its own fixed green")

    def test_recorded_reason_for_a_file(self) -> None:
        self.write(APP + "Leaf.swift", "// astryx-exception-file: hand-drawn leaf, the numbers are the drawing\n" + OLD_SCREEN.replace("Old", "Leaf"))
        self.passes("hand-drawn leaf")

    def test_words_that_only_sound_like_pushing(self) -> None:
        text = ("No need to hurry. Your trial ends on 31 December. You practiced 3 days in a row. "
                "iOSで期間限定の許可 今だけに気づく いつでもやめられます")
        self.write("site/new.html", PAGE.format(head=LINK, attr="").replace("Hello", text))
        self.write("App/ja.lproj/Localizable.strings", f'"a" = "{text}";\n')
        self.passes("files=2")

    def test_words_that_look_like_colors(self) -> None:
        self.write("site/old.html", PAGE.format(head="<style>p{color:#123456;margin:17px}</style>\n<p>See PR #803 and #1412. Note: Order #123456</p>"
                                                "\n<a href='#fee'>Fee</a><!-- color:#803803 -->", attr=""))
        self.write("site/a.css", "#add{color:var(--color-accent)}\n#face .x:hover #fee{gap:0} /* see #803, margin:17px */\n")
        self.write("web/App.tsx", 'import {Text} from "@astryxdesign/core/Text";\n'
                                  'const go = "#fee"; // see #803\nexport const A = () => <Text>Order #1234</Text>;\n')
        self.passes()

    def test_files_that_are_not_screens(self) -> None:
        self.write("server/Main.kt", "fun main() { println(1) }\n")
        self.write("web/Empty.vue", "<script>export default {}</script>\n")
        self.write("lib/package.json", json.dumps({"devDependencies": {"react-dom": "19.2.0"}}))
        self.passes()

    def test_unclosed_comment_mark_hides_nothing(self) -> None:
        self.write("site/old.html", PAGE.format(head="<style>p{color:#123456;margin:17px}</style>\n<input accept='image/*'>\n<p style='color:#abcdef'>", attr=""))
        self.stops("#abcdef")

    def test_long_line_is_fast(self) -> None:
        self.write("site/old.html", PAGE.format(head="", attr="") + "<p style='margin:0'>x</p>" * 40000)
        start = time.monotonic()
        self.passes()
        self.assertLess(time.monotonic() - start, 20)

    def test_code_that_draws_nothing(self) -> None:
        self.write(APP + "Store.swift", "import Foundation\nstruct Store { let limit = 17 }\n")
        self.write("server/index.js", "const padding = {padding: 17};\n")
        self.passes()

    # where it runs: hooks, worktrees and clones

    def test_hook_checks_only_what_is_pushed(self) -> None:
        self.git("checkout", "-qb", "work")
        self.write("notes.md", "words")
        self.commit("words")
        self.write("site/new.html", PAGE.format(head="", attr=" style='color:#abcdef'"))  # someone else's open work
        code, out = self.gate("--head", "HEAD")
        self.assertEqual(code, 0, out)
        self.commit("page")
        code, out = self.gate("--head", "HEAD")
        self.assertEqual(code, 1, out)

    def test_push_hook_in_a_worktree(self) -> None:
        here = self.repo / "design/astryx"
        shutil.copytree(GATE.parent, here, ignore=shutil.ignore_patterns("node_modules"))
        self.commit("add the check")
        hook = self.repo / ".git/hooks/pre-push"
        hook.write_text("#!/bin/sh\nexec python3 design/astryx/gate.py --head HEAD\n")
        hook.chmod(0o755)
        self.git("init", "-q", "--bare", str(self.repo / "remote.git"))
        self.git("remote", "add", "origin", str(self.repo / "remote.git"))
        self.git("push", "-q", "origin", "main")
        tree = self.repo / "tree"
        self.git("worktree", "add", "-q", "-b", "work", str(tree))
        (tree / "site/new.html").write_text(PAGE.format(head="", attr=" style='color:#abcdef'"))
        git = ["git", "-C", str(tree)]
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "page"], check=True)
        # A push from a person's machine, also when this test itself runs in GitHub Actions.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
        done = subprocess.run([*git, "push", "-q", "origin", "work"], capture_output=True, text=True, env=env)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("#abcdef", done.stdout + done.stderr)

    def test_clone_too_shallow_to_compare_is_not_a_pass(self) -> None:
        self.git("checkout", "-q", "--orphan", "other")
        self.commit("other history")
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("branch", "-qf", "main", "other")
        code, out = self.gate()
        self.assertEqual(code, 2, out)
        self.assertIn("too shallow", out)

    # inside GitHub Actions: shallow merge checkout, and pull requests from before the rule

    def pull_request(self, number: int | None) -> tuple[int, str]:
        self.git("checkout", "-qb", "work")
        self.write("site/new.html", PAGE.format(head="", attr=" style='color:#abcdef'"))
        self.commit("work")
        self.git("checkout", "-q", "main")
        self.write("README", "main moved on")
        self.commit("main moved on")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "work")
        shallow = self.repo / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth=1", f"file://{self.repo}", str(shallow)], check=True)
        event = self.repo / "event.json"
        event.write_text(json.dumps({"pull_request": {"number": number}} if number else {}))
        return self.gate(repo=shallow, GITHUB_ACTIONS="true", GITHUB_EVENT_PATH=str(event))

    def test_pull_request_opened_after_the_rule_is_stopped(self) -> None:
        code, out = self.pull_request(10**9)
        self.assertEqual(code, 1, out)
        self.assertIn("#abcdef", out)

    def test_pull_request_opened_before_the_rule_is_only_told(self) -> None:
        code, out = self.pull_request(1)
        self.assertEqual(code, 0, out)
        self.assertIn("ASTRYX_GATE_NOTICE", out)

    def test_push_to_main_is_only_told(self) -> None:
        code, out = self.pull_request(None)
        self.assertEqual(code, 0, out)
        self.assertIn("already merged", out)

    def test_cannot_run_is_not_a_pass(self) -> None:
        code, out = self.gate("--base", "no-such-revision")
        self.assertEqual(code, 2, out)


class Copies(unittest.TestCase):
    def test_token_files_that_ship_with_a_screen_match_the_theme(self) -> None:
        root = GATE.parents[2]
        source = (GATE.parent / "dist/anicca.tokens.css").read_bytes()
        self.assertEqual((root / "apps/anicca-aside/anicca.tokens.css").read_bytes(), source,
                         "run: cd design/astryx && npm run build")


if __name__ == "__main__":
    unittest.main()
