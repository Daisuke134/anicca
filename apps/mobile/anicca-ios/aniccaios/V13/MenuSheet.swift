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
    var onLearned: (() -> Void)?
    /// 気づきのワークを、いつでも始める。
    var onWork: ((String) -> Void)?
    @State private var showFeedbackSheet = false
    @State private var showDailyWords = false

    @State private var proactive = false
    @State private var lastCall = false
    @State private var row = 0
    @State private var passes = 0
    @State private var marks: [ElderPath.Mark] = []
    @State private var askingForNotifications = false
    @State private var authorization: UNAuthorizationStatus?

    private func permissionText(_ status: UNAuthorizationStatus) -> String {
        switch status {
        case .authorized:
            return L10n.t6(ko: "iOS에서 허용됨", ja: "iOSで許可済み", en: "Allowed in iOS",
                           es: "Permitidas en iOS", fr: "Autorisées dans iOS",
                           de: "In iOS erlaubt", ptBR: "Permitidas no iOS")
        case .notDetermined:
            return L10n.t6(ko: "iOS 허용을 아직 선택하지 않음", ja: "iOSの許可は未選択", en: "iOS permission not requested yet",
                           es: "Permiso de iOS aún sin solicitar", fr: "Autorisation iOS pas encore demandée",
                           de: "iOS-Erlaubnis noch nicht angefragt", ptBR: "Permissão do iOS ainda não solicitada")
        case .denied:
            return L10n.t6(ko: "iOS 설정에서 꺼짐", ja: "iOSの設定でオフ", en: "Off in iOS Settings",
                           es: "Desactivadas en Ajustes de iOS", fr: "Désactivées dans les réglages iOS",
                           de: "In den iOS-Einstellungen deaktiviert", ptBR: "Desativadas nos Ajustes do iOS")
        case .provisional:
            return L10n.t6(ko: "iOS에서 임시 허용", ja: "iOSで仮許可", en: "Provisional permission in iOS",
                           es: "Permiso provisional en iOS", fr: "Autorisation provisoire dans iOS",
                           de: "In iOS vorläufig erlaubt", ptBR: "Permissão provisória no iOS")
        case .ephemeral:
            return L10n.t6(ko: "iOS에서 기간 한정 허용", ja: "iOSで期間限定の許可", en: "Time-limited permission in iOS",
                           es: "Permiso temporal en iOS", fr: "Autorisation temporaire dans iOS",
                           de: "In iOS zeitlich begrenzt erlaubt", ptBR: "Permissão temporária no iOS")
        @unknown default:
            return L10n.t6(ko: "iOS 허용 상태를 알 수 없음", ja: "iOSの許可状態は不明", en: "iOS permission unknown",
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
            guard !ReminderPlanner.isPaused,
                  await NotificationScheduler.shared.requestAuthorizationIfNeeded(),
                  generation == AppState.shared.chatGeneration, revision == ConsentStore.revision(),
                  !ReminderPlanner.isPaused else { return }
            ReminderPlanner.scheduleNextDays()
        } else if let url = URL(string: UIApplication.openSettingsURLString) {
            _ = await UIApplication.shared.open(url)
        }
    }

    private var widgetSteps: String {
        if #available(iOS 18.0, *) {
            return L10n.t6(ko: "홈 화면의 빈 곳을 길게 누르고, 왼쪽 위 ‘편집’에서 ‘위젯 추가’를 누른 뒤 Anicca를 고르세요.", ja: "ホーム画面の何もない所を長く押し、左上の「編集」から「ウィジェットを追加」。「Anicca」を選びます。",
                           en: "Touch and hold an empty part of the Home Screen. Tap Edit, then Add Widget, and choose Anicca.",
                           es: "Mantén pulsado un hueco de la pantalla de inicio. Toca Editar, Añadir widget y elige Anicca.",
                           fr: "Touche longuement une zone vide de l’écran d’accueil. Touche Modifier, Ajouter un widget, puis choisis Anicca.",
                           de: "Halte eine freie Stelle auf dem Home-Bildschirm gedrückt. Tippe auf „Bearbeiten“, „Widget hinzufügen“ und wähle Anicca.",
                           ptBR: "Toque e segure uma área vazia da Tela de Início. Toque em Editar, Adicionar Widget e escolha Anicca.")
        }
        return L10n.t6(ko: "홈 화면의 빈 곳을 길게 누르고, 왼쪽 위 ‘+’를 누른 뒤 Anicca를 고르세요.", ja: "ホーム画面の何もない所を長く押し、左上の「＋」を押して「Anicca」を選びます。",
                       en: "Touch and hold an empty part of the Home Screen. Tap + at the top left and choose Anicca.",
                       es: "Mantén pulsado un hueco de la pantalla de inicio. Toca + arriba a la izquierda y elige Anicca.",
                       fr: "Touche longuement une zone vide de l’écran d’accueil. Touche + en haut à gauche, puis choisis Anicca.",
                       de: "Halte eine freie Stelle auf dem Home-Bildschirm gedrückt. Tippe oben links auf + und wähle Anicca.",
                       ptBR: "Toque e segure uma área vazia da Tela de Início. Toque em + no canto superior esquerdo e escolha Anicca.")
    }

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    private func name(_ mark: ElderPath.Mark) -> String {
        let n = mark.count
        switch mark.kind {
        case .drop: return L10n.t6(ko: "첫 한 방울", ja: "最初の一滴", en: "First drop", es: "Primera gota", fr: "Première goutte", de: "Erster Tropfen", ptBR: "Primeira gota")
        case .row: return L10n.t6(ko: "\(n)일 연속", ja: "\(n)日つづいた", en: "\(n) days in a row", es: "\(n) días seguidos", fr: "\(n) jours de suite", de: "\(n) Tage in Folge", ptBR: "\(n) dias seguidos")
        case .aware: return L10n.t6(ko: "알아차림 \(n)번", ja: "気づき \(n)回", en: "Noticed \(n) times", es: "Notado \(n) veces", fr: "Remarqué \(n) fois", de: "\(n)-mal bemerkt", ptBR: "Notou \(n) vezes")
        }
    }

    private var walked: some View {
        Section(L10n.t6(ko: "이어 갈 날과 징표", ja: "つづける日としるし", en: "Days and marks", es: "Días y señales", fr: "Jours et marques", de: "Tage und Zeichen", ptBR: "Dias e marcas")) {
            if row > 0 {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                    Label(L10n.t6(ko: "쉼표 \(passes)장 남음", ja: "休みの札　あと\(passes)枚", en: "Rest passes left: \(passes)", es: "Pases de descanso: \(passes)",
                                  fr: "Pauses restantes : \(passes)", de: "Ruhekarten übrig: \(passes)", ptBR: "Passes de descanso: \(passes)"), systemImage: "leaf")
                    Text(L10n.t6(
                        ko: "쉼표 한 장이 쉬는 날 하루를 지켜 줍니다. 7일을 이어 갈 때마다 한 장이 돌아옵니다. 두 장까지.", ja: "休んだ日を、一枚が守る。七日つづくごとに、一枚もどる。二枚まで。", en: "One pass covers a day off. Every seven days in a row brings one back, up to two.",
                        es: "Un pase cubre un día de descanso. Cada siete días seguidos vuelve uno, hasta dos.", fr: "Une pause couvre un jour de repos. Tous les sept jours de suite, une revient, jusqu’à deux.",
                        de: "Eine Ruhekarte trägt einen freien Tag. Alle sieben Tage in Folge kommt eine zurück, bis zu zwei.", ptBR: "Um passe cobre um dia de descanso. A cada sete dias seguidos volta um, até dois."))
                        .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                }
                .accessibilityElement(children: .combine)
                .accessibilityIdentifier("v13-menu-passes")
            }
            if let onWork {
                if row > 0 { destination(ElderPassesView.look, "leaf", "rest") { onWork("passes") } }
                destination(ElderStonesView.title, "circle.grid.2x1", "stones") { onWork("stones") }
            }
            ForEach(marks.filter { $0.kind != .row }, id: \.self) { mark in
                Label(name(mark), systemImage: "checkmark.seal.fill").foregroundStyle(Theme.green)
            }
        }
        .onAppear {
            let practice = ElderRecord.current.practice
            (row, passes) = (practice.current, practice.passes)
            marks = ElderRecord.marks
        }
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
                if let onWork {
                    Section {
                        destination(ElderScript.ui("t.notice"), "bell", "notice") { onWork("notice") }
                        destination(ElderScript.ui("t.fit"), "bell.and.waves.left.and.right", "fit") { onWork("fit") }
                        // 音に合わせて押すので、音を切っている人には出さない。
                        if ElderVoice.isEnabled {
                            destination(ElderScript.ui("t.beat"), "waveform", "beat") { onWork("beat") }
                            destination(ElderScript.ui("t.gong"), "waveform.badge.exclamationmark", "gong") { onWork("gong") }
                        }
                        destination(OneTapBellView.title, "hand.tap", "bell") { onWork("bell") }
                        destination(ElderScript.ui("t.walk"), "figure.walk", "walk") { onWork("walk") }
                        destination(ElderScript.ui("t.stroll"), "shoeprints.fill", "stroll") { onWork("stroll") }
                        destination(ElderScript.ui("bedtime"), "moon.zzz", "bedtime") { onWork("bedtime") }
                        destination(ElderScript.ui("sevendays"), "calendar", "week") { onWork("week") }
                    }
                }
                if let onLearned {
                    Section {
                        destination(ElderScript.ui("learned"), "book.closed", "learned", action: onLearned)
                        NavigationLink {
                            OnePracticeScreen()
                        } label: {
                            Label(OnePracticeWords.title, systemImage: "calendar.badge.checkmark")
                        }
                        .accessibilityIdentifier("v13-menu-one-practice")
                    }
                }
                Section {
                    Toggle(isOn: Binding(get: { proactive }, set: { enabled in
                        ReminderPlanner.setPaused(!enabled)
                        proactive = !ReminderPlanner.isPaused
                    })) {
                        Text(L10n.t6(
                            ko: "아니짜가 말 걸기", ja: "アニッチャからの声かけ", en: "Let Anicca check in",
                            es: "Dejar que Anicca me escriba", fr: "Autoriser Anicca à m’écrire",
                            de: "Anicca darf mich ansprechen", ptBR: "Permitir que Anicca me chame"))
                    }
                    .onAppear { proactive = !ReminderPlanner.isPaused }
                    .accessibilityIdentifier("v13-menu-proactive")
                    Button { showDailyWords = true } label: {
                        Label(L10n.t6(
                            ko: "매일의 한마디", ja: "毎日のひとこと", en: "Daily word",
                            es: "Palabra del día", fr: "Mot du jour",
                            de: "Wort des Tages", ptBR: "Palavra do dia"),
                              systemImage: "text.bubble")
                    }
                    .disabled(!proactive)
                    .accessibilityIdentifier("v13-menu-daily")
                    Toggle(isOn: Binding(get: { lastCall }, set: { on in
                        ReminderPlanner.setLastCall(on)
                        lastCall = ReminderPlanner.callsLast
                    })) {
                        Text(L10n.t6(
                            ko: "밤 10시, 아직인 날에만 한마디", ja: "夜10時、まだの日だけひとこと", en: "A word at 10 pm if today is still open",
                            es: "Unas palabras a las 22:00 si hoy aún no practiqué", fr: "Un mot à 22 h si je n’ai pas encore pratiqué",
                            de: "Ein Wort um 22 Uhr, wenn ich heute noch nicht geübt habe", ptBR: "Uma palavra às 22h se eu ainda não pratiquei hoje"))
                    }
                    .onAppear { lastCall = ReminderPlanner.callsLast }
                    .disabled(!proactive)
                    .accessibilityIdentifier("v13-menu-last-call")
                    Label {
                        VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                            Text(L10n.t6(ko: "노스님을 홈 화면에 두기", ja: "長老をホーム画面に置く", en: "Keep the elder on your Home Screen", es: "Pon al anciano en la pantalla de inicio",
                                         fr: "Garder l’ancien sur l’écran d’accueil", de: "Den Alten auf den Home-Bildschirm legen", ptBR: "Deixar o ancião na Tela de Início"))
                            Text(widgetSteps).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
                        }
                    } icon: { Image(systemName: "square.grid.2x2") }
                    .accessibilityElement(children: .combine)
                    .accessibilityIdentifier("v13-menu-widget")
                    Button {
                        Task { await notificationSettings() }
                    } label: {
                        Label {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(copy.text(UICopyIntent.menuReminders, fallback: L10n.t6(
                                    ko: "알림 설정", ja: "通知設定", en: "Notification settings",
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
                                ko: "Pro 플랜 보기", ja: "Proプランを見る", en: "View Pro plans",
                                es: "Ver planes Pro", fr: "Voir les offres Pro",
                                de: "Pro-Abos ansehen", ptBR: "Ver planos Pro"), systemImage: "sparkles")
                            Text(L10n.t6(
                                ko: "다음 화면에서 가격을 확인할 수 있습니다", ja: "次の画面で料金を確認できます", en: "Check prices on the next screen",
                                es: "Consulta los precios en la siguiente pantalla", fr: "Consultez les tarifs sur l’écran suivant",
                                de: "Preise auf der nächsten Seite ansehen", ptBR: "Confira os preços na próxima tela"))
                                .font(.caption)
                                .foregroundStyle(Theme.grey)
                        }
                    }
                    .accessibilityIdentifier("v13-menu-pro")
                }
                if onLearned != nil { walked }
                Section {
                    ElderFriendInviteRow()
                }
                Section {
                    Button {
                        showFeedbackSheet = true
                    } label: {
                        Label(copy.text(UICopyIntent.menuFeedback, fallback: L10n.t6(
                            ko: "의견 보내기", ja: "感想を送る", en: "Send feedback",
                            es: "Enviar comentarios", fr: "Donner mon avis",
                            de: "Feedback senden", ptBR: "Enviar feedback")), systemImage: "bubble.left.and.text.bubble.right")
                    }
                    .accessibilityIdentifier("v13-menu-feedback")
                }
                Section(L10n.t6(
                    ko: "아니짜 영상 보기", ja: "アニッチャの配信を見る", en: "Watch Anicca",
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
                                ko: "콩트와 TikTok 게시물 보기", ja: "コントとTikTokの投稿を見る", en: "Watch a sketch and see a TikTok post",
                                es: "Ver un sketch y una publicación de TikTok", fr: "Voir un sketch et un post TikTok",
                                de: "Sketch und TikTok-Beitrag ansehen", ptBR: "Ver um esquete e um post no TikTok"),
                                systemImage: "arrow.up.right.square")
                        }
                        .accessibilityIdentifier("v13-menu-activities")
                    }
                }
                // 研究用の送信は 1.13.0 で終わり。使い方の計測は、設定なしで全員に入る（プライバシーポリシー 3 と 5）。
                #if !DEBUG
                if case .signedIn = account.authStatus, case let .member(id)? = ChatClient.currentOwner() {
                    Section(copy.text(UICopyIntent.menuData, fallback: L10n.t6(
                        ko: "데이터 이용", ja: "データの利用", en: "Data use",
                        es: "Uso de datos", fr: "Utilisation des données",
                        de: "Datennutzung", ptBR: "Uso de dados"))) {
                        VoiceConsentWithdrawal(owner: .member(id)).id(id)
                    }
                }
                #endif
                Section(copy.text(UICopyIntent.menuAbout, fallback: L10n.t6(
                    ko: "앱 정보", ja: "アプリについて", en: "About",
                    es: "Acerca de", fr: "À propos",
                    de: "Über die App", ptBR: "Sobre o app"))) {
                    Text(L10n.t6(
                        ko: "아니짜는 부처님의 가르침으로 이야기하는 AI 노스님입니다.", ja: "アニッチャは、仏の教えで話すAIの長老です。", en: "Anicca is an AI elder who speaks from the Buddha’s teachings.",
                        es: "Anicca es un anciano de IA que habla desde las enseñanzas de Buda.", fr: "Anicca est un ancien, une IA qui parle à partir des enseignements du Bouddha.",
                        de: "Anicca ist ein KI-Ältester, der aus den Lehren Buddhas spricht.", ptBR: "Anicca é um ancião de IA que fala a partir dos ensinamentos de Buda."))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-sources")
                    Text(L10n.t6(ko: "노스님의 목소리는 AI(Qwen3-TTS)로 만들었습니다.", ja: "長老の声はAI（Qwen3-TTS）で作りました。", en: "The elder’s voice was generated with AI (Qwen3-TTS).",
                                 es: "La voz del anciano se generó con IA (Qwen3-TTS).", fr: "La voix de l’ancien a été créée par une IA (Qwen3-TTS).",
                                 de: "Die Stimme des Ältesten wurde mit KI erzeugt (Qwen3-TTS).", ptBR: "A voz do ancião foi gerada com IA (Qwen3-TTS)."))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-voice")
                }
                Section {
                    // App Storeを開くだけ。お礼も、良い評価だけのお願いも書かない（審査の決まり）。
                    if let writeReview = URL(string: "https://apps.apple.com/app/id6755129214?action=write-review") {
                        Link(destination: writeReview) {
                            Text(L10n.t6(
                                ko: "App Store에 리뷰 쓰기",
                                ja: "App Storeで感想を書く", en: "Write a review on the App Store",
                                es: "Escribe una reseña en el App Store", fr: "Écrire un avis sur l’App Store",
                                de: "Eine Bewertung im App Store schreiben", ptBR: "Escreva uma avaliação na App Store"))
                                .fixedSize(horizontal: false, vertical: true)
                        }
                        .accessibilityIdentifier("v13-menu-write-review")
                    }
                    Link(copy.text(UICopyIntent.menuPrivacy, fallback: L10n.t6(
                        ko: "개인정보 처리방침", ja: "プライバシーポリシー", en: "Privacy policy",
                        es: "Política de privacidad", fr: "Confidentialité",
                        de: "Datenschutz", ptBR: "Política de privacidade")), destination: AppConfig.privacyURL)
                    Link(copy.text(UICopyIntent.menuTerms, fallback: L10n.t6(
                        ko: "이용약관", ja: "利用規約", en: "Terms",
                        es: "Condiciones de uso", fr: "Conditions d’utilisation",
                        de: "Nutzungsbedingungen", ptBR: "Termos de uso")), destination: AppConfig.termsURL)
                    HStack {
                        Text(copy.text(UICopyIntent.menuVersion, fallback: L10n.t6(
                            ko: "버전", ja: "バージョン", en: "Version",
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
                ko: "메뉴", ja: "メニュー", en: "Menu",
                es: "Menú", fr: "Menu",
                de: "Menü", ptBR: "Menu")))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(copy.text(UICopyIntent.menuClose, fallback: L10n.t6(ko: "닫기", ja: "閉じる", en: "Done", es: "Listo", fr: "Terminé", de: "Fertig", ptBR: "Concluído"))) { dismiss() }.accessibilityIdentifier("v13-menu-close") } }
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
