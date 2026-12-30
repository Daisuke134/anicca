import SwiftUI

/// 最初の一分。説明より先に、息をひとつ。そのあと、押すだけの問いが二つ。名前は聞かない（使わないため）。
struct ElderFirstMinuteView: View {
    @ObservedObject var record: ElderRecord
    /// はじめて入れた人にだけ、どこで知ったかを聞く。前の版から使っている人は、部屋の中でこの一分を通るので聞かない。
    var asksHeard = false
    let onDone: () -> Void

    private enum Moment: Equatable { case start, hello, breathing(Int), drop, worry, level, heard, promise(String), answer([String], after: Int) }
    @State private var moment = Moment.start
    @State private var noticed = false
    @State private var asking = false
    @State private var counted = false

    static let worries = ["words", "work", "future", "blame", "sleep", "none"]
    static let sources = ["tiktok", "instagram", "youtube", "x", "appstore", "friend", "ai", "other"]
    private static let heardKey = "v13.elder.heardAsked"
    static let levels = ["never", "sometimes", "daily"]

    /// 今日の鐘がまだ残っていれば「今日のうちに」、もう鳴り終わっていれば「明日の朝」。
    /// 使った直後の1時間は鐘を控える（ReminderPlanner.fireDates）。その間の鐘は、来ると約束しない。
    static func promise(at now: Date = Date()) -> String {
        let time = Calendar.current.dateComponents([.hour, .minute], from: now)
        let minute = (time.hour ?? 0) * 60 + (time.minute ?? 0)
        return DailyWordPlan.defaults(count: 3).contains { $0 > minute + 60 } ? "first.promise.today" : "first.promise"
    }

    private var next: Moment {
        asksHeard && !UserDefaults.standard.bool(forKey: Self.heardKey) ? .heard : .promise(Self.promise())
    }

    private func heard(_ key: String) {
        UserDefaults.standard.set(true, forKey: Self.heardKey)
        V13Analytics.answered("heard", key)
        moment = .promise(Self.promise())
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
                    guard moment == .worry else { return }
                    // 一滴のあとに本人が進んだ印。自動送りや、部屋からの練習では数えない。
                    if asksHeard, ElderMemory.markFirstWork(for: ChatClient.currentOwner()) {
                        V13Analytics.firstWorkCompleted()
                    }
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
                ElderTalk(ids: ids, button: ui("next"), onDone: { moment = after == 0 ? .level : next }, flows: true)
                    .id(ids)
            case .heard:
                ElderAsk(id: "ui.heard", choices: Self.sources.map { ($0, ui("h." + $0)) }, onSkip: { heard("skipped") }) { heard($0) }
            case .promise(let line):
                ElderTalk(ids: [line], button: ui("yes"), onDone: {
                    // 「うん、来て」と言った人にだけ、通知の許可を聞く。
                    guard !asking else { return }
                    asking = true
                    if line == "first.promise" { UserDefaults.standard.set(ElderRecord.dayKey(), forKey: ElderBellList.promisedKey) }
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
        .onAppear {
            guard !counted else { return }   // 場面が入れかわるたびに呼ばれることがある
            counted = true
            V13Analytics.scene(Self.scene(moment))
        }
        .onChange(of: moment) { V13Analytics.scene(Self.scene($0)) }
    }

    private static func scene(_ moment: Moment) -> String {
        switch moment {
        case .start: return "first.start"
        case .hello: return "first.hello"
        case .breathing(let count): return "first.breath\(count)"
        case .drop: return "first.drop"
        case .worry: return "first.worry"
        case .level: return "first.level"
        case .answer(_, let after): return after == 0 ? "first.worry_answer" : "first.level_answer"
        case .heard: return "first.heard"
        case .promise: return "first.promise"
        }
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
                Button(ui("start.quiet")) { onStart(false) }
                    .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-start-quiet")
                Spacer()
            }
            .padding(.horizontal, AstryxTokens.space.s5)
            .frame(width: space.size.width, height: space.size.height)
        }
        .background {
            ZStack {
                scene.ground
                Image(scene.image).resizable().scaledToFill()
                ElderInk.dusk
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
