import SwiftUI
import UIKit

/// The Chat phone presents one conversation. There is no language or model picker.
struct VoiceDuet: View {
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var live = LiveVoiceSession()
    @AppStorage(ConsentStore.key) private var aiConsent = false
    // New purpose and processor. Do not reuse an old consent to on-device dictation.
    @AppStorage("anicca.voice.provider-consent.live-audio-v1") private var liveAudioConsent = false
    @State private var attempted = false
    private let autoStart: Bool

    init(autoStart: Bool = false) { self.autoStart = autoStart }

    private var canStart: Bool { aiConsent && ConsentStore.agreed && scenePhase == .active }
    private var isRunning: Bool {
        live.phase == .permission || live.phase == .connecting || live.phase == .connected
    }

    var body: some View {
        ScrollView {
            VStack(spacing: 20) {
                MascotView(expression: live.phase == .connecting ? "thinking" : "happy", height: 112)
                if !liveAudioConsent {
                    Text(disclosure).font(.body).foregroundStyle(Theme.ink).multilineTextAlignment(.leading)
                    Button(consentLabel) {
                        guard canStart else { return }
                        liveAudioConsent = true
                        beginCall()
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(!canStart)
                    .accessibilityIdentifier("v13-duet-live-start")
                } else if isRunning {
                    Text(status).font(.headline).foregroundStyle(Theme.ink)
                    Button(hangUpLabel) { live.stop() }
                        .buttonStyle(.borderedProminent)
                        .accessibilityIdentifier("v13-duet-live-stop")
                } else {
                    if live.phase != .idle { Text(status).font(.body).foregroundStyle(Theme.ink) }
                    Button(retryLabel) { beginCall() }
                        .buttonStyle(.borderedProminent)
                        .disabled(!canStart)
                        .accessibilityIdentifier("v13-duet-live-start")
                    Button(revokeLabel) { liveAudioConsent = false; live.stop() }
                        .buttonStyle(.borderless)
                }
            }
            .padding(24)
            .frame(maxWidth: 500)
            .frame(maxWidth: .infinity)
        }
        .background(Theme.bg.ignoresSafeArea())
        .navigationTitle(L10n.t6(ja: "アニッチャと通話", en: "Call Anicca", es: "Llama a Anicca",
                                fr: "Appeler Anicca", de: "Anicca anrufen", ptBR: "Ligar para a Anicca"))
        .navigationBarTitleDisplayMode(.inline)
        .onAppear { beginAutomaticallyIfReady() }
        .onDisappear { live.stop() }
        .onChange(of: aiConsent) { granted in
            if !granted { liveAudioConsent = false; live.stop() }
        }
        .onChange(of: liveAudioConsent) { granted in if !granted { live.stop() } }
        .onChange(of: scenePhase) { phase in
            if phase == .active { beginAutomaticallyIfReady() }
            // A first-use OS prompt temporarily makes the app inactive.
            else if phase == .background || live.phase != .permission { live.stop() }
        }
    }

    private func beginAutomaticallyIfReady() {
        guard autoStart, !attempted, liveAudioConsent, canStart else { return }
        beginCall()
    }

    private func beginCall() {
        guard liveAudioConsent, canStart else { return }
        attempted = true
        live.start(locale: L10n.lang) { liveAudioConsent && ConsentStore.agreed }
    }

    private var disclosure: String {
        L10n.t6(
            ja: "通話中の音声は、会話に応答するためOpenAIにリアルタイムで送信されます。カメラは使いません。周りの人の声が入ることがあるので、事前に同意を得てください。同意はいつでも取り消せます。",
            en: "Your microphone audio is sent live to OpenAI for this conversation. The camera stays off. The microphone may pick up people nearby; get their permission first. You can withdraw consent at any time.",
            es: "El micrófono envía tu audio en directo a OpenAI para esta conversación. La cámara no se usa. Pide permiso a quienes puedan oírse cerca. Puedes retirar tu consentimiento en cualquier momento.",
            fr: "Le micro transmet ta voix en direct à OpenAI pour cette conversation. La caméra reste éteinte. Demande d’abord l’accord des personnes dont la voix pourrait être captée. Tu peux retirer ton accord à tout moment.",
            de: "Dein Mikrofonton wird für dieses Gespräch live an OpenAI gesendet. Die Kamera bleibt aus. Hole vorher die Zustimmung aller Personen ein, die zu hören sein könnten. Du kannst deine Einwilligung jederzeit widerrufen.",
            ptBR: "O áudio do microfone é enviado ao vivo à OpenAI para esta conversa. A câmera fica desligada. Peça primeiro a permissão de quem estiver por perto e puder ser ouvido. Você pode retirar seu consentimento a qualquer momento.")
    }

    private var consentLabel: String {
        L10n.t6(ja: "同意して通話", en: "Allow and call", es: "Aceptar y llamar",
                fr: "Accepter et appeler", de: "Zustimmen und anrufen", ptBR: "Aceitar e ligar")
    }

    private var hangUpLabel: String {
        L10n.t6(ja: "通話を終了", en: "End call", es: "Colgar",
                fr: "Raccrocher", de: "Anruf beenden", ptBR: "Encerrar chamada")
    }

    private var retryLabel: String {
        L10n.t6(ja: "通話する", en: "Call", es: "Llamar",
                fr: "Appeler", de: "Anrufen", ptBR: "Ligar")
    }

    private var revokeLabel: String {
        L10n.t6(ja: "音声送信への同意を取り消す", en: "Withdraw live-audio consent", es: "Retirar el permiso de audio",
                fr: "Retirer l’accord audio", de: "Audio-Einwilligung widerrufen", ptBR: "Retirar consentimento de áudio")
    }

    private var status: String {
        switch live.phase {
        case .idle: return ""
        case .permission:
            return L10n.t6(ja: "マイクの許可を確認中", en: "Checking microphone access", es: "Comprobando el micrófono",
                           fr: "Vérification du micro", de: "Mikrofonzugriff wird geprüft", ptBR: "Verificando o microfone")
        case .connecting:
            return L10n.t6(ja: "接続中", en: "Connecting", es: "Conectando",
                           fr: "Connexion", de: "Verbindung wird aufgebaut", ptBR: "Conectando")
        case .connected:
            return L10n.t6(ja: "つながりました。話してください", en: "Connected. Go ahead.",
                           es: "Conectado. Adelante.", fr: "Connecté. À toi.",
                           de: "Verbunden. Du kannst sprechen.", ptBR: "Conectado. Pode falar.")
        case .unavailable:
            return L10n.t6(ja: "今は通話できません。チャットは使えます。", en: "Calls are unavailable right now. You can still chat.",
                           es: "Las llamadas no están disponibles por ahora. Puedes seguir chateando.",
                           fr: "Les appels sont indisponibles pour le moment. Tu peux continuer par écrit.",
                           de: "Anrufe sind gerade nicht möglich. Du kannst weiter chatten.",
                           ptBR: "Chamadas indisponíveis no momento. Você ainda pode usar o chat.")
        case .microphoneDenied:
            return L10n.t6(ja: "通話にはマイクの許可が必要です。端末の設定で変更できます。",
                           en: "Calls need microphone access. You can change it in Settings.",
                           es: "Las llamadas requieren el micrófono. Puedes cambiarlo en Ajustes.",
                           fr: "Les appels nécessitent le micro. Tu peux l’autoriser dans Réglages.",
                           de: "Anrufe benötigen Mikrofonzugriff. Du kannst ihn in den Einstellungen erlauben.",
                           ptBR: "Chamadas precisam do microfone. Você pode permitir nos Ajustes.")
        }
    }
}
