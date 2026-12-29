import Foundation

/// 「聴く」を選んだ時点と実際に画面に出た時点を照合する。本人と同意の鍵は保存・送信しない。
struct ElderSermonContext: Equatable {
    let owner: ChatClient.Owner
    let generation: UUID
    let revision: UUID
    let consent: UUID
    let day: String
    let language: String
    let source: ElderWeekPractice.Source
    let weeklyName: String?
}

@MainActor extension ElderRecord {
    static func sermonContext(manual: Bool) -> ElderSermonContext? {
        guard let owner = ChatClient.currentOwner() else { return nil }
        let memory = ElderMemory.load(for: owner)
        guard memory.lots == true, let revision = memory.lotRevision,
              let consent = memory.weekConsent, let joined = memory.weekJoined else { return nil }
        let day = dayKey(), language = L10n.lang, generation = AppState.shared.chatGeneration
        func visit(_ source: ElderWeekPractice.Source, _ name: String? = nil) -> ElderSermonContext {
            ElderSermonContext(owner: owner, generation: generation, revision: revision, consent: consent,
                               day: day, language: language, source: source, weeklyName: name)
        }
        if manual { return visit(.manual) }
        guard day >= joined,
              let week = ElderWeek(day: day, language: language, consent: true,
                                   automatic: DailyWordPlan.current?.own == nil, hard: memory.hardDay == day),
              let worry = memory.worry, let days = PracticeLog(owner: owner, generation: generation)?.days,
              week.request(worry: worry, utcOffset: TimeZone.current.secondsFromGMT() / 60, practice: { date in
                  let item = days[date]
                  return (item?.minutes, item?.deeds, item?.precepts ?? [:])
              }) != nil else { return visit(.ineligible) }
        if ElderPath.plannedSermon(memory, on: day, lang: language) != nil { return visit(.daily) }
        func recorded(_ id: String) -> Bool {
            let lines = ElderScript.ids("sermon." + id)
            let precept = ElderPath.precept(for: id, heard: memory.sermonsHeard, hard: memory.hardPrecept)
            return !lines.isEmpty && lines.allSatisfy { ElderVoice.url($0) != nil }
                && ElderVoice.url("precept." + precept) != nil
        }
        if day == joined { return visit(recorded(ElderPath.sermon(memory)) ? .device : .fallback) }
        guard let reply = memory.weekReply, let start = memory.weekStart, memory.weekLanguage == language,
              let name = week.sermon(in: reply, expectedStart: start, sermons: ElderPath.sermons, hasAllAudio: recorded)
        else { return visit(.fallback) }
        return visit(.weekly, name)
    }

    static func showedSermon(_ context: ElderSermonContext, at: Date = Date()) {
        guard dayKey(at) == context.day,
              context == sermonContext(manual: context.source == .manual) else { return }
        editSermonPractice(on: context.day, at: at) { table, deeds, complete in
            table.show(day: context.day, at: at, source: context.source, deeds: deeds, complete: complete)
        }
    }

    /// 保存に成功した当日の記録だけを見る。過去日の追記や表示前に始めた瞑想は数えない。
    static func recordedSermonPractice(on day: String, at: Date = Date(), session: (Date, Int, Bool)? = nil) {
        guard dayKey(at) == day else { return }
        editSermonPractice(on: day, at: at) { table, deeds, complete in
            table.update(day: day, at: at, deeds: deeds, complete: complete)
            if let (start, seconds, walking) = session {
                table.session(start: start, end: at, seconds: seconds, walking: walking)
            }
        }
    }

    /// 新しい法話や日誌の記入がない日も、前景に戻ったときに保存期間を守る。
    static func trimSermonPractice(at: Date = Date()) {
        editSermonPractice(on: dayKey(at), at: at)
    }

    private static func editSermonPractice(on day: String, at: Date,
                                           _ edit: ((inout ElderWeekPractice, Int, Bool) -> Void)? = nil) {
        guard let owner = ChatClient.currentOwner() else { return }
        var memory = ElderMemory.load(for: owner)
        guard memory.lots == true, memory.weekConsent != nil else { return }
        var table = ElderWeekPractice()
        if let data = memory.weekPractice {
            guard let value = try? JSONDecoder().decode(ElderWeekPractice.self, from: data) else { return }
            table = value
        }
        let previous = table
        table.trim(at: at)
        if let edit {
            guard let log = PracticeLog(owner: owner, generation: AppState.shared.chatGeneration) else { return }
            let item = log.days[day]
            edit(&table, item?.deeds ?? 0, ElderPath.keptIfComplete(item?.precepts ?? [:]) != nil)
        }
        guard table != previous, let data = try? JSONEncoder().encode(table) else { return }
        memory.weekPractice = data
        memory.save(for: owner)
    }
}
