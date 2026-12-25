import SwiftUI
import UIKit
import UserNotifications

/// ホームの「≡」から開くメニュー。リマインド設定、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @ObservedObject private var copy = UICopyStore.shared
    #if !DEBUG
    @ObservedObject private var account = AppState.shared
    #endif
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    let onOpenPro: () -> Void
    /// 長老の部屋から開いた時だけ、ほかの画面への入口を出す。
    var onOpenTab: ((Int) -> Void)?
    var onLearned: (() -> Void)?
    @State private var showFeedbackSheet = false
    @State private var showDailyWords = false

    @State private var proactive = false
    @State private var askingForNotifications = false
    @State private var authorization: UNAuthorizationStatus?

    private func permissionText(_ status: UNAuthorizationStatus) -> String {
        switch status {
        case .authorized:
            return L10n.t6(ja: "iOSで許可済み", en: "Allowed in iOS",
                           es: "Permitidas en iOS", fr: "Autorisées dans iOS",
                           de: "In iOS erlaubt", ptBR: "Permitidas no iOS")
        case .notDetermined:
            return L10n.t6(ja: "iOSの許可は未選択", en: "iOS permission not requested yet",
                           es: "Permiso de iOS aún sin solicitar", fr: "Autorisation iOS pas encore demandée",
                           de: "iOS-Erlaubnis noch nicht angefragt", ptBR: "Permissão do iOS ainda não solicitada")
        case .denied:
            return L10n.t6(ja: "iOSの設定でオフ", en: "Off in iOS Settings",
                           es: "Desactivadas en Ajustes de iOS", fr: "Désactivées dans les réglages iOS",
                           de: "In den iOS-Einstellungen deaktiviert", ptBR: "Desativadas nos Ajustes do iOS")
        case .provisional:
            return L10n.t6(ja: "iOSで仮許可", en: "Provisional permission in iOS",
                           es: "Permiso provisional en iOS", fr: "Autorisation provisoire dans iOS",
                           de: "In iOS vorläufig erlaubt", ptBR: "Permissão provisória no iOS")
        case .ephemeral:
            return L10n.t6(ja: "iOSで期間限定の許可", en: "Time-limited permission in iOS",
                           es: "Permiso temporal en iOS", fr: "Autorisation temporaire dans iOS",
                           de: "In iOS zeitlich begrenzt erlaubt", ptBR: "Permissão temporária no iOS")
        @unknown default:
            return L10n.t6(ja: "iOSの許可状態は不明", en: "iOS permission unknown",
                           es: "Permiso de iOS desconocido", fr: "Autorisation iOS inconnue",
                           de: "iOS-Berechtigung unbekannt", ptBR: "Permissão do iOS desconhecida")
        }
    }

    @MainActor private func notificationSettings() async {
        guard !askingForNotifications else { return }
        askingForNotifications = true
        defer { askingForNotifications = false }
        let generation = AppState.shared.chatGeneration
        let revision = ConsentStore.revision()
        let settings = await UNUserNotificationCenter.current().notificationSettings()
        guard generation == AppState.shared.chatGeneration, revision == ConsentStore.revision() else { return }
        if settings.authorizationStatus == .notDetermined {
            guard ConsentStore.agreed, !ReminderPlanner.isPaused,
                  await NotificationScheduler.shared.requestAuthorizationIfNeeded(),
                  generation == AppState.shared.chatGeneration, revision == ConsentStore.revision(),
                  ConsentStore.agreed, !ReminderPlanner.isPaused else { return }
            ReminderPlanner.scheduleNextDays()
        } else if let url = URL(string: UIApplication.openSettingsURLString) {
            _ = await UIApplication.shared.open(url)
        }
    }

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    private func destination(_ title: String, _ icon: String, _ id: String, action: @escaping () -> Void) -> some View {
        Button {
            dismiss()
            action()
        } label: { Label(title, systemImage: icon) }
        .accessibilityIdentifier("v13-menu-\(id)")
    }

    var body: some View {
        NavigationStack {
            List {
                if let onOpenTab {
                    Section {
                        destination(ElderScript.ui("talk"), "bubble.left", "talk") { onOpenTab(3) }
                        destination(L10n.t6(ja: "振り返り", en: "Reflection", es: "Reflexión", fr: "Réflexion", de: "Rückblick", ptBR: "Reflexão"), "leaf", "practice") { onOpenTab(2) }
                        destination(L10n.t6(ja: "面談", en: "Interview", es: "Entrevista", fr: "Entretien", de: "Gespräch", ptBR: "Entrevista"), "newspaper", "interview") { onOpenTab(1) }
                        if let onLearned { destination(ElderScript.ui("learned"), "book.closed", "learned", action: onLearned) }
                        destination(L10n.t6(ja: "紹介", en: "Share", es: "Invitar", fr: "Partage", de: "Teilen", ptBR: "Indicar"), "square.grid.2x2", "share") { onOpenTab(4) }
                    }
                }
                Section {
                    Toggle(isOn: Binding(get: { proactive }, set: { enabled in
                        ReminderPlanner.setPaused(!enabled)
                        proactive = !ReminderPlanner.isPaused
                    })) {
                        Text(L10n.t6(
                            ja: "アニッチャからの声かけ", en: "Let Anicca check in",
                            es: "Dejar que Anicca me escriba", fr: "Autoriser Anicca à m’écrire",
                            de: "Anicca darf mich ansprechen", ptBR: "Permitir que Anicca me chame"))
                    }
                    .onAppear { proactive = !ReminderPlanner.isPaused }
                    .accessibilityIdentifier("v13-menu-proactive")
                    Button { showDailyWords = true } label: {
                        Label(L10n.t6(
                            ja: "毎日のひとこと（テーマと時刻）", en: "Daily word (theme and time)",
                            es: "Palabra del día (tema y hora)", fr: "Mot du jour (thème et heure)",
                            de: "Wort des Tages (Thema und Uhrzeit)", ptBR: "Palavra do dia (tema e horário)"),
                              systemImage: "text.bubble")
                    }
                    .disabled(!proactive)
                    .accessibilityIdentifier("v13-menu-daily")
                    Button {
                        Task { await notificationSettings() }
                    } label: {
                        Label {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(copy.text(UICopyIntent.menuReminders, fallback: L10n.t6(
                                    ja: "通知設定", en: "Notification settings",
                                    es: "Ajustes de notificaciones", fr: "Réglages des notifications",
                                    de: "Mitteilungseinstellungen", ptBR: "Ajustes de notificações")))
                                if let authorization {
                                    Text(permissionText(authorization))
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                        .fixedSize(horizontal: false, vertical: true)
                                }
                            }
                        } icon: {
                            Image(systemName: "bell")
                        }
                    }
                    .disabled(!proactive || askingForNotifications)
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
                    // 日本語の声を使う条件：この名前を、アプリの中で読めるようにしておく。
                    Text(L10n.t6(ja: "長老の声もAIです。日本語の声：VOICEVOX:麒ヶ島宗麟", en: "The elder’s voice is AI too. Japanese voice: VOICEVOX (Kigashima Sourin)",
                                 es: "La voz del anciano también es IA. Voz japonesa: VOICEVOX (Kigashima Sourin)", fr: "La voix de l’ancien est aussi une IA. Voix japonaise : VOICEVOX (Kigashima Sourin)",
                                 de: "Auch die Stimme des Ältesten ist KI. Japanische Stimme: VOICEVOX (Kigashima Sourin)", ptBR: "A voz do ancião também é IA. Voz japonesa: VOICEVOX (Kigashima Sourin)"))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-voice")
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
            .task(id: scenePhase == .active && !askingForNotifications) {
                guard scenePhase == .active, !askingForNotifications else { return }
                let settings = await UNUserNotificationCenter.current().notificationSettings()
                guard !Task.isCancelled else { return }
                authorization = settings.authorizationStatus
            }
            .navigationTitle(copy.text(UICopyIntent.menuTitle, fallback: L10n.t6(
                ja: "メニュー", en: "Menu",
                es: "Menú", fr: "Menu",
                de: "Menü", ptBR: "Menu")))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(copy.text(UICopyIntent.menuClose, fallback: L10n.t6(ja: "閉じる", en: "Done", es: "Listo", fr: "Terminé", de: "Fertig", ptBR: "Concluído"))) { dismiss() }.accessibilityIdentifier("v13-menu-close") } }
            .onAppear {
                V13Analytics.menuOpened()
                Task { await copy.refresh() }
            }
            .sheet(isPresented: $showDailyWords) { DailyWordsView() }
            .sheet(isPresented: $showFeedbackSheet) {
                V13FeedbackSheet(surface: "menu")
            }
        }
        .accessibilityIdentifier("v13-menu")
    }
}
