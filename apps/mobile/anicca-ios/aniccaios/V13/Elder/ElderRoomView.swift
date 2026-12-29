import SwiftUI
import UserNotifications
import UIKit

/// ホーム。長老が、いまの時刻と今日の記録を見て、することを一つだけ渡す。
struct ElderRoomView: View {
    private enum Act: Equatable {
        case first, back, hundred, vessels, place, ten, stay, joined, path, month, times
        case renew(trial: Bool)
        case relief(ElderReliefView.Visit)
        case sermon(String), told(ElderPlan), sit(ElderPath.Sit), deed, mirror, jar(dropping: Bool), hard, learned
        case taste, tasteSit(ElderPath.Sit), tasteAfter
        case stones(Int?), passes, week, bedtime
        /// 夜の終わりの息。一日の気づきのまとめ。聞いた話のならび。
        case lastBreath, day, heard
        /// 決まった長さか、やめるまでかを選ぶ。
        case length(ElderPath.Sit)
    }

    @StateObject private var record = ElderRecord()
    @EnvironmentObject private var onboarding: OnboardingState
    @Environment(\.scenePhase) private var scenePhase
    @State private var act: Act?
    @State private var lastScene: String?
    @State private var opened: String?
    @State private var noticed = false
    /// 開いた通知の番号。同じ言葉から始めて、そのまま次へ導く。
    @State private var openedKey: String?
    /// 夜の話の、いま何番目か。
    @State private var nightStep = 0
    @State private var replied: String?
    /// 「このまま、ずっと」で同じ瞑想を続ける時、新しい一座として始めるための番号。
    @State private var sitting = 0
    @ObservedObject private var account = AppState.shared
    @StateObject private var signal = ElderSignal()
    @State private var choosingLength = false
    @State private var exposure: ElderPlan.Exposure?
    @State private var lengthExposure: ElderPlan.Exposure?
    @State private var showMenu = false
    /// メニューから開いた時は、閉じたらメニューへもどる。
    @State private var learnedFromMenu = false
    @State private var showBell = false
    @State private var bellAfterMenu = false
    @State private var showPlans = false
    @State private var plansAfterMenu = false
    @State private var plansFlowID = "v13-elder"
    @State private var awaitingBuild = false
    @State private var hour = Calendar.current.component(.hour, from: Date())

    var body: some View {
        ZStack {
            if let act { stage(act).transition(.opacity) } else { home.transition(.opacity) }
        }
        .environmentObject(record)
        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: act)
        .onAppear {
            arrive(scenePhase)
            countScene()
        }
        .onChange(of: act) { _ in countScene() }
        .onChange(of: onboarding.sevenDropsRequested) { requested in
            if requested { openSevenDrops() }
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active { arrive(phase) } else if phase == .background, !speaksOn { ElderVoice.shared.hush() }
        }
        .onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in readOpenedWord() }
        .onReceive(NotificationCenter.default.publisher(for: AnalyticsManager.elderBuildResolved)) { _ in
            if awaitingBuild { askIfDue(scenePhase) }
        }
        .onDisappear { ElderVoice.shared.hush() }
        .fullScreenCover(isPresented: $showMenu, onDismiss: {
            record.reload()   // メニューで選んだ日数を、水がめにも出す
            // メニューが閉じきってから開く。重ねると、次の画面が出ないことがある。
            if bellAfterMenu {
                bellAfterMenu = false
                showBell = true
            }
            guard plansAfterMenu else { return }
            plansAfterMenu = false
            plansFlowID = "v13-elder"
            showPlans = true
        }) {
            V13MenuSheet(onOpenPro: { plansAfterMenu = true }, onLearned: { learnedFromMenu = true; act = .learned }, onWork: { kind in
                guard kind != "bell" else { bellAfterMenu = true; return }
                guard kind != "breath" else { act = .sit(.init(kind: kind, minutes: 1, full: 1, chosen: true)); return }
                guard kind != "walk" else { act = .length(walk); return }
                guard kind != "stones" else { act = .stones(nil); return }
                guard kind != "passes" else { act = .passes; return }
                guard kind != "week" else { act = .week; return }
                guard kind != "bedtime" else { act = .bedtime; return }
                guard kind != "heard" else { act = .heard; return }
                guard kind != "kind" else { act = .length(kindness); return }
                let minutes = kind == "beat" || kind == "gong" ? 5 : kind == "stroll" ? 2 : 0
                act = .sit(.init(kind: kind, minutes: minutes, full: minutes, chosen: true))
            })
        }
        .sheet(isPresented: $showBell) {
            OneTapBellView(record: record)
        }
        .fullScreenCover(isPresented: $showPlans) {
            // 選ぶ、比べる、知らせる日、値段。どこから開いても同じ順（2026-12-25 成田さん）
            PaywallFlowContainer(onPurchaseSuccess: { _ in leavePlans(.joined) }, onDismiss: { leavePlans(.stay) },
                                 flowID: plansFlowID, plansFirst: false)
                .onAppear(perform: markMoneyDay)
        }
    }

    // MARK: ホーム

    private var offer: ElderPath.Offer { ElderPath.offer(hour: hour, today: record.today) }

    private var deep: Bool {
        ElderPath.hasDeepAccess(entitled: ChatView.isEntitled(), until: account.subscriptionInfo.currentPeriodEnd)
    }

    private func plan(chosenMinutes: Int? = nil) -> ElderPath.Sit {
        let usual = ElderPath.sit(days: record.memory.sitDays, level: record.memory.level, worry: record.memory.worry,
                                  hour: hour, deep: deep, chosenMinutes: chosenMinutes)
        guard chosenMinutes == nil else { return usual }
        let today = ElderRecord.dayKey()
        let fitted = ElderPath.sit(usual, menu: ElderPath.menuSermon(record.memory, on: today), days: record.memory.sitDays, level: record.memory.level, hour: hour)
        let planned = ElderPath.sit(fitted, planned: ElderPath.planned(record.memory, on: ElderRecord.dayKey(), lang: L10n.lang)?.sit, hour: hour, deep: deep)
        if let habit, record.memory.hardDay != today { return habit }
        return ElderPath.variety(planned, days: record.memory.sitDays, weekday: Calendar.current.component(.weekday, from: Date()), hour: hour,
                                 sound: ElderVoice.isEnabled && !UIAccessibility.isVoiceOverRunning, hard: record.memory.hardDay == ElderRecord.dayKey(),
                                 recent: record.memory.recent ?? [])
    }

    /// 二度つづけて長く座った朝の長さと、夜の慈しみは、覚えて次から渡す。
    private var habit: ElderPath.Sit? {
        let memory = record.memory
        return ElderPath.habit(recent: memory.recent ?? [], usual: ElderPath.sit(days: memory.sitDays, level: memory.level, worry: memory.worry, hour: hour, deep: deep),
                               hour: hour, deep: deep)
    }

    /// これから七日の修行。毎日座った時の並び。
    private var weekAhead: [ElderPath.Sit] {
        let memory = record.memory
        return (0..<7).map { ahead in
            let days = memory.sitDays + ahead
            return ElderPath.variety(ElderPath.sit(days: days, level: memory.level, worry: memory.worry, hour: 9, deep: deep), days: days,
                                     weekday: Calendar.current.component(.weekday, from: Calendar.current.date(byAdding: .day, value: ahead, to: Date()) ?? Date()), hour: 9,
                                     sound: ElderVoice.isEnabled && !UIAccessibility.isVoiceOverRunning, hard: false, recent: memory.recent ?? [])
        }
    }

    /// 今日の説法。AIの長老が考えた話があれば、それ。
    private var sermon: Act {
        ElderPath.plannedSermon(record.memory, on: ElderRecord.dayKey(), lang: L10n.lang).map { .told($0) } ?? .sermon(ElderPath.sermon(record.memory))
    }

    private var lastSermon: Act {
        let memory = record.memory
        return memory.lastPlan.map { .told($0) }
            ?? .sermon(memory.lastSermon ?? ElderPath.sermon(heard: max(0, memory.sermonsHeard - 1), worry: memory.worry))
    }

    private var homeLine: String {
        if noticed { return replied ?? ((record.day.aware ?? 0) > 1 ? "bell.count" : "home.aware.done") }
        if bites { return "ui.today.bite" }
        if habit?.kind == "kind", offer == .sit || offer == .night { return "ui.kindline" }
        if nightTalk.count > 1 { return nightTalk[min(nightStep, nightTalk.count - 1)] }
        switch offer {
        case .sermon: return "home.morning"
        case .mirror: return "home.evening"
        case .sit where ElderScript.lines["ui.today." + plan().kind] != nil: return "ui.today." + plan().kind
        case .night: return ElderPath.nightLine(record.memory.worry)
        case .walk: return "ui.today.stroll"
        // 今日の分が終わるのは、朝か昼。夜ではないので「閉じて休みなさい」とは言わず、下の「歩く」に合わせる。
        case .done: return "home.walk"
        default: return "home." + offer.rawValue
        }
    }

    /// 夜九時をすぎたら、重いものに合わせて、順に話す。
    private var nightTalk: [String] {
        guard hour >= 21 || hour < 4, [.sit, .jar, .done, .night].contains(offer) else { return [] }
        return ElderPath.nightLines(record.memory.worry)
    }

    private static let biteKey = "v13.elder.bite"
    /// 火曜の昼は、ひと口目に気づくだけ。
    private var bites: Bool {
        (11..<15).contains(hour) && ElderPath.bites(weekday: Calendar.current.component(.weekday, from: Date()))
            && UserDefaults.standard.string(forKey: Self.biteKey) != ElderRecord.dayKey() && record.memory.hardDay != ElderRecord.dayKey()
    }

    /// 通知の文が台本にあれば、その声と顔で迎える。
    private var openedID: String? {
        opened.flatMap { word in ElderScript.lines.keys.sorted().first { (!$0.hasPrefix("ui.") || $0.hasPrefix("ui.push.")) && ElderScript.text($0) == word } }
    }

    private var home: some View {
        ElderStage(scene: ElderScene(hour: hour), face: homeFace,
                   text: seated ? ui("seat.come") : opened ?? ElderScript.text(homeLine), speaker: false, joy: noticed ? ElderJoy(tile: 0) : nil, hopsIn: true, hopKey: opened) {
            VStack(spacing: AstryxTokens.space.s3) {
                topBar
                if signal.offline {
                    Text(ElderSignal.words).font(ElderFont.small).multilineTextAlignment(.center).accessibilityIdentifier("elder-offline")
                }
                tracker
            }
            .padding(.horizontal, AstryxTokens.space.s3)
            .padding(.top, AstryxTokens.space.s2)
        } footer: {
            VStack(spacing: AstryxTokens.space.s4) {
                mainButton
                // 上は、長老が決めた長さ。長くいたい人は、やめるまで。音のワークは、次の画面で同じように選ぶ。
                if opened == nil, !noticed, offer == .sit || offer == .night, !plan().isWork {
                    Button(ui("until")) { respond(plan().untilStop, to: exposure) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-sit-until")
                }
                if ElderPath.canChooseLength(hour: hour) { lengthButton }
                if hour < 12, opened == nil, !noticed, record.memory.sermonDay == ElderRecord.dayKey() {
                    Button(ui("again")) { act = lastSermon }
                        .buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-again")
                }
                if hour >= 21 || hour < 4, opened == nil, !noticed {
                    Button(ui("bedtime")) { act = .bedtime }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-bedtime")
                }
                HStack(spacing: AstryxTokens.space.s2) {
                    Button { act = .jar(dropping: false) } label: { Label(jarLabel, systemImage: "drop.fill") }
                        .accessibilityLabel(ui("jar") + " " + jarLabel)
                        .accessibilityIdentifier("elder-jar")
                    Button(ui("hardnow")) { act = .hard }
                        .accessibilityIdentifier("elder-hard")
                }
                .buttonStyle(ElderButtonStyle(faint: true))
            }
        }
        .onDisappear { exposure = nil; lengthExposure = nil }
        .task(id: homeLine + (opened ?? "")) {
            // 開いた瞬間に声が出て驚かせないよう、一呼吸おく。
            try? await Task.sleep(nanoseconds: 600_000_000)
            guard !Task.isCancelled, act == nil else { return }
            if opened != nil {
                if let openedID { ElderVoice.shared.say(openedID) }
                return
            }
            let wait = ElderVoice.shared.say(homeLine)
            guard !noticed, homeLine == nightTalk.dropLast().first(where: { $0 == homeLine }) else { return }
            try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
            if !Task.isCancelled, act == nil { nightStep += 1 }
        }
        .task(id: [homeLine, opened, offeredPlanID]) {
            exposure = nil
            try? await Task.sleep(nanoseconds: 600_000_000)
            guard !Task.isCancelled, act == nil, opened == nil, !choosingLength else { return }
            if !noticed, nightStep == 0 {
                if eligibleOffer {
                    let shown = ElderPlan.Exposure(record.memory, day: ElderRecord.dayKey(), lang: L10n.lang,
                                                   generation: account.chatGeneration, manual: DailyWordPlan.current?.own != nil, shown: plan())
                    if let shown, ElderRecord.permits(shown) { exposure = shown }
                }
                V13Analytics.offered(offer.rawValue, exposure: exposure)
            }
        }
    }

    // 同じことばのまま計画が届いても、声を繰り返さずに表示だけを更新する。
    private var offeredPlanID: String? {
        guard offer == .sit, opened == nil, !noticed, !bites, habit == nil else { return nil }
        let today = ElderRecord.dayKey()
        guard let made = ElderPath.planned(record.memory, on: today, lang: L10n.lang),
              made.day == today, made.planID != nil, DailyWordPlan.current?.own == nil else { return nil }
        let shown = plan()
        guard made.sit.localKind == shown.kind, made.sit.minutes == shown.minutes else { return nil }
        return made.planID
    }

    private var eligibleOffer: Bool {
        guard scenePhase == .active, !showMenu, !showPlans, !showBell, act == nil,
              opened == nil, !noticed, !bites, offer == .sit, habit == nil else { return false }
        return true
    }

    private func respond(_ selected: ElderPath.Sit, to shown: ElderPlan.Exposure?) {
        var sit = selected
        if let shown, shown == exposure, eligibleOffer, shown.choice(plan()) == "accepted", ElderRecord.permits(shown) {
            sit.exposure = shown
        }
        act = .sit(sit)
    }

    private var lengthButton: some View {
        let title = L10n.t6(ko: "시간 고르기", ja: "長さを選ぶ", en: "Choose the length", es: "Elegir duración",
                            fr: "Choisir la durée", de: "Dauer wählen", ptBR: "Escolher a duração")
        let question = L10n.t6(ko: "오늘은 얼마나 앉을까? 짧아도 괜찮단다.", ja: "今日は、どれだけ座ろうか。短くてもいいんだよ。", en: "How long shall we sit today? Short is fine too.",
                               es: "¿Cuánto meditamos hoy? Un ratito está bien.", fr: "Combien de temps méditer aujourd’hui ? Même un instant suffit.",
                               de: "Wie lange sitzen wir heute? Kurz ist auch gut.", ptBR: "Quanto tempo vamos meditar hoje? Pode ser só um pouquinho.")
        return Button(title) { lengthExposure = exposure; choosingLength = true }
            .buttonStyle(ElderButtonStyle(faint: true))
            .accessibilityIdentifier("elder-sit-length")
            .confirmationDialog(question, isPresented: $choosingLength, titleVisibility: .visible) {
                ForEach(ElderPath.sitLengths, id: \.self) { minutes in
                    // 無料の人には、長い道に鍵を付けて見せ、押すと案内へ。
                    Button("\(minutes) \(ui("minutes"))" + (ElderPath.opens(minutes, deep: deep) ? "" : "  🔒")) {
                        hour = Calendar.current.component(.hour, from: Date())
                        guard ElderPath.canChooseLength(hour: hour) else { return }
                        if ElderPath.opens(minutes, deep: deep) { respond(plan(chosenMinutes: minutes), to: lengthExposure) } else { deepen() }
                    }
                }
            }
    }

    private var jarLabel: String {
        let days = record.progress.practice.current
        return days > 0 ? dayCount(days) : ui("jar")
    }

    private var topBar: some View {
        HStack(spacing: AstryxTokens.space.s2) {
            ElderRound(icon: "line.3.horizontal", label: ui("menu"), id: "elder-menu") { showMenu = true }
            Spacer()
            ElderSpeaker()
        }
    }

    private var tracker: some View {
        ElderTracker(record: record) { id in
            switch id {
            case "aware": notice()
            case "sit": lengthExposure = nil; if ElderPath.canChooseLength(hour: hour) { choosingLength = true } else { act = .sit(plan()) }
            case "deed": act = .deed
            default: act = .mirror
            }
        }
    }

    @ViewBuilder private var mainButton: some View {
        if seated {
            main(sitTitle(plan())) { act = .sit(plan()) }
        } else if opened != nil {
            main(ui("aware")) { notice() }
        } else if noticed {
            main(ui("next")) { if closesDay { act = .day } else if celebrates || !dropped { afterPractice() } else { noticed = false } }
        } else if bites {
            main(ui("begin")) {
                UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.biteKey)
                (opened, openedKey) = (ElderScript.notice("bell.taste")?.text, "bell.taste")
            }
        } else {
            switch offer {
            case .sermon: main(ui("listen")) { act = sermon }
            case .sit, .night: main(sitTitle(plan())) { respond(plan(), to: exposure) }
            case .aware: main(ui("aware")) { notice() }
            case .deed: main(ui("show")) { act = .deed }
            case .mirror: main(ui("look")) { act = .mirror }
            case .walk: main(ui("walkbtn")) { act = .sit(stroll) }
            case .jar: main(ui("show")) { act = .jar(dropping: false) }
            case .done: main(ui("walkbtn")) { act = .sit(stroll) }
            }
        }
    }

    private func sitTitle(_ plan: ElderPath.Sit) -> String {
        if act == nil, offeredPlanID != nil {
            return "\(ui("t." + plan.kind))  \(plan.minutes) \(ui("minutes"))"
        }
        if plan.kind == "rest" { return ui("liedown") }
        // 決まった長さか、ずっとかは、次の画面で選ぶ。
        if plan.isWork { return ui("begin") }
        return "\(ui(plan.kind == "stand" ? "t." + plan.kind : "sit"))  \(plan.minutes) \(ui("minutes"))"
    }

    private func main(_ title: String, quiet: Bool = false, action: @escaping () -> Void) -> some View {
        Button(title, action: action).buttonStyle(ElderButtonStyle(quiet: quiet)).accessibilityIdentifier("elder-main")
    }

    /// 「やめるまで、ずっと」で始める。
    private func sit(_ plan: ElderPath.Sit) {
        act = .sit(plan)
    }

    private var stroll: ElderPath.Sit { .init(kind: "stroll", minutes: 2, full: 2) }

    /// 歩く時間は5分から。座る長さが伸びれば、いっしょに伸びる。
    private var walk: ElderPath.Sit {
        let sit = ElderPath.sit(days: record.memory.sitDays, level: record.memory.level, worry: nil, hour: 12, deep: deep)
        return ElderPath.Sit(kind: "walk", minutes: max(5, sit.minutes), full: max(5, sit.full))
    }

    /// 眠る前の慈しみ。
    private var kindness: ElderPath.Sit {
        let sit = ElderPath.sit(days: record.memory.sitDays, level: record.memory.level, worry: nil, hour: 12, deep: deep)
        return ElderPath.Sit(kind: "kind", minutes: max(5, sit.minutes), full: max(5, sit.full))
    }

    private var seated: Bool { opened != nil && openedKey?.hasPrefix("seat") == true }

    private var homeFace: String {
        if opened != nil { return openedID.flatMap { ElderScript.lines[$0]?.face }.flatMap { $0.isEmpty ? nil : $0 } ?? "happy" }
        if !noticed, hour < 4 { return "sleepy" }
        return ElderScript.lines[homeLine].map { $0.face.isEmpty ? "happy" : $0.face } ?? "happy"
    }

    private static let closedKey = "v13.elder.closed"
    /// 夕方からは、気づいたあとに一度だけ、一日のまとめを見せる。
    private var closesDay: Bool {
        Calendar.current.component(.hour, from: Date()) >= 17 && UserDefaults.standard.string(forKey: Self.closedKey) != ElderRecord.dayKey()
            && (!ElderDayView.today(record.memory).isEmpty || Calendar.current.component(.hour, from: Date()) >= 20)
    }

    private func notice() {
        record.notice(own: opened == nil)
        V13Analytics.practiced(.aware, by: opened == nil ? "self" : "bell")
        ElderVoice.shared.bell()
        // 通知の問いには、その問いに合う返事をする。
        replied = ElderScript.reply(to: openedKey)
        opened = nil
        openedKey = nil
        noticed = true
    }

    // MARK: 場面

    /// 同じ場面が続く時は1回だけ数える。ホームは `act` が nil の時なので、現れる時も数える。
    private func countScene() {
        guard let name = Self.scene(act), name != lastScene else { return }
        lastScene = name
        // A linked scene is counted once when the player actually starts.
        if case .sit(let plan) = act, plan.exposure != nil { return }
        V13Analytics.scene(name)
    }

    /// 計測に出す場面の名前。関連する値（話の文や計画）は出さない。
    private static func scene(_ act: Act?) -> String? {
        guard let act else { return "room.home" }
        switch act {
        case .first: return "room.first"
        case .back: return "room.back"
        case .hundred: return "room.hundred"
        case .vessels: return "room.vessels"
        case .place: return "room.place"
        case .ten: return "room.ten"
        case .stay: return "room.stay"
        case .joined: return "room.joined"
        case .path: return "room.path"
        case .month: return "room.month"
        case .times: return "room.times"
        case .renew: return "room.renew"
        // 端末内の振り返りや、回答から進む支えの画面は通常の利用計測に出さない。
        case .relief, .hard: return nil
        case .sermon, .told: return "room.sermon"
        case .sit(let plan), .tasteSit(let plan): return "room.sit." + plan.kind
        case .length: return "room.length"
        case .deed: return "room.deed"
        case .mirror: return "room.mirror"
        case .jar: return "room.jar"
        case .learned: return "room.learned"
        case .taste: return "room.taste"
        case .tasteAfter: return "room.taste_after"
        case .stones: return "room.stones"
        case .passes: return "room.passes"
        case .week: return "room.week"
        case .bedtime: return "room.bedtime"
        case .lastBreath: return "room.last_breath"
        case .day: return "room.day"
        case .heard: return "room.heard"
        }
    }

    @ViewBuilder private func stage(_ act: Act) -> some View {
        switch act {
        case .first:
            ElderFirstMinuteView(record: record) { finish(); openSevenDrops() }
        case .back:
            ElderTalk(ids: ElderScript.returnLines(worry: record.memory.worry, streak: record.progress.practice.current),
                      button: ui("next")) { finish() }
                .overlay(alignment: .top) { ElderMoonOpens().padding(.top, AstryxTokens.space.s10 * 3) }
                .onAppear { ElderVoice.shared.bell() }
        case .hundred where record.memory.greetedHundred: BeyondView(record: record) { finish(); if $0 { self.act = .vessels } }
        case .hundred:
            ElderTalk(ids: ["hundred.over"] + ElderScript.ids("hundred"), button: ui("next"), onDone: {
                record.remember { $0.greetedHundred = true }
                self.act = .vessels
            }, flows: true, joy: ElderJoy())
            .onAppear { ElderVoice.shared.bell() }
        case .vessels:
            VesselsView(days: record.progress.practiceDays, onDone: finish)
        case .stay:
            ElderTalk(ids: ["offer.stay"], said: [ElderScript.text("offer.stay")], source: ui(record.dayNumber < 10 ? "d.again10" : "d.again"), button: ui("next"), onDone: finish)
        case .joined:
            ElderTalk(ids: ["renew.on"], button: ui("next"), onDone: finish, joy: ElderJoy())
                .onAppear { ElderVoice.shared.bell() }
        case .path:
            PathView(step: ElderPath.pathStep(days: record.memory.sitDays, level: record.memory.level), onDone: afterPractice)
        case .month:
            MonthView(record: record) {
                record.remember { $0.monthShown = true }
                finish()
                askIfDue(scenePhase)
            }
        case .relief(let visit):
            ElderReliefView(record: record, visit: visit) { needsSupport in
                guard self.act == .relief(visit) else { return }
                if needsSupport { self.act = .hard } else { finish() }
            }
        case .renew(let trial):
            RenewView(record: record, trial: trial, onDone: finish)
                .onAppear(perform: markMoneyDay)
        case .place:
            PlaceView(record: record) { finish() }
        case .ten:
            TenView(record: record) { wantsDeep in
                record.remember { $0.offeredTen = true }
                if wantsDeep { finish(); deepen() } else { self.act = .stay }
            }
            .onAppear(perform: markMoneyDay)
        case .taste:
            ElderTasteView(onSit: {
                record.remember { $0.tasteUsed = true }
                self.act = .tasteSit(ElderPath.tasteSit(days: record.memory.sitDays, level: record.memory.level, worry: record.memory.worry))
            }, onUsual: {
                record.remember { $0.tasteDay = ElderRecord.dayKey() }
                self.act = .sit(plan())
            })
        case .tasteSit(let plan):
            ElderSitView(plan: plan, record: record, onDeep: {}, onMore: nil, onDone: { early in
                if early { afterPractice() } else { afterTaste() }
            })
        case .tasteAfter:
            ElderTasteAfterView(onPrice: {
                plansFlowID = "v13-elder-taste"
                showPlans = true
            }, onDone: finish)
                .onAppear(perform: markMoneyDay)
        case .sermon(let name):
            SermonView(record: record, name: name, made: nil, sitTitle: sitTitle(plan()), onSit: { self.act = .sit(plan()) }, onDone: finish)
        case .told(let plan):
            SermonView(record: record, name: nil, made: plan, sitTitle: sitTitle(self.plan()), onSit: { self.act = .sit(self.plan()) }, onDone: finish)
        case .sit(let plan) where plan.isWork:
            ElderWorkView(plan: plan, record: record) { $0 ? afterPractice() : finish() }
        case .sit(let plan):
            ElderSitView(plan: plan, record: record, onDeep: {
                finish()
                deepen()
            }, onMore: {
                sitting += 1
                self.act = .sit(ElderPath.Sit(kind: plan.kind, minutes: 0, full: 0, more: true))
            }, onDone: { early in afterSit(plan, early: early) })
            .id(sitting)
        case .length(let plan):
            ElderStage(scene: plan.kind == "walk" ? .outdoors : .now, face: "happy", text: ui(plan.kind == "walk" ? "today.stroll" : plan.kind == "kind" ? "kindline" : "sitline")) {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button("\(plan.minutes) \(ui("minutes"))") { self.act = .sit(plan) }
                        .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-length-usual")
                    Button(ui("until")) { sit(plan.untilStop) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-length-until")
                    Button(ui("notnow"), action: finish)
                        .buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-length-later")
                }
            }
        case .deed:
            ElderDeedView(record: record) { $0 ? afterPractice() : finish() }
        case .mirror:
            ElderMirrorView(record: record) { if closesDay { self.act = .day } else { afterPractice() } }
        case .jar(let dropping):
            let stone = dropping ? ElderStonesView.due(record.progress, today: ElderRecord.dayKey()) : nil
            ElderJarView(record: record, dropping: dropping, stone: stone != nil, onDeep: deep ? nil : { finish(); deepen() }, onPractise: { self.act = $0 == "sit" ? .sit(plan()) : $0 == "deed" ? .deed : .mirror }) {
                if let stone { self.act = .stones(stone) } else if dropping { afterDrop() } else { finish() }
            }
        case .stones(let fresh):
            ElderStonesView(progress: record.progress, fresh: fresh) { fresh == nil ? finish() : afterDrop() }
        case .passes:
            ElderPassesView(practice: record.progress.practice, onDone: finish)
        case .bedtime:
            // 画面を伏せて聞ける。最後まで話したら、そのまま静かになる。朝の説法の順番は進めない。
            ElderTalk(ids: ElderScript.ids("sermon." + ElderPath.bedtime(day: record.dayNumber)), button: ui("finish"), onDone: finish, carries: true)
        case .lastBreath:
            ElderLastBreathView(fill: ElderPath.jar(days: record.progress.practice.current).fill, row: record.progress.practice.current, onBreath: { record.notice(own: false); V13Analytics.practiced(.aware, by: "bell") }, onStop: finish, onDone: afterPractice)
        case .day:
            ElderDayView(memory: record.memory, sitTitle: sitTitle(plan()), onSit: { self.act = .sit(plan()) }, onDone: afterPractice)
                .onAppear { UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.closedKey) }
        case .heard:
            ElderHeardView(names: record.memory.roundSoFar, onPick: { self.act = .sermon($0) }, onDone: finish)
        case .week:
            ElderWeekView(days: weekAhead, recent: record.memory.recent ?? [], onDone: finish)
        case .times:
            ElderTimesView(record: record, onDone: finish)
        case .hard:
            ElderHardView(record: record, onDone: finish)
        case .learned:
            ElderLearnedView(record: record) {
                record.remember { $0.learnedShown = true }
                finish()
                if learnedFromMenu { learnedFromMenu = false; showMenu = true }
            }
        }
    }

    private func openSevenDrops() {
        guard onboarding.sevenDropsRequested, act != .first else { return }
        onboarding.sevenDropsRequested = false
        guard act == nil, !choosingLength, !showMenu, !showPlans, !plansAfterMenu,
              RenewalNotice.due() == nil else { return }
        act = .jar(dropping: false)
    }

    /// 画面を消しても、声を続ける場面。説法は寝ながら、気づきのワークは歩きながらできる。
    private var speaksOn: Bool {
        switch act {
        case .sermon, .told, .bedtime: return true
        case .sit(let plan): return ["notice", "fit", "stroll"].contains(plan.kind)
        default: return false
        }
    }

    private func finish() {
        ElderVoice.shared.hush()
        noticed = false
        opened = nil
        openedKey = nil
        replied = nil
        act = nil
        hour = Calendar.current.component(.hour, from: Date())
    }

    private static let droppedKey = "v13.elder.dropped"
    /// 今日の一滴は、もう落ちた。
    private var dropped: Bool { UserDefaults.standard.string(forKey: Self.droppedKey) == ElderRecord.dayKey() }

    private var celebrates: Bool {
        ElderPath.celebrates(record.memory, row: record.progress.practice.current, today: record.progress.practice.doneToday)
    }

    /// 修行のあとは水がめ。落ちるしずくは、その日の最初の一滴と、七日になった一滴だけ。
    private func afterPractice() {
        let first = record.progress.practice.doneToday && !dropped
        if first { UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.droppedKey) }
        act = .jar(dropping: first || celebrates)
    }

    /// その日の最初の一滴のあと、一度だけ、声をかける時刻の話をする。鐘を止めた人と、星をお願いした日には出さない。
    private func afterDrop() {
        let progress = record.progress
        let asked = ReviewPromptCoordinator.shared.lastReviewRequestAt.map(Calendar.current.isDateInToday) ?? false
        let tells = !ReminderPlanner.isPaused && !asked && ElderPath.tellsTimes(
            record.memory, day: record.dayNumber, today: ElderRecord.dayKey(), row: progress.practice.current,
            mend: progress.mend?.days, byHand: DailyWordPlan.current?.own != nil)
        finish()
        guard tells else { return }
        // 通知を断っている人には、届かない時刻を約束しない。
        Task { @MainActor in
            let status = await UNUserNotificationCenter.current().notificationSettings().authorizationStatus
            guard status == .authorized, act == nil, opened == nil, !showMenu, !showPlans else { return }
            act = .times
        }
    }

    /// 段が変わった時だけ、瞑想の道を見せる。途中でやめた日と、歩いた日には出さない。
    private func afterSit(_ sit: ElderPath.Sit, early: Bool) {
        let memory = record.memory
        let step = ElderPath.pathStep(days: memory.sitDays, level: memory.level)
        guard !early, sit.kind != "walk", step > (memory.pathShown ?? -1) else { return afterPractice() }
        record.remember { $0.pathShown = step }
        act = .path
    }

    /// 二十の一座を座り終えたら、値段の画面を一度だけ勧める。自動では買わせない。
    private func afterTaste() {
        V13Analytics.answered("taste", "finished")
        finish()
        act = .tasteAfter
    }

    private func deepen() {
        plansFlowID = "v13-elder"
        showPlans = true
    }

    private func leavePlans(_ next: Act) {
        guard showPlans else { return }
        showPlans = false
        plansFlowID = "v13-elder"
        act = next
    }

    private func readOpenedWord() {
        guard let word = ReminderPlanner.openedWord else { return }
        // 一度見せたら消す。残すと、アプリへ戻るたびに同じ文が出る。
        ReminderPlanner.openedWord = nil
        let away = ReminderPlanner.openedAway, inUse = ReminderPlanner.openedInUse
        ReminderPlanner.openedAway = false
        ReminderPlanner.openedInUse = false
        // 座っている人と、久しぶりに帰ってきた人を、鐘の文で中断しない。
        if case .sit = act { return }
        if case .tasteSit = act { return }
        if act == .tasteAfter || act == .back { return }
        noticed = false
        replied = nil
        openedKey = nil
        // 離れていた人は、どの日でも「おかえり」で迎える。
        if away {
            opened = nil
            act = .back
            return
        }
        // AIの長老が考えた鐘は、押したら、そのまま話が始まる。
        if let plan = ElderPath.planned(record.memory, on: ElderRecord.dayKey(), lang: L10n.lang), plan.bells.contains(where: { $0.text == word }) {
            opened = nil
            act = .told(plan)
            return
        }
        let key = ElderScript.pushed(word)
        if key?.hasPrefix("nudge.") == true {
            opened = nil
            act = .deed
            return
        }
        if key == "last" || ElderLastCall.has(word) {
            opened = nil
            act = .lastBreath
            return
        }
        // 朝の鐘は、今日の説法の最初の一行。押したら、そのまま話が始まる。
        let name = ElderPath.sermon(record.memory)
        if record.memory.sermonDay != ElderRecord.dayKey(), ElderScript.notice("sermon.\(name).1")?.text == word {
            opened = nil
            act = .sermon(name)
            return
        }
        act = nil
        openedKey = key
        opened = word
        // 夜の問いと、使っている時に鳴った鐘は、押したことが答え。
        if key?.hasPrefix("recall.") == true || (inUse && key?.hasPrefix("bell.") == true) { notice() }
    }

    private func markMoneyDay() {
        record.remember { memory in
            var state = memory.relief ?? ElderRelief()
            state.moneyDay = ElderRecord.dayKey()
            memory.relief = state
        }
    }

    private func askIfDue(_ phase: ScenePhase) {
        awaitingBuild = false
        let memory = record.memory
        let today = ElderRecord.dayKey()
        guard act == nil, opened == nil, !showMenu, !showPlans, !plansAfterMenu, memory.timesDay != today,
              phase == .active, !RenewalNotice.scheduledToday(), RenewalNotice.due() == nil,
              let first = memory.firstDay, let worry = memory.worry,
              ElderFirstMinuteView.worries.contains(worry), let owner = ChatClient.currentOwner(),
              let milestone = (memory.relief ?? ElderRelief()).due(
                day: record.dayNumber, worry: worry, today: today, hardDay: memory.hardDay) else { return }
        if AnalyticsManager.shared.checkingElderBuild {
            awaitingBuild = true
            return
        }
        act = .relief(.init(owner: owner, generation: AppState.shared.chatGeneration,
                            firstDay: first, worry: worry, milestone: milestone, today: today))
    }

    private func arrive(_ phase: ScenePhase) {
        hour = Calendar.current.component(.hour, from: Date())
        record.reload()
        ReminderPlanner.scheduleNextDays()
        DecisionRecorder.shared.flushSoon() // 前の版で出した撤回を、サーバーへ届ける
        readOpenedWord()
        let missed = record.arrive()
        if missed >= 3 { opened = nil }
        guard act == nil, opened == nil, !showMenu, !showPlans, !plansAfterMenu else { return }
        #if DEBUG || ELDER_SCENES
        // 何日も先に出る場面を、通しテストで写真に撮るための入口。製品には入らない。
        if let scene = UserDefaults.standard.string(forKey: "elderScene") {
            switch scene {
            case "path": act = .path
            case "ten": act = .ten
            case "month": act = .month
            case "vessels": act = .vessels
            case "stones": act = .stones(nil)
            case "stone": act = .stones(3)
            case "passes": act = .passes
            case "week": act = .week
            case "bedtime": act = .bedtime
            case "lastbreath": act = .lastBreath
            case "heard": act = .heard
            case "day":
                record.remember {
                    for (minute, own) in [(495, true), (752, false), (1010, true), (1150, true)] { $0.moment(on: ElderRecord.dayKey(), minute: minute, own: own) }
                }
                act = .day
            case "length": act = .length(walk)
            case "open": act = .sit(ElderPath.Sit(kind: "breath", minutes: 3, full: 3).untilStop)
            case "times": act = .times
            case "bell": showBell = true
            case "stand", "notice", "stroll": act = .sit(.init(kind: scene, minutes: 2, full: 2))
            case "fit": act = .sit(.init(kind: scene, minutes: 0, full: 0, chosen: true))
            case "beat", "gong": act = .sit(.init(kind: scene, minutes: 5, full: 5))
            case "told": act = .told(.shown)
            case "broken", "mend", "rest": act = .jar(dropping: false)
            case "seven": act = .jar(dropping: true)
            case "guest", "chou", "yoru", "arrows": act = .sermon(scene)
            case "renew": act = .renew(trial: false)
            case "plans", "begun": showPlans = true
            #if targetEnvironment(simulator)
            case "relief", "reliefskip":
                guard phase == .active,
                      ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"] == "offline-screens",
                      let first = Calendar.current.date(byAdding: .day, value: scene == "relief" ? -6 : -29, to: Date()) else { return }
                record.remember {
                    $0.firstDay = ElderRecord.dayKey(first)
                    $0.worry = "blame"
                    $0.hardDay = nil
                    $0.relief = nil
                    $0.timesDay = nil // the scene before this one asks about the times, and only one thing is asked a day
                }
                askIfDue(phase)
            #endif
            default: break
            }
            return
        }
        #endif
        let memory = record.memory
        let day = record.dayNumber
        if memory.worry == nil, memory.level == nil, day <= 1 {
            act = .first
        } else if missed >= 3 {
            onboarding.sevenDropsRequested = false
            act = .back
        } else if let trial = RenewalNotice.due() {
            onboarding.sevenDropsRequested = false
            act = .renew(trial: trial)
        } else if onboarding.sevenDropsRequested {
            openSevenDrops()
        } else if celebrates, memory.hardDay != ElderRecord.dayKey() {
            afterPractice() // 通知の「気づいた」で七日になった人は、開いた時に祝う
        } else if record.progress.practiceDays >= 100, !memory.greetedHundred {
            act = .hundred
        } else if BeyondView.due(record) != nil {
            act = .hundred
        } else if day >= 2, memory.place == nil, memory.level != nil {
            act = .place
        } else if ElderPath.tasteAvailable(sitDays: memory.sitDays, deep: deep, used: memory.tasteUsed,
                                           declinedDay: memory.tasteDay, today: ElderRecord.dayKey(),
                                           hardDay: memory.hardDay,
                                           avoidsMoney: memory.relief?.avoidsMoney(on: ElderRecord.dayKey()) == true) {
            act = .taste
        } else if day >= 8, memory.learnedShown != true, memory.worry != nil {
            act = .learned
        } else if day >= 10, !memory.offeredTen, memory.hardDay != ElderRecord.dayKey(),
                  memory.relief?.avoidsMoney(on: ElderRecord.dayKey()) != true, !ChatView.isEntitled() {
            act = .ten
        } else if day >= 30, memory.monthShown != true, MonthView.rows(record).contains(where: { $0.last.positive }) {
            act = .month
        } else {
            askIfDue(phase)
        }
    }
}

/// 「8日」のような、日の数。
func dayCount(_ days: Int) -> String {
    L10n.t6(ko: "\(days)일", ja: "\(days)日", en: days == 1 ? "1 day" : "\(days) days", es: days == 1 ? "1 día" : "\(days) días", fr: days == 1 ? "1 jour" : "\(days) jours",
            de: days == 1 ? "1 Tag" : "\(days) Tage", ptBR: days == 1 ? "1 dia" : "\(days) dias")
}

/// 今日の四つ。ホームでは、押せばその修行に入れる。
struct ElderTracker: View {
    @ObservedObject var record: ElderRecord
    var onTap: ((String) -> Void)?

    var body: some View {
        let day = record.day
        let kept = day.precepts.values.filter { $0 }.count
        HStack(spacing: AstryxTokens.space.s1_5) {
            tile("aware", L10n.t6(ko: "알아차림", ja: "気づき", en: "Noticed", es: "Notado", fr: "Remarqué", de: "Bemerkt", ptBR: "Notou"),
                 (day.aware ?? 0) > 0 ? "\(day.aware ?? 0)" : nil)
            tile("sit", L10n.t6(ko: "명상", ja: "瞑想", en: "Sit", es: "Sentada", fr: "Assise", de: "Sitzen", ptBR: "Sentar"),
                 (day.minutes ?? 0) > 0 ? "\(day.minutes ?? 0)\(L10n.lang == "ja" ? "" : " ")\(ui("minutes"))"
                     : record.memory.satBriefly(on: ElderRecord.dayKey()) ? "<1\(L10n.lang == "ja" ? "" : " ")\(ui("minutes"))" : nil)
            tile("deed", L10n.t6(ko: "선행", ja: "善行", en: "Good", es: "Bien", fr: "Bien", de: "Gutes", ptBR: "Bem"),
                 (day.deeds ?? 0) > 0 ? "\(day.deeds ?? 0)" : nil)
            tile("precepts", L10n.t6(ko: "오계", ja: "五戒", en: "Precepts", es: "Preceptos", fr: "Préceptes", de: "Vorsätze", ptBR: "Preceitos"),
                 day.precepts.count < ElderPath.precepts.count ? nil : "\(kept)/5")
        }
    }

    private func tile(_ id: String, _ title: String, _ value: String?) -> some View {
        let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
        return Button { onTap?(id) } label: {
            VStack(spacing: AstryxTokens.space.s0_5) {
                Text(title).font(ElderFont.small).elderThick().lineLimit(1).minimumScaleFactor(0.6)
                Text(value ?? "–").font(ElderFont.count.monospacedDigit()).elderThick().lineLimit(1).minimumScaleFactor(0.6)
            }
            .foregroundStyle(ElderInk.onLamp)
            .frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch)
            .padding(.vertical, AstryxTokens.space.s1)
            .background(shape.fill(value == nil ? ElderInk.words.opacity(0.94) : ElderInk.lamp))
            .contentShape(shape)
        }
        .buttonStyle(.plain)
        .allowsHitTesting(onTap != nil)
        .modifier(ElderPop(value: value))
        .accessibilityElement(children: .ignore)
        .accessibilityAddTraits(onTap == nil ? [] : .isButton)
        .accessibilityLabel("\(title) \(value ?? "0")")
        .accessibilityIdentifier("elder-tile-\(id)")
    }
}

#if DEBUG || ELDER_SCENES
extension ElderPlan {
    /// 通しテストの写真用。本番のAIの長老が、2026年12月28日に実際に返した話。
    static var shown: ElderPlan {
        let ja = ["ある人に、矢が一本ささりました。", "それだけでも痛いのに、すぐに二本目の矢がささります。", "一本目は、痛みそのもの。",
                  "二本目は、心があとから足す、嘆きや悲しみです。", "今日、仕事でちくっとしたら、息をひとつして「これは一本目」と、そっと気づいてみませんか。"]
        let en = ["Someone was struck by an arrow.", "It hurt, and then a second arrow came.", "The first arrow is the pain itself.",
                  "The second is the grief the heart adds.", "Today, when something stings at work, take one breath and notice: this is the first arrow."]
        return ElderPlan(teaching: "arrows", source: "SN 36.6", bells: [.init(minute: 1290, text: "")], sermon: L10n.lang == "ja" ? ja : en,
                         sit: .init(kind: "breath", minutes: 5), model: "")
    }
}
#endif

/// 朝の説法。話の終わりに、今日の戒を一つ、声で渡す。
private struct SermonView: View {
    @ObservedObject var record: ElderRecord
    let name: String?
    /// AIの長老が考えた話。
    let made: ElderPlan?
    let sitTitle: String
    let onSit: () -> Void
    let onDone: () -> Void

    private func heard() {
        let key = ElderRecord.dayKey()
        guard record.memory.sermonDay != key else { return }
        record.remember { $0.heard(name, made, on: key) }
        ElderRecord.practised(.sermon)
    }

    var body: some View {
        let said = made?.sermon ?? []
        let lines = name.map { ElderScript.ids("sermon." + $0) } ?? said.indices.map { "plan.\($0 + 1)" }
        let precept = ElderPath.precept(for: name, teaching: made?.teaching, heard: record.memory.sermonsHeard, hard: record.memory.hardPrecept)
        ElderTalk(ids: lines + ["precept." + precept], said: said, source: made.map { DailyWord.source(of: $0.source) } ?? "", glasses: name == "glass" ? glasses : [], button: ui("next"), onDone: {
            heard()
            onDone()
        }, leadButton: sitTitle, onLead: {
            heard()
            onSit()
        }, carries: made == nil)
    }

    /// コップの話だけ、話に合わせて器がひび割れ、割れる。「使いなさい」で、また手に戻る。
    private var glasses: [Int] {
        [1, 1, 2, 2, 3, 3, 1, 1, 1]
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
                V13Analytics.answered("place", key)
                picked = key
            }
        }
    }
}

/// 十日目に一度だけ。長老が声をかけ、本人の十日、次の三十日の順に見せてから、深い修行を案内する。
private struct TenView: View {
    @ObservedObject var record: ElderRecord
    let onDone: (_ wantsDeep: Bool) -> Void
    private enum Page { case hello, days, plan }
    @State private var page = Page.hello

    var body: some View {
        switch page {
        case .hello: ElderTalk(ids: ["offer.ten"], button: ui("show"), onDone: { page = .days })
        case .days: days
        case .plan: plan
        }
    }

    /// 直近十日の本当の記録だけを出す。分からないことの行は出さない。
    private var rows: [(title: String, detail: String)] {
        let memory = record.memory
        let from = Calendar.current.date(byAdding: .day, value: -9, to: Date()).map { ElderRecord.dayKey($0) } ?? ""
        let n = PracticeProgress(days: record.days.filter { $0.key >= from }, today: ElderRecord.dayKey()).practiceDays
        var rows = [(title: ui("d.tendays"), detail: L10n.t6(ko: "10일 중 \(n)일", ja: "10日のうち\(n)日", en: "\(n) of 10", es: "\(n) de 10", fr: "\(n) sur 10", de: "\(n) von 10", ptBR: "\(n) de 10"))]
        if let hour = ElderPath.bestHour(memory.recent ?? []) { rows.append((title: ui("d.best"), detail: Self.around(hour))) }
        if let worry = memory.worry, worry != "none" { rows.append((title: ui("d.weighed"), detail: ui("w." + worry))) }
        if let change = memory.worry.map({ ui("m." + $0) }) ?? memory.level.map({ ui("m.level." + $0) }) { rows.append((title: ui("d.changed"), detail: change)) }
        return rows
    }

    private static func around(_ hour: Int) -> String {
        let part = hour < 4 ? "夜中" : hour < 11 ? "朝" : hour < 17 ? "昼" : "夜"
        let clock = ElderPath.clock(hour * 60)
        return L10n.t6(ko: "\(clock)쯤", ja: "\(part)の\((hour + 11) % 12 + 1)時台", en: "Around \(clock)", es: "Hacia las \(clock)", fr: "Vers \(clock)", de: "Gegen \(clock)", ptBR: "Por volta das \(clock)")
    }

    private var days: some View {
        ElderPanel(title: ui("d.ten"), text: ElderScript.text("offer.made"), counts: true) {
            ForEach(Array(rows.enumerated()), id: \.offset) { index, row in
                ElderCard(title: row.title, detail: row.detail).elderLand(index)
            }
        } footer: {
            Button(ui("d.see30")) { page = .plan }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-ten-plan")
        }
        .task { ElderVoice.shared.say("offer.made") }
    }

    /// 毎日座った時に、本当に渡す瞑想と長さ。約束だけの表にしない。
    private var plan: some View {
        ElderPanel(title: ui("d.next30"), text: ElderScript.text("offer.plan"), counts: true) {
            ForEach(Array(["pa.1", "pa.2", "wk.3", "wk.4"].enumerated()), id: \.offset) { week, name in
                let sits = (0..<7).map {
                    ElderPath.sit(days: record.memory.sitDays + week * 7 + $0, level: record.memory.level,
                                  worry: record.memory.worry, hour: 12, deep: true)
                }
                let kinds = sits.map(\.kind).reduce(into: [String]()) { if !$0.contains($1) { $0.append($1) } }.prefix(2)
                ElderCard(title: ui(name), detail: kinds.map { ui("t." + $0) }.joined(separator: " / ")
                          + "  \(sits.last?.minutes ?? 1) " + ui("minutes"))
                    .elderLand(week)
            }
        } footer: {
            Button(ui("d.look")) { onDone(true) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-ten-try")
            Button(ui("d.asis")) { onDone(false) }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-ten-later")
        }
        .task { ElderVoice.shared.say("offer.plan") }
    }
}

/// 瞑想の道。いまの段に灯がともる。
private struct PathView: View {
    let step: Int
    let onDone: () -> Void

    var body: some View {
        ElderPanel(title: ui("path"), text: ElderScript.text("sit.length"), counts: true) {
            ForEach(Array(ElderPath.path.enumerated()), id: \.offset) { index, row in
                ElderCard(title: ui("pa.\(index + 1)"),
                          detail: ui("t." + row.kind) + "  " + (row.from == row.to ? "\(row.to)" : "\(row.from)–\(row.to)") + " " + ui("minutes"),
                          lit: index == step).elderLand(index)
            }
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
        }
        .task { ElderVoice.shared.say("sit.length") }
    }
}

/// 百日のあとの朝。鐘と一言だけ。同じことは、合計が変わるまで二度言わない。
private struct BeyondView: View {
    @ObservedObject var record: ElderRecord
    /// true なら、このあと器の表を見せる。
    let onDone: (_ showsVessels: Bool) -> Void
    @State private var id: String?
    private static let shownKey = "v13.elder.beyond"

    /// いま言うこと。もう言ったら nil。
    @MainActor static func due(_ record: ElderRecord) -> String? {
        let progress = record.progress
        guard let id = ElderPath.beyond(total: progress.practiceDays, practice: progress.practice, hour: Calendar.current.component(.hour, from: Date())),
              UserDefaults.standard.string(forKey: shownKey) != "\(id) \(progress.practiceDays)" else { return nil }
        return id
    }

    private var tag: String {
        let n = record.progress.practiceDays
        switch id {
        case "beyond.first":
            return L10n.t6(ko: "\(n + 1)일째 · 모두 \(n)일", ja: "\(n + 1)日目　合計 \(n)日", en: "Day \(n + 1) · \(n) days in all", es: "Día \(n + 1) · \(n) días en total",
                           fr: "Jour \(n + 1) · \(n) jours en tout", de: "Tag \(n + 1) · insgesamt \(n) Tage", ptBR: "Dia \(n + 1) · \(n) dias no total")
        case "beyond.rest":
            return L10n.t6(ko: "모두 \(n)일. 줄지 않았어요", ja: "合計 \(n)日。減っていない", en: "\(n) days in all. None lost", es: "\(n) días en total. Ninguno perdido",
                           fr: "\(n) jours en tout. Aucun perdu", de: "Insgesamt \(n) Tage. Keiner verloren", ptBR: "\(n) dias no total. Nenhum perdido")
        default:
            return L10n.t6(ko: "모두 \(n)일. 다음은 강", ja: "合計 \(n)日。次は、川", en: "\(n) days in all. Next, the river", es: "\(n) días en total. Después, el río",
                           fr: "\(n) jours en tout. Ensuite, la rivière", de: "Insgesamt \(n) Tage. Als Nächstes der Fluss", ptBR: "\(n) dias no total. Depois, o rio")
        }
    }

    var body: some View {
        ElderStage(face: id.flatMap { ElderScript.lines[$0]?.face } ?? "happy", text: ElderScript.text(id), tag: id == nil ? nil : tag) {
            Button(ui("walkon")) { onDone(id == "beyond.well") }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
        }
        .task {
            guard id == nil else { return }
            guard let due = Self.due(record) else { return onDone(false) }
            id = due
            UserDefaults.standard.set("\(due) \(record.progress.practiceDays)", forKey: Self.shownKey)
            ElderVoice.shared.bell()
            try? await Task.sleep(nanoseconds: 900_000_000)
            if !Task.isCancelled { ElderVoice.shared.say(due) }
        }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

/// 百日のあと。器は大きくなり、最後は数えなくなる。
private struct VesselsView: View {
    let days: Int
    let onDone: () -> Void

    private var title: String {
        L10n.t6(ko: "수행한 날, 모두 \(days)일", ja: "修行した日、合計\(days)日", en: "\(days) days of practice in all", es: "\(days) días de práctica en total",
                fr: "\(days) jours de pratique en tout", de: "Insgesamt \(days) Tage geübt", ptBR: "\(days) dias de prática no total")
    }
    private var walkOn: String {
        L10n.t6(ko: "내일도 걷기", ja: "明日も歩く", en: "Walk on tomorrow", es: "Mañana, seguir andando",
                fr: "Continuer demain", de: "Morgen weitergehen", ptBR: "Seguir amanhã")
    }

    var body: some View {
        ElderPanel(title: title, text: ElderScript.text("hundred.sea"), counts: true) {
            ForEach(Array(["7", "100", "300", "1000", ui("nocount")].enumerated()), id: \.offset) { index, size in
                let here = index == ElderPath.vessel(days: days)
                ElderCard(title: ui("v.\(index + 1)"), detail: (Int(size).map(dayCount) ?? size) + (here ? "  " + ui("here") : ""), lit: here).elderLand(index)
            }
        } footer: {
            Button(walkOn, action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
        }
        .overlay { ElderJoy() }
        .task { ElderVoice.shared.say("hundred.sea") }
    }
}

/// 三十日。アプリを開いた時間ではなく、修行そのものを、はじめの週と四週目でくらべる。
private struct MonthView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void

    struct Row: Identifiable {
        let id: String
        let first, last: Week
        var comparable: Bool { first.recordedDays > 0 && first.recordedDays == last.recordedDays }
    }

    struct Week {
        let value: Int?
        let recordedDays: Int
        var positive: Bool { (value ?? 0) > 0 }

        init(sum: Int, days: Int) {
            value = days > 0 ? sum : nil
            recordedDays = days
        }
    }

    @MainActor static func rows(_ record: ElderRecord) -> [Row] {
        guard let start = record.memory.firstDay else { return [] }
        func row(_ id: String, _ value: (PracticeLog.Day) -> Int?) -> Row {
            let sums = ElderPath.month(from: start) { record.days[$0].flatMap(value) ?? 0 }
            let days = ElderPath.month(from: start) { record.days[$0].flatMap(value) == nil ? 0 : 1 }
            return Row(id: id, first: Week(sum: sums.first, days: days.first),
                       last: Week(sum: sums.last, days: days.last))
        }
        return [row("month.sit") { $0.minutes },
                row("month.kept") { day in
                    let answers = ElderPath.precepts.indices.compactMap { day.precepts[$0] }
                    guard answers.count == ElderPath.precepts.count else { return nil }
                    return answers.allSatisfy { $0 } ? 1 : 0
                },
                row("month.deeds") { $0.deeds },
                row("month.aware") { $0.aware }]
    }

    var body: some View {
        ElderPanel(title: ui("month"), text: ElderScript.text("month.look"), counts: true) {
            ForEach(Self.rows(record)) { row in
                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                    Text(ui(row.id)).font(ElderFont.small).foregroundStyle(ElderInk.soft)
                    weekLine(ui("month.w1"), row.first, in: row, lit: false)
                    weekLine(ui("month.w4"), row.last, in: row, lit: true)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityElement(children: .combine)
            }
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
        }
        .task { ElderVoice.shared.say("month.look") }
    }

    /// 気づきだけは、一週間の合計を一日の回数にして出す。
    private func shown(_ value: Int, in row: Row) -> String {
        guard row.id == "month.aware" else { return "\(value)" }
        return (Double(value) / 7).formatted(.number.precision(.fractionLength(0...1)).locale(Locale(identifier: L10n.lang)))
    }

    private func weekLine(_ name: String, _ week: Week, in row: Row, lit: Bool) -> some View {
        let precepts = row.id == "month.kept"
        return VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
            HStack(spacing: AstryxTokens.space.s2) {
                Text(name).font(ElderFont.small)
                if let value = week.value {
                    ElderBar(value: value, top: max(row.first.value ?? 0, row.last.value ?? 0), lit: lit)
                    Text(shown(value, in: row)).font(ElderFont.label.monospacedDigit())
                } else {
                    Spacer(minLength: 0)
                    Text(ui(precepts ? "month.unanswered" : "month.none")).font(ElderFont.small)
                }
            }
            // 記録した日の数がちがう二週は、そのことも書く。
            if !row.comparable, week.recordedDays > 0 {
                let coverage = ui(precepts ? "month.answered" : "month.logged")
                Text("\(coverage) \(week.recordedDays)/7").font(ElderFont.small).foregroundStyle(ElderInk.soft)
            }
        }
    }
}

/// 三日座った無料の人に、一度だけ二十の一座を渡す。いつもの長さを選んだら、また次の日に聞く。
private struct ElderTasteView: View {
    let onSit: () -> Void
    let onUsual: () -> Void

    var body: some View {
        ElderStage(face: "happy", text: ElderScript.text("ui.taste.offer")) {
            Button(ui("taste.sit"), action: onSit).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-taste-sit")
            Button(ui("taste.usual"), action: onUsual).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-taste-usual")
        }
        .task {
            V13Analytics.offered("taste")
            ElderVoice.shared.say("ui.taste.offer")
        }
    }
}

/// 二十の一座のあと。静かだったことを認め、毎日の道を値段の画面へ渡す。押すまで買わない。
private struct ElderTasteAfterView: View {
    let onPrice: () -> Void
    let onDone: () -> Void

    var body: some View {
        ElderStage(face: "laughing", text: ElderScript.text("ui.taste.after"), joy: ElderJoy(tile: 1)) {
            Button(ui("d.price"), action: onPrice).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-taste-price")
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-next")
        }
        .task { ElderVoice.shared.say("ui.taste.after") }
    }
}

/// お金がかかる前に、続けるか止めるかを同じ大きさで聞く。止め方も、ここから開ける。
private struct RenewView: View {
    @ObservedObject var record: ElderRecord
    let trial: Bool
    let onDone: () -> Void
    @State private var goesOn: Bool?
    @Environment(\.openURL) private var openURL

    /// 「来週」と言えるのは、知らせを出した日だけ。
    private var line: String { trial ? "offer.ending" : RenewalNotice.scheduledToday() ? "offer.year" : "offer.renew" }

    var body: some View {
        switch goesOn {
        case nil:
            Group {
                if trial {
                    ElderPanel(title: ui("renew.ask"), text: ElderScript.text(line)) { EmptyView() } footer: { choices }
                } else {
                    ElderStage(face: "happy", text: ElderScript.text(line)) {
                        VStack(spacing: AstryxTokens.space.s3) { choices }
                    }
                }
            }
            .task { ElderVoice.shared.say(line) }
        case true?:
            if trial { ElderTalk(ids: ["renew.on"], button: ui("next"), onDone: onDone) } else { year }
        case false?:
            ElderTalk(ids: [trial ? "renew.free" : "renew.off"], button: ui("renew.apple"), onDone: {
                if let url = URL(string: "https://apps.apple.com/account/subscriptions") { openURL(url) }
                onDone()
            }, declineButton: ui("close"), onDecline: onDone)
        }
    }

    @ViewBuilder private var choices: some View {
        Button(ui(trial ? "goon" : "next")) { answer(true) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-renew-on")
        Button(ui("renew.stop")) { answer(false) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-renew-stop")
    }

    /// 直近一年の、本当の記録。
    private var year: some View {
        let from = Calendar.current.date(byAdding: .year, value: -1, to: Date()).map { ElderRecord.dayKey($0) } ?? ""
        let progress = PracticeProgress(days: record.days.filter { $0.key > from }, today: ElderRecord.dayKey())
        return ElderPanel(title: ui("year"), text: ElderScript.text("renew.year"), counts: true) {
            ElderCard(title: ui("d.tendays"), detail: dayCount(progress.practiceDays)).elderLand(0)
            ElderCard(title: ui("year.sat"), detail: Self.time(progress.totalMinutes ?? 0)).elderLand(1)
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
        }
        .task { ElderVoice.shared.say("renew.year") }
        .onDisappear { ElderVoice.shared.hush() }
    }

    private static func time(_ minutes: Int) -> String {
        let h = minutes / 60
        guard h > 0 else { return "\(minutes) " + ui("minutes") }
        return L10n.t6(ko: "\(h)시간", ja: "\(h)時間", en: h == 1 ? "1 hour" : "\(h) hours", es: h == 1 ? "1 hora" : "\(h) horas", fr: h == 1 ? "1 heure" : "\(h) heures",
                       de: h == 1 ? "1 Stunde" : "\(h) Stunden", ptBR: h == 1 ? "1 hora" : "\(h) horas")
    }

    private func answer(_ on: Bool) {
        RenewalNotice.answered()
        goesOn = on
    }
}
