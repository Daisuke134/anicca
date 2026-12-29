import ActivityKit
import AVFoundation
import Combine
import MediaPlayer
import UIKit

/// 長老の声。声のない言語と、まだ声のない文は、字だけで出す。
@MainActor
final class ElderVoice: ObservableObject {
    static let shared = ElderVoice()
    nonisolated static let enabledKey = "v13.elder.voice"

    private var player: AVAudioPlayer?
    private var chime: AVAudioPlayer?
    private var lineID: String?
    /// 画面を消しても、次の声や鐘まで眠らないための、音のない音。
    private var silence: AVAudioPlayer?
    private var commands: [(MPRemoteCommand, Any)] = []
    private var carrying: Task<Void, Never>?
    /// 声が出ている間だけ true。長老の体がゆれる。
    @Published private(set) var speaking = false

    nonisolated static var isEnabled: Bool { UserDefaults.standard.object(forKey: enabledKey) as? Bool ?? true }

    /// その言語の声が、アプリに入っているか。
    nonisolated static let speaks = Bundle.main.url(forResource: "elder_\(L10n.lang)_first_hello", withExtension: "m4a") != nil

    nonisolated static func url(_ id: String) -> URL? {
        guard speaks else { return nil }
        return Bundle.main.url(forResource: "elder_\(L10n.lang)_" + id.replacingOccurrences(of: ".", with: "_"), withExtension: "m4a")
    }

    /// 声のある文は声の長さ、ない文は読む長さ。
    nonisolated static func length(_ id: String) -> Double {
        if let url = url(id), let sound = try? AVAudioPlayer(contentsOf: url), sound.duration > 0 { return sound.duration }
        return reading(ElderScript.text(id))
    }

    nonisolated static func reading(_ text: String) -> Double {
        max(3, 1.6 + Double(text.count) * (L10n.lang == "ja" ? 0.15 : 0.07))
    }

    /// 声が主役なので、消音スイッチが入っていても話す。止めるのは画面のスピーカーのボタン。ほかの音楽は止めない。
    private func start(_ sound: AVAudioPlayer) {
        let session = AVAudioSession.sharedInstance()
        // イヤホンのボタンを受け取る間は、ほかの音楽と重ねられない。
        try? session.setCategory(.playback, options: commands.isEmpty ? .mixWithOthers : [])
        try? session.setActive(true)
        sound.play()
    }

    /// 声を出す・止める。出す時は、いまの文を言い直す。
    func toggle() {
        let on = !Self.isEnabled
        UserDefaults.standard.set(on, forKey: Self.enabledKey)
        if on, let lineID { say(lineID) } else { hush() }
    }

    /// 話す。次の文へ移るまでに待つ秒を返す。
    @discardableResult
    func say(_ id: String, text: String? = nil) -> Double {
        hush()
        lineID = id
        let text = text ?? ElderScript.text(id)
        if UIAccessibility.isVoiceOverRunning {
            UIAccessibility.post(notification: .announcement, argument: text)
            return Self.reading(text) + 2
        }
        guard Self.isEnabled, let url = Self.url(id), let sound = try? AVAudioPlayer(contentsOf: url) else {
            return Self.reading(text) + 0.6
        }
        player = sound
        start(sound)
        #if ELDER_SCENES
        Self.logDemoEvent("PLAY voice \(url.lastPathComponent)")
        #endif
        speaking = true
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: UInt64(sound.duration * 1_000_000_000))
            if self?.player === sound { self?.speaking = false }
        }
        return max(sound.duration + 0.9, 2)
    }

    func hush() {
        #if ELDER_SCENES
        if player != nil { Self.logDemoEvent("HUSH voice") }
        #endif
        player?.stop()
        player = nil
        if speaking { speaking = false }
    }

    /// 画面を消しても続ける。`onPress` を渡すと、イヤホンのボタンで呼ばれる。
    func hold(title: String = "", onPress: (() -> Void)? = nil) {
        letGo()
        guard Self.isEnabled, let url = Bundle.main.url(forResource: "elder_drop", withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        if let onPress {
            let center = MPRemoteCommandCenter.shared()
            commands = [center.togglePlayPauseCommand, center.playCommand, center.pauseCommand].map { command in
                (command, command.addTarget { _ in Task { @MainActor in onPress() }; return .success })
            }
        }
        sound.numberOfLoops = -1
        sound.volume = 0
        silence = sound
        start(sound)
        if onPress != nil {
            MPNowPlayingInfoCenter.default().nowPlayingInfo = [
                MPMediaItemPropertyTitle: title, MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca"), MPNowPlayingInfoPropertyPlaybackRate: 1.0]
        }
    }

    func letGo() {
        carrying?.cancel()
        carrying = nil
        silence?.stop()
        silence = nil
        guard !commands.isEmpty else { return }
        commands.forEach { $0.0.removeTarget($0.1) }
        commands = []
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
    }

    /// 画面が消えた時に、いま話している文の続きから、最後の文まで順に話す。`reached` は、いま何番目か。
    func carry(_ ids: [String], from index: Int, reached: @escaping (Int) -> Void) {
        let rest = player.map { $0.isPlaying ? $0.duration - $0.currentTime + 0.9 : 0 } ?? 0
        hold()
        guard silence != nil else { return }
        carrying = Task { @MainActor [weak self] in
            var wait = rest
            for next in ids.indices.dropFirst(index + 1) {
                try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
                guard !Task.isCancelled, let self else { return }
                reached(next)
                wait = self.say(ids[next])
            }
            try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
            if !Task.isCancelled { self?.letGo() }
        }
    }

    func bell() {
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        play("elder_bell")
    }

    /// 自分でたたくワンタップの鐘。声の設定が「なし」でも、たたいた人に音とふるえを返す。
    func tapBell() {
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        guard let url = Bundle.main.url(forResource: "elder_bell", withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        chime = sound
        start(sound)
        #if ELDER_SCENES
        Self.logDemoEvent("PLAY sfx elder_bell.m4a")
        #endif
    }

    func drop() { play("elder_drop") }

    private func play(_ name: String) {
        guard Self.isEnabled, let url = Bundle.main.url(forResource: name, withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        chime = sound
        start(sound)
        #if ELDER_SCENES
        Self.logDemoEvent("PLAY sfx \(url.lastPathComponent)")
        #endif
    }

    #if ELDER_SCENES
    nonisolated static func logDemoEvent(_ event: String) {
        let ts = String(format: "%.6f", Date().timeIntervalSince1970)
        let line = "\(ts) \(event)\n"
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("yc-demo-audio.log")
        if let data = line.data(using: .utf8) {
            if FileManager.default.fileExists(atPath: url.path),
               let handle = try? FileHandle(forWritingTo: url) {
                _ = try? handle.seekToEnd()
                try? handle.write(contentsOf: data)
                try? handle.close()
            } else {
                try? data.write(to: url, options: .atomic)
            }
        }
    }
    #endif
}

/// 座る・歩く時間。始まりの鐘、導き、静けさ、終わりの鐘を一本の音につないで流す。
/// 一本の音なので、画面を消しても、別のアプリに移っても、鐘の時刻がずれない。
@MainActor
final class ElderSitting: ObservableObject {
    enum Phase { case preparing, running, finished }

    private(set) var sittingID: UUID?
    @Published private(set) var phase = Phase.preparing
    @Published private(set) var elapsed = 0.0
    @Published private(set) var lineID: String?
    @Published private(set) var paused = false

    let kind: String
    let minutes: Int
    let cues: [ElderPath.Cue]
    var total: Double { Double(minutes * 60) }

    private var player: AVPlayer?
    private var observer: Any?
    private var signals: Set<AnyCancellable> = []
    private var commands: [(MPRemoteCommand, Any)] = []
    private var activity: Activity<ElderPracticeAttributes>?

    init(kind: String, minutes: Int) {
        self.kind = kind
        self.minutes = minutes
        cues = ElderPath.cues(kind: kind, minutes: minutes, lines: ElderScript.lines, length: ElderVoice.length)
    }

    func begin() async {
        guard phase == .preparing, player == nil else { return }
        ElderVoice.shared.hush()
        let composition = AVMutableComposition()
        // 鐘の余韻に声が重なるので、鐘と声は別の線に置く。
        guard let chimes = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid),
              let track = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid) else { return }
        await Self.place("elder_bell", at: 0, in: chimes)
        for cue in cues {
            guard let url = ElderVoice.url(cue.id) else { continue }
            await Self.place(url, at: cue.second, in: track)
        }
        await Self.place("elder_bell", at: total, in: chimes)
        guard !Task.isCancelled, phase == .preparing else { return }

        // 自分で始めた瞑想なので、消音スイッチが入っていても鐘を鳴らす。
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.playback, mode: .spokenAudio)
        try? session.setActive(true)
        let player = AVPlayer(playerItem: AVPlayerItem(asset: composition))
        self.player = player
        observer = player.addPeriodicTimeObserver(forInterval: CMTime(value: 1, timescale: 4), queue: .main) { [weak self] time in
            Task { @MainActor in self?.tick(time.seconds) }
        }
        observe()
        // 「音なし」を選んだ人には、座る間も鳴らさない。時間と言葉はそのまま進む。
        player.volume = ElderVoice.isEnabled ? 1 : 0
        sittingID = ElderRecord.beginSitting()
        player.play()
        #if ELDER_SCENES
        if ElderVoice.isEnabled {
            ElderVoice.logDemoEvent("SIT_BEGIN \(String(format: "%.3f", total))")
            ElderVoice.logDemoEvent("SIT_CLIP elder_bell.m4a 0.000")
            for cue in cues {
                if let url = ElderVoice.url(cue.id) {
                    ElderVoice.logDemoEvent("SIT_CLIP \(url.lastPathComponent) \(String(format: "%.3f", cue.second))")
                }
            }
            ElderVoice.logDemoEvent("SIT_CLIP elder_bell.m4a \(String(format: "%.3f", total))")
        }
        #endif
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        UIApplication.shared.isIdleTimerDisabled = true
        phase = .running
        announce()
        startActivity()
    }

    private static func place(_ name: String, at second: Double, in track: AVMutableCompositionTrack) async {
        guard let url = Bundle.main.url(forResource: name, withExtension: "m4a") else { return }
        await place(url, at: second, in: track)
    }

    private static func place(_ url: URL, at second: Double, in track: AVMutableCompositionTrack) async {
        let asset = AVURLAsset(url: url)
        guard let source = try? await asset.loadTracks(withMediaType: .audio).first,
              let range = try? await source.load(.timeRange) else { return }
        let at = CMTime(seconds: second, preferredTimescale: 600)
        // 前の音の終わりより後ろに置くと、その間は音のない区間になる。
        try? track.insertTimeRange(range, of: source, at: at)
    }

    private func tick(_ seconds: Double) {
        guard phase == .running, seconds.isFinite else { return }
        elapsed = min(total, max(elapsed, seconds))
        let current = cues.last { $0.second <= seconds }?.id
        if current != lineID {
            lineID = current
            if let current, UIAccessibility.isVoiceOverRunning, ElderVoice.url(current) == nil {
                UIAccessibility.post(notification: .announcement, argument: ElderScript.text(current))
            }
        }
        if seconds >= total { finish() }
    }

    private func observe() {
        NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)
            .receive(on: DispatchQueue.main)
            .sink { [weak self] note in
                guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                      let type = AVAudioSession.InterruptionType(rawValue: raw) else { return }
                Task { @MainActor in
                    // 電話が来たら止まり、終わったら同じ所から続ける。
                    if type == .began { self?.pause() } else { self?.resume() }
                }
            }
            .store(in: &signals)
        let center = MPRemoteCommandCenter.shared()
        commands = [
            (center.playCommand, center.playCommand.addTarget { [weak self] _ in Task { @MainActor in self?.resume() }; return .success }),
            (center.pauseCommand, center.pauseCommand.addTarget { [weak self] _ in Task { @MainActor in self?.pause() }; return .success })
        ]
    }

    func pause() {
        guard phase == .running, !paused else { return }
        player?.pause()
        paused = true
        announce()
        updateActivity()
    }

    func resume() {
        guard phase == .running, paused else { return }
        try? AVAudioSession.sharedInstance().setActive(true)
        player?.play()
        paused = false
        announce()
        updateActivity()
    }

    /// 途中で終える。座った秒はそのまま返す。
    func stop() -> Int {
        let seconds = Int(elapsed)
        #if ELDER_SCENES
        ElderVoice.logDemoEvent("SIT_STOP")
        #endif
        release(silence: true)
        phase = .finished
        return seconds
    }

    private func finish() {
        elapsed = total
        phase = .finished
        // 終わりの鐘は最後まで鳴らす。
        release(silence: false)
    }

    private func release(silence: Bool) {
        if let observer { player?.removeTimeObserver(observer) }
        observer = nil
        if silence { player?.pause(); player = nil }
        signals.removeAll()
        commands.forEach { $0.0.removeTarget($0.1) }
        commands = []
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
        UIApplication.shared.isIdleTimerDisabled = false
        endActivity()
    }

    private func announce() {
        MPNowPlayingInfoCenter.default().nowPlayingInfo = [
            MPMediaItemPropertyTitle: ElderScript.ui("t." + kind),
            MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca"),
            MPMediaItemPropertyPlaybackDuration: total,
            MPNowPlayingInfoPropertyElapsedPlaybackTime: elapsed,
            MPNowPlayingInfoPropertyPlaybackRate: paused ? 0.0 : 1.0
        ]
    }

    // MARK: ロック画面とダイナミックアイランド（歩く時だけ。座る時は目を閉じている）

    private var activityState: ElderPracticeAttributes.ContentState {
        .init(endsAt: Date().addingTimeInterval(total - elapsed), left: paused ? Int(total - elapsed) : nil)
    }

    private func startActivity() {
        guard kind == "walk", ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        let state = activityState
        activity = try? Activity.request(
            attributes: ElderPracticeAttributes(title: ElderScript.ui("t.walk"), line: ElderScript.text("walk.2")),
            content: .init(state: state, staleDate: state.endsAt.addingTimeInterval(60)))
    }

    private func updateActivity() {
        let state = activityState
        guard let activity else { return }
        Task { await activity.update(.init(state: state, staleDate: state.left == nil ? state.endsAt.addingTimeInterval(60) : nil)) }
    }

    private func endActivity() {
        guard let activity else { return }
        self.activity = nil
        Task { await activity.end(nil, dismissalPolicy: .immediate) }
    }
}
