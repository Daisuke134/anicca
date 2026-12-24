"""Offline contracts for the manual, fresh-install listing capture."""
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]


class ChatShots(unittest.TestCase):
    def test_fresh_guest_captures_one_reply_without_call_entry(self):
        swift = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        self.assertIn("final class ChatListingTests: XCTestCase", swift)
        listing = swift.split("final class ChatListingTests: XCTestCase", 1)[1]
        self.assertIn("func testNewChat()", listing)
        self.assertIn('"ANICCA_LISTING_LOCALE"', listing)
        self.assertIn("XCUIScreen.main.screenshot().pngRepresentation", listing)
        self.assertIn(".keepAlways", listing)
        for locale in ("ja", "en", "es", "fr", "de", "pt-BR"):
            self.assertIn(f'"{locale}"', listing)
        for marker in ("v13-s00-continue", "v13-consent-agree", "v13-chat-first-message",
                       "v13-chat-input", "v13-chat-reply", "v13-chat-retry", "v13-chat-offline",
                       "v13-chat-typing", "v13-chat-limit"):
            self.assertIn(f'"{marker}"', listing)
        for forbidden in ("ANICCA_DIAGNOSTIC_INTAKE", "UITESTING", "addUIInterruptionMonitor",
                          "restorePurchases", "sleep(", "SKTestSession"):
            self.assertNotIn(forbidden, listing)
        welcome = listing.split('let agree =', 1)[0].split('let welcome = app.buttons["v13-s00-continue"]', 1)[1]
        readiness = (
            "welcome.waitForExistence(timeout: 30)",
            'XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists',
            "app.alerts.firstMatch.exists", "guard appeared", "!frame.isEmpty", "app.frame.contains(frame)",
            "welcome.exists && welcome.isEnabled && welcome.isHittable",
            "XCTNSPredicateExpectation(predicate: ready, object: nil)",
            "XCTWaiter.wait(for: [expectation], timeout: 30) == .completed, alertsClear()",
            "welcome.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()",
        )
        self.assertEqual(welcome.count("timeout:"), 2)
        self.assertEqual(sum("return XCTFail(" in line for line in welcome.splitlines()), 5)
        for forbidden in ("screenshot(", "debugDescription", "print(", "\\("):
            self.assertNotIn(forbidden, welcome)
        steps = [welcome.index(step) for step in readiness]
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(welcome.count(".tap()"), 1)
        self.assertEqual(listing.count('"v13-chat-send"'), 1)
        self.assertEqual(listing.count("tap(send)"), 1)
        wait = "guard replies.firstMatch.waitForExistence(timeout: 45) else {"
        self.assertTrue(wait in listing)
        failure = listing.split(wait, 1)[1].split("XCTAssertEqual(sent.count, 1)", 1)[0]
        for marker in ("app.alerts", "v13-chat-retry", "v13-chat-offline", "v13-chat-typing",
                       "v13-chat-limit", "既読・いまは見守ります"):
            self.assertIn(marker, failure)
        self.assertEqual(sum("return XCTFail(" in line for line in failure.splitlines()), 6)
        for forbidden in ("tap(", "waitFor", "capture(", "print(", "\\("):
            self.assertNotIn(forbidden, failure)
        capture = listing.split("func capture(", 1)[1].split("XCUIScreen.main", 1)[0]
        self.assertIn('XCTAssertFalse(element("v13-voice-call").exists)', capture)
        self.assertNotIn('v13-duet-', listing)
        markers = ['capture("15-chat-landing")', '"v13-chat-send"', 'capture("16b-chat-reply")',
                   'tap(app.buttons["v13-menu-button"])', 'tap(app.buttons["v13-menu-close"])',
                   'tap(app.buttons["v13-gift"])', 'element("v13-growth-share").waitForExistence']
        positions = [listing.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))

    def test_listing_cancels_only_known_simulator_sign_in_before_polling(self):
        listing = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text().split("final class ChatListingTests", 1)[1]
        self.assertEqual(listing.count('cancelListingSignInIfNeeded(app, strictQA: mode == "no-send")'), 1)
        self.assertLess(listing.index('cancelListingSignInIfNeeded(app, strictQA: mode == "no-send")' ), listing.index("welcome.waitForExistence"))
        helper = listing.split("private func cancelListingSignInIfNeeded", 1)[1].split("#endif", 1)[0]
        for piece in ("#if targetEnvironment(simulator)", "alerts.count == 1", "!app.alerts.firstMatch.exists",
                      '"Sign in to Apple Account"', '"App Storeにサインイン"', 'format: "label IN %@"',
                      '["Cancel", "キャンセル"]', "signIn.buttons.matching", "buttons.count == 1",
                      "cancel.isHittable", "cancel.tap()", "signIn.waitForNonExistence",
                      "!alerts.firstMatch.waitForExistence"):
            self.assertIn(piece, helper)
        self.assertNotIn(".containing(", helper)
        self.assertIn("var signIn = alerts.matching(title).firstMatch", helper)
        self.assertLess(helper.index("guard signIn.exists else"), helper.index("signIn.buttons.matching"))
        self.assertEqual(helper.count(".tap()"), 1)
        self.assertIn("guard alertsClear()", listing.split("tap(composer)", 1)[1].split("composer.typeText", 1)[0])
        for forbidden in ("while ", "print(", "debugDescription", "CONTAINS", "Allow"):
            self.assertNotIn(forbidden, helper)

    def test_diagnostic_only_uses_fixed_categories_and_no_tap(self):
        listing = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        diag = listing.split("private func diagnoseUnexpectedListingAlert", 1)[1].split("func testNewChat", 1)[0]
        self.assertIn("Diagnostic category: unrecognized system alert; no action.", diag)
        helper = listing.split("private func cancelListingSignInIfNeeded", 1)[1].split("private func diagnoseUnexpectedListingAlert", 1)[0]
        self.assertIn("titles.contains(firstLine)", helper)
        self.assertIn('firstLine + "\\n"', helper)
        self.assertIn("signIn.buttons.count == 2, buttons.count == 1, login.count == 1", helper)
        self.assertIn("unknown title with sign-in pair; no action.", diag)
        self.assertEqual(diag.count("return XCTFail("), 12)
        for forbidden in ("tap(", "screenshot(", "debugDescription", "print(", "XCTAttachment(", "\\("):
            self.assertNotIn(forbidden, diag)
        src = listing.split("func testNewChat", 1)[1]
        self.assertIn('if mode == "reply" {', src)
        self.assertIn('if mode == "no-send" {', src)
        self.assertIn('app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-gallery-no-manager"', src)
        self.assertIn('capture("17b-practice-detail")', src)
        self.assertIn('capture("17-reflection")', src)
        self.assertIn('capture("18-menu")', src)
        self.assertIn('capture("19-share")', src)
        self.assertNotIn('tap(element("v13-growth-share"))', src)

    def test_listing_guards_each_png_and_scrolls_only_if_needed(self):
        listing = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text().split("final class ChatListingTests", 1)[1]
        capture = listing.split("func capture(", 1)[1].split("let welcome =", 1)[0]
        self.assertEqual(capture.count("guard alertsClear() else"), 2)
        before, after = capture.split("XCUIScreen.main.screenshot()", 1)
        self.assertIn("guard alertsClear() else", before)
        self.assertLess(after.index("guard alertsClear() else"), after.index("XCTAttachment("))
        clear = listing.split("func alertsClear()", 1)[1].split("}", 1)[0]
        self.assertIn('!XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists', clear)
        self.assertIn("!app.alerts.firstMatch.exists", clear)
        consent = listing.split("let agree =", 1)[1].split("let composer =", 1)[0]
        self.assertEqual(consent.count("swipeUp()"), 1)
        steps = ["agree.label, copy.agree", "guard alertsClear()", "if !agree.isHittable", "swipeUp()",
                 "agree.wait(for: \\.isHittable, toEqual: true", "agree.tap()"]
        positions = [consent.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))

    def test_recover_only_named_native_pngs(self):
        import json
        import struct
        import subprocess
        import sys
        import tempfile
        import zlib
        from uuid import uuid4

        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

        def png(width):
            hdr = struct.pack(">IIBBBBB", width, 2796, 8, 0, 0, 0, 0)
            data = zlib.compress(bytes((width + 1) * 2796))
            return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr) + chunk(b"IDAT", data) + chunk(b"IEND", b"")

        names = ("15-chat-landing", "16b-chat-reply")
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base)
            images = []
            correct = png(1290)
            for name in (*names, "unrelated"):
                path = folder / f"{uuid4()}.png"
                path.write_bytes(correct)
                images.append({"suggestedHumanReadableName": f"{name}_1_{uuid4()}.png",
                               "exportedFileName": path.name})
            cases = {"valid": images, "missing": images[1:], "duplicate": images + images[:1],
                     "escape": [dict(images[0], exportedFileName="../outside"), images[1]],
                     "wrong": images}
            for case, assets in cases.items():
                with self.subTest(case=case):
                    if case == "wrong":
                        (folder / images[1]["exportedFileName"]).write_bytes(png(1289))
                    (folder / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
                    out = folder / case
                    run = subprocess.run([sys.executable, APP / "scripts/export-chat-shots.py", folder, out],
                                         capture_output=True, text=True)
                    if case == "valid":
                        self.assertEqual(run.returncode, 0, run.stderr)
                        self.assertEqual(sorted(p.name for p in out.iterdir()), [f"{n}.png" for n in names])
                        self.assertEqual((out / f"{names[0]}.png").read_bytes(), correct)
                    else:
                        self.assertNotEqual(run.returncode, 0)
                        self.assertFalse(out.exists())

    def test_no_send_exports_all_five_without_reply(self):
        import json
        import struct
        import subprocess
        import sys
        import tempfile
        from uuid import uuid4
        names = ("15-chat-landing", "17-reflection", "17b-practice-detail", "18-menu", "19-share")
        # Exporter validates the original PNG header; this synthetic fixture is not UI.
        header = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796)
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base)
            assets = []
            for n in (*names, "16b-chat-reply"):
                fp = folder / f"{uuid4()}.png"
                fp.write_bytes(header)
                assets.append({"suggestedHumanReadableName": f"{n}_1_{uuid4()}.png",
                               "exportedFileName": fp.name})
            for case, selected in (("valid", assets), ("missing", assets[1:]), ("duplicate", assets + assets[:1])):
                (folder / "manifest.json").write_text(json.dumps([{"attachments": selected}]))
                out = folder / case
                proc = subprocess.run([sys.executable, APP / "scripts/export-chat-shots.py",
                                       folder, out, "no-send"], capture_output=True)
                self.assertEqual(proc.returncode == 0, case == "valid")
                if case == "valid":
                    self.assertEqual(sorted(x.name for x in out.iterdir()), sorted(n + ".png" for n in names))
                else:
                    self.assertFalse(out.exists())

    def test_only_explicit_listing_dispatch_uses_native_release(self):
        workflow = (APP.parents[2] / ".github/workflows/anicca-v13-live-capture.yml").read_text()
        self.assertIn("inputs.store_chat", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("refs/tags/r02-qa-gallery-1.12.8-202612241450-ja-r3", workflow)
        self.assertIn("807a6f920844294cd56993d02ec32c3cadc89eabccc3d708a8cae1d2655fa668", workflow)
        self.assertIn('test "$LISTING_LANG" = ja', workflow)
        self.assertIn("&& 'no-send' || 'reply'", workflow)
        inputs, jobs = workflow.split("\njobs:", 1)
        self.assertRegex(inputs, r"(?m)^      store_intel:\n(?:        [^\n]+\n)*"
                                 r"        type: boolean\n        default: false$")
        diagnostic, listing = jobs.split("\n  store-chat:", 1)
        self.assertIn("runs-on: macos-15-intel", diagnostic)
        self.assertIn("runs-on: ${{ inputs.store_intel && 'macos-15-intel' || 'macos-15' }}", listing)
        script = (APP / "scripts/capture-chat-shots.sh").read_text()
        for piece in ("-configuration Release", "-testPlan OnboardingTap", "build-for-testing",
                      "test-without-building", "iPhone-15-Pro-Max", "TEST_RUNNER_ANICCA_LISTING_LOCALE",
                      "ChatListingTests/testNewChat", "verify-onboarding-result.py",
                      "xcresulttool export attachments", "export-chat-shots.py"):
            self.assertIn(piece, script)
        self.assertNotIn("recordVideo", script)
        self.assertNotIn("retry-tests-on-failure", script)

    def test_selected_locales_preserve_failure_and_hide_diagnostics(self):
        import os
        import shutil
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "scripts").mkdir()
            script = root / "scripts/capture-chat-shots.sh"
            shutil.copyfile(APP / "scripts" / script.name, script)
            env = dict(os.environ, RUNNER_TEMP=folder, PATH=folder + os.pathsep + os.environ["PATH"])

            def tool(name, body):
                path = root / name
                path.write_text("#!/bin/bash\n" + body)
                path.chmod(0o755)

            def run(languages):
                return subprocess.run(["bash", str(script), languages], env=env,
                                      capture_output=True, text=True)

            tool("git", "echo revision")
            tool("xcrun", """echo 'sensitive device details' >&2
              if [[ $2 == bootstatus && $3 == Listing-de ]]; then exit 17; fi
              case "$2" in
              bootstatus|status_bar|shutdown) echo 'sensitive device details' ;;
              list) echo '{"runtimes":[{"name":"iOS","identifier":"test"}]}' ;;
              create) echo "$3" >> devices; echo "$3" ;;
              delete) echo "$3" >> cleanup ;;
              esac""")
            tool("xcodebuild", """echo "$1" >> commands
                if [[ $1 == test-without-building ]]; then
                  if [[ $TEST_RUNNER_ANICCA_LISTING_LOCALE == ja ]]; then
                    echo 'sensitive failure without a source location' >&2
                    exit 70
                  fi
                  echo '/Tests/ScreenshotTests.swift:141: error: -[aniccaiosUITests.ChatListingTests testNewChat] : XCTAssertTrue failed - sensitive' >&2
                  exit 65
                fi""")
            if not shutil.which("xcbeautify"):  # The Linux contract job has no Xcode.
                tool("xcbeautify", """grep -q ScreenshotTests.swift || exit 0
                    echo '::error file=/Tests/ScreenshotTests.swift,line=141::sensitive'""")
            for invalid in ("", "en,", ",ja", "de,,es", "de,fr,de", "en,other", "ja\nfr"):
                self.assertEqual(run(invalid).returncode, 2, invalid)
            self.assertFalse((root / "commands").exists())
            result = run("en,ja,de,es,fr")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual((root / "commands").read_text().splitlines(),
                             ["build-for-testing"] + ["test-without-building"] * 4)
            devices = ["Listing-en", "Listing-ja", "Listing-de", "Listing-es", "Listing-fr"]
            for log in ("devices", "cleanup"):
                self.assertEqual((root / log).read_text().splitlines(), devices)
            self.assertNotIn("sensitive", result.stdout + result.stderr)
            self.assertNotIn("Listing assertion (ja)", result.stdout)
            self.assertIn("Listing (ja) stage=test exit=70 xcodebuild=70 xcbeautify=0 sed=0", result.stdout)
            self.assertIn("Listing (de) stage=bootstatus exit=17", result.stdout)
            self.assertIn("ScreenshotTests.swift,line=141::", result.stdout)
            for lang in ("en", "es", "fr"):
                self.assertIn(f"Listing assertion ({lang})", result.stdout)
            self.assertEqual([p.name for p in (root / "listing").iterdir()], ["source.txt"])
