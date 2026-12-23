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
                          "restorePurchases", "sleep(", "SKTestSession", "launchEnvironment["):
            self.assertNotIn(forbidden, listing)
        welcome = listing.split('let agree =', 1)[0].split('"v13-s00-continue"', 1)[1]
        readiness = (
            "welcome.waitForExistence(timeout: 30)",
            'XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists',
            "app.alerts.firstMatch.exists", "guard appeared", "!frame.isEmpty", "app.frame.contains(frame)",
            "welcome.exists && welcome.isEnabled && welcome.isHittable",
            "XCTNSPredicateExpectation(predicate: ready, object: nil)",
            "XCTWaiter.wait(for: [expectation], timeout: 30) == .completed",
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
            practice = ("practice-precepts", "practice-counters")
            for name in (*names, *practice, "unrelated"):
                path = folder / f"{uuid4()}.png"
                path.write_bytes(correct)
                images.append({"suggestedHumanReadableName": f"{name}_1_{uuid4()}.png",
                               "exportedFileName": path.name})
            (folder / "manifest.json").write_text(json.dumps([{"attachments": images}]))
            output = folder / "practice"
            subprocess.run([sys.executable, APP / "scripts/export-chat-shots.py", folder, output,
                            "--practice"], check=True)
            self.assertEqual({p.name for p in output.iterdir()}, {f"{n}.png" for n in practice})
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

    def test_only_explicit_listing_dispatch_uses_native_release(self):
        workflow = (APP.parents[2] / ".github/workflows/anicca-v13-live-capture.yml").read_text()
        self.assertIn("inputs.store_chat", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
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

            tool("xcodebuild", """if [[ $1 == test-without-building ]]; then
                [[ $TEST_RUNNER_ANICCA_LISTING_LOCALE == ja && $TEST_RUNNER_ANICCA_PRACTICE_CAPTURE == 1 ]] || exit 65
              fi""")
            tool("xcbeautify", "cat")
            tool("python3", """if [[ $1 == scripts/export-chat-shots.py ]]; then
                [[ $3 == practice/ja && $4 == --practice ]] || exit 1
                touch practice/exported
              elif [[ $1 == -c ]]; then echo test; fi""")
            result = subprocess.run(["bash", str(script), "ja", "--practice"], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((root / "practice/exported").exists())

    def test_practice_cancels_only_known_sign_in_once_on_simulator(self):
        swift = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        listing = swift.split("final class ChatListingTests: XCTestCase", 1)[1]
        self.assertEqual(listing.count("cancelPracticeSignInIfNeeded(welcome)"), 1)
        gate = listing.split("if practice {", 1)[1].split("}", 1)[0]
        self.assertIn("cancelPracticeSignInIfNeeded(welcome)", gate)
        helper = listing.split("private func cancelPracticeSignInIfNeeded", 1)[1].split("#endif", 1)[0]
        for piece in ("#if targetEnvironment(simulator)", "alerts.count == 1",
                      '"Sign in to Apple Account"', '"App Storeにサインイン"',
                      '["Cancel", "キャンセル"]', "buttons.count == 1", "cancel.isHittable",
                      "waitForNonExistence", "alerts.firstMatch.waitForExistence"):
            self.assertIn(piece, helper)
        self.assertEqual(helper.count(".tap()"), 1)
        for forbidden in ("CONTAINS", "BEGINSWITH", "print(", "debugDescription", "typeText", "Allow"):
            self.assertNotIn(forbidden, helper)

    def test_practice_retries_only_the_failed_upload_once(self):
        workflow = (APP.parents[2] / ".github/workflows/anicca-v13-live-capture.yml").read_text()
        job = workflow.split("\n  practice-ja:\n", 1)[1]
        self.assertEqual(job.count("bash scripts/capture-chat-shots.sh ja --practice"), 1)
        self.assertEqual(job.count("uses: actions/upload-artifact@v4"), 2)
        self.assertEqual(job.count("continue-on-error:"), 1)
        first, retry = job.split("      - if: steps.practice_upload.outcome == 'failure'\n")
        self.assertIn("id: practice_upload", first)
        self.assertIn("continue-on-error: true", first)
        self.assertNotIn("continue-on-error", retry)
        for step, suffix in ((first, ""), (retry, "-retry")):
            self.assertIn("name: v13-practice-ja-${{ github.run_id }}" + suffix + "\n", step)
            paths = step.split("path: |\n")[1].split("if-no-files-found: error")[0]
            self.assertEqual(paths.split(), ["apps/mobile/anicca-ios/practice/" + path for path in
                                           ("source.txt", "ja/practice-precepts.png", "ja/practice-counters.png")])
