"""On a new offline simulator only, tap two real local notifications and check their voices."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys


def verify(rows, visible, words, lang):
    if len(rows) != 2 or len(visible) != 2 or len({r["word"] for r in rows}) != 2:
        raise ValueError("Two distinct daily words required")
    for r, shown in zip(rows, visible):
        key = r["word"]
        if (not shown or shown != r["body"] or shown != words.get(key)
                or r["opened"] != key or r["file"] != f"elder_{lang}_word_{key}.m4a"
                or r["playing"] is not True or not 0 < r["volume"] <= 1
                or not math.isfinite(r["elapsed"]) or r["elapsed"] < 0.25):
            raise ValueError(f"{lang} {key}: tap, words and playback must all agree")


def once(src, before, after):
    if src.count(before) != 1:
        raise ValueError("Recheck this version of the offline walk: " + before[:60])
    return src.replace(before, after)


OBSERVER = r'''
#if ELDER_SCENES && targetEnvironment(simulator)
import UserNotifications
@MainActor enum DailyBellProof {
    static var started = false
    static var selected: [String: String] = [:]
    static var opened: String?
    static var rows: [[String: Any]] = []
    static let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    static func report(_ phase: String) {
        let trace = folder.appendingPathComponent("bell-phase.txt")
        let before = (try? String(contentsOf: trace, encoding: .utf8)) ?? ""
        try? (before + "\(Int(Date().timeIntervalSince1970)) " + phase + "\n").write(to: trace, atomically: true, encoding: .utf8)
    }
    static func delivered(_ identifier: String) {
        if let word = selected[identifier] { report("foreground delivered " + word) }
    }
    static func queue() {
        guard !started else { return }
        started = true
        report("room open")
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 7_000_000_000)
            guard let owner = DecisionRecorder.shared.account() else { report("no local owner"); return }
            DailyWordPlan(theme: .any, minutes: [720, 900], auto: false).save(for: owner)
            ReminderPlanner.scheduleNextDays()
            try? await Task.sleep(nanoseconds: 4_000_000_000)
            let center = UNUserNotificationCenter.current()
            let pending = await center.pendingNotificationRequests()
            for req in pending.sorted(by: { $0.content.body < $1.content.body }) {
                guard ReminderPlanner.isMine(req.identifier),
                      (req.content.userInfo[ReminderPlanner.workKey] as? String) == ElderCall.Work.aware.rawValue,
                      let word = DailyWord.all.first(where: { $0.text == req.content.body }),
                      ElderVoice.url("word." + word.id) != nil,
                      !selected.values.contains(word.id) else { continue }
                // Keep the actual ID, body, title, work and permission. Advance only the delivery time.
                let trigger = UNTimeIntervalNotificationTrigger(timeInterval: selected.isEmpty ? 12 : 39, repeats: false)
                let soon = UNNotificationRequest(identifier: req.identifier, content: req.content, trigger: trigger)
                do { try await center.add(soon) } catch { report("reschedule failed"); return }
                selected[req.identifier] = word.id
                if selected.count == 2 { break }
            }
            let policy = await center.notificationSettings()
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            let scheduled = await center.pendingNotificationRequests()
            let live = scheduled.filter { selected[$0.identifier] != nil && $0.trigger is UNTimeIntervalNotificationTrigger }
            report("pending \(pending.count), selected \(selected.count), short triggers \(live.count), permission \(policy.authorizationStatus.rawValue), alert \(policy.alertSetting.rawValue)")
            // Record whether the two *actual* requests remain advanced, were replaced or were delivered.
            for wait: UInt64 in [18, 29] {
                try? await Task.sleep(nanoseconds: wait * 1_000_000_000)
                if selected.isEmpty { break }
                let waiting = await center.pendingNotificationRequests()
                let delivered = await center.deliveredNotifications()
                let scheduled = waiting.filter { selected[$0.identifier] != nil }
                let soon = scheduled.filter { $0.trigger is UNTimeIntervalNotificationTrigger }
                let seen = delivered.filter { selected[$0.request.identifier] != nil }
                report("not tapped \(selected.count), pending \(scheduled.count), short \(soon.count), in center \(seen.count)")
            }
        }
    }
    static func tapped(_ identifier: String, body: String) {
        guard let id = selected.removeValue(forKey: identifier),
              DailyWord.all.contains(where: { $0.id == id && $0.text == body }) else {
            report("unexpected notification"); return
        }
        opened = id
        report("opened " + id)
    }
    static func observe(_ id: String, text: String, player: AVAudioPlayer) {
        guard let tap = opened, id.hasPrefix("word."), let file = player.url else { return }
        opened = nil
        let start = player.currentTime
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 800_000_000)
            rows.append(["word": String(id.dropFirst(5)), "opened": tap, "body": text,
                         "file": file.lastPathComponent, "playing": player.isPlaying,
                         "volume": player.volume, "elapsed": player.currentTime - start])
            do {
                try Data(contentsOf: file).write(to: folder.appendingPathComponent(file.lastPathComponent))
                try JSONSerialization.data(withJSONObject: rows).write(to: folder.appendingPathComponent("bell.json"))
                report("observed \(rows.count)")
            } catch { report("cannot save the playback receipt") }
        }
    }
}
#endif
'''

PERMISSION = r'''_ = wait("elder-notnow", 60)
        wait("elder-next").tap()
        let board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let allow = board.alerts.buttons.matching(NSPredicate(format: "label IN %@",
            ["Allow", "許可", "許可する"] as NSArray)).firstMatch
        guard allow.waitForExistence(timeout: 20) else { return XCTFail("Missing notification permission") }
        allow.tap()'''

TAP = r'''
        var previous = ""
        for number in 1...2 {
            let banner = springboard.descendants(matching: .any).matching(NSPredicate(
                format: "identifier IN %@", ["NotificationShortLookView", "NotificationLongLookView",
                    "NotificationBanner", "Banner"] as NSArray)).firstMatch
            guard banner.waitForExistence(timeout: 65) else {
                let tree = XCTAttachment(string: springboard.debugDescription)
                tree.name = "no-banner"
                tree.lifetime = .keepAlways
                add(tree)
                return XCTFail("The local notification did not arrive")
            }
            shot("0\(number)-banner")
            banner.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.5)).tap()
            let shown = app.staticTexts.matching(NSPredicate(format: "identifier == 'elder-words' AND label != %@", previous)).firstMatch
            XCTAssertTrue(element("elder-asked-aware").waitForExistence(timeout: 10))
            XCTAssertTrue(shown.waitForExistence(timeout: 10))
            previous = shown.label
            let words = XCTAttachment(string: previous)
            words.name = "visible-\(number)"
            words.lifetime = .keepAlways
            add(words)
            RunLoop.current.run(until: Date().addingTimeInterval(2))
            shot("0\(number)-spoken")
            XCTAssertTrue(banner.waitForNonExistence(timeout: 10))
        }
'''

def prepare(root):
    # Accept only the disposable copy the existing offline runner makes.
    if (root.name != "source" or not root.parent.name.startswith("offline-screens.")
            or root.resolve() == Path.cwd() or root.is_symlink()):
        raise ValueError("Expected an offline simulator copy")
    def insert(path, marker, extra):
        p = root / path
        p.write_text(once(p.read_text(), marker, marker + extra))
    folder = "aniccaios/V13/Elder/"
    # Arriving in the room rebuilds the whole plan. Never advance the earlier onboarding requests.
    insert(folder + "ElderRoomView.swift", "arrive(scenePhase)\n            countScene()",
           "\n            DailyBellProof.queue()")
    insert("aniccaios/AppDelegate.swift", "\n            recordDeliveredNotification(notification)\n            NotificationScheduler.shared.recordDeliveredTemplate(\n                NotificationScheduler.shared.templateId(for: notification.request.content)\n            )",
           "\n            DailyBellProof.delivered(notification.request.identifier)")
    insert("aniccaios/AppDelegate.swift", "ReminderPlanner.openedID = id",
           "\n                        DailyBellProof.tapped(id, body: alertBody)")
    voice = root / folder / "ElderVoice.swift"
    voice.write_text(once(voice.read_text(), "start(sound)\n        speaking = true",
                          "start(sound)\n        DailyBellProof.observe(id, text: text, player: sound)\n        speaking = true") + OBSERVER)
    ui = root / "aniccaiosUITests/ScreenshotTests.swift"
    src = once(ui.read_text(), 'press(wait("elder-notnow", 60))', PERMISSION)
    start = src.index('        shot("05-home"')
    end = src.index('\n    }', start)
    ui.write_text(src[:start] + TAP + src[end:])

def collect(container, run, out, lang):
    out.mkdir(parents=True, exist_ok=True)
    docs = container / "Documents"
    phase = docs / "bell-phase.txt"
    if phase.exists():
        (out / phase.name).write_bytes(phase.read_bytes())
        print("Daily bell", lang, phase.read_text(), flush=True)
    visible = {}
    for case in json.loads((run / "manifest.json").read_text()):
        for entry in case.get("attachments", []):
            name = entry.get("suggestedHumanReadableName") or ""
            match = re.match(r"^(visible-[12]|0[12]-(?:banner|spoken)|failure-screen|no-banner)[_.]", name)
            if not match:
                continue
            filename = entry["exportedFileName"]
            path = run / filename
            if path.name != filename or not path.is_file() or path.is_symlink():
                raise ValueError("Unexpected attachment")
            stem = match[1]
            if stem.startswith("visible-"):
                visible[stem] = path.read_text().strip()
            elif stem == "no-banner":
                # Only the view identifiers of the fresh simulator are needed for diagnosis.
                ids = sorted(set(re.findall(r"identifier: '([-a-zA-Z0-9.]+)'", path.read_text())))
                (out / "view-ids.json").write_text(json.dumps(ids))
            elif path.suffix.lower() == ".png":
                (out / f"{stem}.png").write_bytes(path.read_bytes())
    if not (docs / "bell.json").is_file():
        raise ValueError(f"{lang}: no tap/playback receipt, last phase: " +
                         (phase.read_text() if phase.is_file() else "room not reached"))
    rows = json.loads((docs / "bell.json").read_text())
    elder = Path("aniccaios/V13")
    words = {w["id"]: w[lang] for w in json.loads((elder / "daily-words.json").read_text())}
    ordered = [visible[f"visible-{n}"] for n in (1, 2)]
    verify(rows, ordered, words, lang)
    for row in rows:
        name = row["file"]
        clip = (docs / name).read_bytes()
        if not clip or clip != (elder / "Elder/Voice" / name).read_bytes():
            raise ValueError("Not the checked-in audio")
        (out / name).write_bytes(clip)
    if not all((out / f"0{n}-{scene}.png").is_file() for n in (1, 2) for scene in ("banner", "spoken")):
        raise ValueError("Missing visual proof")
    (out / "proof.json").write_text(json.dumps(dict(visible=ordered, playback=rows), ensure_ascii=False, indent=2))


def run_script():
    # Reuse the same isolated SDK settings, build, new simulator, and teardown as the full walk.
    path = "scripts/capture-offline-screens.sh"
    src = Path(path).read_text()
    src = once(src, "test_args=(-project", 'python3 scripts/experience/check-daily-bell.py stage "$work/source"\ntest_args=(-project')
    start = src.index('    if [[ $code == 0 || $pictures != 0 ]]')
    end = src.index('    xcrun simctl shutdown', start)
    src = src[:start] + '''    container=$(xcrun simctl get_app_container "$udid" ai.anicca.app.ios data) &&
      python3 scripts/experience/check-daily-bell.py collect "$container" "$run" "$out/$lang" "$lang" || status=1
    [[ "$code" == 0 ]] || status=1
''' + src[end:]
    # A duplicate tap is not a retry of a missing simulator.
    src = once(src, "for attempt in 1 2; do", "for attempt in 1; do")
    return once(src, '  python3 scripts/export-offline-screens.py "$run" "$out/$lang" "$run.json" "$code" || status=1',
                '  mkdir -p "$out/$lang"')


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "stage":
        prepare(Path(args[0]))
    elif mode == "collect":
        collect(*(Path(s) for s in args[:3]), args[3])
    elif mode == "run" and args == ["ja,en"] and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        subprocess.run(["bash", "-c", run_script(), "scripts/capture-offline-screens.sh", args[0]], check=True)
    else:
        raise SystemExit("Only the manual ja,en simulator walk can start this check.")
