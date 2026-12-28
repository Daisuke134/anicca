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

    enum CodingKeys: String, CodingKey {
        case id, theme, ref, ja, en, es, fr, de
        case ptBR = "pt-BR"
    }

    var text: String { L10n.t6(ja: ja, en: en, es: es, fr: fr, de: de, ptBR: ptBR) }

    /// AIの長老が、その人のために書いた鐘の文。
    static func planned(_ text: String) -> DailyWord {
        DailyWord(id: "plan", theme: "plan", ref: "", ja: text, en: text, es: text, fr: text, de: text, ptBR: text)
    }

    /// 「法句経 5」のような、教えの場所の読み方。
    var source: String {
        let parts = ref.split(separator: " ", maxSplits: 1).map(String.init)
        guard parts.count == 2 else { return ref }
        let japanese = ["Dhp": "法句経", "MN": "中部", "SN": "相応部", "AN": "増支部",
                        "DN": "長部", "Snp": "スッタニパータ", "Iti": "如是語経"]
        if L10n.lang == "ja" { return (japanese[parts[0]] ?? parts[0]) + " " + parts[1] }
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
            return L10n.t6(ja: "不安・考えすぎ", en: "Worry and overthinking", es: "Preocupación y darle vueltas a todo",
                           fr: "Inquiétude et ruminations", de: "Sorgen und Grübeln", ptBR: "Preocupação e pensar demais")
        case .anger:
            return L10n.t6(ja: "怒り・いらいら", en: "Anger and irritation", es: "Ira e irritación",
                           fr: "Colère et agacement", de: "Wut und Gereiztheit", ptBR: "Raiva e irritação")
        case .regret:
            return L10n.t6(ja: "後悔・自分を責める", en: "Regret and self-blame", es: "Arrepentimiento y culpa",
                           fr: "Regrets et culpabilité", de: "Reue und Selbstvorwürfe", ptBR: "Arrependimento e culpa")
        case .clinging:
            return L10n.t6(ja: "手放せない気持ち", en: "Things I can’t let go of", es: "Lo que no consigo soltar",
                           fr: "Ce que je n’arrive pas à lâcher", de: "Was ich nicht loslassen kann", ptBR: "O que não consigo soltar")
        case .lonely:
            return L10n.t6(ja: "さみしさ・人との関係", en: "Loneliness and relationships", es: "Soledad y relaciones",
                           fr: "Solitude et relations", de: "Einsamkeit und Beziehungen", ptBR: "Solidão e relacionamentos")
        case .any:
            return L10n.t6(ja: "いろいろ聞きたい", en: "A bit of everything", es: "Un poco de todo",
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

    func save(for owner: String, in defaults: UserDefaults = .standard) {
        if let data = try? JSONEncoder().encode(self) { defaults.set(data, forKey: Self.key(owner)) }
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
    var note: Font = .caption

    static var lotsNote: String {
        L10n.t6(ja: "ときどき、鐘を一つ、くじで休ませる。役に立つ鐘かを、たしかめるため。結果は、アプリをよくするために送る。",
                en: "Now and then a draw lets one bell rest, to learn whether the bells help. The result is sent to improve the app.",
                es: "De vez en cuando, un sorteo deja descansar una campana, para saber si ayudan. El resultado se envía para mejorar la app.",
                fr: "Parfois, un tirage laisse une cloche se reposer, pour savoir si elles aident. Le résultat est envoyé pour améliorer l’app.",
                de: "Ab und zu lässt ein Los eine Glocke ruhen, um zu sehen, ob sie hilft. Das Ergebnis wird gesendet, um die App zu verbessern.",
                ptBR: "Às vezes, um sorteio deixa um sino descansar, para saber se eles ajudam. O resultado é enviado para melhorar o app.")
    }

    /// AIの長老に送るもの。「まかせる」を押す前に読んでもらう。送るものを変える時は、プライバシーポリシーも直す。
    static var planNote: String {
        L10n.t6(ja: "明日の鐘と説法は、AIで、あなたに合わせて考える。そのために、選んだ答えと、修行と鐘の記録を、AIの会社（OpenRouterとAnthropic）へ送る。名前や日記は送らない。",
                en: "AI plans tomorrow’s bells and teaching for you. For this, the answers you chose and your record of practice and bells go to AI companies (OpenRouter and Anthropic). Your name and diary are not sent.",
                es: "La IA prepara para ti las campanas y la enseñanza de mañana. Para ello, las respuestas que elegiste y tu registro de práctica y campanas se envían a empresas de IA (OpenRouter y Anthropic). Tu nombre y tu diario no se envían.",
                fr: "L’IA prépare pour toi les cloches et l’enseignement de demain. Pour cela, les réponses que tu as choisies et ton suivi de pratique et de cloches sont envoyés à des entreprises d’IA (OpenRouter et Anthropic). Ton nom et ton journal ne sont pas envoyés.",
                de: "Die KI plant die Glocken und die Lehre von morgen für dich. Dafür gehen deine gewählten Antworten und deine Übungs- und Glockendaten an KI-Firmen (OpenRouter und Anthropic). Dein Name und dein Tagebuch werden nicht gesendet.",
                ptBR: "A IA prepara para você os sinos e o ensinamento de amanhã. Para isso, as respostas que você escolheu e seu registro de prática e sinos vão para empresas de IA (OpenRouter e Anthropic). Seu nome e seu diário não são enviados.")
    }

    /// 明日の分をAIの長老が考えていれば、それを見せる。
    private var plan: ElderPlan? {
        Calendar.current.date(byAdding: .day, value: 1, to: Date()).flatMap {
            ElderPath.planned(memory, on: ElderRecord.dayKey($0), lang: L10n.lang)
        }
    }

    var body: some View {
        if plan?.bells.isEmpty == true {
            Text(L10n.t6(ja: "明日は、鐘を鳴らさない。静かな日も、いい日だ", en: "No bells tomorrow. A quiet day is a good day too", es: "Mañana, sin campanas. Un día tranquilo también es bueno",
                         fr: "Pas de cloche demain. Un jour calme est aussi un bon jour", de: "Morgen keine Glocken. Auch ein stiller Tag ist ein guter Tag", ptBR: "Amanhã, sem sinos. Um dia quieto também é bom"))
        }
        ForEach(ElderPath.bells(memory, usual: DailyWordPlan.defaults(count: 3), plan: plan), id: \.slot) { bell in
            HStack(spacing: AstryxTokens.space.s2) {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                    Text(title(bell))
                    Text(reason(bell)).font(note).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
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
            return [L10n.t6(ja: "朝の鐘は、休み", en: "No morning bell", es: "Sin campana por la mañana", fr: "Pas de cloche le matin", de: "Keine Morgenglocke", ptBR: "Sem sino de manhã"),
                    L10n.t6(ja: "昼の鐘は、休み", en: "No midday bell", es: "Sin campana a mediodía", fr: "Pas de cloche à midi", de: "Keine Mittagsglocke", ptBR: "Sem sino ao meio-dia"),
                    L10n.t6(ja: "夜の鐘は、休み", en: "No evening bell", es: "Sin campana por la noche", fr: "Pas de cloche le soir", de: "Keine Abendglocke", ptBR: "Sem sino à noite")][bell.slot]
        default:
            return L10n.t6(ja: "気づきの鐘", en: "Noticing bell", es: "Campana para darte cuenta", fr: "Cloche de l’attention",
                           de: "Achtsamkeitsglocke", ptBR: "Sino da atenção")
        }
    }

    /// その時刻にした理由。端末に残っている記録だけから言う。
    private func reason(_ bell: ElderPath.Bell) -> String {
        switch bell.why {
        case .plan:
            return L10n.t6(ja: "あなたの記録から、AIで考えた時刻", en: "Chosen by AI from your record", es: "Elegida por la IA según tu registro",
                           fr: "Choisie par l’IA d’après ton suivi", de: "Von der KI nach deinen Daten gewählt", ptBR: "Escolhido pela IA a partir do seu registro")
        case .practice: return memory.practised.map { practiceReason($0, bell: bell.minute) } ?? ""
        case .often:
            return L10n.t6(ja: "この時刻に、よく気づいているから", en: "You often notice at this hour", es: "A esta hora te das cuenta a menudo",
                           fr: "À cette heure, tu remarques souvent", de: "Um diese Zeit merkst du es oft", ptBR: "Neste horário você percebe com frequência")
        case .moved:
            let usual = ElderPath.clock(DailyWordPlan.defaults(count: 3)[bell.slot])
            return L10n.t6(ja: "\(usual)は、返事がなかった。45分ずらして試す", en: "No answer at \(usual). I try 45 minutes later",
                           es: "Sin respuesta a las \(usual). Pruebo 45 minutos después", fr: "Pas de réponse à \(usual). J’essaie 45 minutes plus tard",
                           de: "Keine Antwort um \(usual). Ich versuche es 45 Minuten später", ptBR: "Sem resposta às \(usual). Tento 45 minutos depois")
        case .watching:
            return L10n.t6(ja: "この時刻の返事を、見ているところ", en: "I am still watching how you answer at this hour", es: "Aún miro cómo respondes a esta hora",
                           fr: "J’observe encore tes réponses à cette heure", de: "Ich schaue noch, wie du um diese Zeit antwortest", ptBR: "Ainda observo como você responde neste horário")
        case .new:
            return L10n.t6(ja: "まだ、あなたのことを知らない。ここから始める", en: "I do not know you yet. I start here", es: "Aún no te conozco. Empiezo aquí",
                           fr: "Je ne te connais pas encore. Je commence ici", de: "Ich kenne dich noch nicht. Ich fange hier an", ptBR: "Ainda não conheço você. Começo por aqui")
        case .rest:
            return L10n.t6(ja: "五回続けて、返事がなかった。へらすのも、わたしの仕事", en: "Five with no answer. Sending less is my job too", es: "Cinco sin respuesta. Enviar menos también es mi tarea",
                           fr: "Cinq sans réponse. En envoyer moins, c’est aussi mon rôle", de: "Fünfmal keine Antwort. Weniger zu senden ist auch meine Aufgabe", ptBR: "Cinco sem resposta. Enviar menos também é minha tarefa")
        }
    }

    private func practiceReason(_ practised: ElderMemory.Practised, bell: Int) -> String {
        let time = ElderPath.clock(practised.minute), today = ElderRecord.dayKey()
        let day = practised.day == today
            ? L10n.t6(ja: "今日", en: "today", es: "Hoy", fr: "Aujourd’hui", de: "Heute", ptBR: "Hoje")
            : ElderPath.seatIsOpen(memory, on: today)
            ? L10n.t6(ja: "昨日", en: "yesterday", es: "Ayer", fr: "Hier", de: "Gestern", ptBR: "Ontem")
            : L10n.t6(ja: "このまえ", en: "last time", es: "La última vez", fr: "La dernière fois", de: "Letztes Mal", ptBR: "Da última vez")
        let why = practised.sat
            ? L10n.t6(ja: "\(day)、\(time)に座ったから", en: "You sat at \(time) \(day)", es: "\(day) te sentaste a las \(time)",
                      fr: "\(day), tu as médité à \(time)", de: "\(day) hast du um \(time) gesessen", ptBR: "\(day) você se sentou às \(time)")
            : L10n.t6(ja: "\(day)、\(time)に修行したから", en: "You practised at \(time) \(day)", es: "\(day) practicaste a las \(time)",
                      fr: "\(day), tu as pratiqué à \(time)", de: "\(day) hast du um \(time) geübt", ptBR: "\(day) você praticou às \(time)")
        // 5時や21時半に丸めた時は、30分前とは言わない。
        guard bell == practised.minute - 30 else { return why }
        return why + L10n.t6(ja: "。その30分前", en: ". Half an hour before that", es: ". Media hora antes", fr: ". Une demi-heure avant",
                             de: ". Eine halbe Stunde davor", ptBR: ". Meia hora antes")
    }
}

/// 「いつ声をかけるかは、わたしが決めるよ」。はじめての次の日から、最初の修行のあとに一度だけ。
struct ElderTimesView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var picking = false

    var body: some View {
        ElderPanel(title: L10n.t6(ja: "いつ声をかけるかは、わたしが決めるよ", en: "I will choose when to call you", es: "Yo elegiré cuándo llamarte",
                                  fr: "C’est moi qui choisirai quand t’appeler", de: "Ich wähle, wann ich dich rufe", ptBR: "Eu escolho quando chamar você"),
                   text: L10n.t6(ja: "時刻は、選ばなくていい。わたしが、あなたに合わせる。", en: "No need to choose a time. I will fit myself to you.",
                                 es: "No hace falta elegir la hora. Yo me adapto a ti.", fr: "Inutile de choisir l’heure. Je m’adapte à toi.",
                                 de: "Du musst keine Uhrzeit wählen. Ich richte mich nach dir.", ptBR: "Não precisa escolher o horário. Eu me adapto a você.")) {
            ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
            VStack(spacing: AstryxTokens.space.s4) { ElderBellList(memory: record.memory, note: ElderFont.small) }
                .font(ElderFont.label)
                .foregroundStyle(ElderInk.words)
                .padding(AstryxTokens.space.s3)
                .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
            ForEach([ElderBellList.planNote, ElderBellList.lotsNote], id: \.self) { note in
                Text(note).font(ElderFont.small).foregroundStyle(ElderInk.words).fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
        } footer: {
            Button(L10n.t6(ja: "まかせる", en: "I leave it to you", es: "Lo dejo en tus manos", fr: "Je te laisse faire", de: "Ich überlasse es dir", ptBR: "Deixo com você")) {
                record.remember { $0.lots = true }
                ReminderPlanner.scheduleNextDays()
                onDone()
            }
            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-times-keep")
            Button(L10n.t6(ja: "自分で決める", en: "Set it myself", es: "Elegirla yo", fr: "Choisir moi-même", de: "Selbst wählen", ptBR: "Eu mesmo escolho")) { picking = true }
                .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-times-self")
        }
        .onAppear { record.remember { $0.timesDay = ElderRecord.dayKey() } }
        .sheet(isPresented: $picking, onDismiss: onDone) { DailyWordsView(byHand: true) }
    }
}

/// テーマ、回数、時刻を選び、届く文を見てから受け取る画面。
struct DailyWordsView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @State private var theme: DailyWordTheme
    @State private var minutes: [Int]
    @State private var auto: Bool
    /// AIの長老に考えてもらうか。くじも、いっしょに始まり、いっしょに止まる。
    @State private var lets: Bool
    private let memory: ElderMemory
    @State private var authorization: UNAuthorizationStatus?
    @State private var saving = false
    private let generation = AppState.shared.chatGeneration

    /// `byHand` は、長老の話から「自分で決める」を選んだ人。時刻を選ぶ所を、開いた状態で見せる。
    @MainActor init(byHand: Bool = false) {
        let saved = DailyWordPlan.current
        memory = ElderMemory.load(for: ChatClient.currentOwner())
        let plan = DailyWordPlan.effective(saved: saved, memory: memory)
        _auto = State(initialValue: !byHand && saved?.own == nil)
        _lets = State(initialValue: memory.lots == true)
        _theme = State(initialValue: plan.theme)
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
            ReminderPlanner.seat(for: auto ? bells.first { $0.minute == first } : nil, on: fire, memory: memory)
                ?? plan.word(at: fire, calendar: calendar, seed: DailyWordPlan.seed(for: owner))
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
            return L10n.t6(ja: "\(index + 1)回目", en: "Time \(index + 1)", es: "Hora \(index + 1)",
                           fr: "Heure \(index + 1)", de: "Uhrzeit \(index + 1)", ptBR: "Horário \(index + 1)")
        }
        return [L10n.t6(ja: "朝の鐘", en: "Morning bell", es: "Campana de la mañana", fr: "Cloche du matin", de: "Morgenglocke", ptBR: "Sino da manhã"),
                L10n.t6(ja: "昼の鐘", en: "Midday bell", es: "Campana del mediodía", fr: "Cloche de midi", de: "Mittagsglocke", ptBR: "Sino do meio-dia"),
                L10n.t6(ja: "夜の鐘", en: "Evening bell", es: "Campana de la noche", fr: "Cloche du soir", de: "Abendglocke", ptBR: "Sino da noite")][index]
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
        plan.save(for: owner)
        ElderRecord.remember {
            $0.lots = auto && lets
            if $0.lots != true { $0.plan = nil }
        }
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
                Section {
                    Text(L10n.t6(
                        ja: "朝は気がかりに合わせた教え、昼は「いま、気づいていますか」、夜は五戒・善行・瞑想の振り返り。仏教の教えをもとに、こちらから声をかけます。",
                        en: "A teaching for what is on your mind in the morning, “Are you aware right now?” at midday, and a look back at precepts, kind acts and meditation in the evening.",
                        es: "Por la mañana, una enseñanza sobre lo que te preocupa; a mediodía, «¿Estás presente ahora?»; por la noche, un repaso de preceptos, buenas acciones y meditación.",
                        fr: "Le matin, un enseignement selon ce qui te préoccupe. À midi, « Es-tu présent, là ? ». Le soir, un retour sur les préceptes, les bonnes actions et la méditation.",
                        de: "Morgens eine Lehre zu dem, was dich beschäftigt, mittags „Bist du gerade achtsam?“, abends ein Rückblick auf Regeln, gute Taten und Meditation.",
                        ptBR: "De manhã, um ensinamento sobre o que preocupa você; ao meio-dia, “Você está presente agora?”; à noite, uma revisão de preceitos, boas ações e meditação."))
                        .font(.subheadline)
                }
                Section(L10n.t6(
                    ja: "いま、いちばん気になること", en: "What is on your mind most?",
                    es: "¿Qué te preocupa más ahora?", fr: "Qu’est-ce qui te préoccupe le plus ?",
                    de: "Was beschäftigt dich gerade am meisten?", ptBR: "O que mais preocupa você agora?")) {
                    ForEach(DailyWordTheme.allCases) { option in
                        Button { theme = option } label: {
                            HStack {
                                Text(option.label).foregroundStyle(Color.primary)
                                Spacer(minLength: 8)
                                if theme == option { Image(systemName: "checkmark").foregroundStyle(Theme.green) }
                            }
                            .frame(minHeight: 32)
                            .contentShape(Rectangle())
                        }
                        .accessibilityAddTraits(theme == option ? .isSelected : [])
                        .accessibilityIdentifier("v13-daily-theme-\(option.rawValue)")
                    }
                }
                Section(L10n.t6(ja: "回数と時刻", en: "How often and when", es: "Cuántas veces y cuándo",
                                fr: "Combien de fois et quand", de: "Wie oft und wann", ptBR: "Quantas vezes e quando")) {
                    Toggle(isOn: $auto) {
                        Text(L10n.t6(ja: "時刻は、長老にまかせる", en: "Let the elder choose the time", es: "Que el anciano elija la hora",
                                     fr: "Laisser l’ancien choisir l’heure", de: "Der Alte wählt die Uhrzeit", ptBR: "Deixar o ancião escolher o horário"))
                    }
                    .accessibilityIdentifier("v13-daily-auto")
                    if auto {
                        ElderBellList(memory: memory)
                        Toggle(isOn: $lets) {
                            VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                                Text(L10n.t6(ja: "AIで、毎日あなたに合わせる", en: "Fit each day to you with AI", es: "Adaptar cada día a ti con IA",
                                             fr: "Adapter chaque jour à toi avec l’IA", de: "Jeden Tag mit KI auf dich abstimmen", ptBR: "Adaptar cada dia a você com IA"))
                                ForEach([ElderBellList.planNote, ElderBellList.lotsNote], id: \.self) { note in
                                    Text(note).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                                }
                            }
                        }
                        .accessibilityIdentifier("v13-daily-ai")
                    } else {
                        Picker(L10n.t6(ja: "1日の回数", en: "Times a day", es: "Veces al día",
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
                if let preview {
                    Section(L10n.t6(ja: "次に届くひとこと", en: "Your next word", es: "Tu próximo mensaje",
                                    fr: "Ton prochain mot", de: "Dein nächstes Wort", ptBR: "Sua próxima mensagem")) {
                        VStack(alignment: .leading, spacing: 6) {
                            Text(preview.text).fixedSize(horizontal: false, vertical: true)
                                .accessibilityIdentifier("v13-daily-preview")
                            if !preview.ref.isEmpty {
                                Text(L10n.t6(ja: "もとにした教え：", en: "Based on: ", es: "Basado en: ",
                                             fr: "D’après : ", de: "Nach: ", ptBR: "Baseado em: ") + preview.source)
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        .padding(.vertical, AstryxTokens.space.s1)
                    }
                }
                Section {
                    if authorization == .denied {
                        Text(L10n.t6(
                            ja: "iOSの設定で通知がオフです。オンにすると届きます。",
                            en: "Notifications are off in iOS Settings. Turn them on to receive these.",
                            es: "Las notificaciones están desactivadas en Ajustes de iOS. Actívalas para recibirlos.",
                            fr: "Les notifications sont désactivées dans les réglages iOS. Active-les pour les recevoir.",
                            de: "Mitteilungen sind in den iOS-Einstellungen aus. Schalte sie ein, um sie zu erhalten.",
                            ptBR: "As notificações estão desativadas nos Ajustes do iOS. Ative-as para receber."))
                            .font(.footnote)
                        if let url = URL(string: UIApplication.openSettingsURLString) {
                            Link(L10n.t6(ja: "設定を開く", en: "Open Settings", es: "Abrir Ajustes",
                                         fr: "Ouvrir les réglages", de: "Einstellungen öffnen", ptBR: "Abrir Ajustes"),
                                 destination: url)
                                .accessibilityIdentifier("v13-daily-settings")
                        }
                    }
                    Button { Task { await save() } } label: {
                        Text(L10n.t6(ja: "毎日受け取る", en: "Send me these daily", es: "Recibirlos cada día",
                                     fr: "Les recevoir chaque jour", de: "Täglich erhalten", ptBR: "Receber todos os dias"))
                            .font(.body.bold())
                    }
                    .buttonStyle(ChunkyButtonStyle())
                    .disabled(saving)
                    .listRowBackground(Color.clear)
                    .listRowInsets(EdgeInsets(top: AstryxTokens.space.s2, leading: 0, bottom: AstryxTokens.space.s3, trailing: 0))
                    .accessibilityIdentifier("v13-daily-save")
                } footer: {
                    Text(L10n.t6(
                        ja: "ロック画面には選んだテーマの言葉が出ます。相談の内容や名前は出ません。左上のメニューから、いつでも変更や停止ができます。",
                        en: "The lock screen shows words for the theme you chose, never your messages or name. Change or stop them anytime from the menu at the top left.",
                        es: "La pantalla de bloqueo muestra palabras del tema elegido, nunca tus mensajes ni tu nombre. Cámbialo o páralo cuando quieras en el menú de arriba a la izquierda.",
                        fr: "L’écran verrouillé affiche des mots du thème choisi, jamais tes messages ni ton nom. Tu peux modifier ou arrêter à tout moment dans le menu en haut à gauche.",
                        de: "Auf dem Sperrbildschirm stehen Worte zum gewählten Thema, nie deine Nachrichten oder dein Name. Ändern oder stoppen kannst du sie jederzeit im Menü oben links.",
                        ptBR: "A tela bloqueada mostra palavras do tema escolhido, nunca suas mensagens nem seu nome. Mude ou pare quando quiser no menu no canto superior esquerdo."))
                }
            }
            .navigationTitle(L10n.t6(ja: "毎日のひとこと", en: "Daily word", es: "Palabra del día",
                                     fr: "Mot du jour", de: "Wort des Tages", ptBR: "Palavra do dia"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(L10n.t6(ja: "閉じる", en: "Close", es: "Cerrar", fr: "Fermer", de: "Schließen", ptBR: "Fechar")) { dismiss() }
                        .accessibilityIdentifier("v13-daily-close")
                }
            }
            .task(id: scenePhase) {
                guard scenePhase == .active else { return }
                authorization = await UNUserNotificationCenter.current().notificationSettings().authorizationStatus
            }
        }
        .accessibilityIdentifier("v13-daily")
    }
}
