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
    private static let offerDayKey = "v13.feedbackInvite.offerDay"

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
                   closed: defaults.bool(forKey: closedKey) || defaults.string(forKey: offerDayKey) != nil)
    }

    /// 判定だけの純関数(テストしやすいように分けている)。
    static func shouldShow(activeDays: Int, closed: Bool) -> Bool {
        !closed && activeDays >= activeDaysBeforeAsking
    }

    /// 送った・閉じた、どちらでも二度と出さない(お願いは一度だけ)。
    static func close(defaults: UserDefaults = .standard) {
        defaults.set(true, forKey: closedKey)
    }

    /// 画面が出た日だけ、ほかのお願いを休む。回答やその内容には依存しない。
    static func markOffered(_ date: Date = Date(), defaults: UserDefaults = .standard) {
        defaults.set(dayString(date), forKey: offerDayKey)
    }

    /// 通知に譲った表示だけを戻す。自分で送ったり閉じたりした記録は消さない。
    static func withdrawOffer(defaults: UserDefaults = .standard) {
        defaults.removeObject(forKey: offerDayKey)
    }

    static func offered(on date: Date = Date(), defaults: UserDefaults = .standard) -> Bool {
        defaults.string(forKey: offerDayKey) == dayString(date)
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

    private static func dayString(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

/// 長老の顔をひとつ押すだけで送れる感想の画面（メール未設定でも終わる）。
struct V13FeedbackSheet: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL

    let surface: String
    let onSubmitted: (() -> Void)?
    @Binding private var editing: Bool

    @State private var sentiment: FeedbackInvite.Sentiment?
    @State private var topics: Set<FeedbackInvite.Topic> = []
    @State private var note = ""
    @State private var submitted = false

    private var hasNote: Bool { !note.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }

    init(surface: String, editing: Binding<Bool> = .constant(false), onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self._editing = editing
        self.onSubmitted = onSubmitted
    }

    var body: some View {
        ZStack {
            if submitted { thanks } else { form }
        }
        .onChange(of: sentiment != nil || !topics.isEmpty || !note.isEmpty) { began in
            if began { editing = true }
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
                .padding(AstryxTokens.space.s3)
                .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
                .accessibilityLabel(L10n.t6(ko: "짧은 메모", ja: "ひとことメモ", en: "Note", es: "Nota", fr: "Note", de: "Notiz", ptBR: "Nota"))
                .accessibilityIdentifier("v13-feedback-note")
            Text(L10n.t6(ko: "앱에는 평가, 항목, 메모 작성 여부만 기록됩니다. 메모 내용은 이메일을 보내야 전달됩니다.",
                         ja: "アプリでは評価・項目・メモの有無を記録します。メモの本文は、次の画面のメールで届きます。",
                         en: "The app records your rating, topics and whether you wrote a note. The note itself reaches us by email, on the next screen.",
                         es: "La app registra tu valoración, los temas y si escribiste una nota. La nota nos llega por correo, en la siguiente pantalla.",
                         fr: "L’app note ton avis, les sujets et si tu as écrit un mot. Le mot lui-même nous parvient par e-mail, à l’écran suivant.",
                         de: "Die App speichert deine Bewertung, die Themen und ob du etwas notiert hast. Die Notiz selbst kommt per E-Mail, auf der nächsten Seite.",
                         ptBR: "O app registra sua avaliação, os temas e se você escreveu uma nota. A nota em si chega por e-mail, na próxima tela."))
                .font(ElderFont.small).foregroundStyle(ElderInk.soft).fixedSize(horizontal: false, vertical: true)
        } footer: {
            Button(L10n.t6(ko: "의견 보내기", ja: "感想を送る", en: "Send", es: "Enviar", fr: "Envoyer", de: "Senden", ptBR: "Enviar"), action: submit)
                .buttonStyle(ElderButtonStyle())
                .disabled(sentiment == nil)
                .opacity(sentiment == nil ? 0.45 : 1)
                .accessibilityIdentifier("v13-feedback-submit")
            Button(V13MenuSheet.back) {
                V13Analytics.feedbackSkipped(surface: surface)
                dismiss()
            }
            .buttonStyle(ElderButtonStyle(quiet: true))
            .accessibilityIdentifier("v13-feedback-sheet-close")
        }
        .scrollDismissesKeyboard(.interactively)
    }

    private var thanks: some View {
        ElderPanel(title: L10n.t6(ko: "고맙구나. 잘 받았단다", ja: "ありがとう。とどいたよ", en: "Thank you. It arrived", es: "Gracias. Ha llegado", fr: "Merci. C’est bien arrivé",
                                  de: "Danke. Es ist angekommen", ptBR: "Obrigado. Chegou"),
                   // 書いた言葉は、メールを送った時だけ届く。届いていない言葉を「読む」とは言わない。
                   text: hasNote ? L10n.t6(ko: "쓴 말은 이메일로 보내면 만드는 사람들이 모두 읽는단다.", ja: "書いてくれた言葉は、メールで送ると、作っている人が全部読むよ。",
                                           en: "Send your note by email, and the people who make this read every word.", es: "Envía tu nota por correo y quienes hacen esto leerán cada palabra.",
                                           fr: "Envoie ton mot par e-mail : ceux qui font l’app en lisent chaque ligne.", de: "Schick deine Notiz per E-Mail. Die Menschen hinter der App lesen jedes Wort.",
                                           ptBR: "Envie sua nota por e-mail, e quem faz o app lê cada palavra.") : "",
                   face: "laughing") {
        } footer: {
            Button(surface == "menu" ? L10n.t6(ko: "메뉴로 돌아가기", ja: "メニューにもどる", en: "Back to the menu", es: "Volver al menú", fr: "Retour au menu", de: "Zurück zum Menü", ptBR: "Voltar ao menu") : V13MenuSheet.back) { dismiss() }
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
