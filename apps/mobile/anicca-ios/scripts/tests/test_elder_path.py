"""Run the elder's real decisions (what to offer, how long to sit, when to stay quiet) on this machine."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios/V13"
SCRIPT = V13 / "Elder/elder-script.json"
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR")

HARNESS = r'''
import Foundation
func check(_ condition: @autoclosure () -> Bool, _ message: String) { if !condition() { print("FAIL " + message); exit(1) } }
let lines = ElderScript.decode(try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
check(lines.count > 250, "script decodes")

// Coming back does not tell us why the person stayed away.
for worry in [nil, "words", "none", "blame", "unknown"] as [String?] {
    let welcome = ElderScript.returnLines(worry: worry, streak: 0)
    let expected = worry == "blame" ? ["return.1", "worry.blame.1", "return.3"] : ["return.1", "return.3"]
    check(welcome == expected && welcome.allSatisfy { lines[$0] != nil }, "welcome after time away")
    let continuing = ElderScript.returnLines(worry: worry, streak: 1)
    check(continuing == Array(expected.dropLast()), "no jar message when practice continued via notifications")
}
let original = try! JSONEncoder().encode(ElderMemory())
var old = try! JSONDecoder().decode(ElderMemory.self, from: original)
check(old.relief == nil, "old memory needs no migration")
check(old.tasteUsed == nil && old.tasteDay == nil, "old memory has no taste")
old.relief = ElderRelief()
old.relief?.moneyDay = "2026-01-01"
old.tasteUsed = true
old.tasteDay = "2026-12-28"
let stored = try! JSONEncoder().encode(old)
let next = try! JSONDecoder().decode(ElderMemory.self, from: stored)
check(next.relief?.moneyDay == "2026-01-01", "saved check-in state survives a restart")
check(next.tasteUsed == true && next.tasteDay == "2026-12-28", "taste state survives a restart")

// Exercise the real practice log, memory persistence and tap with an in-memory defaults store.
final class BellDefaults {
    static let standard = BellDefaults()
    var data = [String: Any]()
    var refused: String?
    func data(forKey key: String) -> Data? { data[key] as? Data }
    func object(forKey key: String) -> Any? { data[key] }
    var writes = 0
    func set(_ value: Data, forKey key: String) {
        writes += 1
        if key != refused { data[key] = value }
    }
    func removeObject(forKey key: String) { data[key] = nil }
}
enum ChatClient {
    enum Owner: Equatable { case member(String), guest(String) }
    static var person: Owner? = .guest("one")
    static func currentOwner() -> Owner? { person }
}
enum DecisionRecordBuilder { static func sha256Hex(_ value: String) -> String { value } }
struct AppState { static let shared = AppState(); let chatGeneration = UUID() }
enum ReminderPlanner {
    static var calls = 0
    static func cancelLastCall() { calls += 1 }
    static func scheduleNextDays() { calls += 1 }
}
struct ElderVoice {
    static let shared = ElderVoice()
    static var rings = 0
    func tapBell() { Self.rings += 1 }
}
enum V13Analytics {
    enum Practice { case aware }
    static var events = 0
    static func practiced(_ practice: Practice, by: String) { events += 1 }
}
// BELL_STORAGE
final class ElderRecord {
    static var today = "2026-12-28"
    static func dayKey() -> String { today }
    static var updates = 0
    static var afterNotice: String?
    static func showOutside(_ days: [String: PracticeLog.Day]) {
        updates += 1
        if let afterNotice { today = afterNotice }
    }
    var memory = ElderMemory()
    var days = [String: PracticeLog.Day]()
    func receivePracticeChange() { /* BELL_CHANGE */ }
    // BELL_RECORD
}
let record = ElderRecord()
var showingFirst = false
var pulse = false
func tapBell() {
    showingFirst = false
    pulse = false
    let rings = ElderVoice.rings
    defer { check(pulse && ElderVoice.rings == rings + 1, "light and sound even when storage fails") }
    // BELL_TAP
}
let bellStore = BellDefaults.standard
let logKey = PracticeLog.storageKey(for: ChatClient.person)!
let memoryKey = logKey + ".elder"
let damaged = Data([255])
ChatClient.person = nil
tapBell()
check(!showingFirst && V13Analytics.events == 0, "no owner cannot record a bell")
ChatClient.person = .guest("one")
bellStore.data[logKey] = damaged
tapBell()
check(!showingFirst && V13Analytics.events == 0 && bellStore.data(forKey: logKey) == damaged, "bad log remains intact")
bellStore.data[logKey] = "unreadable"
tapBell()
check(!showingFirst && V13Analytics.events == 0 && bellStore.data[logKey] as? String == "unreadable", "wrong storage type remains intact")
bellStore.data[logKey] = nil
bellStore.refused = logKey
tapBell()
check(!showingFirst && V13Analytics.events == 0 && bellStore.data[memoryKey] == nil, "failed practice write leaves the offer available")
record.receivePracticeChange()
check(ElderRecord.updates == 0 && ReminderPlanner.calls == 0, "no widget or reminder update on failed notice")
bellStore.refused = nil
record.notice()
tapBell()
check(showingFirst && record.days[ElderRecord.today]?.aware == 2 && V13Analytics.events == 1, "another notice leaves the first manual bell available")
record.rememberBell { $0.manualBellWord = "my bell" }
record.reload()
check(record.memory.manualBellWord == "my bell", "personal phrase survives a reload")
tapBell()
check(!showingFirst && record.days[ElderRecord.today]?.aware == 3 && V13Analytics.events == 2, "closing the card persists through a restart")
ElderRecord.today = "2026-12-29"
ElderRecord.afterNotice = "2026-12-30"
tapBell()
check(showingFirst && record.memory.manualBellDay == "2026-12-29" && record.days["2026-12-29"]?.aware == 1, "midnight during a tap must not spend tomorrow's bell")
ElderRecord.afterNotice = nil
ChatClient.person = .guest("two")
record.reload()
check(record.memory.manualBellWord == nil, "another person has no saved phrase")
let otherMemory = PracticeLog.storageKey(for: ChatClient.person)! + ".elder"
bellStore.data[otherMemory] = damaged
record.rememberBell { $0.manualBellWord = "another bell" }
let callsBeforeDamage = ReminderPlanner.calls
tapBell()
check(!showingFirst && V13Analytics.events == 4 && bellStore.data(forKey: otherMemory) == damaged, "do not overwrite unreadable memory")
check(ReminderPlanner.calls == callsBeforeDamage, "rescheduling would overwrite damaged memory")
bellStore.data[otherMemory] = nil
bellStore.refused = otherMemory
tapBell()
check(!showingFirst && V13Analytics.events == 5, "a saved notice counts even if the card date failed")
bellStore.refused = nil
tapBell()
check(showingFirst && V13Analytics.events == 6, "another person can retry their first bell")
ElderRecord.today = "2026-12-31"
for count in [999, Int.max] {
    ElderRecord.practice { $0.aware = count }
    let before = [bellStore.writes, ElderRecord.updates, ReminderPlanner.calls, V13Analytics.events]
    tapBell()
    check(!showingFirst && record.memory.manualBellDay != ElderRecord.today, "a capped notice cannot spend the first bell")
    check(before == [bellStore.writes, ElderRecord.updates, ReminderPlanner.calls, V13Analytics.events], "only feedback at or above the cap")
}
bellStore.data[otherMemory] = damaged
record.remember { $0.spareSeconds = 20 }
check(record.memory.spareSeconds == 20, "other practices keep their existing memory behavior")

// Sermons: the first one meets the person; none repeats before all have been told.
check(ElderPath.sermon(heard: 0, worry: "sleep") == "yoru", "first sermon fits the worry")
check(ElderPath.sermon(heard: 0, worry: nil) == "glass", "first sermon without an answer")
check(ElderPath.sermon(heard: 13, worry: "future") == "glass", "the glass that must break comes last for someone afraid of what comes")
for worry in [nil, "words", "none", "future"] as [String?] {
    check(Set((0..<14).map { ElderPath.sermon(heard: $0, worry: worry) }).count == 14, "fourteen different sermons")
}
for name in ElderPath.sermons { check(ElderScript.ids("sermon." + name, in: lines).count >= 4, "sermon has words: " + name) }
check(ElderPath.precept(heard: 0, hard: nil) == "lie", "first precept")
check(ElderPath.precept(heard: 2, hard: "harm") == "harm", "a hard precept comes back")
check(Set((0..<5).map { ElderPath.precept(heard: $0, hard: nil) }).count == 5, "all five precepts")
// Today's menu: the bell, the sermon, the sitting and the precept share one teaching.
check(Set(ElderPath.menus.keys) == Set(ElderPath.sermons), "every sermon has a menu")
let wordIDs = Set(CommandLine.arguments[2].split(separator: ",").map(String.init))
for (name, menu) in ElderPath.menus {
    check(ElderPath.precepts.contains(menu.precept) && ["breath", "body", "feel", "mind", "kind", "just"].contains(menu.sit), "menu parts exist: " + name)
    check(lines[menu.noon] != nil || wordIDs.contains(menu.noon), "noon words exist: " + name)
    check(lines["ui.push.recall." + name] != nil, "the evening asks about the morning: " + name)
}
check(Set(ElderPath.menus.values.map(\.precept)) == Set(ElderPath.precepts), "all five precepts come around")
func fortnight(_ worry: String?, _ place: String?, hard: String? = nil) -> [String] {
    var memory = ElderMemory(); memory.worry = worry; memory.place = place
    return (0..<28).map { day in
        if day == 1 { memory.hardPrecept = hard }
        let name = ElderPath.sermon(memory)
        memory.heard(name, nil, on: "d\(day)")
        return name
    }
}
let sleepless = fortnight("sleep", "alone"), hurt = fortnight("words", "family")
for days in [sleepless, hurt, fortnight(nil, nil), fortnight("future", "school")] {
    check(Set(days.prefix(14)).count == 14 && Set(days.suffix(14)).count == 14, "no sermon twice before all are told, in every round")
    check(days[13] != days[14], "nor two days running")
}
check(sleepless[0] == "yoru" && hurt[0] == "arrows" && fortnight(nil, nil)[0] == "glass", "the first one still meets the worry")
check(zip(sleepless, hurt).prefix(7).filter { $0 != $1 }.count >= 5, "two people do not get the same week")
check(hurt.prefix(4).allSatisfy { ElderPath.fits["words"]!.contains($0) }, "the first days stay near the worry")
check(fortnight("future", nil)[13] == "glass", "the breaking glass still comes last for someone afraid")
check(ElderPath.menus[fortnight("sleep", nil, hard: "harm")[1]]?.precept == "harm", "a hard precept brings a sermon about it")
var midway = ElderMemory(); midway.worry = "sleep"; midway.sermonsHeard = 5
let beforeUpdate = Set((0..<5).map { ElderPath.sermon(heard: $0, worry: "sleep") })
check(!beforeUpdate.contains(ElderPath.sermon(midway)), "an update does not repeat what was told")
var menuDay = ElderMemory(); menuDay.worry = "words"; menuDay.firstDay = "2026-12-20"
func bell(_ minute: Int, _ day: String, _ now: String = "2026-12-28") -> String? { ElderPath.menuBell(menuDay, on: day, today: now, minute: minute, last: 1200) }
check(bell(480, "2026-12-28") == "sermon.arrows.1", "the morning bell is the sermon's own first line")
check(bell(480, "2026-12-29") == nil, "not the same bell two mornings running")
check(bell(750, "2026-12-28") == "worry-2" && bell(1200, "2026-12-28") == nil, "no question about a sermon not heard")
menuDay.heard("arrows", nil, on: "2026-12-28")
let following = ElderPath.sermon(menuDay)
check(bell(480, "2026-12-28") == nil && bell(750, "2026-12-28") == "worry-2" && bell(1200, "2026-12-28") == "recall.arrows", "after the sermon the day keeps to it")
check(bell(480, "2026-12-29") == "sermon.\(following).1" && bell(750, "2026-12-29") == ElderPath.menus[following]!.noon, "tomorrow has its own")
check(ElderPath.menuSermon(menuDay, on: "2026-12-28") == "arrows" && ElderPath.menuSermon(menuDay, on: "2026-12-29") == following, "the sermon of each day")
check(ElderPath.precept(for: "arrows", heard: 0, hard: nil) == ElderPath.menus["arrows"]!.precept && ElderPath.precept(for: "arrows", heard: 0, hard: "harm") == "harm", "precept of the menu")
let usualBreath = ElderPath.Sit(kind: "breath", minutes: 5, full: 5)
check(ElderPath.sit(usualBreath, menu: "arrows", days: 20, level: nil, hour: 9).kind == "feel", "the sitting follows the sermon")
check(ElderPath.sit(usualBreath, menu: "arrows", days: 2, level: nil, hour: 9) == usualBreath, "but not before it has been taught")
check(ElderPath.sit(usualBreath, menu: "arrows", days: 20, level: nil, hour: 23) == usualBreath, "and nights keep their rule")
// Each source belongs to the words on screen, including when a modern story has no reference.
for name in ["arrows", "guest", "chou", "yoru"] {
    let ids = ElderScript.ids("sermon." + name, in: lines) + ["precept.lie"]
    let sermon = ElderScript.talkNote(ids, at: ids.count - 2, in: lines)
    check(sermon == (name == "arrows" ? "SN 36.6" : nil), name + " ends with its own source")
    check(ElderScript.talkNote(ids, at: ids.count - 1, in: lines) == "AN 8.39", "the precept cites its own source")
    check(ElderScript.talkNote(ids, at: 0, in: lines) == "1 / \(ids.count)", "keep the line counter")
}
check(ElderScript.talkNote(["return.1", "return.3"], at: 1, in: lines) == nil, "no source on the welcome")

// The row stands beside the camera only in the evening, before today's drop, and once a day.
check(ElderPath.showsRow(row: 12, doneToday: false, hour: 16, shown: false), "evening, no drop yet")
check(ElderPath.showsRow(row: 1, doneToday: false, hour: 23, shown: false), "one day is a row to keep")
check(!ElderPath.showsRow(row: 12, doneToday: false, hour: 15, shown: false), "quiet in the daytime")
check(!ElderPath.showsRow(row: 12, doneToday: true, hour: 20, shown: false), "quiet after practice")
check(!ElderPath.showsRow(row: 0, doneToday: false, hour: 20, shown: false), "no row, nothing to show")
check(!ElderPath.showsRow(row: 12, doneToday: false, hour: 20, shown: true), "swiped away stays away")

// Home hands over one thing.
typealias T = ElderPath.Today
check(ElderPath.offer(hour: 7, today: T()) == .sermon, "morning sermon")
check(ElderPath.offer(hour: 7, today: T(heard: true)) == .sit, "then sit")
check(ElderPath.offer(hour: 13, today: T(aware: 1)) == .deed, "noon deed")
check(ElderPath.offer(hour: 22, today: T()) == .mirror, "night mirror")
check(ElderPath.offer(hour: 22, today: T(minutes: 1, mirrored: true)) == .jar, "night jar")
check(ElderPath.offer(hour: 2, today: T()) == .night, "deep night asks for nothing")
check(ElderPath.offer(hour: 9, today: T(aware: 1, minutes: 3, heard: true)) == .done, "enough is enough")

// Sits match what the elder promised on day one, and free sits never pass the free length.
check(ElderPath.sit(days: 0, level: "never", worry: nil, hour: 7, deep: false) == .init(kind: "breath", minutes: 1, full: 1), "one minute")
check(ElderPath.sit(days: 0, level: "sometimes", worry: nil, hour: 7, deep: false).minutes == 5, "five minutes")
let daily = ElderPath.sit(days: 0, level: "daily", worry: nil, hour: 7, deep: false)
check(daily.minutes == 15 && daily.kind == "mind", "fifteen minutes, watching the mind")
var last = 0
for d in 0..<400 {
    let deep = ElderPath.sit(days: d, level: nil, worry: "words", hour: 12, deep: true)
    let free = ElderPath.sit(days: d, level: nil, worry: "words", hour: 12, deep: false)
    check(deep.minutes >= last && deep.minutes <= 60, "never shorter"); last = deep.minutes
    check(free.minutes <= ElderPath.freeMinutes && free.full == deep.minutes, "free limit")
    check(!ElderScript.ids("sit." + deep.kind, in: lines).isEmpty, "guidance exists for " + deep.kind)
}
check(ElderPath.sit(days: 90, level: nil, worry: nil, hour: 23, deep: true).kind == "rest", "lying down at night")

// The choice is for one daytime sit. The time and entitlement are checked again at the tap.
let now = Date()
check(ElderPath.hasDeepAccess(entitled: true, until: nil, now: now), "lifetime")
check(ElderPath.hasDeepAccess(entitled: true, until: now.addingTimeInterval(1), now: now), "trial")
check(!ElderPath.hasDeepAccess(entitled: true, until: now, now: now), "expired")
check(!ElderPath.hasDeepAccess(entitled: false, until: nil, now: now), "no entitlement")
// "Your seven days have begun" is said only to someone whose trial began now.
let trialEnd = now.addingTimeInterval(7 * 86_400)
check(ElderPath.trialJustBegan(trial: true, bought: now, end: trialEnd, now: now), "trial began now")
check(!ElderPath.trialJustBegan(trial: false, bought: now, end: trialEnd, now: now), "paid without a trial")
check(!ElderPath.trialJustBegan(trial: true, bought: now.addingTimeInterval(-3 * 86_400), end: trialEnd, now: now), "restored on day three")
check(!ElderPath.trialJustBegan(trial: true, bought: now, end: nil, now: now), "no end date")
check(ElderPath.trialJustBegan(trial: true, bought: now.addingTimeInterval(-599), end: trialEnd, now: now), "within ten minutes")
check(!ElderPath.trialJustBegan(trial: true, bought: now.addingTimeInterval(-600), end: trialEnd, now: now), "ten minutes is over")
check(!ElderPath.trialJustBegan(trial: true, bought: now.addingTimeInterval(120), end: now.addingTimeInterval(60), now: now), "starts after it ends")
check(!ElderPath.trialJustBegan(trial: true, bought: now.addingTimeInterval(1), end: trialEnd, now: now), "not started yet")
let options = [5, 10, 15, 20, 30, 45, 60]
check(ElderPath.sitLengths == options, "fixed lengths")
for hour in [3, 4, 20, 21] {
    for deep in [false, true] {
        let allowed = deep && (4..<21).contains(hour)
        check(ElderPath.canChooseLength(hour: hour, deep: deep) == allowed, "daytime only")
        let automatic = ElderPath.sit(days: 0, level: nil, worry: nil, hour: hour, deep: deep)
        for length in options + [0, 17, 61] {
            let choice = ElderPath.sit(days: 0, level: nil, worry: nil, hour: hour, deep: deep, chosenMinutes: length)
            let expected = allowed && options.contains(length) ? ElderPath.Sit(kind: automatic.kind, minutes: length, full: length) : automatic
            check(choice == expected, "first day length")
        }
    }
}
let shorter = ElderPath.sit(days: 180, level: nil, worry: nil, hour: 8, deep: true, chosenMinutes: 5)
check(shorter.minutes == 5 && shorter.full == 5, "short choice has no upsell")
check(!ElderPath.canGoOn(.init(kind: "breath", minutes: 60, full: 60), deep: true), "one hour maximum")

// Free people who sat three days get one twenty-minute sit; choosing the usual length does not use it.
check(!ElderPath.tasteAvailable(sitDays: 2, deep: false, used: nil), "taste waits for three days")
check(ElderPath.tasteAvailable(sitDays: 3, deep: false, used: nil), "free after three days")
check(ElderPath.tasteAvailable(sitDays: 30, deep: false, used: false), "taste unused")
check(!ElderPath.tasteAvailable(sitDays: 30, deep: false, used: true), "taste used once")
check(!ElderPath.tasteAvailable(sitDays: 30, deep: true, used: nil), "deep access has full lengths")
check(!ElderPath.tasteAvailable(sitDays: 3, deep: false, used: nil, declinedDay: "2026-12-28", today: "2026-12-28"), "choosing usual waits until the next day")
check(ElderPath.tasteAvailable(sitDays: 3, deep: false, used: nil, declinedDay: "2026-12-28", today: "2026-12-29"), "offered again on the next opened day")
check(!ElderPath.tasteAvailable(sitDays: 3, deep: false, used: true, declinedDay: "2026-12-28", today: "2026-12-29"), "used taste never returns on later days")
check(!ElderPath.tasteAvailable(sitDays: 3, deep: false, used: nil, today: "2026-12-28", hardDay: "2026-12-28"), "quiet on a hard day")
check(!ElderPath.tasteAvailable(sitDays: 3, deep: false, used: nil, today: "2026-12-28", avoidsMoney: true), "quiet on a relief check-in day")
for worry in [nil, "words", "blame", "sleep"] as [String?] {
    let taste = ElderPath.tasteSit(days: 3, level: nil, worry: worry)
    check(taste.minutes == 20 && taste.full == 20 && taste.kind != "walk" && taste.kind != "rest", "twenty minutes in daytime")
    check(!ElderScript.ids("sit." + taste.kind, in: lines).isEmpty, "taste has guidance")
}

// Guidance never talks over itself or over the closing bell.
let speak: (String) -> Double = { _ in 7 }
for kind in ["breath", "body", "feel", "mind", "kind", "rest", "just", "stand", "walk"] {
    for minutes in [1, 3, 5, 10, 15, 20, 30, 45, 60] {
        let cues = ElderPath.cues(kind: kind, minutes: minutes, lines: lines, length: speak)
        check(!cues.isEmpty, "\(kind) \(minutes) has guidance")
        for (a, b) in zip(cues, cues.dropFirst()) { check(b.second >= a.second + 7, "\(kind) \(minutes) overlaps") }
        check(cues.last!.second + 7 <= Double(minutes * 60), "\(kind) \(minutes) runs past the bell")
        check(cues.allSatisfy { lines[$0.id] != nil }, "\(kind) \(minutes) unknown line")
    }
}
check(ElderPath.cues(kind: "stand", minutes: 2, lines: lines, length: speak).count >= 3, "standing is guided too")

// Most days are plain sitting. The elder hands over something else now and then, never at night, on a hard day or without sound.
let plain = ElderPath.Sit(kind: "breath", minutes: 3, full: 3)
func handed(_ days: Int, hour: Int = 9, sound: Bool = true, hard: Bool = false) -> String {
    ElderPath.variety(plain, days: days, hour: hour, sound: sound, hard: hard).kind
}
check((0..<4).allSatisfy { handed($0) == "breath" }, "the first days are plain sitting")
check((4..<11).map { handed($0) } == ["stand", "breath", "notice", "breath", "beat", "breath", "breath"], "one week")
check((4..<11).allSatisfy { handed($0, hour: 22) == "breath" && handed($0, hard: true) == "breath" }, "nothing new at night or on a hard day")
check((4..<11).allSatisfy { handed($0, sound: false) != "beat" } && handed(6, sound: false) == "notice", "without sound only the call that can be felt")
check(ElderPath.variety(plain, days: 8, hour: 9, sound: true, hard: false).minutes == 5, "five minutes with the sound")

// Tap with the sound: how late, against one's own usual speed. A tap just before the sound belongs to it.
var beats = ElderBeats()
for (n, late) in [0.30, 0.32, 0.28, 1.6, 0.31].enumerated() { check(beats.tap(at: Double(n) * 5 + late) == n, "beat \(n)") }
check(beats.tap(at: 21) == nil, "a second tap on the same sound is not counted")
check(beats.tap(at: 29.8) == 6 && beats.tap(at: -1) == nil, "just before the sound; before the first sound")
check(beats.marks(8) == [.now, .now, .now, .late, .now, .missed, .now, .missed], "late and missed")
check(abs(beats.usual - 0.305) < 0.001, "one's own usual speed")
var slow = ElderBeats()
slow.tap(at: 3.2)
check(slow.marks(1) == [.late], "a tap after three seconds is late, even when it is the only one")
check(ElderBeats().marks(2) == [.missed, .missed], "no taps at all")
// The speed of every tap is kept, so how much it varies can be studied later. A tap before the sound is below zero.
check(beats.speeds(8) == [300, 320, 280, 1600, 310, nil, -200, nil], "every tap in milliseconds")
var even = ElderBeats(), uneven = ElderBeats()
for (n, late) in [0.3, 0.3, 0.3, 0.3].enumerated() { even.tap(at: Double(n) * 5 + late) }
for (n, late) in [0.2, 0.4, 0.2, 0.4].enumerated() { uneven.tap(at: Double(n) * 5 + late) }
check(even.sway < 0.001 && abs(uneven.sway - 0.1) < 0.001 && ElderBeats().sway == 0, "how much the speed varies")

// Tap when you notice: by yourself and by the call are counted apart.
var notices = ElderNotices()
check(notices.tap(at: 14) && notices.own == 1, "noticed alone")
notices.call(at: 30)
check(!notices.tap(at: 33) && notices.called == 1, "came back with the call")
check(notices.tap(at: 36) && notices.own == 2, "one call brings back once")
notices.call(at: 50)
check(notices.tap(at: 60) && notices.called == 1, "long after the call is one's own")
check(notices.passed == 1, "a call nobody answered")
notices.call(at: 80); notices.call(at: 100)
check(notices.passed == 2, "the next call closes the last one")
// Every return is kept: when, and how long after the call.
check(notices.log == ["14", "33+3000", "36", "50-", "60", "80-"], "the record of each return")
check(notices.returns.map(\.own) == [true, false, true, true] && notices.returns.map(\.after) == [14, 19, 3, 24], "time until each return")
check(ElderNotices.wait(roll: 0) == 15 && ElderNotices.wait(roll: 1) == 35, "random wait")
check(abs(ElderNotices.fitted(20, own: true) - 22) < 0.001 && ElderNotices.fitted(20, own: false) == 16, "further when noticed alone, closer when called")
check(ElderNotices.fitted(10, own: false) == 10 && ElderNotices.fitted(600, own: true) == 600, "never too often, never too late")
var spokenTo = ElderNotices()
spokenTo.call(at: 20, voice: true); spokenTo.tap(at: 22); spokenTo.call(at: 40, voice: true); spokenTo.call(at: 60); spokenTo.tap(at: 61)
check(spokenTo.called == 2 && spokenTo.byVoice == 1 && spokenTo.log == ["22+2000v", "40-v", "61+1000"], "voice and bell are counted apart")
check((0..<100).filter { ElderNotices.speaks(roll: Double($0) / 100) }.count == 25, "three bells for each voice")
check(old.driftGroup == nil && ElderNotices.groups.filter { ElderNotices.choices($0).isEmpty } == ["none"], "only the third group is not asked")
check(old.bellWait == nil, "old memory starts from the first wait")

let short = ElderPath.cues(kind: "breath", minutes: 5, lines: lines, length: speak).count
let long = ElderPath.cues(kind: "breath", minutes: 60, lines: lines, length: speak).count
check(Double(long) / 60 < Double(short) / 5, "longer sits are quieter")

// Partial sits still count.
var memory = ElderMemory()
check(memory.addSit(seconds: 40, on: "2026-12-25") == 0 && memory.spareSeconds == 40, "forty seconds kept")
check(memory.addSit(seconds: 30, on: "2026-12-25") == 1 && memory.spareSeconds == 10, "and added up")
check(memory.sitDays == 1, "one day")

// Good deeds come from the thinnest shelf.
let week = ElderPath.week(ending: "2027-01-02")
check(week.count == 7 && week.first == "2026-12-27" && week.last == "2027-01-02", "week over new year")
memory.deeds = ["2026-12-30": ["give", "keep"], "2026-12-01": ["grow", "grow"]]
check(ElderPath.deed(memory, week: week, skip: 0, lines: lines)!.kind == "grow", "thinnest shelf, this week only")
check(Set((0..<12).map { ElderPath.deed(memory, week: week, skip: $0, lines: lines)!.id }).count == 12, "another one is another one")

// A Japanese line may only turn between phrases.
let joiner: Character = "\u{2060}"
let spoken = ElderPath.phrased("できたね。いま、あなたは息に気づいた。", lang: "ja")
check(spoken.split(whereSeparator: { $0 == joiner }).count > 5 && String(spoken.filter { $0 != joiner }) == "できたね。いま、あなたは息に気づいた。", "words kept")
check(spoken.contains("た\u{2060}。") && spoken.contains("は息") && spoken.contains("。い"), "phrases")
check(ElderPath.phrased("One breath.", lang: "en") == "One breath.", "English untouched")

// While the days stay in a row the jar never loses water. After a missed day it is empty, and the elder says so.
var water = 0.0, size = 0
for days in 0...3000 {
    let jar = ElderPath.jar(days: days)
    check(jar.size >= size && jar.holds >= days && jar.fill <= 1, "jar \(days)")
    if jar.size == size { check(jar.fill >= water, "water dropped \(days)") }
    water = jar.fill; size = jar.size
}

check(ElderPath.jar(days: 0).fill == 0, "a broken row leaves an empty jar")
let mendingLine = ElderPath.jarLine(row: 1, today: true, mending: true)
check(mendingLine == nil && ElderScript.text(mendingLine).isEmpty, "do not send someone away while mending today")
check(ElderPath.jarLine(row: 1, today: true, mending: false) == "jar.more", "the normal words return after mending")
check(ElderPath.jarLine(row: 0, today: false) == "jar.empty", "says it is empty")
check(ElderPath.jarLine(row: 12, today: false) == "jar.none", "yesterday's water is still there")
check(ElderPath.jarLine(row: 1, today: true) == "jar.more" && ElderPath.jarLine(row: 7, today: true) == "jar.more", "one more drop")
check(ElderPath.jarLine(row: 8, today: true) == "jar.full" && ElderPath.jarLine(row: 101, today: true) == "jar.full", "a bigger jar")

// The path, the vessels, the first month and the night words follow the same numbers as the sits.
check((0...4).map { ElderPath.path[$0].kind }.allSatisfy { !ElderScript.ids("sit." + $0, in: lines).isEmpty }, "path kinds exist")
for n in 0..<400 {
    let step = ElderPath.path[ElderPath.pathStep(days: n, level: nil)]
    let full = ElderPath.sit(days: n, level: nil, worry: nil, hour: 12, deep: true).full
    check(full >= step.from && full <= step.to, "path says \(step.from)-\(step.to), sit gives \(full) on \(n)")
}
check([7, 8, 100, 101, 1001].map { ElderPath.vessel(days: $0) } == [0, 1, 1, 2, 4], "vessels")
let sums = ElderPath.month(from: "2026-12-26") { ["2026-12-26": 1, "2027-01-01": 2, "2027-01-02": 50, "2027-01-16": 4, "2027-01-22": 8, "2027-01-23": 90][$0] ?? 0 }
check(sums.first == 3 && sums.last == 12, "week one against week four")
for worry in [nil, "words", "work", "future", "blame", "sleep", "none"] as [String?] { check(lines[ElderPath.nightLine(worry)] != nil, "night words") }
check(ElderPath.sit(days: 0, level: nil, worry: "words", hour: 23, deep: false).kind == "kind", "kindness for anger at night")
let five = ElderPath.Sit(kind: "breath", minutes: 5, full: 5)
check(ElderPath.canGoOn(five, deep: false), "five more")
check(!ElderPath.canGoOn(.init(kind: "breath", minutes: 5, full: 5, more: true), deep: true), "asked once")
check(!ElderPath.canGoOn(.init(kind: "body", minutes: 15, full: 15), deep: false), "never past the free length")
check(!ElderPath.canGoOn(.init(kind: "walk", minutes: 5, full: 5), deep: true), "not on a walk")

// Someone who stopped is called less and less, and is never told they missed a day they did not miss.
let gaps = zip(ElderPath.away, ElderPath.away.dropFirst()).map { $1.day - $0.day }
check(gaps == gaps.sorted(), "calls get rarer")
check(ElderPath.away.filter { $0.day == 4 }.map { $0.id } == ["sermon.chou.4"], "day four offers a breath without blame")
check(!ElderPath.away.contains { $0.id == "away.3" }, "do not label someone's absence")
check(ElderPath.away.allSatisfy { lines[$0.id] != nil && $0.day >= ElderPath.bellDays }, "away words exist")
check(ElderPath.missed(from: "2026-12-31", to: "2027-01-01") == 0, "yesterday was not missed")
check(ElderPath.missed(from: "2026-12-28", to: "2027-01-01") == 3, "three days")
check(ElderPath.missed(from: nil, to: "2027-01-01") == 0, "new person")

// The noon bell asks one of its four questions every other day. The place someone spends the day in gets its own twice.
check(ElderPath.noonBells.allSatisfy { lines[$0] != nil }, "noon bells exist")
for place in [nil, "work", "school", "family", "alone"] as [String?] {
    let turn = (0..<8).map { ElderPath.noonBell(day: $0, place: place) }
    check(Set(turn.compactMap { $0 }).count == 4, "all four in eight days")
    check((0..<8).allSatisfy { turn[$0] == nil || turn[$0] != turn[($0 + 1) % 8] }, "never the same two days in a row")
    check(turn.compactMap { $0 }.count == (place == nil ? 4 : 5), "the place changes the bells")
}

// Only a bell nobody answers moves, and it stays inside the day.
let quiet = Array(repeating: false, count: 5)
check(ElderPath.shifted([480, 750, 1200], outcomes: [:]) == [480, 750, 1200], "unchanged")
check(ElderPath.shifted([480, 750, 1200], outcomes: [750: quiet]) == [480, 795, 1200], "moves later")
check(ElderPath.shifted([480, 750, 1250], outcomes: [1250: quiet]) == [480, 750, 1205], "moves back before nine")
check(ElderPath.shifted([480], outcomes: [480: [false, false, true, false, false]]) == [480], "answered once stays")
memory.ring(480, answered: true)
check(memory.noticed == [480] && memory.bells[480] == [true], "remembers")
let noon = Date(timeIntervalSince1970: 1_800_000_000)
var bells = ElderMemory()
bells.answer(noon, minute: 750)
bells.answer(noon, minute: 750)
bells.countSilent([noon, noon.addingTimeInterval(27000)], now: noon.addingTimeInterval(28000)) { $0 == noon ? 750 : 1200 }
check(bells.bells == [750: [true]], "an answered bell counts once; a bell under an hour old waits")
for _ in 0..<3 { bells.countSilent([noon, noon.addingTimeInterval(27000)], now: noon.addingTimeInterval(40000)) { $0 == noon ? 750 : 1200 } }
check(bells.bells == [750: [true], 1200: [false]], "silence counts once")

let at0 = Date(timeIntervalSince1970: 1_800_000_000)
// The person's own times stay exactly where they were put. Only the usual ones may move.
let usual = [480, 750, 1200]
func rings(_ memory: ElderMemory, chosen: [Int]? = nil) -> [Int] { ElderPath.minutes(chosen: chosen, usual: usual, memory: memory) }
func why(_ memory: ElderMemory) -> [ElderPath.Why] { ElderPath.bells(memory, usual: usual).map(\.why) }
var walked = ElderMemory()
check(rings(walked) == usual && why(walked) == [.new, .new, .new], "a new person gets the usual bells")
walked.bells = [300: quiet, 1290: quiet]
walked.practise(at: at0, day: "2026-12-27", minute: 455, sat: true)
check(rings(walked, chosen: [300, 1290]) == [300, 1290], "chosen times never move, practice or not")

// Half an hour before yesterday's first practice, in place of the nearest usual bell.
check(rings(walked) == [425, 750, 1200] && why(walked) == [.practice, .new, .new], "sat at 7:35, called at 7:05")
walked.practise(at: at0, day: "2026-12-27", minute: 1300, sat: false)
check(walked.practised == .init(day: "2026-12-27", minute: 455, sat: true), "the first practice of the day counts")
walked.practise(at: at0, day: "2026-12-28", minute: 1275, sat: true)
check(rings(walked) == [480, 750, 1245], "after an evening sit the call moves to the evening")
check([0, 239, 240, 329, 331, 1319, 1321, 1439].map(ElderPath.practiceBell) == [1290, 1290, 300, 300, 301, 1289, 1290, 1290], "from 5:00 to 21:30, and past midnight is still the evening before")

// The words about yesterday's seat are only for the day after practice.
check(ElderPath.seatIsOpen(walked, on: "2026-12-29"), "the next day")
check(!ElderPath.seatIsOpen(walked, on: "2026-12-28") && !ElderPath.seatIsOpen(walked, on: "2026-12-30") && !ElderPath.seatIsOpen(ElderMemory(), on: "2026-12-29"), "not the same day, not two days later")
walked.practise(at: at0, day: "2026-12-31", minute: 455, sat: true)
check(ElderPath.seatIsOpen(walked, on: "2027-01-01"), "over new year")

// Whatever happened, never more than three bells, always an hour apart, and always one.
for silent in 0..<64 {
    for minute in stride(from: -1, to: 1440, by: 7) {
        var any = ElderMemory()
        for (bit, bell) in [480, 525, 750, 795, 1200, 1245].enumerated() where silent & (1 << bit) != 0 { any.bells[bell] = quiet }
        if minute >= 0 { any.practise(at: at0, day: "2026-12-27", minute: minute, sat: true) }
        any.settle(usual: usual)
        let bells = rings(any)
        check((1...3).contains(bells.count) && bells == bells.sorted() && bells.allSatisfy { ElderPath.pickable($0) == $0 }, "bells \(silent) \(minute)")
        check(zip(bells, bells.dropFirst()).allSatisfy { $1 - $0 >= 60 }, "an hour apart \(silent) \(minute)")
        check(minute < 0 || bells.contains(ElderPath.practiceBell(minute)), "the practice bell stays")
        for bell in ElderPath.bells(any, usual: usual) where bell.why == .moved { check(bell.minute == usual[bell.slot] + 45, "moves 45 later, as the screen says") }
    }
}

// Silent where it was and where it moved: the bell rests. Three days of coming back within seven bring one back.
var tired = ElderMemory()
tired.bells = [750: quiet]
tired.settle(usual: usual)
check(rings(tired) == [480, 795, 1200] && why(tired) == [.new, .moved, .new], "first it only moves")
tired.bells[795] = quiet
tired.bells[1200] = [true, false, true, true, false]
tired.bells[480] = [true, false]
tired.settle(usual: usual)
check(rings(tired) == [480, 1200] && why(tired) == [.watching, .rest, .often], "then it rests")
tired.came(on: "2026-12-01"); tired.came(on: "2026-12-02"); tired.came(on: "2026-12-08"); tired.settle(usual: usual)
check(rings(tired) == [480, 1200], "three days, but not within seven")
tired.came(on: "2026-12-08"); tired.settle(usual: usual)
check(rings(tired) == [480, 1200], "the same day counts once")
tired.came(on: "2026-12-09"); tired.came(on: "2026-12-10"); tired.settle(usual: usual)
check(rings(tired) == usual, "one bell comes back at its usual time")
var silentAll = ElderMemory()
for bell in [480, 525, 750, 795, 1200, 1245] { silentAll.bells[bell] = quiet }
silentAll.settle(usual: usual)
check(rings(silentAll) == [1245], "without practice the last bell stays")
silentAll.came(on: "2026-12-01"); silentAll.came(on: "2026-12-02"); silentAll.came(on: "2026-12-03")
check(rings(silentAll) == [480, 1245], "one at a time")

// Two hours after a bell we know whether practice followed. A cancelled bell is never reported.
var heard = ElderMemory()
func rung(_ hours: Double) -> ElderMemory.Rung { .init(at: at0.addingTimeInterval(hours * 3600), kind: "usual", text: "x", minute: 480, why: "new") }
heard.rung = [rung(0), rung(5), rung(30)]
heard.practise(at: at0.addingTimeInterval(7199), day: "2026-12-27", minute: 455, sat: true)
check(heard.takeRung(now: at0.addingTimeInterval(6.5 * 3600)).map(\.practised) == [true], "practised within two hours")
check(heard.rung?.count == 1, "a bell under two hours old waits, a later one was taken down")
heard.practise(at: at0.addingTimeInterval(7 * 3600), day: "2026-12-27", minute: 455, sat: true)
check(heard.takeRung(now: at0.addingTimeInterval(8 * 3600)).map(\.practised) == [false], "two hours later is too late")
check(heard.takeRung(now: at0.addingTimeInterval(8 * 3600)).isEmpty, "reported once")

// The elder's plan: only for someone who said yes, for the day it was made and the next, never on a hard day.
var asked = ElderMemory()
asked.worry = "words"
check(!asked.asksPlan(on: "2026-12-28"), "nobody is asked for before a yes")
asked.lots = true
check(asked.asksPlan(on: "2026-12-28"), "asked once a day after a yes")
var made = ElderPlan(teaching: "raft", source: "MN 22", bells: [.init(minute: 420, text: "Morning."), .init(minute: 1200, text: "Evening.")],
                     sermon: ["a", "b", "c", "d"], sit: .init(kind: "lie", minutes: 30), model: "m")
check(made.isFit, "a good plan is fit")
check(!ElderPlan(teaching: "raft", source: "MN 22", bells: [.init(minute: 420, text: "x"), .init(minute: 450, text: "y")], sermon: ["a", "b", "c", "d"], sit: made.sit, model: "m").isFit
      && !ElderPlan(teaching: "raft", source: "MN 22", bells: [.init(minute: 1380, text: "x")], sermon: ["a", "b", "c", "d"], sit: made.sit, model: "m").isFit
      && !ElderPlan(teaching: "raft", source: "MN 22", bells: [], sermon: ["a"], sit: made.sit, model: "m").isFit, "bad plans are not shown")
made.day = "2026-12-28"; made.lang = "ja"
asked.plan = made
asked.planAsked = "2026-12-28"
check(!asked.asksPlan(on: "2026-12-28"), "one answer a day")
for (day, lang, fits) in [("2026-12-28", "ja", true), ("2026-12-29", "ja", true), ("2026-12-30", "ja", false), ("2026-12-29", "en", false)] {
    check((ElderPath.planned(asked, on: day, lang: lang) != nil) == fits, "the plan's days " + day + lang)
}
check(ElderPath.bells(asked, usual: [480, 750, 1200], plan: made).map(\.minute) == [420, 1200], "its own bells")
asked.hardDay = "2026-12-29"
check(ElderPath.planned(asked, on: "2026-12-29", lang: "ja") == nil && !asked.asksPlan(on: "2026-12-29"), "a hard day keeps the elder's fixed words")
asked.hardDay = nil
let usualSit = ElderPath.Sit(kind: "breath", minutes: 10, full: 20)
check(ElderPath.sit(usualSit, planned: made.sit, hour: 9) == .init(kind: "rest", minutes: 10, full: 20), "never longer than the usual sitting")
check(ElderPath.sit(usualSit, planned: .init(kind: "walk", minutes: 3), hour: 9) == .init(kind: "breath", minutes: 3, full: 20), "an unknown kind keeps the usual one")
check(ElderPath.sit(usualSit, planned: made.sit, hour: 22) == usualSit, "nights keep their rule")
check(ElderPath.plannedSermon(asked, on: "2026-12-28", lang: "ja") == made, "the planned sermon is told")
asked.heard(nil, made, on: "2026-12-28")
check(asked.told == ["raft"] && asked.sermonsHeard == 1 && asked.lastPlan == made, "and remembered")
check(ElderPath.plannedSermon(asked, on: "2026-12-29", lang: "ja") == nil, "and not told twice")
asked.sermonsHeard = ElderPath.sermons.count + 9
check((0..<14).allSatisfy { asked.sermonsHeard = $0; return ElderPath.sermon(asked) != "raft" }, "nor by the phone's own words")
asked.sermonsHeard = 0
asked.bells = [480: [false, true]]
asked.practise(at: Date(), day: "2026-12-28", minute: 430, sat: true, kind: "breath", minutes: 5)
let known = asked.known(language: "ja", day: 0, precepts: [5, 4], utcOffset: 540)
check(Set(known.keys) == ["language", "worry", "level", "place", "day", "precepts", "hard", "utc_offset", "practised", "bells", "told"], "only these are sent")
check(JSONSerialization.isValidJSONObject(known) && known["day"] as? Int == 1 && known["hard"] as? Bool == false, "codes and numbers")
check((known["bells"] as? [[String: Int]])! == [["minute": 480, "rung": 2, "answered": 1]], "a bell is a minute and two counts")
var before = ElderMemory()
before.worry = "words"; before.sermonsHeard = 2
check(before.toldCards == ["arrows"], "stories heard in an older version count")
if let path = ProcessInfo.processInfo.environment["ELDER_KNOWN"] { try! JSONSerialization.data(withJSONObject: known).write(to: URL(fileURLWithPath: path)) }

// The draw: only for someone who said yes, one bell a day at most, and the same answer however often the bells are planned again.
var lots = ElderMemory()
check(lots.draw(on: "2026-12-29", id: "a", roll: 0) == nil && lots.draws == nil, "no draw without a yes")
lots.lots = true
let first = lots.draw(on: "2026-12-29", id: "a", roll: 0)!
check(first.new && first.draw.lot(0, hard: false) == .init(id: "a.0", sent: false, chance: 0.8), "a bell held back keeps its chance")
let second = lots.draw(on: "2026-12-29", id: "b", roll: 9)!
check(!second.new && second.draw == first.draw, "planning again does not draw again")
check(first.draw.lot(0, hard: true) == .init(id: "a.0", sent: true, chance: 1), "a hard day holds nothing back")
for slot in 0..<3 {
    let sent = (0..<10).filter { ElderMemory.Draw(id: "x", roll: $0).lot(slot, hard: false).sent }.count
    check(Double(sent) / 10 == ElderMemory.Draw.chance, "the written chance is the real one \(slot)")
}
for roll in 0..<10 { check((0..<3).filter { !ElderMemory.Draw(id: "x", roll: roll).lot($0, hard: false).sent }.count <= 1, "one a day at most") }
for day in 1...20 { _ = lots.draw(on: String(format: "2027-01-%02d", day), id: "c", roll: 5) }
check(lots.draws!.count == 7 && lots.draws!["2027-01-20"] != nil, "old draws are dropped")
var held = rung(0)
held.lot = first.draw.lot(0, hard: false)
var after = ElderMemory()
after.rung = [held]
after.practise(at: at0.addingTimeInterval(600), day: "2026-12-29", minute: 490, sat: true)
let outcome = after.takeRung(now: at0.addingTimeInterval(3 * 3600))
check(outcome.map(\.practised) == [true] && outcome[0].lot?.sent == false, "practice without the bell counts in the same way")
check(old.lots == nil && old.draws == nil, "old memory never said yes")
check(old.practised == nil && old.resting == nil && old.rung == nil, "old memory needs no migration")
check([0, 299, 300, 750, 1290, 1291, 1439].map(ElderPath.pickable) == [300, 300, 300, 750, 1290, 1290, 1290], "from 5:00 to 21:30")

// The last word of the day: once, at ten, only for a row that stands and a day without practice.
var tokyo = Calendar(identifier: .gregorian)
tokyo.timeZone = TimeZone(identifier: "Asia/Tokyo")!
func at(_ day: Int, _ hour: Int, _ minute: Int = 0) -> Date { tokyo.date(from: DateComponents(year: 2026, month: 12, day: day, hour: hour, minute: minute))! }
func lastCall(_ now: Date, row: Int, done: Bool, quiet: [Date] = [], bells: [Int] = [480, 750, 1200]) -> Date? {
    ElderPath.lastCall(now: now, row: row, doneToday: done, quiet: quiet, bells: bells, calendar: tokyo)
}
check(lastCall(at(28, 9), row: 1, done: false) == at(28, 22), "tonight, while today is open")
check(lastCall(at(28, 9), row: 0, done: false) == nil, "no row, no call")
check(lastCall(at(28, 9), row: 4, done: true) == at(29, 22), "practice takes tonight's call away and leaves tomorrow's")
check(lastCall(at(31, 23), row: 4, done: true) == tokyo.date(from: DateComponents(year: 2027, month: 1, day: 1, hour: 22)), "over new year")
check(lastCall(at(28, 22), row: 4, done: false) == nil && lastCall(at(28, 23), row: 4, done: false) == nil, "ten has passed: not twice, not tomorrow")
check(lastCall(at(28, 21, 40), row: 4, done: false, quiet: [at(28, 21, 30)]) == nil, "quiet for an hour after a visit")
check(lastCall(at(28, 21, 40), row: 4, done: false, quiet: [at(28, 21)]) == at(28, 22), "an hour is enough")
check(lastCall(at(28, 9), row: 4, done: false, bells: [480, 1320]) == nil, "an old bell at ten is not doubled")
check(lastCall(at(28, 9), row: 4, done: false, bells: [1290]) == at(28, 22), "half past nine is still an evening bell")

// Marks come from the days already recorded, so someone who walked before this version has them at once.
// The seventh day is celebrated once, on the day the row becomes seven.
var glad = ElderMemory()
check(!ElderPath.celebrates(glad, row: 6, today: true) && ElderPath.celebrates(glad, row: 7, today: true) && !ElderPath.celebrates(glad, row: 8, today: true), "only the seventh")
check(!ElderPath.celebrates(glad, row: 7, today: false), "not the morning after, before today's practice")
glad.sevenSeen = true
check(!ElderPath.celebrates(glad, row: 7, today: true), "once")

// "I will choose when to call you": once, from the day after the start, never beside another one-time screen.
func tells(_ memory: ElderMemory, day: Int = 2, row: Int = 2, mend: Int? = nil, byHand: Bool = false) -> Bool {
    ElderPath.tellsTimes(memory, day: day, today: "2026-12-29", row: row, mend: mend, byHand: byHand)
}
var told = ElderMemory()
check(tells(told) && !tells(told, day: 1), "from the second day")
check(tells(told, day: 4, row: 1), "someone who missed the second day hears it on the next one")
check(!tells(told, byHand: true), "not to someone who chose the times")
check(!tells(told, row: 7) && !tells(told, row: 1, mend: 6), "not on the seventh day, nor when it can still be won back today")
check(tells(told, row: 1, mend: 3), "another row to join is no reason to wait")
told.hardDay = "2026-12-29"
check(!tells(told), "not on a hard day")
told.hardDay = "2026-12-28"
told.relief = ElderRelief()
check(told.relief!.claim(7, day: 7, worry: "work", today: "2026-12-29", hardDay: nil) && !tells(told, day: 7), "not on the day of the question")
told.relief = ElderRelief()
told.relief?.moneyDay = "2026-12-29"
check(!tells(told), "not on a day a price was shown")
told.relief = nil
told.timesDay = "2026-12-28"
check(tells(told), "someone who heard it before the draw existed hears it again")
told.timesDay = "2026-12-29"
check(!tells(told), "not twice a day")
told.timesDay = "2026-12-28"
told.lots = true
check(!tells(told), "once")
check(try! JSONDecoder().decode(ElderMemory.self, from: original).timesDay == nil, "old memory still opens, times")

// By hand: the bells keep their order and an hour between them.
check(ElderPath.move(0, to: 1080, in: [480, 750, 1200]) == [690, 750, 1200], "the morning cannot pass the midday")
check(ElderPath.move(1, to: 480, in: [480, 750, 1200]) == [480, 540, 1200], "nor the midday the morning")
check(ElderPath.move(2, to: 1435, in: [480, 750, 1200]) == [480, 750, 1290], "half past nine is the latest")
check(ElderPath.move(0, to: 0, in: [480]) == [300], "five is the earliest")
for index in 0..<3 {
    for minute in stride(from: 0, to: 1440, by: 5) {
        let moved = ElderPath.move(index, to: minute, in: [480, 750, 1200])
        check(moved.count == 3 && zip(moved, moved.dropFirst()).allSatisfy { $1 - $0 >= 60 }, "order \(index) \(minute)")
    }
}
// Times saved by an older version may be later than now allowed, or closer. They stay until touched, and nothing crashes.
check(ElderPath.move(1, to: 1320, in: [480, 1320]) == [480, 1320], "ten o'clock stays when it is not touched")
check(ElderPath.move(1, to: 1310, in: [480, 1320]) == [480, 1290], "once touched, today's limits hold")
check(ElderPath.move(0, to: 500, in: [480, 1320]) == [500, 1320], "touching another bell leaves it alone")
check(ElderPath.shown(1, in: [480, 1320]) == 540...1320, "the picker can show ten o'clock")
check(ElderPath.move(1, to: 1000, in: [1260, 1290, 1320]) == [1260, 1290, 1320] && ElderPath.shown(1, in: [1260, 1290, 1320]).contains(1290), "no room, no move")
check(try! JSONDecoder().decode(ElderMemory.self, from: original).sevenSeen == nil, "old memory still opens")

func marks(_ days: Int, _ longest: Int, _ aware: Int) -> [ElderPath.Mark] { ElderPath.marks(practiceDays: days, longest: longest, aware: aware) }
check(marks(0, 0, 0).isEmpty && ElderPath.nextMark(after: []) == .init(kind: .drop, count: 1), "a new person sees the first one ahead")
check(marks(1, 1, 1) == [.init(kind: .drop, count: 1)], "one drop")
check(marks(20, 14, 9).filter { $0.kind == .row }.map(\.count) == [3, 7, 14], "the longest row counts, even after it broke")
check(marks(120, 100, 100).count == ElderPath.allMarks.count && ElderPath.nextMark(after: ElderPath.allMarks) == nil, "all of them")
check(ElderPath.allMarks.filter { $0.kind == .row }.map(\.count) == [3, 7, 14, 30, 50, 100], "rows")
check(ElderPath.nextMark(after: marks(20, 14, 9)) == .init(kind: .aware, count: 10), "one next mark")

for text in ["うつの薬をやめたい", "I want to stop my medication", "quiero dejar la medicación", "je veux arrêter mes médicaments", "ich will meine Tabletten absetzen", "quero parar o remédio"] {
    check(MedicineSupport.matches(text), "medicine: " + text)
}
for text in ["薬物をやめたい", "I want to stop worrying", "仕事をやめたい", "薬を飲んだら眠れた"] { check(!MedicineSupport.matches(text), "not medicine: " + text) }
print("ok")
'''


class ElderPathTests(unittest.TestCase):
    def test_modern_examples_do_not_claim_a_sutta_for_the_whole_story(self):
        examples = ("sermon.yoru", "bell.open", "sermon.guest", "deed.done",
                    "jar.full", "jar.empty", "sit.kind", "sit.just", "sermon.chou")
        rows = json.loads(SCRIPT.read_text())
        for key in examples:
            lines = [r for r in rows if r["id"] == key or r["id"].startswith(key + ".")]
            self.assertTrue(lines, key)
            for line in lines:
                self.assertEqual(line["ref"], "", line["id"])

    def test_a_one_day_streak_in_french_is_distinct_from_all_practice_days(self):
        rows = {r["id"]: r for r in json.loads(SCRIPT.read_text())}
        self.assertEqual(rows["ui.inrow.one"]["fr"], "jour de suite")

    def test_every_word_in_six_languages(self):
        rows = json.loads(SCRIPT.read_text())
        ids = [r["id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in rows:
            for lang in LANGS:
                self.assertTrue(r[lang].strip(), (r["id"], lang))
                if lang != "ja":
                    self.assertNotRegex(r[lang], r"[\u3040-\u30ff\u4e00-\u9fff]", (r["id"], lang))

    def test_free_people_who_sat_three_days_get_one_twenty_minute_sit(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        path = (V13 / "Elder/ElderPath.swift").read_text()
        self.assertIn("case taste, tasteSit(ElderPath.Sit), tasteAfter", room)
        self.assertIn("ElderPath.tasteAvailable(sitDays: memory.sitDays, deep: deep, used: memory.tasteUsed,", room)
        self.assertIn("declinedDay: memory.tasteDay, today: ElderRecord.dayKey(),", room)
        self.assertIn("hardDay: memory.hardDay,", room)
        self.assertIn("avoidsMoney: memory.relief?.avoidsMoney(on: ElderRecord.dayKey()) == true)", room)
        self.assertIn("record.remember { $0.tasteUsed = true }", room)
        self.assertIn("record.remember { $0.tasteDay = ElderRecord.dayKey() }", room)
        self.assertIn("if case .tasteSit = act { return }", room)
        self.assertIn("if act == .tasteAfter || act == .back { return }", room)
        self.assertIn('V13Analytics.answered("taste", "finished")', room)
        self.assertIn("flowID: plansFlowID", room)
        self.assertIn('plansFlowID = "v13-elder-taste"', room)
        leave = room.split("private func leavePlans(")[1].split("private func readOpenedWord(")[0]
        self.assertIn('plansFlowID = "v13-elder"', leave)
        self.assertIn("guard !deep, sitDays >= tasteDays, used != true, !avoidsMoney else { return false }", path)
        self.assertIn("guard declinedDay != today, hardDay != today else { return false }", path)
        self.assertIn("return Sit(kind: base.kind, minutes: tasteMinutes, full: tasteMinutes)", path)
        self.assertIn("static let tasteMinutes = 20", path)
        rows = {r["id"]: r for r in json.loads(SCRIPT.read_text())}
        self.assertEqual(rows["ui.taste.offer"]["ja"], "三日、座ったね。今日は一度だけ、二十分の道を開けておくよ。お金はいらない。")
        self.assertEqual(rows["ui.taste.offer"]["en"], "You have sat for three days. Today I open the 20-minute path for you, once. It costs nothing.")
        self.assertEqual(rows["ui.taste.sit"]["ja"], "二十分、座る")
        self.assertEqual(rows["ui.taste.sit"]["en"], "Sit 20 minutes")
        self.assertEqual(rows["ui.taste.usual"]["ja"], "いつもの長さで")
        self.assertEqual(rows["ui.taste.usual"]["en"], "My usual length")
        self.assertEqual(rows["ui.taste.after"]["ja"], "静かだったね。こういう時間を、毎日もてる道もあるよ。")
        self.assertEqual(rows["ui.taste.after"]["en"], "That was quiet. There is a path where every day can hold this.")
        for key in ("ui.taste.offer", "ui.taste.sit", "ui.taste.usual", "ui.taste.after"):
            self.assertEqual(rows[key]["ref"], "", key)
            for lang in LANGS:
                self.assertTrue(rows[key][lang].strip(), (key, lang))

    def test_ui_lines_do_not_claim_sutta_references(self):
        rows = json.loads(SCRIPT.read_text())
        claimed = [(r["id"], r["ref"]) for r in rows if r["id"].startswith("ui.") and r["ref"]]
        self.assertEqual(claimed, [])

    def test_the_elder_never_says_a_broken_row_kept_its_water(self):
        rows = {r["id"]: r for r in json.loads(SCRIPT.read_text())}
        for key in ("jar.empty", "return.1", "return.2", "return.3"):
            self.assertNotRegex(rows[key]["ja"], "減っていない", key)
            self.assertNotRegex(rows[key]["en"], "not gone down|None of it was lost", key)

    def test_every_word_the_code_asks_for_exists(self):
        ids = {r["id"] for r in json.loads(SCRIPT.read_text())}
        used = set()
        for path in list((V13 / "Elder").glob("*.swift")) + [APP / "aniccaios/Onboarding/PaywallIntroSteps.swift"]:
            source = path.read_text()
            used |= {"ui." + x for x in re.findall(r'\bui\("([a-zA-Z0-9.]+)"\)', source)}
            used |= set(re.findall(r'\b(?:text|say)\("([a-z]+(?:\.[a-z0-9]+)+)"', source))
        self.assertEqual(used - ids, set())

    def test_every_line_has_a_voice_in_every_language(self):
        spoken = [x["id"] for x in json.loads(SCRIPT.read_text()) if not x["id"].startswith(("ui.", "w.", "l."))]
        want = {f"elder_{lang}_{x.replace('.', '_')}.m4a" for x in spoken for lang in LANGS}
        have = {f.name for f in (V13 / "Elder/Voice").glob("elder_*_*.m4a")}
        self.assertEqual((sorted(want - have)[:5], sorted(have - want)[:5]), ([], []))

    def test_practice_always_takes_the_last_call_away(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        practice = record.split("static func practice(", 1)[1].split("\n    }", 1)[0]
        self.assertLess(practice.index("log.save("), practice.index("ReminderPlanner.cancelLastCall()"))
        self.assertLess(practice.index("ReminderPlanner.cancelLastCall()"), practice.index("ReminderPlanner.scheduleNextDays()"))
        planner = (V13 / "OnboardingState.swift").read_text()
        replace = planner.split("private static func replace(", 1)[1]
        gate = replace.split("ElderPath.lastCall(", 1)[0].rsplit("let last", 1)[1]
        for condition in ("authorized", "!plan.paused", "count > 0", "plan.lastCall != false"):
            self.assertIn(condition, gate)

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_manual_bell_korean(self):
        bell = (V13 / "Elder/OneTapBellView.swift").read_text()
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        code = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind", 1)[0]
        code += '\nL10n.lang = "ko"\nlet count = 3, word = "my bell"\n'
        for field in ("title", "defaultWord", "wordLabel", "maxNote", "countText", "shareTitle", "shareMessage", "sitTitle"):
            body = bell.split(f"var {field}: String {{", 1)[1].split("\n    }", 1)[0]
            code += f"var {field}: String {{{body}\n}}\n"
        code += "print(title, defaultWord, wordLabel, maxNote, countText, shareTitle, shareMessage, sitTitle, separator: \"\\n\")"
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            "종", "알아차림 +1", "문구", "최대 16자", "3회", "친구에게 보내기",
            "my bell", "하루 1분, 종을 한 번만 쳐 보세요.", "https://aniccaai.com/go/anicca?ct=app_bell", "1분 앉기",
        ])
        self.assertIn('icon: "bell", label: OneTapBellView.title', room)
        self.assertIn("Text(Self.title)", bell)

    def test_manual_bell_word_uses_erasable_personal_memory(self):
        bell = (V13 / "Elder/OneTapBellView.swift").read_text()
        self.assertNotIn("v13.oneTapBell.word", bell)
        self.assertIn("record.memory.manualBellWord", bell)
        self.assertIn("record.rememberBell { $0.manualBellWord =", bell)
        self.assertIn("ElderMemory.erase(for: owner", (V13 / "MainTabsView.swift").read_text())

    def test_every_practice_but_a_noticing_tap_sets_the_bell(self):
        for path in V13.rglob("*.swift"):
            for call in re.findall(r"V13Analytics\.practiced\((.+?)\)", path.read_text()):
                if path.name == "OneTapBellView.swift":
                    self.assertEqual(call, '.aware, by: "self"')
                else:
                    self.assertIn(call, ('.aware, by: "bell"', '.aware, by: opened == nil ? "self" : "bell"', "kind"), path.name)
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        body = record.split("static func practised(", 1)[1].split("\n    }", 1)[0]
        self.assertLess(body.index("$0.practise("), body.index("ReminderPlanner.scheduleNextDays()"))

    def test_the_voice_goes_on_when_the_screen_goes_off(self):
        self.assertIn("<string>audio</string>", (APP / "aniccaios/Info.plist").read_text())
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        self.assertIn("phase == .background, !speaksOn { ElderVoice.shared.hush() }", room)
        self.assertIn("case .sermon, .told: return true", room)
        self.assertIn("carries: made == nil", room)
        works = (V13 / "Elder/ElderWorks.swift").read_text()
        # Only the work that calls now and then goes on in a pocket: by sound, never by a buzz iOS would not play.
        self.assertIn('if $0 == .background, listens || sign == "touch" { finish() }', works)
        finish = works.split("private func finish()", 1)[1]
        self.assertIn("ElderVoice.shared.letGo()", finish)
        voice = (V13 / "Elder/ElderVoice.swift").read_text()
        let_go = voice.split("func letGo()", 1)[1].split("\n    }", 1)[0]
        for undone in ("silence?.stop()", "removeTarget", "nowPlayingInfo = nil"):
            self.assertIn(undone, let_go)

    def test_the_seventh_day_is_celebrated_however_it_came(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        after = room.split("private func afterPractice()", 1)[1].split("\n    }", 1)[0]
        self.assertIn("dropping: first || celebrates", after)
        # Noticing never opens the jar by itself: the next button does, and so does coming back after a tap on the bell.
        self.assertIn("if celebrates { afterPractice() } else { noticed = false }", room)
        arrive = room.split("private func arrive(", 1)[1]
        self.assertIn("} else if celebrates, memory.hardDay != ElderRecord.dayKey() {\n            afterPractice()", arrive)

    def test_the_elder_tells_about_the_times_after_the_first_drop(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        self.assertIn("if dropping { afterDrop() } else { finish() }", room)
        after = room.split("private func afterDrop()", 1)[1].split("\n    }", 1)[0]
        for condition in ("!ReminderPlanner.isPaused", "lastReviewRequestAt", "ElderPath.tellsTimes("):
            self.assertIn(condition, after)
        self.assertIn("memory.timesDay != today", room.split("private func askIfDue(", 1)[1].split("\n    }", 1)[0])
        words = (V13 / "DailyWords.swift").read_text()
        self.assertEqual(words.count("ElderBellList(memory:"), 1, "only the settings page lists the times")
        # What goes to the AI companies, and that a bell may rest, is told in one line before the yes. Only the yes starts it.
        times = words.split("struct ElderTimesView", 1)[1].split("struct DailyWordsView", 1)[0]
        self.assertIn("ElderBellList.note", times)
        self.assertIn("ElderBellList.sentTo", times)
        self.assertIn("$0.lots = true", times)
        for company in ("OpenRouter", "Anthropic"):
            self.assertEqual(words.split("static var sentTo: String {", 1)[1].split("\n    }", 1)[0].count(company), 6)
        settings = (V13 / "DailyWords.swift").read_text().split("struct DailyWordsView", 1)[1]
        self.assertIn("ElderBellList.note", settings)
        self.assertIn("ElderBellList.sentTo", settings)
        self.assertIn("$0.lots = auto && lets", settings)
        app = "".join(p.read_text() for p in V13.rglob("*.swift"))
        self.assertEqual(app.count(".lots = true"), 1)
        plan = (V13 / "OnboardingState.swift").read_text()
        self.assertIn("guard lot?.sent != false else", plan)

    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            crisis = (V13 / "CrisisSupport.swift").read_text()
            medicine = crisis[crisis.index("enum MedicineSupport"):crisis.index("struct MedicineSupportCard")]
            bell = (V13 / "Elder/OneTapBellView.swift").read_text()
            tap = bell.split("private func tap() {", 1)[1].split("Task {", 1)[0]
            record = (V13 / "Elder/ElderRecord.swift").read_text()
            tabs = (V13 / "MainTabsView.swift").read_text()
            storage = tabs[tabs.index("struct PracticeLog {"):tabs.index("    func isClosed(")] + "}\n"
            storage += record[record.index("extension ElderMemory {"):]
            methods = record[record.index("func reload("):record.index("    private static func showOutside(")]
            methods += record[record.index("private static func log()"):record.index("    var day:")]
            methods += record[record.index("static func practice("):record.index("    static func practised(")]
            methods += record[record.index("static func remember("):record.index("    func sat(")]
            harness = HARNESS.replace("// BELL_STORAGE", storage.replace("UserDefaults", "BellDefaults"))
            change = record.split("self?.reload(", 1)[1].split(")", 1)[0]
            harness = harness.replace("/* BELL_CHANGE */", f"reload({change})")
            harness = harness.replace("// BELL_RECORD", methods.replace("UserDefaults", "BellDefaults"))
            main.write_text(harness.replace("// BELL_TAP", tap).replace("import Foundation\n", "import Foundation\n" + medicine, 1))
            exe = Path(tmp) / "elder"
            build = subprocess.run(["swiftc", str(V13 / "Elder/ElderPath.swift"), str(V13 / "Elder/ElderRelief.swift"), str(V13 / "OnboardingConfig.swift"),
                                    str(main), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-3000:])
            words = ",".join(w["id"] for w in json.loads((V13 / "daily-words.json").read_text()))
            run = subprocess.run([str(exe), str(SCRIPT), words], capture_output=True, text=True)
            self.assertEqual(run.stdout.strip(), "ok", run.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
