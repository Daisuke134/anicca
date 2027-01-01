import SwiftUI

/// ユーザーに直接「使ってみてどうだったか」を聞く入口。
///
/// 手本: YC Startup School「How to Talk to Users」(Eric Migicovsky, The Mom Test が土台)と、
/// Coinbase のブライアン・アームストロングが初期登録者5人に電話で話を聞き、
/// 「買うビットコインを持っていない」という声から Buy ボタンを足した話。
/// - 使い始めて数日たった人に、こちらから一度だけお願いする(受け身のメニューだけにしない)。
/// - メールアプリ未設定のユーザーでも1タップで感想を送れるアプリ内シートを用意しつつ、
///   書いた言葉は、そのまま作っている人へのメールの下書きへ繋ぐ。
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

        var face: String {
            switch self {
            case .helpful: return "laughing"
            case .okay: return "blink"
            case .frustrated: return "sad"
            }
        }

        var label: String {
            switch self {
            case .helpful: return L10n.t6(ko: "좋았어요", ja: "よかった", en: "Good", es: "Bien", fr: "Bien", de: "Gut", ptBR: "Bom")
            case .okay: return L10n.t6(ko: "보통이에요", ja: "ふつう", en: "Okay", es: "Normal", fr: "Moyen", de: "Okay", ptBR: "Normal")
            case .frustrated: return L10n.t6(ko: "개선해 주세요", ja: "改善してほしい", en: "Needs work", es: "Mejorable", fr: "À améliorer", de: "Ausbaufähig", ptBR: "Pode melhorar")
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
            case .replies: return L10n.t6(ko: "노스님의 말", ja: "長老の言葉", en: "The elder’s words", es: "Las palabras del anciano",
                                          fr: "Les mots de l’ancien", de: "Die Worte des Alten", ptBR: "As palavras do ancião")
            case .timing: return L10n.t6(ko: "알림 시각", ja: "知らせの時刻", en: "Notification times", es: "La hora de los avisos",
                                         fr: "L’heure des notifications", de: "Zeit der Mitteilungen", ptBR: "Horário dos avisos")
            case .design: return L10n.t6(ko: "사용 편의성", ja: "使いやすさ", en: "Ease of use", es: "Facilidad de uso", fr: "Facilité d’usage", de: "Bedienung", ptBR: "Facilidade de uso")
            case .bug: return L10n.t6(ko: "오류", ja: "不具合", en: "A bug", es: "Un fallo", fr: "Un bug", de: "Ein Fehler", ptBR: "Um erro")
            case .other: return L10n.t6(ko: "기타", ja: "その他", en: "Other", es: "Otro", fr: "Autre", de: "Sonstiges", ptBR: "Outro")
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

    /// 書いたメモと、三つの見出しを入れたメールの下書き。
    static func mailURL(note: String) -> URL? {
        var c = URLComponents()
        c.scheme = "mailto"
        c.path = contactEmail
        let note = note.trimmingCharacters(in: .whitespacesAndNewlines)
        let template = L10n.t6(ko: "좋았던 점:\n\n불편했던 점:\n\n있었으면 하는 것:\n", ja: "よかった所：\n\nこまった所：\n\nほしい物：\n",
                               en: "What was good:\n\nWhat was hard:\n\nWhat you want:\n", es: "Lo bueno:\n\nLo difícil:\n\nLo que quieres:\n",
                               fr: "Ce qui était bien :\n\nCe qui était difficile :\n\nCe que tu voudrais :\n", de: "Was gut war:\n\nWas schwierig war:\n\nWas du dir wünschst:\n",
                               ptBR: "O que foi bom:\n\nO que foi difícil:\n\nO que você quer:\n")
        c.queryItems = [
            URLQueryItem(name: "subject", value: L10n.t("アニッチャの感想", "Anicca feedback", ko: "아니짜 사용 후기")),
            URLQueryItem(name: "body", value: note.isEmpty ? template : note + "\n\n" + template),
        ]
        return c.url
    }

    /// サーバーが受け取るのは2000字まで。評価と項目の分を残す。入力の所で止め、だまって切らない。
    static let noteLimit = 1800

    /// サーバーへ送る文。評価と項目を先頭に付けるので、短いメモでもそのまま通る。だれが書いたかは付けない。
    static func message(sentiment: Sentiment, topics: [String], note: String) -> String {
        let note = note.trimmingCharacters(in: .whitespacesAndNewlines)
        return String("[\(sentiment.rawValue)] \(topics.isEmpty ? "none" : topics.sorted().joined(separator: ","))\n\n\(note)".prefix(2000))
    }

    /// メモの本文を、作っている人へ届ける。届いた時だけtrue。
    static func send(_ text: String) async -> Bool {
        var request = URLRequest(url: AppConfig.proxyBaseURL.appendingPathComponent("mobile/feedback"), timeoutInterval: 12)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: [
            "text": text, "locale": L10n.lang,
            "appVersion": Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "",
        ])
        guard let (_, response) = try? await URLSession.shared.data(for: request) else { return false }
        // 202は「あとで送る」。作っている人に届いたと言えるのは、200だけ。
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private static func dayString(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

/// 長老の顔をひとつ押すだけで送れる感想の画面。メモの本文も、そのまま届く。
struct V13FeedbackSheet: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL

    let surface: String
    let onSubmitted: (() -> Void)?

    @State private var sentiment: FeedbackInvite.Sentiment?
    @State private var topics: Set<FeedbackInvite.Topic> = []
    @State private var note = ""
    @State private var submitted = false
    @State private var sending = false
    /// メモの本文が届いたか。メモがない時は、いつも届いたとみなす。
    @State private var arrived = true

    private var hasNote: Bool { !note.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }

    init(surface: String, onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self.onSubmitted = onSubmitted
    }

    var body: some View {
        ZStack {
            if submitted { thanks } else { form }
        }
        .background(Color.clear.accessibilityIdentifier("v13-feedback-sheet"))
    }

    private var form: some View {
        ElderPanel(title: L10n.t6(ko: "써 보니 어땠니?", ja: "使ってみて、どうだった？", en: "How has it been?", es: "¿Qué tal te ha ido?", fr: "Comment ça s’est passé ?",
                                  de: "Wie war es bisher?", ptBR: "Como tem sido?")) {
            HStack(alignment: .top, spacing: AstryxTokens.space.s2) {
                ForEach(FeedbackInvite.Sentiment.allCases) { item in
                    Button { sentiment = item } label: {
                        VStack(spacing: AstryxTokens.space.s2) {
                            ElderFace(face: item.face).frame(height: 90)
                            Text(item.label).font(ElderFont.small).elderThick().multilineTextAlignment(.center)
                        }
                        .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(FeedbackChoice(on: sentiment == item))
                    .accessibilityIdentifier("v13-feedback-sentiment-\(item.rawValue)")
                }
            }
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 140), spacing: AstryxTokens.space.s2)], spacing: AstryxTokens.space.s2) {
                ForEach(FeedbackInvite.Topic.allCases) { topic in
                    Button { topics.formSymmetricDifference([topic]) } label: {
                        Text(topic.label).font(ElderFont.small).elderThick().multilineTextAlignment(.center).frame(maxWidth: .infinity, minHeight: AstryxTokens.space.s5)
                    }
                    .buttonStyle(FeedbackChoice(on: topics.contains(topic)))
                    .accessibilityIdentifier("v13-feedback-topic-\(topic.rawValue)")
                }
            }
            TextField(L10n.t6(ko: "짧은 메모(없어도 괜찮아)", ja: "ひとことメモ（なくてもいい）", en: "A short note (optional)", es: "Una nota breve (opcional)",
                              fr: "Un petit mot (facultatif)", de: "Eine kurze Notiz (freiwillig)", ptBR: "Uma nota curta (opcional)"), text: $note, axis: .vertical)
                .font(ElderFont.label)
                .lineLimit(3...6)
                .onChange(of: note) { text in
                    if text.count > FeedbackInvite.noteLimit { note = String(text.prefix(FeedbackInvite.noteLimit)) }
                }
                .padding(AstryxTokens.space.s3)
                .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
                .accessibilityLabel(L10n.t6(ko: "짧은 메모", ja: "ひとことメモ", en: "Note", es: "Nota", fr: "Note", de: "Notiz", ptBR: "Nota"))
                .accessibilityIdentifier("v13-feedback-note")
            Text(L10n.t6(ko: "평가와 항목과 메모가 만드는 사람들에게 전해진단다. 메모에는 이름이나 번호를 붙이지 않아.",
                         ja: "評価と項目とメモが、つくっている人にとどくよ。メモに、名前や番号は付けない。",
                         en: "Your rating, topics and note go to the people who make this. No name or ID is attached to the note.",
                         es: "Tu valoración, los temas y la nota llegan a quienes hacen la app. La nota va sin nombre ni número.",
                         fr: "Ton avis, les sujets et ton mot vont à ceux qui font l’app. Le mot part sans nom ni numéro.",
                         de: "Bewertung, Themen und Notiz gehen an die Menschen hinter der App. Die Notiz trägt weder Namen noch Nummer.",
                         ptBR: "Sua avaliação, os temas e a nota chegam a quem faz o app. A nota vai sem nome nem número."))
                .font(ElderFont.small).foregroundStyle(ElderInk.soft).fixedSize(horizontal: false, vertical: true)
        } footer: {
            Button(L10n.t6(ko: "의견 보내기", ja: "感想を送る", en: "Send", es: "Enviar", fr: "Envoyer", de: "Senden", ptBR: "Enviar"), action: submit)
                .buttonStyle(ElderButtonStyle())
                .disabled(sentiment == nil || sending)
                .opacity(sentiment == nil || sending ? 0.45 : 1)
                .accessibilityIdentifier("v13-feedback-submit")
            Button(V13MenuSheet.back) {
                V13Analytics.feedbackSkipped(surface: surface)
                dismiss()
            }
            .buttonStyle(ElderButtonStyle(quiet: true))
            .disabled(sending)
            .accessibilityIdentifier("v13-feedback-sheet-close")
        }
        .scrollDismissesKeyboard(.interactively)
        // 送っている間に閉じると、とどかなかった時に伝えられない。
        .interactiveDismissDisabled(sending)
    }

    private var thanks: some View {
        ElderPanel(title: arrived ? L10n.t6(ko: "고맙구나. 잘 받았단다", ja: "ありがとう。とどいたよ", en: "Thank you. It arrived", es: "Gracias. Ha llegado", fr: "Merci. C’est bien arrivé",
                                            de: "Danke. Es ist angekommen", ptBR: "Obrigado. Chegou")
                                  : L10n.t6(ko: "메모는 아직 도착하지 않았어", ja: "メモは、まだとどいていない", en: "Your note hasn’t arrived yet", es: "Tu nota aún no ha llegado", fr: "Ton mot n’est pas encore arrivé",
                                            de: "Deine Notiz ist noch nicht da", ptBR: "Sua nota ainda não chegou"),
                   // 届いた時だけ「読む」と言う。届かない時は、同じ言葉をメールで送れるようにする。
                   text: !arrived ? L10n.t6(ko: "아래에서 이메일로 보내면, 쓴 말이 그대로 전해진단다.", ja: "下のメールで送ると、書いた言葉が、そのままとどくよ。",
                                            en: "Send it by email below. Your words are already in it.", es: "Envíala por correo aquí abajo. Tus palabras ya están dentro.",
                                            fr: "Envoie-le par e-mail ci-dessous. Tes mots y sont déjà.", de: "Schick sie unten per E-Mail. Deine Worte stehen schon drin.",
                                            ptBR: "Envie por e-mail abaixo. Suas palavras já estão lá.")
                       : hasNote ? L10n.t6(ko: "쓴 말은 만드는 사람들이 모두 읽는단다.", ja: "書いてくれた言葉は、つくっている人が全部読むよ。",
                                           en: "The people who make this read every word.", es: "Quienes hacen esto leen cada palabra.",
                                           fr: "Ceux qui font l’app en lisent chaque mot.", de: "Die Menschen hinter der App lesen jedes Wort.",
                                           ptBR: "Quem faz o app lê cada palavra.") : "",
                   face: "laughing") {
        } footer: {
            Button(L10n.t6(ko: "메뉴로 돌아가기", ja: "メニューにもどる", en: "Back to the menu", es: "Volver al menú", fr: "Retour au menu", de: "Zurück zum Menü", ptBR: "Voltar ao menu")) { dismiss() }
                .buttonStyle(ElderButtonStyle())
                .accessibilityIdentifier("v13-feedback-thankyou-done")
            if let mail = FeedbackInvite.mailURL(note: note) {
                Button(L10n.t6(ko: "이메일로 자세히 알리기", ja: "メールで、くわしく伝える", en: "Write more by email", es: "Contar más por correo", fr: "En dire plus par e-mail",
                               de: "Mehr per E-Mail schreiben", ptBR: "Contar mais por e-mail")) { openURL(mail) }
                    .buttonStyle(ElderButtonStyle(faint: true))
                    .accessibilityIdentifier("v13-feedback-thankyou-email")
            }
        }
    }

    private func submit() {
        guard let sentiment else { return }
        V13Analytics.feedbackSubmitted(
            sentiment: sentiment.rawValue,
            topic: topics.isEmpty ? "none" : topics.map(\.rawValue).sorted().joined(separator: ","),
            hasNote: hasNote,
            surface: surface
        )
        FeedbackInvite.close()
        guard hasNote else { return finish(arrived: true) }
        sending = true
        let text = FeedbackInvite.message(sentiment: sentiment, topics: topics.map(\.rawValue), note: note)
        Task { @MainActor in finish(arrived: await FeedbackInvite.send(text)) }
    }

    private func finish(arrived: Bool) {
        self.arrived = arrived
        sending = false
        submitted = true
        onSubmitted?()
    }
}

/// 感想の、押して選ぶ札。選んだ物は灯の色の枠で見せる。
private struct FeedbackChoice: ButtonStyle {
    let on: Bool

    func makeBody(configuration: Configuration) -> some View {
        let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
        configuration.label
            .padding(AstryxTokens.space.s3)
            .background(shape.fill(ElderInk.veil))
            .overlay { if on { shape.strokeBorder(ElderInk.lamp, lineWidth: AstryxTokens.size.selectedBorderWidth) } }
            .contentShape(shape)
            .accessibilityAddTraits(on ? .isSelected : [])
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
                    Text(L10n.t("使ってみて、どうだった?", "How is Anicca going for you?", ko: "사용해 보니 어땠나요?"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("つくっている人に、正直な感想を教えてください。やめたくなった理由も大歓迎です。",
                                "Tell the people who make it what you honestly think, including anything that made you want to stop.",
                                ko: "개발팀에 솔직한 의견을 들려주세요. 그만 쓰고 싶었던 이유도 알려 주세요."))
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
                .accessibilityLabel(L10n.t("閉じる", "Close", ko: "닫기"))
                .accessibilityIdentifier("v13-feedback-close")
            }
            Button {
                showSheet = true
            } label: {
                Text(L10n.t("感想を送る", "Send feedback", ko: "의견 보내기"))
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
