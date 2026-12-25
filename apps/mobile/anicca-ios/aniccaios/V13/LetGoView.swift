import RevenueCat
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
@MainActor
final class LetGoPurchase: ObservableObject {
    static let productID = "ai.anicca.letgo14"
    @Published private(set) var product: StoreProduct?
    @Published private(set) var unlocked = false
    @Published private(set) var busy = false
    @Published private(set) var failed = false

    func load() async {
        guard Purchases.isConfigured else { return }
        product = await Purchases.shared.products([Self.productID]).first
        if let info = try? await Purchases.shared.customerInfo() { apply(info) }
    }

    func buy() async {
        guard let product, !busy else { return }
        busy = true; failed = false
        defer { busy = false }
        do {
            let result = try await Purchases.shared.purchase(product: product)
            if !result.userCancelled { apply(result.customerInfo) }
        } catch let error as RevenueCat.ErrorCode where error == .purchaseCancelledError {
            // A no is a no: nothing else is offered.
        } catch { failed = true }
    }

    func restore() async {
        guard !busy else { return }
        busy = true; failed = false
        defer { busy = false }
        do { apply(try await Purchases.shared.restorePurchases()) } catch { failed = true }
    }

    private func apply(_ info: CustomerInfo) {
        unlocked = info.nonSubscriptions.contains { $0.productIdentifier == Self.productID }
    }
}

struct LetGoView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var store = LetGoStore()
    @StateObject private var purchase = LetGoPurchase()
    @State private var days: [LetGoCourse.Day] = []
    @State private var today = LetGoCourse.day(Date())
    @State private var trouble = 5.0
    @State private var note = ""
    @State private var endsAt: Date?
    @State private var secondsLeft: Int?
    @State private var want: String?

    private let clock = Timer.publish(every: 1, on: .main, in: .common).autoconnect()

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) { content }
                    .padding(22)
                    .frame(maxWidth: 620, alignment: .leading)
                    .frame(maxWidth: .infinity)
            }
            .background(Theme.bg)
            .foregroundStyle(Theme.ink)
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
            await purchase.load()
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active { today = LetGoCourse.day(Date()) }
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
        VStack(alignment: .leading, spacing: 18) {
            if checkpoint == 0 {
                Text(L10n.t("心配や後悔が、頭の中でくり返して止まらない人のための14日です。1日5分。休んだ日があっても、続きから始められます。",
                            "14 days for a mind that keeps replaying worries or regrets. Five minutes a day. If you miss a day, you simply carry on."))
            }
            Text(L10n.t("この24時間、同じ考えのくり返しに、どのくらい困りましたか", "Over the last 24 hours, how much did repeating thoughts trouble you?"))
                .font(.title3.bold())
            Text("\(Int(trouble))").font(.largeTitle.bold()).frame(maxWidth: .infinity)
            Slider(value: $trouble, in: 0...10, step: 1) { Text(L10n.t("困った度合い", "How much trouble")) }
                .accessibilityIdentifier("let-go-trouble")
            HStack {
                Text(L10n.t("0 まったく", "0 Not at all")); Spacer(); Text(L10n.t("10 とても", "10 Very much"))
            }
            .font(.footnote).foregroundStyle(Theme.grey)
            Text(L10n.t("答えはこの端末だけに残ります。", "Your answer stays on this device."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Button(L10n.t("答える", "Answer")) {
                store.update { LetGoCourse.record(trouble: Int(trouble), at: checkpoint, in: &$0) }
            }
            .buttonStyle(ChunkyButtonStyle())
            .accessibilityIdentifier("let-go-answer")
        }
    }

    // MARK: One day

    @ViewBuilder private func practice(_ number: Int) -> some View {
        if let day = days.first(where: { $0.day == number }), let copy = day.copy(L10n.lang) {
            VStack(alignment: .leading, spacing: 18) {
                Text(L10n.t("\(number)日目 / 14", "Day \(number) of 14")).font(.subheadline).foregroundStyle(Theme.grey)
                Text(copy.title).font(.title2.bold()).accessibilityAddTraits(.isHeader)
                Text(copy.meaning)
                Text(L10n.t("もとにした経: \(day.ref)（アニッチャの要約）", "Based on \(day.ref), in Anicca’s own words"))
                    .font(.footnote).foregroundStyle(Theme.grey)
                VStack(alignment: .leading, spacing: 14) {
                    Text(copy.practice)
                    if let left = secondsLeft {
                        Text(left == 0 ? L10n.t("5分たちました", "Five minutes have passed") : String(format: "%d:%02d", left / 60, left % 60))
                            .font(.title.monospacedDigit().bold()).frame(maxWidth: .infinity)
                    } else {
                        Button(L10n.t("5分はじめる", "Start 5 minutes")) {
                            secondsLeft = day.minutes * 60
                            endsAt = Date().addingTimeInterval(Double(day.minutes * 60))
                        }
                            .buttonStyle(ChunkyButtonStyle())
                            .accessibilityIdentifier("let-go-start")
                    }
                }
                .padding(18)
                .background(Theme.card).clipShape(RoundedRectangle(cornerRadius: 18))
                Text(copy.question).font(.headline)
                TextField(L10n.t("書かなくてもかまいません", "Optional"), text: $note, axis: .vertical)
                    .lineLimit(2...5).textFieldStyle(.roundedBorder)
                    .accessibilityIdentifier("let-go-note")
                Text(L10n.t("終えてみて、いまは", "How is it now?")).font(.headline)
                HStack(spacing: 10) {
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
            today = LetGoCourse.day(Date())
            store.update {
                if !written.isEmpty { $0.notes[number] = written }
                LetGoCourse.finish(number, feeling: value, today: today, in: &$0)
            }
            V13Analytics.letGoDayFinished(number)
            note = ""; secondsLeft = nil; endsAt = nil
        } label: {
            Text(label).frame(maxWidth: .infinity, minHeight: 48)
                .background(Theme.card).clipShape(RoundedRectangle(cornerRadius: 14))
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
        }
        .buttonStyle(PillButtonStyle())
        .accessibilityIdentifier("let-go-feeling-\(value.rawValue)")
    }

    // MARK: After a day

    private var resting: some View {
        VStack(alignment: .leading, spacing: 16) {
            let done = store.progress.finished.count
            Text(done >= LetGoCourse.length ? L10n.t("14日、おつかれさまでした", "You finished the 14 days")
                                            : L10n.t("今日はここまで", "That is all for today"))
                .font(.title2.bold())
            if done >= LetGoCourse.length {
                if let change = LetGoCourse.change(store.progress, at: store.progress.trouble[28] == nil ? 14 : 28),
                   let before = store.progress.trouble[0] {
                    Text(L10n.t("困った度合いは、始める前が\(before)、いまは\(before + change)です。",
                                "Trouble from repeating thoughts was \(before) before you started and is \(before + change) now."))
                    Text(L10n.t("この変化が14日のおかげかどうかは、これだけでは分かりません。", "This alone cannot tell you whether the 14 days made the difference."))
                        .font(.footnote).foregroundStyle(Theme.grey)
                }
                Text(L10n.t("役に立った練習を一つだけ、持っていってください。", "Take the one practice that helped, and leave the rest."))
            } else {
                Text(L10n.t("続きは、次に来られる日に。間があいても、続きから始められます。", "Carry on whenever you next can. A gap changes nothing."))
            }
        }
        .accessibilityIdentifier("let-go-resting")
    }

    private var pause: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(L10n.t("少し休みませんか", "Shall we pause for a while?")).font(.title2.bold())
            Text(L10n.t("2日続けて重くなったようです。この練習が、いまは合わないのかもしれません。やめても、何も失いません。",
                        "It felt heavier two days in a row. This practice may not suit you right now. You lose nothing by stopping."))
            Text(L10n.t("つらさが続くときは、身近な人や専門の窓口に話してください。", "If it stays hard, please talk to someone close to you or to a support line."))
            if let help = URL(string: "https://findahelpline.com") {
                Link(L10n.t("相談できる窓口をさがす", "Find a support line"), destination: help)
                    .accessibilityIdentifier("let-go-help")
            }
            Button(L10n.t("休む", "Pause")) { dismiss() }
                .buttonStyle(ChunkyButtonStyle())
            Button(L10n.t("それでも続ける", "Continue anyway")) {
                store.update { progress in
                    if let last = progress.feelings.keys.max() { progress.feelings[last] = nil }
                }
            }
            .frame(maxWidth: .infinity, minHeight: 44)
        }
        .accessibilityIdentifier("let-go-pause")
    }

    // MARK: Days 4 to 14

    private var offer: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(L10n.t("最初の3日が終わりました", "You finished the first three days")).font(.title2.bold())
            Text(L10n.t("続きは11日分です。そのままにする、手放す、やさしくする、と進み、14日目で終わります。",
                        "There are 11 more: letting it be, letting go, and kindness. It ends on day 14."))
            if want == nil {
                Text(L10n.t("続きで、いちばん欲しいものは？（答えなくてもかまいません）", "What would you want most from the rest? (Optional)")).font(.headline)
                ForEach(Self.wants, id: \.0) { id, label in
                    Button(label) { want = id; V13Analytics.letGoWant(id) }
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                        .accessibilityIdentifier("let-go-want-\(id)")
                }
            }
            if let product = purchase.product {
                Button {
                    Task { await purchase.buy() }
                } label: {
                    Text(L10n.t("続きを買う \(product.localizedPriceString)", "Get the rest for \(product.localizedPriceString)"))
                }
                .buttonStyle(ChunkyButtonStyle()).disabled(purchase.busy)
                .accessibilityIdentifier("let-go-buy")
                Text(L10n.t("1回だけの支払いです。自動更新はありません。", "One payment. It does not renew."))
                    .font(.footnote).foregroundStyle(Theme.grey)
            }
            if purchase.failed {
                Text(L10n.t("うまくいきませんでした。お支払いが済んでいれば「購入を復元」で戻せます。", "That did not go through. If you were charged, use Restore purchase."))
                    .font(.footnote)
            }
            if let mail = URL(string: "mailto:anicca-agent@inkboxmail.com?subject=14%20days%20of%20letting%20go") {
                Link(L10n.t("払うのが難しいときは、連絡してください。無料で渡します", "If you cannot pay, write to us and it is free"), destination: mail)
                    .font(.subheadline)
                    .accessibilityIdentifier("let-go-free")
            }
            Button(L10n.t("購入を復元", "Restore purchase")) { Task { await purchase.restore() } }
                .font(.subheadline).disabled(purchase.busy)
            Button(L10n.t("今はやめておく", "Not now")) { dismiss() }
                .frame(maxWidth: .infinity, minHeight: 44)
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
