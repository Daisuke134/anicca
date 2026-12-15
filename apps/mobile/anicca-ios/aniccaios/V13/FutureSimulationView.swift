import SwiftUI

/// ツイン類似度から算出するレベル・マイルストーン定義 (1.12.4 Hero UX)
struct TwinLevelMilestone: Equatable {
    let level: Int
    let minSimilarity: Int
    let title: String
    let badgeSymbol: String

    static func current(for similarityPercent: Int) -> TwinLevelMilestone {
        let clamped = max(0, min(100, similarityPercent))
        if clamped >= 90 {
            return TwinLevelMilestone(
                level: 4,
                minSimilarity: 90,
                title: L10n.t6(
                    ja: "レベル４・ツイン覚醒",
                    en: "Lv.4 Twin Awakened",
                    es: "Nv.4 Gemelo Despierto",
                    fr: "Niv.4 Jumeau Éveillé",
                    de: "St.4 Zwilling Erwacht",
                    ptBR: "Nv.4 Gêmeo Desperto"
                ),
                badgeSymbol: "sparkles"
            )
        } else if clamped >= 70 {
            return TwinLevelMilestone(
                level: 3,
                minSimilarity: 70,
                title: L10n.t6(
                    ja: "レベル３・深い理解",
                    en: "Lv.3 Deep Insight",
                    es: "Nv.3 Comprensión Profunda",
                    fr: "Niv.3 Compréhension Profonde",
                    de: "St.3 Tiefes Verständnis",
                    ptBR: "Nv.3 Visão Profunda"
                ),
                badgeSymbol: "star.circle.fill"
            )
        } else if clamped >= 45 {
            return TwinLevelMilestone(
                level: 2,
                minSimilarity: 45,
                title: L10n.t6(
                    ja: "レベル２・共鳴のはじまり",
                    en: "Lv.2 Early Resonance",
                    es: "Nv.2 Resonancia Inicial",
                    fr: "Niv.2 Résonance Initiale",
                    de: "St.2 Erste Resonanz",
                    ptBR: "Nv.2 Ressonância Inicial"
                ),
                badgeSymbol: "bolt.heart.fill"
            )
        } else {
            return TwinLevelMilestone(
                level: 1,
                minSimilarity: 25,
                title: L10n.t6(
                    ja: "レベル１・はじめの一歩",
                    en: "Lv.1 First Step",
                    es: "Nv.1 Primer Paso",
                    fr: "Niv.1 Premier Pas",
                    de: "St.1 Erster Schritt",
                    ptBR: "Nv.1 Primeiro Passo"
                ),
                badgeSymbol: "leaf.fill"
            )
        }
    }
}

/// A conditional, qualitative scenario. There is no client-side prediction fallback.
struct LifePreview: Decodable, Equatable, Sendable {
    enum Scene: String, Decodable, Sendable { case morning, night, outdoors, desk, home }
    let week: String
    let month: String
    let environment: String
    let smallStep: String
    let scene: Scene

    private struct Envelope: Decodable {
        let simulated: Bool
        let degraded: Bool?
        let future: LifePreview
    }

    static func parse(_ data: Data) -> LifePreview? {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        guard let response = try? decoder.decode(Envelope.self, from: data),
              response.simulated, response.degraded != true else { return nil }
        let f = response.future
        for text in [f.week, f.month, f.environment, f.smallStep] {
            guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  text.unicodeScalars.count <= 480, !text.contains("%"), !text.contains("％") else { return nil }
        }
        guard f.week != f.month else { return nil }
        return f
    }

    static func request(routine: String, goal: String, lang: String, allowed: Bool) -> Data? {
        let now = routine.trimmingCharacters(in: .whitespacesAndNewlines)
        let wish = goal.trimmingCharacters(in: .whitespacesAndNewlines)
        guard allowed, !now.isEmpty, now.unicodeScalars.count <= 2000, wish.unicodeScalars.count <= 2000,
              L10n.supportedLocales.contains(lang) else { return nil }
        var context = ["intervention_channel": "future_preview", "lang": lang, "routine": now]
        if !wish.isEmpty { context["goal"] = wish }
        // Old Manager rejects the empty message instead of putting a scenario into chat.
        return try? JSONSerialization.data(withJSONObject: ["message": "", "context": context] as [String: Any])
    }
}

private extension LifePreview.Scene {
    var asset: String {
        switch self {
        case .night: return "v13-future-night"
        case .outdoors: return "v13-future-outdoors"
        case .home, .desk, .morning: return "v13-future-morning"
        }
    }
}

/// One submission, either one story or a complete pair. Never promote a partial comparison.
struct LifePaths: Sendable {
    struct Stories: Sendable {
        let current: LifePreview
        let alternative: LifePreview?
        var sharesArtwork: Bool { current.scene.asset == alternative?.scene.asset }
    }

    private let current: Data
    private let alternative: Data?

    init?(routine: String, alternative: String, goal: String, lang: String, allowed: Bool) {
        guard let first = LifePreview.request(routine: routine, goal: goal, lang: lang, allowed: allowed) else { return nil }
        self.current = first
        let other = alternative.trimmingCharacters(in: .whitespacesAndNewlines)
        if other.isEmpty {
            self.alternative = nil
        } else {
            guard other != routine.trimmingCharacters(in: .whitespacesAndNewlines),
                  let second = LifePreview.request(routine: other, goal: goal, lang: lang, allowed: allowed) else { return nil }
            self.alternative = second
        }
    }

    func generate(using fetch: @Sendable (Data) async -> LifePreview?) async -> Stories? {
        guard !Task.isCancelled else { return nil }
        guard let alternative else {
            guard let story = await fetch(current), !Task.isCancelled else { return nil }
            return Stories(current: story, alternative: nil)
        }
        async let left = fetch(current)
        async let right = fetch(alternative)
        guard let a = await left, let b = await right, !Task.isCancelled,
              a.week != b.week || a.month != b.month || a.environment != b.environment else { return nil }
        return Stories(current: a, alternative: b)
    }
}

/// Shared only by the requests in one submission. A 401 refresh never resends the other story.
actor PreviewAccess {
    private var renewal: Task<String?, Never>?

    func post(token: String, active: @Sendable () async -> Bool = { true },
              refresh: @escaping @Sendable () async -> String?,
              send: @Sendable (String) async -> (Int, Data)?) async -> Data? {
        var credential = token
        for attempt in 0...1 {
            guard !Task.isCancelled, await active(), let (code, data) = await send(credential),
                  !Task.isCancelled, await active() else { return nil }
            if code == 200 { return data }
            guard code == 401, attempt == 0 else { return nil }
            if renewal == nil { renewal = Task { await refresh() } }
            guard let next = await renewal?.value, !next.isEmpty, next != token else { return nil }
            credential = next
        }
        return nil
    }
}

// MARK: - View
private extension LifePaths {
    func generate(base: URL, generation: UUID) async -> Stories? {
        await ChatDeadline.run(seconds: 20) {
            var client = ChatClient(baseURL: base)
            client.identity = {
                guard ConsentStore.agreed, AppState.shared.chatGeneration == generation else { return nil }
                return ChatClient.currentOwner()
            }
            let api = client
            guard let owner = await api.identity(), let token = await api.token(refresh: false) else { return nil }
            let access = PreviewAccess()
            let stories = await generate { body in
                let data = await access.post(token: token, active: { await api.identity() == owner },
                                             refresh: { await api.token(refresh: true) }) { value in
                    var request = URLRequest(url: base.appendingPathComponent("manager/chat"))
                    request.httpMethod = "POST"
                    request.timeoutInterval = 18
                    request.setValue("Bearer " + value, forHTTPHeaderField: "Authorization")
                    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    request.httpBody = body
                    guard let (data, response) = try? await api.chatSession.data(for: request),
                          let code = (response as? HTTPURLResponse)?.statusCode else { return nil }
                    return (code, data)
                }
                return data.flatMap(LifePreview.parse)
            }
            guard await api.identity() == owner else { return nil }
            return stories
        }
    }
}

/// A different view of the neighbourhood for each Manager-selected setting.
private struct LifeScene: View {
    let setting: LifePreview.Scene
    var body: some View {
        Image(setting.asset)
            .resizable().scaledToFit()
            .clipShape(RoundedRectangle(cornerRadius: 22))
            .accessibilityHidden(true)
    }
}

struct FutureSimulationView: View {
    @ObservedObject private var account = AppState.shared
    @State private var initialGeneration = AppState.shared.chatGeneration

    var body: some View {
        FutureRoutineEditor(generation: account.chatGeneration, canSeed: initialGeneration == account.chatGeneration)
            .id(account.chatGeneration)
    }
}

private struct FutureRoutineEditor: View {
    let generation: UUID
    let canSeed: Bool
    @EnvironmentObject private var state: OnboardingState
    @State private var routine = ""
    @State private var goal = ""
    @State private var seeded = false
    @State private var alternative = ""
    @State private var preview: LifePaths.Stories?
    @State private var loading: UUID?
    @State private var failed = false
    @FocusState private var typing: Bool

    private func t(_ ja: String, _ en: String, _ es: String, _ fr: String, _ de: String, _ pt: String) -> String {
        L10n.t6(ja: ja, en: en, es: es, fr: fr, de: de, ptBR: pt)
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text(comparing ? t("二つの暮らし", "Two possible futures", "Dos futuros posibles", "Deux futurs possibles", "Zwei mögliche Wege", "Dois futuros possíveis") : t("今の暮らしを続けたら", "If life continues like this", "Si sigues así", "Si ce rythme continue", "Wenn es so weitergeht", "Se esse ritmo continuar"))
                    .font(.title.bold()).accessibilityAddTraits(.isHeader)
                    .accessibilityIdentifier("v13-future-title")
                if let preview {
                    story(preview)
                } else {
                    LifeScene(setting: .home)
                    editor
                }
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 22)
            .frame(maxWidth: 620, alignment: .leading)
            .frame(maxWidth: .infinity)
        }
        .scrollDismissesKeyboard(.interactively)
        .background(Color(uiColor: .systemBackground))
        .onAppear {
            guard canSeed, !seeded else { return }
            seeded = true
            if ["ja", "en"].contains(L10n.lang), let sleep = state.sleepTitle {
                routine = t("いつもの睡眠時間は" + sleep, "My usual sleep duration is " + sleep,
                            "Suelo dormir " + sleep, "Je dors en général " + sleep,
                            "Übliche Schlafdauer " + sleep, "Costumo dormir " + sleep)
            }
            goal = state.goal
        }
        .onDisappear {
            loading = nil
            typing = false
            if !ConsentStore.agreed { preview = nil }
        }
        .task(id: loading) {
            guard let id = loading else { return }
            let result = await generate()
            guard !Task.isCancelled, id == loading else { return }
            guard ConsentStore.agreed, AppState.shared.chatGeneration == generation else { loading = nil; return }
            preview = result
            failed = result == nil
            loading = nil
        }
    }

    private var editor: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(t("今の習慣", "Your routine", "Tu rutina", "Ton quotidien", "Dein Alltag", "Sua rotina")).font(.headline)
            TextField(t("例　寝る前に動画を見ている", "I watch videos before bed", "Veo vídeos antes de dormir", "Je regarde des vidéos le soir", "Abends schaue ich Videos", "Vejo vídeos antes de dormir"), text: $routine, axis: .vertical)
                .lineLimit(1...4).focused($typing).textFieldStyle(.roundedBorder)
                .disabled(loading != nil)
                .accessibilityIdentifier("v13-future-routine")
            Text(t("別の習慣と比べる（任意）", "Compare another routine (optional)", "Comparar otra rutina (opcional)", "Comparer une autre habitude (facultatif)", "Andere Gewohnheit vergleichen (optional)", "Comparar outra rotina (opcional)")).font(.headline)
            TextField(t("例　寝る前に本を読む", "I read before bed", "Leo antes de dormir", "Je lis avant de dormir", "Abends lese ich", "Leio antes de dormir"), text: $alternative, axis: .vertical)
                .lineLimit(1...4).focused($typing).textFieldStyle(.roundedBorder)
                .disabled(loading != nil)
                .accessibilityIdentifier("v13-future-alternative")
            if comparing && alternative.trimmingCharacters(in: .whitespacesAndNewlines) == routine.trimmingCharacters(in: .whitespacesAndNewlines) {
                Text(t("違う習慣を入力するか、別の習慣を空欄にしてください。", "Use a different routine or leave the second field blank.", "Cambia la otra rutina o déjala en blanco.", "Modifiez la deuxième habitude ou laissez le champ vide.", "Ändere die zweite Gewohnheit oder lass das Feld leer.", "Mude a outra rotina ou deixe o campo em branco.")).font(.footnote)
            }
            Text(t("こうなりたい（任意）", "Your goal (optional)", "Tu objetivo (opcional)", "Ton objectif (facultatif)", "Dein Ziel (optional)", "Seu objetivo (opcional)")).font(.headline)
            TextField(t("目標", "Goal", "Objetivo", "Objectif", "Ziel", "Objetivo"), text: $goal, axis: .vertical)
                .lineLimit(1...3).focused($typing).textFieldStyle(.roundedBorder)
                .disabled(loading != nil)
                .accessibilityIdentifier("v13-future-goal")
            Text(comparing ? t("二つの習慣を同じ目標と一緒に別々にAIに送ります。それぞれの暮らしを想像してみましょう。", "Each routine goes to the AI separately with the same optional goal. Imagine where each might lead.", "La IA recibe cada rutina por separado con el mismo objetivo opcional para imaginar dos futuros.", "Chaque habitude est envoyée séparément à l’IA avec le même objectif facultatif pour imaginer deux futurs.", "Die KI erhält beide Gewohnheiten einzeln mit demselben optionalen Ziel und entwirft zwei mögliche Wege.", "A IA recebe cada rotina separadamente com o mesmo objetivo opcional para imaginar dois futuros.") : t("上の内容をAIに送り、今の習慣が続いた場合の一例を描きます。", "The AI uses these fields to imagine one possible future if your routine continues.", "La IA recibe estos datos para imaginar un futuro posible con tu rutina actual.", "Ces réponses sont envoyées à l’IA pour imaginer une suite possible.", "Die KI erhält diese Angaben und entwirft einen möglichen Alltag.", "A IA recebe esses dados e imagina um futuro possível com sua rotina."))
                .font(.footnote).foregroundStyle(.secondary)
            if tooLong {
                Text(t("各欄を2,000文字以内にしてください", "Use at most 2,000 characters per field", "Máximo 2000 caracteres", "2 000 caractères maximum", "Maximal 2.000 Zeichen", "Máximo de 2000 caracteres"))
            }
            if failed {
                Text(t("今は描けませんでした。時間をおいて、もう一度試せます。", "The preview is unavailable. Try again later.", "Inténtalo más tarde.", "Réessaie plus tard.", "Versuche es später erneut.", "Tente de novo mais tarde."))
                    .font(.callout).accessibilityIdentifier("v13-future-error")
            }
            if loading != nil {
                ProgressView(t("これからの暮らしを描いています", "Imagining your days ahead", "Imaginando tus días", "Un instant…", "Einen Moment…", "Um momento…"))
                Button(t("キャンセル", "Cancel", "Cancelar", "Annuler", "Abbrechen", "Cancelar")) { loading = nil }
            } else {
                Button {
                    typing = false
                    failed = false
                    loading = UUID()
                } label: {
                    Text(comparing ? t("30日後の暮らしを比べる", "Compare life in 30 days", "Comparar dos futuros a 30 días", "Comparer ma vie dans 30 jours", "Mein Leben in 30 Tagen vergleichen", "Comparar minha vida em 30 dias") : t("30日後の暮らしを見る", "See life in 30 days", "Ver mi vida en 30 días", "Voir ma vie dans 30 jours", "Mein Alltag in 30 Tagen", "Ver minha vida em 30 dias"))
                        .frame(maxWidth: .infinity, minHeight: 48)
                }
                .buttonStyle(.borderedProminent)
                .tint(Color(red: 0.09, green: 0.39, blue: 0.30))
                .disabled(plan == nil)
                .accessibilityIdentifier("v13-future-preview")
            }
        }
    }

    private var comparing: Bool {
        !alternative.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    private var tooLong: Bool {
        [routine, alternative, goal].contains { $0.unicodeScalars.count > 2000 }
    }

    private var plan: LifePaths? {
        guard !tooLong else { return nil }
        return LifePaths(routine: routine, alternative: alternative, goal: goal, lang: L10n.lang, allowed: ConsentStore.agreed)
    }

    private func generate() async -> LifePaths.Stories? {
        guard let plan, let base = ManagerConfig.baseURL else { return nil }
        return await plan.generate(base: base, generation: generation)
    }

    private func story(_ stories: LifePaths.Stories) -> some View {
        VStack(alignment: .leading, spacing: 17) {
            Text(comparing ? t("どちらも、あり得る暮らしの一例です。未来は決まっていません。", "These are two possibilities. Your future is open.", "Son dos posibilidades. Tu futuro sigue abierto.", "Ce sont deux possibilités. Rien n’est écrit.", "Das sind zwei Möglichkeiten. Deine Zukunft ist offen.", "São duas possibilidades. Seu futuro está em aberto.") : t("今の習慣から想像した、ひとつの可能性です。未来は変えられます。", "One possibility based on your routine. Things can change.", "Es una posibilidad. El futuro puede cambiar.", "Un scénario possible. La suite peut changer.", "Eine Möglichkeit. Du kannst etwas verändern.", "Uma possibilidade. O futuro pode mudar."))
                .font(.subheadline).foregroundStyle(.secondary)
                .accessibilityIdentifier("v13-future-story")
            if let other = stories.alternative {
                if stories.sharesArtwork { LifeScene(setting: stories.current.scene) }
                path(routine, stories.current, showArt: !stories.sharesArtwork)
                Divider()
                path(alternative, other, showArt: !stories.sharesArtwork)
            } else {
                let item = stories.current
                path(nil, item)
                passage("leaf", t("今日の小さな一歩", "One small step today", "Un pequeño paso hoy", "Un petit pas aujourd’hui", "Ein kleiner Schritt heute", "Um pequeno passo hoje"), item.smallStep)
                    .padding(16).background(Color.green.opacity(0.10), in: RoundedRectangle(cornerRadius: 18))
            }
            Button(comparing ? t("習慣を書き直す", "Edit routines", "Editar rutinas", "Modifier les habitudes", "Gewohnheiten ändern", "Editar rotinas") : t("今の習慣を書き直す", "Edit my routine", "Editar mi rutina", "Modifier mes habitudes", "Alltag bearbeiten", "Editar rotina")) {
                preview = nil
            }
            .frame(minHeight: 44)
            .accessibilityIdentifier("v13-future-edit")
        }
    }

    private func path(_ assumption: String?, _ item: LifePreview, showArt: Bool = true) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            if let assumption {
                Text(verbatim: assumption).font(.title3.bold()).accessibilityAddTraits(.isHeader)
            }
            if showArt { LifeScene(setting: item.scene) }
            passage("calendar", t("7日後", "In 7 days", "En 7 días", "Dans 7 jours", "In 7 Tagen", "Em 7 dias"), item.week)
            passage("calendar.circle", t("30日後", "In 30 days", "En 30 días", "Dans 30 jours", "In 30 Tagen", "Em 30 dias"), item.month)
            passage("house", t("周りの景色", "Around you", "A tu alrededor", "Autour de toi", "Deine Umgebung", "Ao seu redor"), item.environment)
        }
    }

    private func passage(_ icon: String, _ title: String, _ detail: String) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Label(title, systemImage: icon).font(.headline)
            Text(detail).font(.body).lineSpacing(4).fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
