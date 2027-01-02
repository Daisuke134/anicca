import RevenueCat
import SafariServices
import StoreKit
import SwiftUI
import UIKit
import UserNotifications

/// ホームの「≡」から開くメニュー。並び、言葉、行き先は、Artifact の「メニュー」と同じ。
struct V13MenuSheet: View {
    private enum Page { case menu, channels, about, plan, widget, offline, help }

    private enum Paper: String, Identifiable {
        case privacy, terms
        var id: String { rawValue }
        var url: URL { self == .privacy ? AppConfig.privacyURL : AppConfig.termsURL }
    }

    @ObservedObject private var account = AppState.shared
    @StateObject private var signal = ElderSignal()
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    let onOpenPro: () -> Void
    var onLearned: (() -> Void)?
    /// 気づきのワークを、いつでも始める。
    var onWork: ((String) -> Void)?
    @State private var page = Page.menu
    @State private var paper: Paper?
    @State private var showFeedbackSheet = false
    @State private var showDailyWords = false

    @State private var proactive = false
    @State private var lastCall = false
    @State private var before = false
    @State private var passes = 0
    @State private var askingForNotifications = false
    @State private var authorization: UNAuthorizationStatus?
    @State private var renewalPrice: String?
    @State private var reliefSent = false
    @State private var reliefTakenBack: Bool?

    static var back: String {
        L10n.t6(ko: "돌아가기", ja: "もどる", en: "Back", es: "Volver", fr: "Retour", de: "Zurück", ptBR: "Voltar")
    }

    /// 送った時と同じIDの答えだけを取り消す。IDが違う時は、別の人の集計に印を付けない。
    private func takeBackRelief() {
        let owner = ChatClient.currentOwner()
        guard let id = AnalyticsManager.shared.reliefShareID,
              let questions = ElderMemory.load(for: owner).relief?.sent(as: id), !questions.isEmpty else {
            reliefTakenBack = false
            return
        }
        V13Analytics.reliefTakenBack(questions)
        ElderRecord.remember { $0.relief?.forgetSent(as: id) }
        reliefSent = ElderMemory.load(for: owner).relief?.hasSent == true
        reliefTakenBack = true
    }

    private func permissionText(_ status: UNAuthorizationStatus) -> String {
        switch status {
        case .authorized, .provisional, .ephemeral:
            return L10n.t6(ko: "켬", ja: "オン", en: "On", es: "Activadas", fr: "Activées", de: "Ein", ptBR: "Ativadas")
        default:
            return L10n.t6(ko: "끔", ja: "オフ", en: "Off", es: "Desactivadas", fr: "Désactivées", de: "Aus", ptBR: "Desativadas")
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

    private var widgetSteps: [String] {
        let hold = L10n.t6(ko: "홈 화면의 빈 곳을 길게 누르기", ja: "ホーム画面の、何もない所を長く押す", en: "Touch and hold an empty part of the Home Screen",
                           es: "Mantén pulsado un hueco de la pantalla de inicio", fr: "Touche longuement une zone vide de l’écran d’accueil",
                           de: "Halte eine freie Stelle auf dem Home-Bildschirm gedrückt", ptBR: "Toque e segure uma área vazia da Tela de Início")
        let add: String
        if #available(iOS 18.0, *) {
            add = L10n.t6(ko: "왼쪽 위 ‘편집’에서 ‘위젯 추가’", ja: "左上の「編集」から「ウィジェットを追加」", en: "Tap Edit, then Add Widget",
                          es: "Toca Editar y luego Añadir widget", fr: "Touche Modifier, puis Ajouter un widget",
                          de: "Tippe auf „Bearbeiten“, dann „Widget hinzufügen“", ptBR: "Toque em Editar e depois em Adicionar Widget")
        } else {
            add = L10n.t6(ko: "왼쪽 위 ‘+’ 누르기", ja: "左上の「＋」を押す", en: "Tap + at the top left",
                          es: "Toca + arriba a la izquierda", fr: "Touche + en haut à gauche",
                          de: "Tippe oben links auf +", ptBR: "Toque em + no canto superior esquerdo")
        }
        // iPhoneのウィジェットの一覧には、どの言葉でも「Anicca」と出る。
        return [hold, add, L10n.t6(ko: "‘Anicca’를 골라 두기", ja: "「Anicca」を選んで置く", en: "Choose Anicca and add it", es: "Elige Anicca y añádelo",
                                   fr: "Choisis Anicca et ajoute-le", de: "Wähle Anicca und füge es hinzu", ptBR: "Escolha Anicca e adicione")]
    }

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    private func destination(_ title: String, _ id: String, action: @escaping () -> Void) -> some View {
        Button {
            dismiss()
            action()
        } label: { ElderMenuRow(title: title) }
        .accessibilityIdentifier("v13-menu-\(id)")
    }

    private var backButton: some View {
        Button(Self.back) { page = .menu }
            .buttonStyle(ElderButtonStyle(quiet: true))
            .accessibilityIdentifier("v13-menu-back")
    }

    // MARK: 行

    private var calls: some View {
        ElderMenuGroup {
            Toggle(isOn: Binding(get: { proactive }, set: { enabled in
                ReminderPlanner.setPaused(!enabled)
                proactive = !ReminderPlanner.isPaused
            })) {
                Text(L10n.t6(
                    ko: "아니짜가 말 걸기", ja: "アニッチャからの声かけ", en: "Reminders from Anicca",
                    es: "Avisos de Anicca", fr: "Messages d’Anicca",
                    de: "Anicca meldet sich", ptBR: "Avisos de Anicca")).elderThick()
            }
            .elderRow()
            .accessibilityIdentifier("v13-menu-proactive")
            Button { showDailyWords = true } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "매일의 한마디", ja: "毎日のひとこと", en: "Daily words",
                    es: "Palabras del día", fr: "Mots du jour",
                    de: "Worte des Tages", ptBR: "Palavras do dia"))
            }
            .disabled(!proactive)
            .accessibilityIdentifier("v13-menu-daily")
            Toggle(isOn: Binding(get: { lastCall && proactive }, set: { on in
                ReminderPlanner.setLastCall(on)
                lastCall = ReminderPlanner.callsLast
            })) {
                Text(L10n.t6(
                    ko: "밤 10시, 아직인 날만", ja: "夜10時、まだの日だけ", en: "10 pm, only if not yet",
                    es: "A las 22:00, solo si falta", fr: "À 22 h, seulement si pas encore",
                    de: "22 Uhr, nur wenn noch offen", ptBR: "Às 22h, só se ainda faltar")).elderThick()
            }
            .elderRow()
            .disabled(!proactive)
            .accessibilityIdentifier("v13-menu-last-call")
            Toggle(isOn: Binding(get: { before && proactive }, set: { on in
                before = on
                Task { before = await ElderBefore.set(on) }
            })) {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                    Text(ElderScript.ui("before")).elderThick()
                    Text(ElderScript.ui("before.note")).font(ElderFont.small).foregroundStyle(ElderInk.soft)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            .elderRow()
            .disabled(!proactive)
            .accessibilityIdentifier("v13-menu-before")
            Button {
                Task { await notificationSettings() }
            } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "알림 설정", ja: "通知の設定", en: "Notification settings",
                    es: "Ajustes de notificaciones", fr: "Réglages des notifications",
                    de: "Mitteilungseinstellungen", ptBR: "Ajustes de notificações"),
                             value: authorization.map(permissionText) ?? "")
            }
            .disabled(!proactive || askingForNotifications)
            .accessibilityIdentifier("v13-menu-reminders")
        }
    }

    private var walked: some View {
        ElderMenuGroup {
            if let onWork {
                destination(Self.walkedName, "stones") { onWork("stones") }
                Button {
                    dismiss()
                    onWork("passes")
                } label: {
                    ElderMenuRow(title: L10n.t6(ko: "쉼표", ja: "休みの札", en: "Rest passes", es: "Pases de descanso",
                                                fr: "Pauses", de: "Ruhekarten", ptBR: "Passes de descanso"),
                                 value: L10n.t6(ko: "\(passes)장 남음", ja: "あと\(passes)枚", en: "\(passes) left", es: "Quedan \(passes)",
                                                fr: "Reste \(passes)", de: "Noch \(passes)", ptBR: "Restam \(passes)"))
                }
                .accessibilityIdentifier("v13-menu-passes")
            }
            if signal.offline {
                Button { page = .offline } label: { ElderFriendInviteRow.label }
                    .accessibilityIdentifier("v13-menu-friend")
            } else {
                ElderFriendInviteRow()
            }
            NavigationLink {
                SanghaView()
            } label: {
                ElderMenuRow(title: SanghaWords.menuTitle)
            }
            .accessibilityIdentifier("v13-menu-sangha")
            if let onLearned {
                destination(ElderScript.ui("learned"), "learned", action: onLearned)
                NavigationLink {
                    OnePracticeScreen()
                } label: {
                    ElderMenuRow(title: OnePracticeWords.title)
                }
                .accessibilityIdentifier("v13-menu-one-practice")
            }
            Button { page = .widget } label: {
                ElderMenuRow(title: L10n.t6(ko: "노스님을 홈 화면에 두기", ja: "長老をホーム画面に置く", en: "Keep the elder on Home", es: "Poner al anciano en Inicio",
                                            fr: "Garder l’ancien sur l’accueil", de: "Den Alten auf den Home-Bildschirm", ptBR: "Deixar o ancião na Tela de Início"))
            }
            .accessibilityIdentifier("v13-menu-widget")
        }
    }

    private var pro: some View {
        ElderMenuGroup {
            Button {
                if account.subscriptionInfo.isEntitled { page = .plan } else { dismiss(); onOpenPro() }
            } label: {
                ElderMenuRow(title: account.subscriptionInfo.isEntitled
                    ? L10n.t6(ko: "아니짜 Pro (이용 중)", ja: "アニッチャ Pro（契約中）", en: "Anicca Pro (active)", es: "Anicca Pro (activo)",
                              fr: "Anicca Pro (actif)", de: "Anicca Pro (aktiv)", ptBR: "Anicca Pro (ativo)")
                    : Self.proName)
            }
            .accessibilityIdentifier("v13-menu-pro")
        }
    }

    private static var proName: String {
        L10n.t6(ko: "아니짜 Pro", ja: "アニッチャ Pro", en: "Anicca Pro", es: "Anicca Pro", fr: "Anicca Pro", de: "Anicca Pro", ptBR: "Anicca Pro")
    }

    private static var walkedName: String {
        L10n.t6(ko: "이어 갈 날과 징표", ja: "つづける日としるし", en: "Days and marks", es: "Días y señales", fr: "Jours et marques", de: "Tage und Zeichen", ptBR: "Dias e marcas")
    }

    private static var watch: String {
        L10n.t6(ko: "아니짜 영상 보기", ja: "アニッチャの配信を見る", en: "Watch Anicca", es: "Ver a Anicca", fr: "Regarder Anicca",
                de: "Anicca ansehen", ptBR: "Assistir a Anicca")
    }

    private var others: some View {
        ElderMenuGroup {
            Button { showFeedbackSheet = true } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "의견 보내기", ja: "感想を送る", en: "Send feedback",
                    es: "Enviar comentarios", fr: "Donner mon avis",
                    de: "Feedback senden", ptBR: "Enviar feedback"))
            }
            .accessibilityIdentifier("v13-menu-feedback")
            // App Storeを開くだけ。お礼も、良い評価だけのお願いも書かない（審査の決まり）。
            if let writeReview = URL(string: "https://apps.apple.com/app/id6755129214?action=write-review") {
                Link(destination: writeReview) {
                    ElderMenuRow(title: L10n.t6(
                        ko: "App Store에 리뷰 쓰기",
                        ja: "App Storeで感想を書く", en: "Write a review on the App Store",
                        es: "Escribe una reseña en el App Store", fr: "Écrire un avis sur l’App Store",
                        de: "Eine Bewertung im App Store schreiben", ptBR: "Escreva uma avaliação na App Store"))
                        .fixedSize(horizontal: false, vertical: true)
                }
                .accessibilityIdentifier("v13-menu-write-review")
            }
            Button { page = .channels } label: { ElderMenuRow(title: Self.watch) }
                .accessibilityIdentifier("v13-menu-channels")
            Button { page = .about } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "앱 정보", ja: "アプリについて", en: "About",
                    es: "Acerca de", fr: "À propos",
                    de: "Über die App", ptBR: "Sobre o app"))
            }
            .accessibilityIdentifier("v13-menu-about")
            PracticeSyncSettings()
            Button { paper = .privacy } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "개인정보 처리방침", ja: "プライバシーポリシー", en: "Privacy Policy",
                    es: "Política de privacidad", fr: "Confidentialité",
                    de: "Datenschutz", ptBR: "Política de privacidade"))
            }
            .accessibilityIdentifier("v13-menu-privacy")
            if reliefSent {
                Button { takeBackRelief() } label: { ElderMenuRow(title: ElderReliefCopy.takeBack) }
                    .accessibilityIdentifier("v13-menu-relief-take-back")
            }
            Button { paper = .terms } label: {
                ElderMenuRow(title: L10n.t6(
                    ko: "이용약관", ja: "利用規約", en: "Terms of Use",
                    es: "Condiciones de uso", fr: "Conditions d’utilisation",
                    de: "Nutzungsbedingungen", ptBR: "Termos de uso"))
            }
            .accessibilityIdentifier("v13-menu-terms")
        }
    }

    private func section<Rows: View>(_ title: String, @ViewBuilder _ rows: () -> Rows) -> some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
            Text(title).font(ElderFont.small).foregroundStyle(ElderInk.soft).accessibilityAddTraits(.isHeader)
            ElderMenuGroup(content: rows)
        }
    }

    /// ワークはぜんぶここから始まる。終わると、ホームにもどる。
    @ViewBuilder private func works(_ onWork: @escaping (String) -> Void) -> some View {
        section(ElderScript.ui("menu.listen")) {
            destination(ElderScript.ui("menu.today"), "today") { onWork("today") }
            if !ElderLongTalk.all.isEmpty { destination(ElderLongTalk.title, "long") { onWork("long") } }
            destination(ElderScript.ui("bedtime"), "bedtime") { onWork("bedtime") }
        }
        section(ElderScript.ui("menu.move")) {
            destination(ElderScript.ui("sit"), "sit") { onWork("sit") }
            destination(ElderScript.ui("t.walk"), "walk") { onWork("walk") }
            destination(ElderScript.ui("t.stand"), "stand") { onWork("stand") }
            destination(ElderScript.ui("eveningkind"), "kind") { onWork("kind") }
        }
        section(ElderScript.ui("menu.notice")) {
            destination(ElderScript.ui("t.notice"), "notice") { onWork("notice") }
            destination(ElderScript.ui("t.fit"), "fit") { onWork("fit") }
            // 声を消している人にも出す。始まりの画面が、先に音を出してもらう。
            destination(ElderScript.ui("t.beat"), "beat") { onWork("beat") }
            destination(ElderScript.ui("t.gong"), "gong") { onWork("gong") }
            destination(OneTapBellView.title, "bell") { onWork("bell") }
        }
        section(ElderScript.ui("menu.life")) {
            destination(ElderScript.ui("menu.daily"), "everyday") { onWork("everyday") }
            destination(ElderScript.ui("menu.deed"), "deed") { onWork("deed") }
            destination(ElderScript.ui("dana.title"), "dana") { onWork("dana") }
            destination(ElderScript.ui("menu.mirror"), "mirror") { onWork("mirror") }
            destination(ElderScript.ui("hardnow"), "hard") { onWork("hard") }
            helpRow
        }
    }

    private var helpRow: some View {
        Button { page = .help } label: {
            ElderMenuRow(title: Self.helpTitle).fixedSize(horizontal: false, vertical: true)
        }
        .accessibilityIdentifier("v13-menu-help")
    }

    // MARK: 画面

    private var menu: some View {
        ElderPanel(title: L10n.t6(ko: "메뉴", ja: "メニュー", en: "Menu", es: "Menú", fr: "Menu", de: "Menü", ptBR: "Menu"), face: "happy") {
            if let onWork { works(onWork) }
            else { ElderMenuGroup { helpRow } }
            calls
            walked
            pro
            others
            // 研究用の送信は 1.13.0 で終わり。使い方の計測は、設定なしで全員に入る（プライバシーポリシー 3 と 5）。
            #if !DEBUG
            if case .signedIn = account.authStatus, case let .member(id)? = ChatClient.currentOwner() {
                ElderMenuGroup { VoiceConsentWithdrawal(owner: .member(id)).id(id).elderRow() }
            }
            #endif
        } footer: {
            Button(ui("close")) { dismiss() }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("v13-menu-close")
        }
    }

    private var channels: some View {
        ElderPanel(title: Self.watch) {
            ElderMenuGroup {
                if let youtube = URL(string: "https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/streams") {
                    Link(destination: youtube) { ElderMenuRow(title: "YouTube") }.accessibilityIdentifier("v13-menu-youtube")
                }
                if let twitch = URL(string: "https://www.twitch.tv/anicca_ai_live") {
                    Link(destination: twitch) { ElderMenuRow(title: "Twitch") }.accessibilityIdentifier("v13-menu-twitch")
                }
                if let tiktok = URL(string: L10n.t("https://www.tiktok.com/@anicca.jp", "https://www.tiktok.com/@aniccaen2")) {
                    Link(destination: tiktok) { ElderMenuRow(title: "TikTok") }.accessibilityIdentifier("v13-menu-tiktok")
                }
                if let instagram = URL(string: L10n.t("https://www.instagram.com/anicca.jp.videos/", "https://www.instagram.com/anicca.en/")) {
                    Link(destination: instagram) { ElderMenuRow(title: "Instagram") }.accessibilityIdentifier("v13-menu-instagram")
                }
            }
        } footer: { backButton }
    }

    private var about: some View {
        ElderPanel(title: L10n.t6(
            ko: "아니짜는 부처님의 가르침으로 이야기하는 AI 노스님입니다.", ja: "アニッチャは、仏の教えで話すAIの長老です。", en: "Anicca is an AI elder who speaks from the Buddha’s teachings.",
            es: "Anicca es un anciano de IA que habla desde las enseñanzas de Buda.", fr: "Anicca est un ancien, une IA qui parle à partir des enseignements du Bouddha.",
            de: "Anicca ist ein KI-Ältester, der aus den Lehren Buddhas spricht.", ptBR: "Anicca é um ancião de IA que fala a partir dos ensinamentos de Buda."), face: "happy") {
            ElderCard(title: L10n.t6(ko: "목소리", ja: "声", en: "Voice", es: "Voz", fr: "Voix", de: "Stimme", ptBR: "Voz"),
                      detail: L10n.t6(ko: "노스님의 목소리도 AI(Qwen3-TTS)입니다.", ja: "長老の声もAI（Qwen3-TTS）です。", en: "The voice is AI too (Qwen3-TTS).",
                                      es: "La voz también es de IA (Qwen3-TTS).", fr: "La voix aussi est créée par une IA (Qwen3-TTS).",
                                      de: "Auch die Stimme ist KI (Qwen3-TTS).", ptBR: "A voz também é de IA (Qwen3-TTS)."))
                .accessibilityIdentifier("v13-menu-voice")
            ElderCard(title: L10n.t6(ko: "버전", ja: "版", en: "Version", es: "Versión", fr: "Version", de: "Version", ptBR: "Versão"), detail: version)
        } footer: { backButton }
    }

    private static var helpTitle: String {
        L10n.t6(ko: "지금 위험하거나 스스로를 해치고 싶을 때", ja: "命の危険や自傷の衝動があるとき", en: "In immediate danger or self-harm?",
                es: "¿Peligro inmediato o autolesión?", fr: "Danger immédiat ou envie de vous faire du mal ?",
                de: "Akute Gefahr oder Selbstverletzung?", ptBR: "Perigo imediato ou autoagressão?")
    }

    /// 命の危険がある時の相談先。つらい時の道には置かないので、ここから、いつでも開ける。
    private var help: some View {
        ElderPanel(title: Self.helpTitle, text: ElderScript.text("hard.help"), face: "sad") {
            CrisisSupportCard()
        } footer: { backButton }
            .task { ElderVoice.shared.say("hard.help") }
            .onDisappear { ElderVoice.shared.hush() }
    }

    private var contract: String {
        let info = account.subscriptionInfo
        switch account.cachedOffering?.availablePackages.first(where: { $0.storeProduct.productIdentifier == info.productIdentifier })?.packageType {
        case .annual: return L10n.t6(ko: "1년 이용권", ja: "1年の契約", en: "Yearly plan", es: "Plan anual", fr: "Abonnement annuel", de: "Jahresabo", ptBR: "Plano anual")
        case .monthly: return L10n.t6(ko: "1개월 이용권", ja: "1か月の契約", en: "Monthly plan", es: "Plan mensual", fr: "Abonnement mensuel", de: "Monatsabo", ptBR: "Plano mensal")
        case .weekly: return L10n.t6(ko: "1주 이용권", ja: "1週間の契約", en: "Weekly plan", es: "Plan semanal", fr: "Abonnement hebdomadaire", de: "Wochenabo", ptBR: "Plano semanal")
        case .lifetime: return L10n.t6(ko: "평생 이용권", ja: "ずっと使える契約", en: "Lifetime", es: "Para siempre", fr: "À vie", de: "Dauerhaft", ptBR: "Vitalício")
        default: return info.displayPlanName
        }
    }

    private var nextBill: String {
        let info = account.subscriptionInfo
        guard let end = info.currentPeriodEnd else {
            return L10n.t6(ko: "계속 쓸 수 있습니다", ja: "ずっと使えます", en: "Yours to keep", es: "Tuyo para siempre", fr: "À toi pour toujours", de: "Bleibt für immer deins", ptBR: "Seu para sempre")
        }
        let day = end.formatted(Date.FormatStyle(date: .long, time: .omitted, locale: Locale(identifier: L10n.lang)))
        guard info.willRenew == true else {
            return L10n.t6(ko: "\(day)까지 쓸 수 있습니다", ja: "\(day)まで使えます", en: "Yours until \(day)", es: "Disponible hasta el \(day)", fr: "Disponible jusqu’au \(day)",
                           de: "Verfügbar bis \(day)", ptBR: "Disponível até \(day)")
        }
        let price = renewalPrice ?? info.priceDescription ?? ""
        return L10n.t6(ko: "다음 갱신: \(day)  \(price)", ja: "次の更新：\(day)　\(price)", en: "Renews \(day)" + (price.isEmpty ? "" : " for \(price)"), es: "Se renueva el \(day)  \(price)",
                       fr: "Renouvellement le \(day)  \(price)", de: "Verlängert sich am \(day)  \(price)", ptBR: "Renova em \(day)  \(price)")
            .trimmingCharacters(in: .whitespaces)
    }

    /// 次に払う値段を、App Storeに聞く。前の値段のまま続けている人には、いま売っている値段とちがうことがある。
    private func readRenewalPrice() async {
        guard let id = account.subscriptionInfo.productIdentifier,
              let product = try? await Product.products(for: [id]).first,
              let status = try? await product.subscription?.status.first(where: { $0.state == .subscribed || $0.state == .inGracePeriod }),
              case .verified(let renewal) = status.renewalInfo, let price = renewal.renewalPrice else { return }
        renewalPrice = price.formatted(product.priceFormatStyle)
    }

    private var plan: some View {
        ElderPanel(title: Self.proName, face: "laughing") {
            ElderCard(title: contract, detail: nextBill)
            ElderCard(title: L10n.t6(ko: "지금 할 수 있는 것", ja: "いま、できること", en: "What you have", es: "Lo que tienes", fr: "Ce que tu as", de: "Was du hast", ptBR: "O que você tem"),
                      detail: ElderScript.ui("d.todayPractice"))
        } footer: {
            Button(L10n.t6(ko: "변경하거나 해지하기", ja: "変える、止める", en: "Change or cancel", es: "Cambiar o cancelar", fr: "Changer ou arrêter",
                           de: "Ändern oder kündigen", ptBR: "Mudar ou cancelar")) {
                if let url = account.subscriptionInfo.managementURL ?? URL(string: "https://apps.apple.com/account/subscriptions") { openURL(url) }
            }
            .buttonStyle(ElderButtonStyle(faint: true))
            .accessibilityIdentifier("v13-menu-plan-manage")
            backButton
        }
        .task { await readRenewalPrice() }
    }

    private var widget: some View {
        ElderPanel(title: L10n.t6(ko: "나를 홈 화면에 두겠느냐", ja: "わたしを、ホームに置くかい", en: "Will you keep me on your Home Screen?", es: "¿Me pones en tu pantalla de inicio?",
                                  fr: "Tu me gardes sur ton écran d’accueil ?", de: "Behältst du mich auf deinem Home-Bildschirm?", ptBR: "Você me deixa na sua Tela de Início?"),
                   text: L10n.t6(ko: "열지 않아도 얼굴이 보인다. 그것만으로 떠올릴 수 있단다.", ja: "開かなくても、顔が見える。それだけで、思い出せる。",
                                 en: "You can see my face without opening the app. That is enough to remember.",
                                 es: "Ves mi cara sin abrir la app. Con eso basta para recordar.", fr: "Tu vois mon visage sans ouvrir l’app. Cela suffit pour se souvenir.",
                                 de: "Du siehst mein Gesicht, ohne die App zu öffnen. Das genügt, um dich zu erinnern.", ptBR: "Você vê meu rosto sem abrir o app. Isso basta para lembrar."),
                   face: "happy") {
            ForEach(Array(widgetSteps.enumerated()), id: \.offset) { n, step in ElderCard(title: "\(n + 1)", detail: step) }
        } footer: {
            Button(ui("next")) { dismiss() }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("v13-menu-widget-next")
            Button(L10n.t6(ko: "나중에", ja: "あとで", en: "Later", es: "Más tarde", fr: "Plus tard", de: "Später", ptBR: "Depois")) { page = .menu }
                .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("v13-menu-back")
        }
    }

    private var offline: some View {
        // さそいを送れるのは本人だけ。iPhoneは、つながった時に代わりには送れない。
        ElderPanel(title: L10n.t6(ko: "지금은 인터넷이 없구나", ja: "いまは、電波がないね", en: "No connection now", es: "Ahora no hay conexión", fr: "Pas de réseau pour l’instant",
                                  de: "Gerade keine Verbindung", ptBR: "Sem conexão agora"),
                   text: L10n.t6(ko: "연결되면 그때 초대를 보내자. 먼저 혼자 앉아 볼까.", ja: "つながったら、さそいを送ろう。先に、ひとりで座ろうか。",
                                 en: "Send the invitation when you are back online. Shall we sit alone first?",
                                 es: "Envía la invitación cuando vuelva la conexión. ¿Nos sentamos a solas primero?", fr: "Envoie l’invitation quand le réseau revient. On s’assoit d’abord seuls ?",
                                 de: "Schick die Einladung, wenn du wieder online bist. Sitzen wir erst allein?", ptBR: "Envie o convite quando a conexão voltar. Vamos sentar a sós primeiro?"),
                   face: "blink") {
        } footer: {
            if let onWork {
                Button(L10n.t6(ko: "혼자 앉기", ja: "ひとりで座る", en: "Sit alone", es: "Sentarme a solas", fr: "M’asseoir seul", de: "Allein sitzen", ptBR: "Sentar a sós")) {
                    dismiss()
                    onWork("breath")
                }
                .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("v13-menu-sit-alone")
            }
            backButton
        }
    }

    var body: some View {
        ZStack {
            switch page {
            case .menu:
                NavigationStack { menu.toolbar(.hidden, for: .navigationBar) }
            case .channels: channels
            case .about: about
            case .help: help
            case .plan: plan
            case .widget: widget
            case .offline: offline
            }
        }
        .task(id: scenePhase == .active && !askingForNotifications) {
            guard scenePhase == .active, !askingForNotifications else { return }
            let settings = await UNUserNotificationCenter.current().notificationSettings()
            guard !Task.isCancelled else { return }
            authorization = settings.authorizationStatus
        }
        .onAppear {
            reliefSent = ElderMemory.load(for: ChatClient.currentOwner()).relief?.hasSent == true
            V13Analytics.menuOpened()
            proactive = !ReminderPlanner.isPaused
            lastCall = ReminderPlanner.callsLast
            before = ElderBefore.isOn
            passes = ElderRecord.current.practice.passes
        }
        .alert(reliefTakenBack == true ? ElderReliefCopy.takenBack : ElderReliefCopy.takeBackFailed,
               isPresented: Binding(get: { reliefTakenBack != nil }, set: { if !$0 { reliefTakenBack = nil } })) {
            Button(ui("close")) {}
        }
        .sheet(isPresented: $showDailyWords) { DailyWordsView() }
        .sheet(isPresented: $showFeedbackSheet) { V13FeedbackSheet(surface: "menu") }
        .fullScreenCover(item: $paper) { InAppPage(url: $0.url).ignoresSafeArea() }
        // 直に付けると、中の行の id が隠れる。背景の透明な所に付ける。
        .background(Color.clear.accessibilityIdentifier("v13-menu"))
    }
}

/// 緑の画面の、行のまとまり。
struct ElderMenuGroup<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        VStack(spacing: AstryxTokens.size.borderWidth) { content }
            .buttonStyle(.plain)
            .tint(Theme.green)
            .clipShape(RoundedRectangle(cornerRadius: AstryxTokens.radius.container))
    }
}

/// メニューの一行。左に名前、右にいまの値。
struct ElderMenuRow: View {
    let title: String
    var value = ""

    var body: some View {
        HStack(spacing: AstryxTokens.space.s3) {
            Text(title).elderThick().frame(maxWidth: .infinity, alignment: .leading)
            if !value.isEmpty { Text(value).font(ElderFont.small).elderThick() }
            Image(systemName: "chevron.right").font(ElderFont.small).foregroundStyle(ElderInk.soft).accessibilityHidden(true)
        }
        .elderRow()
    }
}

extension View {
    func elderRow() -> some View {
        font(ElderFont.label)
            .multilineTextAlignment(.leading)
            .foregroundStyle(ElderInk.words)
            .padding(.horizontal, AstryxTokens.space.s4)
            .padding(.vertical, AstryxTokens.space.s2)
            .frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch)
            .background(ElderInk.veil)
            .contentShape(Rectangle())
    }
}

/// アプリの中で開くページ。「完了」でメニューへもどる。
private struct InAppPage: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: Context) -> SFSafariViewController { SFSafariViewController(url: url) }
    func updateUIViewController(_ page: SFSafariViewController, context: Context) {}
}
