import SwiftUI
import Combine
import StoreKit

/// Boba-style 3-question Early User Clinging Reduction Survey (Order 3 / v1.12.5).
///
/// Shown at most once after `activeDaysBeforeAsking` (7) distinct active days,
/// never overlapping with `FeedbackInviteCard`. Saving and sharing are separate choices.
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
        submittedAt: Date = Date(),
        isSynthetic: Bool
    ) {
        self.overall = overall.rawValue
        self.clingingRelief = clingingRelief.rawValue
        self.silenceAwareness = silenceAwareness.rawValue
        self.submittedAt = submittedAt
        self.isSynthetic = isSynthetic
    }
}

enum ClingingSurvey {
    /// Local evaluation does not require permission to share.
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
            case .love: return L10n.t("とても良い", "Love it", ko: "아주 좋아요")
            case .like: return L10n.t("良い", "Like it", ko: "좋아요")
            case .okay: return L10n.t("ふつう", "Okay", ko: "보통")
            case .dontLike: return L10n.t("合わない", "Don't like", ko: "맞지 않아요")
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
            case .reallyHelped: return L10n.t("とても手放せた", "Really helped", ko: "많이 내려놓았어요")
            case .somewhat: return L10n.t("少し楽になった", "Somewhat", ko: "조금 가벼워졌어요")
            case .notReally: return L10n.t("あまり変わらない", "Not really", ko: "별로 달라지지 않았어요")
            case .madeWorse: return L10n.t("逆につらくなった", "Made it worse", ko: "오히려 힘들어졌어요")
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
            case .reallyWell: return L10n.t("よく分かっている", "Really well", ko: "잘 알고 있어요")
            case .prettyWell: return L10n.t("だいたい良い", "Pretty well", ko: "대체로 좋아요")
            case .sometimes: return L10n.t("ときどき外す", "Sometimes", ko: "가끔 놓쳐요")
            case .tooMuch: return L10n.t("話しかけすぎ", "Talks too much", ko: "너무 자주 말을 걸어요")
            }
        }
    }

    /// Unowned v1 records stay isolated until the user requests deletion.
    /// Local use needs neither research consent nor a new device identifier.
    struct Store {
        private let defaults: UserDefaults
        let key: String

        init?(for status: AuthStatus, defaults: UserDefaults = .standard) {
            let owner: String
            switch status {
            case .signingIn:
                return nil
            case .signedIn(let member):
                guard !member.userId.isEmpty, !member.userId.hasPrefix("guest:"),
                      member.userId == member.userId.trimmingCharacters(in: .whitespacesAndNewlines)
                else { return nil }
                owner = "member|" + member.userId
            case .signedOut:
                if let value = defaults.object(forKey: "anicca.device.v1") {
                    guard let text = value as? String, let device = UUID(uuidString: text) else { return nil }
                    owner = "guest|" + device.uuidString
                } else {
                    owner = "local-guest"
                }
            }
            let prefix = "v13.clingingSurvey.v2."
            self.key = prefix + DecisionRecordBuilder.sha256Hex("survey|" + owner)
            self.defaults = defaults
        }

        func recordActiveDay(_ date: Date) {
            let day = ClingingSurvey.dayString(date)
            var days = defaults.stringArray(forKey: key + ".activeDays") ?? []
            guard !days.contains(day) else { return }
            days.append(day)
            defaults.set(Array(days.suffix(30)), forKey: key + ".activeDays")
        }

        var shouldShowCard: Bool {
            ClingingSurvey.shouldShow(
                activeDays: defaults.stringArray(forKey: key + ".activeDays")?.count ?? 0,
                closed: defaults.bool(forKey: key + ".closed")
            )
        }

        func close() { defaults.set(true, forKey: key + ".closed") }

        func saveResponse(_ response: ClingingSurveyResponse) {
            guard let data = try? JSONEncoder().encode(response) else { return }
            defaults.set(data, forKey: key + ".response")
            close()
        }

        func loadSavedResponse() -> ClingingSurveyResponse? {
            guard let data = defaults.data(forKey: key + ".response") else { return nil }
            return try? JSONDecoder().decode(ClingingSurveyResponse.self, from: data)
        }
    }

    static func erase(for status: AuthStatus, defaults: UserDefaults = .standard) {
        if let store = Store(for: status, defaults: defaults) {
            for suffix in [".activeDays", ".closed", ".response"] {
                defaults.removeObject(forKey: store.key + suffix)
            }
        }
        for key in [daysStorage, closedStorage, responseStorage] {
            defaults.removeObject(forKey: key)
        }
    }

    static func shouldShow(activeDays: Int, closed: Bool) -> Bool {
        !closed && activeDays >= activeDaysBeforeAsking
    }

    @MainActor static var currentOwner: String? { Store(for: AppState.shared.authStatus)?.key }

    @MainActor static func recordActiveDay(_ date: Date = Date(), defaults: UserDefaults = .standard) {
        Store(for: AppState.shared.authStatus, defaults: defaults)?.recordActiveDay(date)
    }

    @MainActor static func shouldShowCard(defaults: UserDefaults = .standard) -> Bool {
        Store(for: AppState.shared.authStatus, defaults: defaults)?.shouldShowCard ?? false
    }

    @MainActor static func close(defaults: UserDefaults = .standard) {
        Store(for: AppState.shared.authStatus, defaults: defaults)?.close()
    }

    @MainActor static func saveResponse(_ response: ClingingSurveyResponse, defaults: UserDefaults = .standard) {
        Store(for: AppState.shared.authStatus, defaults: defaults)?.saveResponse(response)
    }

    @MainActor static func loadSavedResponse(defaults: UserDefaults = .standard) -> ClingingSurveyResponse? {
        Store(for: AppState.shared.authStatus, defaults: defaults)?.loadSavedResponse()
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
    @State private var owner = ClingingSurvey.currentOwner
    @State private var submitted = false
    @State private var production = false
    @State private var permission: DecisionRecorder.SurveyPermission?

    private func prepareSharing() async {
        permission = nil
        production = false
        #if DEBUG || targetEnvironment(simulator)
        return
        #else
        let initial = DecisionRecorder.shared.surveyPermission
        guard #available(iOS 16.0, *),
              let result = try? await AppTransaction.shared,
              case .verified(let transaction) = result,
              transaction.environment == .production,
              !Task.isCancelled else { return }
        production = true
        if initial == DecisionRecorder.shared.surveyPermission {
            permission = initial
        }
        #endif
    }

    init(surface: String, onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self.onSubmitted = onSubmitted
    }

    private var isCurrentOwner: Bool {
        owner != nil && owner == ClingingSurvey.currentOwner
    }

    private var canSubmit: Bool {
        isCurrentOwner && overall != nil && clingingRelief != nil && silenceAwareness != nil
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
            .navigationTitle(L10n.t("3問アンケート", "3-question check-in", ko: "3문항 설문"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(L10n.t("閉じる", "Close", ko: "닫기")) {
                        dismiss()
                    }
                    .accessibilityIdentifier("v13-clinging-survey-close")
                }
            }
        }
        .accessibilityIdentifier("v13-clinging-survey-sheet")
        .onReceive(AppState.shared.$authStatus.removeDuplicates().dropFirst()) { _ in
            owner = nil
            permission = nil
            dismiss()
        }
        .task { await prepareSharing() }
    }

    private var questionsView: some View {
        VStack(alignment: .leading, spacing: 22) {
            VStack(alignment: .leading, spacing: 6) {
                Text(L10n.t("7日間使ってみて、どうでしたか？", "How has your first week felt?", ko: "7일 써 보니 어떠셨어요?"))
                    .font(.headline)
                    .foregroundStyle(Theme.ink)
                Text(L10n.t6(ko: "답변은 선택입니다. 기기에만 저장할 수 있어요.", ja: "回答は任意です。端末だけに保存できます。",
                             en: "Answering is optional. You can save only on this device.",
                             es: "Responder es opcional. Puedes guardar solo en este dispositivo.",
                             fr: "Répondre est facultatif. Vous pouvez enregistrer sur cet appareil uniquement.",
                             de: "Antworten sind freiwillig. Du kannst sie nur auf diesem Gerät speichern.",
                             ptBR: "Responder é opcional. Você pode salvar só neste dispositivo."))
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
            }

            questionGrid(
                title: L10n.t("1. 全体の体験はどうですか？", "1. Overall experience with Anicca?", ko: "1. 전반적인 경험은 어떠셨나요?"),
                options: ClingingSurvey.OverallRating.allCases,
                selected: overall,
                label: { $0.label },
                idPrefix: "v13-clinging-q1"
            ) { overall = $0 }

            questionGrid(
                title: L10n.t("2. 執着や考えすぎを手放す助けになりましたか？", "2. Did Anicca help you let go of clinging?", ko: "2. 집착과 지나친 생각을 내려놓는 데 도움이 되었나요?"),
                options: ClingingSurvey.ClingingRelief.allCases,
                selected: clingingRelief,
                label: { $0.label },
                idPrefix: "v13-clinging-q2"
            ) { clingingRelief = $0 }

            questionGrid(
                title: L10n.t("3. 黙るべきタイミングを分かっていますか？", "3. Does it know when to stay silent?", ko: "3. 조용히 있어야 할 때를 알고 있나요?"),
                options: ClingingSurvey.SilenceAwareness.allCases,
                selected: silenceAwareness,
                label: { $0.label },
                idPrefix: "v13-clinging-q3"
            ) { silenceAwareness = $0 }

            Button {
                if isCurrentOwner { submit(share: false) }
            } label: {
                Text(L10n.t6(ko: "기기에만 저장", ja: "端末だけに保存", en: "Save on this device only",
                             es: "Guardar solo en este dispositivo", fr: "Enregistrer sur cet appareil uniquement",
                             de: "Nur auf diesem Gerät speichern", ptBR: "Salvar só neste dispositivo"))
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

            if permission != nil {
                Text(L10n.t6(ko: "공유를 선택하면 개선을 위해 이번 3개 답변과 분석용 ID, 기기 정보를 Mixpanel로 보냅니다. 연구 참여를 꺼도 이미 보낸 답변은 삭제되지 않습니다.",
                    ja: "共有を選ぶと、改善のため今回の3回答と分析用ID・端末情報をMixpanelに送ります。研究参加をオフにしても送信済みの回答は消えません。",
                    en: "Sharing sends these three answers, analytics IDs and device details to Mixpanel to improve Anicca. Leaving research does not delete answers already shared.",
                    es: "Al compartir, enviamos las tres respuestas, identificadores de análisis y datos del dispositivo a Mixpanel para mejorar Anicca. Dejar el estudio no borra lo enviado.",
                    fr: "Le partage envoie ces trois réponses, les identifiants analytiques et les données de l’appareil à Mixpanel pour améliorer Anicca. Quitter l’étude n’efface pas les envois.",
                    de: "Beim Teilen gehen diese drei Antworten, Analyse-IDs und Gerätedaten an Mixpanel, um Anicca zu verbessern. Ein Studienaustritt löscht geteilte Antworten nicht.",
                    ptBR: "Ao compartilhar, enviamos as três respostas, IDs de análise e dados do dispositivo ao Mixpanel para melhorar o Anicca. Sair da pesquisa não apaga o que foi enviado."
                ))
                .font(.footnote)
                Button(L10n.t6(ko: "저장하고 이번만 공유", ja: "保存して今回だけ共有", en: "Save and share this time",
                               es: "Guardar y compartir esta vez", fr: "Enregistrer et partager cette fois",
                               de: "Speichern und dieses Mal teilen", ptBR: "Salvar e compartilhar desta vez")) {
                    if isCurrentOwner { submit(share: true) }
                }
                .disabled(!canSubmit)
                .accessibilityIdentifier("v13-clinging-survey-share")
            }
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
            Text(L10n.t("回答を保存しました", "Answers saved", ko: "답변을 저장했어요"))
                .font(.title3.bold())
                .foregroundStyle(Theme.ink)
            Button {
                dismiss()
            } label: {
                Text(L10n.t("チャットに戻る", "Back to chat", ko: "채팅으로 돌아가기"))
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

    private func submit(share: Bool) {
        guard !submitted, let overall, let clingingRelief, let silenceAwareness else { return }
        let response = ClingingSurveyResponse(
            overall: overall,
            clingingRelief: clingingRelief,
            silenceAwareness: silenceAwareness,
            isSynthetic: !production
        )
        ClingingSurvey.saveResponse(response)
        if share, let permission {
            V13Analytics.clingingSurveySubmitted(response, permission: permission, surface: surface)
        }
        submitted = true
        onSubmitted?()
    }
}

/// One-time 7-day Clinging Reduction Survey card shown inside ChatView.
struct ClingingSurveyCard: View {
    @State private var owner = ClingingSurvey.currentOwner
    @Binding var showSheet: Bool
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("3問だけ教えてください（15秒）", "Quick 3-question check-in (15s)", ko: "3가지만 알려 주세요 (15초)"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("執着を手放す助けになっているか、正直な実感を聞かせてください。",
                                "Help us measure whether Anicca truly helps you let go of clinging.", ko: "집착을 내려놓는 데 도움이 되는지 솔직하게 들려주세요."))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer(minLength: 8)
                Button {
                    if let owner, owner == ClingingSurvey.currentOwner { onClose() }
                } label: {
                    Image(systemName: "xmark")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.grey)
                        .padding(6)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(L10n.t("閉じる", "Close", ko: "닫기"))
                .accessibilityIdentifier("v13-clinging-card-close")
            }
            Button {
                if let owner, owner == ClingingSurvey.currentOwner { showSheet = true }
            } label: {
                Text(L10n.t("3問に答える", "Answer 3 questions", ko: "3문항에 답하기"))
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
                if let owner, owner == ClingingSurvey.currentOwner { onClose() }
            }
        }
    }
}
