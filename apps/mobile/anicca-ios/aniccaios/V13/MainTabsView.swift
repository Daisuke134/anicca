import SwiftUI
import UIKit

/// Home is the elder's room. Chat, interview, practice and share open from its menu; the dock leads back home.
struct MainTabsView: View {
    @ObservedObject private var account = AppState.shared
    @ObservedObject private var copy = UICopyStore.shared
    @State private var tab = 0
    @State private var showVoice = false
    @State private var keyboardVisible = false

    var body: some View {
        // The TabView must never change size. When it shrank for the dock, its container kept the
        // short height back home, and buttons below that edge could be seen but not pressed.
        TabView(selection: $tab) {
            ElderRoomView(open: { tab = $0 }).id(account.chatGeneration).tag(0).noSystemTabBar()
            docked(ChatView(showVoice: $showVoice, onGift: { tab = 4 }, onPractice: { tab = 2 }).id(account.chatGeneration)).tag(3).noSystemTabBar()
            docked(InterviewHomeView()).tag(1).noSystemTabBar()
            docked(PracticeView(onOpenChat: { tab = 3 }).id(account.chatGeneration)).tag(2).noSystemTabBar()
            docked(GrowthView()).tag(4).noSystemTabBar()
        }
        // 通知を押した人は、まず長老の部屋へ。長老がその文をもう一度言う。
        .onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in tab = 0 }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillShowNotification)) { _ in
            keyboardVisible = true
        }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillHideNotification)) { _ in
            keyboardVisible = false
        }
        #if DEBUG || ANICCA_INTERNAL_VOICE
        .sheet(isPresented: $showVoice, onDismiss: { V13Analytics.tabViewed(3) }) {
            ChatVoiceSheet(showVoice: $showVoice)
        }
        #endif
        .onAppear { V13Analytics.tabViewed(tab) }
        .task { await copy.refresh() }
        .onChange(of: tab) { selected in
            V13Analytics.tabViewed(selected)
            UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        }
    }

    /// TabView may ignore a parent's safeAreaInset, placing the text field under the dock.
    /// Reserve distinct layout space for both hit targets, inside the tab.
    private func docked(_ content: some View) -> some View {
        VStack(spacing: 0) {
            content.frame(maxWidth: .infinity, maxHeight: .infinity)
            if !keyboardVisible {
                dock.fixedSize(horizontal: false, vertical: true)
            }
        }
    }

    private var dock: some View {
        HStack(spacing: 0) {
            item(0, "house", copy.text(UICopyIntent.tabHome, fallback: L10n.t6(ja: "ホーム", en: "Home", es: "Inicio", fr: "Accueil", de: "Start", ptBR: "Início")))
            item(3, "bubble.left", L10n.t6(ja: "話す", en: "Talk", es: "Hablar", fr: "Parler", de: "Sprechen", ptBR: "Conversar"))
            item(1, "newspaper", copy.text(UICopyIntent.tabInterview, fallback: L10n.t6(ja: "面談", en: "Interview", es: "Entrevista", fr: "Entretien", de: "Gespräch", ptBR: "Entrevista")))
            item(2, "leaf", L10n.t6(ja: "振り返り", en: "Reflection", es: "Reflexión", fr: "Réflexion", de: "Rückblick", ptBR: "Reflexão"))
            item(4, "square.grid.2x2", copy.text(UICopyIntent.tabShare, fallback: L10n.t6(ja: "紹介", en: "Share", es: "Invitar", fr: "Partage", de: "Teilen", ptBR: "Indicar")))
        }
        .padding(4)
        .background(.ultraThinMaterial, in: Capsule())
        .overlay(Capsule().stroke(.primary.opacity(0.10), lineWidth: 0.7))
        .shadow(color: .black.opacity(0.06), radius: 7, y: 3)
        .padding(.horizontal, 20)
        .padding(.bottom, 1)
        .background(Color(uiColor: .systemBackground))
        .accessibilityElement(children: .contain)

    }

    private func item(_ index: Int, _ icon: String, _ label: String) -> some View {
        Button { tab = index } label: {
            Image(systemName: icon)
                .font(.system(size: 21, weight: .medium))
                .foregroundStyle(Color.primary)
                .frame(maxWidth: .infinity, minHeight: 52)
                .background(Color.primary.opacity(tab == index ? 0.075 : 0), in: Capsule())
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
        .accessibilityAddTraits(tab == index ? .isSelected : [])
        .accessibilityIdentifier("v13-tab-\(index)")
    }
}

/// The system tab bar is hidden, but after a tab switch it can still sit over the bottom of the
/// screen and take the taps meant for our own buttons. Turn its touches off as well.
private struct TabBarTouchesOff: UIViewControllerRepresentable {
    final class Controller: UIViewController {
        override func viewDidAppear(_ animated: Bool) {
            super.viewDidAppear(animated)
            guard let tabs = tabBarController else { return }
            var bar: UIView? = tabs.tabBar
            // The bar may sit in a wrapper of its own. Never touch a view that holds a tab's content.
            while let view = bar, view !== tabs.view, !tabs.children.contains(where: { $0.viewIfLoaded?.isDescendant(of: view) == true }) {
                view.isUserInteractionEnabled = false
                bar = view.superview
            }
        }
    }

    func makeUIViewController(context: Context) -> Controller { Controller() }
    func updateUIViewController(_ controller: Controller, context: Context) {}
}

private extension View {
    func noSystemTabBar() -> some View {
        toolbar(.hidden, for: .tabBar)
            .background(TabBarTouchesOff().frame(width: 0, height: 0).accessibilityHidden(true))
    }
}

/// 面談タブのランディング。アニッチャが面談の意味を説明し、大きなボタンで面談を始める。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @EnvironmentObject private var state: OnboardingState
    @ObservedObject private var copy = UICopyStore.shared
    @State private var showInterview = false

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            // タブは何度も開く画面なので待機 (呼吸) だけ。大きな動きは達成の瞬間に取っておく。
            MascotView(expression: "excited", height: 120)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text(copy.text(UICopyIntent.interviewTitle, fallback: L10n.t6(
                    ja: "面談で、わたしはもっとあなたを知れる", en: "Interviews help me know you better",
                    es: "Con una entrevista puedo conocerte mejor", fr: "Un entretien m’aide à mieux te connaître",
                    de: "Im Gespräch lerne ich dich besser kennen", ptBR: "A entrevista me ajuda a conhecer você melhor")))
                .padding(.top, 8)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(copy.text(UICopyIntent.interviewSubtitle, fallback: L10n.t6(
                    ja: "5問までの短い面談。いつでも閉じられるよ。", en: "A short interview with up to five questions. You can close it whenever you want.",
                    es: "Una entrevista breve de hasta cinco preguntas. Puedes cerrarla cuando quieras.",
                    fr: "Un entretien court, avec cinq questions au maximum. Tu peux le fermer quand tu veux.",
                    de: "Ein kurzes Gespräch mit bis zu fünf Fragen. Du kannst es jederzeit schließen.",
                    ptBR: "Uma entrevista rápida, com até cinco perguntas. Você pode sair quando quiser.")))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            Button { showInterview = true } label: { Text(copy.text(UICopyIntent.interviewStart, fallback: L10n.t6(
                    ja: "面談をはじめる", en: "Start interview", es: "Empezar la entrevista",
                    fr: "Commencer l’entretien", de: "Gespräch beginnen", ptBR: "Começar a entrevista"))) }
                .buttonStyle(ChunkyButtonStyle())
                .frame(maxWidth: .infinity, minHeight: 52)
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
                .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .task { await copy.refresh() }
        .fullScreenCover(isPresented: $showInterview) {
            InterviewView()
                .environmentObject(state)
        }
        // コンテナへの accessibilityIdentifier は子要素のID(v13-ivtab-start 等)を上書きしてしまうため付けない
    }
}

/// グロース・タブ v1: 紹介の導線だけ。機能の実在しない行は置かない (#1615 UI-6)。
struct GrowthView: View {
    private let storeURL = URL(string: "https://apps.apple.com/jp/app/id6755129214")!
    @ObservedObject private var copy = UICopyStore.shared

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text(copy.text(UICopyIntent.growthTitle, fallback: L10n.t6(
                    ja: "アニッチャを友だちに紹介する", en: "Share Anicca with a friend",
                    es: "Comparte Anicca con un amigo", fr: "Partage Anicca avec un proche",
                    de: "Teile Anicca mit Freunden", ptBR: "Compartilhe a Anicca com um amigo")))
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(copy.text(UICopyIntent.growthSubtitle, fallback: L10n.t6(
                    ja: "朝が変わるきっかけを、大切な人にも", en: "Better mornings, for someone you care about",
                    es: "Mejores mañanas para alguien que te importa", fr: "De plus belles matinées pour quelqu’un qui compte pour toi",
                    de: "Ein besserer Start in den Tag für jemanden, der dir wichtig ist", ptBR: "Manhãs melhores para quem é importante para você")))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            // モック (12/10 01:48 本人提示) と同じ、マスコット2体 (本人+友だち)。
            // 紹介カウンタは計測基盤が存在しないため置かない (実在しない数値は見せない)。
            HStack(alignment: .bottom, spacing: -18) {
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 92)
                    .opacity(0.85)
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 168)
            }
            .frame(maxWidth: .infinity)
            .padding(.top, 20)
            .accessibilityHidden(true)
            Spacer()
            ShareLink(item: storeURL) {
                Text(copy.text(UICopyIntent.growthShare, fallback: L10n.t6(
                        ja: "紹介リンクを送る", en: "Send invite link",
                        es: "Enviar enlace de invitación", fr: "Envoyer le lien d’invitation",
                        de: "Einladungslink senden", ptBR: "Enviar link de convite")))
                    .frame(maxWidth: .infinity, minHeight: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .padding(.horizontal, 24)
            .padding(.bottom, 32)
            .accessibilityIdentifier("v13-growth-share")
        }
        .background(Theme.bg.ignoresSafeArea())
        .task { await copy.refresh() }
        // 同上: v13-growth-share を潰さないようコンテナには付けない
    }
}

struct PracticeLog {
    static let minuteTotals = [0, 15, 30, 60]

    struct Day: Codable, Equatable {
        var precepts: [Int: Bool] = [:]
        var deeds: Int?
        var minutes: Int?
        /// 「いま、気づいた」を押した回数。以前の記録には無いので任意。
        var aware: Int?
    }

    /// 保存した直後に知らせる。チャットと振り返りの両方が同じ記録を見せるため。
    static let changed = Notification.Name("v13.practice.changed")

    private let generation: UUID
    private let defaults: UserDefaults
    private let key: String
    private(set) var days: [String: Day]

    static func storageKey(for owner: ChatClient.Owner?) -> String? {
        let subject: String
        switch owner {
        case .member(let id): subject = "member|" + id
        case .guest(let id): subject = "guest|" + id
        case nil: return nil
        }
        return "v13.practice." + DecisionRecordBuilder.sha256Hex(subject)
    }

    static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        if let key = storageKey(for: owner) {
            defaults.removeObject(forKey: key)
            defaults.removeObject(forKey: key + ".closed")
            ElderMemory.erase(for: owner, defaults: defaults)
        }
    }

    init?(owner: ChatClient.Owner?, generation: UUID, defaults: UserDefaults = .standard) {
        guard let key = Self.storageKey(for: owner) else { return nil }
        self.generation = generation
        self.defaults = defaults
        self.key = key
        if let data = defaults.data(forKey: key) {
            guard let saved = try? JSONDecoder().decode([String: Day].self, from: data) else { return nil }
            days = saved
        } else {
            days = [:]
        }
    }

    mutating func save(_ day: Day, for date: String, current: UUID) {
        guard current == generation else { return }
        days[date] = day == Day() ? nil : day
        if days.isEmpty { defaults.removeObject(forKey: key) }
        else if let data = try? JSONEncoder().encode(days) { defaults.set(data, forKey: key) }
        // 保存の途中で読み直さないよう、次の実行に回す。
        DispatchQueue.main.async { NotificationCenter.default.post(name: Self.changed, object: nil) }
    }

    /// 今日もう閉じた声かけ。「2026-12-25.aware」の形で、その日の分だけ残す。
    func isClosed(_ name: String, on date: String) -> Bool {
        (defaults.stringArray(forKey: key + ".closed") ?? []).contains(date + "." + name)
    }

    func close(_ name: String, on date: String, current: UUID) {
        guard current == generation else { return }
        let today = (defaults.stringArray(forKey: key + ".closed") ?? []).filter { $0.hasPrefix(date + ".") }
        defaults.set(today + [date + "." + name], forKey: key + ".closed")
    }
}

struct PracticeView: View {
    let onOpenChat: () -> Void
    @State private var log = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)
    @State private var today = Date()
    @State private var selectedDate: Date?
    private var date: Date { selectedDate ?? today }

    static var dayFormat: DateFormatter {
        let format = DateFormatter()
        format.locale = Locale(identifier: "en_US_POSIX")
        format.calendar = Calendar(identifier: .gregorian)
        format.timeZone = .autoupdatingCurrent
        format.dateFormat = "yyyy-MM-dd"
        return format
    }

    private var key: String { Self.dayFormat.string(from: date) }
    private var day: PracticeLog.Day { log?.days[key] ?? .init() }
    private var meditationHistory: PracticeProgress {
        PracticeProgress(days: log?.days ?? [:], today: Self.dayFormat.string(from: today))
    }
    private var unknown: String {
        L10n.t6(ja: "未記録", en: "Not recorded", es: "Sin registrar", fr: "Non renseigné", de: "Ohne Angabe", ptBR: "Sem registro")
    }

    private var precepts: [String] {
        [
            L10n.t6(ja: "生きものの命を奪わない", en: "Refrain from killing living beings", es: "No quitar la vida a ningún ser", fr: "Ne pas tuer d’êtres vivants", de: "Keine Lebewesen töten", ptBR: "Não tirar a vida de seres vivos"),
            L10n.t6(ja: "与えられていないものを取らない", en: "Take only what is given", es: "No tomar lo que no se me ha dado", fr: "Ne prendre que ce qui est donné", de: "Nur nehmen, was mir gegeben wird", ptBR: "Não tomar o que não me foi dado"),
            L10n.t6(ja: "性において相手を傷つけず、信頼を守る", en: "Avoid sexual harm and betrayal", es: "Evitar el daño y el engaño en la intimidad", fr: "Éviter de blesser ou de trahir dans l’intimité", de: "In der Sexualität niemanden verletzen oder hintergehen", ptBR: "Evitar ferir ou trair na intimidade"),
            L10n.t6(ja: "嘘をつかない", en: "Speak truthfully", es: "Decir la verdad", fr: "Dire la vérité", de: "Die Wahrheit sagen", ptBR: "Dizer a verdade"),
            L10n.t6(ja: "判断を曇らせる酒や薬物を避ける", en: "Avoid intoxicants that cloud the mind", es: "Evitar el alcohol y las drogas que nublan la mente", fr: "Éviter l’alcool et les drogues qui troublent l’esprit", de: "Auf berauschende Mittel verzichten", ptBR: "Evitar álcool e drogas que turvam a mente")
        ]
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text(L10n.t6(ja: "振り返り", en: "Reflection", es: "Reflexión", fr: "Réflexion", de: "Rückblick", ptBR: "Reflexão"))
                    .font(.title2.bold())
                    .accessibilityAddTraits(.isHeader)
                    .accessibilityIdentifier("v13-practice-title")
                Text(L10n.t6(ja: "書けるところだけで大丈夫。記録はこの端末にだけ残ります。", en: "Skip any item. Entries stay on this device.", es: "Puedes omitir lo que quieras. Todo se guarda en este dispositivo.", fr: "Tout est facultatif. Vos notes restent sur cet appareil.", de: "Alles ist freiwillig. Deine Einträge bleiben auf diesem Gerät.", ptBR: "Tudo é opcional. Os registros ficam neste dispositivo."))
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                Button(action: onOpenChat) {
                    Label(L10n.t6(ja: "チャットに戻る", en: "Back to chat", es: "Volver al chat", fr: "Retour au chat", de: "Zurück zum Chat", ptBR: "Voltar à conversa"), systemImage: "bubble.left")
                }
                .accessibilityIdentifier("v13-practice-open-chat")
                dateSelection
                if log != nil {
                    PracticeStreakBoard(streaks: meditationHistory.streaks)
                    preceptRows
                    totals
                    // Today's entries come first; a history of zeros says nothing yet.
                    if meditationHistory.practiceDays > 0 { practiceHistoryCard }
                }
            }
            .padding(20)
        }
        // Scrolled rows stay below the clock instead of running through it.
        .safeAreaInset(edge: .top, spacing: 0) {
            Color.clear.frame(height: 0).background(Theme.bg.ignoresSafeArea(edges: .top))
        }
        .background(Theme.bg.ignoresSafeArea())
        .environment(\.colorScheme, .light)
        .onAppear { today = Date(); reload() }
        .onReceive(NotificationCenter.default.publisher(for: PracticeLog.changed)) { _ in reload() }
        .onReceive(NotificationCenter.default.publisher(for: .NSCalendarDayChanged)) { _ in today = Date() }
        .onReceive(NotificationCenter.default.publisher(for: .NSSystemTimeZoneDidChange)) { _ in
            today = Date()
            selectedDate = nil
        }
    }


    private func reload() {
        log = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)
    }

    // Only counts already-recorded actions, never moral worth or unrecorded lessons.
    private var practiceHistoryCard: some View {
        let h = meditationHistory
        return VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            Text(L10n.t6(ja: "実践の記録", en: "Practice history", es: "Historial de práctica", fr: "Historique de pratique", de: "Übungsübersicht", ptBR: "Histórico de prática"))
                .font(.headline)
                .accessibilityAddTraits(.isHeader)
            Text(L10n.t6(ja: "できる日に、また一歩。休む日があっても大丈夫。", en: "A new day, a new beginning. Rest is okay.", es: "Cada día trae un nuevo comienzo. Descansar está bien.", fr: "Chaque jour est un nouveau départ. Le repos est permis.", de: "Jeder Tag ist ein neuer Anfang. Pausen sind in Ordnung.", ptBR: "Cada dia é um novo começo. Descansar também faz bem."))
                .font(.subheadline)
                .foregroundStyle(.secondary)
            historyRow(L10n.t6(ja: "実践した日", en: "Practice days", es: "Días de práctica", fr: "Jours de pratique", de: "Übungstage", ptBR: "Dias de prática"), h.practiceDays)
            historyRow(L10n.t6(ja: "五戒を振り返った日", en: "Days reflecting on the precepts", es: "Días de reflexión sobre los preceptos", fr: "Jours de réflexion sur les préceptes", de: "Tage mit Reflexion über die Regeln", ptBR: "Dias de reflexão sobre os preceitos"), h.reflectionDays)
            historyRow(L10n.t6(ja: "善行の記録（回）", en: "Recorded kind acts", es: "Buenas acciones registradas", fr: "Bonnes actions notées", de: "Erfasste gute Taten", ptBR: "Boas ações registradas"), h.totalKindActs)
            Divider()
            historyRow(L10n.t6(ja: "瞑想した日", en: "Meditation days", es: "Días de meditación", fr: "Jours de méditation", de: "Meditationstage", ptBR: "Dias de meditação"), h.meditationDays)
            historyRow(L10n.t6(ja: "瞑想の合計（分）", en: "Total meditation minutes", es: "Minutos totales de meditación", fr: "Minutes de méditation au total", de: "Meditationsminuten gesamt", ptBR: "Minutos de meditação no total"), h.totalMinutes)
            historyRow(L10n.t6(ja: "瞑想の連続日数", en: "Current meditation streak", es: "Días seguidos de meditación", fr: "Série de méditation actuelle", de: "Aktuelle Meditationsserie", ptBR: "Sequência atual de meditação"), h.currentStreak)
            historyRow(L10n.t6(ja: "これまでの最長連続日数", en: "Longest meditation streak", es: "Racha de meditación más larga", fr: "Plus longue série de méditation", de: "Längste Meditationsserie", ptBR: "Maior sequência de meditação"), h.longestStreak)
            Text(L10n.t6(ja: "直近7日間の瞑想（分）", en: "Last 7 days of meditation (min)", es: "Últimos 7 días de meditación (min)", fr: "7 derniers jours de méditation (min)", de: "Meditation der letzten 7 Tage (Min.)", ptBR: "Últimos 7 dias de meditação (min)"))
                .font(.subheadline.weight(.medium))
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: AstryxTokens.space.s2) {
                    ForEach(h.recentDays, id: \.key) { item in
                        VStack(spacing: AstryxTokens.space.s1) {
                            Text(String(item.key.suffix(5))).font(.caption2).foregroundStyle(.secondary)
                            Image(systemName: (item.minutes ?? 0) > 0 ? "leaf.fill" : "circle")
                                .foregroundStyle((item.minutes ?? 0) > 0 ? Theme.green : Color.secondary)
                            Text(item.minutes.map(String.init) ?? "–")
                                .font(.caption.monospacedDigit())
                        }
                        .frame(minWidth: 40)
                        .accessibilityElement(children: .ignore)
                        .accessibilityLabel(item.key)
                        .accessibilityValue(item.minutes.map(String.init) ?? unknown)
                    }
                }
            }
            .accessibilityIdentifier("v13-practice-recent")
        }
        .padding(AstryxTokens.space.s4)
        .background(Theme.card, in: RoundedRectangle(cornerRadius: AstryxTokens.radius.container))
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("v13-practice-progress")
    }

    private func historyRow(_ label: String, _ value: Int?) -> some View {
        HStack(alignment: .firstTextBaseline) {
            Text(label).fixedSize(horizontal: false, vertical: true)
            Spacer()
            Text(value.map(String.init) ?? unknown)
                .font(.body.weight(.semibold).monospacedDigit())
                .foregroundStyle(.secondary)
        }
        .accessibilityElement(children: .combine)
    }

    private var dateSelection: some View {
        VStack(alignment: .leading, spacing: 8) {
            DatePicker(L10n.t6(ja: "日付", en: "Date", es: "Fecha", fr: "Date", de: "Datum", ptBR: "Data"),
                       selection: Binding(get: { date }, set: { selectedDate = Calendar.current.isDateInToday($0) ? nil : $0 }),
                       in: ...today, displayedComponents: .date)
                .datePickerStyle(.compact)
                .accessibilityIdentifier("v13-practice-date")
            if let days = log?.days, !days.isEmpty {
                Menu(L10n.t6(ja: "記録した日", en: "Recorded days", es: "Días registrados", fr: "Jours enregistrés", de: "Erfasste Tage", ptBR: "Dias registrados")) {
                    ForEach(days.keys.sorted(by: >), id: \.self) { saved in
                        Button(saved) { if let value = Self.dayFormat.date(from: saved) { selectedDate = Calendar.current.isDateInToday(value) ? nil : value } }
                    }
                }
            }
        }
    }

    private var preceptRows: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(L10n.t6(ja: "五戒", en: "Five precepts", es: "Cinco preceptos", fr: "Cinq préceptes", de: "Fünf Übungsregeln", ptBR: "Cinco preceitos"))
                .font(.headline)
                .accessibilityAddTraits(.isHeader)
                .padding(.bottom, 6)
            ForEach(precepts.indices, id: \.self) { index in
                if index > 0 { Divider() }
                preceptRow(index)
                    .frame(minHeight: 50)
                    .padding(.vertical, 2)
            }
            if !(0..<5).allSatisfy({ day.precepts[$0] != nil }) {
                Divider()
                Button {
                    field(\.precepts).wrappedValue = Dictionary(uniqueKeysWithValues: (0..<5).map { ($0, day.precepts[$0] ?? true) })
                } label: {
                    Label(PracticeCopy.allKept, systemImage: "checkmark.circle")
                        .font(.subheadline.weight(.semibold))
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                        .contentShape(Rectangle())
                }
                .foregroundStyle(Theme.green)
                .accessibilityIdentifier("v13-practice-all-kept")
            }
        }
        .padding(16)
        .background(Theme.card, in: RoundedRectangle(cornerRadius: 18))
    }

    private func preceptRow(_ index: Int) -> some View {
        let selection = field(\.precepts[index])
        let kept = L10n.t6(ja: "守れた", en: "I kept it", es: "Lo seguí", fr: "Respecté", de: "Eingehalten", ptBR: "Segui")
        let difficult = L10n.t6(ja: "難しかった", en: "It was hard", es: "Fue difícil", fr: "C’était difficile", de: "Es war schwer", ptBR: "Foi difícil")
        let answer = selection.wrappedValue.map { $0 ? kept : difficult } ?? unknown
        return Menu {
            Button(kept) { selection.wrappedValue = true }
            Button(difficult) { selection.wrappedValue = false }
            Button(unknown) { selection.wrappedValue = nil }
        } label: {
            HStack {
                Text(precepts[index])
                    .foregroundStyle(Theme.ink)
                    .multilineTextAlignment(.leading)
                    .fixedSize(horizontal: false, vertical: true)
                Spacer(minLength: 6)
                Text(answer).font(.subheadline)
                Image(systemName: "chevron.up.chevron.down").font(.caption)
            }
            .frame(minHeight: 44)
            .contentShape(Rectangle())
        }
        .accessibilityLabel(precepts[index])
        .accessibilityValue(answer)
        .accessibilityIdentifier("v13-practice-precept-\(index)")
    }

    private var totals: some View {
        VStack(alignment: .leading, spacing: 12) {
            PracticeCounter(label: L10n.t6(ja: "善行（回）", en: "Kind acts", es: "Buenas acciones", fr: "Bonnes actions", de: "Gute Taten", ptBR: "Boas ações"),
                            value: field(\.deeds), maximum: .max, empty: unknown)
            Divider()
            PracticeCounter(label: L10n.t6(ja: "瞑想（分）", en: "Meditation (min)", es: "Meditación (min)", fr: "Méditation (min)", de: "Meditation (Min.)", ptBR: "Meditação (min)"),
                            value: field(\.minutes), maximum: 1440, empty: unknown)
            meditationTotals(field(\.minutes))
            Divider()
            PracticeCounter(label: PracticeCopy.awareCount, value: field(\.aware), maximum: .max, empty: unknown)
        }
        .padding(16)
        .background(Theme.card, in: RoundedRectangle(cornerRadius: 18))
    }

    private func field<T>(_ path: WritableKeyPath<PracticeLog.Day, T>) -> Binding<T> {
        let selected = key
        return Binding(get: { day[keyPath: path] }, set: { value in
            guard selected == key else { return }
            var entry = day
            entry[keyPath: path] = value
            log?.save(entry, for: selected, current: AppState.shared.chatGeneration)
        })
    }

    private func meditationTotals(_ minutes: Binding<Int?>) -> some View {
        let title = minutes.wrappedValue == nil
            ? L10n.t6(ja: "この日の瞑想の合計を設定", en: "Set daily meditation total",
                      es: "Fijar el total diario de meditación", fr: "Définir le total de méditation du jour",
                      de: "Meditationszeit für diesen Tag festlegen", ptBR: "Definir o total diário de meditação")
            : L10n.t6(ja: "この日の瞑想の合計を変更", en: "Change daily meditation total",
                      es: "Cambiar el total diario de meditación", fr: "Modifier le total de méditation du jour",
                      de: "Meditationszeit für diesen Tag ändern", ptBR: "Alterar o total diário de meditação")
        return Menu(title) {
            ForEach(PracticeLog.minuteTotals, id: \.self) { total in
                Button(L10n.t6(ja: "\(total)分", en: "\(total) min", es: "\(total) min",
                               fr: "\(total) min", de: "\(total) Min.", ptBR: "\(total) min")) {
                    minutes.wrappedValue = total
                }
                .accessibilityIdentifier("v13-practice-minutes-\(total)")
            }
        }
        .accessibilityIdentifier("v13-practice-minutes")
    }
}

private struct PracticeCounter: View {
    let label: String
    @Binding var value: Int?
    let maximum: Int
    let empty: String

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(label)
                Spacer()
                Text(value.map(String.init) ?? empty)
                    .monospacedDigit()
                    .foregroundStyle(.secondary)
            }
            .accessibilityElement(children: .combine)

            HStack(spacing: 8) {
                Button {
                    if let current = value, current > 0 { value = current - 1 }
                } label: {
                    Image(systemName: "minus.circle").frame(width: 44, height: 44)
                }
                .disabled((value ?? 0) <= 0)
                .accessibilityLabel(label + " −1")

                Button {
                    let current = value ?? 0
                    if current < maximum { value = current + 1 }
                } label: {
                    Image(systemName: "plus.circle").frame(width: 44, height: 44)
                }
                .disabled((value ?? 0) >= maximum)
                .accessibilityLabel(label + " ＋1")

                Spacer(minLength: 0)
                if value == nil {
                    let zero = L10n.t6(ja: "0を記録", en: "Record 0", es: "Registrar 0", fr: "Noter 0", de: "0 eintragen", ptBR: "Registrar 0")
                    Button { value = 0 } label: {
                        Text(zero).font(.subheadline).frame(minHeight: 44)
                    }
                    .accessibilityLabel(label + " " + zero)
                } else {
                    Button { value = nil } label: {
                        Image(systemName: "xmark.circle").frame(width: 44, height: 44)
                    }
                    .accessibilityLabel(L10n.t6(ja: "記録を消す", en: "Clear entry", es: "Borrar registro", fr: "Effacer la saisie", de: "Eintrag löschen", ptBR: "Apagar registro") + " " + label)
                }
            }
            .font(.title2)
        }
    }
}
