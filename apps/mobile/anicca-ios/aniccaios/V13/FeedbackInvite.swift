import SwiftUI

/// ユーザーに直接「使ってみてどうだったか」を聞く入口。
///
/// 手本: YC Startup School「How to Talk to Users」(Eric Migicovsky, The Mom Test が土台)と、
/// Coinbase のブライアン・アームストロングが初期登録者5人に電話で話を聞き、
/// 「買うビットコインを持っていない」という声から Buy ボタンを足した話。
/// - 使い始めて数日たった人に、こちらから一度だけお願いする(受け身のメニューだけにしない)。
/// - メールアプリ未設定のユーザーでも1タップで感想を送れるアプリ内シートを用意しつつ、
///   詳しい話や15分インタビュー希望者はそのまま創業者メール下書きへ繋ぐ。
/// 連絡先は Anicca の公開窓口(サイト・SECURITY.md と同じ)。
enum FeedbackInvite {
    static let contactEmail = "contact@aniccaai.com"

    /// このあいだ数(異なる日)アプリを開いた人にだけ、ホームにお願いカードを出す。
    static let activeDaysBeforeAsking = 3

    private static let daysKey = "v13.feedbackInvite.activeDays"
    private static let closedKey = "v13.feedbackInvite.closed"

    enum Sentiment: String, CaseIterable, Identifiable {
        case helpful
        case okay
        case frustrated

        var id: String { rawValue }

        var emoji: String {
            switch self {
            case .helpful: return "😊"
            case .okay: return "😐"
            case .frustrated: return "😕"
            }
        }

        var label: String {
            switch self {
            case .helpful: return L10n.t("よかった", "Helpful")
            case .okay: return L10n.t("ふつう", "So-so")
            case .frustrated: return L10n.t("改善してほしい", "Needs work")
            }
        }
    }

    enum Topic: String, CaseIterable, Identifiable {
        case replies
        case timing
        case design
        case bug
        case other

        var id: String { rawValue }

        var label: String {
            switch self {
            case .replies:
                return L10n.t6(ja: "長老の案内", en: "The Elder’s guidance", es: "La guía del maestro",
                               fr: "Les conseils du maître", de: "Anleitung des Ältesten", ptBR: "Orientações do mestre")
            case .timing: return L10n.t("通知のタイミング", "Timing")
            case .design: return L10n.t("使いやすさ", "UI / UX")
            case .bug: return L10n.t("不具合", "Bug")
            case .other: return L10n.t("その他", "Other")
            }
        }
    }

    /// ホームを開いた日を記録する(同じ日は1回)。直近30日分だけ保持。
    static func recordActiveDay(_ date: Date = Date(), defaults: UserDefaults = .standard) {
        let day = dayString(date)
        var days = defaults.stringArray(forKey: daysKey) ?? []
        guard !days.contains(day) else { return }
        days.append(day)
        defaults.set(Array(days.suffix(30)), forKey: daysKey)
    }

    static func shouldShowCard(defaults: UserDefaults = .standard) -> Bool {
        shouldShow(activeDays: (defaults.stringArray(forKey: daysKey) ?? []).count,
                   closed: defaults.bool(forKey: closedKey))
    }

    /// 判定だけの純関数(テストしやすいように分けている)。
    static func shouldShow(activeDays: Int, closed: Bool) -> Bool {
        !closed && activeDays >= activeDaysBeforeAsking
    }

    /// 送った・閉じた、どちらでも二度と出さない(お願いは一度だけ)。
    static func close(defaults: UserDefaults = .standard) {
        defaults.set(true, forKey: closedKey)
    }

    /// 件名と、YC式の質問を入れたメール下書き。
    static var mailURL: URL? {
        mailURL(sentiment: nil, topic: nil, note: "")
    }

    /// アプリ内シートで選んだ評価・トピック・メモを引き継いだ創業者メール下書き。
    static func mailURL(sentiment: Sentiment?, topic: Topic?, note: String) -> URL? {
        var c = URLComponents()
        c.scheme = "mailto"
        c.path = contactEmail
        let trimmedNote = note.trimmingCharacters(in: .whitespacesAndNewlines)
        var headerLines: [String] = []
        if let sentiment {
            headerLines.append(L10n.t("評価: \(sentiment.label)", "Rating: \(sentiment.label)"))
        }
        if let topic {
            headerLines.append(L10n.t("カテゴリ: \(topic.label)", "Topic: \(topic.label)"))
        }
        if !trimmedNote.isEmpty {
            headerLines.append(L10n.t("メモ: \(trimmedNote)", "Note: \(trimmedNote)"))
        }
        let prefix = headerLines.isEmpty ? "" : headerLines.joined(separator: "\n") + "\n\n---\n\n"
        let template = L10n.t(
            """
            1. 最後にアニッチャを開いたのは、いつ、何をしようとしたときですか?

            2. そのとき、いちばん困ったこと・物足りなかったことは何ですか?

            3. 同じことのために、ほかに試したもの(アプリや方法)はありますか?

            4. 15分ほど話を聞かせてもらえる場合は、都合のよい日時を書いてください。

            """,
            """
            1. When did you last open Anicca, and what were you trying to do?

            2. What was the hardest or most disappointing part of that?

            3. What else have you tried for the same thing (apps or other ways)?

            4. If you are open to a 15-minute chat, tell us a time that works.

            """)
        c.queryItems = [
            URLQueryItem(name: "subject", value: L10n.t("アニッチャの感想", "Anicca feedback")),
            URLQueryItem(name: "body", value: prefix + template),
        ]
        return c.url
    }

    private static func dayString(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

/// 1タップで感想を送れるアプリ内フィードバックシート(メール未設定でも完結)。
struct V13FeedbackSheet: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL

    let surface: String
    let onSubmitted: (() -> Void)?

    @State private var selectedSentiment: FeedbackInvite.Sentiment?
    @State private var selectedTopic: FeedbackInvite.Topic = .replies
    @State private var note = ""
    @State private var submitted = false

    init(surface: String, onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self.onSubmitted = onSubmitted
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    if submitted {
                        thankYouSection
                    } else {
                        formSection
                    }
                }
                .padding(20)
            }
            .navigationTitle(L10n.t("感想を送る", "Send feedback"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(closeLabel) {
                        if !submitted {
                            V13Analytics.feedbackSkipped(surface: surface)
                        }
                        dismiss()
                    }
                    .accessibilityIdentifier("v13-feedback-sheet-close")
                }
            }
        }
        .accessibilityIdentifier("v13-feedback-sheet")
    }

    private var closeLabel: String {
        L10n.t6(ja: "閉じる", en: "Close", es: "Cerrar", fr: "Fermer", de: "Schließen", ptBR: "Fechar")
    }

    private var formSection: some View {
        VStack(alignment: .leading, spacing: 20) {
            VStack(alignment: .leading, spacing: 6) {
                Text(L10n.t("使ってみて、どうでしたか?", "How is Anicca feeling so far?"))
                    .font(.headline)
                    .foregroundStyle(Theme.ink)
                Text(L10n.t("1タップで届きます。やめたくなった理由や小さな違和感も大歓迎です。",
                            "Takes one tap. Honest reactions—including anything frustrating—help most."))
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
            }

            HStack(spacing: 10) {
                ForEach(FeedbackInvite.Sentiment.allCases) { item in
                    let active = selectedSentiment == item
                    Button {
                        selectedSentiment = item
                    } label: {
                        VStack(spacing: 6) {
                            Text(item.emoji).font(.title2)
                            Text(item.label)
                                .font(.caption.bold())
                                .foregroundStyle(active ? .white : Theme.ink)
                                .lineLimit(1)
                                .minimumScaleFactor(0.8)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 12)
                        .background(active ? Theme.greenBright : Theme.card)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                        .overlay(
                            RoundedRectangle(cornerRadius: 14)
                                .stroke(active ? Theme.greenEdge : Theme.edge, lineWidth: active ? 2 : 1)
                        )
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-feedback-sentiment-\(item.rawValue)")
                }
            }

            VStack(alignment: .leading, spacing: 10) {
                Text(L10n.t("いちばん関係あること", "What is it mostly about?"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 110), spacing: 8)], spacing: 8) {
                    ForEach(FeedbackInvite.Topic.allCases) { topic in
                        let active = selectedTopic == topic
                        Button {
                            selectedTopic = topic
                        } label: {
                            Text(topic.label)
                                .font(.caption.bold())
                                .foregroundStyle(active ? .white : Theme.ink)
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 9)
                                .padding(.horizontal, 8)
                                .background(active ? Theme.greenBright : Theme.card)
                                .clipShape(RoundedRectangle(cornerRadius: 10))
                                .overlay(
                                    RoundedRectangle(cornerRadius: 10)
                                        .stroke(active ? Theme.greenEdge : Theme.edge, lineWidth: 1)
                                )
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("v13-feedback-topic-\(topic.rawValue)")
                    }
                }
            }

            VStack(alignment: .leading, spacing: 8) {
                Text(L10n.t("ひとことメモ（任意）", "Quick note (optional)"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                TextField(
                    L10n.t("最後に使ったとき、何がよかった・困りましたか?", "What worked well or felt frustrating last time?"),
                    text: $note,
                    axis: .vertical
                )
                .lineLimit(3...6)
                .padding(12)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Theme.edge, lineWidth: 1))
                .accessibilityIdentifier("v13-feedback-note")
                Text(L10n.t(
                    "アプリでは評価・項目・メモの有無を記録します。メモの本文を届けたいときは、メールで送ってください。",
                    "The app records your rating, topic and whether you wrote a note. We only receive the note itself if you send the email."
                ))
                .font(.footnote)
                .foregroundStyle(Theme.grey)
            }

            Button {
                submit()
            } label: {
                Text(L10n.t("評価と項目を送る", "Submit rating and topic"))
                    .font(.headline)
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 13)
                    .background(selectedSentiment == nil ? Theme.grey : Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .buttonStyle(.plain)
            .disabled(selectedSentiment == nil)
            .accessibilityIdentifier("v13-feedback-submit")

            if let mail = FeedbackInvite.mailURL(sentiment: selectedSentiment, topic: selectedTopic, note: note) {
                Button {
                    openURL(mail)
                } label: {
                    Label(
                        L10n.t("つくっている人にメールで詳しく送る", "Email the founders directly"),
                        systemImage: "envelope"
                    )
                    .font(.footnote.bold())
                    .foregroundStyle(Theme.grey)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 8)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("v13-feedback-email-fallback")
            }
        }
    }

    private var thankYouSection: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(L10n.t("ありがとうございます!", "Thank you!"))
                .font(.title3.bold())
                .foregroundStyle(Theme.ink)
            Text(L10n.t(
                "詳しいご感想やメモは、下のボタンでメールを開き、内容を確認してから送信できます。",
                "To share more details or your note, open the email below, review it and send it."
            ))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)

            if let mail = FeedbackInvite.mailURL(sentiment: selectedSentiment, topic: selectedTopic, note: note) {
                Button {
                    openURL(mail)
                } label: {
                    Label(
                        L10n.t("創業者にメールで詳しく伝える", "Send details by email"),
                        systemImage: "envelope.fill"
                    )
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("v13-feedback-thankyou-email")
            }

            Button {
                dismiss()
            } label: {
                Text(closeLabel)
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Theme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 1))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-feedback-thankyou-done")
        }
        .accessibilityIdentifier("v13-feedback-thankyou")
    }

    private func submit() {
        guard let sentiment = selectedSentiment else { return }
        let hasNote = !note.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        V13Analytics.feedbackSubmitted(
            sentiment: sentiment.rawValue,
            topic: selectedTopic.rawValue,
            hasNote: hasNote,
            surface: surface
        )
        FeedbackInvite.close()
        submitted = true
        onSubmitted?()
    }
}

/// ホームのチャット内に一度だけ出すお願いカード。
struct FeedbackInviteCard: View {
    @Binding var showSheet: Bool
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("使ってみて、どうだった?", "How is Anicca going for you?"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("つくっている人に、正直な感想を教えてください。やめたくなった理由も大歓迎です。",
                                "Tell the people who make it what you honestly think, including anything that made you want to stop."))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer(minLength: 8)
                Button {
                    V13Analytics.feedbackSkipped(surface: "card")
                    onClose()
                } label: {
                    Image(systemName: "xmark")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.grey)
                        .padding(6)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(L10n.t("閉じる", "Close"))
                .accessibilityIdentifier("v13-feedback-close")
            }
            Button {
                showSheet = true
            } label: {
                Text(L10n.t("感想を送る", "Send feedback"))
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 9)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .background(RoundedRectangle(cornerRadius: 12).fill(Theme.greenEdge).offset(y: 3))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-feedback-send")
        }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
        .accessibilityIdentifier("v13-feedback-card")
        .sheet(isPresented: $showSheet) {
            V13FeedbackSheet(surface: "card") {
                onClose()
            }
        }
    }
}
