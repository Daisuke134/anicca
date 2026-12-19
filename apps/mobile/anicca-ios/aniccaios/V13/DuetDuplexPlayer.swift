@preconcurrency import AVFoundation
import Foundation

/// Local PCM renderer for the same voice-processing engine that owns the mic tap.
/// It owns no recording permissions, file, socket, or audio session.
@MainActor
final class DuetDuplexPlayer {
    private let player = AVAudioPlayerNode()
    private let synthesizer = AVSpeechSynthesizer()
    private let format: AVAudioFormat
    private var converter: AVAudioConverter?
    private var generation = UUID()
    private var finishedInput = false
    private var pendingBuffers = 0
    private var onFinished: ((Bool) -> Void)?
    private(set) var hasAudio = false

    init(engine: AVAudioEngine) throws {
        guard let format = AVAudioFormat(standardFormatWithSampleRate: 24_000, channels: 1) else {
            throw CocoaError(.featureUnsupported)
        }
        self.format = format
        engine.attach(player)
        engine.connect(player, to: engine.mainMixerNode, format: format)
    }

    func start(_ utterance: AVSpeechUtterance, onFinished: @escaping (Bool) -> Void) {
        stop()
        self.onFinished = onFinished
        let id = generation
        synthesizer.write(utterance) { [weak self] buffer in
            // Copy before leaving Apple's callback. Only the independently owned copy
            // crosses the queue, with no subsequent writes on the source thread.
            guard let pcm = buffer as? AVAudioPCMBuffer else {
                DispatchQueue.main.async { self?.finish(id, success: false) }
                return
            }
            if pcm.frameLength == 0 {
                DispatchQueue.main.async { self?.receiveEnd(id) }
            } else if let copy = Self.copyPCM(pcm) {
                DispatchQueue.main.async { self?.receive(id, copy.buffer) }
            } else {
                DispatchQueue.main.async { self?.finish(id, success: false) }
            }
        }
    }

    func stop() {
        generation = UUID()
        onFinished = nil
        player.stop()
        synthesizer.stopSpeaking(at: .immediate)
        converter = nil
        pendingBuffers = 0
        hasAudio = false
        finishedInput = false
    }

    private func receive(_ id: UUID, _ pcm: AVAudioPCMBuffer) {
        guard generation == id, !finishedInput, onFinished != nil else { return }
        if pcm.format == format {
            enqueue(pcm, id: id)
            return
        }
        if converter == nil {
            converter = AVAudioConverter(from: pcm.format, to: format)
        }
        guard let converter, converter.inputFormat == pcm.format,
              pcm.format.sampleRate > 0,
              let converted = AVAudioPCMBuffer(
                pcmFormat: format,
                frameCapacity: AVAudioFrameCount(ceil(Double(pcm.frameLength) * format.sampleRate / pcm.format.sampleRate)) + 32
              ) else {
            finish(id, success: false)
            return
        }
        var sent = false
        var error: NSError?
        let status = converter.convert(to: converted, error: &error) { _, inputStatus in
            if sent {
                inputStatus.pointee = .noDataNow
                return nil
            }
            sent = true
            inputStatus.pointee = .haveData
            return pcm
        }
        guard error == nil, status != .error else {
            finish(id, success: false)
            return
        }
        enqueue(converted, id: id)
    }

    private func receiveEnd(_ id: UUID) {
        guard generation == id, onFinished != nil else { return }
        if let converter, let tail = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 1024) {
            var error: NSError?
            let result = converter.convert(to: tail, error: &error) { _, status in
                status.pointee = .endOfStream
                return nil
            }
            guard result != .error, error == nil else {
                finish(id, success: false)
                return
            }
            enqueue(tail, id: id)
        }
        finishedInput = true
        if pendingBuffers == 0 { finish(id, success: hasAudio) }
    }

    private func enqueue(_ pcm: AVAudioPCMBuffer, id: UUID) {
        guard generation == id, pcm.frameLength > 0 else { return }
        pendingBuffers += 1
        hasAudio = true
        player.scheduleBuffer(pcm, at: nil, options: [], completionCallbackType: .dataPlayedBack) { [weak self] _ in
            DispatchQueue.main.async {
                guard let self, self.generation == id, self.pendingBuffers > 0 else { return }
                self.pendingBuffers -= 1
                if self.finishedInput, self.pendingBuffers == 0 { self.finish(id, success: true) }
            }
        }
        if !player.isPlaying { player.play() }
    }

    private func finish(_ id: UUID, success: Bool) {
        guard generation == id, let callback = onFinished else { return }
        stop()
        callback(success)
    }

    private struct OwnedPCM: @unchecked Sendable {
        let buffer: AVAudioPCMBuffer
    }

    private nonisolated static func copyPCM(_ input: AVAudioPCMBuffer) -> OwnedPCM? {
        guard let output = AVAudioPCMBuffer(pcmFormat: input.format, frameCapacity: input.frameLength) else {
            return nil
        }
        output.frameLength = input.frameLength
        let source = UnsafeMutableAudioBufferListPointer(input.mutableAudioBufferList)
        let destination = UnsafeMutableAudioBufferListPointer(output.mutableAudioBufferList)
        guard source.count == destination.count else { return nil }
        for (inBuffer, outBuffer) in zip(source, destination) {
            guard let from = inBuffer.mData, let to = outBuffer.mData,
                  inBuffer.mDataByteSize == outBuffer.mDataByteSize else { return nil }
            memcpy(to, from, Int(inBuffer.mDataByteSize))
        }
        return OwnedPCM(buffer: output)
    }
}
