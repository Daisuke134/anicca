import SwiftUI

/// Boba-style 3-question Early User Clinging Reduction Survey (Order 3 / v1.12.5).
///
/// Shown at most once after `activeDaysBeforeAsking` (7) distinct active days,
/// never overlapping with `FeedbackInviteCard`. Collects structured, PII-free
/// responses aligned with `aniccaai.com` public reporting (`n >= 50` real responses).
struct ClingingSurveyResponse: Codable, Equatable, Sendable {
    let overall: String
    let clingingRelief: String
    let silenceAwareness: String
    let submittedAt: Date
    let isSynthetic: Bool

    init(
        overall: ClingingSurvey.OverallRating,
        clingingRelief: ClingingSurvey.ClingingRelief,
        silenceAwareness: ClingingSurvey.SilenceAwareness,
        submittedAt: Date = Date()
    ) {
        self.overall = overall.rawValue
        self.clingingRelief = clingingRelief.rawValue
        self.silenceAwareness = silenceAwareness.rawValue
        self.submittedAt = submittedAt
        self.isSynthetic = false
    }
}

enum ClingingSurvey {
    /// Ask opted-in users after 7 distinct active days (matches public disclosure on aniccaai.com).
    static let activeDaysBeforeAsking = 7

    private static let daysStorage = "v13.clingingSurvey.activeDays"
    private static let closedStorage = "v13.clingingSurvey.closed"
    private static let responseStorage = "v13.clingingSurvey.response"

    enum OverallRating: String, CaseIterable, Identifiable, Sendable {
        case love
        case like
        case okay
        case dontLike = "dont_like"

        var id: String { rawValue }

        var label: String {
            switch self {
            case .love: return L10n.t("とても良い", "Love it")
            case .like: return L10n.t("良い", "Like it")
            case .okay: return L10n.t("ふつう", "Okay")
            case .dontLike: return L10n.t("合わない", "Don't like")
            }
        }
    }

    enum ClingingRelief: String, CaseIterable, Identifiable, Sendable {
        case reallyHelped = "really_helped"
        case somewhat
        case notReally = "not_really"
        case madeWorse = "made_worse"

        var id: String { rawValue }

        var label: String {
            switch self {
            case .reallyHelped: return L10n.t("とても手放せた", "Really helped")
            case .somewhat: return L10n.t("少し楽になった", "Somewhat")
            case .notReally: return L10n.t("あまり変わらない", "Not really")
            case .madeWorse: return L10n.t("逆につらくなった", "Made it worse")
            }
        }
    }

    enum SilenceAwareness: String, CaseIterable, Identifiable, Sendable {
        case reallyWell = "really_well"
        case prettyWell = "pretty_well"
        case sometimes
        case tooMuch = "too_much"

        var id: String { rawValue }

        var label: String {
            switch self {
            case .reallyWell: return L10n.t("よく分かっている", "Really well")
            case .prettyWell: return L10n.t("だいたい良い", "Pretty well")
            case .sometimes: return L10n.t("ときどき外す", "Sometimes")
            case .tooMuch: return L10n.t("話しかけすぎ", "Talks too much")
            }
        }
    }

    /// Record one distinct active calendar day (idempotent per day, keeps last 30 days).
    static func recordActiveDay(_ date: Date = Date(), defaults: UserDefaults = .standard) {
        let day = dayString(date)
        var days = defaults.stringArray(forKey: daysStorage) ?? []
        guard !days.contains(day) else { return }
        days.append(day)
        defaults.set(Array(days.suffix(30)), forKey: daysStorage)
    }

    static func shouldShowCard(defaults: UserDefaults = .standard) -> Bool {
        shouldShow(
            activeDays: (defaults.stringArray(forKey: daysStorage) ?? []).count,
            closed: defaults.bool(forKey: closedStorage)
        )
    }

    /// Pure gate for unit testing.
    static func shouldShow(activeDays: Int, closed: Bool) -> Bool {
        !closed && activeDays >= activeDaysBeforeAsking
    }

    static func close(defaults: UserDefaults = .standard) {
        defaults.set(true, forKey: closedStorage)
    }

    static func saveResponse(_ response: ClingingSurveyResponse, defaults: UserDefaults = .standard) {
        if let data = try? JSONEncoder().encode(response) {
            defaults.set(data, forKey: responseStorage)
        }
        close(defaults: defaults)
    }

    static func loadSavedResponse(defaults: UserDefaults = .standard) -> ClingingSurveyResponse? {
        guard let data = defaults.data(forKey: responseStorage) else { return nil }
        return try? JSONDecoder().decode(ClingingSurveyResponse.self, from: data)
    }

    private static func dayString(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

/// 3-question in-app Clinging Reduction Survey sheet (Boba parity).
struct V13ClingingSurveySheet: View {
    @Environment(\.dismiss) private var dismiss

    let surface: String
    let onSubmitted: (() -> Void)?

    @State private var overall: ClingingSurvey.OverallRating?
    @State private var clingingRelief: ClingingSurvey.ClingingRelief?
    @State private var silenceAwareness: ClingingSurvey.SilenceAwareness?
    @State private var submitted = false

    init(surface: String, onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self.onSubmitted = onSubmitted
    }

    private var canSubmit: Bool {
        overall != nil && clingingRelief != nil && silenceAwareness != nil
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 22) {
                    if submitted {
                        thankYouView
                    } else {
                        questionsView
                    }
                }
                .padding(20)
            }
            .navigationTitle(L10n.t("3問アンケート", "3-question check-in"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(L10n.t("閉じる", "Close")) {
                        if !submitted {
                            V13Analytics.clingingSurveySkipped(surface: surface)
                        }
                        dismiss()
                    }
                    .accessibilityIdentifier("v13-clinging-survey-close")
                }
            }
        }
        .accessibilityIdentifier("v13-clinging-survey-sheet")
    }

    private var questionsView: some View {
        VStack(alignment: .leading, spacing: 22) {
            VStack(alignment: .leading, spacing: 6) {
                Text(L10n.t("7日間使ってみて、どうでしたか？", "How has your first week felt?"))
                    .font(.headline)
                    .foregroundStyle(Theme.ink)
                Text(L10n.t("3問・15秒で終わります。匿名で集計し、アニッチャの改善にだけ使います。",
                            "3 quick taps (15 seconds). Aggregated anonymously to improve Anicca."))
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
            }

            questionGrid(
                title: L10n.t("1. 全体の体験はどうですか？", "1. Overall experience with Anicca?"),
                options: ClingingSurvey.OverallRating.allCases,
                selected: overall,
                label: { $0.label },
                idPrefix: "v13-clinging-q1"
            ) { overall = $0 }

            questionGrid(
                title: L10n.t("2. 執着や考えすぎを手放す助けになりましたか？", "2. Did Anicca help you let go of clinging?"),
                options: ClingingSurvey.ClingingRelief.allCases,
                selected: clingingRelief,
                label: { $0.label },
                idPrefix: "v13-clinging-q2"
            ) { clingingRelief = $0 }

            questionGrid(
                title: L10n.t("3. 黙るべきタイミングを分かっていますか？", "3. Does it know when to stay silent?"),
                options: ClingingSurvey.SilenceAwareness.allCases,
                selected: silenceAwareness,
                label: { $0.label },
                idPrefix: "v13-clinging-q3"
            ) { silenceAwareness = $0 }

            Button {
                submit()
            } label: {
                Text(L10n.t("回答を送信する", "Submit answers"))
                    .font(.headline)
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 13)
                    .background(canSubmit ? Theme.greenBright : Theme.grey)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .buttonStyle(.plain)
            .disabled(!canSubmit)
            .accessibilityIdentifier("v13-clinging-survey-submit")
        }
    }

    private func questionGrid<T: Identifiable & Equatable>(
        title: String,
        options: [T],
        selected: T?,
        label: @escaping (T) -> String,
        idPrefix: String,
        onSelect: @escaping (T) -> Void
    ) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(title)
                .font(.subheadline.bold())
                .foregroundStyle(Theme.ink)
            LazyVGrid(columns: [GridItem(.flexible(), spacing: 8), GridItem(.flexible(), spacing: 8)], spacing: 8) {
                ForEach(options) { item in
                    let active = selected == item
                    Button {
                        onSelect(item)
                    } label: {
                        Text(label(item))
                            .font(.caption.bold())
                            .foregroundStyle(active ? .white : Theme.ink)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 10)
                            .padding(.horizontal, 8)
                            .background(active ? Theme.greenBright : Theme.card)
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                            .overlay(
                                RoundedRectangle(cornerRadius: 12)
                                    .stroke(active ? Theme.greenEdge : Theme.edge, lineWidth: active ? 2 : 1)
                            )
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("\(idPrefix)-\(item.id)")
                }
            }
        }
    }

    private var thankYouView: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(L10n.t("ご回答ありがとうございます", "Thank you for sharing"))
                .font(.title3.bold())
                .foregroundStyle(Theme.ink)
            Text(L10n.t("執着を減らし、必要なときだけそっと支えられるよう改善を続けます。",
                        "Your response helps us make Anicca calmer, sharper, and better at knowing when to stay silent."))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
            Button {
                dismiss()
            } label: {
                Text(L10n.t("チャットに戻る", "Back to chat"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Theme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 1))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-clinging-survey-done")
        }
        .accessibilityIdentifier("v13-clinging-survey-thankyou")
    }

    private func submit() {
        guard let overall, let clingingRelief, let silenceAwareness else { return }
        let response = ClingingSurveyResponse(
            overall: overall,
            clingingRelief: clingingRelief,
            silenceAwareness: silenceAwareness
        )
        ClingingSurvey.saveResponse(response)
        V13Analytics.clingingSurveySubmitted(
            overall: overall.rawValue,
            clingingRelief: clingingRelief.rawValue,
            silenceAwareness: silenceAwareness.rawValue,
            surface: surface
        )
        submitted = true
        onSubmitted?()
    }
}

/// One-time 7-day Clinging Reduction Survey card shown inside ChatView.
struct ClingingSurveyCard: View {
    @State private var showSheet = false
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("3問だけ教えてください（15秒）", "Quick 3-question check-in (15s)"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("執着を手放す助けになっているか、正直な実感を聞かせてください。",
                                "Help us measure whether Anicca truly helps you let go of clinging."))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer(minLength: 8)
                Button {
                    V13Analytics.clingingSurveySkipped(surface: "card")
                    onClose()
                } label: {
                    Image(systemName: "xmark")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.grey)
                        .padding(6)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(L10n.t("閉じる", "Close"))
                .accessibilityIdentifier("v13-clinging-card-close")
            }
            Button {
                showSheet = true
            } label: {
                Text(L10n.t("3問に答える", "Answer 3 questions"))
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 9)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-clinging-card-open")
        }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
        .accessibilityIdentifier("v13-clinging-survey-card")
        .sheet(isPresented: $showSheet) {
            V13ClingingSurveySheet(surface: "card") {
                onClose()
            }
        }
    }
}
