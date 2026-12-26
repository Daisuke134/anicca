import SwiftUI

/// 最初の一分。説明より先に、息をひとつ。そのあと、押すだけの問いが二つ。名前は聞かない（使わないため）。
struct ElderFirstMinuteView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void

    private enum Moment: Equatable { case start, hello, breathing(Int), drop, worry, level, promise(String), tomorrow, answer([String], after: Int) }
    @State private var moment = Moment.start
    @State private var noticed = false
    @State private var asking = false

    static let worries = ["words", "work", "future", "blame", "sleep", "none"]
    static let levels = ["never", "sometimes", "daily"]

    /// 今日の鐘がまだ残っていれば「今日のうちに」、もう鳴り終わっていれば「明日の朝」。
    static func promise(at now: Date = Date()) -> String {
        // 初回の標準時刻を試算するだけ。通知の予約は本人が許可したあと。
        let today = ReminderPlanner.Schedule().fireDates(now: now, calendar: .current, authorized: true,
                                                         minutes: DailyWordPlan.defaults(count: 3), days: 1)
        return today.isEmpty ? "first.promise" : "first.promise.today"
    }

    static func movesToTomorrow(_ line: String, first: Date?, now: Date = Date(), calendar: Calendar = .current) -> Bool {
        guard line == "first.promise.today", let first,
              let tomorrow = calendar.date(byAdding: .day, value: 1, to: now) else { return false }
        return calendar.isDate(first, inSameDayAs: tomorrow) && calendar.component(.hour, from: first) < 12
    }

    var body: some View {
        Group {
            switch moment {
            case .start:
                ElderStart { sound in
                    UserDefaults.standard.set(sound, forKey: ElderVoice.enabledKey)
                    V13Analytics.answered("sound", sound ? "on" : "off")
                    moment = .hello
                }
            case .hello:
                ElderTalk(ids: ["first.hello", "first.breath"], button: ui("next"), onDone: { moment = .breathing(0) }, flows: true, hopsIn: true)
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
                        guard granted else { onDone(); return }
                        let first = await ReminderPlanner.scheduleNextDays().value
                        if Self.movesToTomorrow(line, first: first) {
                            moment = .tomorrow
                        } else {
                            onDone()
                        }
                    }
                }, declineButton: ui("notnow"), onDecline: {
                    V13Analytics.morningVisit("skipped")
                    onDone()
                })
                .disabled(asking)
            case .tomorrow:
                // 許可を待つ間に最後の鐘が過ぎたときだけ。もう一度許可を聞かない。
                ElderTalk(ids: ["first.promise"], button: ui("next"), onDone: onDone, flows: true)
            }
        }
        .environmentObject(record)
        .transition(.opacity)
        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: moment)
    }
}

/// いちばん最初の画面。声と鐘を出すかを、長老が話し出す前に選ぶ。あとからは、右上のスピーカーで変えられる。
/// 声のない言語にはスピーカーのボタンがないので、「音なし」は出さない。
private struct ElderStart: View {
    let onStart: (Bool) -> Void
    private let scene = ElderScene.now

    var body: some View {
        GeometryReader { space in
            VStack(spacing: AstryxTokens.space.s3) {
                Spacer()
                ElderFace(face: "happy").frame(width: space.size.width * 0.46)
                ViewThatFits(in: .vertical) {
                    words
                    ScrollView { words }
                }
                Button(ui("start.voice")) { onStart(true) }
                    .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-start-voice")
                if ElderVoice.speaks {
                    Button(ui("start.quiet")) { onStart(false) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-start-quiet")
                }
                Spacer()
            }
            .padding(.horizontal, AstryxTokens.space.s5)
            .frame(width: space.size.width, height: space.size.height)
        }
        .background {
            ZStack {
                scene.ground
                Image(scene.image).resizable().scaledToFill()
                Color.black.opacity(0.72)
            }
            .ignoresSafeArea()
            .accessibilityHidden(true)
        }
        .environment(\.colorScheme, .dark)
    }

    private var words: some View {
        Text(ElderPath.phrased(ui("start"), lang: L10n.lang))
            .font(ElderFont.words)
            .foregroundStyle(ElderInk.words)
            .multilineTextAlignment(.center)
            .lineSpacing(AstryxTokens.space.s2)
            .fixedSize(horizontal: false, vertical: true)
            .elderThick()
            .elderRead(ui("start"))
            .accessibilityIdentifier("elder-words")
            .padding(.vertical, AstryxTokens.space.s4)
            .frame(maxWidth: .infinity)
    }
}
