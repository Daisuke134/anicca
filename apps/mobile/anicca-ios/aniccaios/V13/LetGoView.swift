import RevenueCat
import StoreKit
import SwiftUI
import UIKit

/// Keeps the course on this device, per person, and removes it together with the rest of their local answers.
@MainActor
final class LetGoStore: ObservableObject {
    @Published private(set) var progress = LetGoCourse.Progress()
    private let key: String?
    private let defaults: UserDefaults

    init(owner: String? = ClingingSurvey.currentOwner, defaults: UserDefaults = .standard) {
        key = owner.map { $0 + ".letGo" }
        self.defaults = defaults
        if let key, let data = defaults.data(forKey: key),
           let saved = try? JSONDecoder().decode(LetGoCourse.Progress.self, from: data) {
            progress = saved
        }
    }

    func update(_ change: (inout LetGoCourse.Progress) -> Void) {
        change(&progress)
        guard let key, let data = try? JSONEncoder().encode(progress) else { return }
        defaults.set(data, forKey: key)
    }
}

/// One payment, no renewal. The price always comes from the App Store.
/// Apple's own record decides whether the rest is open, so a person who paid is never locked out by our server.
@MainActor
final class LetGoPurchase: ObservableObject {
    static let productID = "ai.anicca.letgo14"
    /// Granted by us in RevenueCat, free of charge, to people who write that they cannot pay.
    static let freeEntitlement = "letgo14"
    @Published private(set) var product: StoreProduct?
    @Published private(set) var unlocked = false
    @Published private(set) var busy = false
    @Published private(set) var failed = false

    func load() async {
        guard Purchases.isConfigured else { return }
        product = await Purchases.shared.products([Self.productID]).first
        await refresh(try? await Purchases.shared.customerInfo())
    }

    func buy() async {
        guard let product, !busy else { return }
        busy = true; failed = false
        defer { busy = false }
        do {
            let result = try await Purchases.shared.purchase(product: product)
            if !result.userCancelled { await refresh(result.customerInfo) }
        } catch let error as RevenueCat.ErrorCode where error == .purchaseCancelledError {
            // A no is a no: nothing else is offered.
        } catch {
            await refresh(nil)
            failed = !unlocked
        }
    }

    func restore() async {
        guard !busy else { return }
        busy = true; failed = false
        defer { busy = false }
        await refresh(try? await Purchases.shared.restorePurchases())
        failed = !unlocked
    }

    private func refresh(_ info: CustomerInfo?) async {
        if info?.entitlements.active[Self.freeEntitlement] != nil { unlocked = true; return }
        for await result in StoreKit.Transaction.currentEntitlements {
            if case .verified(let transaction) = result, transaction.productID == Self.productID,
               transaction.revocationDate == nil { unlocked = true; return }
        }
        unlocked = false
    }

    /// The person writes to us; the ID lets us open the rest for them without asking anything else.
    static var freeRequest: URL? {
        var mail = URLComponents()
        mail.scheme = "mailto"
        mail.path = "anicca-agent@inkboxmail.com"
        mail.queryItems = [
            .init(name: "subject", value: "14 days of letting go"),
            .init(name: "body", value: "ID: " + (Purchases.isConfigured ? Purchases.shared.appUserID : "-")),
        ]
        return mail.url
    }
}

struct LetGoView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var store = LetGoStore()
    @StateObject private var purchase = LetGoPurchase()
    @State private var days: [LetGoCourse.Day] = []
    @State private var today = LetGoCourse.today()
    @State private var trouble = 5.0
    @State private var note = ""
    @State private var endsAt: Date?
    @State private var secondsLeft: Int?
    @State private var want: String?
    @State private var production = false
    /// The answer just given, until the person shares it or closes the screen.
    @State private var unshared: (day: Int, feeling: LetGoCourse.Feeling, permission: DecisionRecorder.SurveyPermission)?

    private let clock = Timer.publish(every: 1, on: .main, in: .common).autoconnect()

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s5) { content }
                    .padding(AstryxTokens.space.s5)
                    .frame(maxWidth: 620, alignment: .leading)
                    .frame(maxWidth: .infinity)
            }
            .background(AstryxTokens.color.backgroundBody)
            .font(AstryxTokens.font.body)
            .foregroundStyle(AstryxTokens.color.textPrimary)
            .tint(AstryxTokens.color.textAccent)
            .navigationTitle(L10n.t("手放す14日", "14 days of letting go"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button(L10n.t("閉じる", "Done")) { dismiss() }.accessibilityIdentifier("let-go-close")
                }
            }
        }
        .accessibilityIdentifier("let-go")
        .task {
            days = (try? LetGoCourse.load()) ?? []
            production = await DecisionRecorder.verifiedProduction()
            await purchase.load()
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active { today = LetGoCourse.today() }
        }
        .onReceive(clock) { _ in
            guard let endsAt else { return }
            secondsLeft = max(0, Int(endsAt.timeIntervalSinceNow.rounded(.up)))
        }
        .onChange(of: endsAt) { UIApplication.shared.isIdleTimerDisabled = $0 != nil }
        .onDisappear { UIApplication.shared.isIdleTimerDisabled = false }
        .onReceive(AppState.shared.$authStatus.removeDuplicates().dropFirst()) { _ in dismiss() }
    }

    @ViewBuilder private var content: some View {
        if let checkpoint = LetGoCourse.dueCheckpoint(store.progress, today: today) {
            checkIn(checkpoint)
        } else if LetGoCourse.shouldSuggestPause(store.progress), store.progress.finished[14] == nil {
            pause
        } else if let number = LetGoCourse.current(store.progress, today: today) {
            if LetGoCourse.isOpen(number, unlocked: purchase.unlocked) {
                practice(number)
            } else {
                offer
            }
        } else {
            resting
        }
    }

    // MARK: Check-in

    private func checkIn(_ checkpoint: Int) -> some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s5) {
            if checkpoint == 0 {
                Text(L10n.t("心配や後悔が、頭の中でくり返して止まらない人のための14日です。1日5分。休んだ日があっても、続きから始められます。",
                            "14 days for a mind that keeps replaying worries or regrets. Five minutes a day. If you miss a day, you simply carry on."))
            }
            Text(L10n.t("この24時間、同じ考えのくり返しに、どのくらい困りましたか", "Over the last 24 hours, how much did repeating thoughts trouble you?"))
                .font(AstryxTokens.font.heading3)
            Text("\(Int(trouble))").font(AstryxTokens.font.display).frame(maxWidth: .infinity)
            Slider(value: $trouble, in: 0...10, step: 1) { Text(L10n.t("困った度合い", "How much trouble")) }
                .accessibilityIdentifier("let-go-trouble")
            HStack {
                Text(L10n.t("0 まったく", "0 Not at all")); Spacer(); Text(L10n.t("10 とても", "10 Very much"))
            }
            .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
            Text(L10n.t("答えはこの端末だけに残ります。", "Your answer stays on this device."))
                .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
            Button(L10n.t("答える", "Answer")) {
                store.update { LetGoCourse.record(trouble: Int(trouble), at: checkpoint, in: &$0) }
            }
            .buttonStyle(AstryxButtonStyle(variant: .primary))
            .accessibilityIdentifier("let-go-answer")
        }
    }

    // MARK: One day

    @ViewBuilder private func practice(_ number: Int) -> some View {
        if let day = days.first(where: { $0.day == number }), let copy = day.copy(L10n.lang) {
            VStack(alignment: .leading, spacing: AstryxTokens.space.s5) {
                Text(L10n.t("\(number)日目 / 14", "Day \(number) of 14")).font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
                Text(copy.title).font(AstryxTokens.font.heading2).foregroundStyle(AstryxTokens.color.heading).accessibilityAddTraits(.isHeader)
                Text(copy.meaning)
                Text(L10n.t("もとにした経: \(day.ref)（アニッチャの要約）", "Based on \(day.ref), in Anicca’s own words"))
                    .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
                VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
                    Text(copy.practice)
                    if let left = secondsLeft {
                        Text(left == 0 ? L10n.t("5分たちました", "Five minutes have passed") : String(format: "%d:%02d", left / 60, left % 60))
                            .font(AstryxTokens.font.heading1.monospacedDigit()).frame(maxWidth: .infinity)
                    } else {
                        Button(L10n.t("5分はじめる", "Start 5 minutes")) {
                            secondsLeft = day.minutes * 60
                            endsAt = Date().addingTimeInterval(Double(day.minutes * 60))
                        }
                            .buttonStyle(AstryxButtonStyle(variant: .primary))
                            .accessibilityIdentifier("let-go-start")
                    }
                }
                .astryxCard()
                Text(copy.question).font(AstryxTokens.font.heading4)
                TextField(L10n.t("書かなくてもかまいません", "Optional"), text: $note, axis: .vertical)
                    .lineLimit(2...5).textFieldStyle(.plain).astryxField()
                    .accessibilityIdentifier("let-go-note")
                Text(L10n.t("終えてみて、いまは", "How is it now?")).font(AstryxTokens.font.heading4)
                HStack(spacing: AstryxTokens.space.s2) {
                    feeling(.lighter, L10n.t("軽い", "Lighter"), number)
                    feeling(.same, L10n.t("同じ", "The same"), number)
                    feeling(.heavier, L10n.t("重い", "Heavier"), number)
                }
            }
        } else {
            Text(L10n.t("読み込めませんでした。閉じて、もう一度開いてください。", "This could not be loaded. Close it and open it again."))
        }
    }

    private func feeling(_ value: LetGoCourse.Feeling, _ label: String, _ number: Int) -> some View {
        Button {
            let written = note.trimmingCharacters(in: .whitespacesAndNewlines)
            today = LetGoCourse.today()
            store.update {
                if !written.isEmpty { $0.notes[number] = written }
                LetGoCourse.finish(number, feeling: value, today: today, in: &$0)
            }
            V13Analytics.letGoDayFinished(number)
            unshared = production ? DecisionRecorder.shared.surveyPermission.map { (number, value, $0) } : nil
            note = ""; secondsLeft = nil; endsAt = nil
        } label: {
            Text(label)
        }
        .buttonStyle(AstryxSelectableStyle(isSelected: false))
        .accessibilityIdentifier("let-go-feeling-\(value.rawValue)")
    }

    // MARK: After a day

    private var resting: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
            let done = store.progress.finished.count
            Text(done >= LetGoCourse.length ? L10n.t("14日、おつかれさまでした", "You finished the 14 days")
                                            : L10n.t("今日はここまで", "That is all for today"))
                .font(AstryxTokens.font.heading2).foregroundStyle(AstryxTokens.color.heading)
            if done >= LetGoCourse.length {
                if let change = LetGoCourse.change(store.progress, at: store.progress.trouble[28] == nil ? 14 : 28),
                   let before = store.progress.trouble[0] {
                    Text(L10n.t("困った度合いは、始める前が\(before)、いまは\(before + change)です。",
                                "Trouble from repeating thoughts was \(before) before you started and is \(before + change) now."))
                    Text(L10n.t("この変化が14日のおかげかどうかは、これだけでは分かりません。", "This alone cannot tell you whether the 14 days made the difference."))
                        .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
                }
                Text(L10n.t("役に立った練習を一つだけ、持っていってください。", "Take the one practice that helped, and leave the rest."))
            } else {
                Text(L10n.t("続きは、次に来られる日に。間があいても、続きから始められます。", "Carry on whenever you next can. A gap changes nothing."))
            }
            if let answer = unshared {
                Text(L10n.t("よければ、いまの答えを研究に送れます。送るのは、何日目か、軽い・同じ・重いのどれか、時刻、分析用IDと端末情報だけです。書いた言葉は送りません。Mixpanelに保存されます。",
                            "If you like, you can share this answer for our research. It sends the day number, lighter, same or heavier, the time, an analytics ID and device details. What you wrote is not sent. It is stored in Mixpanel."))
                    .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
                Button(L10n.t("この答えを送る", "Share this answer")) {
                    V13Analytics.letGoBenefitShared(day: answer.day, score: answer.feeling.benefitScore, permission: answer.permission)
                    unshared = nil
                }
                .buttonStyle(AstryxButtonStyle())
                .accessibilityIdentifier("let-go-share")
            }
        }
        .accessibilityIdentifier("let-go-resting")
    }

    private var pause: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
            Text(L10n.t("少し休みませんか", "Shall we pause for a while?")).font(AstryxTokens.font.heading2).foregroundStyle(AstryxTokens.color.heading)
            Text(L10n.t("2日続けて重くなったようです。この練習が、いまは合わないのかもしれません。やめても、何も失いません。",
                        "It felt heavier two days in a row. This practice may not suit you right now. You lose nothing by stopping."))
            Text(L10n.t("つらさが続くときは、身近な人や専門の窓口に話してください。", "If it stays hard, please talk to someone close to you or to a support line."))
            if let help = URL(string: "https://findahelpline.com") {
                Link(L10n.t("相談できる窓口をさがす", "Find a support line"), destination: help)
                    .accessibilityIdentifier("let-go-help")
            }
            Button(L10n.t("休む", "Pause")) { dismiss() }
                .buttonStyle(AstryxButtonStyle(variant: .primary))
            Button(L10n.t("それでも続ける", "Continue anyway")) {
                store.update { progress in
                    if let last = progress.feelings.keys.max() { progress.feelings[last] = nil }
                }
            }
            .buttonStyle(AstryxButtonStyle(variant: .ghost))
        }
        .accessibilityIdentifier("let-go-pause")
    }

    // MARK: Days 4 to 14

    private var offer: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
            Text(L10n.t("最初の3日が終わりました", "You finished the first three days")).font(AstryxTokens.font.heading2).foregroundStyle(AstryxTokens.color.heading)
            Text(L10n.t("続きは11日分です。そのままにする、手放す、やさしくする、と進み、14日目で終わります。",
                        "There are 11 more: letting it be, letting go, and kindness. It ends on day 14."))
            if want == nil {
                Text(L10n.t("続きで、いちばん欲しいものは？（答えなくてもかまいません）", "What would you want most from the rest? (Optional)")).font(AstryxTokens.font.heading4)
                ForEach(Self.wants, id: \.0) { id, label in
                    Button(label) { want = id; V13Analytics.letGoWant(id) }
                        .buttonStyle(AstryxSelectableStyle(isSelected: false))
                        .accessibilityIdentifier("let-go-want-\(id)")
                }
            }
            if let product = purchase.product {
                Button {
                    Task { await purchase.buy() }
                } label: {
                    Text(L10n.t("続きを買う \(product.localizedPriceString)", "Get the rest for \(product.localizedPriceString)"))
                }
                .buttonStyle(AstryxButtonStyle(variant: .primary)).disabled(purchase.busy)
                .accessibilityIdentifier("let-go-buy")
                Text(L10n.t("1回だけの支払いです。自動更新はありません。", "One payment. It does not renew."))
                    .font(AstryxTokens.font.supporting).foregroundStyle(AstryxTokens.color.textSecondary)
            }
            if purchase.failed {
                Text(L10n.t("うまくいきませんでした。お支払いが済んでいれば「購入を復元」で戻せます。", "That did not go through. If you were charged, use Restore purchase."))
                    .font(AstryxTokens.font.supporting)
            }
            if let mail = LetGoPurchase.freeRequest {
                Link(L10n.t("払うのが難しいときは、連絡してください。無料で渡します", "If you cannot pay, write to us and it is free"), destination: mail)
                    .font(AstryxTokens.font.supporting)
                    .accessibilityIdentifier("let-go-free")
            }
            Button(L10n.t("購入を復元", "Restore purchase")) { Task { await purchase.restore() } }
                .buttonStyle(AstryxButtonStyle(variant: .ghost)).disabled(purchase.busy)
            Button(L10n.t("今はやめておく", "Not now")) { dismiss() }
                .buttonStyle(AstryxButtonStyle())
                .accessibilityIdentifier("let-go-not-now")
        }
    }

    /// Tests our guess about why people stopped paying: did they miss an end, a visible change, or more chat?
    private static var wants: [(String, String)] {
        [("an_end", L10n.t("終わりがあること", "That it has an end")),
         ("visible_change", L10n.t("自分の変化が見えること", "Seeing how I change")),
         ("more_chat", L10n.t("アニッチャともっと話せること", "Talking with Anicca more")),
         ("nothing", L10n.t("特にない", "Nothing in particular"))]
    }
}
