import SwiftUI

/// Start once for live turns. Typing and manual playback are optional.
struct VoiceDuet: View {
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var audio = DuetAudio()
    private let autoStart: Bool
    @State private var didAttemptAutoStart = false
    @AppStorage("anicca.voice.autosend-consent.v1") private var voiceAutoSendAgreed = false
    @State private var draft = ""
    @State private var privateCall = false
    @State private var manual = false
    @AppStorage(ConsentStore.key) private var consent = false
    @State private var gate = DuetPolicy()
    @State private var task: Task<Void, Never>?
    @State private var notice: String?
    @FocusState private var typing: Bool

    init(autoStart: Bool = false) { self.autoStart = autoStart }

    private var text: String { draft.trimmingCharacters(in: .whitespacesAndNewlines) }

    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                MascotView(expression: gate.pending ? "thinking" : "happy", height: 100)
                if gate.live != .off {
                    livePanel
                } else if gate.reply == nil {
                    composer
                } else {
                    response
                }
                if let message = audio.errorMessage ?? notice {
                    Text(message).font(.footnote).foregroundStyle(Theme.ink)
                }
            }
            .padding(20)
        }
        .scrollDismissesKeyboard(.interactively)
        // Keep Send above the software keyboard, even with a multiline draft.
        .safeAreaInset(edge: .bottom, spacing: 0) {
            if manual && gate.live == .off && gate.reply == nil {
                controls
                    .padding(.horizontal, 20)
                    .padding(.vertical, 8)
                    .background(Theme.bg)
            }
        }
        .background(Theme.bg.ignoresSafeArea())
        .navigationTitle(L10n.t6(ja: "声で掛け合う", en: "Talk with Anicca",
            es: "Hablar con Anicca", fr: "Parler avec Anicca",
            de: "Mit Anicca sprechen", ptBR: "Falar com a Anicca"))
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            guard autoStart, voiceAutoSendAgreed, !didAttemptAutoStart else { return }
            didAttemptAutoStart = true
            startLive()
        }
        .onDisappear { reset() }
        .onChange(of: consent) { agreed in
            if !agreed {
                voiceAutoSendAgreed = false
                reset()
            }
        }
        .onChange(of: audio.interruption) { _ in reset(keepDraft: gate.live == .off) }
        .onChange(of: scenePhase) { phase in
            if phase == .background { reset() }
            else if phase == .inactive {
                // Permission sheets briefly deactivate the scene. Never start capturing while inactive.
                if audio.busy { privateCall = false }
                else { reset(keepDraft: gate.live == .off) }
            }
        }
    }

    @ViewBuilder private var composer: some View {
        Text(L10n.t6(ja: "今日はどんなふうに話そうか？", en: "How can I be here for you?",
            es: "¿Cómo puedo acompañarte hoy?", fr: "Comment puis-je t’aider aujourd’hui ?",
            de: "Wie kann ich heute für dich da sein?", ptBR: "Como posso te apoiar hoje?"))
            .font(.headline).foregroundStyle(Theme.ink)
        if !gate.pending {
            Text(L10n.t6(
                ja: "先に話しかけてね。ひと息ついたら、声で返すよ。",
                en: "You go first. I’ll answer out loud when you pause.",
                es: "Empieza tú. Cuando hagas una pausa, te responderé en voz alta.",
                fr: "À toi de commencer. Quand tu feras une pause, je te répondrai à voix haute.",
                de: "Fang du an. Wenn du eine Pause machst, antworte ich laut.",
                ptBR: "Você começa. Quando fizer uma pausa, vou responder em voz alta."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Text(L10n.t6(
                ja: "発話を端末で文字に変換し、直近2往復と一緒にAIに自動送信します。1回30秒まで、送信ごとに利用枠を使います。周囲の声も入ります。全員の同意を得てください。",
                en: "Each turn uses quota. Up to 30 seconds of on-device dictation and two recent exchanges are sent as text automatically. Get consent from everyone nearby.",
                es: "El dispositivo transcribe hasta 30 segundos de voz por turno y envía el texto a la IA automáticamente junto con los dos últimos intercambios. Cada envío cuenta para tu límite. El micrófono puede captar otras voces. Pide permiso a todos.",
                fr: "L’appareil transcrit ta voix pendant 30 secondes maximum par tour et envoie automatiquement le texte à l’IA avec les deux derniers échanges. Chaque envoi compte dans ton quota. Le micro peut capter d’autres voix. Demande l’accord de tout le monde.",
                de: "Dein Gerät schreibt pro Beitrag bis zu 30 Sekunden mit und sendet den Text mit den letzten zwei Gesprächsrunden automatisch an die KI. Jede Nachricht zählt für dein Limit. Das Mikrofon kann andere Stimmen erfassen. Hol vorher die Zustimmung aller ein.",
                ptBR: "O aparelho transcreve até 30 segundos de fala por vez e envia o texto à IA automaticamente com as duas últimas trocas de mensagens. Cada envio conta para o limite. O microfone pode captar outras vozes. Peça a permissão de todos."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Button {
                guard canContinue else { startLive(); return }
                voiceAutoSendAgreed = true
                didAttemptAutoStart = true
                startLive()
            } label: {
                Label(voiceAutoSendAgreed
                    ? L10n.t6(ja: "アニッチャと話す", en: "Talk to Anicca",
                        es: "Habla con Anicca", fr: "Parler à Anicca",
                        de: "Mit Anicca sprechen", ptBR: "Falar com a Anicca")
                    : L10n.t6(ja: "同意して話す", en: "Allow and talk",
                        es: "Aceptar y hablar", fr: "Autoriser et parler",
                        de: "Zustimmen und sprechen", ptBR: "Permitir e falar"),
                      systemImage: "waveform")
                    .frame(maxWidth: .infinity, minHeight: 44)
            }
            .buttonStyle(.borderedProminent)
            .disabled(audio.busy || audio.listening)
            .accessibilityIdentifier("v13-duet-live-start")
            Divider()
        }
        DisclosureGroup(L10n.t6(ja: "文字で入力・手動再生", en: "Type and play manually",
            es: "Texto y reproducción manual", fr: "Saisie et lecture manuelles",
            de: "Manuell tippen und abspielen", ptBR: "Digitar e reproduzir manualmente"), isExpanded: $manual) {
            manualControls
        }
        .onChange(of: manual) { expanded in
            if !expanded { reset(keepDraft: true) }
        }
    }

    @ViewBuilder private var manualControls: some View {
        Toggle(isOn: Binding(
            get: { privateCall },
            set: { enabled in
                reset(keepDraft: true)
                privateCall = enabled
            }
        )) {
            Text(L10n.t6(ja: "手動送信後に返信を読む", en: "Speak replies after manual Send",
                es: "Leer en voz alta tras el envío manual", fr: "Lire à voix haute après l’envoi manuel",
                de: "Nach manuellem Senden vorlesen", ptBR: "Ler em voz alta após o envio manual"))
        }
        .accessibilityIdentifier("v13-duet-private-call")
        Text(privateCall
            ? L10n.t6(
                ja: "送ると、選ばれた返信が端末から流れます。周りに聞こえないか確認してください。",
                en: "After Send, the selected reply plays aloud. Check who can hear you.",
                es: "Tras el envío, se oirá la respuesta elegida. Comprueba quién puede oírla.",
                fr: "Après l’envoi, la réponse choisie sera lue à voix haute. Vérifie qui peut l’entendre.",
                de: "Nach dem Senden wird die gewählte Antwort vorgelesen. Achte darauf, wer mithören kann.",
                ptBR: "Após o envio, a resposta escolhida será lida em voz alta. Veja quem pode ouvir.")
            : L10n.t6(
                ja: "手動モード。返信を確認し、再生するか自分で選べます。",
                en: "Manual mode. Review each reply and choose whether to play it.",
                es: "Modo manual. Lee la respuesta y decide si quieres escucharla.",
                fr: "Mode manuel. Lis la réponse et choisis si tu veux l’écouter.",
                de: "Manueller Modus. Lies die Antwort und entscheide, ob du sie hören möchtest.",
                ptBR: "Modo manual. Leia a resposta e decida se quer ouvir."))
            .font(.footnote).foregroundStyle(Theme.grey)
        TextField(L10n.t6(ja: "話したいことや、お笑いのお題", en: "Your thought or comedy setup",
            es: "Una idea o el inicio de un chiste", fr: "Une idée ou le début d’une blague",
            de: "Ein Gedanke oder der Anfang eines Witzes", ptBR: "Uma ideia ou o começo de uma piada"),
                  text: $draft, axis: .vertical)
            .lineLimit(2...6).focused($typing)
            .disabled(gate.pending || audio.busy || audio.listening)
            .padding(16).background(Theme.card, in: RoundedRectangle(cornerRadius: 18))
            .accessibilityIdentifier("v13-duet-input")
            .onChange(of: draft) { _ in
                notice = nil
            }
        if gate.failed {
            Text(L10n.t6(
                ja: "返信を受け取れませんでした。同じ内容ならもう一度送れます。",
                en: "No reply received. Retry the same message without using another turn.",
                es: "Sin respuesta. Puedes reenviar el mismo mensaje sin gastar otro turno.",
                fr: "Pas de réponse. Tu peux renvoyer le même message sans utiliser un tour de plus.",
                de: "Keine Antwort. Wenn du dieselbe Nachricht erneut sendest, zählt sie nicht doppelt.",
                ptBR: "Sem resposta. Você pode reenviar a mesma mensagem sem gastar outra tentativa."))
                .font(.footnote).foregroundStyle(Theme.ink)
        }
        Text(L10n.t6(
            ja: "音声は端末内で文字にします（最長30秒）。確認して送ると、この一言・言語・返し方をAIに送ります。YouTubeには送信しません。",
            en: "Dictation stays on device for up to 30 seconds. Review before sending this line, language and style to the AI. Nothing goes to YouTube.",
            es: "El dispositivo transcribe tu voz durante un máximo de 30 segundos. Tras revisar y enviar, se comparten el texto, el idioma y el estilo con la IA. No se envía nada a YouTube.",
            fr: "Ton appareil transcrit ta voix pendant 30 secondes au maximum. Si tu envoies le message après relecture, l’IA reçoit le texte, la langue et le style. Rien n’est envoyé à YouTube.",
            de: "Dein Gerät wandelt bis zu 30 Sekunden Sprache in Text um. Prüfe ihn vor dem Senden. Die KI erhält den Text, die Sprache und den Antwortstil. An YouTube wird nichts gesendet.",
            ptBR: "O aparelho transcreve até 30 segundos de fala. Revise antes de enviar. A IA recebe o texto, o idioma e o estilo da resposta. Nada é enviado ao YouTube."))
            .font(.footnote).foregroundStyle(Theme.grey)
    }

    private var livePanel: some View {
        VStack(spacing: 16) {
            Button(role: .destructive) { reset() } label: {
                Label(L10n.t6(ja: "ライブ会話を止める", en: "Stop live conversation",
                    es: "Terminar conversación", fr: "Terminer la conversation",
                    de: "Gespräch beenden", ptBR: "Encerrar conversa"), systemImage: "stop.fill")
                    .frame(maxWidth: .infinity, minHeight: 44)
            }
            .buttonStyle(.borderedProminent)
            .accessibilityIdentifier("v13-duet-live-stop")
            switch gate.live {
            case .listening:
                Text(audio.listening ? L10n.t6(ja: "聞いています。どうぞ", en: "Listening. Your turn.",
                    es: "Te escucho. Adelante.", fr: "Je t’écoute. À toi.",
                    de: "Ich höre zu. Du bist dran.", ptBR: "Estou ouvindo. Pode falar.")
                                     : L10n.t6(ja: "マイクを準備中", en: "Getting the mic ready",
                                         es: "Preparando el micrófono", fr: "Préparation du micro",
                                         de: "Mikrofon wird vorbereitet", ptBR: "Preparando o microfone"))
                Text(draft)
                Text(L10n.t6(
                    ja: "「通話を終了して」と言うと、通話を止められます。",
                    en: "Say “end the call” to stop.",
                    es: "Di «terminar la llamada» para colgar.",
                    fr: "Dis « raccroche » pour terminer l’appel.",
                    de: "Sag „Anruf beenden“, um aufzulegen.",
                    ptBR: "Diga “encerrar a chamada” para desligar."))
                    .font(.footnote).foregroundStyle(Theme.grey)
                    .accessibilityIdentifier("v13-duet-end-command")
            case .waiting:
                ProgressView(L10n.t6(ja: "返し方を考え中", en: "Considering a reply",
                    es: "Pensando", fr: "Je réfléchis",
                    de: "Ich überlege", ptBR: "Pensando"))
            case .speaking:
                if case .line(_, let line) = gate.reply { Text(line).font(.title3) }
                Button { takeLiveTurn() } label: {
                    Label(L10n.t6(ja: "今すぐ話す", en: "Speak now",
                        es: "Hablar ahora", fr: "Parler maintenant",
                        de: "Jetzt sprechen", ptBR: "Falar agora"), systemImage: "mic.fill")
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .buttonStyle(.bordered)
                .accessibilityIdentifier("v13-duet-live-take-turn")
            case .off:
                EmptyView()
            }
        }
        .foregroundStyle(Theme.ink)
    }

    @ViewBuilder private var controls: some View {
        if gate.pending {
            HStack {
                ProgressView()
                Text(L10n.t6(ja: "返し方を考え中", en: "Considering a reply",
                    es: "Pensando", fr: "Je réfléchis",
                    de: "Ich überlege", ptBR: "Pensando"))
                Spacer()
                Button(L10n.t6(ja: "中止", en: "Cancel",
                    es: "Cancelar", fr: "Annuler",
                    de: "Abbrechen", ptBR: "Cancelar")) { reset() }
            }
        } else {
            HStack(spacing: 12) {
                Button {
                    typing = false
                    if audio.busy || audio.listening {
                        audio.stopListening()
                    } else {
                        let prefix = draft
                        audio.listen(lang: L10n.lang) { transcript in
                            draft = prefix.isEmpty ? transcript : prefix + " " + transcript
                        }
                    }
                } label: {
                    Label(audio.busy || audio.listening ? L10n.t6(ja: "止める", en: "Stop",
                        es: "Parar", fr: "Arrêter",
                        de: "Stopp", ptBR: "Parar") : L10n.t6(ja: "話す", en: "Speak",
                        es: "Hablar", fr: "Parler",
                        de: "Sprechen", ptBR: "Falar"),
                          systemImage: audio.busy || audio.listening ? "stop.fill" : "mic.fill")
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .accessibilityIdentifier("v13-duet-mic")
                .buttonStyle(.bordered)
                Button { send() } label: {
                    Label(gate.failed ? L10n.t6(ja: "再送", en: "Retry",
                        es: "Reintentar", fr: "Réessayer",
                        de: "Erneut senden", ptBR: "Reenviar") : L10n.t6(ja: "送る", en: "Send",
                        es: "Enviar", fr: "Envoyer",
                        de: "Senden", ptBR: "Enviar"), systemImage: "arrow.up")
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .buttonStyle(.borderedProminent)
                .disabled(audio.busy || audio.listening || text.isEmpty)
                .accessibilityIdentifier("v13-duet-send")
            }
        }
    }

    @ViewBuilder private var response: some View {
        if let reply = gate.reply {
            VStack(spacing: 12) {
                switch reply {
                case .silence:
                    Text(L10n.t6(ja: "ここは静かに見守るね。", en: "I'll give you some space.",
                        es: "Te dejo un momento.", fr: "Je te laisse un peu de temps.",
                        de: "Ich lasse dir etwas Zeit.", ptBR: "Vou te dar um tempo."))
                case .line(_, let line):
                    Text(line).font(.title3).foregroundStyle(Theme.ink).accessibilityIdentifier("v13-duet-line")
                    Button {
                        if audio.speaking {
                            privateCall = false
                            audio.stopAll()
                        } else if gate.reply == reply, scenePhase == .active, ConsentStore.agreed {
                            notice = nil
                            audio.speak(line, lang: L10n.lang)
                        }
                    } label: {
                        Label(audio.speaking ? L10n.t6(ja: "読み上げを止める", en: "Stop speaking",
                            es: "Detener lectura", fr: "Arrêter la lecture",
                            de: "Vorlesen stoppen", ptBR: "Parar leitura") : L10n.t6(ja: "声に出す", en: "Play voice",
                            es: "Escuchar", fr: "Écouter",
                            de: "Vorlesen", ptBR: "Ouvir"),
                              systemImage: audio.speaking ? "stop.fill" : "speaker.wave.2.fill")
                            .frame(minHeight: 44)
                    }
                    .disabled(audio.busy || audio.listening)
                    .accessibilityIdentifier("v13-duet-play")
                }
                Button(L10n.t6(ja: "次の一言へ", en: "Next turn",
                    es: "Siguiente turno", fr: "Tour suivant",
                    de: "Nächste Runde", ptBR: "Próxima fala")) { reset(endCall: false) }
            }
            .padding(18).frame(maxWidth: .infinity)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 20))
        }
    }

    private func reset(keepDraft: Bool = false, endCall: Bool = true) {
        typing = false
        if endCall { privateCall = false }
        task?.cancel()
        task = nil
        gate.cancel()
        audio.stopAll()
        if !keepDraft { draft = "" }
        notice = nil
    }

    private var quota: (key: String, count: Int, atLimit: Bool) {
        let day = DateFormatter()
        day.locale = Locale(identifier: "en_US_POSIX")
        day.dateFormat = "yyyy-MM-dd"
        let key = "v13.chat.quota." + day.string(from: Date())
        let count = UserDefaults.standard.integer(forKey: key)
        let atLimit = !ChatView.isEntitled() && count >= ChatView.dailyFreeLimit
        return (key, count, atLimit)
    }

    private var canContinue: Bool {
        ConsentStore.agreed && scenePhase == .active && UIApplication.shared.applicationState == .active
    }

    private func halt(_ message: String) {
        reset()
        notice = message
    }

    private func startLive() {
        guard voiceAutoSendAgreed, canContinue, !gate.pending else {
            notice = L10n.t6(
                ja: "AIへの送信には同意が必要です。",
                en: "Consent is required before sharing with AI.",
                es: "Necesitamos tu permiso para enviar datos a la IA.",
                fr: "Ton accord est nécessaire pour envoyer des données à l’IA.",
                de: "Für den Versand an die KI ist deine Zustimmung nötig.",
                ptBR: "Precisamos da sua permissão para enviar dados à IA.")
            return
        }
        guard !quota.atLimit else {
            notice = L10n.t6(ja: "今日の無料枠を使い切りました。", en: "You've reached today's free limit.",
                es: "Has alcanzado el límite gratuito de hoy.", fr: "Tu as atteint la limite gratuite du jour.",
                de: "Du hast dein kostenloses Tageslimit erreicht.", ptBR: "Você atingiu o limite gratuito de hoje.")
            return
        }
        reset()
        if gate.startLive(consent: ConsentStore.agreed, quotaReached: quota.atLimit) { listenLive() }
    }

    // Stop the current output before reopening the microphone, without ending the call.
    private func takeLiveTurn() {
        guard gate.live == .speaking else { return }
        guard canContinue else { reset(); return }
        task?.cancel()
        task = nil
        audio.stopAll()
        gate.playbackEnded(completed: false)
        listenLive()
    }

    private func listenLive() {
        guard gate.live == .listening, canContinue else { reset(); return }
        guard !quota.atLimit else {
            halt(L10n.t6(ja: "今日の無料枠を使い切りました。", en: "You've reached today's free limit.",
                es: "Has alcanzado el límite gratuito de hoy.", fr: "Tu as atteint la limite gratuite du jour.",
                de: "Du hast dein kostenloses Tageslimit erreicht.", ptBR: "Você atingiu o limite gratuito de hoje."))
            return
        }
        draft = ""
        audio.listen(lang: L10n.lang, onEnd: { line in
            liveInputFinished(line)
        }) { transcript in
            updateLiveTranscript(transcript)
        }
    }

    private func updateLiveTranscript(_ transcript: String) {
        if gate.live == .listening { draft = transcript }
    }

    private func liveInputFinished(_ line: String?) {
        guard gate.live == .listening else { return }
        guard canContinue else { reset(); return }
        guard let line, !line.isEmpty else {
            // A partial transcript is never a final live turn. Let its
            // owner edit it locally, without a second recording or send.
            if !text.isEmpty {
                reset(keepDraft: true)
                manual = true
                notice = L10n.t6(
                    ja: "途中まで聞き取りました。下書きはまだ送信していません。",
                    en: "I caught part of that. Your draft hasn't been sent.",
                    es: "Oí una parte. El borrador no se ha enviado.",
                    fr: "Je n’ai entendu qu’une partie. Le brouillon n’a pas été envoyé.",
                    de: "Ich habe nur einen Teil gehört. Dein Entwurf wurde nicht gesendet.",
                    ptBR: "Ouvi só uma parte. Seu rascunho não foi enviado.")
                return
            }
            halt(audio.errorMessage ?? L10n.t6(
                ja: "声を認識できず、ライブ会話を止めました。",
                en: "No clear speech detected. Live conversation stopped.",
                es: "La conversación terminó porque no se entendió la voz.",
                fr: "La conversation s’est arrêtée, car la voix n’était pas assez claire.",
                de: "Das Gespräch wurde beendet, weil keine klare Sprache erkannt wurde.",
                ptBR: "A conversa terminou porque não foi possível entender a fala."))
            return
        }
        if DuetPolicy.endsLiveCall(line) {
            halt(L10n.t6(
                ja: "通話を終了しました。", en: "Call ended.",
                es: "Llamada finalizada.", fr: "Appel terminé.",
                de: "Anruf beendet.", ptBR: "Chamada encerrada."))
            return
        }
        send(liveText: line)
    }

    private func send(liveText: String? = nil) {
        let live = liveText != nil
        guard !gate.pending, gate.reply == nil, live == (gate.live == .listening) else { return }
        typing = false
        audio.stopAll()
        guard canContinue else {
            halt(L10n.t6(
                ja: "AIへの送信には同意が必要です。",
                en: "Consent is required before sharing with AI.",
                es: "Necesitamos tu permiso para enviar datos a la IA.",
                fr: "Ton accord est nécessaire pour envoyer des données à l’IA.",
                de: "Für den Versand an die KI ist deine Zustimmung nötig.",
                ptBR: "Precisamos da sua permissão para enviar dados à IA."))
            return
        }
        let input = DuetInput(text: liveText ?? text, style: .auto, lang: L10n.lang)
        guard input.text.unicodeScalars.count <= 1000 else {
            if live { reset() }
            notice = L10n.t6(ja: "1,000文字以内にしてください。", en: "Keep your message under 1,000 characters.",
                es: "Usa un máximo de 1000 caracteres.", fr: "Limite ton message à 1 000 caractères.",
                de: "Verwende höchstens 1.000 Zeichen.", ptBR: "Use no máximo 1.000 caracteres.")
            return
        }
        let (key, count, atLimit) = quota
        guard let request = gate.begin(input, consent: ConsentStore.agreed, quotaReached: atLimit,
                                       privateCall: privateCall) else {
            if live { reset() }
            if atLimit { notice = L10n.t6(ja: "今日の無料枠を使い切りました。", en: "You've reached today's free limit.",
                es: "Has alcanzado el límite gratuito de hoy.", fr: "Tu as atteint la limite gratuite du jour.",
                de: "Du hast dein kostenloses Tageslimit erreicht.", ptBR: "Você atingiu o limite gratuito de hoje.") }
            return
        }
        if live { draft = "" }
        let interruption = audio.interruption
        if request.charge { UserDefaults.standard.set(count + 1, forKey: key) }
        task = Task { @MainActor in
            let result = await DuetTransport.reply(request.input)
            guard !Task.isCancelled else { return }
            guard canContinue, interruption == audio.interruption else {
                reset()
                return
            }
            let autoplay = gate.finish(request.id, reply: result, canPlay: live || privateCall)
            if live {
                guard let result else {
                    halt(L10n.t6(ja: "返信を受け取れず、ライブ会話を止めました。", en: "No reply received. Live conversation stopped.",
                        es: "No llegó ninguna respuesta. La conversación terminó.", fr: "Pas de réponse. La conversation s’est arrêtée.",
                        de: "Keine Antwort erhalten. Das Gespräch wurde beendet.", ptBR: "Sem resposta. A conversa foi encerrada."))
                    return
                }
                if result == .silence { listenLive(); return }
                guard let autoplay else { reset(); return }
                audio.speakLive(autoplay, lang: input.lang, onBargeIn: {
                    guard gate.live == .speaking else { return false }
                    guard canContinue, interruption == audio.interruption else { reset(); return false }
                    gate.playbackEnded(completed: false)
                    return true
                }, onInputEnd: { line in
                    liveInputFinished(line)
                }, onText: { transcript in
                    updateLiveTranscript(transcript)
                }) { played in
                    guard gate.live == .speaking else { return }
                    guard canContinue, interruption == audio.interruption else { reset(); return }
                    guard played else {
                        gate.keepReplyForReplay()
                        privateCall = false
                        notice = L10n.t6(
                            ja: "読み上げが止まりました。もう一度再生できます。",
                            en: "Playback stopped. You can play this reply again.",
                            es: "La reproducción se detuvo. Puedes volver a escuchar la respuesta.",
                            fr: "La lecture s’est arrêtée. Tu peux réécouter cette réponse.",
                            de: "Die Wiedergabe wurde angehalten. Du kannst die Antwort erneut abspielen.",
                            ptBR: "A reprodução parou. Você pode ouvir a resposta de novo.")
                        return
                    }
                    // Leave a short gap for the speaker's acoustic tail before opening the mic.
                    task = Task { @MainActor in
                        do { try await Task.sleep(nanoseconds: 350_000_000) } catch { return }
                        guard interruption == audio.interruption, gate.live == .speaking else { return }
                        gate.playbackEnded()
                        listenLive()
                    }
                }
            } else {
                if gate.reply != nil { typing = false; draft = "" }
                if let autoplay { audio.speak(autoplay, lang: input.lang) }
            }
        }
    }
}

private enum DuetTransport {
    static func reply(_ input: DuetInput) async -> DuetAnswer? {
        guard let base = ManagerConfig.baseURL, let body = try? input.body() else { return nil }
        let client = ChatClient(baseURL: base)
        return await ChatDeadline.run(seconds: 20) {
            for attempt in 0...1 {
                guard !Task.isCancelled, let token = await client.token(refresh: attempt == 1),
                      !Task.isCancelled, await MainActor.run(body: { ConsentStore.agreed && UIApplication.shared.applicationState == .active }) else { return nil }
                var request = URLRequest(url: base.appendingPathComponent("manager/chat"))
                request.httpMethod = "POST"
                request.timeoutInterval = 18
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
                request.httpBody = body
                guard let (data, response) = try? await client.chatSession.data(for: request),
                      let http = response as? HTTPURLResponse else { return nil }
                if http.statusCode == 401 && attempt == 0 { continue }
                guard http.statusCode == 200 else { return nil }
                return await MainActor.run { DuetPolicy.decode(data) }
            }
            return nil
        }
    }
}
