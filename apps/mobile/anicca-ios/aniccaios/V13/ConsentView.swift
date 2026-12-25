import SwiftUI
import UserNotifications

/// 最初のチャット前に出すAI送信の同意画面(ガイドライン 5.1.2)。
/// 同意するまで、チャット・ツイン同期・会話の送信は一切行わない。
enum ConsentStore {
    static let key = "anicca.ai.consent.v1"
    private static let revisionKey = key + ".revision"
    static var agreed: Bool { UserDefaults.standard.bool(forKey: key) }

    /// Discard a late previously-authorized read even if consent was granted again.
    /// This session marker contains no answer, profile, or account ID.
    static func revision(_ defaults: UserDefaults = .standard) -> String {
        defaults.string(forKey: revisionKey) ?? "legacy"
    }

    static func agree(_ defaults: UserDefaults = .standard) {
        if !defaults.bool(forKey: key) { defaults.set(UUID().uuidString, forKey: revisionKey) }
        defaults.set(true, forKey: key)
    }
    /// メニューから同意を取り消したとき用(次に開いたとき同意画面に戻る)
    static func revoke(_ defaults: UserDefaults = .standard) {
        defaults.removeObject(forKey: key)
        defaults.set(UUID().uuidString, forKey: revisionKey)
    }
}

struct AIConsentView: View {
    @ObservedObject private var account = AppState.shared
    let onAgree: () -> Void

    var body: some View {
        AccountConsentView(generation: account.chatGeneration, onAgree: onAgree)
            .id(account.chatGeneration)
    }
}

private struct AccountConsentView: View {
    let generation: UUID
    let onAgree: () -> Void
    @Environment(\.scenePhase) private var scenePhase
    @State private var canRequestReminders = false
    @State private var wantsReminders = false
    @State private var declined = false
    @State private var researchOptIn = ResearchConsent.agreed

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Image("v13-happy").resizable().scaledToFit().frame(height: 88)
                    .frame(maxWidth: .infinity)
                    .padding(.top, 24)
                Text(L10n.t6(
                    ja: "AIと話す前に", en: "Before you chat",
                    es: "Antes de chatear", fr: "Avant de discuter",
                    de: "Vor dem Chat", ptBR: "Antes de conversar"))
                    .font(.title2.bold()).foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                // What is sent, where it goes and what is kept stay above the button. Only detail folds.
                Text(L10n.t6(
                    ja: "返事はAIが作ります。同意すると、次の内容を私たちのサーバー経由でAIの提供元に送ります。",
                    en: "AI writes Anicca’s replies. If you agree, we send the following to our AI provider through our server.",
                    es: "La IA escribe las respuestas de Anicca. Si aceptas, enviamos lo siguiente al proveedor de IA a través de nuestro servidor.",
                    fr: "L’IA rédige les réponses d’Anicca. Avec ton accord, nous envoyons ceci au fournisseur d’IA via notre serveur.",
                    de: "Eine KI schreibt Aniccas Antworten. Wenn du zustimmst, senden wir Folgendes über unseren Server an den KI-Anbieter.",
                    ptBR: "A IA escreve as respostas da Anicca. Se você aceitar, enviamos o seguinte ao provedor de IA pelo nosso servidor."))
                    .font(.subheadline).foregroundStyle(Theme.ink)
                VStack(alignment: .leading, spacing: 6) {
                    bullet(L10n.t6(
                        ja: "あなたが書いたメッセージと直近の会話",
                        en: "The messages you write and the recent conversation",
                        es: "Tus mensajes y la conversación reciente",
                        fr: "Tes messages et la conversation récente",
                        de: "Deine Nachrichten und der letzte Gesprächsverlauf",
                        ptBR: "Suas mensagens e a conversa recente"))
                    bullet(L10n.t6(
                        ja: "目標・性格・睡眠・気分などの回答",
                        en: "Your answers on goals, personality, sleep and mood",
                        es: "Tus respuestas sobre objetivos, personalidad, sueño y ánimo",
                        fr: "Tes réponses sur tes objectifs, ta personnalité, ton sommeil et ton humeur",
                        de: "Deine Antworten zu Zielen, Persönlichkeit, Schlaf und Stimmung",
                        ptBR: "Suas respostas sobre metas, personalidade, sono e humor"))
                }
                .font(.subheadline)
                Text(L10n.t6(
                    ja: "回答は、あなたに合わせて話すため、私たちのサーバーにも保存します。名前・年齢・性別はAIに送りません。",
                    en: "We also store your answers on our server to personalize replies. Your name, age and gender are not sent to the AI.",
                    es: "También guardamos tus respuestas en nuestro servidor para personalizar la conversación. Tu nombre, edad y género no se envían a la IA.",
                    fr: "Nous conservons aussi tes réponses sur notre serveur pour personnaliser l’échange. Ton nom, ton âge et ton genre ne sont pas envoyés à l’IA.",
                    de: "Wir speichern deine Antworten auch auf unserem Server, um Gespräche anzupassen. Name, Alter und Geschlecht werden nicht an die KI gesendet.",
                    ptBR: "Também guardamos suas respostas no nosso servidor para personalizar a conversa. Seu nome, idade e gênero não são enviados à IA."))
                    .font(.subheadline).foregroundStyle(Theme.ink)
                DisclosureGroup {
                    VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
                        Text(L10n.t6(
                            ja: "性格はビッグファイブの質問、睡眠や気分は朝の過ごし方なども含む初期設定での回答です。同意するまでAIには送信しません。",
                            en: "Personality means the Big Five questions. Sleep and mood include your setup answers, such as mornings. Nothing is sent to the AI until you agree.",
                            es: "La personalidad se refiere a las preguntas Big Five. Sueño y ánimo incluyen tus respuestas iniciales, como las mañanas. No se envía nada a la IA sin tu permiso.",
                            fr: "La personnalité correspond aux questions du Big Five. Le sommeil et l’humeur incluent tes réponses initiales, comme les matins. Rien n’est envoyé à l’IA sans ton accord.",
                            de: "Persönlichkeit meint die Big-Five-Fragen. Schlaf und Stimmung umfassen deine ersten Angaben, etwa zum Morgen. Ohne deine Zustimmung wird nichts an die KI gesendet.",
                            ptBR: "Personalidade são as perguntas do Big Five. Sono e humor incluem suas respostas iniciais, como as manhãs. Nada é enviado à IA sem sua permissão."))
                            .font(.footnote).foregroundStyle(Theme.ink)
                        Text(L10n.t6(
                            ja: "同意後は、アニッチャから話しかけることがあります。そのひとことを作るためにAIに送るのは、言語、端末での時間帯（朝・昼・夕・夜）、選んだ希望の区分（未選択なら「指定なし」）だけです。",
                            en: "After you agree, Anicca may speak first. For that opening, we send the AI only your language, the time of day on your device and the preference you chose (unspecified if you skipped it).",
                            es: "Si aceptas, Anicca puede iniciar la conversación. Para ese primer mensaje solo enviamos a la IA tu idioma, el momento del día según tu dispositivo y la preferencia que elegiste (sin especificar si no elegiste ninguna).",
                            fr: "Avec ton accord, Anicca peut ouvrir la conversation. Pour ce premier message, nous envoyons à l’IA uniquement ta langue, le moment de la journée selon ton appareil et ton choix de préférence (« non précisé » si tu n’as rien choisi).",
                            de: "Nach deiner Zustimmung kann Anicca das Gespräch beginnen. Für diese erste Nachricht senden wir der KI nur deine Sprache, die Tageszeit auf deinem Gerät und deinen gewählten Wunsch (ohne Auswahl „nicht angegeben“).",
                            ptBR: "Se você aceitar, a Anicca pode iniciar a conversa. Para essa primeira mensagem, enviamos à IA apenas seu idioma, o período do dia no aparelho e o tipo de preferência que você escolheu (não informado se não escolheu)."))
                            .font(.footnote).foregroundStyle(Theme.ink)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.top, AstryxTokens.space.s2)
                } label: {
                    Text(L10n.t6(
                        ja: "くわしく見る", en: "More detail",
                        es: "Más información", fr: "En savoir plus",
                        de: "Mehr dazu", ptBR: "Mais detalhes"))
                        .font(.footnote.bold())
                }
                .tint(Theme.accent)
                .accessibilityIdentifier("v13-consent-details")
                if canRequestReminders {
                    Toggle(isOn: $wantsReminders) {
                        Text(L10n.t6(
                            ja: "リマインダーの通知を受け取る（任意）",
                            en: "Receive reminder notifications (optional)",
                            es: "Recibir notificaciones de recordatorio (opcional)",
                            fr: "Recevoir des notifications de rappel (facultatif)",
                            de: "Benachrichtigungen zur Erinnerung erhalten (freiwillig)",
                            ptBR: "Receber notificações de lembrete (opcional)"))
                            .font(.subheadline.bold()).foregroundStyle(Theme.ink)
                    }
                    .tint(Theme.green)
                    .accessibilityIdentifier("v13-consent-reminders")
                }
                ResearchConsentToggle(selection: $researchOptIn)
                if declined {
                    Text(L10n.t6(
                        ja: "同意しないと、AIチャットは使えません。初期設定での回答はこの端末に残ります。",
                        en: "AI chat requires your agreement. Your setup answers stay on this device.",
                        es: "Para usar el chat con IA tienes que aceptar. Tus respuestas iniciales se guardan en este dispositivo.",
                        fr: "Il faut ton accord pour discuter avec l’IA. Tes réponses initiales restent sur cet appareil.",
                        de: "Für den KI-Chat ist deine Zustimmung nötig. Deine ersten Antworten bleiben auf diesem Gerät.",
                        ptBR: "O chat com IA precisa da sua autorização. Suas respostas iniciais ficam neste aparelho."))
                        .font(.footnote).foregroundStyle(Theme.accent)
                }
                Button {
                    guard generation == AppState.shared.chatGeneration else { return }
                    ConsentStore.agree()
                    if researchOptIn != ResearchConsent.agreed {
                        ResearchConsent.set(researchOptIn)
                    }
                    if canRequestReminders && wantsReminders {
                        Task {
                            guard generation == AppState.shared.chatGeneration, ConsentStore.agreed,
                                  await NotificationScheduler.shared.requestAuthorizationIfNeeded(),
                                  generation == AppState.shared.chatGeneration, ConsentStore.agreed else { return }
                            ReminderPlanner.scheduleNextDays(name: "", goal: "")
                        }
                    }
                    V13Analytics.consentAgreed()
                    onAgree()
                } label: {
                    Text(L10n.t6(
                        ja: "同意して始める", en: "Agree and start",
                        es: "Aceptar y empezar", fr: "Accepter et commencer",
                        de: "Zustimmen und starten", ptBR: "Aceitar e começar"))
                        .font(.body.bold()).frame(maxWidth: .infinity).padding(.vertical, 16)
                }
                .buttonStyle(ChunkyButtonStyle())
                .accessibilityIdentifier("v13-consent-agree")

                if !declined {
                    Button(L10n.t6(
                        ja: "同意しない", en: "Not now",
                        es: "Ahora no", fr: "Pas maintenant",
                        de: "Jetzt nicht", ptBR: "Agora não")) { declined = true }
                        .font(.subheadline).foregroundStyle(Theme.grey)
                        .frame(maxWidth: .infinity)
                        .accessibilityIdentifier("v13-consent-decline")
                }

                HStack(spacing: 16) {
                    Link(L10n.t6(
                        ja: "プライバシーポリシー", en: "Privacy policy",
                        es: "Política de privacidad", fr: "Confidentialité",
                        de: "Datenschutz", ptBR: "Política de privacidade"), destination: AppConfig.privacyURL)
                    Link(L10n.t6(
                        ja: "利用規約", en: "Terms",
                        es: "Condiciones de uso", fr: "Conditions d’utilisation",
                        de: "Nutzungsbedingungen", ptBR: "Termos de uso"), destination: AppConfig.termsURL)
                }
                .font(.footnote)
                .frame(maxWidth: .infinity)
                .padding(.bottom, 24)
            }
            .padding(.horizontal, 24)
        }
        .background(Theme.bg.ignoresSafeArea())
        .accessibilityIdentifier("v13-consent")
        .onAppear { V13Analytics.consentViewed() }
        .task(id: scenePhase) {
            guard scenePhase == .active else { return }
            let settings = await UNUserNotificationCenter.current().notificationSettings()
            guard !Task.isCancelled else { return }
            canRequestReminders = settings.authorizationStatus == .notDetermined
        }
    }

    private func bullet(_ text: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            Text("•").foregroundStyle(Theme.green)
            Text(text)
        }
    }
}

/// 研究データ (介入と結果の記録) への任意の同意スイッチ。既定はオフ。オフでもアプリは全部使える (ガイドライン 5.1.2(i))。
/// 同意画面とメニューの両方に置き、いつでも変えられるようにする。送る内容は DecisionRecorder.swift の冒頭を参照。
struct ResearchConsentToggle: View {
    private struct WithdrawalRequest: Identifiable {
        let id: UUID
        let owner: String
    }

    @State private var withdrawal: WithdrawalRequest?
    private let selection: Binding<Bool>?
    @ObservedObject private var recorder = DecisionRecorder.shared
    @ObservedObject private var account = AppState.shared

    init(selection: Binding<Bool>? = nil) {
        self.selection = selection
    }

    private var withdrawalTitle: String {
        L10n.t6(
            ja: "アカウント全体で研究参加を取り消す", en: "Withdraw this account from research",
            es: "Retirar esta cuenta del estudio", fr: "Retirer ce compte de l’étude",
            de: "Studienteilnahme für dieses Konto widerrufen", ptBR: "Retirar esta conta do estudo")
    }

    private var toggleBinding: Binding<Bool> {
        if let selection {
            return selection
        }
        let generation = account.chatGeneration
        return Binding(get: { recorder.hasConsent }, set: { v in
            guard generation == AppState.shared.chatGeneration else { return }
            ResearchConsent.set(v)
        })
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            let withdrawn = recorder.researchWithdrawn
            Toggle(isOn: withdrawn ? .constant(false) : toggleBinding) {
                Text(L10n.t6(
                    ja: "研究データとして使ってよい（任意）", en: "Allow use as research data (optional)",
                    es: "Permitir el uso para investigación (opcional)", fr: "Autoriser l’usage pour la recherche (facultatif)",
                    de: "Forschungsnutzung erlauben (freiwillig)", ptBR: "Permitir o uso em pesquisa (opcional)"))
                    .font(.subheadline.bold()).foregroundStyle(Theme.ink)
            }
            .tint(Theme.green)
            .disabled(withdrawn)
            .accessibilityIdentifier("v13-research-consent")
            if withdrawn && !recorder.pending.isEmpty {
                Text(L10n.t6(
                    ja: "この端末での記録は停止しました。撤回申請はサーバーの受領待ちです。",
                    en: "Recording has stopped here. Your withdrawal is awaiting server confirmation.",
                    es: "El registro se detuvo aquí. Falta que el servidor confirme tu retirada.",
                    fr: "La collecte a cessé ici. Le serveur doit encore confirmer ton retrait.",
                    de: "Die Erfassung ist hier gestoppt. Die Serverbestätigung für den Widerruf steht noch aus.",
                    ptBR: "O registro parou aqui. Seu pedido de retirada aguarda confirmação do servidor."))
                    .font(.footnote).foregroundStyle(Theme.ink)
            } else if withdrawn {
                Text(L10n.t6(
                    ja: "研究への参加を停止しました。このアカウントでは現在、再参加できません。",
                    en: "Research participation is off. You can’t rejoin with this account right now.",
                    es: "Has dejado de participar en el estudio. Por ahora no puedes volver a participar con esta cuenta.",
                    fr: "Votre participation à l’étude a pris fin. Vous ne pouvez pas vous réinscrire avec ce compte pour le moment.",
                    de: "Die Studienteilnahme ist beendet. Mit diesem Konto ist derzeit keine erneute Teilnahme möglich.",
                    ptBR: "Sua participação no estudo foi encerrada. No momento, não é possível voltar a participar com esta conta."))
                    .font(.footnote).foregroundStyle(Theme.ink)
            }
            Text(L10n.t6(
                ja: "声かけの後の反応を調べるため、種類・時刻・IDなどの記録を送ります。会話の本文・目標文・名前は含めません。オフでも全機能を使えます。",
                en: "To study what happens after Anicca reaches out, we send records such as event types, times and IDs. Your messages, goal text and name are excluded. All features work with this off.",
                es: "Para estudiar qué ocurre tras un mensaje de Anicca, enviamos registros como tipo de evento, hora e ID. Se excluyen tus mensajes, objetivos y nombre. Todo funciona sin esta opción.",
                fr: "Pour étudier l’effet des messages d’Anicca, nous envoyons des données comme le type d’événement, l’heure et des identifiants. Tes messages, objectifs et nom sont exclus. Tout fonctionne sans cette option.",
                de: "Um die Wirkung von Aniccas Nachrichten zu untersuchen, senden wir Daten wie Ereignisart, Zeit und IDs. Nachrichten, Zieltexte und Name sind ausgenommen. Alle Funktionen bleiben ohne diese Option verfügbar.",
                ptBR: "Para estudar o efeito das mensagens da Anicca, enviamos registros como tipo de evento, horário e ID. Suas mensagens, metas e nome ficam de fora. Tudo funciona com a opção desativada."))
                .font(.footnote).foregroundStyle(Theme.grey)
            DisclosureGroup {
                Text(L10n.t6(
                    ja: "声かけの後の返信や目標達成を調べます。研究用に種類・時刻・ID、同意状況、会話回数、選択回答と回数から作ったハッシュ、アプリの版や応答の選び方などを送ります。本文・目標文・名前は含めません。オフでも全機能を使えます。オフにするとこの端末での記録が止まります。会員はメニューから別途、全端末分の研究参加を取り消せます。",
                    en: "We study replies and goals completed after Anicca reaches out. We send event types, times, IDs, consent status, turn counts, a hash of your choices and turn count, app version and reply selection details. We exclude your name, messages and goal text. All features work with this off. Off stops recording on this device. Members can withdraw across all devices separately in the menu.",
                    es: "Estudiamos las respuestas y los objetivos cumplidos tras un mensaje de Anicca. Enviamos tipo de evento, hora, ID, consentimiento, número de turnos, un hash de tus elecciones y ese número, versión de la app y cómo se elige la respuesta. Se excluyen tu nombre y el texto de mensajes y objetivos. Todo funciona sin esta opción. Desactivarla detiene el registro en este dispositivo. Si tienes cuenta, puedes retirarte en todos tus dispositivos desde el menú.",
                    fr: "Nous étudions les réponses et les objectifs atteints après un message d’Anicca. Nous envoyons le type et l’heure des événements, les identifiants, le consentement, le nombre de tours, une empreinte de tes choix et de ce nombre, la version de l’app et le mode de sélection des réponses. Ton nom et le texte des messages et objectifs sont exclus. Tout fonctionne sans cette option. La désactiver arrête la collecte sur cet appareil. Si tu as un compte, le menu permet de te retirer sur tous tes appareils.",
                    de: "Wir untersuchen Antworten und erreichte Ziele nach Aniccas Nachrichten. Wir senden Ereignisart, Zeit, IDs, Zustimmung, Zahl der Gesprächsrunden, einen Hashwert aus deiner Auswahl und dieser Zahl, App-Version und Angaben zur Antwortauswahl. Name, Nachrichten und Zieltexte sind ausgenommen. Alle Funktionen bleiben verfügbar. Wenn du die Option ausschaltest, endet die Erfassung auf diesem Gerät. Im Menü kannst du die Teilnahme für dein Konto auf allen Geräten widerrufen.",
                    ptBR: "Estudamos respostas e metas atingidas após mensagens da Anicca. Enviamos tipo de evento, horário, ID, consentimento, número de turnos, um hash das suas escolhas e desse número, versão do app e como a resposta foi escolhida. Não incluímos seu nome nem o texto de mensagens ou metas. Tudo funciona com a opção desativada. Desativar interrompe o registro neste aparelho. Se tiver uma conta, você pode sair do estudo em todos os aparelhos pelo menu."))
                    .font(.footnote).foregroundStyle(Theme.grey)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.top, AstryxTokens.space.s1)
            } label: {
                Text(L10n.t6(
                    ja: "送る内容とやめ方", en: "What we send and how to stop",
                    es: "Qué enviamos y cómo dejarlo", fr: "Données envoyées et retrait",
                    de: "Was wir senden und wie du aufhörst", ptBR: "O que enviamos e como sair"))
                    .font(.footnote.bold())
            }
            .tint(Theme.accent)
            .accessibilityIdentifier("v13-research-details")
            if selection == nil, let owner = recorder.memberWithdrawalScope {
                let generation = account.chatGeneration
                Button(withdrawalTitle, role: .destructive) {
                    withdrawal = WithdrawalRequest(id: generation, owner: owner)
                }
                .buttonStyle(.borderless)
                .accessibilityIdentifier("v13-research-withdraw")
                .alert(item: $withdrawal) { request in
                    Alert(
                        title: Text(withdrawalTitle),
                        message: Text(L10n.t6(
                            ja: "サーバーが申請を受け取ると、このアカウントは全端末で研究参加を終了します。取り消しや再参加はできません。",
                            en: "Once the server receives your request, research participation ends on all devices for this account. You cannot undo this or rejoin.",
                            es: "Cuando el servidor reciba tu solicitud, dejarás el estudio en todos los dispositivos de esta cuenta. No podrás deshacerlo ni volver a participar.",
                            fr: "Quand le serveur recevra ta demande, la participation cessera sur tous les appareils de ce compte. Tu ne pourras ni annuler ni te réinscrire.",
                            de: "Sobald der Server die Anfrage erhält, endet die Teilnahme für dieses Konto auf allen Geräten. Der Widerruf ist endgültig. Eine erneute Teilnahme ist nicht möglich.",
                            ptBR: "Ao receber a solicitação, o servidor encerrará a participação desta conta em todos os aparelhos. Não será possível desfazer nem voltar a participar.")),
                        primaryButton: .destructive(Text(withdrawalTitle)) {
                            guard request.id == account.chatGeneration else { return }
                            recorder.withdrawResearch(for: request.owner)
                        },
                        secondaryButton: .cancel(Text(L10n.t6(
                            ja: "キャンセル", en: "Cancel", es: "Cancelar", fr: "Annuler",
                            de: "Abbrechen", ptBR: "Cancelar"))))
                }
            }
        }
        .onChange(of: account.chatGeneration) { _ in withdrawal = nil }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}
