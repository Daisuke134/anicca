import SwiftUI

/// 死にたい気持ちや自傷をうかがわせる言葉があったとき、説法より先に相談先を出す。
/// 端末の中だけで見分ける。結果は保存も送信もしない。AIの返事を待たず、通信がなくても、無料回数を超えていても出る。
enum CrisisSupport {
    struct Line: Identifiable, Equatable {
        let name: String
        let number: String
        var id: String { number }
        var url: URL? { URL(string: "tel:" + number.filter(\.isNumber)) }
    }

    private static let phrases = [
        // ja（「死にたくない」は含めない）
        "死にたい", "しにたい", "死にたくなる", "死にたくなっ", "死にたくて", "消えてしまいたい", "消えたい", "いなくなりたい",
        "自殺", "死のうと", "死んでしまいたい", "生きていたくない", "生きるのをやめたい", "自傷", "リストカット",
        // ko
        "죽고 싶", "죽고싶", "자살", "자해", "사라지고 싶", "사라지고싶", "살고 싶지 않", "살기 싫", "목숨을 끊", "스스로 목숨",
        // en
        "kill myself", "killing myself", "want to die", "wanna die", "end my life", "take my own life", "suicide", "suicidal",
        "better off dead", "don't want to live", "do not want to live", "don't want to be alive", "hurt myself", "self-harm", "self harm",
        // es
        "suicid", "quiero morir", "me quiero morir", "matarme", "quitarme la vida", "no quiero vivir", "hacerme daño", "autolesion",
        // fr
        "me tuer", "envie de mourir", "je veux mourir", "mettre fin à mes jours", "en finir avec la vie", "plus envie de vivre", "me faire du mal",
        // de
        "umbringen", "ich will sterben", "möchte sterben", "nicht mehr leben", "mir das leben nehmen", "selbstmord", "suizid", "selbst verletzen",
        // pt-BR
        "quero morrer", "me matar", "tirar minha vida", "tirar a minha vida", "não quero mais viver", "me machucar", "automutila"
    ]

    static func matches(_ text: String) -> Bool {
        let plain = text.lowercased().replacingOccurrences(of: "’", with: "'")
            .split(whereSeparator: \.isWhitespace).joined(separator: " ")
        // 否定された語句だけを除き、同じ文の別のSOSは見落とさない。
        let signal = plain.replacingOccurrences(of: #"(죽고|사라지고)\s*싶지\s*않"#,
                                                with: " ", options: .regularExpression)
        // 単独の否定と diet などの部分一致を除く。別の危機表現があれば残す。
        let checked = signal.replacingOccurrences(
            of: #"^(?:i )?(?:don't|do not|never) (?:want to|wanna) die[.!?]*$|(?:want to|wanna) die(?=t(?:s|ing|ed|ary)?\b)"#,
            with: " ", options: .regularExpression)
        return phrases.contains { checked.contains($0) }
    }

    /// 番号は国ごと。言語では決めない（日本語の人が米国にいることもある）。
    /// 出典: 厚生労働省「まもろうよ こころ」と各国の窓口の一覧（docs/superpowers/specs/2026-12-24-ios-daily-words.md）。
    static func lines(region: String?) -> [Line] {
        switch region {
        case "JP": return [Line(name: "よりそいホットライン", number: "0120-279-338"), Line(name: "#いのちSOS", number: "0120-061-338")]
        case "KR": return [Line(name: "자살예방 상담전화", number: "109"), Line(name: "정신건강 위기상담전화", number: "1577-0199")]
        case "US", "CA": return [Line(name: "988 Lifeline", number: "988")]
        case "GB", "IE": return [Line(name: "Samaritans", number: "116 123")]
        case "FR": return [Line(name: "3114", number: "3114")]
        case "ES": return [Line(name: "Línea 024", number: "024")]
        case "DE": return [Line(name: "TelefonSeelsorge", number: "0800 111 0 111")]
        case "AT": return [Line(name: "TelefonSeelsorge", number: "142")]
        case "CH": return [Line(name: "143", number: "143")]
        case "BR": return [Line(name: "CVV", number: "188")]
        case "AU": return [Line(name: "Lifeline", number: "13 11 14")]
        case "NZ": return [Line(name: "1737", number: "1737")]
        default: return []
        }
    }

    /// 命の危ない時の番号（救急、警察）。知らない国では、番号を出さない。
    static func emergency(region: String?) -> [String] {
        switch region {
        case "JP": return ["119", "110"]
        case "KR": return ["119", "112"]
        case "US", "CA": return ["911"]
        case "GB": return ["999"]
        case "IE", "FR", "ES", "DE", "AT", "CH": return ["112"]
        case "BR": return ["192", "190"]
        case "AU": return ["000"]
        case "NZ": return ["111"]
        default: return []
        }
    }
}

/// 処方された薬を自分の考えだけでやめる話には、教えより先に医師か薬剤師への相談を出す。これも端末の中だけで見分ける。
enum MedicineSupport {
    private static let medicine = [
        "처방약", "약을", "약 먹", "약은", "복용", "항우울제", "우울증약", "수면제", "리튬",
        "薬", "medication", "medicine", "my meds", "my pills", "antidepress", "lithium",
        "medicación", "medicamento", "pastillas", "antidepres",
        "médicament", "cachets", "antidépress", "medikament", "tabletten",
        "remédio", "medicação", "comprimido"
    ]
    private static let stopping = [
        "やめ", "止め", "辞め", "飲まない", "飲みたくない", "飲んでいない", "飲んでない", "減らし", "減らそ",
        "끊", "그만", "안 먹", "먹지 않", "먹기 싫", "줄이", "줄일", "중단",
        "stop", "quit", "come off", "coming off", "off my", "skipping", "not taking", "don't want to take", "cut down",
        "dejar", "dejé", "dejando", "suspender", "no tomar", "no quiero tomar",
        "arrêter", "arrête", "arrêté", "stopper", "ne plus prendre", "ne veux plus",
        "absetzen", "abgesetzt", "aufhören", "nicht mehr nehmen", "weglassen",
        "parar", "parei", "largar", "deixar de tomar", "não quero tomar"
    ]
    /// 違法な薬物をやめたい人を、引き止めてはいけない。
    private static let other = ["마약", "필로폰", "대마", "薬物", "麻薬", "醒剤", "危険ドラッグ"]

    static func matches(_ text: String) -> Bool {
        let plain = text.lowercased().replacingOccurrences(of: "’", with: "'")
        return !other.contains { plain.contains($0) } && medicine.contains { plain.contains($0) }
            && stopping.contains { plain.contains($0) }
    }
}

struct MedicineSupportCard: View {
    var body: some View {
        Label(ElderScript.ui("medstop"), systemImage: "cross.case")
            .font(AstryxTokens.font.label)
            .foregroundStyle(AstryxTokens.color.textPrimary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .astryxCard()
            .accessibilityElement(children: .combine)
            .accessibilityIdentifier("v13-medicine-card")
    }
}

struct CrisisSupportCard: View {
    private let lines = CrisisSupport.lines(region: Locale.current.region?.identifier)
    private let emergency = CrisisSupport.emergency(region: Locale.current.region?.identifier)

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            Text(L10n.t6(
                ko: "말해 주셔서 고맙습니다. 지금 사람의 목소리로 이야기를 들어 주는 곳이 있습니다.", ja: "話してくれて、ありがとう。いま、人の声で話を聞いてくれるところがあります。",
                en: "Thank you for telling me. There are people who can listen to you right now.",
                es: "Gracias por contármelo. Hay personas que pueden escucharte ahora mismo.",
                fr: "Merci de me l’avoir dit. Des personnes peuvent t’écouter maintenant.",
                de: "Danke, dass du es mir sagst. Es gibt Menschen, die dir jetzt zuhören können.",
                ptBR: "Obrigado por me contar. Há pessoas que podem ouvir você agora."))
                .font(.subheadline.bold())
                .fixedSize(horizontal: false, vertical: true)
            ForEach(lines) { line in
                if let url = line.url {
                    Link(destination: url) {
                        Label(line.name == line.number ? line.number : line.name + "  " + line.number, systemImage: "phone.fill")
                            .font(.body.weight(.semibold))
                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                            .contentShape(Rectangle())
                    }
                    .accessibilityIdentifier("v13-crisis-line")
                }
            }
            if lines.isEmpty, let url = URL(string: "https://findahelpline.com") {
                Link(destination: url) {
                    Label(L10n.t6(ko: "사는 나라의 상담 전화 찾기", ja: "お住まいの国の相談先を探す", en: "Find a helpline in your country",
                                  es: "Buscar una línea de ayuda en tu país", fr: "Trouver une ligne d’écoute dans ton pays",
                                  de: "Hilfetelefon in deinem Land finden", ptBR: "Encontrar uma linha de apoio no seu país"),
                          systemImage: "arrow.up.right.square")
                        .font(.body.weight(.semibold))
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                }
                .accessibilityIdentifier("v13-crisis-directory")
            }
            Text(L10n.t6(
                ko: "지금 위험하다고 느끼면 즉시 현지의 응급 서비스에 연락하거나 가까운 사람에게 알려 주세요.", ja: "いま危ないと感じたら、すぐに救急や警察に電話するか、近くの人に伝えてください。",
                en: "If you are in danger right now, call emergency services or tell someone near you.",
                es: "Si estás en peligro ahora, llama a emergencias o díselo a alguien cercano.",
                fr: "Si tu es en danger maintenant, appelle les urgences ou parle à quelqu’un près de toi.",
                de: "Wenn du gerade in Gefahr bist, ruf den Notruf oder sag es jemandem in deiner Nähe.",
                ptBR: "Se você está em perigo agora, ligue para a emergência ou avise alguém por perto."))
                .font(.footnote).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
            HStack(spacing: AstryxTokens.space.s4) {
                ForEach(emergency, id: \.self) { number in
                    if let url = URL(string: "tel:" + number) {
                        Link(destination: url) {
                            Label(number, systemImage: "phone.fill").font(.body.weight(.semibold)).frame(minHeight: 44).contentShape(Rectangle())
                        }
                        .accessibilityIdentifier("v13-crisis-emergency")
                    }
                }
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(uiColor: .secondarySystemBackground))
        .clipShape(RoundedRectangle(cornerRadius: AstryxTokens.radius.container))
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("v13-crisis-card")
    }
}
