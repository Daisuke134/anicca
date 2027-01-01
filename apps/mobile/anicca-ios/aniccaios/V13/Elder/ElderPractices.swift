import SwiftUI

/// 座る・歩く。始める前に選ばせない。長さと種類は長老が決めている。
struct ElderSitView: View {
    @StateObject private var sitting: ElderSitting
    @ObservedObject var record: ElderRecord
    let plan: ElderPath.Sit
    let onDeep: () -> Void
    /// 「このまま、ずっと」。もう、やめるまで続けている時は nil。
    let onMore: (() -> Void)?
    let onDone: (_ early: Bool) -> Void
    @State private var early = false
    @State private var counted = false
    /// 最中に「気づいた」を押した数。自分でか、鐘でか。
    @State private var notices = ElderNotices()
    @State private var kept = false

    init(plan: ElderPath.Sit, record: ElderRecord, onDeep: @escaping () -> Void, onMore: (() -> Void)?,
         onDone: @escaping (_ early: Bool) -> Void) {
        _sitting = StateObject(wrappedValue: ElderSitting(plan))
        self.record = record
        self.plan = plan
        self.onDeep = onDeep
        self.onMore = onMore
        self.onDone = onDone
    }

    private var scene: ElderScene { plan.kind == "walk" ? .outdoors : .now }
    /// 声が始まる前は、することを一つだけ言う。止まっている間は、急がせない。
    private var words: String {
        if sitting.paused { return ui("paused") }
        if let line = sitting.lineID { return ElderScript.text(line) }
        switch plan.kind {
        case "stand": return ui("hint.stand")
        case "kind", "rest": return ui("t." + plan.kind)
        default: return ElderScript.text(ElderPath.hint(plan.kind) ?? "ui.hint.sit")
        }
    }
    private var goesOn: Bool { !early && !open && onMore != nil }
    /// 長さを決めずに、やめるまで続ける。
    private var open: Bool { plan.minutes == 0 }
    /// 眠る前に横になる人には、押す物を出さない。
    private var taps: Bool { plan.kind != "rest" }
    /// 途中で止めた人には、説かない。いた時間と、もどれた数だけを見せる。
    private var endLine: String? {
        if early { return nil }
        if plan.kind == "walk" { return "walk.end" }
        return plan.kind == "stand" || plan.kind == "kind" ? "ui.end." + plan.kind : "sit.end"
    }

    var body: some View {
        Group {
            if sitting.phase == .finished {
                ElderPanel(title: togetherLine(plan.before * 60 + Int(sitting.elapsed)), text: endLine.map { ElderScript.text($0) } ?? "") {
                    ElderPicture(face: "laughing", width: 172)
                    if notices.own + notices.called > 0 {
                        Text(returnedLine(notices.own + notices.called)).font(ElderFont.words).elderThick().multilineTextAlignment(.center)
                            .accessibilityIdentifier("elder-sit-returns")
                    }
                } footer: {
                    // 続けたあとに、すぐやめても、はじめの一座は終えている。
                    Button(ui("next")) { onDone(early && !plan.more) }
                        .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
                    // 二つ目は、多くて一つ。
                    if goesOn, let onMore {
                        Button(ui("stay"), action: onMore).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-stay")
                    } else if !early, plan.full > plan.minutes, record.memory.mayOfferDeep(on: ElderRecord.dayKey()) {
                        Button(ui("d.try"), action: onDeep).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-deep")
                    } else if !early {
                        ElderShareButton(surface: .friend)
                    }
                }
                .overlay { ElderJoy(drops: !early) }
                .task {
                    // 終わりの鐘の余韻を待ってから話す。
                    guard let endLine else { return }
                    try? await Task.sleep(nanoseconds: 4_000_000_000)
                    if !Task.isCancelled { ElderVoice.shared.say(endLine) }
                }
            } else {
                // 最中
                ElderStage(scene: scene, face: plan.kind == "walk" ? "happy" : "blink", text: words,
                           deep: true, ring: open ? nil : sitting.elapsed / sitting.total, speaker: false,
                           joy: sitting.phase == .running ? ElderJoy(drops: false) : nil, plain: plan.kind != "walk", tall: taps) {
                    EmptyView()
                } footer: {
                    VStack(spacing: AstryxTokens.space.s3) {
                        Text(remaining)
                            .font(ElderFont.big.monospacedDigit())
                            .foregroundStyle(ElderInk.soft)
                            .accessibilityIdentifier("elder-sit-left")
                        if sitting.paused {
                            // 電話などで止まった時だけ。
                            Button(ui("goon"), action: sitting.resume)
                                .buttonStyle(ElderButtonStyle(big: taps)).accessibilityIdentifier("elder-sit-goon")
                        } else if taps {
                            Button(ui("noticed"), action: notice)
                                .buttonStyle(ElderButtonStyle(big: true)).accessibilityIdentifier("elder-sit-tap")
                        }
                        Button(ui("stophere"), action: halt)
                            .buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-sit-stop")
                    }
                }
            }
        }
        .task { await sitting.begin() }
        // ダイナミックアイランドの「おわる」。
        .onReceive(NotificationCenter.default.publisher(for: ElderPracticeAttributes.stopAsked)) { _ in
            if plan.kind == "walk", sitting.phase == .running { halt() }
        }
        .onChange(of: sitting.phase) { phase in
            if phase == .finished, !early { count(Int(sitting.elapsed)) }
        }
        .onDisappear {
            if sitting.phase == .running { count(sitting.stop(), interrupted: true) }
            else if sitting.phase == .finished, !early { count(Int(sitting.elapsed)) }
            ElderVoice.shared.hush()
            keepNotices()
        }
    }

    private func notice() {
        guard sitting.phase == .running, !sitting.paused else { return }
        notices.tap(at: sitting.elapsed, bells: sitting.bells)
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        ElderVoice.shared.drop(inSitting: true)
    }

    /// 途中で止めても、もどれた数は残す。
    private func keepNotices() {
        guard !kept, notices.own + notices.called > 0 else { return }
        kept = true
        record.recordWorkNotices(own: notices.own, called: notices.called)
    }

    private func halt() {
        guard sitting.phase != .finished else { return }
        // 「やめるまで」の人には、やめた時が終わり。
        early = !open || sitting.elapsed < 30
        count(sitting.stop(), interrupted: early)
        ElderVoice.shared.bell()
    }

    private var remaining: String {
        let left = open ? Int(sitting.elapsed) + plan.before * 60 : max(0, Int((sitting.total - sitting.elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    private func count(_ seconds: Int, interrupted: Bool = false) {
        guard !counted else { return }
        counted = true
        guard let start = ElderRecord.endSitting(sitting.sittingID, seconds: seconds) else { return }
        let minutes = record.sat(seconds: seconds, finished: !interrupted)
        if seconds >= 30 { ElderRecord.practised(plan.kind == "walk" ? .walk : .sit, seconds: seconds, minutes: minutes, as: plan.kind, start: start, early: interrupted) }
    }
}

/// 何分いっしょにいたか。一分より短い時は、秒で言う。
func togetherLine(_ seconds: Int) -> String {
    let n = seconds < 60 ? seconds : seconds / 60
    return seconds < 60
        ? L10n.t6(ko: "\(n)초 함께 있었구나", ja: "\(n)秒、いっしょにいたね", en: "\(n) seconds together", es: "\(n) segundos juntos", fr: "\(n) secondes ensemble", de: "\(n) Sekunden zusammen", ptBR: "\(n) segundos juntos")
        : L10n.t6(ko: "\(n)분 함께 있었구나", ja: "\(n)分、いっしょにいたね", en: "\(n) min together", es: "\(n) min juntos", fr: "\(n) min ensemble", de: "\(n) Min. zusammen", ptBR: "\(n) min juntos")
}

/// 「気づいた」を押した数。
func returnedLine(_ n: Int) -> String {
    L10n.t6(ko: "\(n)번 돌아왔구나.", ja: "\(n)回、もどれたね。", en: n == 1 ? "You came back 1 time." : "You came back \(n) times.",
            es: n == 1 ? "Volviste 1 vez." : "Volviste \(n) veces.", fr: "Tu es revenu \(n) fois.", de: "Du bist \(n)-mal zurückgekommen.",
            ptBR: n == 1 ? "Você voltou 1 vez." : "Você voltou \(n) vezes.")
}

/// はじめは一つだけ受け取る。本人が同じ日に開き直したときだけ、実施を記録できる。
struct ElderDeedView: View {
    @ObservedObject var record: ElderRecord
    let onDone: (Bool) -> Void

    private var okTitle: String {
        L10n.t6(ko: "알겠어", ja: "わかった", en: "OK", es: "Vale", fr: "D’accord", de: "In Ordnung", ptBR: "Entendi")
    }

    var body: some View {
        let day = ElderRecord.dayKey()
        let week = ElderPath.week(ending: day)
        if let deed = ElderPath.deed(record.memory, week: week, skip: 0, lines: ElderScript.lines) {
            ElderStage(face: ElderScript.lines[deed.id]?.face ?? "happy", text: ElderScript.text(deed.id), tag: ui("g." + deed.kind), hopsIn: true) {
                if record.memory.deedAcknowledgedDay == day, record.memory.acknowledgedDeedID == deed.id {
                    VStack(spacing: AstryxTokens.space.s3) {
                        if record.today.deeds == 0 {
                            Button(ui("done")) {
                                onDone(record.completeDeed(deed.kind, id: deed.id, on: day))
                            }
                            .buttonStyle(ElderButtonStyle())
                            .accessibilityIdentifier("elder-deed-confirm")
                        }
                        Button(ui("close")) { onDone(false) }
                            .buttonStyle(ElderButtonStyle(quiet: true))
                            .accessibilityIdentifier("elder-deed-close")
                    }
                } else {
                    Button(okTitle) {
                        record.acknowledgeDeed(deed.id, on: day)
                        onDone(false)
                    }
                    .buttonStyle(ElderButtonStyle())
                    .accessibilityIdentifier("elder-deed-ok")
                }
            }
            .task(id: deed.id) { ElderVoice.shared.say(deed.id) }
        }
    }
}

/// 五つの鏡。裁かない。難しかった戒は、翌日の戒になる。
struct ElderMirrorView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var index = -1
    @State private var reply: String?
    @State private var hard: [String] = []

    private var name: String { ElderPath.precepts[min(max(index, 0), 4)] }

    var body: some View {
        if index < 0 {
            ElderTalk(ids: ["mirror.open"], button: ui("look"), onDone: { index = 0 }, flows: true)
        } else if index >= ElderPath.precepts.count {
            ElderTalk(ids: [hard.isEmpty ? "mirror.all" : "mirror.some"], button: ui("next"), onDone: onDone,
                      joy: ElderJoy(tile: 3), steps: ElderPath.precepts.count)
                .onAppear { ElderVoice.shared.bell() }
        } else if let reply {
            ElderTalk(ids: [reply], button: ui("next"), onDone: {
                self.reply = nil
                index += 1
            }, flows: true, steps: index + 1)
            .id(reply)
        } else {
            let id = "mirror.\(name).ask"
            ElderStage(face: "happy", text: ElderScript.text(id), note: name == "cloud" ? ui("medicine") : nil, steps: index) {
                HStack(spacing: AstryxTokens.space.s2) {
                    Button(ui("kept")) { answer(kept: true) }
                        .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-mirror-kept")
                    Button(ui("hard")) { answer(kept: false) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-mirror-hard")
                }
            }
            .id(id)
            .task(id: id) { ElderVoice.shared.say(id) }
        }
    }

    private func answer(kept: Bool) {
        let current = index, key = name
        record.practice { $0.precepts[current] = kept }
        if !kept { hard.append(key) }
        reply = "mirror.\(key)." + (kept ? "kept" : "hard")
        if kept { ElderVoice.shared.drop() }
        if current == ElderPath.precepts.count - 1 {
            record.remember { $0.hardPrecept = hard.first }
            ElderRecord.practised(.mirror)
            V13Analytics.answered("precepts_kept", String(ElderPath.precepts.count - hard.count))
        }
    }
}

/// つづいた日の数と、その言葉。読み上げでは、修行した日の合計も言う。
struct ElderRowCount: View {
    let row: Int
    var total: Int?

    private var words: String { ElderScript.ui(row == 1 ? "inrow.one" : "inrow") }

    var body: some View {
        VStack(spacing: AstryxTokens.space.s0) {
            if row > 1000 {
                Text(ui("nocount")).font(ElderFont.title).elderThick()
            } else {
                Text("\(row)").font(ElderFont.huge).elderThick(1.3)
                Text(words).font(ElderFont.count).elderThick()
            }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(row) \(words)" + (total.map { " \(ui("days")) \($0)" } ?? ""))
    }
}

/// 休みの札でも守れず、つづく日が切れた時。数が0へもどってから、取り戻す道を渡す。
private struct ElderBrokenView: View {
    let days: Int
    let total: Int
    let onMend: () -> Void
    let onDone: () -> Void
    @State private var fell = false

    var body: some View {
        ElderPanel(title: "", text: ElderScript.text("jar.broken")) {
            ElderPicture(face: "sad", width: 132)
            ElderJarArt(fill: fell ? 0 : ElderPath.jar(days: days).fill, vessel: ElderVessel(days: days)).frame(maxWidth: 117)
            ElderRowCount(row: fell ? 0 : days, total: total)
                .modifier(ElderPop(value: fell))
                .accessibilityIdentifier("elder-jar-days")
        } footer: {
            Button(ui("mend"), action: onMend).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-jar-win")
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-close")
        }
        .task {
            try? await Task.sleep(nanoseconds: 700_000_000)
            guard !Task.isCancelled else { return }
            fell = true
            ElderVoice.shared.say("jar.broken")
        }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

/// 水がめ。つづいた日が一滴ずつたまる。休んだ日は休みの札が守る。札で足りない時も、三日までのあいだなら、同じ日の三種類の修行でつながる。修行した日の合計は残る。
struct ElderJarView: View {
    @ObservedObject var record: ElderRecord
    let dropping: Bool
    /// 今日の一滴で、石がとどいた。
    var stone = false
    /// 深い修行の案内を開く。もう開いている人には渡さない。
    var onDeep: (() -> Void)?
    /// つなぎ直す日に選んだ修行。気づきだけは、この画面で終わる。
    var onPractise: (String) -> Void = { _ in }
    let onDone: () -> Void
    @State private var landed = false
    @Environment(\.scenePhase) private var scenePhase
    @State private var firstDropDay: String?
    /// 七日のお祝いの間。`lit` は、ひとつずつ灯していく数。
    @State private var glad = false
    @State private var lit: Int?
    /// 三つの修行で、前の日数とつながったところ。
    @State private var joining = false
    @State private var mending = false
    @State private var again = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private static let joinedKey = "v13.elder.joined"
    private var progress: PracticeProgress { record.progress }
    private var practisedToday: Bool { progress.practice.doneToday }
    private var line: String? {
        glad ? "jar.seven" : ElderPath.jarLine(row: row, today: practisedToday, rested: progress.practice.rested, mend: progress.mend?.done)
    }

    private var row: Int { progress.practice.current }
    /// 七つの点。七日続くと、また一つ目から灯る。
    private var week: Int { row == 0 ? 0 : (row - 1) % 7 + 1 }
    /// 札が守った日の点。今日の修行がまだの時だけ、つづいた日のうしろに出す。
    private var rests: Set<Int> { practisedToday ? [] : Set((0..<progress.practice.rested).map { week + 1 + $0 }) }
    /// 最初の一滴の日。二つ目の点を、明日の場所として見せる。
    private var firstDrop: Bool { progress.firstDropToday }
    /// 今日はじめての一滴だけが落ちる。二度目の修行で水は増えない。
    private var falling: Bool { dropping && !landed && !joining && (progress.mend?.done ?? 1) == 1 }

    /// 札が守った日と、はじめて札を渡す日。つなぎ直す案内とは重ねない。
    private var showsPasses: Bool { line == "pass.one" || line == "pass.gift" }

    /// お金の話を出さない日には、深い修行のボタンも出さない。
    private var offersDeep: Bool {
        !stone && record.memory.mayOfferDeep(on: ElderRecord.dayKey())
    }

    private func mendTitle(_ days: Int) -> String {
        L10n.t6(ko: "지난 \(days)일과 다시 이어질 수 있단다", ja: "前の\(days)日と、つながる道があるよ", en: "Your \(days) days can still join up",
                es: "Tus \(days) días aún pueden unirse", fr: "Tes \(days) jours peuvent encore se rejoindre",
                de: "Deine \(days) Tage können sich noch verbinden", ptBR: "Seus \(days) dias ainda podem se unir")
    }
    private var mendDetail: String {
        L10n.t6(ko: "알아차림, 명상, 선행, 오계. 오늘 세 가지를 하면 이어진단다. 하지 않아도 괜찮아.", ja: "気づき、瞑想、善行、五戒。今日、三つするとつながる。しなくても、いい。",
                en: "Noticing, sitting, a good deed, the precepts. Any three today will join them. It is fine not to.",
                es: "Notar, sentarte, una buena acción, los preceptos. Tres hoy los unen. También está bien no hacerlo.",
                fr: "Remarquer, t’asseoir, une bonne action, les préceptes. Trois aujourd’hui les relient. Ne pas le faire est bien aussi.",
                de: "Bemerken, sitzen, eine gute Tat, die Vorsätze. Drei davon heute verbinden sie. Es ist auch gut, es zu lassen.",
                ptBR: "Notar, sentar, uma boa ação, os preceitos. Três hoje os unem. Também está tudo bem não fazer.")
    }

    var body: some View {
        if again {
            ElderTalk(ids: ["jar.again"], button: ui("next"), onDone: onDone)
        } else if let mend = progress.mend, mend.done == 0, !mending {
            ElderBrokenView(days: mend.days, total: progress.practiceDays, onMend: { mending = true }, onDone: onDone)
        } else {
            jar
        }
    }

    /// 長老の顔。器が変わった次の日と、つなぎ直す日は、水がめだけ。
    private var face: (name: String, width: CGFloat)? {
        if glad { return (landed ? "excited" : "happy", 172) }
        guard progress.mend == nil, line != "jar.bigger", let name = line.flatMap({ ElderScript.lines[$0]?.face }) else { return nil }
        return (name, showsPasses ? 117 : line == "jar.more" ? 55 : 86)
    }
    /// いっぱいの日は大きく、器が変わった次の日は、いちばん大きい。
    private var jarWidth: CGFloat {
        if glad || progress.mend != nil { return 101 }
        switch line {
        case "jar.full": return 180
        case "jar.bigger": return 242
        case "jar.more": return joining ? 156 : 125
        default: return 148
        }
    }

    private var jar: some View {
        let shown = lit ?? (falling ? max(0, row - 1) : row)
        return ElderPanel(title: "", text: ElderScript.text(line)) {
            if let face { ElderPicture(face: face.name, width: face.width).modifier(ElderPop(value: landed)) }
            if !showsPasses || dropping {
                ElderJarArt(fill: ElderPath.jar(days: shown).fill, vessel: ElderVessel(days: shown), falling: falling && lit == nil).frame(maxWidth: jarWidth)
            }
            ElderRowCount(row: shown, total: progress.practiceDays)
                .modifier(ElderPop(value: landed))
                .accessibilityIdentifier("elder-jar-days")
            if let mend = progress.mend {
                VStack(spacing: AstryxTokens.space.s2) {
                    ElderCard(title: mendTitle(mend.days), detail: mendDetail)
                    ElderSteps(done: mend.done, all: PracticeProgress.mendKinds, numbers: true)
                }
                .accessibilityElement(children: .combine)
                .accessibilityIdentifier("elder-jar-mend")
                practices
            } else {
                ElderSteps(done: lit ?? (falling ? week - 1 : week), all: 7, numbers: true, next: firstDrop ? 2 : nil, rests: rests)
                    .accessibilityIdentifier(falling ? "elder-jar-dropping" : "elder-jar-steps")
            }
            if showsPasses {
                ElderPassesView.card(progress.practice).accessibilityIdentifier("elder-jar-rest")
            }
            if stone, landed, !glad {
                Text(ElderStonesView.arrived).font(ElderFont.words).elderThick().multilineTextAlignment(.center)
            }
            // 棚卸しは、いつもの日だけ。案内やお祝いの日は、長老の言葉が隠れないように休む。
            if line == "jar.more" || line == "jar.yet", !joining, !stone, !weekDeeds.isEmpty { shelf }
        } footer: {
            if progress.mend != nil {
                Button(ui("mend.leave")) { if progress.mend?.done == 0 { again = true } else { onDone() } }
                    .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-close")
            } else {
                Button(stone && landed && !glad ? ElderStonesView.look : ui("next")) {
                    firstDropDay = nil
                    onDone()
                }
                .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
                if glad {
                    ElderShareButton(surface: .seven, days: row, fill: ElderPath.jar(days: row).fill)
                } else if offersDeep, let onDeep {
                    Button(ui("deep"), action: onDeep).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-jar-deep")
                }
            }
        }
        .overlay { if landed { ElderJoy() } }
        .onAppear {
            guard !landed else { return }
            if dropping, ElderPath.celebrates(record.memory, row: row, today: practisedToday) {
                glad = true
                if !reduceMotion { lit = 0 }
            } else if progress.joined, UserDefaults.standard.string(forKey: Self.joinedKey) != ElderRecord.dayKey() {
                startJoining()
            }
        }
        .task {
            if glad {
                await lightSeven()
            } else if joining || falling {
                if falling, scenePhase == .active { firstDropDay = ElderRecord.dayKey() }
                await land()
            }
            guard !Task.isCancelled else { return }
            if let line { ElderVoice.shared.say(line) }
        }
        .task(id: landed) {
            guard landed, firstDropDay != nil else { return }
            try? await Task.sleep(nanoseconds: 3_000_000_000)
            guard !Task.isCancelled, scenePhase == .active,
                  ReviewPromptPolicy.isJarMoment(firstDropDay: firstDropDay, today: ElderRecord.dayKey(),
                                                 practiceDays: record.progress.practiceDays, hardDay: record.memory.hardDay)
            else { return }
            firstDropDay = nil
            ReviewPromptCoordinator.shared.requestReviewIfAppropriate()
        }
        .onChange(of: scenePhase) { phase in
            if phase != .active { firstDropDay = nil }
        }
        .onDisappear {
            firstDropDay = nil
            ElderVoice.shared.hush()
        }
    }

    private func pause(_ seconds: Double) async { try? await Task.sleep(nanoseconds: UInt64(seconds * 1_000_000_000)) }

    /// しずくが落ち、数がふえて鐘が鳴ってから、長老が話す。
    private func land() async {
        await pause(0.7)
        guard !Task.isCancelled else { return }
        withAnimation {
            lit = nil
            landed = true
        }
        ElderVoice.shared.drop()
        await pause(0.9)
        guard !Task.isCancelled else { return }
        ElderVoice.shared.bell()
        await pause(0.9)
    }

    /// 七日目。一から七まで、水の音とふるえと一緒に、ひとつずつ灯す。
    private func lightSeven() async {
        if scenePhase == .active { firstDropDay = ElderRecord.dayKey() }
        await pause(0.5)
        for step in 1...7 where lit != nil {
            guard !Task.isCancelled else { return }
            lit = step
            ElderVoice.shared.drop()
            UIImpactFeedbackGenerator(style: .light).impactOccurred()
            await pause(0.33)
        }
        guard !Task.isCancelled else { return }
        withAnimation {
            lit = nil
            landed = true
        }
        record.remember { $0.sevenSeen = true }
        ElderVoice.shared.bell()
        await pause(0.9)
    }

    /// 今日の一から、前の日数とつながった数まで、いっきにふえる。その日に一度だけ。
    private func startJoining() {
        UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.joinedKey)
        joining = true
        if !reduceMotion { lit = 1 }
    }

    /// つなぎ直すための四つの修行。今日もうしたものは、水の色になる。
    private var practices: some View {
        let day = record.day
        let done = ["aware": (day.aware ?? 0) > 0, "sit": (day.minutes ?? 0) > 0, "deed": (day.deeds ?? 0) > 0, "precepts": !day.precepts.isEmpty]
        let column = GridItem(.flexible(), spacing: AstryxTokens.space.s2)
        return LazyVGrid(columns: [column, column], spacing: AstryxTokens.space.s3) {
            ForEach(["aware", "sit", "deed", "precepts"], id: \.self) { kind in
                let over = done[kind] == true
                Button((over ? "✓ " : "") + ui("do." + kind)) { practise(kind) }
                    .buttonStyle(ElderButtonStyle(done: over))
                    .disabled(over)
                    .accessibilityIdentifier("elder-mend-" + kind)
            }
        }
    }

    private func practise(_ kind: String) {
        guard kind == "aware" else { return onPractise(kind) }
        ElderVoice.shared.hush()
        record.notice()
        V13Analytics.practiced(.aware, by: "self")
        ElderVoice.shared.drop()
        guard progress.joined else { return }
        startJoining()
        Task {
            await land()
            if joining, let line { ElderVoice.shared.say(line) }
        }
    }

    private var weekDeeds: [String] {
        ElderPath.week(ending: ElderRecord.dayKey()).flatMap { record.memory.deeds[$0] ?? [] }
    }

    /// 善いことの棚卸し。今週、どの種類をいくつ行ったか。
    private var shelf: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
            Text(ui("week")).font(ElderFont.small).foregroundStyle(ElderInk.soft)
            ForEach(ElderPath.deedKinds, id: \.self) { kind in
                let count = weekDeeds.filter { $0 == kind }.count
                HStack(spacing: AstryxTokens.space.s3) {
                    Text(ui("g." + kind)).frame(maxWidth: .infinity, alignment: .leading)
                    ElderSteps(done: min(count, 7), all: 7).frame(maxWidth: .infinity)
                    Text("\(count)").monospacedDigit()
                }
                .font(ElderFont.label)
                .foregroundStyle(ElderInk.words)
                .accessibilityElement(children: .combine)
            }
        }
    }
}

/// いま、つらい。二本の矢 → 息をひとつ → 話、の順に、長老がいっしょに歩く。売り物は出さない。
/// 命の危険・自傷の衝動があるときの緊急相談窓口（CrisisSupportCard）は、安全網としてどの画面にも残す。外すかは成田さんが決める。
struct ElderHardView: View {
    private enum Step { case grounding, teaching, crisis }

    @ObservedObject var record: ElderRecord
    let onMenu: () -> Void
    let onDone: () -> Void
    @State private var step = Step.grounding
    /// 0〜2は言葉、3は息、4は話へのさそい。
    @State private var turn = 0

    private var crisisTitle: String {
        L10n.t6(ko: "지금 위험하거나 스스로를 해치고 싶을 때", ja: "命の危険や自傷の衝動があるとき", en: "In immediate danger or self-harm?",
                es: "¿Peligro inmediato o autolesión?", fr: "Danger immédiat ou envie de vous faire du mal ?",
                de: "Akute Gefahr oder Selbstverletzung?", ptBR: "Perigo imediato ou autoagressão?")
    }

    private var crisisButton: some View {
        Button(crisisTitle) { step = .crisis }
            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-hard-crisis")
    }

    private var words: String { [ui("hard.come"), ui("hard.arrows"), ui("hard.breath"), "", ui("hard.listen")][turn] }
    /// 同じ言葉を、声でも言う。息の番は、息の画面が言う。
    private var spoken: String { ["ui.hard.come", "ui.hard.arrows", "ui.hard.breath", "ui.last.inout", "ui.hard.listen"][turn] }

    /// 寝る前の長い話。その言葉の声がない国では、二本の矢の短い説法。
    private var night: ElderLongTalk? { ElderLongTalk.all.first { $0.id == "night" } }

    var body: some View {
        Group {
            switch step {
            case .grounding:
                if turn == 3 {
                    ElderOneBreathView(onDone: { turn = 4 }) { crisisButton }
                } else {
                    ElderStage(face: turn == 1 ? "blink" : "happy", text: words, speaker: false) {
                        ElderStartBar(onMenu: onMenu)
                    } footer: {
                        VStack(spacing: AstryxTokens.space.s3) {
                            if turn == 4 {
                                Button(ui("listen")) { step = .teaching }
                                    .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-hard-teaching")
                            } else {
                                Button(ui("next")) { turn += 1 }
                                    .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-hard-next")
                            }
                            crisisButton
                        }
                    }
                    .task(id: turn) { ElderVoice.shared.say(spoken) }
                }
            case .teaching:
                VStack(spacing: AstryxTokens.space.s0) {
                    if let night {
                        ElderLongTalkView(talk: night, onEnd: onDone, onFinish: onDone)
                    } else {
                        ElderTalk(ids: ElderScript.ids("sermon.arrows"), button: ui("next"), onDone: onDone, carries: true)
                    }
                    crisisButton.padding(.horizontal, AstryxTokens.space.s5)
                }
                .background(ElderInk.leaf)
            case .crisis:
                ElderPanel(title: ui("thanks"), text: ElderScript.text("hard.help"), face: "sad") {
                    CrisisSupportCard()
                } footer: {
                    Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
                }
                .task { ElderVoice.shared.say("hard.help") }
            }
        }
        .onAppear {
            record.remember { $0.hardDay = ElderRecord.dayKey() }
        }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

/// 長老が覚えたこと。何を覚え、それで何を変えるかを見せる。一つずつ消せる。
struct ElderLearnedView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var erasing = false

    private struct Row: Identifiable {
        let id: String
        /// 覚えたことと、それで変えること。
        let fact, change: String
        /// まだ起きていないことの札には、消すボタンがない。
        var forget: ((inout ElderMemory) -> Void)?
    }

    private var rows: [Row] {
        let memory = record.memory
        var rows: [Row] = []
        // 今日の話を、なぜ選んだか。まだ聞いていない日だけ（聞いたあとは、次の話の理由に変わってしまうため）。
        if memory.sermonDay != ElderRecord.dayKey(), ElderPath.planned(memory, on: ElderRecord.dayKey(), lang: L10n.lang) == nil {
            let name = ElderPath.sermon(memory), why = ElderPath.why(name, memory)
            let named = why == "hard" ? memory.hardPrecept.map { ui("h." + $0) } : why == "worry" ? memory.worry.map { ui("w." + $0) } : memory.place.map { ui("p." + $0) }
            // 全部聞き終えた次の日は「まだ聞いていない話」とは言えないので、出さない。
            if why != nil || !Set(memory.roundSoFar).isSuperset(of: ElderPath.sermons) {
                rows.append(Row(id: "why", fact: ui("why.today"),
                                change: ui("why." + (why ?? "next")).replacingOccurrences(of: "{x}", with: named ?? "")))
            }
        }
        if let worry = memory.worry {
            let w = ui("w." + worry)
            rows.append(Row(id: "worry", fact: L10n.t6(ko: "첫날에 누른 것: ‘\(w)’", ja: "最初の日に「\(w)」を押した", en: "On day one you tapped “\(w)”", es: "El primer día tocaste «\(w)»",
                                                       fr: "Le premier jour, tu as touché « \(w) »", de: "Am ersten Tag hast du „\(w)“ angetippt", ptBR: "No primeiro dia, você tocou em “\(w)”"),
                            change: ui("m." + worry)) { $0.worry = nil })
        }
        if let place = memory.place {
            let p = ui("p." + place)
            rows.append(Row(id: "place", fact: L10n.t6(ko: "가장 오래 있는 곳: ‘\(p)’", ja: "いちばん長くいるのは「\(p)」", en: "Most of your day: “\(p)”", es: "Donde pasas más tiempo: «\(p)»",
                                                       fr: "Là où tu passes le plus de temps : « \(p) »", de: "Wo du am längsten bist: „\(p)“", ptBR: "Onde você passa mais tempo: “\(p)”"),
                            change: ui("m.place")) { $0.place = nil })
        }
        if let level = memory.level {
            let l = ui("l." + level)
            rows.append(Row(id: "level", fact: L10n.t6(ko: "명상은 ‘\(l)’", ja: "瞑想は「\(l)」", en: "Meditation: “\(l)”", es: "Meditación: «\(l)»", fr: "Méditation : « \(l) »", de: "Meditation: „\(l)“", ptBR: "Meditação: “\(l)”"),
                            change: ui("m.level." + level)) { $0.level = nil })
        }
        if !memory.noticed.isEmpty {
            let t = Set(memory.noticed.suffix(8)).sorted().map(ElderPath.clock).joined(separator: L10n.lang == "ja" ? "、" : ", ")
            rows.append(Row(id: "bell", fact: L10n.t6(ko: "\(t) 종에 알아차렸어요", ja: "\(t) の鐘で、気づいた", en: "Noticed at \(t)", es: "Te diste cuenta: \(t)", fr: "Remarqué à \(t)", de: "Bemerkt um \(t)", ptBR: "Percebeu às \(t)"),
                            change: ui("m.answered")) {
                $0.noticed = []
                $0.bells = [:]
                $0.resting = nil
            })
        } else if !memory.bells.isEmpty {
            rows.append(Row(id: "nobell", fact: ui("k.nobell"), change: ui("m.unanswered")))
        }
        if let m = memory.recent?.last(where: { $0.minutes > 0 })?.minutes {
            rows.append(Row(id: "sat", fact: L10n.t6(ko: "지난번에는 \(m)분 앉았어요", ja: "この前は、\(m)分座った", en: "Last time you sat \(m) min", es: "La última vez te sentaste \(m) min",
                                                     fr: "Dernière assise : \(m) min", de: "Letztes Mal hast du \(m) Min. gesessen", ptBR: "Da última vez, você sentou \(m) min"),
                            change: ui("m.none")))
        } else if memory.sitDays == 0 {
            rows.append(Row(id: "nosit", fact: ui("k.nosit"), change: ui("m.nosit")))
        }
        if let practised = memory.practised {
            rows.append(Row(id: "seat", fact: ui("k.seat") + "  " + ElderPath.clock(practised.minute), change: ui("m.bell")) { $0.practised = nil })
        }
        let reviewed = record.days.filter { ElderPath.keptIfComplete($0.value.precepts) != nil }.max { $0.key < $1.key }
        if let hard = memory.hardPrecept {
            let h = ui("h." + hard)
            rows.append(Row(id: "hard", fact: ui("k.somehard"), change: L10n.t6(ko: "내일의 계: \(h)", ja: "明日の戒：\(h)", en: "Tomorrow: \(h)", es: "Mañana: \(h)", fr: "Demain : \(h)", de: "Morgen: \(h)", ptBR: "Amanhã: \(h)")) { $0.hardPrecept = nil })
        } else if reviewed == nil {
            rows.append(Row(id: "noreview", fact: ui("k.noreview"), change: ui("m.noreview")))
        } else if reviewed?.value.precepts.values.contains(false) == false {
            rows.append(Row(id: "kept", fact: ui("k.kept"), change: ui("m.kept")))
        }
        return rows
    }

    var body: some View {
        let rows = rows, erased = erasing && !rows.contains { $0.forget != nil }
        ElderPanel(title: ui("learned"), text: erased ? ui("erased") : ElderScript.text("learn.end"), face: "happy", counts: true) {
            ForEach(Array(rows.enumerated()), id: \.element.id) { index, row in
                HStack(spacing: AstryxTokens.space.s2) {
                    ElderCard(title: row.fact, detail: "→ " + row.change)
                    if let forget = row.forget {
                        Button(ui("forget")) { erasing = true; record.remember(forget) }
                            .font(ElderFont.small)
                            .foregroundStyle(ElderInk.soft)
                            .frame(minWidth: AstryxTokens.size.touch, minHeight: AstryxTokens.size.touch)
                            .contentShape(Rectangle())
                            .accessibilityLabel("\(ui("forget")) \(row.fact)")
                            .accessibilityIdentifier("elder-forget-\(row.id)")
                    }
                }
                .elderLand(index, every: 0.9)
            }
        } footer: {
            Button(ui("goback"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
        }
        .task { ElderVoice.shared.say("learn.end") }
        .onDisappear { ElderVoice.shared.hush() }
    }
}
