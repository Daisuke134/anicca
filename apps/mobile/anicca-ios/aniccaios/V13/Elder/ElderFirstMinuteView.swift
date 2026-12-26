import SwiftUI

/// 最初の一分。説明より先に、息をひとつ。そのあと、押すだけの問いが二つ。名前は聞かない（使わないため）。
struct ElderFirstMinuteView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void

    private enum Moment: Equatable { case hello, breathing(Int), drop, worry, level, promise(String), answer([String], after: Int) }
    @State private var moment = Moment.hello
    @State private var noticed = false
    @State private var asking = false

    static let worries = ["words", "work", "future", "blame", "sleep", "none"]
    static let levels = ["never", "sometimes", "daily"]

    /// 今日の鐘がまだ残っていれば「今日のうちに」、もう鳴り終わっていれば「明日の朝」。
    static func promise(at now: Date = Date()) -> String {
        let time = Calendar.current.dateComponents([.hour, .minute], from: now)
        let minute = (time.hour ?? 0) * 60 + (time.minute ?? 0)
        return DailyWordPlan.defaults(count: 3).contains { $0 > minute + 5 } ? "first.promise.today" : "first.promise"
    }

    var body: some View {
        Group {
            switch moment {
            case .hello:
                ElderTalk(ids: ["first.hello", "first.breath"], button: ui("next"), onDone: { moment = .breathing(0) }, flows: true, walksIn: true)
            case .breathing(let count):
                let id = count % 2 == 0 ? "first.in" : "first.out"
                ElderStage(face: "blink", text: ElderScript.text(id), deep: true) { Color.clear.frame(height: AstryxTokens.size.touch) }
                    .task(id: count) {
                        ElderVoice.shared.say(id)
                        try? await Task.sleep(nanoseconds: UInt64(ElderFace.halfBreath * 1_000_000_000))
                        guard !Task.isCancelled else { return }
                        moment = count < 1 ? .breathing(count + 1) : .drop
                    }
            case .drop:
                ElderTalk(ids: ["first.drop"], button: ui("next"), onDone: { moment = .worry }, flows: true,
                          joy: ElderJoy(tile: 0))
                    .onAppear {
                        guard !noticed else { return }
                        noticed = true
                        record.notice()
                        ElderVoice.shared.bell()
                    }
            case .worry:
                ElderAsk(id: "ask.worry", choices: Self.worries.map { ($0, ui("w." + $0)) }) { key in
                    record.remember { $0.worry = key }
                    V13Analytics.answered("worry", key)
                    moment = .answer(ElderScript.ids("worry." + key), after: 0)
                }
            case .level:
                ElderAsk(id: "ask.level", choices: Self.levels.map { ($0, ui("l." + $0)) }) { key in
                    record.remember { $0.level = key }
                    V13Analytics.answered("level", key)
                    moment = .answer(["level." + key], after: 1)
                }
            case .answer(let ids, let after):
                ElderTalk(ids: ids, button: ui("next"), onDone: { moment = after == 0 ? .level : .promise(Self.promise()) }, flows: true)
                    .id(ids)
            case .promise(let line):
                ElderTalk(ids: [line], button: ui("yes"), onDone: {
                    // 「うん、来て」と言った人にだけ、通知の許可を聞く。
                    guard !asking else { return }
                    asking = true
                    Task { @MainActor in
                        let granted = await NotificationScheduler.shared.requestAuthorizationIfNeeded()
                        V13Analytics.morningVisit(granted ? "granted" : "denied")
                        if granted { ReminderPlanner.scheduleNextDays() }
                        onDone()
                    }
                }, declineButton: ui("notnow"), onDecline: {
                    V13Analytics.morningVisit("skipped")
                    onDone()
                })
            }
        }
        .environmentObject(record)
        .transition(.opacity)
        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: moment)
    }
}
