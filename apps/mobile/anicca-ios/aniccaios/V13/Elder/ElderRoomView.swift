import SwiftUI
import UIKit

/// ホーム。長老が、いまの時刻と今日の記録を見て、することを一つだけ渡す。
struct ElderRoomView: View {
    /// ほかのタブを開く。番号は MainTabsView のタブ。
    let open: (Int) -> Void

    private enum Act: Equatable {
        case first, back, hundred, place, ten
        case sermon(String), sit(ElderPath.Sit), deed, mirror, jar(dropping: Bool), hard, learned
    }

    @StateObject private var record = ElderRecord()
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage(ElderVoice.enabledKey) private var voice = true
    @State private var act: Act?
    @State private var opened: String?
    @State private var noticed = false
    @State private var showMenu = false
    @State private var showPlans = false
    @State private var plansAfterMenu = false
    /// 値段を先に見せる（メニューから）か、道の話から始める（十日目・座ったあと）か。
    @State private var plansFirst = true
    @State private var hour = Calendar.current.component(.hour, from: Date())

    var body: some View {
        ZStack {
            if let act { stage(act).transition(.opacity) } else { home.transition(.opacity) }
        }
        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: act)
        .onAppear(perform: arrive)
        .onChange(of: scenePhase) { phase in
            if phase == .active { arrive() } else if phase == .background { ElderVoice.shared.hush() }
        }
        .onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in readOpenedWord() }
        .onDisappear { ElderVoice.shared.hush() }
        .sheet(isPresented: $showMenu, onDismiss: {
            // メニューが閉じきってから開く。重ねると、値段の画面が出ないことがある。
            guard plansAfterMenu else { return }
            plansAfterMenu = false
            plansFirst = true
            showPlans = true
        }) {
            V13MenuSheet(onOpenPro: { plansAfterMenu = true }, onOpenTab: open, onLearned: { act = .learned })
        }
        .fullScreenCover(isPresented: $showPlans) {
            PaywallFlowContainer(onPurchaseSuccess: { _ in showPlans = false }, onDismiss: { showPlans = false },
                                 flowID: "v13-elder", plansFirst: plansFirst)
        }
    }

    // MARK: ホーム

    private var offer: ElderPath.Offer { ElderPath.offer(hour: hour, today: record.today) }

    private var plan: ElderPath.Sit {
        ElderPath.sit(days: record.memory.sitDays, level: record.memory.level, worry: record.memory.worry,
                      hour: hour, deep: ChatView.isEntitled())
    }

    private var homeLine: String {
        if noticed { return "home.aware.done" }
        switch offer {
        case .sermon: return "home.morning"
        case .mirror: return "home.evening"
        default: return "home." + offer.rawValue
        }
    }

    private var home: some View {
        ElderStage(scene: ElderScene(hour: hour), face: opened == nil ? ElderScript.lines[homeLine]?.face ?? "happy" : "happy",
                   text: opened ?? ElderScript.text(homeLine)) {
            VStack(spacing: AstryxTokens.space.s3) {
                topBar
                tracker
            }
            .padding(.horizontal, AstryxTokens.space.s3)
            .padding(.top, AstryxTokens.space.s2)
        } footer: {
            VStack(spacing: AstryxTokens.space.s4) {
                mainButton
                HStack(spacing: AstryxTokens.space.s2) {
                    Button { act = .jar(dropping: false) } label: { Label(ui("jar"), systemImage: "drop.fill") }
                        .accessibilityIdentifier("elder-jar")
                    Button(ui("hardnow")) { act = .hard }
                        .accessibilityIdentifier("elder-hard")
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
            }
        }
        .task(id: homeLine + (opened ?? "")) {
            // 開いた瞬間に声が出て驚かせないよう、一呼吸おく。
            try? await Task.sleep(nanoseconds: 600_000_000)
            if !Task.isCancelled, act == nil, opened == nil { ElderVoice.shared.say(homeLine) }
        }
    }

    private var topBar: some View {
        HStack(spacing: AstryxTokens.space.s2) {
            round("line.3.horizontal", ui("menu"), "elder-menu") { showMenu = true }
            Spacer()
            round("bubble.left", ui("talk"), "elder-talk") { open(3) }
            round(voice ? "speaker.wave.2" : "speaker.slash", ui(voice ? "voiceoff" : "voiceon"), "elder-voice") {
                voice.toggle()
                if !voice { ElderVoice.shared.hush() }
            }
        }
    }

    private func round(_ icon: String, _ label: String, _ id: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: icon)
                .font(AstryxTokens.font.label)
                .foregroundStyle(ElderInk.words)
                .frame(width: AstryxTokens.size.touch, height: AstryxTokens.size.touch)
                .background(ElderInk.shade, in: Circle())
                .contentShape(Circle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
        .accessibilityIdentifier(id)
    }

    /// 今日の四つ。押せば、その修行に入れる。
    private var tracker: some View {
        let day = record.day
        let kept = day.precepts.values.filter { $0 }.count
        return HStack(spacing: AstryxTokens.space.s1_5) {
            tile("aware", L10n.t6(ja: "気づき", en: "Noticed", es: "Notado", fr: "Remarqué", de: "Bemerkt", ptBR: "Notou"),
                 (day.aware ?? 0) > 0 ? "\(day.aware ?? 0)" : nil) { notice() }
            tile("sit", L10n.t6(ja: "瞑想", en: "Sit", es: "Sentada", fr: "Assise", de: "Sitzen", ptBR: "Sentar"),
                 (day.minutes ?? 0) > 0 ? "\(day.minutes ?? 0)\(L10n.lang == "ja" ? "" : " ")\(ui("minutes"))" : nil) { act = .sit(plan) }
            tile("deed", L10n.t6(ja: "善行", en: "Good", es: "Bien", fr: "Bien", de: "Gutes", ptBR: "Bem"),
                 (day.deeds ?? 0) > 0 ? "\(day.deeds ?? 0)" : nil) { act = .deed }
            tile("precepts", L10n.t6(ja: "五戒", en: "Precepts", es: "Preceptos", fr: "Préceptes", de: "Vorsätze", ptBR: "Preceitos"),
                 day.precepts.isEmpty ? nil : "\(kept)/5") { act = .mirror }
        }
    }

    private func tile(_ id: String, _ title: String, _ value: String?, action: @escaping () -> Void) -> some View {
        let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
        return Button(action: action) {
            VStack(spacing: AstryxTokens.space.s0_5) {
                Text(title).font(AstryxTokens.font.supporting).lineLimit(1).minimumScaleFactor(0.6)
                Text(value ?? "–").font(AstryxTokens.font.heading4.monospacedDigit()).lineLimit(1).minimumScaleFactor(0.6)
            }
            .foregroundStyle(value == nil ? ElderInk.words : ElderInk.onLamp)
            .frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch)
            .padding(.vertical, AstryxTokens.space.s1)
            .background(shape.fill(value == nil ? ElderInk.shade : ElderInk.lamp))
            .contentShape(shape)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .ignore)
        .accessibilityAddTraits(.isButton)
        .accessibilityLabel("\(title) \(value ?? "0")")
        .accessibilityIdentifier("elder-tile-\(id)")
    }

    @ViewBuilder private var mainButton: some View {
        if opened != nil {
            main(ui("aware")) { notice() }
        } else if noticed {
            main(ui("next")) { noticed = false }
        } else {
            switch offer {
            case .sermon: main(ui("listen")) { act = .sermon(ElderPath.sermon(heard: record.memory.sermonsHeard, worry: record.memory.worry)) }
            case .sit, .night: main("\(ui("sit"))  \(plan.minutes) \(ui("minutes"))") { act = .sit(plan) }
            case .aware: main(ui("aware")) { notice() }
            case .deed: main(ui("show")) { act = .deed }
            case .mirror: main(ui("look")) { act = .mirror }
            case .walk: main(ui("walkbtn")) { act = .sit(walk) }
            case .jar: main(ui("show")) { act = .jar(dropping: false) }
            case .done: main(ui("walkbtn"), quiet: true) { act = .sit(walk) }
            }
        }
    }

    private func main(_ title: String, quiet: Bool = false, action: @escaping () -> Void) -> some View {
        Button(title, action: action).buttonStyle(ElderButtonStyle(quiet: quiet)).accessibilityIdentifier("elder-main")
    }

    /// 歩く時間は5分から。座る長さが伸びれば、いっしょに伸びる。
    private var walk: ElderPath.Sit {
        let sit = ElderPath.sit(days: record.memory.sitDays, level: record.memory.level, worry: nil, hour: 12, deep: ChatView.isEntitled())
        return ElderPath.Sit(kind: "walk", minutes: max(5, sit.minutes), full: max(5, sit.full))
    }

    private func notice() {
        record.notice()
        V13Analytics.practiced(.aware)
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        ElderVoice.shared.drop()
        opened = nil
        noticed = true
    }

    // MARK: 場面

    @ViewBuilder private func stage(_ act: Act) -> some View {
        switch act {
        case .first:
            ElderFirstMinuteView(record: record) { finish() }
        case .back:
            ElderTalk(ids: ElderScript.ids("return"), button: ui("next")) { finish() }
        case .hundred:
            ElderTalk(ids: ElderScript.ids("hundred"), button: ui("next")) {
                record.remember { $0.greetedHundred = true }
                finish()
            }
        case .place:
            PlaceView(record: record) { finish() }
        case .ten:
            TenView(record: record) { wantsDeep in
                record.remember { $0.offeredTen = true }
                finish()
                if wantsDeep { deepen() }
            }
        case .sermon(let name):
            SermonView(record: record, name: name) { self.act = .jar(dropping: false) } onSit: { self.act = .sit(plan) }
        case .sit(let plan):
            ElderSitView(plan: plan, record: record, onDeep: {
                finish()
                deepen()
            }, onDone: afterPractice)
        case .deed:
            ElderDeedView(record: record) { $0 ? afterPractice() : finish() }
        case .mirror:
            ElderMirrorView(record: record, onDone: afterPractice)
        case .jar(let dropping):
            ElderJarView(record: record, dropping: dropping, onDone: finish)
        case .hard:
            ElderHardView(record: record, onDone: finish)
        case .learned:
            ElderLearnedView(record: record, onDone: finish)
        }
    }

    private func finish() {
        ElderVoice.shared.hush()
        noticed = false
        opened = nil
        act = nil
        hour = Calendar.current.component(.hour, from: Date())
    }

    /// 修行のあとは水がめ。落ちるしずくは、その日の最初の一滴だけ。
    private func afterPractice() {
        let key = "v13.elder.dropped"
        let today = ElderRecord.dayKey()
        let practised = record.progress.streaks.values.contains { $0.doneToday }
        let first = practised && UserDefaults.standard.string(forKey: key) != today
        if first { UserDefaults.standard.set(today, forKey: key) }
        act = .jar(dropping: first)
    }

    private func deepen() {
        plansFirst = false
        showPlans = true
    }

    private func readOpenedWord() {
        guard let word = ReminderPlanner.openedWord else { return }
        // 座っている人を、鐘の文で中断しない。
        if case .sit = act { return }
        act = nil
        noticed = false
        opened = word
    }

    private func arrive() {
        hour = Calendar.current.component(.hour, from: Date())
        record.reload()
        ReminderPlanner.scheduleNextDays()
        readOpenedWord()
        let missed = record.arrive()
        guard act == nil, opened == nil else { return }
        let memory = record.memory
        let day = record.dayNumber
        if memory.worry == nil, memory.level == nil, day <= 1 {
            act = .first
        } else if missed >= 3 {
            act = .back
        } else if day >= 100, !memory.greetedHundred {
            act = .hundred
        } else if day >= 2, memory.place == nil, memory.level != nil {
            act = .place
        } else if day >= 10, !memory.offeredTen, memory.hardDay != ElderRecord.dayKey(), !ChatView.isEntitled() {
            act = .ten
        }
    }
}

/// 朝の説法。話のあと、今日の戒を一つ渡す。
private struct SermonView: View {
    @ObservedObject var record: ElderRecord
    let name: String
    let onDone: () -> Void
    let onSit: () -> Void
    @State private var finished = false

    private var lines: [String] { ElderScript.ids("sermon." + name) }

    var body: some View {
        if finished {
            let precept = ElderPath.precept(heard: record.memory.sermonsHeard, hard: record.memory.hardPrecept)
            ElderPanel(title: ui("d.today")) {
                ElderCard(title: ElderScript.lines[lines.last ?? ""]?.ref ?? "", detail: ElderScript.text(lines.last ?? ""))
                ElderCard(title: L10n.t6(ja: "今日の戒", en: "Today’s precept", es: "El precepto de hoy", fr: "Le précepte du jour", de: "Der Vorsatz für heute", ptBR: "O preceito de hoje"),
                          detail: ui("s." + precept), lit: true)
            } footer: {
                Button(ui("later"), action: onDone).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-later")
                Button(ui("sit"), action: onSit).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
            }
        } else {
            ElderTalk(ids: lines, glasses: name == "glass" ? glasses : [], button: ui("next")) {
                let key = ElderRecord.dayKey()
                if record.memory.sermonDay != key {
                    record.remember {
                        $0.sermonDay = key
                        $0.sermonsHeard += 1
                    }
                    V13Analytics.practiced(.sermon)
                }
                finished = true
            }
        }
    }

    /// コップの話だけ、話に合わせて器がひび割れ、割れる。「使いなさい」で、また手に戻る。
    private var glasses: [Int] {
        [1, 1, 2, 3, 3, 3, 1, 1, 1]
    }
}

private struct PlaceView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var picked: String?

    var body: some View {
        if let picked {
            ElderTalk(ids: ["place." + picked], button: ui("next"), onDone: onDone)
        } else {
            ElderAsk(id: "ask.place", choices: ["work", "school", "family", "alone"].map { ($0, ui("p." + $0)) }) { key in
                record.remember { $0.place = key }
                picked = key
            }
        }
    }
}

/// 十日目に一度だけ。本人の記録を見せてから、深い修行を案内する。
private struct TenView: View {
    @ObservedObject var record: ElderRecord
    let onDone: (_ wantsDeep: Bool) -> Void

    var body: some View {
        ElderPanel(title: ui("d.ten"), text: ElderScript.text("offer.ten")) {
            ElderCard(title: ui("d.tendays"), detail: "\(record.progress.practiceDays)")
            ElderCard(title: ui("d.tenmin"), detail: "\(record.progress.totalMinutes ?? 0)")
            ElderCard(title: ui("d.tenaware"), detail: "\(record.days.values.reduce(0) { $0 + ($1.aware ?? 0) })")
        } footer: {
            Button(ui("notnow")) { onDone(false) }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-ten-later")
            Button(ui("d.try")) { onDone(true) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-ten-try")
        }
        .task { ElderVoice.shared.say("offer.ten") }
    }
}
