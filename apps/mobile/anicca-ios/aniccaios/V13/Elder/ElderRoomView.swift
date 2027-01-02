import SwiftUI
import UserNotifications
import UIKit

/// ホーム。長老が、いまの時刻と今日の記録を見て、することを一つだけ渡す。
struct ElderRoomView: View {
    private enum Act: Equatable {
        case first, back, backBreath, hundred, vessels, place, ten, stay, joined, path, month, times
        case renew(trial: Bool)
        case relief(ElderReliefView.Visit)
        case sermon(String), told(ElderPlan), sit(ElderPath.Sit), deed, dana, mirror, jar(dropping: Bool), hard, learned
        case taste, tasteSit(ElderPath.Sit), tasteAfter
        case stones(Int?), passes, week, bedtime, dark
        /// 夜の終わりの息。一日の気づきのまとめ。聞いた話のならび。全14本の長老の説法一覧。
        case lastBreath, day, heard, sermons, longTalks
        /// 長老から渡す、今日の長い説法。
        case longTalk(ElderLongTalk)
        /// 鐘の問い。押して開いた通知と、メニューの「日常の気づき」。答えると、問いに合う返事をする。
        case asked(Question)
        /// 決まった長さか、やめるまでかを選ぶ。
        case length(ElderPath.Sit)
    }

    /// 問いの言葉と、その番号。`own` は本人が自分で開いた時。`answered` は、押したことがもう答えの時。
    struct Question: Equatable {
        let key: String?, word: String
        var own = false, answered = false
    }

    @StateObject private var record = ElderRecord()
    @EnvironmentObject private var onboarding: OnboardingState
    @Environment(\.scenePhase) private var scenePhase
    @State private var act: Act?
    @State private var lastScene: String?
    @State private var noticed = false
    /// 昼の善いことを、ホームから開いた時。「わかった」のあと、そのまま歩く。
    @State private var walksAfterDeed = false
    /// 「1分で、もどれるよ」から帰ってきた人は、息をひとつのあと、1分すわる。
    @State private var sitsAfterReturn = false
    /// 夜の話の、いま何番目か。
    @State private var nightStep = 0
    /// 「このまま、ずっと」で同じ瞑想を続ける時、新しい一座として始めるための番号。
    @State private var sitting = 0
    @ObservedObject private var account = AppState.shared
    @StateObject private var signal = ElderSignal()
    @State private var showMenu = false
    /// メニューから開いた時は、閉じたらメニューへもどる。
    @State private var learnedFromMenu = false
    private struct SanghaLaunch: Identifiable {
        let id = UUID()
        let url: URL
    }

    @State private var showBell = false
    @State private var bellAfterMenu = false
    @State private var sanghaLaunch: SanghaLaunch?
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
        .task(id: onboarding.pendingSanghaURL) { openPendingSangha() }
        .onChange(of: act) { _ in openPendingSangha() }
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
                guard kind != "sit" else { start(plan()); return }
                guard kind != "today" else { act = record.memory.sermonDay == ElderRecord.dayKey() ? lastSermon : sermon; return }
                guard kind != "deed" else { act = .deed; return }
                guard kind != "dana" else { act = .dana; return }
                guard kind != "mirror" else { act = .mirror; return }
                guard kind != "hard" else {
                    // 振り返りや通知からも同じ画面を開く。時刻を覚えるのは本人がここで選んだ時だけ。
                    let now = Date()
                    let time = Calendar.current.dateComponents([.hour, .minute], from: now)
                    record.remember { $0.saidHard(on: ElderRecord.dayKey(now), minute: (time.hour ?? 0) * 60 + (time.minute ?? 0)) }
                    ReminderPlanner.scheduleNextDays()
                    act = .hard
                    return
                }
                guard kind != "stones" else { act = .stones(nil); return }
                guard kind != "passes" else { act = .passes; return }
                guard kind != "week" else { act = .week; return }
                guard kind != "everyday" else {
                    let key = ElderPath.dailyBell(Calendar.current.component(.hour, from: Date()))
                    act = .asked(.init(key: key, word: ElderScript.notice(key)?.text ?? "", own: true))
                    return
                }
                guard kind != "bedtime" else { act = .bedtime; return }
                guard kind != "heard" else { act = .heard; return }
                guard kind != "sermons" else { act = .sermons; return }
                guard kind != "long" else { act = .longTalks; return }
                guard kind != "stand" else { act = .length(.init(kind: "stand", minutes: 5, full: 5, chosen: true)); return }
                guard kind != "kind" else { act = .length(kindness); return }
                let minutes = kind == "beat" || kind == "gong" ? 5 : kind == "stroll" ? 2 : 0
                act = .sit(.init(kind: kind, minutes: minutes, full: minutes, chosen: true))
            })
        }
        .sheet(isPresented: $showBell) {
            OneTapBellView(record: record)
        }
        .sheet(item: $sanghaLaunch) { launch in
            NavigationStack {
                SanghaView(initialURL: launch.url) { sanghaLaunch = nil }
            }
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
        if noticed { return countLine }
        if bites { return "ui.today.bite" }
        if habit?.kind == "kind", offer == .sit || offer == .night { return "ui.kindline" }
        if nightTalk.count > 1 { return nightTalk[min(nightStep, nightTalk.count - 1)] }
        switch offer {
        case .sermon: return "home.morning"
        case .mirror: return "home.evening"
        case .sit where ElderScript.lines["ui.today." + plan().kind] != nil: return "ui.today." + plan().kind
        case .sit where hour >= 17: return "home.dusk"
        case .night: return ElderPath.nightLine(record.memory.worry)
        case .walk: return "ui.today.stroll"
        // 今日の分が終わるのは、朝か昼。夜ではないので「閉じて休みなさい」とは言わず、下の「歩く」に合わせる。
        case .done: return "home.walk"
        default: return "home." + offer.rawValue
        }
    }

    private var countLine: String { (record.day.aware ?? 0) > 1 ? "bell.count" : "home.aware.done" }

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

    private var home: some View {
        ElderStage(scene: ElderScene(hour: hour), face: homeFace,
                   text: ElderScript.text(homeLine), speaker: false, joy: noticed ? ElderJoy(tile: 0) : nil, hopsIn: true) {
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
                // ホームは、いまの一つと水がめだけ。ほかは、ぜんぶメニューにある。
                Button { act = .jar(dropping: false) } label: { Label(jarLabel, systemImage: "drop.fill") }
                    .accessibilityLabel(ui("jar") + " " + jarLabel)
                    .accessibilityIdentifier("elder-jar")
                    .buttonStyle(ElderButtonStyle(faint: true))
            }
        }
        .task(id: homeLine) {
            // 開いた瞬間に声が出て驚かせないよう、一呼吸おく。
            try? await Task.sleep(nanoseconds: 600_000_000)
            guard !Task.isCancelled, act == nil else { return }
            let wait = ElderVoice.shared.say(homeLine)
            if !noticed, nightStep == 0 { V13Analytics.offered(offer.rawValue) }
            guard !noticed, homeLine == nightTalk.dropLast().first(where: { $0 == homeLine }) else { return }
            try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
            if !Task.isCancelled, act == nil { nightStep += 1 }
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
            case "sit": start(plan())
            case "deed": act = .deed
            default: act = .mirror
            }
        }
    }

    @ViewBuilder private var mainButton: some View {
        if noticed {
            main(ui("next")) { if closesDay { act = .day } else if celebrates || !dropped { afterPractice() } else { noticed = false } }
        } else if bites {
            main(ui("begin")) {
                UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.biteKey)
                act = .asked(.init(key: "bell.taste", word: ElderScript.notice("bell.taste")?.text ?? ""))
            }
        } else {
            switch offer {
            case .sermon: main(ui("listen")) { act = sermon }
            case .sit, .night: main(sitTitle(plan())) { start(plan()) }
            case .aware: main(ui("aware")) { notice() }
            case .deed: main(ui("show")) { walksAfterDeed = (11..<17).contains(hour); act = .deed }
            case .mirror: main(ui("look")) { act = .mirror }
            case .walk: main(ui("walkbtn")) { start(walk) }
            case .jar: main(ui("show")) { act = .jar(dropping: false) }
            case .done: main(ui("walkbtn")) { start(walk) }
            case .long: main(ui("listen")) { startLongTalk() }
            case .bedtime: main(ui("bedtime")) { act = .bedtime }
            }
        }
    }

    private func sitTitle(_ plan: ElderPath.Sit) -> String {
        if plan.kind == "rest" { return ui("liedown") }
        // 決まった長さか、ずっとかは、次の画面で選ぶ。
        return ui(plan.isWork ? "begin" : plan.kind == "stand" ? "t.stand" : "sit")
    }

    private func main(_ title: String, quiet: Bool = false, action: @escaping () -> Void) -> some View {
        Button(title, action: action).buttonStyle(ElderButtonStyle(quiet: quiet)).accessibilityIdentifier("elder-main")
    }

    /// 「やめるまで、ずっと」で始める。
    private func sit(_ plan: ElderPath.Sit) {
        act = .sit(plan)
    }

    /// どのワークも、始める前に「決まった長さ」か「やめるまで」を選ぶ。音のワークは、自分の始めの画面で選ぶ。
    private func start(_ plan: ElderPath.Sit) {
        act = plan.isWork ? .sit(plan) : .length(plan)
    }

    /// 今日の長い説法。一日に一つ。途中でやめても、今日はもう出さない。
    private func startLongTalk() {
        let all = ElderLongTalk.all
        guard let id = ElderPath.longTalk(all.map(\.id), told: record.memory.longTold ?? []), let talk = all.first(where: { $0.id == id }) else { return }
        record.remember {
            $0.longDay = ElderRecord.dayKey()
            $0.longTold = Array((($0.longTold ?? []) + [id]).suffix(30))
        }
        act = .longTalk(talk)
    }

    /// 通知の「1分すわろう」。長さは選ばせず、すぐ始める。
    private func sitOneMinute() {
        act = .sit(ElderPath.Sit(kind: "breath", minutes: 1, full: 1))
    }

    /// 始める前の画面の左上。メニューを閉じると、ホームに出る。
    private func openMenu() {
        finish()
        showMenu = true
    }

    /// 長さを選ぶ画面の言葉。声でも言う。
    private func lengthLine(_ kind: String) -> String {
        switch kind {
        case "walk": return "ui.today.stroll"
        case "kind": return "ui.kindline"
        case "breath", "just": return "ui.sitline"
        default: return "ui.howlong"   // 立つ、横になる
        }
    }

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

    private var homeFace: String {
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
        count(own: true)
        noticed = true
    }

    private func count(own: Bool) {
        record.notice(own: own)
        if own { V13Analytics.practiced(.aware, by: "self") } else { V13Analytics.practiced(.aware, by: "bell") }
        ElderVoice.shared.bell()
    }

    // MARK: 場面

    /// 同じ場面が続く時は1回だけ数える。ホームは `act` が nil の時なので、現れる時も数える。
    private func countScene() {
        guard let name = Self.scene(act), name != lastScene else { return }
        lastScene = name
        V13Analytics.scene(name)
    }

    /// 計測に出す場面の名前。関連する値（話の文や計画）は出さない。
    private static func scene(_ act: Act?) -> String? {
        guard let act else { return "room.home" }
        switch act {
        case .first: return "room.first"
        case .back, .backBreath: return "room.back"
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
        case .dana: return nil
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
        case .bedtime, .dark: return "room.bedtime"
        case .lastBreath: return "room.last_breath"
        case .day: return "room.day"
        case .heard: return "room.heard"
        case .sermons: return "room.sermons"
        case .longTalks, .longTalk: return "room.long_talks"
        case .asked: return "room.home"   // 前はホームの上で聞いていた問い。新しい計測は足さない。
        }
    }

    @ViewBuilder private func stage(_ act: Act) -> some View {
        switch act {
        case .first:
            ElderFirstMinuteView(record: record) { finish(); openSevenDrops() }
        case .back:
            ElderTalk(ids: ElderScript.returnLines(worry: record.memory.worry, streak: record.progress.practice.current),
                      button: ui("last.breath")) { self.act = .backBreath }
                .overlay(alignment: .top) { ElderMoonOpens().padding(.top, AstryxTokens.space.s10 * 3) }
                .onAppear { ElderVoice.shared.bell() }
        case .backBreath:
            // おかえり → 息をひとつ → すわる。
            ElderOneBreathView(onDone: {
                record.notice()
                V13Analytics.practiced(.aware, by: "self")
                let sits = sitsAfterReturn
                sitsAfterReturn = false
                if sits { sitOneMinute() } else { start(plan()) }
            }) { EmptyView() }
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
                if needsSupport, visit.belongs(ElderMemory.load(for: visit.owner)) {
                    self.act = .hard
                } else {
                    finish()
                }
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
                start(plan())
            })
        case .tasteSit(let plan):
            ElderSitView(plan: plan, record: record, onDeep: {}, onMore: nil, onDone: { early in
                if early { finish() } else { afterTaste() }
            })
        case .tasteAfter:
            ElderTasteAfterView(onPrice: {
                plansFlowID = "v13-elder-taste"
                showPlans = true
            }, onDone: finish)
                .onAppear(perform: markMoneyDay)
        case .sermon(let name):
            SermonView(record: record, name: name, made: nil, onSit: { start(plan()) }, onDone: finish)
        case .told(let plan):
            SermonView(record: record, name: nil, made: plan, onSit: { start(self.plan()) }, onDone: finish)
        case .sit(let plan) where plan.isWork:
            ElderWorkView(plan: plan, record: record, onMenu: openMenu) { $0 ? afterPractice() : finish() }
        case .sit(let plan):
            ElderSitView(plan: plan, record: record, onDeep: {
                finish()
                deepen()
            }, onMore: {
                sitting += 1
                self.act = .sit(ElderPath.Sit(kind: plan.kind, minutes: 0, full: 0, more: true, before: plan.before + plan.minutes))
            }, onDone: { early in afterSit(plan, early: early) })
            .id(sitting)
        case .length(let plan):
            ElderStage(scene: plan.kind == "walk" ? .outdoors : .now, face: "happy", text: ElderScript.text(lengthLine(plan.kind)), speaker: false) {
                ElderStartBar(onMenu: openMenu)
            } footer: {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button("\(plan.minutes) \(ui("minutes"))") { self.act = .sit(plan) }
                        .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-length-usual")
                    Button(ui("until")) { sit(plan.untilStop) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-length-until")
                }
            }
            .task { ElderVoice.shared.say(lengthLine(plan.kind)) }
        case .deed:
            ElderDeedView(record: record) { completed in
                if completed {
                    ElderRecord.practised(.deed)
                    afterPractice()
                } else {
                    let walks = walksAfterDeed && record.today.deedAcknowledged && record.today.minutes == 0
                    finish()
                    if walks { start(walk) }
                }
            }
        case .dana:
            ElderDanaView(record: record) { finish() }
        case .mirror:
            ElderMirrorView(record: record) { if closesDay { self.act = .day } else { afterPractice() } }
        case .jar(let dropping):
            let stone = dropping ? ElderStonesView.due(record.progress, today: ElderRecord.dayKey()) : nil
            ElderJarView(record: record, dropping: dropping, stone: stone != nil, onDeep: deep ? nil : { finish(); deepen() }, onPractise: { if $0 == "sit" { start(plan()) } else { self.act = $0 == "deed" ? .deed : .mirror } }) {
                if let stone { self.act = .stones(stone) } else if dropping { afterDrop() } else { finish() }
            }
        case .stones(let fresh):
            ElderStonesView(progress: record.progress, fresh: fresh) { fresh == nil ? finish() : afterDrop() }
        case .passes:
            ElderPassesView(practice: record.progress.practice, onDone: finish)
        case .bedtime:
            // 画面を伏せて聞ける。最後まで話したら、そのまま静かになる。朝の説法の順番は進めない。
            ElderTalk(ids: ElderScript.ids("sermon." + ElderPath.bedtime(day: record.dayNumber)), button: ui("finish"), onDone: {
                record.remember { $0.bedtimeAt = Date() }
                self.act = .dark
            }, flows: true, carries: true, darkens: true)
        case .dark:
            ElderDarkView(onDone: finish)
        case .lastBreath:
            ElderLastBreathView(onMenu: openMenu, fill: ElderPath.jar(days: record.progress.practice.current).fill, row: record.progress.practice.current, onBreath: { record.notice(own: false); V13Analytics.practiced(.aware, by: "bell") }, onStop: finish, onDone: afterPractice)
        case .day:
            ElderDayView(memory: record.memory, sitTitle: sitTitle(plan()), onSit: { start(plan()) }, onDone: afterPractice)
                .onAppear { UserDefaults.standard.set(ElderRecord.dayKey(), forKey: Self.closedKey) }
        case .heard:
            ElderHeardView(names: record.memory.roundSoFar, onPick: { self.act = .sermon($0) }, onDone: finish)
        case .sermons:
            ElderSermonCatalogView(names: ElderPath.sermons, heard: record.memory.roundSoFar, onPick: { self.act = .sermon($0) }, onDone: finish)
        case .longTalks:
            ElderLongTalksView(onDone: finish)
        case .longTalk(let talk):
            ElderLongTalksView(start: talk, onDone: finish)
        case .asked(let question):
            ElderAskedView(question: question, onMenu: openMenu, onNotice: {
                count(own: question.own)
                return ElderScript.reply(to: question.key) ?? countLine
            }, onDone: { if closesDay { self.act = .day } else if celebrates || !dropped { afterPractice() } else { finish() } })
            .id(question.word)
        case .week:
            ElderWeekView(days: weekAhead, recent: record.memory.recent ?? [], onDone: finish)
        case .times:
            ElderTimesView(record: record, onDone: finish)
        case .hard:
            ElderHardView(record: record, onMenu: openMenu, onDone: finish)
        case .learned:
            ElderLearnedView(record: record) {
                record.remember { $0.learnedShown = true }
                finish()
                if learnedFromMenu { learnedFromMenu = false; showMenu = true }
            }
        }
    }

    private func openPendingSangha() {
        guard let url = onboarding.pendingSanghaURL, act != .first else { return }
        guard act == nil, !showMenu, !showPlans, !plansAfterMenu else { return }
        onboarding.pendingSanghaURL = nil
        sanghaLaunch = SanghaLaunch(url: url)
    }

    private func openSevenDrops() {
        guard onboarding.sevenDropsRequested, act != .first else { return }
        onboarding.sevenDropsRequested = false
        guard act == nil, !showMenu, !showPlans, !plansAfterMenu,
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
        walksAfterDeed = false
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
            guard status == .authorized, act == nil, !showMenu, !showPlans else { return }
            act = .times
        }
    }

    /// ［ここまで］で止めた人は、すぐホームへ。終えた人には、段が変わった時だけ、瞑想の道を見せる。歩いた日には出さない。
    private func afterSit(_ sit: ElderPath.Sit, early: Bool) {
        guard !early else { return finish() }
        let memory = record.memory
        let step = ElderPath.pathStep(days: memory.sitDays, level: memory.level)
        guard sit.kind != "walk", step > (memory.pathShown ?? -1) else { return afterPractice() }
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
        let work = ReminderPlanner.openedWork
        ReminderPlanner.openedWork = nil
        ReminderPlanner.openedAway = false
        ReminderPlanner.openedInUse = false
        // 座っている人と、久しぶりに帰ってきた人を、鐘の文で中断しない。
        if case .sit = act { return }
        if case .tasteSit = act { return }
        if act == .tasteAfter || act == .back { return }
        if act == .backBreath { return }
        noticed = false
        // 離れていた人は、どの日でも「おかえり」で迎える。
        if away {
            sitsAfterReturn = work == .minute
            act = .back
            return
        }
        // つらくなりやすい時刻の知らせは、つらい時の話から始める。
        if work == .hard {
            act = .hard
            return
        }
        // AIの長老が考えた鐘は、押したら、そのまま話が始まる。
        if let plan = ElderPath.planned(record.memory, on: ElderRecord.dayKey(), lang: L10n.lang), plan.bells.contains(where: { $0.text == word }) {
            act = .told(plan)
            return
        }
        let key = ElderScript.pushed(word)
        if key?.hasPrefix("nudge.") == true {
            act = .deed
            return
        }
        // 「昨日の席が、あいているよ」を押したら、ホームで止まらず、座る画面へ。今日もう座った人は、ホームで迎える。
        if key?.hasPrefix("seat") == true, record.today.minutes == 0 {
            start(plan())
            return
        }
        if key == "last" || ElderLastCall.has(word) {
            act = .lastBreath
            return
        }
        // 朝の鐘は、今日の説法の最初の一行。押したら、そのまま話が始まる。
        let name = ElderPath.sermon(record.memory)
        if record.memory.sermonDay != ElderRecord.dayKey(), ElderScript.notice("sermon.\(name).1")?.text == word {
            act = .sermon(name)
            return
        }
        // 題で「歩こう」「1分すわろう」と言ったら、そのワークを始める。今日の分がすんだ夜は、問いだけ。
        switch work {
        case .walk: return start(walk)
        case .sit where record.today.minutes == 0: return start(plan())
        case .minute where !record.progress.practice.doneToday: return sitOneMinute()
        default: break
        }
        // 「すわろう」と言った知らせは、今日もうすわった人にも、問いではなく、すわる画面を開く。
        if key?.hasPrefix("home.") == true, work == .sit || work == .minute { return start(plan()) }
        // 昼の気づきと夜の問いは、ホームで止めず、その問いを始める。夜の問いと、使っている時に鳴った鐘は、押したことが答え。
        act = .asked(.init(key: key, word: word, answered: key?.hasPrefix("recall.") == true || (inUse && key?.hasPrefix("bell.") == true)))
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
        guard act == nil, !showMenu, !showPlans, !plansAfterMenu, memory.timesDay != today,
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
        guard act == nil, !showMenu, !showPlans, !plansAfterMenu else { return }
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
            case "long": act = .longTalks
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
            case "guest", "chou", "yoru", "arrows":
                // 同じ日に2つ目の話を聞くと、戒を出さずホームへもどる。写真は、どの話も初めて聞く日として撮る。
                record.remember { $0.sermonDay = nil }
                act = .sermon(scene)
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
        let ko = ["어떤 사람에게 화살이 한 대 박혔습니다.", "그것만으로도 아픈데, 곧 두 번째 화살이 날아와 박힙니다.", "첫 번째 화살은 아픔 그 자체입니다.",
                  "두 번째 화살은 마음이 뒤늦게 덧붙이는 한탄과 슬픔입니다.", "오늘 일하다가 마음이 따끔하면, 숨을 한 번 쉬고 ‘이건 첫 번째 화살이구나’ 하고 가만히 알아차려 보지 않겠어요?"]
        return ElderPlan(teaching: "arrows", source: "SN 36.6", bells: [.init(minute: 1290, text: "")], sermon: L10n.lang == "ja" ? ja : L10n.lang == "ko" ? ko : en,
                         sit: .init(kind: "breath", minutes: 5), model: "")
    }
}
#endif

/// 鐘の問いを、長老がもう一度声で聞く。「いま、気づいた」で一つ数え、その問いに合う返事をする。
private struct ElderAskedView: View {
    let question: ElderRoomView.Question
    let onMenu: () -> Void
    /// 一つ数えて、返事の番号を返す。
    let onNotice: () -> String
    let onDone: () -> Void
    @State private var reply: String?

    private var opening: (id: String, text: String) {
        // 毎日のひとことは、録音があれば、その番号（word.◯◯）の声で言う。
        if question.key == nil, let daily = DailyWord.all.first(where: { $0.text == question.word }) { return ("word." + daily.id, question.word) }
        return ElderScript.opening(question.key, word: question.word) { ElderVoice.url($0) != nil }
    }

    private var face: String {
        let line = reply.flatMap { ElderScript.lines[$0] } ?? question.key.flatMap { ElderScript.lines[$0] }
        return line.flatMap { $0.face.isEmpty ? nil : $0.face } ?? "happy"
    }

    private func answer() {
        guard reply == nil else { return }
        reply = onNotice()
    }

    var body: some View {
        ElderStage(face: face, text: reply.map { ElderScript.text($0) } ?? opening.text, speaker: false,
                   joy: reply == nil ? nil : ElderJoy(tile: 0), hopsIn: true) {
            ElderStartBar(onMenu: onMenu)
        } footer: {
            if reply == nil {
                Button(ui("aware"), action: answer).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-asked-aware")
            } else {
                Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-asked-next")
            }
        }
        .onAppear { if question.answered { answer() } }
        .task(id: reply) {
            // 開いた瞬間に声が出て驚かせないよう、一呼吸おく。
            try? await Task.sleep(nanoseconds: 600_000_000)
            guard !Task.isCancelled else { return }
            if let reply { ElderVoice.shared.say(reply) } else { ElderVoice.shared.say(opening.id, text: opening.text) }
        }
    }
}

/// 朝の説法。話の終わりに、今日の戒を一つ、声で渡す。
private struct SermonView: View {
    @ObservedObject var record: ElderRecord
    let name: String?
    /// AIの長老が考えた話。
    let made: ElderPlan?
    /// 声が届かなかった時に、代わりに話す録音のある話。
    @State private var spare: String?
    /// 話のあとに渡す、今日の戒。聞き終えた時に決めて、変えない。
    @State private var minding: String?
    let onSit: () -> Void
    let onDone: () -> Void

    private func heard() {
        let key = ElderRecord.dayKey()
        guard record.memory.sermonDay != key else { return }
        record.remember { $0.heard(spare ?? name, spare == nil ? made : nil, on: key) }
        ElderRecord.practised(.sermon)
    }

    var body: some View {
        let name = spare ?? self.name
        let made = spare == nil ? self.made : nil
        let said = made?.sermon ?? []
        let lines = name.map { ElderScript.ids("sermon." + $0) } ?? said.indices.map { "plan.\($0 + 1)" }
        if let minding {
            ElderStage(face: ElderScript.lines["precept." + minding]?.face ?? "happy", text: ElderScript.text("precept." + minding),
                       note: ElderScript.lines["precept." + minding]?.ref, tag: ui("mindtoday")) {
                Button(ui("gotit"), action: onSit).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-mind-ok")
            }
            .task { ElderVoice.shared.say("precept." + minding) }
        } else {
            ElderTalk(ids: lines, said: said, planID: made?.planId, onSilent: { spare = ElderPath.sermon(record.memory) }, source: made.map { DailyWord.source(of: $0.source) } ?? "", glasses: name == "glass" ? glasses : [], button: ui("next"), onDone: {
                // もう今日の話を聞いた人が聞き直した時は、そのままホームへ。
                guard record.memory.sermonDay != ElderRecord.dayKey() else { return onDone() }
                let precept = ElderPath.precept(for: name, teaching: made?.teaching, heard: record.memory.sermonsHeard, hard: record.memory.hardPrecept)
                heard()
                minding = precept
            }, flows: true, carries: made == nil)
        }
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
        L10n.t6(ko: "수행한 날, 모두 \(days)일", ja: "修行した日、合計\(days)日", en: "\(dayCount(days)) of practice in all", es: "\(dayCount(days)) de práctica en total",
                fr: "\(dayCount(days)) de pratique en tout", de: "Insgesamt \(dayCount(days)) geübt", ptBR: "\(dayCount(days)) de prática no total")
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
