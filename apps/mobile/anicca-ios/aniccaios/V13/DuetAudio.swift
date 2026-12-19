import AVFoundation
import Combine
import Foundation
import Speech
import UIKit

enum DuetLocale {
    static func identifier(_ lang: String) -> String {
        switch L10n.resolveLocale(lang) {
        case "ja": return "ja-JP"
        case "es": return "es-ES"
        case "fr": return "fr-FR"
        case "de": return "de-DE"
        case "pt-BR": return "pt-BR"
        default: return "en-US"
        }
    }
}

/// One explicit turn. No file, automatic send or network recognition.
@MainActor
final class DuetAudio: NSObject, ObservableObject, AVSpeechSynthesizerDelegate {
    @Published private(set) var listening = false
    @Published private(set) var speaking = false
    @Published private(set) var busy = false
    @Published private(set) var errorMessage: String?

    @Published private(set) var interruption = UUID()

    private let session = AVAudioSession.sharedInstance()
    private let speaker = AVSpeechSynthesizer()
    private var utterance: AVSpeechUtterance?
    private var engine: AVAudioEngine?
    private var audioRequest: SFSpeechAudioBufferRecognitionRequest?
    private var recognizer: SFSpeechRecognizer?
    private var recognition: SFSpeechRecognitionTask?
    private var capture: Task<Void, Never>?
    private var quietTimer: Task<Void, Never>?
    private var speechStarted = false
    private var speechStartTimer: Task<Void, Never>?
    private var speechTimer: Task<Void, Never>?
    private var onCaptureEnd: ((String?) -> Void)?
    private var onPlaybackEnd: ((Bool) -> Void)?
    private var partial = ""
    private var onTranscript: ((String) -> Void)?
    private var turn = UUID()
    private var active = false
    private struct Overlap {
        let spokenLine: String
        let onBargeIn: () -> Bool
        let onPlaybackEnd: (Bool) -> Void
    }
    private var overlap: Overlap?
    private var duplexPlayer: DuetDuplexPlayer?

    override init() {
        super.init()
        speaker.delegate = self
        for name in [AVAudioSession.interruptionNotification, AVAudioSession.mediaServicesWereLostNotification,
                     AVAudioSession.routeChangeNotification] {
            NotificationCenter.default.addObserver(self, selector: #selector(interrupted(_:)),
                                                   name: name, object: nil)
        }
    }

    @objc private nonisolated func interrupted(_ note: Notification) {
        if let type = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
           type == AVAudioSession.InterruptionType.ended.rawValue { return }
        if note.name == AVAudioSession.routeChangeNotification {
            guard let reason = note.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt,
                  reason == AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue else { return }
        }
        Task { @MainActor [weak self] in
            self?.stopAll()
            self?.interruption = UUID()
        }
    }

    func listen(lang: String, onEnd: ((String?) -> Void)? = nil, onText: @escaping (String) -> Void) {
        startListening(lang: lang, overlap: nil, onEnd: onEnd, onText: onText)
    }

    /// Listen during local PCM playback. An interrupted response does not discard
    /// the microphone request or lose the first words of the person's next turn.
    func speakLive(_ text: String, lang: String, onBargeIn: @escaping () -> Bool,
                   onInputEnd: @escaping (String?) -> Void, onText: @escaping (String) -> Void,
                   onPlaybackEnd: @escaping (Bool) -> Void) {
        startListening(lang: lang, overlap: Overlap(spokenLine: text, onBargeIn: onBargeIn,
                                                     onPlaybackEnd: onPlaybackEnd),
                       onEnd: onInputEnd, onText: onText)
    }

    private func startListening(lang: String, overlap: Overlap?, onEnd: ((String?) -> Void)?,
                                onText: @escaping (String) -> Void) {
        stopAll()
        self.overlap = overlap
        onCaptureEnd = onEnd
        let id = turn
        busy = true
        onTranscript = onText
        capture = Task { [weak self] in
            guard !Task.isCancelled else { return }
            let micPrompt = AVAudioSession.sharedInstance().recordPermission == .undetermined
            let mic = await withCheckedContinuation { continuation in
                AVAudioSession.sharedInstance().requestRecordPermission { @Sendable granted in
                    continuation.resume(returning: granted)
                }
            }
            guard !Task.isCancelled else { return }
            guard mic else { self?.permissionDenied(lang); return }
            guard await self?.readyAfterPermission(id: id, prompted: micPrompt) == true,
                  !Task.isCancelled, self?.turn == id else { return }
            let speechPrompt = SFSpeechRecognizer.authorizationStatus() == .notDetermined
            let speech = await withCheckedContinuation { continuation in
                SFSpeechRecognizer.requestAuthorization { @Sendable status in
                    continuation.resume(returning: status == .authorized)
                }
            }
            guard !Task.isCancelled, self?.turn == id else { return }
            guard speech else { self?.permissionDenied(lang); return }
            guard await self?.readyAfterPermission(id: id, prompted: speechPrompt) == true,
                  !Task.isCancelled, self?.turn == id else { return }
            guard UIApplication.shared.applicationState == .active else {
                self?.endCapture(nil)
                return
            }
            self?.startCapture(id: id, lang: lang)
            do { try await Task.sleep(nanoseconds: 30_000_000_000) } catch { return }
            if self?.turn == id { self?.endCapture(nil) }
        }
    }

    /// A permission callback can beat the dismissal of its system sheet.
    /// Never resume an existing call after an unrelated app interruption.
    private func readyAfterPermission(id: UUID, prompted: Bool) async -> Bool {
        let deadline = ContinuousClock.now + .seconds(2)
        while !Task.isCancelled, turn == id {
            let state = UIApplication.shared.applicationState
            if state == .active, ContinuousClock.now < deadline { return true }
            guard prompted, state == .inactive, ContinuousClock.now < deadline else {
                endCapture(nil)
                return false
            }
            do { try await Task.sleep(for: .milliseconds(40)) } catch { return false }
        }
        return false
    }

    private func permissionDenied(_ lang: String) {
        errorMessage = L10n.t6(
            ja: "マイクと音声認識の許可が必要です。文字でも入力できます。",
            en: "Allow microphone and speech recognition access, or type your message.",
            es: "Permite el acceso al micrófono y al reconocimiento de voz o escribe tu mensaje.",
            fr: "Autorise l’accès au micro et à la reconnaissance vocale ou saisis ton message.",
            de: "Erlaube den Zugriff auf Mikrofon und Spracherkennung oder tippe deine Nachricht.",
            ptBR: "Permita o acesso ao microfone e ao reconhecimento de fala ou digite sua mensagem.")
        endCapture(nil)
    }

    private func startCapture(id: UUID, lang: String) {
        let unavailable = L10n.t6(
            ja: "端末内の音声認識が使えません。文字で入力してください。",
            en: "On-device dictation is unavailable. Please type your message.",
            es: "El dictado no está disponible en este dispositivo. Escribe tu mensaje.",
            fr: "La dictée sur cet appareil est indisponible. Saisis ton message.",
            de: "Die Spracherkennung auf diesem Gerät ist nicht verfügbar. Tippe deine Nachricht.",
            ptBR: "O ditado neste aparelho está indisponível. Digite sua mensagem.")
        let locale = Locale(identifier: DuetLocale.identifier(lang))
        guard let recognizer = SFSpeechRecognizer(locale: locale),
              recognizer.supportsOnDeviceRecognition, recognizer.isAvailable else {
            errorMessage = unavailable
            endCapture(nil)
            return
        }
        do {
            if overlap != nil {
                try session.setCategory(.playAndRecord, mode: .voiceChat,
                                        options: [.defaultToSpeaker, .allowBluetooth])
            } else {
                try session.setCategory(.record, mode: .measurement)
            }
            try session.setActive(true)
            active = true
            let engine = AVAudioEngine()
            let input = engine.inputNode
            if overlap != nil {
                // Apple enables AEC on both I/O nodes before the engine starts.
                try input.setVoiceProcessingEnabled(true)
                duplexPlayer = try DuetDuplexPlayer(engine: engine)
            }
            let format = input.outputFormat(forBus: 0)
            guard format.sampleRate > 0, format.channelCount > 0 else {
                errorMessage = unavailable
                endCapture(nil)
                return
            }
            let request = SFSpeechAudioBufferRecognitionRequest()
            request.requiresOnDeviceRecognition = true
            request.shouldReportPartialResults = true
            Self.installTap(input, request: request) { [weak self] in
                guard let self, self.turn == id, !self.partial.isEmpty else { return }
                self.armQuietTimer(id)
            }
            self.audioRequest = request
            self.engine = engine
            self.recognizer = recognizer
            recognition = recognizer.recognitionTask(with: request) { @Sendable [weak self] result, error in
                let text = result?.bestTranscription.formattedString
                let final = result?.isFinal == true
                let failed = error != nil
                Task { @MainActor [weak self] in
                    guard let self, self.turn == id else { return }
                    if failed && !final {
                        self.errorMessage = unavailable
                        self.endCapture(nil)
                        return
                    }
                    let line = text?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
                    if let overlap = self.overlap {
                        // Echo cancellation runs at the audio layer. This additional
                        // transcript veto rejects recognizer echoes of the current line.
                        guard Self.isIndependentSpeech(line, relativeTo: overlap.spokenLine) else { return }
                        guard overlap.onBargeIn() else { self.stopAll(); return }
                        self.cancelDuplexPlaybackOnly()
                    }
                    if !line.isEmpty, line != self.partial {
                        self.partial = line
                        self.onTranscript?(line)
                        self.armQuietTimer(id)
                    }
                    if final, self.turn == id { self.endCapture(line.isEmpty ? nil : line) }
                }
            }
            engine.prepare()
            try engine.start()
            busy = false
            listening = true
            if let overlap, let player = duplexPlayer {
                guard let voice = Self.synthesisVoice(lang: lang) else { endCapture(nil); return }
                let utterance = AVSpeechUtterance(string: overlap.spokenLine)
                utterance.voice = voice
                speaking = true
                player.start(utterance) { [weak self] completed in
                    guard let self, self.turn == id else { return }
                    self.finishOverlap(completed)
                }
            }
        } catch {
            errorMessage = unavailable
            endCapture(nil)
        }
    }

    // AVAudioEngine invokes this on the audio thread. Never inherit MainActor here.
    private nonisolated static func installTap(_ input: AVAudioInputNode,
                                              request: SFSpeechAudioBufferRecognitionRequest,
                                              voiced: @escaping @MainActor @Sendable () -> Void) {
        input.installTap(onBus: 0, bufferSize: 1024, format: nil) { buffer, _ in
            request.append(buffer)
            // A partial transcript can lag behind the speaker. Also defer the boundary
            // while the microphone still has voice-level energy (roughly -40 dBFS).
            guard let samples = buffer.floatChannelData?[0], buffer.frameLength > 0 else { return }
            let count = Int(buffer.frameLength)
            var power: Float = 0
            for i in 0..<count { power += samples[i] * samples[i] }
            if power > 0.0001 * Float(count) { Task { @MainActor in voiced() } }
        }
    }

    private func armQuietTimer(_ id: UUID) {
        guard onCaptureEnd != nil, turn == id, audioRequest != nil else { return }
        quietTimer?.cancel()
        quietTimer = Task { [weak self] in
            do { try await Task.sleep(nanoseconds: 1_100_000_000) } catch { return }
            guard let self, self.turn == id, !self.partial.isEmpty else { return }
            // Silence ends the audio stream, not the transcript. The final text
            // can still change a command into quoted dialogue (or vice versa).
            guard let request = self.audioRequest else { return }
            self.audioRequest = nil
            self.stopMicrophone()
            request.endAudio()
            // Keep the original turn and its 30-second deadline. Late partials
            // may update the draft but must not restart either timer.
            do { try await Task.sleep(for: .milliseconds(1500)) } catch { return }
            if self.turn == id { self.endCapture(nil) }
        }
    }

    private func endCapture(_ text: String?) {
        if overlap != nil {
            finishOverlap(false)
            return
        }
        let done = onCaptureEnd
        stopListening()
        done?(text)
    }

    func stopListening() {
        turn = UUID()
        quietTimer?.cancel()
        quietTimer = nil
        onCaptureEnd = nil
        partial = ""
        capture?.cancel()
        capture = nil
        audioRequest = nil
        stopMicrophone()
        recognition?.cancel()
        recognition = nil
        recognizer = nil
        onTranscript = nil
        busy = false
        if !speaking { deactivate() }
    }

    private func stopMicrophone() {
        engine?.stop()
        engine?.inputNode.removeTap(onBus: 0)
        engine = nil
        listening = false
    }

    private func finishOverlap(_ completed: Bool) {
        guard let overlap else { return }
        stopAll()
        overlap.onPlaybackEnd(completed)
    }

    private func cancelDuplexPlaybackOnly() {
        overlap = nil
        duplexPlayer?.stop()
        duplexPlayer = nil
        speaking = false
    }

    // Do not send a language to the cloud to score echo. This is a second
    // veto after AEC and intentionally ignores exact repetitions of the reply.
    private static func isIndependentSpeech(_ transcript: String, relativeTo spoken: String) -> Bool {
        func normalized(_ text: String) -> String {
            text.folding(options: [.caseInsensitive, .diacriticInsensitive, .widthInsensitive], locale: nil)
                .components(separatedBy: CharacterSet.alphanumerics.inverted).joined()
        }
        let input = normalized(transcript)
        return input.count >= 2 && !normalized(spoken).contains(input)
    }

    private static func synthesisVoice(lang: String) -> AVSpeechSynthesisVoice? {
        let locale = DuetLocale.identifier(lang)
        let installed = AVSpeechSynthesisVoice.speechVoices().filter {
            $0.language.caseInsensitiveCompare(locale) == .orderedSame
        }
        if let best = installed.max(by: { $0.quality.rawValue < $1.quality.rawValue }) { return best }
        guard let fallback = AVSpeechSynthesisVoice(language: locale),
              L10n.resolveLocale(fallback.language) == L10n.resolveLocale(lang) else { return nil }
        return fallback
    }

    func speak(_ text: String, lang: String, onEnd: ((Bool) -> Void)? = nil) {
        stopAll()
        guard UIApplication.shared.applicationState == .active,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            onEnd?(false)
            return
        }
        do {
            guard let voice = Self.synthesisVoice(lang: lang) else {
                throw CocoaError(.featureUnsupported)
            }
            try session.setCategory(.playback, mode: .spokenAudio)
            try session.setActive(true)
            active = true
            let line = AVSpeechUtterance(string: text)
            line.voice = voice
            utterance = line
            onPlaybackEnd = onEnd
            speaking = true
            speaker.speak(line)
            // Enqueued speech can stall without a start or cancellation callback.
            speechStartTimer = Task { [weak self] in
                do { try await Task.sleep(nanoseconds: 5_000_000_000) } catch { return }
                guard let self, self.utterance === line, !self.speechStarted else { return }
                self.endPlayback(line, success: false)
            }
            speechTimer = Task { [weak self] in
                do { try await Task.sleep(nanoseconds: 90_000_000_000) } catch { return }
                self?.endPlayback(line, success: false)
            }
        } catch {
            errorMessage = L10n.t6(
                ja: "読み上げを開始できません。", en: "Could not start playback.",
                es: "No se pudo iniciar la reproducción.", fr: "La lecture n’a pas pu démarrer.",
                de: "Die Wiedergabe konnte nicht gestartet werden.", ptBR: "Não foi possível iniciar a reprodução.")
            onEnd?(false)
        }
    }

    func stopAll() {
        cancelDuplexPlaybackOnly()
        speechStartTimer?.cancel()
        speechStartTimer = nil
        speechStarted = false
        speechTimer?.cancel()
        speechTimer = nil
        onPlaybackEnd = nil
        utterance = nil
        speaker.stopSpeaking(at: .immediate)
        speaking = false
        stopListening()
        errorMessage = nil
    }

    private func deactivate() {
        guard active else { return }
        try? session.setActive(false, options: .notifyOthersOnDeactivation)
        active = false
    }

    private func endPlayback(_ line: AVSpeechUtterance, success: Bool) {
        guard utterance === line else { return }
        let done = onPlaybackEnd
        let completed = speechStarted && success
        stopAll()
        if !completed {
            errorMessage = L10n.t6(
                ja: "読み上げが完了しませんでした。もう一度お試しください。",
                en: "Playback did not finish. Try again.",
                es: "La reproducción no terminó. Vuelve a intentarlo.",
                fr: "La lecture ne s’est pas terminée. Réessaie.",
                de: "Die Wiedergabe wurde unterbrochen. Versuche es erneut.",
                ptBR: "A reprodução não terminou. Tente de novo.")
        }
        done?(completed)
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didStart line: AVSpeechUtterance) {
        Task { @MainActor [weak self] in
            guard let self, self.utterance === line else { return }
            self.speechStarted = true
            self.speechStartTimer?.cancel()
            self.speechStartTimer = nil
        }
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish line: AVSpeechUtterance) {
        Task { @MainActor [weak self] in self?.endPlayback(line, success: true) }
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel line: AVSpeechUtterance) {
        Task { @MainActor [weak self] in self?.endPlayback(line, success: false) }
    }
}
