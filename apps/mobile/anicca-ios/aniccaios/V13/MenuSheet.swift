import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。Manager が会話・音声・面談から推論した習慣の確認表示、リマインド設定、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @EnvironmentObject private var state: OnboardingState
    @ObservedObject private var copy = UICopyStore.shared
    #if !DEBUG
    @ObservedObject private var account = AppState.shared
    #endif
    @Environment(\.dismiss) private var dismiss
    let onOpenPro: () -> Void
    @State private var showFeedbackSheet = false

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    if state.habits.isEmpty {
                        Text(copy.text(UICopyIntent.menuHabitsEmpty, fallback: L10n.t6(
                            ja: "表示する習慣はありません", en: "No habits to show",
                            es: "No hay hábitos para mostrar", fr: "Aucune habitude à afficher",
                            de: "Keine Gewohnheiten zum Anzeigen", ptBR: "Nenhum hábito para mostrar")))
                            .font(.footnote)
                            .foregroundStyle(Theme.grey)
                            .accessibilityIdentifier("v13-menu-habits-empty")
                    } else {
                        ForEach(state.habits) { habit in
                            VStack(alignment: .leading, spacing: 2) {
                                Text(habit.label)
                                    .foregroundStyle(Theme.ink)
                                if let detail = habit.detail, !detail.isEmpty {
                                    Text(detail)
                                        .font(.caption)
                                        .foregroundStyle(Theme.grey)
                                }
                            }
                            .accessibilityElement(children: .combine)
                            .accessibilityIdentifier("v13-menu-habit-row")
                        }
                    }
                } header: {
                    Text(copy.text(UICopyIntent.menuHabitsHeader, fallback: L10n.t6(
                        ja: "習慣", en: "Habits",
                        es: "Hábitos", fr: "Habitudes",
                        de: "Gewohnheiten", ptBR: "Hábitos")))
                        .accessibilityIdentifier("v13-menu-habits")
                }
                Section {
                    Button {
                        if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
                    } label: {
                        Label(copy.text(UICopyIntent.menuReminders, fallback: L10n.t6(
                            ja: "通知設定", en: "Notification settings",
                            es: "Ajustes de notificaciones", fr: "Réglages des notifications",
                            de: "Mitteilungseinstellungen", ptBR: "Ajustes de notificações")), systemImage: "bell")
                    }
                    .accessibilityIdentifier("v13-menu-reminders")
                    Button {
                        dismiss(); onOpenPro()
                    } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            Label(L10n.t6(
                                ja: "Proプランを見る", en: "View Pro plans",
                                es: "Ver planes Pro", fr: "Voir les offres Pro",
                                de: "Pro-Abos ansehen", ptBR: "Ver planos Pro"), systemImage: "sparkles")
                            Text(L10n.t6(
                                ja: "次の画面で料金を確認できます", en: "Check prices on the next screen",
                                es: "Consulta los precios en la siguiente pantalla", fr: "Consultez les tarifs sur l’écran suivant",
                                de: "Preise auf der nächsten Seite ansehen", ptBR: "Confira os preços na próxima tela"))
                                .font(.caption)
                                .foregroundStyle(Theme.grey)
                        }
                    }
                    .accessibilityIdentifier("v13-menu-pro")
                }
                Section {
                    Button {
                        showFeedbackSheet = true
                    } label: {
                        Label(copy.text(UICopyIntent.menuFeedback, fallback: L10n.t6(
                            ja: "感想を送る", en: "Send feedback",
                            es: "Enviar comentarios", fr: "Donner mon avis",
                            de: "Feedback senden", ptBR: "Enviar feedback")), systemImage: "bubble.left.and.text.bubble.right")
                    }
                    .accessibilityIdentifier("v13-menu-feedback")
                }
                Section(L10n.t6(
                    ja: "アニッチャの配信を見る", en: "Watch Anicca",
                    es: "Ver a Anicca", fr: "Regarder Anicca",
                    de: "Anicca ansehen", ptBR: "Assistir à Anicca")) {
                    if let twitch = URL(string: "https://www.twitch.tv/anicca_ai_live") {
                        Link(destination: twitch) {
                            Label("Twitch", systemImage: "arrow.up.right.square")
                        }
                        .accessibilityIdentifier("v13-menu-twitch")
                    }
                    if let youtube = URL(string: "https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/streams") {
                        Link(destination: youtube) {
                            Label("YouTube", systemImage: "arrow.up.right.square")
                        }
                        .accessibilityIdentifier("v13-menu-youtube")
                    }
                    if let activities = URL(string: L10n.t("https://aniccaai.com/ja#surfaces", "https://aniccaai.com/en#surfaces")) {
                        Link(destination: activities) {
                            Label(L10n.t6(
                                ja: "コントとTikTokの投稿を見る", en: "Watch a sketch and see a TikTok post",
                                es: "Ver un sketch y una publicación de TikTok", fr: "Voir un sketch et un post TikTok",
                                de: "Sketch und TikTok-Beitrag ansehen", ptBR: "Ver um esquete e um post no TikTok"),
                                systemImage: "arrow.up.right.square")
                        }
                        .accessibilityIdentifier("v13-menu-activities")
                    }
                }
                Section(copy.text(UICopyIntent.menuData, fallback: L10n.t6(
                    ja: "データの利用", en: "Data use",
                    es: "Uso de datos", fr: "Utilisation des données",
                    de: "Datennutzung", ptBR: "Uso de dados"))) {
                    ResearchConsentToggle()
                        .listRowInsets(EdgeInsets())
                    #if !DEBUG
                    if case .signedIn = account.authStatus, case let .member(id)? = ChatClient.currentOwner() {
                        VoiceConsentWithdrawal(owner: .member(id)).id(id)
                    }
                    #endif
                }
                Section(copy.text(UICopyIntent.menuAbout, fallback: L10n.t6(
                    ja: "アプリについて", en: "About",
                    es: "Acerca de", fr: "À propos",
                    de: "Über die App", ptBR: "Sobre o app"))) {
                    Text(copy.text(UICopyIntent.menuSources, fallback: L10n.t6(
                        ja: "アニッチャの返信はAIが生成します。", en: "AI generates Anicca’s replies.",
                        es: "La IA genera las respuestas de Anicca.", fr: "Les réponses d’Anicca sont générées par l’IA.",
                        de: "Die Antworten von Anicca werden von KI erstellt.", ptBR: "A IA gera as respostas da Anicca.")))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-sources")
                }
                Section {
                    Link(copy.text(UICopyIntent.menuPrivacy, fallback: L10n.t6(
                        ja: "プライバシーポリシー", en: "Privacy policy",
                        es: "Política de privacidad", fr: "Confidentialité",
                        de: "Datenschutz", ptBR: "Política de privacidade")), destination: AppConfig.privacyURL)
                    Link(copy.text(UICopyIntent.menuTerms, fallback: L10n.t6(
                        ja: "利用規約", en: "Terms",
                        es: "Condiciones de uso", fr: "Conditions d’utilisation",
                        de: "Nutzungsbedingungen", ptBR: "Termos de uso")), destination: AppConfig.termsURL)
                    HStack {
                        Text(copy.text(UICopyIntent.menuVersion, fallback: L10n.t6(
                            ja: "バージョン", en: "Version",
                            es: "Versión", fr: "Version",
                            de: "Version", ptBR: "Versão")))
                        Spacer()
                        Text(version).foregroundStyle(Theme.grey)
                    }
                }
            }
            .navigationTitle(copy.text(UICopyIntent.menuTitle, fallback: L10n.t6(
                ja: "メニュー", en: "Menu",
                es: "Menú", fr: "Menu",
                de: "Menü", ptBR: "Menu")))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(copy.text(UICopyIntent.menuClose, fallback: L10n.t6(ja: "閉じる", en: "Done", es: "Listo", fr: "Terminé", de: "Fertig", ptBR: "Concluído"))) { dismiss() }.accessibilityIdentifier("v13-menu-close") } }
            .onAppear {
                V13Analytics.menuOpened()
                Task { await copy.refresh(); await refreshHabits() }
            }
            .sheet(isPresented: $showFeedbackSheet) {
                V13FeedbackSheet(surface: "menu")
            }
        }
        .accessibilityIdentifier("v13-menu")
    }

    /// サーバーのツイン (オントロジー) に保存された推論習慣を読み戻す。手入力は廃止した。
    private func refreshHabits() async {
        guard let base = ManagerConfig.baseURL else { return }
        guard let rb = await ChatClient(baseURL: base).fetchTwin() else { return }
        if let habits = HabitOntologyCoding.decodeHabits(from: rb) {
            await MainActor.run { state.habits = habits }
        }
    }
}
