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

/// 本人が選んだテーマ、回数、時刻。この端末に本人別で保存し、サーバーには送らない。
struct DailyWordPlan: Codable, Equatable {
    static let countChoices = 1...3

    var theme: DailyWordTheme = .any
    /// 0時からの分。小さい順で、重複なし。
    private(set) var minutes: [Int] = DailyWordPlan.defaults(count: 3)

    init(theme: DailyWordTheme = .any, minutes: [Int] = DailyWordPlan.defaults(count: 3)) {
        self.theme = theme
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
        return DailyWordPlan(theme: plan.theme, minutes: plan.minutes)
    }

    func save(for owner: String, in defaults: UserDefaults = .standard) {
        if let data = try? JSONEncoder().encode(self) { defaults.set(data, forKey: Self.key(owner)) }
    }

    @MainActor static var current: DailyWordPlan? {
        DecisionRecorder.shared.account().flatMap { load(for: $0) }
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

/// テーマ、回数、時刻を選び、届く文を見てから受け取る画面。
struct DailyWordsView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @State private var theme: DailyWordTheme
    @State private var minutes: [Int]
    @State private var authorization: UNAuthorizationStatus?
    @State private var saving = false
    private let generation = AppState.shared.chatGeneration
    private let onDone: () -> Void

    @MainActor init(onDone: @escaping () -> Void = {}) {
        let plan = DailyWordPlan.current ?? DailyWordPlan()
        _theme = State(initialValue: plan.theme)
        _minutes = State(initialValue: plan.minutes)
        self.onDone = onDone
    }

    private var plan: DailyWordPlan { DailyWordPlan(theme: theme, minutes: minutes) }

    private var preview: DailyWord? {
        guard let owner = DecisionRecorder.shared.account() else { return nil }
        let calendar = Calendar.current
        let now = Date()
        let first = plan.minutes[0]
        let next = (0...1).compactMap { offset -> Date? in
            calendar.date(byAdding: .day, value: offset, to: now).flatMap {
                calendar.date(bySettingHour: first / 60, minute: first % 60, second: 0, of: $0)
            }
        }.first { $0 > now }
        return next.flatMap { plan.word(at: $0, calendar: calendar, seed: DailyWordPlan.seed(for: owner)) }
    }

    private func time(_ index: Int) -> Binding<Date> {
        Binding(get: {
            let minute = minutes.indices.contains(index) ? minutes[index] : 0
            return Calendar.current.date(bySettingHour: minute / 60, minute: minute % 60, second: 0, of: Date()) ?? Date()
        }, set: { date in
            guard minutes.indices.contains(index) else { return }
            let parts = Calendar.current.dateComponents([.hour, .minute], from: date)
            minutes[index] = (parts.hour ?? 0) * 60 + (parts.minute ?? 0)
        })
    }

    @MainActor private func save() async {
        guard !saving, generation == AppState.shared.chatGeneration,
              let owner = DecisionRecorder.shared.account() else { return }
        saving = true
        defer { saving = false }
        plan.save(for: owner)
        ReminderPlanner.setPaused(false)
        let granted = await NotificationScheduler.shared.requestAuthorizationIfNeeded()
        guard generation == AppState.shared.chatGeneration else { return }
        authorization = await UNUserNotificationCenter.current().notificationSettings().authorizationStatus
        guard granted else { return }   // 許可がないときは画面を残し、設定への行き方を見せる
        ReminderPlanner.scheduleNextDays()
        onDone()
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
                    Picker(L10n.t6(ja: "1日の回数", en: "Times a day", es: "Veces al día",
                                   fr: "Fois par jour", de: "Mal am Tag", ptBR: "Vezes por dia"),
                           selection: Binding(get: { minutes.count }, set: { minutes = DailyWordPlan.defaults(count: $0) })) {
                        ForEach(DailyWordPlan.countChoices, id: \.self) { Text("\($0)").tag($0) }
                    }
                    .pickerStyle(.segmented)
                    .accessibilityIdentifier("v13-daily-count")
                    ForEach(minutes.indices, id: \.self) { index in
                        DatePicker(L10n.t6(ja: "\(index + 1)回目", en: "Time \(index + 1)", es: "Hora \(index + 1)",
                                           fr: "Heure \(index + 1)", de: "Uhrzeit \(index + 1)", ptBR: "Horário \(index + 1)"),
                                   selection: time(index), displayedComponents: .hourAndMinute)
                            .accessibilityIdentifier("v13-daily-time-\(index)")
                    }
                }
                if let preview {
                    Section(L10n.t6(ja: "次に届くひとこと", en: "Your next word", es: "Tu próximo mensaje",
                                    fr: "Ton prochain mot", de: "Dein nächstes Wort", ptBR: "Sua próxima mensagem")) {
                        VStack(alignment: .leading, spacing: 6) {
                            Text(preview.text).fixedSize(horizontal: false, vertical: true)
                                .accessibilityIdentifier("v13-daily-preview")
                            Text(L10n.t6(ja: "もとにした教え：", en: "Based on: ", es: "Basado en: ",
                                         fr: "D’après : ", de: "Nach: ", ptBR: "Baseado em: ") + preview.source)
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        .padding(.vertical, 4)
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
                    .listRowInsets(EdgeInsets(top: 8, leading: 0, bottom: 12, trailing: 0))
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

/// まだ選んでいない人に、チャットの中で一度だけ案内する。閉じたら出さない。
enum DailyWordsInvite {
    private static let closedKey = "v13.dailyWords.inviteClosed"

    @MainActor static func shouldShow(_ defaults: UserDefaults = .standard) -> Bool {
        !defaults.bool(forKey: closedKey) && DecisionRecorder.shared.account() != nil && DailyWordPlan.current == nil
    }

    static func close(_ defaults: UserDefaults = .standard) { defaults.set(true, forKey: closedKey) }
}

struct DailyWordsInviteCard: View {
    let onOpen: () -> Void
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                Text(L10n.t6(
                    ja: "毎日、あなたの気がかりに合わせたひとことを届けましょうか。",
                    en: "Shall I send you a word each day, matched to what is on your mind?",
                    es: "¿Te envío cada día unas palabras según lo que te preocupa?",
                    fr: "Veux-tu recevoir chaque jour un mot selon ce qui te préoccupe ?",
                    de: "Soll ich dir jeden Tag ein Wort schicken, passend zu dem, was dich beschäftigt?",
                    ptBR: "Quer receber todo dia uma mensagem conforme o que preocupa você?"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                    .fixedSize(horizontal: false, vertical: true)
                Spacer(minLength: 8)
                Button(action: onClose) {
                    Image(systemName: "xmark").font(.caption.bold()).foregroundStyle(Theme.grey)
                        .frame(width: 44, height: 44)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(L10n.t6(ja: "閉じる", en: "Close", es: "Cerrar", fr: "Fermer", de: "Schließen", ptBR: "Fechar"))
                .accessibilityIdentifier("v13-daily-invite-close")
            }
            Button(action: onOpen) {
                Text(L10n.t6(ja: "テーマと時刻を選ぶ", en: "Choose a theme and time", es: "Elegir tema y hora",
                             fr: "Choisir le thème et l’heure", de: "Thema und Uhrzeit wählen", ptBR: "Escolher tema e horário"))
                    .font(.subheadline.bold())
            }
            .buttonStyle(ChunkyButtonStyle())
            .accessibilityIdentifier("v13-daily-invite-open")
        }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
    }
}
