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

/// The retired study has no enrolment control. A member may have enrolled on another device.
struct LegacyResearchWithdrawal: View {
    private struct Request: Identifiable {
        let id: UUID
        let owner: String
        let member: Bool
    }

    @State private var request: Request?
    @ObservedObject private var recorder = DecisionRecorder.shared
    @ObservedObject private var account = AppState.shared

    private func title(_ member: Bool) -> String {
        member ? L10n.t6(
            ko: "계정 전체에서 연구 참여 철회", ja: "アカウント全体で研究参加を取り消す",
            en: "Withdraw this account from research", es: "Retirar esta cuenta del estudio",
            fr: "Retirer ce compte de l’étude", de: "Studienteilnahme für dieses Konto widerrufen",
            ptBR: "Retirar esta conta do estudo")
        : L10n.t6(
            ko: "이 기기에서 연구 참여 철회", ja: "この端末の研究参加を取り消す",
            en: "Withdraw this device from research", es: "Retirar este dispositivo del estudio",
            fr: "Retirer cet appareil de l’étude", de: "Studienteilnahme auf diesem Gerät widerrufen",
            ptBR: "Retirar este aparelho do estudo")
    }

    var body: some View {
        Group {
            if recorder.researchWithdrawn && !recorder.pending.isEmpty {
                Text(L10n.t6(
                    ko: "서버에서 연구 철회 요청을 확인하기를 기다리고 있습니다.",
                    ja: "研究参加の撤回はサーバーの受領待ちです。",
                    en: "Waiting for the server to confirm your research withdrawal.",
                    es: "Esperando que el servidor confirme tu retirada del estudio.",
                    fr: "En attente de confirmation de ton retrait de l’étude par le serveur.",
                    de: "Die Bestätigung deines Studienwiderrufs durch den Server steht aus.",
                    ptBR: "Aguardando a confirmação da sua saída do estudo pelo servidor."))
                    .accessibilityIdentifier("v13-research-withdrawal-pending")
            } else if let owner = recorder.memberWithdrawalScope ?? recorder.guestWithdrawalScope {
                let member = recorder.memberWithdrawalScope != nil
                let generation = account.chatGeneration
                Button(title(member), role: .destructive) {
                    request = Request(id: generation, owner: owner, member: member)
                }
                .accessibilityIdentifier("v13-research-withdrawal")
                .alert(item: $request) { item in
                    Alert(
                        title: Text(title(item.member)),
                        message: Text(L10n.t6(
                            ko: "이 작업은 취소할 수 없습니다. 서버로 보낸 기록은 서버가 요청을 받으면 철회됩니다.",
                            ja: "この操作は取り消せません。送信済みの記録がある場合、サーバーが申請を受け取ると撤回が反映されます。",
                            en: "This cannot be undone. For records already sent, withdrawal takes effect when the server receives your request.",
                            es: "No se puede deshacer. Para registros ya enviados, la retirada se hará efectiva cuando el servidor reciba tu solicitud.",
                            fr: "Ce choix est définitif. Pour les données déjà envoyées, le retrait prend effet à la réception de ta demande par le serveur.",
                            de: "Dies ist endgültig. Für bereits gesendete Daten gilt der Widerruf, sobald deine Anfrage beim Server eingeht.",
                            ptBR: "Essa ação é irreversível. Para dados já enviados, a saída entra em vigor quando o servidor recebe sua solicitação.")),
                        primaryButton: .destructive(Text(title(item.member))) {
                            guard item.id == account.chatGeneration else { return }
                            if item.member {
                                recorder.withdrawResearch(for: item.owner)
                            } else {
                                recorder.withdrawGuestResearch(for: item.owner)
                            }
                        },
                        secondaryButton: .cancel())
                }
            }
        }
        .onChange(of: account.chatGeneration) { _ in request = nil }
    }
}
