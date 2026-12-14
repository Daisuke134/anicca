import AVFoundation
import Combine
import Foundation
import Speech

/// One explicit turn. No file, automatic send, automatic playback or network recognition.
@MainActor
final class DuetAudio: NSObject, ObservableObject, AVSpeechSynthesizerDelegate {
    @Published private(set) var listening = false
    @Published private(set) var speaking = false
    @Published private(set) var busy = false
    @Published private(set) var errorMessage: String?

    private let session = AVAudioSession.sharedInstance()
    private let speaker = AVSpeechSynthesizer()
    private var utterance: AVSpeechUtterance?
    private var engine: AVAudioEngine?
    private var recognizer: SFSpeechRecognizer?
    private var recognition: SFSpeechRecognitionTask?
    private var capture: Task<Void, Never>?
    private var onTranscript: ((String) -> Void)?
    private var turn = UUID()
    private var active = false

    override init() {
        super.init()
        speaker.delegate = self
        for name in [AVAudioSession.interruptionNotification, AVAudioSession.mediaServicesWereLostNotification] {
            NotificationCenter.default.addObserver(self, selector: #selector(interrupted(_:)),
                                                   name: name, object: nil)
        }
    }

    @objc private nonisolated func interrupted(_ note: Notification) {
        if let type = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
           type == AVAudioSession.InterruptionType.ended.rawValue { return }
        Task { @MainActor [weak self] in self?.stopAll() }
    }

    func listen(lang: String, onText: @escaping (String) -> Void) {
        stopAll()
        let id = turn
        busy = true
        onTranscript = onText
        capture = Task { [weak self] in
            guard !Task.isCancelled else { return }
            let mic = await withCheckedContinuation { continuation in
                AVAudioSession.sharedInstance().requestRecordPermission { @Sendable granted in
                    continuation.resume(returning: granted)
                }
            }
            guard !Task.isCancelled else { return }
            guard mic else { self?.permissionDenied(lang); return }
            let speech = await withCheckedContinuation { continuation in
                SFSpeechRecognizer.requestAuthorization { @Sendable status in
                    continuation.resume(returning: status == .authorized)
                }
            }
            guard !Task.isCancelled, self?.turn == id else { return }
            guard speech else { self?.permissionDenied(lang); return }
            self?.startCapture(id: id, lang: lang)
            do { try await Task.sleep(nanoseconds: 30_000_000_000) } catch { return }
            if self?.turn == id { self?.stopListening() }
        }
    }

    private func permissionDenied(_ lang: String) {
        stopListening()
        errorMessage = lang == "ja"
            ? "マイクと音声認識の許可が必要です。文字でも入力できます。"
            : "Allow microphone and speech recognition access, or type your message."
    }

    private func startCapture(id: UUID, lang: String) {
        let unavailable = lang == "ja"
            ? "端末内の音声認識が使えません。文字で入力してください。"
            : "On-device dictation is unavailable. Please type your message."
        let locale = Locale(identifier: lang == "ja" ? "ja-JP" : "en-US")
        guard let recognizer = SFSpeechRecognizer(locale: locale),
              recognizer.supportsOnDeviceRecognition, recognizer.isAvailable else {
            stopListening()
            errorMessage = unavailable
            return
        }
        do {
            try session.setCategory(.record, mode: .measurement)
            try session.setActive(true)
            active = true
            let engine = AVAudioEngine()
            let input = engine.inputNode
            let format = input.outputFormat(forBus: 0)
            guard format.sampleRate > 0, format.channelCount > 0 else {
                stopListening()
                errorMessage = unavailable
                return
            }
            let request = SFSpeechAudioBufferRecognitionRequest()
            request.requiresOnDeviceRecognition = true
            request.shouldReportPartialResults = true
            Self.installTap(input, request: request)
            self.engine = engine
            self.recognizer = recognizer
            recognition = recognizer.recognitionTask(with: request) { @Sendable [weak self] result, error in
                let text = result?.bestTranscription.formattedString
                let final = result?.isFinal == true
                let failed = error != nil
                Task { @MainActor [weak self] in
                    guard let self, self.turn == id else { return }
                    if let text, !text.isEmpty { self.onTranscript?(text) }
                    guard self.turn == id, final || failed else { return }
                    self.stopListening()
                    if failed && !final { self.errorMessage = unavailable }
                }
            }
            engine.prepare()
            try engine.start()
            busy = false
            listening = true
        } catch {
            stopListening()
            errorMessage = unavailable
        }
    }

    // AVAudioEngine invokes this on the audio thread. Never inherit MainActor here.
    private nonisolated static func installTap(_ input: AVAudioInputNode,
                                              request: SFSpeechAudioBufferRecognitionRequest) {
        input.installTap(onBus: 0, bufferSize: 1024, format: nil) { buffer, _ in
            request.append(buffer)
        }
    }

    func stopListening() {
        turn = UUID()
        capture?.cancel()
        capture = nil
        engine?.stop()
        engine?.inputNode.removeTap(onBus: 0)
        engine = nil
        recognition?.cancel()
        recognition = nil
        recognizer = nil
        onTranscript = nil
        listening = false
        busy = false
        if !speaking { deactivate() }
    }

    func speak(_ text: String, lang: String) {
        stopAll()
        guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        do {
            try session.setCategory(.playback, mode: .spokenAudio)
            try session.setActive(true)
            active = true
            let line = AVSpeechUtterance(string: text)
            line.voice = AVSpeechSynthesisVoice(language: lang == "ja" ? "ja-JP" : "en-US")
            utterance = line
            speaking = true
            speaker.speak(line)
        } catch {
            errorMessage = lang == "ja" ? "読み上げを開始できません。" : "Could not start playback."
        }
    }

    func stopAll() {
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

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish line: AVSpeechUtterance) {
        Task { @MainActor [weak self] in
            guard let self, self.utterance === line else { return }
            self.utterance = nil
            self.speaking = false
            self.deactivate()
        }
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel line: AVSpeechUtterance) {
        speechSynthesizer(synthesizer, didFinish: line)
    }
}
