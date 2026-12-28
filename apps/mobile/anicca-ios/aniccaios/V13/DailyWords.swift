import SwiftUI
import UIKit
import UserNotifications

/// 毎日のひとこと。本人が選んだ気がかりに合わせて、長老の短い言葉を通知で届ける。
/// 文は daily-words.json の書き下ろしで、ref は考えのもとにした教えの場所。経典の引用や訳文ではない。
struct DailyWord: Codable, Equatable, Identifiable {
    let id: String
    let theme: String
    let ref: String
    let ja, en, es, fr, de, ptBR: String
    let ko: String?

    enum CodingKeys: String, CodingKey {
        case id, theme, ref, ja, en, es, fr, de, ko
        case ptBR = "pt-BR"
    }

    var text: String { L10n.t6(ko: ko, ja: ja, en: en, es: es, fr: fr, de: de, ptBR: ptBR) }

    /// AIの長老が、その人のために書いた鐘の文。
    static func planned(_ text: String) -> DailyWord {
        DailyWord(id: "plan", theme: "plan", ref: "", ja: text, en: text, es: text, fr: text, de: text, ptBR: text, ko: text)
    }

    /// 「法句経 5」のような、教えの場所の読み方。
    var source: String {
        let parts = ref.split(separator: " ", maxSplits: 1).map(String.init)
        guard parts.count == 2 else { return ref }
        let japanese = ["Dhp": "法句経", "MN": "中部", "SN": "相応部", "AN": "増支部",
                        "DN": "長部", "Snp": "スッタニパータ", "Iti": "如是語経"]
        if L10n.lang == "ja" { return (japanese[parts[0]] ?? parts[0]) + " " + parts[1] }
        if L10n.lang == "ko" {
            let korean = ["Dhp": "법구경", "MN": "맛지마 니까야", "SN": "상윳따 니까야", "AN": "앙굿따라 니까야",
                          "DN": "디가 니까야", "Snp": "숫따니빠따", "Iti": "이띠붓따까"]
            return (korean[parts[0]] ?? parts[0]) + " " + parts[1]
        }
        return parts[0] == "Dhp" ? "Dhammapada " + parts[1] : ref
    }

    static let all: [DailyWord] = {
        guard let url = Bundle.main.url(forResource: "daily-words", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let words = try? JSONDecoder().decode([DailyWord].self, from: data) else { return [] }
        return words
    }()
}

enum DailyWordTheme: String, CaseIterable, Codable, Identifiable {
    case worry, anger, regret, clinging, lonely, any

    var id: String { rawValue }

    var label: String {
        switch self {
        case .worry:
            return L10n.t6(ko: "걱정이 많고 생각이 꼬리를 물 때", ja: "不安・考えすぎ", en: "Worry and overthinking", es: "Preocupación y darle vueltas a todo",
                           fr: "Inquiétude et ruminations", de: "Sorgen und Grübeln", ptBR: "Preocupação e pensar demais")
        case .anger:
            return L10n.t6(ko: "화가 나고 짜증이 날 때", ja: "怒り・いらいら", en: "Anger and irritation", es: "Ira e irritación",
                           fr: "Colère et agacement", de: "Wut und Gereiztheit", ptBR: "Raiva e irritação")
        case .regret:
            return L10n.t6(ko: "후회하며 나를 탓할 때", ja: "後悔・自分を責める", en: "Regret and self-blame", es: "Arrepentimiento y culpa",
                           fr: "Regrets et culpabilité", de: "Reue und Selbstvorwürfe", ptBR: "Arrependimento e culpa")
        case .clinging:
            return L10n.t6(ko: "마음을 놓기 어려울 때", ja: "手放せない気持ち", en: "Things I can’t let go of", es: "Lo que no consigo soltar",
                           fr: "Ce que je n’arrive pas à lâcher", de: "Was ich nicht loslassen kann", ptBR: "O que não consigo soltar")
        case .lonely:
            return L10n.t6(ko: "외롭거나 관계가 힘들 때", ja: "さみしさ・人との関係", en: "Loneliness and relationships", es: "Soledad y relaciones",
                           fr: "Solitude et relations", de: "Einsamkeit und Beziehungen", ptBR: "Solidão e relacionamentos")
        case .any:
            return L10n.t6(ko: "여러 가지 이야기를 듣고 싶어요", ja: "いろいろ聞きたい", en: "A bit of everything", es: "Un poco de todo",
                           fr: "Un peu de tout", de: "Von allem etwas", ptBR: "Um pouco de tudo")
        }
    }

    /// 既存の「選んだ希望の区分」。チャットを開いたときの長老のひとことも、同じ気がかりに合わせる。
    var preference: String? {
        switch self {
        case .worry, .anger: return "calm"
        case .regret: return "self_love"
        case .clinging: return "letting_go"
        case .lonely, .any: return nil
        }
    }
}

/// 本人が選んだテーマ、回数、時刻と、時刻を長老にまかせるか。この端末に本人別で保存し、サーバーには送らない。
struct DailyWordPlan: Codable, Equatable {
    static let countChoices = 1...3

    var theme: DailyWordTheme = .any
    /// 0時からの分。小さい順で、重複なし。
    private(set) var minutes: [Int] = DailyWordPlan.defaults(count: 3)
    /// 時刻を長老にまかせるか。前の版で保存した人は nil で、自分で決めた時刻のまま。
    var auto: Bool?

    /// 自分で決めた時刻。長老にまかせた人は nil。
    var own: [Int]? { auto == true ? nil : minutes }

    init(theme: DailyWordTheme = .any, minutes: [Int] = DailyWordPlan.defaults(count: 3), auto: Bool? = nil) {
        self.theme = theme
        self.auto = auto
        self.minutes = Self.normalized(minutes)
    }

    static func defaults(count: Int) -> [Int] {
        switch count {
        case ...1: return [8 * 60]
        case 2: return [8 * 60, 20 * 60]
        default: return [8 * 60, 12 * 60 + 30, 20 * 60]
        }
    }

    static func normalized(_ values: [Int]) -> [Int] {
        let valid = Array(Set(values.filter { (0..<1440).contains($0) })).sorted().prefix(countChoices.upperBound)
        return valid.isEmpty ? defaults(count: 1) : Array(valid)
    }

    private static func key(_ owner: String) -> String {
        "v13.dailyWords." + DecisionRecordBuilder.sha256Hex(owner)
    }

    static func load(for owner: String, in defaults: UserDefaults = .standard) -> DailyWordPlan? {
        guard let data = defaults.data(forKey: key(owner)),
              let plan = try? JSONDecoder().decode(DailyWordPlan.self, from: data) else { return nil }
        return DailyWordPlan(theme: plan.theme, minutes: plan.minutes, auto: plan.auto)
    }

    @discardableResult
    func save(for owner: String, in defaults: UserDefaults = .standard) -> Bool {
        guard let data = try? JSONEncoder().encode(self) else { return false }
        defaults.set(data, forKey: Self.key(owner))
        return Self.load(for: owner, in: defaults) == self
    }

    @MainActor static var current: DailyWordPlan? {
        DecisionRecorder.shared.account().flatMap { load(for: $0) }
    }

    /// 実際に鳴る鐘。本人が決めていれば、そのまま。決めていなければ、悩みに合う題と、長老が決めた時刻。
    static func effective(saved: DailyWordPlan?, memory: ElderMemory) -> DailyWordPlan {
        DailyWordPlan(theme: saved?.theme ?? DailyWordTheme(rawValue: ElderPath.theme(for: memory.worry)) ?? .any,
                      minutes: ElderPath.minutes(chosen: saved?.own, usual: defaults(count: 3), memory: memory))
    }

    /// 夜の最後の1通は、五戒・善行・瞑想の振り返りに使う。
    static let eveningStart = 17 * 60

    /// その時刻に届ける言葉。最初の1通は選んだ気がかりの教え、夕方以降の最後の1通は振り返り、
    /// 間の時刻は「いま、気づいていますか」と共通の言葉を交互に出す。
    /// 日付と枠だけで決まるので、予約を作り直しても同じ日の文は変わらない。どの回数でも7日は同じ文を出さない。
    func word(at fire: Date, calendar: Calendar, seed: Int, in words: [DailyWord] = DailyWord.all) -> DailyWord? {
        var plain = Calendar(identifier: .gregorian)
        plain.timeZone = calendar.timeZone
        guard let origin = plain.date(from: DateComponents(year: 2026, month: 1, day: 1)),
              let day = plain.dateComponents([.day], from: origin, to: plain.startOfDay(for: fire)).day else { return nil }
        let parts = plain.dateComponents([.hour, .minute], from: fire)
        let minute = (parts.hour ?? 0) * 60 + (parts.minute ?? 0)
        let slot = minutes.firstIndex(of: minute) ?? 0
        let pool: [DailyWord]
        let index: Int
        if slot == 0 {
            pool = theme == .any ? Self.mixed(words) : words.filter { $0.theme == theme.rawValue }
            index = day + seed
        } else if slot == minutes.count - 1, minute >= Self.eveningStart {
            pool = words.filter { $0.theme == "review" }
            index = day + seed
        } else {
            pool = Self.interleaved(["aware", "common"], words)
            let evening = (minutes.last ?? 0) >= Self.eveningStart
            index = day * max(1, minutes.count - (evening ? 2 : 1)) + slot - 1 + seed
        }
        guard !pool.isEmpty else { return nil }
        return pool[((index % pool.count) + pool.count) % pool.count]
    }

    /// テーマを選んでいない人には、日ごとに違うテーマの言葉を順に出す。
    private static func mixed(_ words: [DailyWord]) -> [DailyWord] {
        interleaved(DailyWordTheme.allCases.map(\.rawValue), words)
    }

    private static func interleaved(_ themes: [String], _ words: [DailyWord]) -> [DailyWord] {
        let groups = themes.map { theme in words.filter { $0.theme == theme } }
        let longest = groups.map(\.count).max() ?? 0
        return (0..<longest).flatMap { row in groups.compactMap { row < $0.count ? $0[row] : nil } }
    }

    /// 同じ日に全員が同じ文にならないようにする、本人ごとのずれ。
    static func seed(for owner: String) -> Int {
        Int(DecisionRecordBuilder.sha256Hex(owner).prefix(6), radix: 16) ?? 0
    }
}

/// 長老が決めた鐘と、その理由。設定の画面と、長老が話す画面の両方で使う。
struct ElderBellList: View {
    let memory: ElderMemory

    /// AIの会社へ送ることと、鐘が休む日があること。「まかせる」の前に、一行だけ見せる（App Review Guidelines 5.1.2(i)）。
    /// くわしくはプライバシーポリシー。送るものを変える時は、そちらも直す。
    static var note: String {
        L10n.t6(ko: "네게 맞는 시간을 찾으려고 네 답변과 수행 기록을 AI에 보낸단다.", ja: "あなたに合わせて考えるために、答えと修行の記録をAIに送るよ。",
                en: "To fit it to you, I send your answers and practice record to an AI.",
                es: "Para adaptarlo a ti, envío tus respuestas y tu registro de práctica a una IA.",
                fr: "Pour l’adapter à toi, j’envoie tes réponses et ton suivi de pratique à une IA.",
                de: "Damit es zu dir passt, schicke ich deine Antworten und Übungsdaten an eine KI.",
                ptBR: "Para combinar com você, envio suas respostas e seu registro de prática a uma IA.")
    }

    static var saveError: String {
        L10n.t6(ko: "저장하지 못했어요. 나가기 전에 다시 시도해 주세요.", ja: "保存できませんでした。閉じる前にもう一度お試しください。",
                en: "Couldn’t save your choice. Please try again before leaving.",
                es: "No se guardó tu elección. Inténtalo otra vez antes de salir.",
                fr: "Ton choix n’a pas été enregistré. Réessaie avant de quitter.",
                de: "Deine Wahl wurde nicht gespeichert. Versuche es vor dem Schließen erneut.",
                ptBR: "Não foi possível salvar sua escolha. Tente de novo antes de sair.")
    }

    /// 送る先の会社の名前。「まかせる」と同じ画面に、いつも出す（App Review Guidelines 5.1.2(i)）。
    static var sentTo: String {
        L10n.t6(ko: "OpenRouter와 Anthropic에 보내는 거란다. 가끔은 종을 울리지 않는 날도 있어.", ja: "送り先：OpenRouter、Anthropic。鐘は、ときどき休む。",
                en: "Sent to OpenRouter and Anthropic. Some bells will rest.",
                es: "Se envía a OpenRouter y Anthropic. Alguna campana descansará.",
                fr: "Envoyé à OpenRouter et Anthropic. Certaines cloches se reposeront.",
                de: "Geht an OpenRouter und Anthropic. Manche Glocken ruhen.",
                ptBR: "Enviado a OpenRouter e Anthropic. Alguns sinos vão descansar.")
    }

    /// 明日の分をAIの長老が考えていれば、それを見せる。
    private var plan: ElderPlan? {
        Calendar.current.date(byAdding: .day, value: 1, to: Date()).flatMap {
            ElderPath.planned(memory, on: ElderRecord.dayKey($0), lang: L10n.lang)
        }
    }

    var body: some View {
        if plan?.bells.isEmpty == true {
            Text(L10n.t6(
                ko: "내일은 정기 알림이 없어. 밤 10시 알림은 따로 설정할 수 있어.",
                ja: "明日の予定に、いつもの鐘はないよ。夜10時のひとことは別に設定できるよ。",
                en: "No regular bells are planned for tomorrow. The 10 pm reminder has a separate setting.",
                es: "Mañana no están previstas las campanas habituales. El aviso de las 22:00 se configura aparte.",
                fr: "Les cloches habituelles ne sont pas prévues demain. Le rappel de 22 h se règle séparément.",
                de: "Für morgen sind keine regulären Glocken geplant. Den Hinweis um 22 Uhr stellst du getrennt ein.",
                ptBR: "Não há sinos habituais previstos para amanhã. O lembrete das 22h é configurado à parte."))
        }
        ForEach(ElderPath.bells(memory, usual: DailyWordPlan.defaults(count: 3), plan: plan), id: \.slot) { bell in
            HStack(spacing: AstryxTokens.space.s2) {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                    Text(title(bell))
                    if bell.why != .new {
                        Text(reason(bell)).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                    }
                }
                Spacer(minLength: AstryxTokens.space.s2)
                Text(bell.why == .rest ? "—" : ElderPath.clock(bell.minute)).font(.body.monospacedDigit().bold())
                    .accessibilityHidden(bell.why == .rest)
            }
            .accessibilityElement(children: .combine)
            .accessibilityIdentifier("v13-daily-bell-\(bell.slot)")
        }
    }

    private func title(_ bell: ElderPath.Bell) -> String {
        switch bell.why {
        case .practice: return ElderScript.ui("k.seat")
        case .rest:
            return [L10n.t6(ko: "아침 종은 쉬어 가요", ja: "朝の鐘は、休み", en: "No morning bell", es: "Sin campana por la mañana", fr: "Pas de cloche le matin", de: "Keine Morgenglocke", ptBR: "Sem sino de manhã"),
                    L10n.t6(ko: "한낮의 종은 쉬어 가요", ja: "昼の鐘は、休み", en: "No midday bell", es: "Sin campana a mediodía", fr: "Pas de cloche à midi", de: "Keine Mittagsglocke", ptBR: "Sem sino ao meio-dia"),
                    L10n.t6(ko: "저녁 종은 쉬어 가요", ja: "夜の鐘は、休み", en: "No evening bell", es: "Sin campana por la noche", fr: "Pas de cloche le soir", de: "Keine Abendglocke", ptBR: "Sem sino à noite")][bell.slot]
        default:
            return L10n.t6(ko: "알아차림의 종", ja: "気づきの鐘", en: "Noticing bell", es: "Campana para darte cuenta", fr: "Cloche de l’attention",
                           de: "Achtsamkeitsglocke", ptBR: "Sino da atenção")
        }
    }

    /// その時刻にした理由。端末に残っている記録だけから言う。
    private func reason(_ bell: ElderPath.Bell) -> String {
        switch bell.why {
        case .plan:
            return L10n.t6(ko: "AI가 내 기록을 바탕으로 정한 시간", ja: "あなたの記録から、AIで考えた時刻", en: "Chosen by AI from your record", es: "Elegida por la IA según tu registro",
                           fr: "Choisie par l’IA d’après ton suivi", de: "Von der KI nach deinen Daten gewählt", ptBR: "Escolhido pela IA a partir do seu registro")
        case .practice: return memory.practised.map { practiceReason($0, bell: bell.minute) } ?? ""
        case .often:
            return L10n.t6(ko: "이 시간에 자주 알아차렸거든요", ja: "この時刻に、よく気づいているから", en: "You often notice at this hour", es: "A esta hora te das cuenta a menudo",
                           fr: "À cette heure, tu remarques souvent", de: "Um diese Zeit merkst du es oft", ptBR: "Neste horário você percebe com frequência")
        case .moved:
            let usual = ElderPath.clock(DailyWordPlan.defaults(count: 3)[bell.slot])
            return L10n.t6(ko: "\(usual)에는 답이 없어서 45분 옮겨 볼게요", ja: "\(usual)は、返事がなかった。45分ずらして試す", en: "No answer at \(usual). I try 45 minutes later",
                           es: "Sin respuesta a las \(usual). Pruebo 45 minutos después", fr: "Pas de réponse à \(usual). J’essaie 45 minutes plus tard",
                           de: "Keine Antwort um \(usual). Ich versuche es 45 Minuten später", ptBR: "Sem resposta às \(usual). Tento 45 minutos depois")
        case .watching:
            return L10n.t6(ko: "이 시간이 잘 맞는지 살펴보고 있어요", ja: "この時刻の返事を、見ているところ", en: "I am still watching how you answer at this hour", es: "Aún miro cómo respondes a esta hora",
                           fr: "J’observe encore tes réponses à cette heure", de: "Ich schaue noch, wie du um diese Zeit antwortest", ptBR: "Ainda observo como você responde neste horário")
        case .new:
            return L10n.t6(ko: "아직 서로 알아 가는 중이니 이 시간부터 시작할게요", ja: "まだ、あなたのことを知らない。ここから始める", en: "I do not know you yet. I start here", es: "Aún no te conozco. Empiezo aquí",
                           fr: "Je ne te connais pas encore. Je commence ici", de: "Ich kenne dich noch nicht. Ich fange hier an", ptBR: "Ainda não conheço você. Começo por aqui")
        case .rest:
            return L10n.t6(ko: "다섯 번 연달아 답이 없었네요. 종을 덜 울리는 것도 제 몫이지요", ja: "五回続けて、返事がなかった。へらすのも、わたしの仕事", en: "Five with no answer. Sending less is my job too", es: "Cinco sin respuesta. Enviar menos también es mi tarea",
                           fr: "Cinq sans réponse. En envoyer moins, c’est aussi mon rôle", de: "Fünfmal keine Antwort. Weniger zu senden ist auch meine Aufgabe", ptBR: "Cinco sem resposta. Enviar menos também é minha tarefa")
        }
    }

    private func practiceReason(_ practised: ElderMemory.Practised, bell: Int) -> String {
        let time = ElderPath.clock(practised.minute), today = ElderRecord.dayKey()
        let day = practised.day == today
            ? L10n.t6(ko: "오늘", ja: "今日", en: "today", es: "Hoy", fr: "Aujourd’hui", de: "Heute", ptBR: "Hoje")
            : ElderPath.seatIsOpen(memory, on: today)
            ? L10n.t6(ko: "어제", ja: "昨日", en: "yesterday", es: "Ayer", fr: "Hier", de: "Gestern", ptBR: "Ontem")
            : L10n.t6(ko: "지난번", ja: "このまえ", en: "last time", es: "La última vez", fr: "La dernière fois", de: "Letztes Mal", ptBR: "Da última vez")
        let why = practised.sat
            ? L10n.t6(ko: "\(day) \(time)에 앉아 명상하셨지요", ja: "\(day)、\(time)に座ったから", en: "You sat at \(time) \(day)", es: "\(day) te sentaste a las \(time)",
                      fr: "\(day), tu as médité à \(time)", de: "\(day) hast du um \(time) gesessen", ptBR: "\(day) você se sentou às \(time)")
            : L10n.t6(ko: "\(day) \(time)에 수행하셨지요", ja: "\(day)、\(time)に修行したから", en: "You practised at \(time) \(day)", es: "\(day) practicaste a las \(time)",
                      fr: "\(day), tu as pratiqué à \(time)", de: "\(day) hast du um \(time) geübt", ptBR: "\(day) você praticou às \(time)")
        // 5時や21時半に丸めた時は、30分前とは言わない。
        guard bell == practised.minute - 30 else { return why }
        return why + L10n.t6(ko: ". 그보다 30분 먼저 종을 울려요", ja: "。その30分前", en: ". Half an hour before that", es: ". Media hora antes", fr: ". Une demi-heure avant",
                             de: ". Eine halbe Stunde davor", ptBR: ". Meia hora antes")
    }
}

/// 「いつ声をかけるかは、わたしが決めるよ」。はじめての次の日から、最初の修行のあとに一度だけ。
struct ElderTimesView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var saveFailed = false
    private let generation = AppState.shared.chatGeneration

    private func choose(_ allow: Bool) {
        guard generation == AppState.shared.chatGeneration, let person = ChatClient.currentOwner() else { return }
        let saved = ElderMemory.setDelegation(allow, for: person)
        record.reload()
        guard saved else {
            saveFailed = true
            if !allow { ReminderPlanner.replanBells(for: person) }
            return
        }
        if allow { ReminderPlanner.scheduleNextDays() }
        onDone()
    }

    var body: some View {
        ElderPanel(title: L10n.t6(ko: "언제 말을 건넬지는 내가 정해 보마", ja: "いつ声をかけるかは、わたしが決めるよ", en: "I will choose when to call you", es: "Yo elegiré cuándo llamarte",
                                  fr: "C’est moi qui choisirai quand t’appeler", de: "Ich wähle, wann ich dich rufe", ptBR: "Eu escolho quando chamar você")) {
            ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
            Text(ElderBellList.note).font(ElderFont.small).foregroundStyle(ElderInk.soft).multilineTextAlignment(.center)
            if saveFailed {
                Text(ElderBellList.saveError).font(.footnote).multilineTextAlignment(.center)
                Button(ElderScript.ui("close"), action: onDone)
                    .buttonStyle(ElderButtonStyle(quiet: true))
                    .accessibilityIdentifier("elder-times-close")
            }
        } footer: {
            Button(L10n.t6(ko: "맡길게요", ja: "まかせる", en: "I leave it to you", es: "Lo dejo en tus manos", fr: "Je te laisse faire", de: "Ich überlasse es dir", ptBR: "Deixo com você")) {
                choose(true)
            }
            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-times-keep")
            // AIの会社へ送る前に、本人の「はい」がいる（App Review Guidelines 5.1.2(i)）。時刻やテーマは、選ばせない。
            Button(L10n.t6(ko: "지금은 안 할게요", ja: "今はしない", en: "Not now", es: "Ahora no", fr: "Pas maintenant", de: "Jetzt nicht", ptBR: "Agora não")) {
                choose(false)
            }
            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-times-later")
            Text(ElderBellList.sentTo).font(.caption2).foregroundStyle(ElderInk.soft).multilineTextAlignment(.center)
        }
        .onAppear { record.remember { $0.timesDay = ElderRecord.dayKey() } }
    }
}

/// 長老が決めた時刻と理由、次に届く文を見る画面。テーマや時刻は選ばせない。前の版で時刻を決めた人にだけ、その時刻を残す。
struct DailyWordsView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    private let theme: DailyWordTheme
    @State private var minutes: [Int]
    @State private var auto: Bool
    /// AIの長老に考えてもらうか。くじも、いっしょに始まり、いっしょに止まる。
    @State private var lets: Bool
    @State private var weekly: Bool
    @State private var memory: ElderMemory
    @ObservedObject private var account = AppState.shared
    @State private var authorization: UNAuthorizationStatus?
    @State private var saving = false
    @State private var saveFailed = false
    @State private var generation = AppState.shared.chatGeneration

    private let byHand: Bool

    @MainActor init() {
        let saved = DailyWordPlan.current
        let memory = ElderMemory.load(for: ChatClient.currentOwner())
        _memory = State(initialValue: memory)
        let plan = DailyWordPlan.effective(saved: saved, memory: memory)
        byHand = saved?.own != nil
        _auto = State(initialValue: saved?.own == nil)
        _lets = State(initialValue: memory.lots == true)
        _weekly = State(initialValue: saved?.own == nil && memory.lots == true && memory.weekConsent != nil && memory.lotRevision != nil)
        theme = plan.theme
        _minutes = State(initialValue: plan.minutes)
    }

    private var plan: DailyWordPlan { DailyWordPlan(theme: theme, minutes: minutes, auto: auto) }

    private var bells: [ElderPath.Bell] { ElderPath.bells(memory, usual: DailyWordPlan.defaults(count: 3)) }

    private var preview: DailyWord? {
        guard let owner = DecisionRecorder.shared.account() else { return nil }
        let calendar = Calendar.current
        let now = Date()
        if auto, lets {
            let minute = calendar.component(.hour, from: now) * 60 + calendar.component(.minute, from: now)
            for (offset, after) in [(0, minute), (1, -1)] {
                guard let day = calendar.date(byAdding: .day, value: offset, to: now),
                      let made = ElderPath.planned(memory, on: ElderRecord.dayKey(day), lang: L10n.lang) else { continue }
                if let bell = made.bells.first(where: { $0.minute > after }) { return .planned(bell.text) }
            }
        }
        let plan = DailyWordPlan.effective(saved: self.plan, memory: memory)
        let first = plan.minutes[0]
        let next = (0...1).compactMap { offset -> Date? in
            calendar.date(byAdding: .day, value: offset, to: now).flatMap {
                calendar.date(bySettingHour: first / 60, minute: first % 60, second: 0, of: $0)
            }
        }.first { $0 > now }
        return next.flatMap { fire in
            let today = auto ? ReminderPlanner.menu(on: fire, memory: memory, last: plan.minutes.last) : nil
            return (today?.id.contains("sermon.") == true ? today : nil) ?? ReminderPlanner.seat(for: auto ? bells.first { $0.minute == first } : nil, on: fire, memory: memory)
                ?? today ?? plan.word(at: fire, calendar: calendar, seed: DailyWordPlan.seed(for: owner))
        }
    }

    private func date(_ minute: Int) -> Date {
        Calendar.current.date(bySettingHour: minute / 60, minute: minute % 60, second: 0, of: Date()) ?? Date()
    }

    private func pickable(_ index: Int) -> ClosedRange<Date> {
        let range = ElderPath.shown(index, in: minutes)
        return date(range.lowerBound)...date(range.upperBound)
    }

    /// 三つの時は、朝・昼・夜。
    private func bellName(_ index: Int) -> String {
        guard minutes.count == 3 else {
            return L10n.t6(ko: "\(index + 1)번째 알림", ja: "\(index + 1)回目", en: "Time \(index + 1)", es: "Hora \(index + 1)",
                           fr: "Heure \(index + 1)", de: "Uhrzeit \(index + 1)", ptBR: "Horário \(index + 1)")
        }
        return [L10n.t6(ko: "아침 종", ja: "朝の鐘", en: "Morning bell", es: "Campana de la mañana", fr: "Cloche du matin", de: "Morgenglocke", ptBR: "Sino da manhã"),
                L10n.t6(ko: "한낮의 종", ja: "昼の鐘", en: "Midday bell", es: "Campana del mediodía", fr: "Cloche de midi", de: "Mittagsglocke", ptBR: "Sino do meio-dia"),
                L10n.t6(ko: "저녁 종", ja: "夜の鐘", en: "Evening bell", es: "Campana de la noche", fr: "Cloche du soir", de: "Abendglocke", ptBR: "Sino da noite")][index]
    }

    private func time(_ index: Int) -> Binding<Date> {
        Binding(get: {
            date(minutes.indices.contains(index) ? minutes[index] : 0)
        }, set: { date in
            let parts = Calendar.current.dateComponents([.hour, .minute], from: date)
            minutes = ElderPath.move(index, to: (parts.hour ?? 0) * 60 + (parts.minute ?? 0), in: minutes)
        })
    }

    @MainActor private func save() async {
        guard !saving, generation == AppState.shared.chatGeneration,
              let owner = DecisionRecorder.shared.account() else { return }
        saving = true
        defer { saving = false }
        guard let person = ChatClient.currentOwner() else { return }
        let allow = auto && lets
        let wantsWeek = allow && weekly && (weekSupported || memory.weekConsent != nil)
        let withdrawingWeek = memory.weekConsent != nil && !wantsWeek
        let current = ElderMemory.load(for: person)
        let sameChoice = current.lots == memory.lots && current.weekConsent == memory.weekConsent
            && (current.lots != true || current.lotRevision == memory.lotRevision)
        let canSave = !allow || sameChoice
        let savedTimes = canSave && plan.save(for: owner)
        // 時刻を保存できなくても、委任の取り消しは必ず試す。失敗したら休止を解かず画面を残す。
        guard canSave, (!allow || savedTimes || withdrawingWeek),
              ElderMemory.setDelegation(allow, for: person, weekly: wantsWeek, day: ElderRecord.dayKey()), savedTimes else {
            saveFailed = true
            memory = ElderMemory.load(for: person)
            if !canSave {
                lets = memory.lots == true
                weekly = memory.weekConsent != nil
            }
            if !allow || withdrawingWeek { ReminderPlanner.replanBells(for: person) }
            return
        }
        memory = ElderMemory.load(for: person)
        weekly = memory.weekConsent != nil
        saveFailed = false
        // 動いている鐘を再開し直さない。再開は「いま話した」と数え、選んだ直後の一時間の鐘を控えてしまう。
        if ReminderPlanner.isPaused { ReminderPlanner.setPaused(false) }
        let granted = await NotificationScheduler.shared.requestAuthorizationIfNeeded()
        guard generation == AppState.shared.chatGeneration else { return }
        authorization = await UNUserNotificationCenter.current().notificationSettings().authorizationStatus
        guard granted else { return }   // 許可がないときは画面を残し、設定への行き方を見せる
        ReminderPlanner.scheduleNextDays()
        dismiss()
    }

    var body: some View {
        NavigationStack {
            Form {
                Section(L10n.t6(ko: "내일 말을 건넬 시간", ja: "明日、声をかける時刻", en: "When I will call you", es: "Cuándo te llamaré",
                                fr: "Quand je t’appellerai", de: "Wann ich dich rufe", ptBR: "Quando vou chamar você")) {
                    if byHand {
                        Toggle(isOn: $auto) {
                            Text(L10n.t6(ko: "알림 시간을 노스님께 맡기기", ja: "時刻は、長老にまかせる", en: "Let the elder choose the time", es: "Que el anciano elija la hora",
                                         fr: "Laisser l’ancien choisir l’heure", de: "Der Alte wählt die Uhrzeit", ptBR: "Deixar o ancião escolher o horário"))
                        }
                        .accessibilityIdentifier("v13-daily-auto")
                    }
                    if auto {
                        ElderBellList(memory: memory)
                        Toggle(isOn: $lets) {
                            VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                                Text(L10n.t6(ko: "AI로 매일 나에게 맞는 알림 시간 정하기", ja: "AIで、毎日あなたに合わせる", en: "Fit each day to you with AI", es: "Adaptar cada día a ti con IA",
                                             fr: "Adapter chaque jour à toi avec l’IA", de: "Jeden Tag mit KI auf dich abstimmen", ptBR: "Adaptar cada dia a você com IA"))
                                Text(ElderBellList.note + "\n" + ElderBellList.sentTo).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                            }
                        }
                        .accessibilityIdentifier("v13-daily-ai")
                    } else {
                        Picker(L10n.t6(ko: "하루 알림 횟수", ja: "1日の回数", en: "Times a day", es: "Veces al día",
                                       fr: "Fois par jour", de: "Mal am Tag", ptBR: "Vezes por dia"),
                               selection: Binding(get: { minutes.count }, set: { minutes = DailyWordPlan.defaults(count: $0) })) {
                            ForEach(DailyWordPlan.countChoices, id: \.self) { Text("\($0)").tag($0) }
                        }
                        .pickerStyle(.segmented)
                        .accessibilityIdentifier("v13-daily-count")
                        ForEach(minutes.indices, id: \.self) { index in
                            DatePicker(bellName(index), selection: time(index), in: pickable(index), displayedComponents: .hourAndMinute)
                                .accessibilityIdentifier("v13-daily-time-\(index)")
                        }
                    }
                }
                if auto && lets && (weekSupported || memory.weekConsent != nil) && generation == account.chatGeneration {
                    weekSettings
                }
                if let preview {
                    Section(L10n.t6(ko: "다음에 받을 한마디", ja: "次に届くひとこと", en: "Your next word", es: "Tu próximo mensaje",
                                    fr: "Ton prochain mot", de: "Dein nächstes Wort", ptBR: "Sua próxima mensagem")) {
                        VStack(alignment: .leading, spacing: 6) {
                            Text(preview.text).fixedSize(horizontal: false, vertical: true)
                                .accessibilityIdentifier("v13-daily-preview")
                            if !preview.ref.isEmpty {
                                Text(L10n.t6(ko: "바탕이 된 가르침 · ", ja: "もとにした教え：", en: "Based on: ", es: "Basado en: ",
                                             fr: "D’après : ", de: "Nach: ", ptBR: "Baseado em: ") + preview.source)
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        .padding(.vertical, AstryxTokens.space.s1)
                    }
                }
                Section {
                    if saveFailed {
                        Text(ElderBellList.saveError).font(.footnote)
                    }
                    if authorization == .denied {
                        Text(L10n.t6(
                            ko: "iOS 설정에서 알림이 꺼져 있어요. 알림을 켜면 받아 보실 수 있어요.", ja: "iOSの設定で通知がオフです。オンにすると届きます。",
                            en: "Notifications are off in iOS Settings. Turn them on to receive these.",
                            es: "Las notificaciones están desactivadas en Ajustes de iOS. Actívalas para recibirlos.",
                            fr: "Les notifications sont désactivées dans les réglages iOS. Active-les pour les recevoir.",
                            de: "Mitteilungen sind in den iOS-Einstellungen aus. Schalte sie ein, um sie zu erhalten.",
                            ptBR: "As notificações estão desativadas nos Ajustes do iOS. Ative-as para receber."))
                            .font(.footnote)
                        if let url = URL(string: UIApplication.openSettingsURLString) {
                            Link(L10n.t6(ko: "설정 열기", ja: "設定を開く", en: "Open Settings", es: "Abrir Ajustes",
                                         fr: "Ouvrir les réglages", de: "Einstellungen öffnen", ptBR: "Abrir Ajustes"),
                                 destination: url)
                                .accessibilityIdentifier("v13-daily-settings")
                        }
                    }
                    Button { Task { await save() } } label: {
                        Text(L10n.t6(ko: "매일 받기", ja: "毎日受け取る", en: "Send me these daily", es: "Recibirlos cada día",
                                     fr: "Les recevoir chaque jour", de: "Täglich erhalten", ptBR: "Receber todos os dias"))
                            .font(.body.bold())
                    }
                    .buttonStyle(ChunkyButtonStyle())
                    .disabled(saving)
                    .listRowBackground(Color.clear)
                    .listRowInsets(EdgeInsets(top: AstryxTokens.space.s2, leading: 0, bottom: AstryxTokens.space.s3, trailing: 0))
                    .accessibilityIdentifier("v13-daily-save")
                }
            }
            .navigationTitle(L10n.t6(ko: "매일의 한마디", ja: "毎日のひとこと", en: "Daily word", es: "Palabra del día",
                                     fr: "Mot du jour", de: "Wort des Tages", ptBR: "Palavra do dia"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(L10n.t6(ko: "닫기", ja: "閉じる", en: "Close", es: "Cerrar", fr: "Fermer", de: "Schließen", ptBR: "Fechar")) { dismiss() }
                        .accessibilityIdentifier("v13-daily-close")
                }
            }
            .task(id: scenePhase) {
                guard scenePhase == .active else { return }
                authorization = await UNUserNotificationCenter.current().notificationSettings().authorizationStatus
            }
        }
        .accessibilityIdentifier("v13-daily")
        .onChange(of: account.authStatus) { _ in
            if generation != account.chatGeneration { dismiss() }
        }
    }
}

extension DailyWordsView {
    private var weekSupported: Bool {
        ["ja", "en", "es", "fr", "de", "pt-BR"].contains(L10n.lang)
    }

    private var weekSettings: some View {
        Section {
            Toggle(L10n.t6(ko: "한 주의 법문", ja: "週の法話", en: "Weekly talks", es: "Charlas semanales",
                           fr: "Enseignements de la semaine", de: "Vorträge der Woche", ptBR: "Palestras da semana"), isOn: $weekly)
                .disabled(!weekSupported && !weekly)
                .accessibilityIdentifier("v13-weekly")
            VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
                Text(L10n.t6(
                    ko: "첫날은 기기가 법문을 골라요. 다음 날부터 AI가 매일 대신 한 주씩 녹음을 골라요. 한국어에서는 잠시 쉬어요.",
                    ja: "初日は端末が法話を選びます。翌日からは、毎日のAIへの依頼をやめ、週ごとにAIが録音から7話を選びます。",
                    en: "Your device picks the first talk. Starting the next day, AI picks seven recordings a week instead of planning each day.",
                    es: "El primer día elige tu dispositivo. A partir del siguiente, la IA elige siete grabaciones por semana en vez de planificar cada día.",
                    fr: "Le premier jour, ton appareil choisit. Dès le lendemain, l’IA choisit sept enregistrements par semaine au lieu de préparer chaque journée.",
                    de: "Am ersten Tag wählt dein Gerät. Ab dem nächsten Tag wählt die KI wöchentlich sieben Aufnahmen statt täglich zu planen.",
                    ptBR: "No primeiro dia, seu aparelho escolhe. A partir do dia seguinte, a IA escolhe sete gravações por semana em vez de planejar cada dia."))
                Text(L10n.t6(
                    ko: "선택한 고민과 언어, 어제까지 7일간 매일의 좌선·걷기 합계 시간(분), 선행 여부, 오계에 모두 답했을 때 지킨 수를 OpenRouter를 통해 Anthropic에 보내요. 시차와 오늘이 힘든 날이 아니라는 정보는 저희 서버에만 보내요.",
                    ja: "選んだ気がかりと言語、昨日までの7日間の各日の記録（座る・歩くの合計分数、善行の有無、五戒をすべて振り返ったときの守れた数）を、OpenRouter経由でAnthropicに送ります。時差と、今日はつらい日ではないことは自社サーバーにだけ送ります。",
                    en: "We send your chosen concern, language and daily records for the seven days through yesterday to Anthropic via OpenRouter. Records include total minutes sitting and walking, whether you did a good deed and how many precepts you kept if you reviewed all five. Only our server receives your UTC offset and that today isn’t a hard day.",
                    es: "Enviamos a Anthropic a través de OpenRouter tu preocupación, idioma y registros diarios de los siete días hasta ayer. Incluyen minutos totales de meditación sentada y caminando, si hiciste una buena acción y cuántos preceptos cumpliste si revisaste los cinco. Solo nuestro servidor recibe la diferencia con UTC y que hoy no es un día difícil.",
                    fr: "Nous envoyons à Anthropic via OpenRouter le souci choisi, ta langue et le bilan de chacun des sept jours jusqu’à hier. Il comprend le total des minutes de méditation assise et marchée, la présence d’une bonne action et le nombre de préceptes respectés si tu as revu les cinq. Seul notre serveur reçoit le décalage horaire et le fait que ce n’est pas un jour difficile.",
                    de: "Wir senden dein gewähltes Anliegen, deine Sprache und die Tageswerte der sieben Tage bis gestern über OpenRouter an Anthropic. Dazu zählen die gesamten Sitz- und Gehminuten, ob du etwas Gutes getan hast und wie viele Regeln du eingehalten hast, wenn du alle fünf geprüft hast. Nur unser Server erfährt die Zeitverschiebung und dass heute kein schwerer Tag ist.",
                    ptBR: "Enviamos à Anthropic via OpenRouter a preocupação escolhida, o idioma e os registros diários dos sete dias até ontem. Incluem os minutos totais de meditação sentada e caminhando, se fez uma boa ação e quantos preceitos cumpriu se reviu os cinco. Só nosso servidor recebe a diferença em relação a UTC e a informação de que hoje não é um dia difícil."))
                Text(L10n.t6(
                    ko: "효과를 보장하지 않아요. 법문을 본 뒤의 수행 비교는 기기에만 28일간 남아요. 이 옵션을 끄고 저장하면 비교가 삭제되고 일일 설정으로 돌아가요.",
                    ja: "効果は保証されません。法話を見た後の実践の比較は、この端末だけに28日間残ります。週の法話をオフにして保存すると、比較を消して毎日の設定に戻ります。",
                    en: "Results aren’t guaranteed. Your practice comparison after talks stays on this device for 28 days. Switch this off and save to erase it and return to daily planning.",
                    es: "No se garantizan resultados. La comparación de tu práctica tras las charlas se guarda solo aquí durante 28 días. Desactiva esta opción y guarda para borrarla y volver al plan diario.",
                    fr: "L’effet n’est pas garanti. La comparaison de tes pratiques après les enseignements reste 28 jours sur cet appareil uniquement. Désactive cette option et enregistre pour l’effacer et revenir au rythme quotidien.",
                    de: "Eine Wirkung ist nicht garantiert. Der Vergleich deiner Übungen nach den Vorträgen bleibt 28 Tage nur auf diesem Gerät. Schalte die Option aus und speichere, um ihn zu löschen und zur Tagesplanung zurückzukehren.",
                    ptBR: "Não há garantia de resultados. A comparação da prática após as palestras fica só neste aparelho por 28 dias. Desative e salve para apagá-la e voltar ao plano diário."))
            }
            .font(.footnote)
            .foregroundStyle(.secondary)
            .fixedSize(horizontal: false, vertical: true)
            if let consent = memory.weekConsent, let person = ChatClient.currentOwner() {
                let current = ElderMemory.load(for: person)
                if current.weekConsent == consent, current.lotRevision == memory.lotRevision, current.lots == true {
                    if let data = current.weekPractice {
                        if let practice = try? JSONDecoder().decode(ElderWeekPractice.self, from: data) {
                            comparison(practice)
                        }
                    } else {
                        comparison(ElderWeekPractice())
                    }
                }
            }
        }
    }

    private func comparison(_ practice: ElderWeekPractice) -> some View {
        DisclosureGroup(L10n.t6(ko: "법문을 본 뒤의 수행 · 최근 28일", ja: "法話を見た後の実践日数（直近28日）", en: "Days of practice after talks · Last 28 days",
                                es: "Días de práctica tras las charlas · Últimos 28 días", fr: "Jours de pratique après les enseignements · 28 derniers jours",
                                de: "Übungstage nach Vorträgen · Letzte 28 Tage", ptBR: "Dias de prática após as palestras · Últimos 28 dias")) {
            let summary = practice.summary(at: Date())
            days(L10n.t6(ko: "기기 · 첫날", ja: "端末が選んだ日（初日）", en: "Device · First day", es: "Dispositivo · Primer día",
                         fr: "Appareil · Premier jour", de: "Gerät · Erster Tag", ptBR: "Aparelho · Primeiro dia"), summary[.device])
            days(L10n.t6(ko: "주간 AI · 다음 날부터", ja: "週ごとにAIが選んだ日（翌日以降）", en: "Weekly AI · Later days", es: "IA semanal · Días siguientes",
                         fr: "IA hebdomadaire · Jours suivants", de: "Wochen-KI · Folgetage", ptBR: "IA semanal · Dias seguintes"), summary[.weekly])
            Text(L10n.t6(
                ko: "기록이 없어도 수행했을 수 있어요. 첫날과 이후의 차이는 시간이 지나서 생길 수도 있어 효과를 입증하지 않아요.",
                ja: "記録がなくても実践したかもしれません。初日とその後では慣れも違うため、日数の差だけでは効果はわかりません。",
                en: "Practice can go unrecorded. You may get used to the routine after day one, so a difference doesn’t establish an effect.",
                es: "Puede haber práctica sin registrar. Con el tiempo te familiarizas con la rutina, así que una diferencia no demuestra un efecto.",
                fr: "Certaines pratiques échappent au suivi. L’habitude vient avec le temps, donc une différence ne prouve pas un effet.",
                de: "Übungen können unerfasst bleiben. Nach dem ersten Tag kann Gewöhnung eine Rolle spielen. Ein Unterschied belegt keine Wirkung.",
                ptBR: "Pode haver prática sem registro. Você pode se habituar após o primeiro dia, então a diferença não comprova um efeito."))
                .font(.footnote).foregroundStyle(.secondary)
        }
    }

    private func days(_ title: String, _ count: ElderWeekPractice.Counts?) -> some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
            Text(title).font(.subheadline.bold())
            if let count, count.shown > 0 {
                LabeledContent(L10n.t6(ko: "본 날", ja: "表示日", en: "Viewed", es: "Vistas", fr: "Consultations", de: "Angezeigt", ptBR: "Visualizações"), value: String(count.shown))
                LabeledContent(L10n.t6(ko: "수행 확인", ja: "実践を確認", en: "Practice confirmed", es: "Práctica confirmada", fr: "Pratique confirmée", de: "Übung bestätigt", ptBR: "Prática confirmada"), value: String(count.confirmed))
                LabeledContent(L10n.t6(ko: "알 수 없음", ja: "不明", en: "Unknown", es: "Sin datos", fr: "Sans données", de: "Unbekannt", ptBR: "Sem dados"), value: String(count.unknown))
                LabeledContent(L10n.t6(ko: "오늘 진행 중", ja: "当日途中", en: "Today in progress", es: "Hoy en curso", fr: "Aujourd’hui en cours", de: "Heute noch offen", ptBR: "Hoje em andamento"), value: String(count.observing))
                Divider()
                LabeledContent(L10n.t6(ko: "좌선", ja: "座る", en: "Sitting", es: "Meditación sentada", fr: "Méditation assise", de: "Sitzen", ptBR: "Meditação sentada"), value: String(count.sit))
                LabeledContent(L10n.t6(ko: "걷기", ja: "歩く", en: "Walking", es: "Caminata", fr: "Marche", de: "Gehen", ptBR: "Caminhada"), value: String(count.walk))
                LabeledContent(L10n.t6(ko: "오계 돌아보기", ja: "五戒の振り返り", en: "Five precepts reviewed", es: "Repaso de los cinco preceptos", fr: "Bilan des cinq préceptes", de: "Rückblick auf die fünf Regeln", ptBR: "Revisão dos cinco preceitos"), value: String(count.precepts))
                LabeledContent(L10n.t6(ko: "선행", ja: "善行", en: "Good deeds", es: "Buenas acciones", fr: "Bonnes actions", de: "Gute Taten", ptBR: "Boas ações"), value: String(count.deed))
            } else {
                Text(L10n.t6(ko: "미측정", ja: "未測定", en: "Not measured", es: "Sin medición", fr: "Non mesuré", de: "Nicht gemessen", ptBR: "Sem medição"))
            }
        }
        .font(.footnote.monospacedDigit())
        .padding(.vertical, AstryxTokens.space.s1)
    }
}
