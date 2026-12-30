import RevenueCat
import SwiftUI
import UserNotifications

/// 深い修行の案内: 入口（ためす・無料のまま）→ 無料との表 → 終わる前に知らせる日 → 値段。
/// 順番は Duolingo と同じ。どこで閉じても、無料のまま続けられる。
enum PaywallIntro {
    static let noticeKey = "paywall_notice_days"
    /// 終わる何日前に知らせるか。知らせる日の画面で、2日前か3日前を選べる。
    static var noticeDays: Int { UserDefaults.standard.integer(forKey: noticeKey) == 3 ? 3 : 2 }

    /// 見本と同じ「七日間」。日数はストアから来るので、ここでは読み方だけを決める。
    static func spelled(_ days: Int) -> String {
        guard L10n.lang == "ja" else { return "\(days)" }
        let f = NumberFormatter()
        f.locale = Locale(identifier: "ja_JP")
        f.numberStyle = .spellOut
        return f.string(from: days as NSNumber) ?? "\(days)"
    }

    static func inDays(_ days: Int) -> String {
        L10n.t6(ko: "\(days)일 후", ja: "\(days)日後", en: "In \(days) days", es: "En \(days) días", fr: "Dans \(days) jours", de: "In \(days) Tagen", ptBR: "Em \(days) dias")
    }

    /// ストアが実際にこの人へ出す無料期間の日数。出ない人、確かめられない人には nil。日数をコードに書かない。
    @MainActor static func trialDays(in offering: Offering?) async -> Int? {
        guard SubscriptionManager.shared.isConfigured else { return nil }
        let packages = [offering?.annual].compactMap { $0 } + (offering?.availablePackages ?? [])
        for package in packages {
            guard let offer = package.storeProduct.introductoryDiscount, offer.paymentMode == .freeTrial else { continue }
            let id = package.storeProduct.productIdentifier
            guard await Purchases.shared.checkTrialOrIntroDiscountEligibility(productIdentifiers: [id])[id]?.status == .eligible else { continue }
            switch offer.subscriptionPeriod.unit {
            case .day: return offer.subscriptionPeriod.value
            case .week: return offer.subscriptionPeriod.value * 7
            case .month: return offer.subscriptionPeriod.value * 30
            case .year: return offer.subscriptionPeriod.value * 365
            }
        }
        return nil
    }
}

/// 購入した契約の期限から、アプリ内の案内とローカル通知の予定を決める。
@MainActor
enum RenewalNotice {
    static let id = "paywall-trial-reminder"
    private enum Saved {
        static let end = "v13.renewal.end", ask = "v13.renewal.ask", trial = "v13.renewal.trial", answered = "v13.renewal.answered"
    }

    /// 知らせた日から期限までの間に開いた人へ、一度だけ聞く。true は無料の日の終わり、false は一年の更新。
    static func due(now: Date = Date(), in store: UserDefaults = .standard) -> Bool? {
        guard let end = store.object(forKey: Saved.end) as? Date, let ask = store.object(forKey: Saved.ask) as? Date,
              ask <= now, now < end, store.object(forKey: Saved.answered) as? Date != end else { return nil }
        return store.bool(forKey: Saved.trial)
    }

    /// 更新案内の予定日は、通知前の朝も回答後も振り返りを出さない。
    static func scheduledToday(now: Date = Date(), in store: UserDefaults = .standard) -> Bool {
        guard let end = store.object(forKey: Saved.end) as? Date, let ask = store.object(forKey: Saved.ask) as? Date,
              ask < end, now < end else { return false }
        return Calendar.current.isDate(ask, inSameDayAs: now)
    }

    static func answered(in store: UserDefaults = .standard) {
        store.set(store.object(forKey: Saved.end) as? Date, forKey: Saved.answered)
    }

    /// 知らせを組んだ期限が、この期限と同じか。
    static func isSet(for end: Date, in store: UserDefaults = .standard) -> Bool {
        (store.object(forKey: Saved.end) as? Date) == end
    }

    // 購入直後の確認用。同じ通知IDを使い回すため、直前の登録と区別する。
    private static var registration: (token: String, accepted: Bool)?

    static func update(_ info: CustomerInfo) {
        registration = nil
        let center = UNUserNotificationCenter.current()
        center.removePendingNotificationRequests(withIdentifiers: [id])
        let store = UserDefaults.standard
        store.removeObject(forKey: Saved.end)
        // 始まりの1枚と同じ契約だけを見る。ほかの権利の期限で知らせない。
        guard let plan = info.entitlements[AppConfig.revenueCatEntitlementId], plan.isActiveInCurrentEnvironment, plan.willRenew, let end = plan.expirationDate else { return }
        let trial = plan.periodType == .trial
        let yearly = (plan.latestPurchaseDate.map { end.timeIntervalSince($0) } ?? 0) > 300 * 86_400
        guard trial || yearly else { return }
        let calendar = Calendar.current
        guard let fire = fires(end: end, trial: trial) else { return }
        store.set(end, forKey: Saved.end)
        store.set(fire, forKey: Saved.ask)
        store.set(trial, forKey: Saved.trial)
        guard fire > Date() else { return }
        let content = UNMutableNotificationContent()
        content.title = L10n.t("アニッチャ", "Anicca", ko: "아니짜")
        content.body = ElderScript.notice(trial ? "offer.ending" : "offer.renew")?.text ?? ""
        content.sound = ReminderPlanner.bellSound
        let trigger = UNCalendarNotificationTrigger(
            dateMatching: calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire), repeats: false)
        let token = UUID().uuidString
        content.userInfo["renewalRequest"] = token
        registration = (token, false)
        center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger)) { error in
            Task { @MainActor in
                guard registration?.token == token else { return }
                registration?.accepted = error == nil
            }
        }
    }

    static func requestPermission() async {
        if !(await NotificationScheduler.shared.requestAuthorizationIfNeeded()) {
            registration = nil
        }
    }

    /// アプリ内の案内予定だけでは、通知の登録成功とは判定しない。
    static func registered(for end: Date) async -> Bool {
        let center = UNUserNotificationCenter.current()
        // 買った直後は、登録が少し遅れて終わる。
        for _ in 0..<6 {
            let status = await center.notificationSettings().authorizationStatus
            guard [.authorized, .provisional, .ephemeral].contains(status) else { return false }
            let pending = await center.pendingNotificationRequests()
            guard !Task.isCancelled else { return false }
            if let registration, registration.accepted, isSet(for: end),
               UserDefaults.standard.bool(forKey: Saved.trial),
               let fire = fires(end: end, trial: true), fire > Date(),
               pending.contains(where: {
                   $0.identifier == id && $0.content.userInfo["renewalRequest"] as? String == registration.token
                       && ($0.trigger as? UNCalendarNotificationTrigger)?.nextTriggerDate() == fire
               }) { return true }
            guard (try? await Task.sleep(nanoseconds: 500_000_000)) != nil else { return false }
        }
        return false
    }

    static func fires(end: Date, trial: Bool) -> Date? {
        let calendar = Calendar.current
        return calendar.date(byAdding: .day, value: trial ? -PaywallIntro.noticeDays : -7, to: end)
            .flatMap { calendar.date(bySettingHour: 7, minute: 10, second: 0, of: $0) }
    }
}

/// 有料の案内4枚だけの色と形。見本「長老と歩く道」の値と同じ（2026-12-26 成田さん「これが正しい」）。
enum PaywallLook {
    // astryx-exception: the green of the price screens in the sample the owner approved on 2026-12-26
    static let ground = Color(red: 0.106, green: 0.231, blue: 0.169)
    // astryx-exception: the light gold of the same approved sample
    static let glow = Color(red: 0.969, green: 0.812, blue: 0.525)
    // astryx-exception: the lower edge of the white "stay free" button in the same sample
    static let snowEdge = Color(red: 0.725, green: 0.702, blue: 0.651)
    static let card = ElderInk.words.opacity(0.12)
    static let rule = ElderInk.words.opacity(0.18)
}

/// すすむ＝灯りの色、無料のまま＝白。大きさは同じ。
struct PaywallButtonStyle: ButtonStyle {
    var free = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    // RevenueCat にも Configuration があるので、SwiftUI の方を名指しする。
    func makeBody(configuration: ButtonStyleConfiguration) -> some View {
        let down = configuration.isPressed && !reduceMotion
        configuration.label
            .font(ElderFont.label)
            .multilineTextAlignment(.center)
            .foregroundStyle(ElderInk.onLamp)
            .padding(.horizontal, AstryxTokens.space.s4)
            .padding(.vertical, AstryxTokens.space.s3)
            .frame(maxWidth: .infinity, minHeight: 52)
            .background(Capsule().fill(free ? ElderInk.words : ElderInk.lamp))
            .offset(y: down ? 4 : 0)
            .background(Capsule().fill(free ? PaywallLook.snowEdge : ElderInk.lampEdge).offset(y: 5))
            .contentShape(Capsule())
            .animation(reduceMotion ? nil : .easeOut(duration: AstryxTokens.duration.fast), value: configuration.isPressed)
    }
}

/// 4枚に共通の並び: 絵、題、中身、長老の言葉、すすむ、無料のまま。
struct PaywallPage<Picture: View, Content: View, Extra: View>: View {
    let title: String
    var words = ""
    let go: String
    let goID: String
    var freeID = ""
    let onGo: () -> Void
    /// 買ったあとの1枚には、「無料のまま」がない。
    var onFree: (() -> Void)?
    @ViewBuilder var picture: Picture
    @ViewBuilder var content: Content
    @ViewBuilder var extra: Extra

    var body: some View {
        ScrollView {
            VStack(spacing: AstryxTokens.space.s4) {
                picture
                Text(title)
                    .font(ElderFont.title)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityAddTraits(.isHeader)
                content
                if !words.isEmpty {
                    Text(words)
                        .font(ElderFont.label)
                        .multilineTextAlignment(.center)
                        .lineSpacing(AstryxTokens.space.s1_5)
                        .fixedSize(horizontal: false, vertical: true)
                }
                VStack(spacing: AstryxTokens.space.s4) {
                    Button(go, action: onGo).buttonStyle(PaywallButtonStyle()).accessibilityIdentifier(goID)
                    if let onFree {
                        Button(ui("d.free"), action: onFree).buttonStyle(PaywallButtonStyle(free: true)).accessibilityIdentifier(freeID)
                    }
                }
                .padding(.top, AstryxTokens.space.s1)
                extra
            }
            .padding(.horizontal, AstryxTokens.space.s5)
            .padding(.top, AstryxTokens.space.s12)
            .padding(.bottom, AstryxTokens.space.s6)
        }
        .foregroundStyle(ElderInk.words)
        .background(PaywallLook.ground.ignoresSafeArea())
        .environment(\.colorScheme, .dark)
        .onDisappear { ElderVoice.shared.hush() }
    }
}

struct PaywallEntryStepView: View {
    /// ストアがこの人に出す無料の日数。ない人には、無料と言わない。
    let trialDays: Int?
    let onPremium: () -> Void
    let onFree: () -> Void

    private var line: String { trialDays == nil ? "offer.plan" : "offer.first" }
    private var go: String {
        guard let trialDays else { return ui("d.try") }
        let d = PaywallIntro.spelled(trialDays)
        return L10n.t6(ko: "\(d)일 무료로 해 보기", ja: "\(d)日間、無料でためす", en: "Try \(d) days free", es: "Probar \(d) días gratis",
                       fr: "Essayer \(d) jours gratuits", de: "\(d) Tage kostenlos testen", ptBR: "Testar \(d) dias grátis")
    }

    var body: some View {
        PaywallPage(title: ui("d.begin"), words: ElderScript.text(line), go: go, goID: "paywall-entry-continue",
                    freeID: "paywall-entry-free", onGo: onPremium, onFree: onFree) {
            ElderFace(face: "excited").frame(width: 170, height: 200)
        } content: { EmptyView() } extra: { EmptyView() }
        .task(id: line) {
            try? await Task.sleep(nanoseconds: 1_200_000_000)
            if !Task.isCancelled { ElderVoice.shared.say(line) }
        }
    }
}

struct PaywallCompareStepView: View {
    let next: () -> Void
    let onFree: () -> Void

    /// アプリに本当にある違いだけを書く。
    private var rows: [(String, String, String)] {
        [("", ui("d.colfree"), ui("d.coldeep")), (ui("d.r1"), "✓", "✓"), (ui("d.r2"), "✓", "✓"),
         (ui("d.r3"), ui("d.r3f"), ui("d.r3d"))]
    }

    var body: some View {
        PaywallPage(title: ui("d.table"), words: ElderScript.text("offer.compare"), go: ui("goon"), goID: "paywall-compare-continue",
                    freeID: "paywall-compare-free", onGo: next, onFree: onFree) { EmptyView() } content: {
            VStack(spacing: AstryxTokens.space.s0) {
                ForEach(rows, id: \.0) { row in
                    HStack(spacing: AstryxTokens.space.s0) {
                        Text(row.0).frame(maxWidth: .infinity, alignment: .leading)
                        Text(row.1).frame(width: 84)
                        Text(row.2).foregroundStyle(PaywallLook.glow).frame(width: 92).frame(maxHeight: .infinity).background(PaywallLook.card)
                    }
                    .font(ElderFont.small)
                    .multilineTextAlignment(.center)
                    .frame(minHeight: AstryxTokens.size.touch)
                    .fixedSize(horizontal: false, vertical: true)
                    .overlay(alignment: .bottom) { PaywallLook.rule.frame(height: 1) }
                    .accessibilityElement(children: .combine)
                }
            }
        } extra: { EmptyView() }
        .task { ElderVoice.shared.say("offer.compare") }
    }
}

struct PaywallReminderStepView: View {
    let trialDays: Int
    let next: () -> Void
    let onFree: () -> Void
    @AppStorage(PaywallIntro.noticeKey) private var chosen = 2

    private var notice: Int { chosen == 3 ? 3 : 2 }

    var body: some View {
        PaywallPage(title: ui("d.remind"), words: ui("d.permission"), go: ui("d.price"), goID: "paywall-reminder-continue",
                    freeID: "paywall-reminder-free", onGo: {
            Task {
                await RenewalNotice.requestPermission()
                next()
            }
        }, onFree: onFree) { EmptyView() } content: {
            VStack(spacing: AstryxTokens.space.s2) {
                PaywallDayRow(day: ui("d.today"), detail: ui("d.todaysub"))
                if trialDays > notice { PaywallDayRow(day: PaywallIntro.inDays(trialDays - notice), detail: ui("d.tell"), lit: true) }
                PaywallDayRow(day: PaywallIntro.inDays(trialDays), detail: ui("d.paid"))
            }
        } extra: {
            if trialDays > 3 {
                Button { chosen = notice == 2 ? 3 : 2 } label: {
                    Text(notice == 2
                         ? L10n.t6(ko: "3일 전이 좋아요", ja: "3日前がいい", en: "Make it 3 days before", es: "Mejor 3 días antes", fr: "Plutôt 3 jours avant", de: "Lieber 3 Tage vorher", ptBR: "Prefiro 3 dias antes")
                         : L10n.t6(ko: "2일 전이 좋아요", ja: "2日前がいい", en: "Make it 2 days before", es: "Mejor 2 días antes", fr: "Plutôt 2 jours avant", de: "Lieber 2 Tage vorher", ptBR: "Prefiro 2 dias antes"))
                        .underline()
                        .font(ElderFont.small)
                        .foregroundStyle(PaywallLook.glow)
                        .frame(minHeight: AstryxTokens.size.touch)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("paywall-reminder-days")
            }
        }
        // 旧録音は配信を確約するため使わない。VoiceOver には表示と同じ文を渡す。
        .task { ElderVoice.shared.say("ui.d.permission") }
    }
}

/// いつ、何が起きるか、の1行。
struct PaywallDayRow: View {
    let day: String
    let detail: String
    var lit = false

    var body: some View {
        HStack(spacing: AstryxTokens.space.s2) {
            Text(day).foregroundStyle(lit ? ElderInk.onLamp : PaywallLook.glow).frame(width: 86, alignment: .leading)
            Text(detail).frame(maxWidth: .infinity, alignment: .leading)
        }
        .font(ElderFont.small)
        .foregroundStyle(lit ? ElderInk.onLamp : ElderInk.words)
        .fixedSize(horizontal: false, vertical: true)
        .padding(AstryxTokens.space.s3)
        .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.container).fill(lit ? ElderInk.lamp : PaywallLook.card))
        .accessibilityElement(children: .combine)
    }
}

/// お試しが始まった直後の1枚。いつ何が起きるかを、本当の期限の日付で見せる。
struct PaywallBegunStepView: View {
    struct Trial: Equatable {
        let start: Date
        let end: Date

        init(start: Date, end: Date) { self.start = start; self.end = end }

        init?(_ info: CustomerInfo) {
            // 更新を止めてある人に「ここから有料」と言わない。
            guard let plan = info.entitlements[AppConfig.revenueCatEntitlementId], plan.isActiveInCurrentEnvironment, plan.willRenew,
                  ElderPath.trialJustBegan(trial: plan.periodType == .trial, bought: plan.latestPurchaseDate, end: plan.expirationDate),
                  let start = plan.latestPurchaseDate, let end = plan.expirationDate else { return nil }
            self.init(start: start, end: end)
        }
    }

    let trial: Trial
    let next: () -> Void
    /// 知らせが登録されたと分かるまで、「知らせる」と約束しない。
    @State private var told = false
    @Environment(\.scenePhase) private var scenePhase

    private func date(_ day: Date) -> String {
        day.formatted(.dateTime.month(.abbreviated).day().locale(Locale(identifier: L10n.lang)))
    }
    private var title: String {
        let days = PaywallIntro.spelled(max(1, Int((trial.end.timeIntervalSince(trial.start) / 86_400).rounded())))
        return L10n.t6(ko: "\(days)일이 시작됐단다", ja: "\(days)日間が、はじまったよ", en: "Your \(days) days have begun", es: "Tus \(days) días han empezado",
                       fr: "Tes \(days) jours ont commencé", de: "Deine \(days) Tage haben begonnen", ptBR: "Seus \(days) dias começaram")
    }

    var body: some View {
        PaywallPage(title: title, go: ui("next"), goID: "paywall-begun-continue", onGo: next) {
            ElderFace(face: "excited").frame(width: 170, height: 200)
        } content: {
            VStack(spacing: AstryxTokens.space.s2) {
                PaywallDayRow(day: ui("d.today"), detail: ui("d.todayPractice"))
                if let ask = RenewalNotice.fires(end: trial.end, trial: true), ask > Date() {
                    PaywallDayRow(day: date(ask), detail: told
                        ? L10n.t6(ko: "곧 끝난다고 내가 알려 줄게", ja: "もうすぐ終わると、わたしが知らせる", en: "I will tell you it is ending soon", es: "Te avisaré de que termina pronto",
                                  fr: "Je te préviendrai que la fin approche", de: "Ich sage dir, dass es bald endet", ptBR: "Vou avisar que está acabando")
                        : L10n.t6(ko: "이날부터 앱을 열면 물어볼게", ja: "この日から、アプリを開いた時に聞く", en: "From this day, I will ask when you open the app",
                                  es: "Desde ese día, te preguntaré al abrir la app", fr: "Dès ce jour, je te demanderai à l’ouverture de l’app",
                                  de: "Ab diesem Tag frage ich, wenn du die App öffnest", ptBR: "A partir desse dia, vou perguntar ao abrir o app"),
                        lit: true)
                }
                PaywallDayRow(day: date(trial.end), detail: L10n.t6(
                    ko: "여기부터 유료. 24시간 전까지 해지하면 요금이 없습니다", ja: "ここから有料。24時間前までに止めれば、お金はかからない", en: "Paid from here. Cancel at least 24 hours before and you pay nothing",
                    es: "Desde aquí se paga. Si cancelas al menos 24 horas antes, no pagas nada", fr: "Payant à partir d’ici. Annule au moins 24 heures avant et tu ne paies rien",
                    de: "Ab hier kostet es. Kündige mindestens 24 Stunden vorher und du zahlst nichts", ptBR: "A partir daqui é pago. Cancele pelo menos 24 horas antes e não paga nada"))
            }
        } extra: { EmptyView() }
        .overlay { ElderJoy() }
        .task { ElderVoice.shared.bell() }
        .task(id: scenePhase) {
            told = false
            guard scenePhase == .active else { return }
            told = await RenewalNotice.registered(for: trial.end)
        }
    }
}
