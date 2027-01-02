"""Run the elder's real decisions (what to offer, how long to sit, when to stay quiet) on this machine."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios/V13"
SCRIPT = V13 / "Elder/elder-script.json"
VOICE_LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")
TEXT_LANGS = VOICE_LANGS

HARNESS = r'''
import Foundation
func check(_ condition: @autoclosure () -> Bool, _ message: String) { if !condition() { print("FAIL " + message); exit(1) } }
let data = try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let lines = ElderScript.decode(data)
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
    func bool(forKey key: String) -> Bool { data[key] as? Bool ?? false }
    func set(_ value: Bool, forKey key: String) { data[key] = value }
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
    static func replanBells(for owner: ChatClient.Owner) { calls += 1 }
    static func cancelLastCall() { calls += 1 }
    static func scheduleNextDays() { calls += 1 }
}
struct ElderVoice {
    static let shared = ElderVoice()
    static var rings = 0
    func tapBell() { Self.rings += 1 }
}
enum V13Analytics {
    static func milestone(_ m: PracticeProgress.Milestone) {}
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
record.reload()
ElderRecord.updates = 0
var count = 0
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
tapBell()
check(!showingFirst && record.days[ElderRecord.today]?.aware == 3 && V13Analytics.events == 2, "closing the card persists through a restart")
ElderRecord.today = "2026-12-29"
ElderRecord.afterNotice = "2026-12-30"
tapBell()
check(showingFirst && record.memory.manualBellDay == "2026-12-29" && record.days["2026-12-29"]?.aware == 1, "midnight during a tap must not spend tomorrow's bell")
ElderRecord.afterNotice = nil
ChatClient.person = .guest("two")
record.reload()
check(record.memory.manualBellDay == nil, "another person has not rung the bell")
let otherMemory = PracticeLog.storageKey(for: ChatClient.person)! + ".elder"
bellStore.data[otherMemory] = damaged
record.rememberBell { $0.manualBellDay = "another day" }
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
let beforeAck = ReminderPlanner.calls
record.remember { $0.deedAcknowledgedDay = ElderRecord.dayKey() }
check(ReminderPlanner.calls == beforeAck + 1, "replace the pending deed on first acknowledgement")
record.remember { $0.deedAcknowledgedDay = ElderRecord.dayKey() }
check(ReminderPlanner.calls == beforeAck + 1, "do not reschedule the same acknowledgement twice")


ChatClient.person = .guest("deed")
let dayOfOffer = "2026-12-31"
ElderRecord.today = dayOfOffer
record.reload()
let deedWeek = ElderPath.week(ending: dayOfOffer)
let offered = ElderPath.deed(record.memory, week: deedWeek, skip: 0, lines: lines)!
check(!record.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "opening is not completing")
record.acknowledgeDeed(offered.id, on: dayOfOffer)
record.acknowledgeDeed(offered.id, on: dayOfOffer)
check(record.memory.deedTurn == 1 && record.memory.deeds.isEmpty && record.days[dayOfOffer]?.deeds == nil, "acknowledge once without practice")
let reloaded = ElderRecord()
reloaded.reload()
check(ElderPath.deed(reloaded.memory, week: deedWeek, skip: 0, lines: lines)?.id == offered.id, "same deed on reopen")
ElderRecord.today = "2027-01-01"
check(!record.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "yesterday cannot become a deed today")
let tomorrow = ElderPath.week(ending: ElderRecord.today)
check(ElderPath.deed(reloaded.memory, week: tomorrow, skip: 0, lines: lines)?.kind == "keep", "rotate without a completion")
ElderRecord.today = dayOfOffer
ChatClient.person = .guest("other")
check(!record.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "other person cannot claim it")
ChatClient.person = .guest("deed")
bellStore.refused = PracticeLog.storageKey(for: ChatClient.person)
check(!record.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "failed save is not a completion")
bellStore.refused = nil
check(record.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "confirmed by the same person")
check(!reloaded.completeDeed(offered.kind, id: offered.id, on: dayOfOffer), "stale view cannot double count")
reloaded.reload()
check(reloaded.days[dayOfOffer]?.deeds == 1 && reloaded.memory.deeds[dayOfOffer] == [offered.kind], "count only the confirmed deed")
check(ElderPath.deed(reloaded.memory, week: deedWeek, skip: 0, lines: lines)?.id == offered.id, "completed proposal stays fixed")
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
// AI tells its own story. Only the closing precept uses the matching menu.
check(Set(ElderPlan.cards.values).count == ElderPlan.cards.count, "one menu per AI teaching")
for (name, teaching) in ElderPlan.cards {
    let menu = ElderPath.menus[name]!
    for heard in 0..<5 {
        check(ElderPath.precept(for: nil, teaching: teaching, heard: heard, hard: nil) == menu.precept, "precept for \(teaching)")
        check(ElderPath.precept(for: nil, teaching: teaching, heard: heard, hard: "body") == "body", "last night's precept has priority")
    }
}
check(ElderPath.precept(for: nil, teaching: "unmapped", heard: 2, hard: nil) == ElderPath.precept(heard: 2, hard: nil), "unknown teaching keeps the old order")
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
check(bell(750, "2026-12-28") == "worry-2" && bell(1200, "2026-12-28") == "bell.forgot", "no question about a sermon not heard")
check(ElderPath.menuBell(menuDay, on: "2026-12-29", today: "2026-12-28", minute: 1200, last: 1200) == "nudge.give", "every other evening, the good deed the week lacks")
menuDay.deedAcknowledgedDay = "2026-12-29"
check(bell(1200, "2026-12-29", "2026-12-29") == "bell.forgot", "no second deed after acknowledging")
check(bell(1200, "2026-12-31", "2026-12-29") == "nudge.give", "keep later suggestions")
menuDay.deedAcknowledgedDay = nil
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
let completedDay = T(aware: 1, minutes: 3, deeds: 1, mirrored: true, heard: true)
check(ElderPath.offer(hour: 7, today: T()) == .sermon, "morning sermon")
check(ElderPath.offer(hour: 7, today: T(heard: true)) == .sit, "then sit")
// The approved day: noon is a good deed, then a walk. Night is the bedtime talk, and nothing is asked before it.
check(ElderPath.offer(hour: 13, today: T()) == .deed && ElderPath.offer(hour: 13, today: T(aware: 1)) == .deed, "noon deed first")
check(ElderPath.offer(hour: 13, today: T(deedAcknowledged: true)) == .walk, "then walk")
check(ElderPath.offer(hour: 13, today: T(minutes: 5, deedAcknowledged: true)) == .aware, "then noticing")
check(ElderPath.offer(hour: 18, today: T()) == .sit, "evening sit")
for hour in [21, 22, 23, 0, 2, 3] {
    check(ElderPath.offer(hour: hour, today: T()) == .bedtime && ElderPath.offer(hour: hour, today: completedDay) == .bedtime, "bedtime talk at night \(hour)")
}
check(ElderPath.offer(hour: 22, today: T(bedtime: true)) == .jar, "the jar once it is told")
check(ElderPath.offer(hour: 2, today: T(bedtime: true)) == .night, "deep night asks for nothing")
check(ElderPath.offer(hour: 9, today: T(aware: 1, minutes: 3, heard: true)) == .done, "enough is enough")
// One long talk a day, from the elder, after the day's practice and only where there is a voice for it.
check(ElderPath.offer(hour: 13, today: T(aware: 1, minutes: 3, deeds: 1, heard: true, long: true)) == .long, "one long talk")
check(ElderPath.offer(hour: 9, today: T(aware: 1, minutes: 3, heard: true, long: true)) == .long, "in the morning too")
check(ElderPath.offer(hour: 13, today: T(long: true)) == .deed && ElderPath.offer(hour: 22, today: T(long: true)) == .bedtime, "never in front of the day's practice")
let talks = ["walk", "gift", "lute", "bowl", "drop", "raft", "night"]
var longHeard: [String] = []
for day in 0..<14 {
    let name = ElderPath.longTalk(talks, told: longHeard)!
    check(name != "night", "the night talk is for the night")
    check(longHeard.suffix(5).contains(name) == false, "six days, six talks \(day)")
    longHeard.append(name)
}
check(ElderPath.longTalk([], told: []) == nil, "no voice, no offer")
// The night that runs past midnight is one night.
var sleepy = ElderMemory()
let lateNight = DateComponents(calendar: Calendar(identifier: .gregorian), timeZone: TimeZone(identifier: "Asia/Tokyo"), year: 2026, month: 12, day: 28, hour: 23).date!
var japan = Calendar(identifier: .gregorian); japan.timeZone = TimeZone(identifier: "Asia/Tokyo")!
sleepy.bedtimeAt = lateNight
check(sleepy.slept(now: lateNight.addingTimeInterval(4 * 3600), calendar: japan), "3 in the morning is the same night")
check(!sleepy.slept(now: lateNight.addingTimeInterval(22 * 3600), calendar: japan), "the next evening is another")

for hour in 0..<24 {
    check((ElderPath.offer(hour: hour, today: completedDay) == .done) == (4..<17).contains(hour), "walk after daytime practice")
}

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
        let daytime = (4..<21).contains(hour)
        check(ElderPath.canChooseLength(hour: hour) == daytime, "daytime only")
        let automatic = ElderPath.sit(days: 0, level: nil, worry: nil, hour: hour, deep: deep)
        for length in options + [0, 17, 61] {
            let choice = ElderPath.sit(days: 0, level: nil, worry: nil, hour: hour, deep: deep, chosenMinutes: length)
            let allowed = daytime && (deep || length <= 15)   // free people choose up to fifteen
            let expected = allowed && options.contains(length) ? ElderPath.Sit(kind: automatic.kind, minutes: length, full: length) : automatic
            check(choice == expected, "first day length")
        }
    }
}
let shorter = ElderPath.sit(days: 180, level: nil, worry: nil, hour: 8, deep: true, chosenMinutes: 5)
check(shorter.minutes == 5 && shorter.full == 5, "short choice has no upsell")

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

// Most days are plain sitting. One new thing a week, never at night, on a hard day or without sound.
// The same two buttons work for a menu item or a two-minute suggestion.
for preset in [0, 2] {
    let notice = ElderPath.Sit(kind: "notice", minutes: preset, full: preset)
    let short = notice.workLength(pick: 2, wentOn: false)
    let long = notice.workLength(pick: 0, wentOn: false)
    let continued = notice.workLength(pick: 0, wentOn: true)
    check(short.seconds == 120 && short.label == "2min", "choose two minutes regardless of plan")
    check(!short.canContinue(saved: 0) && !short.canContinue(saved: 119) && short.canContinue(saved: 120), "only a saved, finished two minutes")
    check(long.seconds == 43200 && long.label == "until_stop" && !long.canContinue(saved: 120), "no two-minute or one-hour stop")
    check(continued.previous == 120 && continued.seconds + Double(continued.previous) == long.seconds, "keep elapsed time once")
    check(!continued.canContinue(saved: 120) && continued.label == "until_stop", "no second continuation")
}
let soundWork = ElderPath.Sit(kind: "beat", minutes: 5, full: 5).workLength(pick: nil, wentOn: false)
check(soundWork.seconds == 300 && !soundWork.canContinue(saved: 120) && soundWork.canContinue(saved: 300), "five finished minutes of sound can go on")
let soundOn = ElderPath.Sit(kind: "gong", minutes: 5, full: 5).workLength(pick: 0, wentOn: true)
check(soundOn.seconds == 10500 && soundOn.previous == 300 && !soundOn.canContinue(saved: 300), "sound goes on for up to three hours")
let longBeats = ElderBeats(spacing: .jitter, seed: 7)
let manyBeats = longBeats.count(total: 10800)
check(manyBeats > 1500 && manyBeats < 4096, "three hours of sounds")
check((0..<manyBeats).allSatisfy { (2.0...10.0).contains(longBeats.onset($0 + 1) - longBeats.onset($0)) }, "every gap is two to ten seconds")
let plain = ElderPath.Sit(kind: "breath", minutes: 3, full: 3)
// Sunday is day 1. Day 11 of sitting falls on a Sunday here, so each number below is one real day.
func handed(_ days: Int, hour: Int = 9, sound: Bool = true, hard: Bool = false, recent: [ElderPlan.Did] = []) -> String {
    ElderPath.variety(plain, days: days, weekday: (days - 11 + 70) % 7 + 1, hour: hour, sound: sound, hard: hard, recent: recent).kind
}
check((0..<4).allSatisfy { handed($0) == "breath" }, "the first days are plain sitting")
check((11..<18).map { handed($0) } == ["beat", "breath", "breath", "breath", "stroll", "stand", "notice"], "each weekday has its own work")
check(handed(18) == "breath" && handed(25) == "beat", "the sounding work comes every other Sunday")
check((4..<32).allSatisfy { handed($0, hour: 22) == "breath" && handed($0, hard: true) == "breath" }, "nothing new at night or on a hard day")
check((4..<32).allSatisfy { handed($0, sound: false) != "beat" }, "without sound no sounding work")
check(ElderPath.variety(plain, days: 11, weekday: 1, hour: 9, sound: true, hard: false).minutes == 5, "five minutes with the sound")
check((1...7).filter { ElderPath.bites(weekday: $0) } == [3], "Tuesday is the first bite")
// What one has kept at is shown more often: three times a week, never two days running.
for (kept, shown) in [("notice", "notice"), ("stand", "stand"), ("walk", "stroll"), ("beat", "beat")] {
    let recent = (0..<8).map { _ in ElderPlan.Did(minute: 600, kind: kept, minutes: 2) }
    let liked = (11..<32).map { handed($0, recent: recent) }
    check(liked.filter { $0 == shown }.count == 9, "\(kept) three times a week")
    check(zip(liked, liked.dropFirst()).allSatisfy { !($0.0 == shown && $0.1 == shown) }, "\(kept) never two days running")
}
// Two long mornings, or two evenings of kindness, become the usual.
func did(_ minute: Int, _ kind: String, _ minutes: Int) -> ElderPlan.Did { .init(minute: minute, kind: kind, minutes: minutes) }
let mornings = [did(420, "breath", 20), did(1200, "notice", 2), did(430, "body", 22)]
check(ElderPath.habit(recent: mornings, usual: plain, hour: 7, deep: true) == ElderPath.Sit(kind: "breath", minutes: 20, full: 20), "twenty minutes in the morning")
check(ElderPath.habit(recent: mornings, usual: plain, hour: 7, deep: false)?.minutes == 15, "free people keep the free length")
check(ElderPath.habit(recent: mornings, usual: plain, hour: 14, deep: true) == nil, "not at noon")
check(ElderPath.habit(recent: Array(mornings.prefix(2)), usual: plain, hour: 7, deep: true) == nil, "once is not a habit")
let evenings = [did(1290, "kind", 10), did(1300, "kind", 11)]
check(ElderPath.habit(recent: evenings, usual: plain, hour: 21, deep: false) == ElderPath.Sit(kind: "kind", minutes: 10, full: 10), "ten minutes of kindness at night")
check(ElderPath.habit(recent: [did(1290, "kind", 10), did(1300, "breath", 10)], usual: plain, hour: 21, deep: false) == nil, "other sittings do not become kindness")
// Someone who notices on their own gets fewer bells; nobody else does.
var alone = ElderMemory(); alone.lastDay = "2026-12-28"
for n in 0..<16 { alone.moment(on: "2026-12-2\(2 + n % 7)", minute: 600 + n, own: n % 8 != 0) }
check(ElderPath.noticesAlone(alone), "fourteen on their own, two with a bell")
check(ElderPath.bells(alone, usual: [480, 600, 750, 1200]).map(\.why.silent) == [false, true, false, false], "only the second bell rests")
check(ElderPath.bells(alone, usual: [480, 750, 1020, 1200]).map(\.why) == [.new, .new, .new, .new], "it rings on when five hours would pass without one")
var threeOnTheirOwn = alone
threeOnTheirOwn.bells[750] = Array(repeating: false, count: 5)
check(ElderPath.minutes(chosen: nil, usual: [480, 750, 1200], memory: threeOnTheirOwn) == [480, 795, 1200], "keep the old three-bell shift when a rest is cancelled")
for n in 0..<4 { alone.moment(on: "2026-12-28", minute: 700 + n, own: false) }
check(!ElderPath.noticesAlone(alone) && !ElderPath.noticesAlone(ElderMemory()), "leaning on the bell keeps it")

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
// Two groups by lot: the five-second ruler and two to ten seconds at random.
var jitter = ElderBeats(spacing: .jitter, seed: 7)
check(ElderBeats().spacing == .fixed && jitter.spacing == .jitter, "two groups")
check(jitter.onset(0) == 0, "the first sound is at zero")
let beatGaps = (0..<40).map { jitter.onset($0 + 1) - jitter.onset($0) }
check(beatGaps.allSatisfy { $0 >= 2 && $0 <= 10 } && beatGaps.min()! < beatGaps.max()!, "each sound 2 to 10 seconds, not the same gap")
var expectedBeats = 0
while expectedBeats < 100 && jitter.onset(expectedBeats) < 60 { expectedBeats += 1 }
check(jitter.count(total: 60) == expectedBeats && expectedBeats > 5, "beats fit the length")
check(jitter.tap(at: jitter.onset(1) + 0.2) == 1, "a tap lands on its random sound")
check(ElderBeats().onset(3) == 15, "the ruler stays five seconds")

// At the scheduled time, a delayed bell is independent of a tap on its destination beat.
func bells(_ gongs: ElderGongs, lapses: Set<Int>, count: Int = 60) -> [Int] {
    var gongs = gongs, beats = ElderBeats()
    for beat in 0..<count {
        let now = Double(beat) * ElderBeats.gap
        check(beats.shouldPlay(beat, at: now), "request the sound")
        if !lapses.contains(beat) { beats.tap(at: now + 0.2) }
        let ring = gongs.rings(beat, of: count, beats: beats, at: now + 0.7, roll: Double(beat % 5) / 5)
        check(ring == (gongs.rung.last == beat), "only the delivered beat is recorded")
    }
    return gongs.rung
}
let lapses: Set<Int> = [5, 12, 13, 30, 59]
let atOnce = bells(ElderGongs(later: false), lapses: lapses), shifted = bells(ElderGongs(later: true), lapses: lapses)
check(atOnce == [5, 12, 13, 30, 59], "the bell rings at each lapse")
check(shifted.count >= atOnce.count - 1 && shifted != atOnce && !shifted.contains(5) && shifted.allSatisfy { $0 > 5 }, "the same bells at other times")
check(bells(ElderGongs(later: false), lapses: [3, 4, 5, 6, 7, 9]) == [3, 4, 5, 9], "three without a tap, then quiet until a tap")
check(bells(ElderGongs(later: true), lapses: [3, 4, 5, 6, 7]).count == 3, "the later bells stop after three as well")
// A tap for a beat that never sounded cannot change the speed or labels.
func finishBeats(_ played: Int, _ end: Double, _ taps: [Double]) -> (ElderBeats, Int) {
    var b = ElderBeats()
    for t in taps { b.tap(at: t) }
    let count = b.finish(played: played, at: end)
    return (b, count)
}
let (lastBeat, allBeats) = finishBeats(12, 60, [0.875, 59.75])
check(allBeats == 12 && lastBeat.taps == [0: 0.875], "ignore a tap for the thirteenth sound")
check(lastBeat.usual == 0.875 && lastBeat.sway == 0 && lastBeat.marks(12)[0] == .now, "keep the observed baseline")
check(finishBeats(0, -0.1, [-0.2]).0.taps.isEmpty, "no sound yet")
check(finishBeats(2, 9.549, [0.875]).1 == 1, "interrupted while still waiting")
check(finishBeats(2, 9.550, [0.875]).1 == 2, "closed at the next tap boundary")
let (cut, closed) = finishBeats(2, 9.9, [0.875, 9.75])
check(closed == 2 && cut.speeds(closed) == [875, nil] && cut.marks(closed) == [.now, .missed], "a completed miss survives interruption")
let (played, playedCount) = finishBeats(3, 10.2, [0.875, 5.875, 9.75])
check(playedCount == 3 && played.speeds(playedCount) == [875, 875, -250], "keep early taps when the sound did play")

// A delayed task can pass over several unplayed beats. Do not replay or score them.
var resumed = ElderBeats()
check(resumed.shouldPlay(0, at: 0), "initial sound")
resumed.tap(at: 0.875)
resumed.tap(at: 5.5)
for i in 1...2 { check(!resumed.shouldPlay(i, at: 15.1), "do not replay missed deadlines") }
check(resumed.shouldPlay(3, at: 15.1), "resume on the current sound")
resumed.tap(at: 15.975)
let playable = resumed.finish(played: 4, at: 20)
check(playable == 2 && resumed.speeds(playable) == [875,875] && resumed.sway < 0.00001, "unplayed sounds are not missed responses")
// A delayed drop is not a delay by the person. Keep the five-second grid,
// but start the response measurement at the actual request for sound.
var delayed = ElderBeats()
check(delayed.shouldPlay(0, at: 0.04), "play near the first deadline")
check(delayed.tap(at: 0.24) == 0, "respond to the first sound")
check(!delayed.shouldPlay(1, at: 9.3), "skip a drop 4.3s late")
check(!delayed.shouldPlay(2, at: 14.549), "a late drop cannot steal the next response")
check(delayed.shouldPlay(3, at: 15.25), "resume on the next deadline")
check(delayed.tap(at: 15.45) == 3, "attribute to the requested sound")
let issuedCount = delayed.finish(played: 4, at: 20)
check(issuedCount == 2 && delayed.speeds(issuedCount) == [200,200] && delayed.sway < 0.00001, "exclude dispatch jitter")
// A missing answer tells us nothing about the person's state of mind.
check(delayed.endLine(0) == nil && ElderBeats().endLine(12) == nil, "no verdict for empty or unanswered work")
check(delayed.endLine(3) == "work.late", "someone who did tap hears about a missed sound")
check(delayed.endLine(2) == "work.here" && beats.endLine(8) == "work.late", "give feedback only for measured taps")
var anticipates = ElderBeats()
anticipates.tap(at: 4.6)
check(anticipates.shouldPlay(1, at: 5.3) && anticipates.tap(at: 5.5) == 1, "an early tap outside the issued window cannot block the response")
anticipates.tap(at: 9.9)
check(anticipates.shouldPlay(2, at: 10.1) && anticipates.tap(at: 10.3) == nil, "keep a tap just before the issued sound")
check(anticipates.speeds(3) == [nil,200,-200], "anticipation is relative to the sound request")
var boundary = ElderBeats()
check(boundary.shouldPlay(0, at: 0.449) && !boundary.shouldPlay(0, at: 0.449), "play once before the delay limit")
check(!boundary.shouldPlay(1, at: 5.450) && !boundary.shouldPlay(2, at: 10.451), "skip at and after the limit")
boundary.tap(at: 14.6)
boundary.tap(at: 14.9)
boundary.tap(at: 15.0)
check(boundary.shouldPlay(3, at: 15.2) && boundary.speeds(4) == [nil,nil,nil,-300], "first valid anticipation")
var expired = ElderBeats()
for i in 0..<12 { check(!expired.shouldPlay(i, at: 60.1), "no calls after the work ends") }
check(expired.finish(played: 0, at: 60) == 0, "nothing played")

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
check(ElderNotices.wait(roll: 0) == 15 && ElderNotices.wait(roll: 1) == 35, "random wait, as approved")
check(ElderNotices.wait(roll: 0, night: true) == 30 && ElderNotices.wait(roll: 1, night: true) == 70, "longer wait at night")
// While sitting, a bell rings 20 to 40 seconds in, then every 20 to 60, and never runs into the last one.
for roll in [0.0, 0.5, 1.0] {
    for minutes in [1, 5, 60] {
        let total = Double(minutes * 60), bells = ElderPath.sitBells(total: total) { roll }
        check(bells.first == 20 + 20 * roll, "the first bell")
        check(zip(bells, bells.dropFirst()).allSatisfy { abs($1 - $0 - (20 + 40 * roll)) < 0.001 }, "20 to 60 seconds between bells")
        check(bells.allSatisfy { $0 <= total - 20 }, "the last bell stands alone")
    }
}
// Seven seconds after such a bell, the return is the bell's. Each bell answers once.
var sat = ElderNotices()
check(sat.tap(at: 10, bells: [25, 60]) && !sat.tap(at: 27, bells: [25, 60]) && sat.tap(at: 28, bells: [25, 60]), "a bell answers once")
check(sat.tap(at: 70, bells: [25, 60]) && sat.own == 3 && sat.called == 1, "late is one's own")
check(abs(ElderNotices.fitted(20, own: true) - 22) < 0.001 && ElderNotices.fitted(20, own: false) == 16, "further when noticed alone, closer when called")
check(ElderNotices.fitted(10, own: false) == 10 && ElderNotices.fitted(600, own: true) == 600, "never too often, never too late")
var spokenTo = ElderNotices()
spokenTo.call(at: 20); spokenTo.tap(at: 22); spokenTo.call(at: 40); spokenTo.call(at: 60); spokenTo.tap(at: 61)
check(spokenTo.called == 2 && spokenTo.log == ["22+2000", "40-", "61+1000"], "answered and unanswered bells are counted apart")
// A final response window can expire without another call or tap.
for delta in [6.999, 7.0, 7.001, 10.0] {
    for tapped in [false, true] {
        var n = ElderNotices()
        n.call(at: 30)
        if tapped { n.tap(at: 30 + delta) }
        n.finish(at: 30 + delta)
        n.finish(at: 60)
        check(n.passed == (delta >= 7 ? 1 : 0), "count a closed response window exactly once")
        check(n.own == (tapped && delta >= 7 ? 1 : 0) && n.called == (tapped && delta < 7 ? 1 : 0), "do not invent a response")
    }
}
var unanswered = ElderNotices()
unanswered.call(at: 25)
unanswered.call(at: 49)
unanswered.finish(at: 60)
check(unanswered.passed == 2 && unanswered.log == ["25-", "49-"], "count the first and last unanswered calls")
var finalBell = ElderNotices()
finalBell.call(at: 28.5)
finalBell.finish(at: 35.5)
finalBell.finish(at: 60)
check(finalBell.passed == 1 && finalBell.log == ["28-"], "a final unanswered bell is logged exactly once")
var shortBell = ElderNotices()
shortBell.call(at: 28.5)
shortBell.finish(at: 35.499)
shortBell.finish(at: 60)
check(shortBell.passed == 0 && shortBell.log.isEmpty, "exclude an incomplete window even after a second finish")
var bellBoundary = ElderNotices()
bellBoundary.call(at: 30)
bellBoundary.tap(at: 37)
bellBoundary.finish(at: 44)
check(bellBoundary.own == 1 && bellBoundary.passed == 1 && bellBoundary.log == ["30-", "37"], "a late return does not answer the bell")
var overlapped = ElderNotices()
overlapped.call(at: 40)
overlapped.call(at: 46)
overlapped.tap(at: 47)
check(overlapped.log == ["47+1000"] && overlapped.called == 1 && overlapped.passed == 0, "a superseded short window is unmeasured")
func checkGongAndFitting() {
    var g = ElderBeats(), immediate = ElderGongs(later: false)
    func ring(_ beat: Int, at time: Double) -> Bool {
        immediate.rings(beat, of: 60, beats: g, at: time, roll: 0)
    }
    for beat in 0..<3 {
        check(g.shouldPlay(beat, at: Double(beat) * 5 + 0.30), "request the beat")
        let due = g.gongTime(beat, latency: 0.2) ?? 0
        check(abs(due - (Double(beat) * 5 + 1.20)) < 0.000001, "wait from issue, including latency")
        check(ring(beat, at: due), "first three gongs")
        check(!ring(beat, at: due), "no double gong")
    }
    check(g.shouldPlay(3, at: 15) && !ring(3, at: 16), "quiet after three")
    check(g.tap(at: 16.5) == 3, "a late tap can resume gongs")
    check(!g.shouldPlay(4, at: 20.5) && g.gongTime(4, latency: 0) == nil, "skip a stale beat")
    check(g.shouldPlay(5, at: 25.25) && ring(5, at: 26.6), "resume across skipped beats")
    check(g.shouldPlay(6, at: 30), "next beat")
    check(g.tap(at: 30.7) == 6 && !ring(6, at: 30.8), "a tap stops the gong")
    check(g.shouldPlay(7, at: 35) && !ring(7, at: 39.6), "do not catch up at the next beat")
    check(immediate.rung == [0, 1, 2, 4], "skip the same unplayed beat in speeds and gong positions")
    for later in [false, true] {
        var timed = ElderGongs(later: later), run = ElderBeats()
        for beat in 0..<60 {
            let now = Double(beat) * ElderBeats.gap
            if beat == 1 {
                check(!run.shouldPlay(beat, at: now + 0.6), "never count an unissued sound")
                continue
            }
            check(run.shouldPlay(beat, at: now), "on-time beat")
            if beat != (later ? 57 : 59) { run.tap(at: now + 0.15) }
            _ = timed.rings(beat, of: 60, beats: run, at: now + 0.7, roll: 0)
        }
        var partial = run
        let observed = run.finish(played: 60, at: 300)
        check(observed == 59 && timed.rung == [58], "last gong aligns to last issued beat")
        check(run.speeds(observed)[58] == (later ? 150 : nil), "reaction on the intended beat")
        let stopped = partial.finish(played: 60, at: 296)
        check(stopped == (later ? 59 : 58), "never create a miss for an unfinished beat")
    }
    for offset in 2...6 {
        var gongs = ElderGongs(later: true), sequence = ElderBeats()
        let roll = (Double(offset - 2) + 0.25) / 5
        check(sequence.shouldPlay(0, at: 0), "source beat")
        check(!gongs.rings(0, of: 10, beats: sequence, at: 0.7, roll: roll), "wait before counting")
        check(gongs.rung.isEmpty, "stopping while waiting records no bell")
        let target = Double(offset) * ElderBeats.gap
        check(sequence.shouldPlay(offset, at: target), "delayed beat")
        sequence.tap(at: target + 0.1)
        var stale = gongs
        check(!stale.rings(offset, of: 10, beats: sequence, at: target + 4.6, roll: roll) && stale.rung.isEmpty, "do not catch up a delayed bell")
        check(gongs.rings(offset, of: 10, beats: sequence, at: target + 0.7, roll: roll), "due even after an early tap")
        check(!gongs.rings(offset, of: 10, beats: sequence, at: target + 0.8, roll: roll) && gongs.rung == [offset], "count once")
    }
    var slow = ElderBeats()
    check(slow.shouldPlay(0, at: 0) && slow.tap(at: 0.95) == 0, "first response")
    check(slow.shouldPlay(1, at: 5.25), "second beat")
    check(abs((slow.gongTime(1, latency: 0.1) ?? 0) - 6.60) < 0.000001, "use current pace")
    for d in [6.999, 7.0, 7.001] {
        var notice = ElderNotices()
        notice.call(at: 30)
        check(notice.adjusted(20, since: 0) == 20, "neither silence nor truncation is a return")
        notice.tap(at: 30 + d)
        notice.tap(at: 30 + d + 0.01)
        let expected = d < 7 ? 16.0 : 22.0
        check(abs(notice.adjusted(20, since: 0) - expected) < 0.00001, "fit only the first actual response")
        check(notice.adjusted(20, since: 1) == 20, "ignore repeated tapping")
    }
    var closed = ElderNotices()
    closed.call(at: 20)
    closed.finish(at: 27)
    check(closed.adjusted(20, since: 0) == 20, "no answer is not a bell-assisted return")
}
checkGongAndFitting()
check(old.driftGroup == nil && ElderNotices.groups == ["feel", "think"] && ElderNotices.groups.allSatisfy { ElderNotices.choices($0).count == 4 }, "everyone is asked one question")
check(old.bellWait == nil, "old memory starts from the first wait")

let short = ElderPath.cues(kind: "breath", minutes: 5, lines: lines, length: speak).count
let long = ElderPath.cues(kind: "breath", minutes: 60, lines: lines, length: speak).count
check(Double(long) / 60 < Double(short) / 5, "longer sits are quieter")

// Partial sits still count.
var memory = ElderMemory()
check(memory.addSit(seconds: 40, on: "2026-12-25").journal == 0 && memory.spareSeconds == 40, "forty seconds kept")
check(memory.addSit(seconds: 30, on: "2026-12-25").journal == 1 && memory.spareSeconds == 10, "and added up")
check(memory.sitDays == 1, "one day")
var quit = ElderMemory()
_ = quit.addSit(seconds: 60, on: "2026-12-25", finished: false)
check(quit.sitDays == 0 && quit.lastSitDay == nil, "stopping early never lengthens the next sitting")
_ = quit.addSit(seconds: 60, on: "2026-12-25")
check(quit.sitDays == 1, "a finished one on the same day does")
var fragments = ElderMemory()
check(fragments.addSit(seconds: 30, on: "2026-12-25").journal == 0, "a short practice is not a full minute")
check(fragments.addSit(seconds: 30, on: "2026-12-26").journal == 0, "yesterday's seconds stay on yesterday")
let savedFragments = try! JSONEncoder().encode(fragments)
var continued = try! JSONDecoder().decode(ElderMemory.self, from: savedFragments)
check(continued.addSit(seconds: 30, on: "2026-12-26").journal == 1, "finish one minute on the same day after reopening")
check(continued.sitDays == 2, "two days of practice, one credited minute")
var brief = ElderMemory()
check(brief.addSit(seconds: 20, on: "2026-12-25").journal == 0 && brief.addSit(seconds: 40, on: "2026-12-26").journal == 0,
      "sub-threshold time also stays on its own date")

for durations in [[20, 40], [40, 20], [30, 30], [90, 30], [40, 20, 30]] {
    var state = ElderMemory()
    var journal = 0, history = 0
    for duration in durations {
        let delta = state.addSit(seconds: duration, on: "2026-12-25")
        journal += delta.journal
        history += delta.history
        state = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(state))
    }
    check(journal == durations.reduce(0, +) / 60, "the journal includes brief attempts")
    check(history == durations.filter { $0 >= 30 }.reduce(0, +) / 60, "history sums eligible attempts in either order")
    check(state.addSit(seconds: 30, on: "2026-12-26").history == 0, "historical seconds stay on their day")
}
var legacy = ElderMemory()
legacy.spareSeconds = 55
let restored = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(legacy))
var upgraded = restored
check(upgraded.addSit(seconds: 30, on: "2026-12-26") == (0, 0), "unknown date never creates a minute")

var rotating = ElderMemory()
var given = Set<String>()
for turn in 0..<12 {
    rotating.deedTurn = turn
    let suggestion = ElderPath.deed(rotating, week: ["today"], skip: 0, lines: lines)!
    check(suggestion.kind == ["give", "keep", "grow"][turn % 3], "rotate even if a suggestion was only acknowledged")
    given.insert(suggestion.id)
}
check(given.count == 12, "show all twelve before repeating")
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
let mendingLine = ElderPath.jarLine(row: 1, today: true, mend: 1)
check(mendingLine == nil && ElderScript.text(mendingLine).isEmpty, "do not send someone away while mending today")
check(ElderPath.jarLine(row: 0, today: false, mend: 0) == "jar.empty", "an empty jar before the first of the three")
check(ElderPath.jarLine(row: 0, today: false) == "jar.room", "says it is empty")
check(ElderPath.jarLine(row: 12, today: false) == "jar.yet", "today's drop is still to come")
check(ElderPath.jarLine(row: 12, today: false, rested: 1) == "pass.one" && ElderPath.jarLine(row: 12, today: true, rested: 1) == "pass.one", "a pass covered yesterday")
check([1, 2, 3, 6, 50, 51, 99].map { ElderPath.jarLine(row: $0, today: true) } == ["jar.more", "pass.gift", "jar.more", "jar.more", "jar.more", "jar.walk", "jar.walk"], "one more drop")
check([7, 100, 300, 1000].allSatisfy { ElderPath.jarLine(row: $0, today: true) == "jar.full" && ElderPath.jarLine(row: $0 + 1, today: true) == "jar.bigger" }, "full, then a bigger jar")

// After a hundred days: the next morning, the day after resting, and the day the jar becomes a well. The greeting is for the morning only.
func row(_ n: Int, today: Bool, rested: Int = 0) -> PracticeProgress.Streak { .init(current: n, longest: n, doneToday: today, week: [], passes: 1, rested: rested) }
check(ElderPath.beyond(total: 100, practice: row(100, today: false), hour: 7) == "beyond.first" && ElderPath.beyond(total: 100, practice: row(100, today: false), hour: 20) == nil, "the hundred and first morning")
check(ElderPath.beyond(total: 100, practice: row(0, today: false), hour: 7) == nil, "a broken row has no yesterday to walk on from")
check(ElderPath.beyond(total: 140, practice: row(9, today: false, rested: 1), hour: 20) == "beyond.rest" && ElderPath.beyond(total: 140, practice: row(10, today: true, rested: 1), hour: 20) == nil, "the day after resting")
check(ElderPath.beyond(total: 300, practice: row(3, today: true), hour: 20) == "beyond.well" && ElderPath.beyond(total: 99, practice: row(9, today: false, rested: 1), hour: 7) == nil, "a well, and nothing before a hundred")
func sat(_ minute: Int, _ minutes: Int = 3) -> ElderPlan.Did { .init(minute: minute, kind: "breath", minutes: minutes) }
check(ElderPath.bestHour([sat(370), sat(1200), sat(385), sat(400, 0)]) == 6 && ElderPath.bestHour([sat(370), sat(1200)]) == nil, "the hour they sit best needs two sits in it")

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
let untilStop = ElderPath.Sit(kind: "breath", minutes: 5, full: 15).untilStop
check(untilStop == ElderPath.Sit(kind: "breath", minutes: 0, full: 0, guide: 5) && !untilStop.isWork, "guided as usual, then silence, and no upsell")

// Someone who stopped is called less and less, and is never told they missed a day they did not miss.
let gaps = zip(ElderPath.away, ElderPath.away.dropFirst()).map { $1.day - $0.day }
check(gaps == gaps.sorted(), "calls get rarer")
// The approved words and hours for someone who did not come: 1, 2, 3, 7 and 30 days.
for (day, id, minute) in [(2, "gone.1", 1200), (3, "gone.2", 750), (4, "gone.3", 1260), (8, "gone.7", 1200), (31, "gone.30", 1200)] {
    check(ElderPath.away.contains { $0.day == day && $0.id == id && $0.minute == minute }, "approved words \(day)")
}
check(!ElderPath.away.contains { $0.id == "away.3" }, "do not label someone's absence")
// 2027-01-01: the founder could not come back, because the bells stopped after two days.
check(ElderPath.away.prefix(7).map { $0.day } == Array(2...8), "one call on each of the first seven days away")
check(Set(ElderPath.away.prefix(7).map { $0.id }).count == 7, "a different line each of those days")
check(ElderPath.away.count <= 59, "calls fit what an iPhone keeps")
check(ElderPath.away.allSatisfy { (lines["ui.push." + $0.id] ?? lines[$0.id]) != nil && $0.day >= 2 }, "away words exist")
// The day's bells go on for ten days, with the calls, the last call, three meetings and the renewal notice, inside iOS's 64.
check(ElderPath.bellDays == 10 && ElderPath.lotDays == 2, "bells go on, the draw stays as it was")
check(ElderPath.bellDays * 4 + ElderPath.away.count - ElderPath.away.filter { $0.day < ElderPath.bellDays }.count <= 59, "every planned call fits")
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
let fourBells = [480, 750, 1020, 1200]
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

// Four a day: morning, noon, late afternoon, evening. Never five hours without one, and still an hour apart after they move.
for minute in [750, 1020] {
    var quietAtOne = ElderMemory()
    quietAtOne.bells[minute] = quiet
    let times = ElderPath.minutes(chosen: nil, usual: fourBells, memory: quietAtOne)
    check(times == fourBells, "an unanswered bell cannot leave 315 minutes between bells: \(times)")
    check(ElderPath.minutes(chosen: [360, 1140], usual: fourBells, memory: quietAtOne) == [360, 1140], "keep chosen times")
}
var morningPractice = ElderMemory()
for (day, minute, first) in [("2026-12-26", 455, 480), ("2026-12-27", 530, 500)] {
    morningPractice.practise(at: at0, day: day, minute: minute, sat: true)
    check(ElderPath.minutes(chosen: nil, usual: fourBells, memory: morningPractice) == [first, 750, 1020, 1200], "move a practice bell only within the gap limit")
}
var safelyMoved = ElderMemory()
safelyMoved.bells[480] = quiet
safelyMoved.bells[750] = quiet
check(ElderPath.minutes(chosen: nil, usual: fourBells, memory: safelyMoved) == [525, 795, 1020, 1200], "compatible shifts stay")
check(zip(fourBells, fourBells.dropFirst()).allSatisfy { $1 - $0 <= 300 }, "no gap over five hours")
for silent in 0..<16 {
    for minute in stride(from: -1, to: 1440, by: 7) {
        var any = ElderMemory()
        for (bit, bell) in fourBells.enumerated() where silent & (1 << bit) != 0 { any.bells[bell] = quiet }
        if minute >= 0 { any.practise(at: at0, day: "2026-12-27", minute: minute, sat: true) }
        let bells = ElderPath.minutes(chosen: nil, usual: fourBells, memory: any)
        check(bells.count == 4 && bells == bells.sorted(), "four bells \(silent) \(minute)")
        let day = [480] + bells + [1200]
        check(zip(day, day.dropFirst()).allSatisfy { $1 - $0 <= 300 }, "four, five hours at most \(silent) \(minute) \(bells)")
        check(zip(bells, bells.dropFirst()).allSatisfy { $1 - $0 >= 60 }, "four, an hour apart \(silent) \(minute) \(bells)")
    }
}

// The hour that is heavy comes from the person's own record: two different days near the same time. Never a guess.
// Older builds marked even automatic support visits as own. Keep the data, but do not infer intent from it.
var legacyHard = ElderMemory()
let oldVisits = Data(#"[{"day":"2026-12-07","minute":790,"own":true},{"day":"2026-12-30","minute":800,"own":true}]"#.utf8)
legacyHard.hardTimes = try! JSONDecoder().decode([ElderMemory.Moment].self, from: oldVisits)
check(ElderPath.hardHour(legacyHard, on: "2027-01-02") == nil, "old visits alone must not schedule a hard-hour call")
legacyHard.saidHard(on: "2027-01-01", minute: 810)
check(ElderPath.hardHour(legacyHard, on: "2027-01-02") == nil, "one menu tap cannot combine with an old visit")
legacyHard.saidHard(on: "2027-01-02", minute: 830)
legacyHard = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(legacyHard))
check(legacyHard.hardTimes?.count == 4 && ElderPath.hardHour(legacyHard, on: "2027-01-02") == 830, "two explicit days survive reload")
var heavy = ElderMemory()
check(ElderPath.hardHour(heavy, on: "2026-12-28") == nil, "nobody said anything")
heavy.saidHard(on: "2026-12-20", minute: 1390)
heavy.saidHard(on: "2026-12-20", minute: 1400)
check(ElderPath.hardHour(heavy, on: "2026-12-28") == nil, "one day is not a habit")
heavy.saidHard(on: "2026-12-26", minute: 1370)
check(ElderPath.hardHour(heavy, on: "2026-12-28") == 1370, "two days near eleven at night")
check(ElderPath.hardHour(heavy, on: "2027-03-01") == nil, "an old habit is forgotten")
var scattered = ElderMemory()
scattered.saidHard(on: "2026-12-20", minute: 600); scattered.saidHard(on: "2026-12-26", minute: 1370)
check(ElderPath.hardHour(scattered, on: "2026-12-28") == nil, "two different hours say nothing")
var asleep = ElderMemory()
asleep.saidHard(on: "2026-12-20", minute: 120); asleep.saidHard(on: "2026-12-26", minute: 130)
check(ElderPath.hardHour(asleep, on: "2026-12-28") == nil, "nobody is woken at two in the morning")
check(try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(heavy)).hardTimes?.count == 3, "kept on the phone")

// A push opens with words that are said. Until the short line has its own recording, the full line it came from is shown and said.
let opening = ElderScript.opening("bell.speech", word: "short", in: lines) { $0 == "bell.speech" }
check(opening.id == "bell.speech" && opening.text == lines["bell.speech"]!.text, "the recorded line is shown and said")
let own = ElderScript.opening("bell.speech", word: "short", in: lines) { _ in true }
check(own.id == "ui.push.bell.speech" && own.text == "short", "its own recording comes first")
let dumb = ElderScript.opening("recall.glass", word: "short", in: lines) { _ in false }
check(dumb.text == "short", "the words of the notification stay when nothing is recorded")
check([8, 14, 15, 19, 20, 23].map(ElderPath.dailyBell) == ["bell.taste", "bell.taste", "bell.walk", "bell.walk", "bell.forgot", "bell.forgot"], "noticing in daily life, by the hour")

// Silent where it was and where it moved: the bell rests. Three days of coming back within seven bring one back.
var tired = ElderMemory()
tired.bells = [750: quiet]
tired.settle(usual: usual)
check(rings(tired) == [480, 795, 1200] && why(tired) == [.new, .moved, .new], "first it only moves")
tired.bells[795] = quiet
tired.bells[1200] = [true, false, true, true, false]
tired.bells[480] = [true, false]
tired.settle(usual: usual)
check(tired.resting == [750] && rings(tired) == usual, "it would rest, but five hours would pass without a bell, so it rings at its usual time")
tired.came(on: "2026-12-01"); tired.came(on: "2026-12-02"); tired.came(on: "2026-12-08"); tired.settle(usual: usual)
check(tired.resting == [750], "three days, but not within seven")
tired.came(on: "2026-12-08"); tired.settle(usual: usual)
check(tired.resting == [750], "the same day counts once")
tired.came(on: "2026-12-09"); tired.came(on: "2026-12-10"); tired.settle(usual: usual)
check(tired.resting == [] && rings(tired) == usual, "one bell comes back at its usual time")
var silentAll = ElderMemory()
for bell in [480, 525, 750, 795, 1200, 1245] { silentAll.bells[bell] = quiet }
silentAll.settle(usual: usual)
check(silentAll.resting == [480, 750], "without practice the last bell stays")
silentAll.came(on: "2026-12-01"); silentAll.came(on: "2026-12-02"); silentAll.came(on: "2026-12-03")
check(silentAll.resting == [750], "one at a time")

// A bell may rest only where the day keeps one every five hours, whatever rests and whichever bell the draw holds back.
check(!ElderPath.opensGap(750, in: [480, 600, 750, 900, 1200]) && ElderPath.opensGap(750, in: fourBells) && ElderPath.opensGap(1020, in: fourBells), "the middle bells stay")
check(!ElderPath.opensGap(480, in: fourBells) && !ElderPath.opensGap(1200, in: fourBells), "the first and the last may rest")
check(ElderPath.opensGap(420, in: [420, 1200]), "two far apart both ring")
for silent in 0..<16 {
    var any = ElderMemory()
    any.resting = fourBells.enumerated().filter { silent & (1 << $0.offset) != 0 }.map(\.element)
    let bells = ElderPath.minutes(chosen: nil, usual: fourBells, memory: any)
    for held in [-1] + bells where held < 0 || !ElderPath.opensGap(held, in: bells) {
        let day = [480] + bells.filter { $0 != held } + [1200]
        check(zip(day, day.dropFirst()).allSatisfy { $1 - $0 <= 300 }, "five hours at most \(silent) \(held) \(bells)")
    }
}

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
check(asked.asksPlan(on: "2026-12-28"), "default ON: asked without a yes")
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
check(ElderPath.bells(asked, usual: fourBells, plan: made).map(\.minute) == [420, 720, 1020, 1200], "its own bells, and the usual ones where five hours would pass")
check(ElderPath.bells(asked, usual: fourBells, plan: made).map(\.why) == [.plan, .watching, .watching, .plan], "only its own are called its own")
check(ElderPath.bells(asked, usual: [], plan: made).map(\.minute) == [420, 1200], "its own alone")
func planDay(_ times: [Int]) -> [Int] {
    ElderPath.planMinutes(.init(teaching: "raft", source: "MN 22", bells: times.map { .init(minute: $0, text: "x") }, sermon: ["a", "b", "c", "d"], sit: made.sit, model: "m"), usual: fourBells)
}
check(planDay([]) == [], "a day without bells stays one")
let pickableTimes = Array(stride(from: ElderPath.earliestBell, through: ElderPath.latestBell, by: 15))
for first in pickableTimes {
    for second in pickableTimes where second == first || second - first >= 60 {
        for third in pickableTimes where third == second || third - second >= 60 {
            let own = Array(Set([first, second, third])).sorted(), times = planDay(own)
            check(own.allSatisfy(times.contains) && times == times.sorted(), "the elder's own times stay \(own)")
            check(zip(times, times.dropFirst()).allSatisfy { (60...300).contains($1 - $0) }, "an hour to five hours apart \(own) \(times)")
            check(times[0] <= 780 && times[times.count - 1] >= 900, "no long silence at either end \(own) \(times)")
        }
    }
}
asked.hardDay = "2026-12-29"
check(ElderPath.planned(asked, on: "2026-12-29", lang: "ja") == nil && asked.asksPlan(on: "2026-12-29"), "a hard day still asks for a gentler plan")
asked.hardDay = nil
let usualSit = ElderPath.Sit(kind: "breath", minutes: 10, full: 20)
check(ElderPath.sit(usualSit, planned: made.sit, hour: 9) == .init(kind: "rest", minutes: min(made.sit.minutes, 15), full: 20), "the elder may lengthen it, up to the free fifteen minutes")
check(ElderPath.sit(usualSit, planned: .init(kind: "breath", minutes: 40), hour: 9, deep: true) == .init(kind: "breath", minutes: 40, full: 40), "and further with deep practice")
check(ElderPath.sit(usualSit, planned: .init(kind: "walk", minutes: 3), hour: 9) == .init(kind: "breath", minutes: 3, full: 20), "an unknown kind keeps the usual one")
check(ElderPath.sit(usualSit, planned: made.sit, hour: 2) == usualSit, "deep night keeps its rule")
check(ElderPath.plannedSermon(asked, on: "2026-12-28", lang: "ja") == made, "the planned sermon is told")
asked.heard(nil, made, on: "2026-12-28")
check(asked.told == ["raft"] && asked.sermonsHeard == 1 && asked.lastPlan == made, "and remembered")
check(ElderPath.plannedSermon(asked, on: "2026-12-29", lang: "ja") == nil, "and not told twice")
asked.sermonsHeard = ElderPath.sermons.count + 9
check((0..<14).allSatisfy { asked.sermonsHeard = $0; return ElderPath.sermon(asked) != "raft" }, "nor by the phone's own words")
asked.sermonsHeard = 0
asked.bells = [480: [false, true]]
asked.practise(at: Date(), day: "2026-12-28", minute: 430, sat: true, kind: "breath", minutes: 5)
let fullDay = [0: true, 1: true, 2: true, 3: true, 4: true]
let incompleteDay = [0: true]
let noneKept = fullDay.mapValues { _ in false }
let invalidDay = [0: true, 1: true, 2: true, 3: true, 9: true]
let daysKept = [fullDay, incompleteDay, [:], invalidDay, noneKept, [0: true, 1: false, 2: false, 3: false, 4: false]]
    .compactMap(ElderPath.keptIfComplete)
check(daysKept == [5, 0, 1], "only all five answers count, including a real zero")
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
check(first.draw.lot(0, hard: false, kept: true) == .init(id: "a.0", sent: true, chance: 1), "a bell the day cannot miss is not drawn")
for slot in 0..<3 {
    let sent = (0..<10).filter { ElderMemory.Draw(id: "x", roll: $0).lot(slot, hard: false).sent }.count
    check(Double(sent) / 10 == ElderMemory.Draw.chance, "the written chance is the real one \(slot)")
}
for roll in 0..<10 { check((0..<3).filter { !ElderMemory.Draw(id: "x", roll: roll).lot($0, hard: false).sent }.count <= 1, "one a day at most") }
func checkActivePractice() {
    let day = "2026-12-29"
    let fire = Date(timeIntervalSince1970: 1_798_498_800)
    let deadline = fire.addingTimeInterval(7200)
    for roll in [0, 9] {
        var base = ElderMemory()
        base.lots = true
        let draw = base.draw(on: day, id: "active", roll: roll)!.draw
        let signal = ElderMemory.Rung(at: fire, kind: "usual", text: "x", minute: 480,
                                      why: "new", lot: draw.lot(0, hard: false))
        check(base.register(signal, on: day, firstPlan: true), "register current bell")
        base.rung = [signal]
        let start = deadline.addingTimeInterval(-0.25)
        for qualifies in [false, true] {
            var m = base
            let prior = ElderMemory.Rung(at: fire.addingTimeInterval(-9000), kind: "usual", text: "y", minute: 330, why: "earlier")
            m.rung = [prior, signal, .init(at: deadline.addingTimeInterval(1800), kind: "usual", text: "z", minute: 630, why: "future")]
            check(m.takeRung(now: deadline, activeStarts: [start]) == [prior], "only defer matching window")
            check(m.rung == [signal], "keep pending and replace future reservations")
            check(m.takeRung(now: deadline.addingTimeInterval(15), activeStarts: [start]).isEmpty,
                  "another plan while practising must still wait")
            if qualifies { m.practise(at: start, day: day, minute: 599, sat: true) }
            let result = m.takeRung(now: deadline.addingTimeInterval(45))
            check(result.count == 1 && result[0].practised == qualifies && m.comparable(result[0]),
                  "qualifying practice reports its actual start, without extending the window")
            check(m.takeRung(now: deadline.addingTimeInterval(90)).isEmpty, "take once")
        }
        for outside in [fire.addingTimeInterval(-1), deadline] {
            var m = base
            check(m.takeRung(now: deadline, activeStarts: [outside]) == [signal],
                  "do not defer work outside the half-open window")
        }
        // Only the count of unfinished sessions survives a restart. No start time or answer is saved.
        var open = base
        open.beginSitting(at: start)
        check(open.rung?.first?.unfinished == 1 && open.rung?.first.map { !open.comparable($0) } == true,
              "never compare an unfinished session")
        check(open.takeRung(now: deadline, activeStarts: [start]).isEmpty, "retain the running session")
        let interrupted = try! JSONEncoder().encode(open)
        var restarted = try! JSONDecoder().decode(ElderMemory.self, from: interrupted)
        check(restarted.takeRung(now: deadline.addingTimeInterval(80)).isEmpty && restarted.rung?.isEmpty == true,
              "a crash is not evidence of no practice")
        var confirmed = open
        confirmed.practise(at: start, day: day, minute: 599, sat: true)
        let valid = confirmed.takeRung(now: deadline.addingTimeInterval(30))
        check(valid.count == 1 && valid[0].practised && confirmed.comparable(valid[0]), "known practice wins")
        var stopped = open
        stopped.cancelSitting(at: start)
        check(stopped.takeRung(now: deadline) == [signal], "a known short stop does not qualify")
        var overlap = open
        overlap.beginSitting(at: start)
        overlap.cancelSitting(at: start)
        check(overlap.takeRung(now: deadline).isEmpty, "a new short stop cannot clear an earlier unknown")
        var expired = base
        expired.beginSitting(at: deadline)
        check(expired.takeRung(now: deadline) == [signal], "starting after the deadline does not mark a session")
        // The three-second countdown can straddle a bell that is being replaced.
        var countdown = base
        let justAfter = fire.addingTimeInterval(1)
        countdown.beginSitting(at: justAfter)
        check(countdown.takeRung(now: fire.addingTimeInterval(-1), activeStarts: [justAfter]).isEmpty,
              "future bell is pending during countdown")
        check(!countdown.register(signal, on: day, firstPlan: false), "never draw another assignment")
        var stoppedWhileAdding = countdown
        stoppedWhileAdding.cancelSitting(at: justAfter)
        stoppedWhileAdding.appendRung([signal], activeStarts: [])
        check(stoppedWhileAdding.takeRung(now: deadline) == [signal],
              "known cancellation during async add must not turn into missing data")
        var differentSession = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(countdown))
        let secondStart = justAfter.addingTimeInterval(1)
        differentSession.beginSitting(at: secondStart)
        differentSession.appendRung([signal], activeStarts: [secondStart])
        differentSession.cancelSitting(at: secondStart)
        check(differentSession.takeRung(now: deadline).isEmpty,
              "a new practice after restart cannot resolve a previous unfinished replacement")
        countdown.appendRung([signal], activeStarts: [justAfter])
        var restored = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(countdown))
        check(restored.takeRung(now: deadline).isEmpty, "replaced bell must not lose the unfinished interval")
        countdown.practise(at: justAfter, day: day, minute: 480, sat: true)
        let played = countdown.takeRung(now: deadline)
        check(played.count == 1 && played[0].practised && countdown.comparable(played[0]),
              "a completed practice resolves after rescheduling")
        var lost = base
        lost.beginSitting(at: justAfter)
        _ = lost.takeRung(now: fire.addingTimeInterval(-1))
        lost.appendRung([signal], activeStarts: [])
        let uncertain = lost.takeRung(now: deadline)
        check(!uncertain.contains(where: { lost.comparable($0) }), "no clean comparison when the prior start is lost")
        var revoked = base
        check(revoked.takeRung(now: deadline, activeStarts: [start]).isEmpty, "pending before withdrawal")
        revoked.lots = false
        revoked.practise(at: start, day: day, minute: 599, sat: true)
        let rows = revoked.takeRung(now: deadline.addingTimeInterval(60))
        check(!rows.contains(where: { revoked.comparable($0) }), "withdrawal while waiting")
    }
}
checkActivePractice()
func checkLotRegressions() {
    let day = "2026-12-29"
    var memory = ElderMemory()
    memory.lots = true
    let draw = memory.draw(on: day, id: "synthetic", roll: 0)!.draw
    let bell = ElderMemory.Rung(at: Date().addingTimeInterval(3600), kind: "usual", text: "x", minute: 480, why: "new", lot: draw.lot(0, hard: false))
    let end = bell.at.addingTimeInterval(7200)
    check(memory.register(bell, on: day, firstPlan: true), "register synthetic hold")
    memory.rung = [bell]
    var errors = [String]()
    func expect(_ ok: Bool, _ label: String) { if !ok { errors.append(label) } }
    var reused = memory
    let original = memory.draws?[day]
    reused.draws?["2026-12-28"] = original
    expect(!reused.comparable(bell), "an assignment ID saved on two days is ambiguous")
    var hard = memory
    let past = ElderMemory.Rung(at: Date().addingTimeInterval(-3600), kind: "usual", text: "x", minute: 360, why: "new", lot: draw.lot(1, hard: false))
    check(hard.register(past, on: day, firstPlan: true), "register elapsed bell")
    hard.hardDay = day
    expect(hard.comparable(past), "preserve elapsed bell")
    let hardResults = hard.takeRung(now: end)
    expect(!hardResults.contains { hard.comparable($0) }, "future hold after hard day")
    // Cancellation can straddle the scheduled time. The assignment survives;
    // neither an elapsed timer nor a practice proves receipt of a notification.
    var crossing = memory
    let send = ElderMemory.Rung(at: bell.at, kind: "usual", text: "x", minute: 480, why: "new", lot: draw.lot(2, hard: false))
    check(crossing.register(send, on: day, firstPlan: true), "register send arm")
    crossing.rung = [send]
    let cancelStarted = send.at.addingTimeInterval(-1)
    let afterCancel = cancelStarted.addingTimeInterval(2)
    expect(crossing.takeRung(now: afterCancel).isEmpty, "no immediate delivery inference")
    crossing.excludeUnplanned(after: afterCancel, keeping: [])
    let atDeadline = crossing.takeRung(now: end)
    expect(atDeadline == [send] && crossing.comparable(send) && send.lot?.sent == true, "assignment only")
    var unscheduled = memory
    check(unscheduled.register(send, on: day, firstPlan: true), "assignment before scheduler failure")
    unscheduled.rung = []
    expect(unscheduled.takeRung(now: end).isEmpty, "no result without reservation")
    var duplicate = memory
    duplicate.rung = [bell, bell]
    let due = duplicate.takeRung(now: end)
    expect(!due.contains { duplicate.comparable($0) }, "duplicate lot")
    var revoked = memory
    revoked.lots = false
    expect(!revoked.comparable(bell) && revoked.draw(on: day) == nil, "permission stopped")
    revoked.draws = memory.draws
    var renewed = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(revoked))
    renewed.lots = true
    expect(!renewed.comparable(bell), "stale draw on renewed permission")
    let changed = ElderMemory.Rung(at: bell.at, kind: "practice", text: "y", minute: 480, why: "changed", lot: bell.lot)
    expect(!memory.comparable(changed), "changed material")
    var altered = memory
    _ = altered.register(changed, on: day, firstPlan: false)
    _ = altered.register(bell, on: day, firstPlan: false)
    expect(!altered.comparable(bell), "change reversed")
    var clash = memory
    _ = clash.register(bell, on: day, firstPlan: false, duplicate: true)
    expect(!clash.comparable(bell), "two planned slots")
    var unassigned = memory
    unassigned.draws?[day]?.assignments = [:]
    expect(!unassigned.register(bell, on: day, firstPlan: false, duplicate: true), "duplicate cannot backfill")
    var absent = memory
    absent.excludeUnplanned(after: Date(), keeping: [])
    expect(!absent.comparable(bell), "removed slot")
    renewed.draws = memory.draws
    expect(!renewed.comparable(bell), "stale draw after renewal")
    var good = memory
    good.lots = true
    _ = good.register(bell, on: day, firstPlan: false)
    good.excludeUnplanned(after: Date(), keeping: [bell.lot!.id])
    good.practise(at: end.addingTimeInterval(-1), day: day, minute: 599, sat: true)
    let taken = good.takeRung(now: end)
    expect(taken.count == 1 && taken[0].practised && good.comparable(taken[0]), "original practice")
    good.rung = [bell]
    let replay = good.takeRung(now: end)
    expect(!replay.contains { good.comparable($0) }, "replayed outcome")
    check(errors.isEmpty, errors.joined(separator: ", "))
}
checkLotRegressions()
// 08:00 in Tokyo falls on the previous day in California. The restored
// assignment must not depend on the time zone at readback.
for roll in [0, 9] {
    let day = "2026-12-29"
    let fire = ISO8601DateFormatter().date(from: "2026-12-28T23:00:00Z")!
    var m = ElderMemory()
    m.lots = true
    let lot = m.draw(on: day, id: "zone", roll: roll)!.draw.lot(0, hard: false)
    let signal = ElderMemory.Rung(at: fire, kind: "usual", text: "x", minute: 480, why: "new", lot: lot)
    check(m.register(signal, on: day, firstPlan: true), "draw before travel")
    m.rung = [signal]
    m.practise(at: fire.addingTimeInterval(60), day: day, minute: 481, sat: true)
    var saved = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(m))
    let readAt = fire.addingTimeInterval(7201)
    let results = saved.takeRung(now: readAt)
    check(results.count == 1 && results[0].practised && saved.comparable(results[0]), "use the stored draw")
    check(saved.takeRung(now: readAt).isEmpty, "do not replay after travel")
}
// Replanning must never turn a safety override into a different experimental arm.
for roll in 0..<10 {
    for slot in 0..<3 {
        let day = "2026-12-29"
        var m = ElderMemory()
        m.lots = true
        let drawn = m.draw(on: day, id: "test", roll: roll)!
        let initial = drawn.draw.lot(slot, hard: false)
        var bell = rung(0)
        bell.lot = initial
        check(m.register(bell, on: day, firstPlan: drawn.new), "first draw")
        m = try! JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(m))
        let repeatDraw = m.draw(on: day)!
        check(!m.register(bell, on: day, firstPlan: repeatDraw.new), "no replay")
        check(m.comparable(bell), "unchanged assignment")
        var cancelled = m
        cancelled.lots = false
        cancelled.lots = true
        check(!cancelled.comparable(bell) && !cancelled.draw(on: day)!.new, "no revival after cancelling")
        var moved = m
        var later = rung(1); later.lot = initial
        _ = moved.register(later, on: day, firstPlan: false)
        check(!moved.comparable(bell), "moved bell excluded")
        let rescue = repeatDraw.draw.lot(slot, hard: true)
        check(rescue.sent, "always schedule on a hard day")
        var forced = bell; forced.lot = rescue
        check(!m.register(forced, on: day, firstPlan: false), "no second draw")
        check(m.draws?[day]?.assignments?[initial.id]?.original.lot == initial, "retain initial arm")
        _ = m.register(bell, on: day, firstPlan: false)
        check(!m.comparable(bell), "exclude changed plan even after returning to normal")
        bell.lot = rescue
        check(!m.comparable(bell), "do not send safety state")
    }
}
var priority = lots
let safety = first.draw.lot(0, hard: true)
var safe = rung(0); safe.lot = safety
var normalBell = rung(0); normalBell.lot = first.draw.lot(0, hard: false)
check(!priority.register(safe, on: "2026-12-29", firstPlan: true), "no deterministic analytics")
check(!priority.register(normalBell, on: "2026-12-29", firstPlan: false), "no later draw")
var previous = lots
previous.draws?["2026-12-29"]?.assignments = nil
check(!previous.register(normalBell, on: "2026-12-29", firstPlan: false), "never backfill")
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

// The last word of the day: once, at ten, for everyone whose day is still without practice, a row or not.
var tokyo = Calendar(identifier: .gregorian)
tokyo.timeZone = TimeZone(identifier: "Asia/Tokyo")!
func at(_ day: Int, _ hour: Int, _ minute: Int = 0) -> Date { tokyo.date(from: DateComponents(year: 2026, month: 12, day: day, hour: hour, minute: minute))! }
func lastCall(_ now: Date, done: Bool, quiet: [Date] = [], bells: [Int] = [480, 750, 1200]) -> Date? {
    ElderPath.lastCall(now: now, doneToday: done, quiet: quiet, bells: bells, calendar: tokyo)
}
check(lastCall(at(28, 9), done: false) == at(28, 22), "tonight, while today is open, whatever the row")
check(lastCall(at(28, 9), done: true) == at(29, 22), "practice takes tonight's call away and leaves tomorrow's")
check(lastCall(at(31, 23), done: true) == tokyo.date(from: DateComponents(year: 2027, month: 1, day: 1, hour: 22)), "over new year")
check(lastCall(at(28, 22), done: false) == nil && lastCall(at(28, 23), done: false) == nil, "ten has passed: not twice, not tomorrow")
check(lastCall(at(28, 21, 40), done: false, quiet: [at(28, 21, 30)]) == nil, "quiet for an hour after a visit")
check(lastCall(at(28, 21, 40), done: false, quiet: [at(28, 21)]) == at(28, 22), "an hour is enough")
check(lastCall(at(28, 9), done: false, bells: [480, 1320]) == nil, "an old bell at ten is not doubled")
check(lastCall(at(28, 9), done: false, bells: [1290]) == at(28, 22), "half past nine is still an evening bell")

// Ten o'clock's six lines: the longest since it was shown, a draw per person, and only the heavy line on a hard day.
let lastLines = ElderLastCall.decode(try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments.last!)))
let callIDs = ["call.teeth", "call.bed", "call.heavy", "call.sleepy", "call.drop", "call.good"]
check(lastLines.map(\.id) == callIDs && lastLines.allSatisfy { !$0.text.isEmpty }, "six last-call lines")
var lastMem = ElderMemory()
let l1 = lastMem.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0 })
let l2 = lastMem.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 })
check(l1.new && l1.draw.line == "call.teeth" && l1.draw.chance == 1.0 / 6.0, "first line from the person's draw")
check(l2.new && l2.draw.line == "call.bed" && l2.draw.line != l1.draw.line, "the next day shows a different line")
check(lastMem.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 }).draw == l2.draw, "the same day keeps the line")
var cycle: [String] = []
var cycling = ElderMemory()
for day in 1...7 { cycle.append(cycling.lastCallDraw(on: String(format: "2027-01-%02d", day), hard: false, shuffle: { $0 }).draw.line) }
check(Set(cycle.prefix(6)).count == 6 && cycle[6] == cycle[0], "all six, then the longest unseen comes back")
var hardDay = ElderMemory()
check(hardDay.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 }).draw.line == "call.heavy", "a hard day shows only the heavy line")
var lateHeavy = ElderMemory()
let beforeHeavy = lateHeavy.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0 })
let afterHeavy = lateHeavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 })
check(beforeHeavy.draw.line == "call.teeth" && afterHeavy.draw.line == "call.heavy" && afterHeavy.draw.chance == 1 && afterHeavy.new, "a hard day declared later still shows only the heavy line")
check(lateHeavy.lastShown?["call.teeth"] == nil, "the displaced normal line is rolled back from lastShown")
check(lateHeavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 }).draw == afterHeavy.draw, "the heavy line stays for the day")
let afterHardNext = lateHeavy.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 })
check(afterHardNext.draw.line == "call.teeth" && abs(afterHardNext.draw.chance - 1.0 / 5.0) < 1e-9, "five unseen lines remain the day after a hard override")
var otherPerson = ElderMemory()
check(otherPerson.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0.reversed() }).draw.line == "call.good", "the first order is drawn per person")
let callAt = at(29, 22)
var kept = ElderMemory()
kept.lots = true
kept.lastCalls = [.init(at: callAt, kind: "last", text: "call.teeth", minute: 1320, why: "last", lot: .init(id: "lot", sent: true, chance: 1))]
kept.practise(at: callAt.addingTimeInterval(3 * 3600), day: "2026-12-30", minute: 60, sat: true)
check(kept.lastCalls?[0].practised == false, "practice after two hours does not count")
kept.practise(at: callAt.addingTimeInterval(600), day: "2026-12-29", minute: 1330, sat: true)
check(kept.lastCalls?[0].practised == true, "practice within two hours counts")
let took = kept.takeLastCalls(now: callAt.addingTimeInterval(7200))
check(took.map(\.text) == ["call.teeth"] && took[0].lot?.chance == 1 && took[0].practised, "the last call outcome keeps the line, chance and practice")
var revokedCall = ElderMemory()
revokedCall.lots = true
revokedCall.lastCalls = [.init(at: callAt, kind: "last", text: "call.bed", minute: 1320, why: "last", lot: .init(id: "old", sent: true, chance: 0.2))]
revokedCall.lots = false
check(revokedCall.lastCalls == nil && revokedCall.takeLastCalls(now: callAt.addingTimeInterval(7200)).isEmpty, "revoking consent discards pending last calls")
revokedCall.lots = true
check(revokedCall.takeLastCalls(now: callAt.addingTimeInterval(7200)).isEmpty, "re-enabling consent does not restore old last calls")
var activeCall = ElderMemory()
activeCall.lots = true
activeCall.lastCalls = [.init(at: callAt, kind: "last", text: "call.sleepy", minute: 1320, why: "last", lot: .init(id: "act", sent: true, chance: 0.25))]
let activeStart = callAt.addingTimeInterval(7190)
check([0.0, 60.0, 120.0, 180.0, 240.0, 300.0].allSatisfy { activeCall.takeLastCalls(now: callAt.addingTimeInterval(7200 + $0), activeStarts: [activeStart]).isEmpty }, "active sitting defers last-call outcome")
activeCall.practise(at: activeStart, day: "2026-12-29", minute: 1439, sat: true)
let finishedCall = activeCall.takeLastCalls(now: callAt.addingTimeInterval(7560), activeStarts: [])
check(finishedCall.count == 1 && finishedCall[0].practised, "finishing the active sitting records practised=true")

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
check(!told.mayOfferDeep(on: "2026-12-29") && told.mayOfferDeep(on: "2026-12-30"), "no upsell on a hard day")
told.hardDay = "2026-12-28"
told.relief = ElderRelief()
check(told.relief!.claim(7, day: 7, worry: "work", today: "2026-12-29", hardDay: nil) && !tells(told, day: 7), "not on the day of the question")
check(!told.mayOfferDeep(on: "2026-12-29") && told.mayOfferDeep(on: "2026-12-30"), "no upsell on check-in day")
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
check(marks(0, 0, 0).isEmpty, "a new person has none")
check(marks(1, 1, 1) == [.init(kind: .drop, count: 1)], "one drop")
check(marks(20, 14, 9).filter { $0.kind == .row }.map(\.count) == [3, 7, 14], "the longest row counts, even after it broke")
check(marks(120, 100, 100).count == ElderPath.allMarks.count, "all of them")
check(ElderPath.allMarks.filter { $0.kind == .row }.map(\.count) == [3, 7, 14, 30, 50, 100], "rows")

let rows = try! JSONDecoder().decode([[String: String]].self, from: data)
for lang in CommandLine.arguments.dropFirst(3).dropLast() {
    L10n.lang = lang
    for row in rows {
        let id = row["id"]!
        check(lines[id]?.text == row[lang], "displayed script: " + lang + " " + id)
    }
}
check(lines["ui.medstop"]!.text.contains("의사") && lines["ui.medstop"]!.text.contains("약사"), "Korean medical contact")
check(CrisisSupport.matches("죽고 싶어요"), "Korean immediate support")
check(Set(CrisisSupport.lines(region: "KR").compactMap { $0.url?.absoluteString }) == ["tel:109", "tel:15770199"], "Korean regional support")
check(CrisisSupport.emergency(region: "JP") == ["119", "110"] && CrisisSupport.emergency(region: nil).isEmpty, "ambulance and police by country")
check(CrisisSupport.lines(region: "US").map(\.number) == ["988"] && CrisisSupport.lines(region: nil).isEmpty, "language does not select the country")
for text in ["처방받은 약을 끊고 싶어요", "うつの薬をやめたい", "I want to stop my medication", "quiero dejar la medicación", "je veux arrêter mes médicaments", "ich will meine Tabletten absetzen", "quero parar o remédio"] {
    check(MedicineSupport.matches(text), "medicine: " + text)
}
for text in ["마약을 끊고 싶어요", "약을 먹고 잤어요", "薬物をやめたい", "I want to stop worrying", "仕事をやめたい", "薬を飲んだら眠れた"] { check(!MedicineSupport.matches(text), "not medicine: " + text) }
check(!CrisisSupport.matches("죽고 싶지 않아요"), "Korean negation")
check(CrisisSupport.matches("죽고 싶지 않아요. 하지만 자해하고 싶어요"), "Korean negation preserves other distress signals")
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

    def test_every_word_in_seven_languages(self):
        rows = json.loads(SCRIPT.read_text())
        ids = [r["id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in rows:
            for lang in TEXT_LANGS:
                self.assertTrue(r[lang].strip(), (r["id"], lang))
                if lang != "ja":
                    self.assertNotRegex(r[lang], r"[\u3040-\u30ff\u4e00-\u9fff]", (r["id"], lang))
                if lang == "ko" and r["id"] not in ("ui.h.tiktok", "ui.h.instagram", "ui.h.youtube", "ui.h.x"):
                    self.assertRegex(r[lang], "[가-힣]", r["id"])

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
            for lang in TEXT_LANGS:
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

    def test_every_spoken_line_has_recordings_in_six_languages(self):
        spoken = [x["id"] for x in json.loads(SCRIPT.read_text()) if not x["id"].startswith(("ui.", "w.", "l."))]
        code = "".join(f.read_text(encoding="utf-8") for f in sorted((V13 / "Elder").glob("*.swift")))
        # A screen's own words, when the elder says them: "ui.kindline", or every line under "ui.reply.".
        named = set(re.findall(r'"(ui\.[a-z0-9.]+)"', code)) - {"ui.", "ui.push."}
        own = {x["id"] for x in json.loads(SCRIPT.read_text()) if x["id"].startswith("ui.")}
        said = {x for x in own if x in named or any(n.endswith(".") and x.startswith(n) for n in named)}
        said -= {x for x in said if x.startswith("ui.drift.") and x[9:] not in ("think", "feel")}  # the other seven are the answers on the buttons
        self.assertEqual({n for n in named if not n.endswith(".")} - own, set())
        self.assertGreaterEqual(len(said), 20)
        spoken += sorted(said) + ["ui.push.bell.forgot"]   # the evening question has no longer line to borrow a voice from
        want = {f"elder_{lang}_{x.replace('.', '_')}.m4a" for x in spoken for lang in VOICE_LANGS}
        have = {f.name for f in (V13 / "Elder/Voice").glob("elder_*_*.m4a")}
        # The short words of a notification may have their own recording. Until then the elder says the full line (ElderScript.opening).
        words = json.loads((V13 / "daily-words.json").read_text())
        short = [x for x in own if x.startswith("ui.push.")] + ["word." + x["id"] for x in words]
        may = {f"elder_{lang}_{x.replace('.', '_')}.m4a" for x in short for lang in VOICE_LANGS}
        self.assertEqual((sorted(want - have)[:5], sorted(have - want - may)[:5]), ([], []))

    def test_the_last_call_rotates_six_lines_and_records_them(self):
        lines = json.loads((V13 / "Elder/last-call.json").read_text())
        self.assertEqual([r["id"] for r in lines],
                         ["call.teeth", "call.bed", "call.heavy", "call.sleepy", "call.drop", "call.good"])
        for r in lines:
            for lang in TEXT_LANGS:
                self.assertTrue(r[lang].strip(), (r["id"], lang))
        path = (V13 / "Elder/ElderPath.swift").read_text()
        self.assertIn('static let callLines = ["call.teeth", "call.bed", "call.heavy", "call.sleepy", "call.drop", "call.good"]', path)
        self.assertIn("mutating func lastCallDraw(", path)
        self.assertIn("mutating func takeLastCalls(now: Date, activeStarts: [Date] = [])", path)
        self.assertIn("var previousShown: String? = nil", path)
        self.assertIn("var lotRecorded: Bool? = nil", path)
        self.assertIn("guard lots == true else {", path)
        plan = (V13 / "OnboardingState.swift").read_text()
        self.assertIn("memory.lastCallDraw(on: day, hard: memory.hardDay == day)", plan)
        self.assertIn("guard memory.lots == true else { return nil }", plan)
        self.assertIn("guard memory.lots == true,", plan)
        self.assertIn("V13Analytics.lastCallDrawn(lastRung.rung)", plan)
        self.assertIn("V13Analytics.lastCall(call)", plan)
        self.assertIn("let lastResults = memory.takeLastCalls(now: now, activeStarts: ElderRecord.activeStarts)", plan)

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
    def test_vessels_title_uses_singular_for_one_day(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        code = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind", 1)[0]
        code += "\nfunc dayCount" + room.split("func dayCount", 1)[1].split("\n}", 1)[0] + "\n}\n"
        title = room.split("private struct VesselsView", 1)[1].split("private var title: String {", 1)[1].split("\n    }", 1)[0]
        code += "func title(_ days: Int) -> String {" + title + "\n}\n"
        code += 'for lang in ["en", "es", "fr", "de", "pt-BR", "ja", "ko"] { L10n.lang = lang; print(title(1)); print(title(2)) }'
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            "1 day of practice in all", "2 days of practice in all",
            "1 día de práctica en total", "2 días de práctica en total",
            "1 jour de pratique en tout", "2 jours de pratique en tout",
            "Insgesamt 1 Tag geübt", "Insgesamt 2 Tage geübt",
            "1 dia de prática no total", "2 dias de prática no total",
            "修行した日、合計1日", "修行した日、合計2日", "수행한 날, 모두 1일", "수행한 날, 모두 2일",
        ])

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_manual_bell_korean(self):
        bell = (V13 / "Elder/OneTapBellView.swift").read_text()
        menu = (V13 / "MenuSheet.swift").read_text()
        code = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind", 1)[0]
        code += '\nL10n.lang = "ko"\nlet count = 3\n'
        for field in ("title", "word", "countText", "sitTitle"):
            body = bell.split(f"var {field}: String {{", 1)[1].split("\n    }", 1)[0]
            code += f"var {field}: String {{{body}\n}}\n"
        code += "print(title, word, countText, sitTitle, separator: \"\\n\")"
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            "종", "알아차림 +1", "3회", "1분 앉기",
        ])
        self.assertIn('destination(OneTapBellView.title, "bell")', menu)
        self.assertIn("ElderPanel(title: word)", bell)   # the approved bell has one heading, and no share button

    def test_every_practice_but_a_noticing_tap_sets_the_bell(self):
        for path in V13.rglob("*.swift"):
            for call in re.findall(r"V13Analytics\.practiced\((.+?)\)", path.read_text()):
                if path.name == "OneTapBellView.swift":
                    self.assertEqual(call, '.aware, by: "self"')
                else:
                    self.assertIn(call, ('.aware, by: "bell"', '.aware, by: "self"', '.aware, by: opened == nil ? "self" : "bell"', "kind, early: early"), path.name)
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        body = record.split("static func practised(", 1)[1].split("\n    }", 1)[0]
        self.assertLess(body.index("$0.practise("), body.index("ReminderPlanner.scheduleNextDays()"))

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_practice_completion_and_launch(self):
        # Run the view callbacks, day counter and launch queue with a fake clock and SDK.
        elder = V13 / "Elder"
        sit = (elder / "ElderPractices.swift").read_text()
        work = (elder / "ElderWorks.swift").read_text()
        record = (elder / "ElderRecord.swift").read_text()
        path = (elder / "ElderPath.swift").read_text()
        analytics = (V13 / "V13Analytics.swift").read_text()
        manager = (V13.parent / "Services/AnalyticsManager.swift").read_text()

        def between(source, left, right):
            return source[source.index(left):source.index(right, source.index(left))]

        track = between(manager, "func track(_ event:", "func trackScreenViewed(")
        track = "\n".join(line for line in track.splitlines() if "logger.debug" not in line and "UserDefaults." not in line)
        code = """
import Foundation
typealias MixpanelType = Any
class Mixpanel {
    static let sdk = Mixpanel()
    static func mainInstance() -> Mixpanel { sdk }
    var sent = [[String:Any]]()
    func track(event: String, properties: [String:Any]) { sent.append(properties) }
}
""" + between(manager, "enum AnalyticsEvent:", "enum AnalyticsScreenID:") + """
class AnalyticsManager {
    static let shared = AnalyticsManager()
    var launchEvents: [(AnalyticsEvent, [String:Any])]? = []
    var context: [String:Any] = ["app_environment":"unknown", "ran_test_build":false]
    func flush() { flushLaunchEvents() }
""" + track + """
}
enum V13Analytics {
    static let flow = "v13", elderVoice = "text_only"
""" + between(analytics, "enum Practice:", "static func worked(") + """
}
class ElderRecord {
    var spareSeconds = 0, historySpareSeconds: Int?, spareDay: String?, sitDays = 0, lastSitDay: String?
""" + between(path, "mutating func addSit", "mutating func ring(").replace("mutating ", "") + """
    var saved = 0
    func sat(seconds: Int, finished: Bool) -> Int {
        saved += seconds
        return addSit(seconds: seconds, on: "today", finished: finished).history
    }
    static func endSitting(_ id: Int, seconds: Int) -> Date? { Date() }
""" + between(record, "static func practised(", "let time = Calendar.current") + """
    }
}
struct ElderVoice { static let shared = ElderVoice(); func bell() {} }
""" + between(path, "struct ElderNotices:", "struct ElderPlan:") + """
class PracticeSync {
    static let shared = PracticeSync()
    var recorded = 0
    func recordWork(_ consent: Bool, id: Int, kind: String, start: Date, seconds: Int, completed: Bool, reactions: [Int?]) {
        precondition(consent && id == 1 && kind == "sit" && reactions == [nil])
        recorded += 1
    }
}
class Session {
    var notices = ElderNotices(), bells = [20.0], workConsent = true
    let record = ElderRecord()
    enum Phase { case running, finished, done }
    var phase = Phase.running, early = false, counted = false, practised = false
    var open = false, elapsed = 60.0, total = 120.0, sittingID = 1, walks = true
    var noticesSaved = 0
    func keepNotices() { noticesSaved += 1 }
    var sitting: Session { self }
    var plan = (kind:"sit", more:false)
    func stop() -> Int { phase = .finished; return Int(elapsed) }
""" + between(sit, "private func halt()", "private var remaining").replace("private ", "") + between(sit, "private func count(", "\n}") + """
    func disappear() {
""" + sit.split(".onDisappear {", 1)[1].split("ElderVoice.shared.hush()", 1)[0] + """
    }
    func changed() {
""" + sit.split(".onChange(of: sitting.phase) { phase in", 1)[1].split("\n        }", 1)[0] + """
    }
    func leaveWork() {
""" + work.split(".onDisappear { ", 1)[1].split(" }\n", 1)[0] + """
    }
    func cancelledWork() {
        let clock = Task {}
""" + between(work, "let session = sittingID", "if listens {") + between(work, "guard !Task.isCancelled, sittingID", "\n    }") + """
    }
    func stopWork() {
""" + work.split('"stophere")) { ', 1)[1].split(" }", 1)[0] + """
    }
""" + between(work, "private func finish(reachedEnd:", "let duration =").replace("private ", "") + """
        let seconds = Int(elapsed), start = Date()
        phase = .done
""" + between(work, "let minutes = record.sat(", "// sat") + between(work, "if seconds >= 30 {", "if listens {") + """
    }
}
let m = AnalyticsManager.shared, sdk = Mixpanel.sdk
V13Analytics.practiced(.aware, by: "bell")
let premature = sdk.sent.count
m.context = ["app_environment":"sandbox", "ran_test_build":true]
m.flush()
m.flush()
for kind in [V13Analytics.Practice.deed, .mirror, .sermon] { ElderRecord.practised(kind) }
var days = [Int]()
for action in ["leave", "finished", "open-leave", "open-stop", "stop",
               "work-stop", "work-finished", "work-open-stop", "work-open-leave", "work-timeout", "work-cancel"] {
    let s = Session()
    PracticeSync.shared.recorded = 0
    s.open = action.contains("open")
    if action == "open-stop" { s.elapsed = 30 }
    switch action {
    case "leave", "open-leave": s.disappear()
    case "finished": s.phase = .finished; s.halt()
    case "open-stop", "stop": s.halt()
    case "work-stop", "work-open-stop": s.stopWork()
    case "work-finished": s.finish(reachedEnd: true)
    case "work-open-leave": s.leaveWork()
    case "work-timeout": s.finish(quiet: true)
    default:
        await Task {
            withUnsafeCurrentTask { $0?.cancel() }
            s.cancelledWork()
        }.value
        precondition(s.phase == .done)
    }
    if action.hasPrefix("work") { s.leaveWork() } else { s.changed(); s.disappear() }
    precondition(s.record.saved == Int(s.elapsed), action)
    precondition(s.noticesSaved == (action.hasPrefix("work") ? 0 : 1), action)
    precondition(PracticeSync.shared.recorded == s.noticesSaved, action)
    days.append(s.record.sitDays)
}
let brief = Session()
brief.open = true
brief.elapsed = 29
brief.halt()
precondition(brief.record.saved == 29 && brief.record.sitDays == 0)
print(String(data: try! JSONSerialization.data(withJSONObject: [premature, days, sdk.sent]), encoding: .utf8)!)
"""
        run = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, env={**os.environ, "TZ": "Asia/Kathmandu"})
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        premature, days, events = json.loads(run.stdout)
        with self.subTest("completion days"):
            self.assertEqual(days, [0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0])
        with self.subTest("launch"):
            self.assertEqual(premature, 0)
            self.assertEqual(events[0]["app_environment"], "sandbox")
            self.assertIs(events[0]["ran_test_build"], True)
            self.assertEqual(events[0]["time"], events[0]["event_timestamp"])
            self.assertEqual(events[0]["by"], "bell")
        with self.subTest("local day"):
            self.assertEqual([e.get("utc_offset_minutes") for e in events], [345] * 15)
        with self.subTest("one event per session"):
            self.assertEqual([e["practice"] for e in events], ["aware", "deed", "mirror", "sermon"] + ["sit"] * 5 + ["walk"] * 6)
            self.assertTrue(all("early" not in e for e in events[:4]))
            for event, completed in zip(events[4:], days):
                self.assertIs(event.get("early"), not completed)

    def test_active_sitting_has_one_start_and_uses_the_same_owner(self):
        elder = V13 / "Elder"
        works = (elder / "ElderWorks.swift").read_text()
        record = (elder / "ElderRecord.swift").read_text()
        start = works.split("private func begin(pick selected: Int? = nil) {", 1)[1].split("\n    }", 1)[0]
        self.assertLess(start.index("guard phase == .intro, sittingID == nil"), start.index("pick = selected"))
        self.assertLess(start.index("pick = selected"), start.index("ElderRecord.beginSitting"))
        self.assertIn("guard let owner = ChatClient.currentOwner()", record.split("static func beginSitting(", 1)[1].split("\n    }", 1)[0])
        self.assertIn("session.generation == AppState.shared.chatGeneration", record)
        for path in ("ElderWorks.swift", "ElderPractices.swift"):
            source = (elder / path).read_text()
            self.assertLess(source.index("ElderRecord.endSitting("), source.index("record.sat(seconds: seconds"))
            self.assertIn("as: plan.kind, start: start", source)

    def test_plan_history_counts_only_eligible_practice_minutes(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        sat = record.split("func sat(seconds:", 1)[1].split("\n    }", 1)[0]
        self.assertIn("return minutes.history", sat)
        self.assertIn("adding(minutes.journal,", sat)
        self.assertIn("addSit(seconds: seconds, on: key, finished: finished)", sat)
        self.assertIn("practice(on: key)", sat)
        self.assertIn("Self.practice(on: key, change)", record)
        self.assertIn("let key = date ?? dateKey ?? dayKey()", record)
        for view in ("ElderPractices", "ElderWorks"):
            source = (V13 / f"Elder/{view}.swift").read_text()
            self.assertIn("let minutes = record.sat(seconds: seconds", source)
            self.assertRegex(source, r"ElderRecord\.practised\([^\n]+minutes: minutes, as: plan.kind")
        self.assertIn("kind: name, minutes: minutes)", record)

    def test_the_voice_goes_on_when_the_screen_goes_off(self):
        self.assertIn("<string>audio</string>", (APP / "aniccaios/Info.plist").read_text())
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        self.assertIn("phase == .background, !speaksOn { ElderVoice.shared.hush() }", room)
        self.assertIn("case .sermon, .told, .bedtime: return true", room)
        self.assertIn("carries: made == nil", room)
        works = (V13 / "Elder/ElderWorks.swift").read_text()
        self.assertIn('hold(title: ui("t." + plan.kind))', works)
        # Only the work that calls now and then goes on in a pocket: by sound, never by a buzz iOS would not play.
        self.assertIn('if now == .background, cut == nil, listens || sign == "touch" || !ElderVoice.shared.isHolding {', works)
        leaving = works.split(".onChange(of: scenePhase) { now in", 1)[1].split("AVAudioSession.interruptionNotification", 1)[0]
        self.assertNotIn("finish(", leaving)
        # A phone call, or dictating in another app, pauses the work. It must not ring the last bell and end it.
        pause = works.split("AVAudioSession.interruptionNotification)", 1)[1].split(".onDisappear", 1)[0]
        self.assertIn("cut = CACurrentMediaTime()", pause)
        self.assertIn("goBack()", pause)
        self.assertNotIn("finish()", pause)
        back = works.split("private func goBack()", 1)[1].split("\n    }", 1)[0]
        self.assertIn("begun += CACurrentMediaTime() - cut", back)
        self.assertIn("ElderVoice.shared.regain()", back)
        self.assertIn("silence?.isPlaying == true", (V13 / "Elder/ElderVoice.swift").read_text())
        finish = works.split("private func finish(reachedEnd: Bool = false, quiet: Bool = false)", 1)[1]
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
        self.assertIn("if celebrates || !dropped { afterPractice() } else { noticed = false }", room)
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
        self.assertEqual(words.count("ElderBellList(memory:"), 2, "the settings page and the elder both show the times")
        # What goes to the AI companies, and that a bell may rest, is told in one line before the yes. Only the yes starts it.
        times = words.split("struct ElderTimesView", 1)[1].split("struct DailyWordsView", 1)[0]
        self.assertIn("ElderBellList.note", times)
        self.assertIn("ElderBellList.sentTo", times)
        self.assertIn("$0.lots = true", times)
        for company in ("OpenRouter", "Anthropic"):
            self.assertEqual(words.split("static var sentTo: String {", 1)[1].split("\n    }", 1)[0].count(company), len(TEXT_LANGS))
        settings = (V13 / "DailyWords.swift").read_text().split("struct DailyWordsView", 1)[1]
        self.assertIn("ElderBellList.note", settings)
        self.assertIn("ElderBellList.sentTo", settings)
        self.assertIn("$0.lots = auto", settings)
        app = "".join(p.read_text() for p in V13.rglob("*.swift"))
        self.assertEqual(app.count(".lots = true"), 2)
        plan = (V13 / "OnboardingState.swift").read_text()
        self.assertIn("guard lot?.sent != false else", plan)

    def test_hard_day_uses_normal_local_replanning(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        remember = record.split("static func remember(", 1)[1].split("func practice(", 1)[0]
        self.assertLess(remember.index("memory.save("), remember.index("ReminderPlanner.replanBells("))
        planner = (V13 / "OnboardingState.swift").read_text()
        local = planner.split("static func replanBells(", 1)[1].split("private static func replace(", 1)[0]
        self.assertIn("owner == ChatClient.currentOwner()", local)
        self.assertIn("await replace(days: windowDays)", local)
        self.assertNotIn("askPlan", local)
        self.assertIn("guard authorized, !paused, days > 0", planner)
        self.assertIn("!quiet.contains(where:", planner)
        self.assertIn("stored.comparable(bell)", planner)
        self.assertIn("savedDraws.comparable(bell)", planner)
        self.assertNotIn("lotRevision", (V13 / "V13Analytics.swift").read_text())

    def test_daily_plan_only_counts_complete_reviews(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        plan = record.split("static func askPlan()", 1)[1].split("let known =", 1)[0]
        self.assertIn("ElderPath.keptIfComplete(", plan)
        self.assertIn("let practice = current", plan)

    def test_only_the_bell_calls_while_sitting(self):
        works = (V13 / "Elder/ElderWorks.swift").read_text()
        loop = works.split("private func run() async", 1)[1].split("private func reach(", 1)[0]
        self.assertIn("ElderVoice.shared.bell(soft: night)   // 合図は鐘だけ", loop)
        for gone in ("work.call", "speaks", "byvoice", "byVoice"):
            self.assertNotIn(gone, works)

    def test_ai_teaching_reaches_the_closing_precept_only(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        self.assertIn("SermonView(record: record, name: nil, made: plan", room)
        self.assertIn("ElderPath.precept(for: name, teaching: made?.teaching,", room)
        self.assertIn("$0.heard(spare ?? name, spare == nil ? made : nil, on: key)", room)

    def test_a_finished_day_at_noon_is_not_sent_to_rest(self):
        # The daytime suggestion should agree with the Walk button.
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        self.assertIn('case .done: return "home.walk"', room)
        self.assertIn('case .done: main(ui("walkbtn")', room)

    def test_only_the_hard_menu_tap_teaches_the_hour(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        menu = room.split("onWork: { kind in", 1)[1].split('guard kind != "stones"', 1)[0]
        tap = menu.split('guard kind != "hard" else {', 1)[1].split("return", 1)[0]
        self.assertIn("act = .hard", tap)
        self.assertIn(".saidHard(", tap)
        self.assertEqual(room.count(".saidHard("), 1)
        self.assertIn("ReminderPlanner.scheduleNextDays()", tap)
        support = room.split("ElderReliefView(record: record, visit: visit)", 1)[1].split("case .renew", 1)[0]
        self.assertLess(support.index("guard self.act == .relief(visit)"), support.index("self.act = .hard"))
        self.assertIn("if needsSupport, visit.belongs(", support)
        opened = room.split("private func readOpenedWord()", 1)[1].split("private func markMoneyDay", 1)[0]
        self.assertLess(opened.index("let work = ReminderPlanner.openedWork"), opened.index("ReminderPlanner.openedWork = nil"))
        self.assertIn("act = .hard", opened.split("if work == .hard", 1)[1].split("return", 1)[0])

    def test_open_practice_home_and_work(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        works = (V13 / "Elder/ElderWorks.swift").read_text()
        path = (V13 / "Elder/ElderPath.swift").read_text()
        voice = (V13 / "Elder/ElderVoice.swift").read_text()
        home = room.split("private var home: some View", 1)[1].split("} footer: {", 1)[1].split(".task(id: homeLine", 1)[0]
        self.assertNotIn("elder-notice", home)
        self.assertIn('accessibilityIdentifier("elder-jar")', home)
        # Founder, 2027-01-01: home is the one thing to do and the jar. Everything else is in the menu.
        self.assertEqual(home.count("accessibilityIdentifier("), 1)
        self.assertIn("mainButton", home)
        self.assertIn("recent: record.memory.recent ?? []", room)
        intro = works.split("case .intro:", 1)[1].split("case .running:", 1)[0]
        self.assertNotIn('begin(spacing', intro)  # the person is never asked how the sounds are spaced
        self.assertIn('Button(ui("twoMinutes")) { begin(pick: 2) }', intro)
        self.assertIn('Button(ui("until")) { begin(pick: 0) }', intro)
        self.assertIn('Button("\\(plan.minutes) \\(ui("minutes"))") { begin() }', intro)
        self.assertIn('accessibilityIdentifier("elder-work-two")', intro)
        self.assertIn('accessibilityIdentifier("elder-work-until")', intro)
        self.assertNotIn("notnow", intro)
        self.assertIn("ElderStartBar(onMenu: onMenu)", intro)
        self.assertNotIn("canChooseLength", intro)
        self.assertNotIn("deep", intro)
        done = works.split("case .done:", 1)[1].split(".task {", 1)[0]
        self.assertIn("if canGoOn", done)
        self.assertIn("guard phase == .done, canGoOn", works)
        self.assertIn("length.canContinue(saved: savedSeconds)", works)
        self.assertIn("savedGeneration == AppState.shared.chatGeneration", works)
        self.assertIn("savedOwner == ChatClient.currentOwner()", works)
        self.assertIn("record.day.minutes == before + length.minutes", works)
        self.assertIn("if reachedEnd", works)
        self.assertIn("finish(reachedEnd: true)", works)
        self.assertLess(works.index("guard let start = ElderRecord.endSitting("), works.index("savedSeconds = seconds"))
        self.assertIn("ear = 0", works.split("private func goOn() {", 1)[1])
        self.assertIn("length.previous + Int(elapsed)", works)
        self.assertEqual(works.count('"length": length.label'), 2)
        self.assertIn('Button(ui("stay")) { goOn() }', done)
        self.assertIn('accessibilityIdentifier("elder-work-stay")', done)
        go_on = works.split("private func goOn() {", 1)[1].split("\n    }", 1)[0]
        self.assertIn("begin(pick: 0)", go_on)
        self.assertIn("wentOn = true", go_on)
        self.assertIn("night = hour >= 21 || hour < 4", works)
        self.assertIn("ElderVoice.shared.bell(soft: night)", works)
        self.assertIn("if !night, !quiet { ElderVoice.shared.bell() }", works)
        self.assertIn("ElderNotices.wait(roll: .random(in: 0...1), night: night)", works)
        self.assertIn("let pace = night ? 2.0 : 1.0", works)
        self.assertIn("plan.workLength(pick: pick, wentOn: wentOn)", works)
        for key in ('"length":', '"went_on":', '"spacing": beats.spacing.rawValue'):
            self.assertIn(key, works)
        self.assertIn("func bell(soft: Bool = false)", voice)
        self.assertIn("volume: soft ? 0.35 : 1", voice)
        variety = path.split("static func variety(", 1)[1].split("private static func varied", 1)[0]
        self.assertIn("recent: [ElderPlan.Did] = []", variety)
        self.assertIn("stayed[item.kind, default: 0]", variety)
        self.assertIn("favoriteDays[favorite]", variety)
        self.assertIn("enum Spacing: String, Equatable { case fixed, jitter }", path)
        self.assertIn("static let gap = 5.0", path)
        self.assertIn("static let jitterMin = 2.0", path)
        self.assertIn("static let jitterMax = 10.0", path)
        self.assertIn("beatIndex(at: second + Self.lead)", path)
        rows = {r["id"]: r for r in json.loads(SCRIPT.read_text())}
        self.assertEqual((rows["ui.twoMinutes"]["ja"], rows["ui.twoMinutes"]["en"]), ("2分", "2 minutes"))
        self.assertEqual((rows["ui.until"]["ja"], rows["ui.until"]["en"]), ("やめるまで、ずっと", "Until I stop"))
        self.assertEqual((rows["ui.stay"]["ja"], rows["ui.stay"]["en"]), ("このまま、ずっと", "Keep going"))

    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            crisis = (V13 / "CrisisSupport.swift").read_text()
            self.assertIn("CrisisSupport.lines(region: Locale.current.region?.identifier)", crisis)
            medicine = crisis[crisis.index("enum CrisisSupport"):crisis.index("struct MedicineSupportCard")]
            bell = (V13 / "Elder/OneTapBellView.swift").read_text()
            tap = bell.split("private func tap() {", 1)[1].split("Task {", 1)[0]
            record = (V13 / "Elder/ElderRecord.swift").read_text()
            tabs = (V13 / "MainTabsView.swift").read_text()
            storage = tabs[tabs.index("struct PracticeLog {"):tabs.index("    func isClosed(")] + "}\n"
            storage += "enum PracticeSync { static func queue(_ days: [String: PracticeLog.Day]) {} }\n"
            storage += (V13 / "PracticeToday.swift").read_text().split("import SwiftUI")[1].split("\n}", 1)[0] + "\n}\n"
            storage += record[record.index("extension ElderMemory {"):]
            methods = record[record.index("func reload("):record.index("    private static func showOutside(")]
            methods += record[record.index("private static func log()"):record.index("    var day:")]
            methods += record[record.index("static func practice("):record.index("    private struct Sitting {")]
            methods += record[record.index("static func remember("):record.index("    func sat(")]
            harness = HARNESS.replace("// BELL_STORAGE", storage.replace("UserDefaults", "BellDefaults"))
            change = record.split("self?.reload(", 1)[1].split(")", 1)[0]
            harness = harness.replace("/* BELL_CHANGE */", f"reload({change})")
            harness = harness.replace("// BELL_RECORD", methods.replace("UserDefaults", "BellDefaults"))
            main.write_text(harness.replace("// BELL_TAP", tap).replace("import Foundation\n", "import Foundation\n" + medicine, 1))
            exe = Path(tmp) / "elder"
            build = subprocess.run(["swiftc", str(V13 / "PracticeProgress.swift"), str(V13 / "Elder/ElderPath.swift"), str(V13 / "Elder/ElderRelief.swift"), str(V13 / "OnboardingConfig.swift"),
                                    str(main), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-3000:])
            words = ",".join(w["id"] for w in json.loads((V13 / "daily-words.json").read_text()))
            run = subprocess.run([str(exe), str(SCRIPT), words, *TEXT_LANGS, str(V13 / "Elder/last-call.json")], capture_output=True, text=True)
            self.assertEqual(run.stdout.strip(), "ok", run.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
