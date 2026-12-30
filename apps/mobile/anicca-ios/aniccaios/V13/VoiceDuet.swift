import SwiftUI
import UIKit
import AVFoundation
import AuthenticationServices
import CryptoKit

struct MemberRecoveryButton: View {
    @ObservedObject private var app = AppState.shared
    @State private var attempt: (AppState.MemberRecovery, String)?
    @State private var verifying = false

    var body: some View {
        if let recovery = app.memberRecovery {
            Text(L10n.t6(ko: "같은 Apple 계정으로 다시 로그인한 후 다시 시도해 주세요.", ja: "同じApple Accountでサインインし直してから、もう一度お試しください。",
                         en: "Sign in again with the same Apple Account, then retry.",
                         es: "Vuelve a iniciar sesión con la misma cuenta de Apple e inténtalo de nuevo.",
                         fr: "Reconnectez-vous avec le même compte Apple, puis réessayez.",
                         de: "Melde dich mit demselben Apple Account an und versuche es erneut.",
                         ptBR: "Entre novamente com a mesma Conta Apple e tente de novo."))
                .font(.footnote)
            SignInWithAppleButton(.signIn) { request in
                attempt = (recovery, AuthCoordinator.shared.configureRecovery(request))
            } onCompletion: { result in
                guard let (session, nonce) = attempt else { return }
                attempt = nil
                verifying = true
                Task { @MainActor in
                    defer { verifying = false }
                    await AuthCoordinator.shared.recover(session, nonce: nonce, result: result)
                }
            }
            .frame(height: 50)
            .disabled(verifying)
            .accessibilityIdentifier("v13-member-recovery")
        }
    }
}

private struct VoiceWithdrawalHold: DynamicProperty {
    // A durable per-account deny can outlive an interrupted withdrawal. Never
    // read or migrate the old device-wide affirmative setting.
    @AppStorage("anicca.voice.withdrawal-hold.live-audio-v1") private var withdrawalHolds = Data()

    private func ownerKey(_ owner: ChatClient.Owner) -> String {
        guard case let .member(id) = owner else { return "" }
        return SHA256.hash(data: Data(id.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    func held(_ owner: ChatClient.Owner) -> Bool {
        guard !withdrawalHolds.isEmpty else { return false }
        guard let holds = try? JSONDecoder().decode(Set<String>.self, from: withdrawalHolds) else { return true }
        return holds.contains(ownerKey(owner))
    }

    func setHeld(_ held: Bool, _ owner: ChatClient.Owner) {
        var holds = (try? JSONDecoder().decode(Set<String>.self, from: withdrawalHolds)) ?? []
        if held { holds.insert(ownerKey(owner)) } else { holds.remove(ownerKey(owner)) }
        if let data = try? JSONEncoder().encode(holds) { withdrawalHolds = data }
    }
}

private var revokeLabel: String {
    L10n.t6(ko: "음성 전송 동의 철회", ja: "音声送信への同意を取り消す", en: "Withdraw live-audio consent", es: "Retirar el permiso de audio",
            fr: "Retirer l’accord audio", de: "Audio-Einwilligung widerrufen", ptBR: "Retirar consentimento de áudio")
}

#if DEBUG || ANICCA_INTERNAL_VOICE
/// The Chat phone presents one conversation. There is no language or model picker.
struct VoiceDuet: View {
    @Environment(\.scenePhase) private var scenePhase
    @ObservedObject private var app = AppState.shared
    @State private var needsMemberRead = false
    @StateObject private var live = LiveVoiceSession()
    @AppStorage(ConsentStore.key) private var aiConsent = false
    private var hold = VoiceWithdrawalHold()
    @State private var memberGrant: LiveVoiceMemberGrant?
    // Non-nil only while paused. The last GET still determines withdrawal eligibility.
    @State private var pausedGrant: Bool?
    @State private var checking = true
    @State private var failure: LiveVoiceConsentClient.ConsentError?
    @State private var presented = false
    @State private var consentJob: Task<Void, Never>?
    @State private var withdrawing = false
    @State private var consentJobID = UUID()
    @State private var microphoneDenied = AVAudioSession.sharedInstance().recordPermission == .denied
    @State private var attempted = false
    @State private var callIntent = UUID()
    private let autoStart: Bool

    init(autoStart: Bool = false) { self.autoStart = autoStart }

    private enum ConsentAction { case read, recheck, grant, revoke }

    private var currentMember: ChatClient.Owner? {
        guard let owner = ChatClient.currentOwner(), case .member = owner else { return nil }
        return owner
    }

    private var canRequest: Bool {
        aiConsent && ConsentStore.agreed && scenePhase == .active && currentMember != nil
    }
    private var hasGrant: Bool {
        guard let owner = currentMember, let memberGrant, memberGrant.isForCurrentMember else { return false }
        return !held(owner)
    }
    private var canStart: Bool { presented && canRequest && hasGrant }

    private var isRunning: Bool {
        live.phase == .permission || live.phase == .connecting || live.phase == .connected
    }

    var body: some View {
        ScrollView {
            VStack(spacing: 20) {
                MascotView(expression: live.phase == .connecting ? "thinking" : "happy", height: 112)
                // The Apple sheet can move the scene to inactive and reset live.phase to idle.
                if currentMember != nil, failure == .credential || (attempted && hasGrant && !isRunning) {
                    MemberRecoveryButton()
                }
                if currentMember == nil {
                    Text(L10n.t6(ko: "통화에는 로그인이 필요합니다. 채팅은 그대로 쓸 수 있어요.", ja: "通話にはサインインが必要です。チャットはそのまま使えます。",
                                 en: "Sign in to call. You can still chat without signing in.",
                                 es: "Inicia sesión para llamar. Puedes seguir usando el chat sin iniciar sesión.",
                                 fr: "Connectez-vous pour appeler. Le chat reste disponible sans connexion.",
                                 de: "Melde dich zum Telefonieren an. Chatten geht auch ohne Anmeldung.",
                                 ptBR: "Entre para ligar. Você pode continuar conversando sem entrar."))
                    SignInWithAppleButton(.signIn) { request in
                        AuthCoordinator.shared.configure(request)
                    } onCompletion: { result in
                        AuthCoordinator.shared.completeSignIn(result: result)
                    }
                    .frame(height: 50)
                    .disabled(app.authStatus == .signingIn)
                    .overlay { if app.authStatus == .signingIn { ProgressView() } }
                    .accessibilityIdentifier("v13-duet-sign-in")
                } else if checking {
                    Text(checkingLabel).font(.body).foregroundStyle(Theme.ink)
                } else if let pausedGrant, let owner = currentMember {
                    Text(callsUnavailable).font(.body).foregroundStyle(Theme.ink)
                    if failure != nil && failure != .service { Text(consentUnavailable) }
                    Button(availabilityLabel) { runConsent(.recheck) }
                        .buttonStyle(.borderedProminent)
                        .disabled(!canRequest)
                        .accessibilityIdentifier("v13-duet-live-recheck")
                    if pausedGrant || held(owner) {
                        Button(revokeLabel) { runConsent(.revoke) }
                            .buttonStyle(.borderless)
                    }
                } else if failure != nil, let owner = currentMember, !held(owner) {
                    Text(consentUnavailable).font(.body).foregroundStyle(Theme.ink)
                    Button(recheckLabel) { runConsent(.read) }
                        .buttonStyle(.borderedProminent)
                        .disabled(!canRequest)
                        .accessibilityIdentifier("v13-duet-live-recheck")
                } else if !hasGrant {
                    Text(disclosure).font(.body).foregroundStyle(Theme.ink).multilineTextAlignment(.leading)
                    if failure != nil {
                        Text(consentUnavailable).font(.body).foregroundStyle(Theme.ink)
                    }
                    Button(consentLabel) { runConsent(.grant) }
                        .buttonStyle(.borderedProminent)
                        .disabled(!canRequest)
                        .accessibilityIdentifier("v13-duet-live-start")
                    if let owner = currentMember, held(owner) {
                        Button(revokeLabel) { runConsent(.revoke) }
                            .buttonStyle(.borderless)
                    }
                } else if isRunning {
                    Text(status).font(.headline).foregroundStyle(Theme.ink)
                    if live.phase == .connected, let start = live.microphoneStart {
                        TimelineView(.periodic(from: .now, by: 1)) { _ in
                            Text(verbatim: LiveVoiceSession.elapsedLabel(start: start, now: .now))
                                .monospacedDigit()
                                .accessibilityIdentifier("v13-duet-elapsed")
                        }
                    }
                    Button(hangUpLabel) { live.stop() }
                        .buttonStyle(.borderedProminent)
                        .accessibilityIdentifier("v13-duet-live-stop")
                    Button(revokeLabel) { runConsent(.revoke) }
                        .buttonStyle(.borderless)
                } else {
                    if microphoneDenied {
                        Text(microphoneHelp).font(.body).foregroundStyle(Theme.ink)
                        Button(settingsLabel) {
                            attempted = true
                            if let url = URL(string: UIApplication.openSettingsURLString) {
                                UIApplication.shared.open(url)
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .accessibilityIdentifier("v13-duet-microphone-settings")
                    } else {
                        if live.phase != .idle { Text(status).font(.body).foregroundStyle(Theme.ink) }
                        Button(retryLabel) { runConsent(.read) }
                            .buttonStyle(.borderedProminent)
                            .disabled(!canRequest)
                            .accessibilityIdentifier("v13-duet-live-start")
                    }
                    Button(revokeLabel) { runConsent(.revoke) }
                        .buttonStyle(.borderless)
                }
            }
            .padding(24)
            .frame(maxWidth: 500)
            .frame(maxWidth: .infinity)
        }
        .background(Theme.bg.ignoresSafeArea())
        .navigationTitle(L10n.t6(ko: "아니짜와 통화", ja: "アニッチャと通話", en: "Call Anicca", es: "Llama a Anicca",
                                fr: "Appeler Anicca", de: "Anicca anrufen", ptBR: "Ligar para a Anicca"))
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            presented = true
            runConsent(.read, initial: true)
        }
        .onDisappear {
            presented = false
            consentJobID = UUID()
            // A user-initiated withdrawal must survive sheet dismissal.
            if !withdrawing { consentJob?.cancel() }
            memberGrant = nil
            live.stop()
        }
        .onChange(of: aiConsent) { granted in
            if !granted {
                if let owner = currentMember { setHeld(true, owner) }
                consentJobID = UUID()
                consentJob?.cancel()
                checking = false
                memberGrant = nil
                live.stop()
            }
        }
        .onChange(of: app.authStatus) { _ in
            consentJobID = UUID()
            consentJob?.cancel()
            live.stop()
            memberGrant = nil
            attempted = true
            pausedGrant = nil
            needsMemberRead = currentMember != nil
            checking = needsMemberRead
            refreshAfterLogin()
        }
        .onChange(of: live.phase) { phase in
            if phase == .microphoneDenied { microphoneDenied = true }
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active {
                microphoneDenied = AVAudioSession.sharedInstance().recordPermission == .denied
                refreshAfterLogin()
                beginAutomaticallyIfReady()
            }
            // Preserve the initial microphone prompt, but never resume a pending dial after other interruptions.
            else if phase == .background || live.phase != .permission || AVAudioSession.sharedInstance().recordPermission != .undetermined {
                // Invalidate pending dials, but let an in-flight withdrawal finish.
                attempted = true
                callIntent = UUID()
                live.stop()
            }
        }
    }

    private func held(_ owner: ChatClient.Owner) -> Bool { hold.held(owner) }
    private func setHeld(_ value: Bool, _ owner: ChatClient.Owner) { hold.setHeld(value, owner) }

    private func refreshAfterLogin() {
        guard presented, needsMemberRead, scenePhase == .active else { return }
        needsMemberRead = false
        runConsent(.read, initial: true)
    }

    private func runConsent(_ action: ConsentAction, initial: Bool = false) {
        guard initial || !checking else { return }
        consentJobID = UUID()
        let jobID = consentJobID
        let intent = callIntent
        consentJob?.cancel()
        if action == .revoke {
            if let owner = currentMember { setHeld(true, owner) }
            live.stop()
        }
        memberGrant = nil
        failure = nil
        guard presented, let owner = currentMember, let url = ManagerConfig.baseURL, url.scheme == "https",
              action == .revoke || canRequest else {
            checking = false
            failure = .unavailable
            return
        }
        checking = true
        withdrawing = action == .revoke
        consentJob = Task { @MainActor in
            defer { if consentJobID == jobID { checking = false } }
            let access = LiveVoiceConsentClient(client: ChatClient(baseURL: url), owner: owner)
            do {
                let decision: LiveVoiceConsentDecision
                switch action {
                case .read: decision = try await access.read()
                case .recheck: decision = try await access.read()
                case .grant: decision = try await access.setByUser(true)
                case .revoke: decision = try await access.setByUser(false)
                }
                guard !Task.isCancelled, consentJobID == jobID, presented, currentMember == owner else { return }
                if action == .revoke { setHeld(false, owner) }
                if decision.callAvailable == false {
                    pausedGrant = decision.granted
                    attempted = true
                    return
                }
                pausedGrant = nil
                if action == .revoke { return }
                if action == .grant { setHeld(false, owner) }
                guard decision.granted, !held(owner) else { return }
                memberGrant = LiveVoiceMemberGrant(owner: owner, decision: decision)
                guard action != .recheck, intent == callIntent else { return }
                if initial { beginAutomaticallyIfReady() } else { beginCall() }
            } catch {
                guard !Task.isCancelled, consentJobID == jobID, currentMember == owner else { return }
                failure = (error as? LiveVoiceConsentClient.ConsentError) ?? .unavailable
            }
        }
    }

    private func beginAutomaticallyIfReady() {
        guard autoStart, !attempted, canStart else { return }
        beginCall()
    }

    private func beginCall() {
        guard canStart, let memberGrant else { return }
        attempted = true
        guard !microphoneDenied else { return }
        live.start(locale: L10n.lang, grant: memberGrant) { hasGrant && ConsentStore.agreed }
    }

    private var checkingLabel: String {
        L10n.t6(ko: "통화 권한 확인 중", ja: "通話の許可を確認中", en: "Checking call permission",
                es: "Comprobando el permiso de llamada", fr: "Vérification de l’accord pour l’appel",
                de: "Anrufberechtigung wird geprüft", ptBR: "Verificando a permissão de chamada")
    }

    private var callsUnavailable: String {
        L10n.t6(ko: "지금은 통화할 수 없습니다. 채팅은 쓸 수 있어요.", ja: "今は通話できません。チャットは使えます。", en: "Calls are unavailable right now. You can still chat.",
                es: "Las llamadas no están disponibles por ahora. Puedes seguir chateando.",
                fr: "Les appels sont indisponibles pour le moment. Tu peux continuer par écrit.",
                de: "Anrufe sind gerade nicht möglich. Du kannst weiter chatten.",
                ptBR: "Chamadas indisponíveis no momento. Você ainda pode usar o chat.")
    }

    private var consentUnavailable: String {
        switch failure {
        case .service: return callsUnavailable
        case .connection:
            return L10n.t6(ko: "연결하지 못했습니다. 통신 상태를 확인하고 다시 시도해 주세요.", ja: "接続できませんでした。通信環境を確認して、もう一度お試しください。",
                           en: "Couldn’t connect. Check your connection and try again.",
                           es: "No se pudo conectar. Comprueba tu conexión y vuelve a intentarlo.",
                           fr: "Connexion impossible. Vérifie ta connexion et réessaie.",
                           de: "Verbindung fehlgeschlagen. Prüfe deine Verbindung und versuche es erneut.",
                           ptBR: "Não foi possível conectar. Verifique a conexão e tente novamente.")
        default:
            return L10n.t6(ko: "통화 권한을 확인하지 못했습니다.", ja: "通話の許可を確認できませんでした。",
                           en: "We couldn’t verify call permission.",
                           es: "No se pudo verificar el permiso de llamada.",
                           fr: "Impossible de vérifier ton accord pour l’appel.",
                           de: "Die Anrufberechtigung konnte nicht geprüft werden.",
                           ptBR: "Não foi possível verificar a permissão de chamada.")
        }
    }

    private var disclosure: String {
        L10n.t6(ko: "통화 중 음성은 대화에 응답하기 위해 OpenAI로 실시간 전송됩니다. 카메라는 사용하지 않습니다. 주변 사람의 목소리가 들어갈 수 있으니 미리 동의를 받아 주세요. 동의는 언제든 취소할 수 있습니다.",
            ja: "通話中の音声は、会話に応答するためOpenAIにリアルタイムで送信されます。カメラは使いません。周りの人の声が入ることがあるので、事前に同意を得てください。同意はいつでも取り消せます。",
            en: "Your microphone audio is sent live to OpenAI for this conversation. The camera stays off. The microphone may pick up people nearby; get their permission first. You can withdraw consent at any time.",
            es: "El micrófono envía tu audio en directo a OpenAI para esta conversación. La cámara no se usa. Pide permiso a quienes puedan oírse cerca. Puedes retirar tu consentimiento en cualquier momento.",
            fr: "Le micro transmet ta voix en direct à OpenAI pour cette conversation. La caméra reste éteinte. Demande d’abord l’accord des personnes dont la voix pourrait être captée. Tu peux retirer ton accord à tout moment.",
            de: "Dein Mikrofonton wird für dieses Gespräch live an OpenAI gesendet. Die Kamera bleibt aus. Hole vorher die Zustimmung aller Personen ein, die zu hören sein könnten. Du kannst deine Einwilligung jederzeit widerrufen.",
            ptBR: "O áudio do microfone é enviado ao vivo à OpenAI para esta conversa. A câmera fica desligada. Peça primeiro a permissão de quem estiver por perto e puder ser ouvido. Você pode retirar seu consentimento a qualquer momento.")
    }

    private var consentLabel: String {
        L10n.t6(ko: "동의하고 통화", ja: "同意して通話", en: "Allow and call", es: "Aceptar y llamar",
                fr: "Accepter et appeler", de: "Zustimmen und anrufen", ptBR: "Aceitar e ligar")
    }

    private var hangUpLabel: String {
        L10n.t6(ko: "통화 종료", ja: "通話を終了", en: "End call", es: "Colgar",
                fr: "Raccrocher", de: "Anruf beenden", ptBR: "Encerrar chamada")
    }

    private var availabilityLabel: String {
        L10n.t6(ko: "통화 가능 여부 다시 확인", ja: "通話できるか再確認", en: "Check call availability",
                es: "Comprobar disponibilidad de llamadas", fr: "Vérifier la disponibilité des appels",
                de: "Anrufverfügbarkeit prüfen", ptBR: "Verificar disponibilidade de chamadas")
    }

    private var recheckLabel: String {
        L10n.t6(ko: "권한을 다시 확인하고 통화", ja: "許可を再確認して通話", en: "Check permission and call",
                es: "Verificar el permiso y llamar", fr: "Vérifier l’accord et appeler",
                de: "Berechtigung prüfen und anrufen", ptBR: "Verificar permissão e ligar")
    }

    private var retryLabel: String {
        L10n.t6(ko: "통화하기", ja: "通話する", en: "Call", es: "Llamar",
                fr: "Appeler", de: "Anrufen", ptBR: "Ligar")
    }

    private var status: String {
        switch live.phase {
        case .idle: return ""
        case .permission:
            return L10n.t6(ko: "마이크 권한 확인 중", ja: "マイクの許可を確認中", en: "Checking microphone access", es: "Comprobando el micrófono",
                           fr: "Vérification du micro", de: "Mikrofonzugriff wird geprüft", ptBR: "Verificando o microfone")
        case .connecting:
            return L10n.t6(ko: "연결 중", ja: "接続中", en: "Connecting", es: "Conectando",
                           fr: "Connexion", de: "Verbindung wird aufgebaut", ptBR: "Conectando")
        case .connected:
            return L10n.t6(ko: "연결되었습니다. 말씀하세요.", ja: "つながりました。話してください", en: "Connected. Go ahead.",
                           es: "Conectado. Adelante.", fr: "Connecté. À toi.",
                           de: "Verbunden. Du kannst sprechen.", ptBR: "Conectado. Pode falar.")
        case .expired:
            return L10n.t6(ko: "통화 시간 한도에 도달했습니다. 다시 걸거나 채팅을 이어 갈 수 있어요.", ja: "通話時間の上限に達しました。もう一度かけるか、チャットを続けられます。",
                           en: "This call reached its time limit. You can call again or keep chatting.",
                           es: "La llamada alcanzó su límite de tiempo. Puedes volver a llamar o seguir chateando.",
                           fr: "La durée maximale de cet appel est atteinte. Tu peux rappeler ou continuer par écrit.",
                           de: "Die maximale Anrufdauer ist erreicht. Du kannst erneut anrufen oder weiter chatten.",
                           ptBR: "A chamada atingiu o limite de tempo. Você pode ligar de novo ou continuar no chat.")
        case .stopPending:
            return L10n.t6(ko: "이전 통화를 종료하는 중입니다. 잠시 후 \"통화하기\"를 눌러 주세요.", ja: "前の通話を終了しています。少し待ってから「通話する」を押してください。",
                           en: "The previous call is still ending. Wait a moment, then tap Call.",
                           es: "La llamada anterior aún está terminando. Espera un momento y pulsa Llamar.",
                           fr: "L’appel précédent se termine. Attends un instant, puis touche Appeler.",
                           de: "Der vorige Anruf wird beendet. Warte kurz und tippe dann auf „Anrufen“.",
                           ptBR: "A chamada anterior está terminando. Aguarde um pouco e toque em Ligar.")
        case .unavailable: return callsUnavailable
        case .microphoneDenied: return microphoneHelp
        }
    }

    private var settingsLabel: String {
        L10n.t6(ko: "설정 열기", ja: "設定を開く", en: "Open Settings", es: "Abrir Ajustes",
                fr: "Ouvrir Réglages", de: "Einstellungen öffnen", ptBR: "Abrir Ajustes")
    }

    private var microphoneHelp: String {
        L10n.t6(ko: "통화에는 마이크 권한이 필요합니다. 기기 설정에서 바꿀 수 있어요.", ja: "通話にはマイクの許可が必要です。端末の設定で変更できます。",
                           en: "Calls need microphone access. You can change it in Settings.",
                           es: "Las llamadas requieren el micrófono. Puedes cambiarlo en Ajustes.",
                           fr: "Les appels nécessitent le micro. Tu peux l’autoriser dans Réglages.",
                           de: "Anrufe benötigen Mikrofonzugriff. Du kannst ihn in den Einstellungen erlauben.",
                           ptBR: "Chamadas precisam do microfone. Você pode permitir nos Ajustes.")
    }
}
#endif

#if !DEBUG
/// Keep withdrawal available in the member menu even when calling is unavailable.
struct VoiceConsentWithdrawal: View {
    private let owner: ChatClient.Owner
    private var hold = VoiceWithdrawalHold()
    @State private var checking = false
    @State private var granted: Bool?
    @State private var failed = false

    init(owner: ChatClient.Owner) { self.owner = owner }

    var body: some View {
        if checking {
            ProgressView()
        } else if granted == false {
            Text(L10n.t6(ko: "음성 전송에 동의하지 않은 상태예요.", ja: "音声送信への同意はありません", en: "No active audio consent",
                es: "No hay consentimiento de audio activo", fr: "Aucun accord audio actif",
                de: "Keine aktive Audio-Einwilligung", ptBR: "Sem consentimento de áudio ativo"))
        } else if granted == true {
            Button(revokeLabel, role: .destructive) { update(withdraw: true) }
                .accessibilityIdentifier("v13-audio-withdraw")
        } else {
            Button(L10n.t6(ko: "음성 전송 동의 여부 확인", ja: "音声送信への同意を確認", en: "Check audio consent",
                es: "Consultar el consentimiento de audio", fr: "Vérifier l’accord audio",
                de: "Audio-Einwilligung prüfen", ptBR: "Verificar consentimento de áudio")) {
                update(withdraw: false)
            }
            .accessibilityIdentifier("v13-audio-consent-check")
            if failed {
                Text(L10n.t6(ko: "동의 여부를 확인할 수 없었어요.", ja: "同意の状態を確認できませんでした。", en: "Couldn’t verify audio consent.",
                    es: "No se pudo verificar el consentimiento.", fr: "Impossible de vérifier l’accord.",
                    de: "Einwilligung konnte nicht geprüft werden.", ptBR: "Não foi possível verificar o consentimento."))
                MemberRecoveryButton()
            }
        }
    }

    private func update(withdraw: Bool) {
        guard !checking, ChatClient.currentOwner() == owner, !withdraw || granted == true else { return }
        if withdraw { hold.setHeld(true, owner) }
        guard let url = ManagerConfig.baseURL, url.scheme == "https" else {
            granted = nil
            failed = true
            return
        }
        checking = true
        failed = false
        Task { @MainActor in
            defer { checking = false }
            let access = LiveVoiceConsentClient(client: ChatClient(baseURL: url), owner: owner)
            do {
                let decision = withdraw ? try await access.setByUser(false) : try await access.read()
                guard ChatClient.currentOwner() == owner else { return }
                granted = decision.granted
                if withdraw && !decision.granted { hold.setHeld(false, owner) }
            } catch {
                granted = nil
                failed = true
            }
        }
    }
}
#endif
