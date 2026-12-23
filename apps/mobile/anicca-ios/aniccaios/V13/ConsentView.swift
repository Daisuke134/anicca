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
                    ja: "エーアイと話す前に", en: "Before you chat",
                    es: "Antes de chatear", fr: "Avant de discuter",
                    de: "Vor dem Chat", ptBR: "Antes de conversar"))
                    .font(.title2.bold()).foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                Text(L10n.t6(
                    ja: "アニッチャの返事はAIが作ります。同意すると、返事を作るために次の情報を私たちの中継サーバー経由でAIモデルの提供元に送ります。",
                    en: "An AI model writes Anicca’s replies. If you agree, the app sends the following information through our relay server to the AI provider to generate replies.",
                    es: "Un modelo de IA escribe las respuestas de Anicca. Si aceptas, la app envía estos datos al proveedor de IA a través de nuestro servidor intermediario para generar las respuestas.",
                    fr: "Un modèle d’IA rédige les réponses d’Anicca. Avec ton accord, l’app transmet les données suivantes au fournisseur d’IA via notre serveur relais pour générer les réponses.",
                    de: "Ein KI-Modell schreibt Aniccas Antworten. Wenn du zustimmst, sendet die App dafür folgende Daten über unseren Vermittlungsserver an den KI-Anbieter.",
                    ptBR: "Um modelo de IA escreve as respostas da Anicca. Se você aceitar, o app enviará os dados abaixo ao provedor de IA pelo nosso servidor intermediário para gerar as respostas."))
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
                        ja: "入力した目標", en: "The goal you entered",
                        es: "El objetivo que escribiste", fr: "L’objectif que tu as saisi",
                        de: "Dein eingegebenes Ziel", ptBR: "A meta que você escreveu"))
                    bullet(L10n.t6(
                        ja: "性格に関する回答（ビッグファイブ）", en: "Your personality answers (Big Five)",
                        es: "Tus respuestas sobre personalidad (Big Five)", fr: "Tes réponses sur ta personnalité (Big Five)",
                        de: "Deine Antworten zur Persönlichkeit (Big Five)", ptBR: "Suas respostas sobre personalidade (Big Five)"))
                    bullet(L10n.t6(
                        ja: "睡眠・朝の過ごし方・気分など、初期設定での回答",
                        en: "Answers about sleep, mornings and mood from setup",
                        es: "Tus respuestas iniciales sobre el sueño, las mañanas y el estado de ánimo",
                        fr: "Tes réponses initiales sur le sommeil, les matins et l’humeur",
                        de: "Deine ersten Angaben zu Schlaf, Morgenroutine und Stimmung",
                        ptBR: "Suas respostas iniciais sobre sono, rotina matinal e humor"))
                }
                .font(.subheadline)
                Text(L10n.t6(
                    ja: "同意後は、アニッチャから話しかけることがあります。そのひとことを作るためにAIに送るのは、言語、端末での時間帯（朝・昼・夕・夜）、選んだ希望の区分（未選択なら「指定なし」）だけです。",
                    en: "After you agree, Anicca may speak first. For that opening, we send the AI only your language, the time of day on your device and the preference you chose (unspecified if you skipped it).",
                    es: "Si aceptas, Anicca puede iniciar la conversación. Para ese primer mensaje solo enviamos a la IA tu idioma, el momento del día según tu dispositivo y la preferencia que elegiste (sin especificar si no elegiste ninguna).",
                    fr: "Avec ton accord, Anicca peut ouvrir la conversation. Pour ce premier message, nous envoyons à l’IA uniquement ta langue, le moment de la journée selon ton appareil et ton choix de préférence (« non précisé » si tu n’as rien choisi).",
                    de: "Nach deiner Zustimmung kann Anicca das Gespräch beginnen. Für diese erste Nachricht senden wir der KI nur deine Sprache, die Tageszeit auf deinem Gerät und deinen gewählten Wunsch (ohne Auswahl „nicht angegeben“).",
                    ptBR: "Se você aceitar, a Anicca pode iniciar a conversa. Para essa primeira mensagem, enviamos à IA apenas seu idioma, o período do dia no aparelho e o tipo de preferência que você escolheu (não informado se não escolheu)."))
                    .font(.subheadline).foregroundStyle(Theme.ink)
                Text(L10n.t6(
                    ja: "登録した名前・年齢・性別は送りません。同意するまでAIには送信しません。",
                    en: "Your profile name, age and gender are excluded. Nothing is sent to the AI until you agree.",
                    es: "No enviamos el nombre, la edad ni el género de tu perfil. No se envía nada a la IA sin tu permiso.",
                    fr: "Ton nom, ton âge et ton genre indiqués dans ton profil sont exclus. Rien n’est envoyé à l’IA sans ton accord.",
                    de: "Name, Alter und Geschlecht aus deinem Profil bleiben außen vor. Ohne deine Zustimmung wird nichts an die KI gesendet.",
                    ptBR: "Não enviamos o nome, a idade nem o gênero do seu perfil. Nada é enviado à IA sem sua permissão."))
                    .font(.footnote).foregroundStyle(Theme.grey)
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
                ja: "声かけの後の返信や目標達成を調べます。研究用に種類・時刻・ID、同意状況、会話回数、選択回答と回数から作ったハッシュ、アプリの版や応答の選び方などを送ります。本文・目標文・名前は含めません。オフでも全機能を使えます。オフにするとこの端末での記録が止まります。会員はメニューから別途、全端末分の研究参加を取り消せます。",
                en: "We study replies and goals completed after Anicca reaches out. We send event types, times, IDs, consent status, turn counts, a hash of your choices and turn count, app version and reply selection details. We exclude your name, messages and goal text. All features work with this off. Off stops recording on this device. Members can withdraw across all devices separately in the menu.",
                es: "Estudiamos las respuestas y los objetivos cumplidos tras un mensaje de Anicca. Enviamos tipo de evento, hora, ID, consentimiento, número de turnos, un hash de tus elecciones y ese número, versión de la app y cómo se elige la respuesta. Se excluyen tu nombre y el texto de mensajes y objetivos. Todo funciona sin esta opción. Desactivarla detiene el registro en este dispositivo. Si tienes cuenta, puedes retirarte en todos tus dispositivos desde el menú.",
                fr: "Nous étudions les réponses et les objectifs atteints après un message d’Anicca. Nous envoyons le type et l’heure des événements, les identifiants, le consentement, le nombre de tours, une empreinte de tes choix et de ce nombre, la version de l’app et le mode de sélection des réponses. Ton nom et le texte des messages et objectifs sont exclus. Tout fonctionne sans cette option. La désactiver arrête la collecte sur cet appareil. Si tu as un compte, le menu permet de te retirer sur tous tes appareils.",
                de: "Wir untersuchen Antworten und erreichte Ziele nach Aniccas Nachrichten. Wir senden Ereignisart, Zeit, IDs, Zustimmung, Zahl der Gesprächsrunden, einen Hashwert aus deiner Auswahl und dieser Zahl, App-Version und Angaben zur Antwortauswahl. Name, Nachrichten und Zieltexte sind ausgenommen. Alle Funktionen bleiben verfügbar. Wenn du die Option ausschaltest, endet die Erfassung auf diesem Gerät. Im Menü kannst du die Teilnahme für dein Konto auf allen Geräten widerrufen.",
                ptBR: "Estudamos respostas e metas atingidas após mensagens da Anicca. Enviamos tipo de evento, horário, ID, consentimento, número de turnos, um hash das suas escolhas e desse número, versão do app e como a resposta foi escolhida. Não incluímos seu nome nem o texto de mensagens ou metas. Tudo funciona com a opção desativada. Desativar interrompe o registro neste aparelho. Se tiver uma conta, você pode sair do estudo em todos os aparelhos pelo menu."))
                .font(.footnote).foregroundStyle(Theme.grey)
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
