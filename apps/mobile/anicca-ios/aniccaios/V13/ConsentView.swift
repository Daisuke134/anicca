import SwiftUI
import UserNotifications

/// AIへの送信の同意(ガイドライン 5.1.2)。1.13.0 はAIへ何も送らないので、同意の画面も出さない。
/// 送る機能を戻す時は、先に同意の画面を戻す。同意が無い限り、送信のコードは動かない。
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

/// 研究データ (介入と結果の記録) への任意の同意スイッチ。既定はオフ。オフでもアプリは全部使える (ガイドライン 5.1.2(i))。
/// メニューに置き、いつでも変えられるようにする。送る内容は DecisionRecorder.swift の冒頭を参照。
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
