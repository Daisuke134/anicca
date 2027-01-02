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
    /// AI生成説法の連続音声（Qwen3-TTS・同一長老の声）を再生中かどうか。
    private var playingPlanAudio = false
    private var chime: AVAudioPlayer?
    /// しずくの音。鳴っている鐘を切らないように、別に持つ。
    private var droplet: AVAudioPlayer?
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
        max(3, 1.6 + Double(text.count) * ((L10n.lang == "ja" || L10n.lang == "ko") ? 0.15 : 0.07))
    }

    /// 個別の説法はメモリだけで再生する。
    func playPlanAudio(_ data: Data) {
        guard Self.isEnabled, !UIAccessibility.isVoiceOverRunning,
              let sound = try? AVAudioPlayer(data: data) else { return }
        hush()
        start(sound)
        guard sound.isPlaying else { return }
        player = sound
        playingPlanAudio = true
        speaking = true
    }

    /// 字幕が先に終わっても、ひと続きの説法を次の戒で切らない。
    func waitForPlanAudio() async {
        while !Task.isCancelled, playingPlanAudio, let sound = player, sound.isPlaying {
            try? await Task.sleep(nanoseconds: 100_000_000)
        }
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
        let text = text ?? ElderScript.text(id)
        if UIAccessibility.isVoiceOverRunning {
            hush()
            lineID = id
            UIAccessibility.post(notification: .announcement, argument: text)
            return Self.reading(text) + 2
        }
        guard Self.isEnabled else {
            hush()
            lineID = id
            return Self.reading(text) + 0.6
        }
        guard let url = Self.url(id), let sound = try? AVAudioPlayer(contentsOf: url) else {
            // バンドル音声がない動的台本（plan.*）は、サーバー生成の長老音声が再生中なら止めずに続ける。
            // 音声がまだ届いていなければ字だけを表示し、端末読み上げ等の別音声は絶対に鳴らさない。
            if !(playingPlanAudio && id.hasPrefix("plan.")) {
                hush()
            }
            lineID = id
            return Self.reading(text) + 0.6
        }
        hush()
        lineID = id
        player = sound
        playingPlanAudio = false
        start(sound)
        speaking = true
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: UInt64(sound.duration * 1_000_000_000))
            if self?.player === sound { self?.speaking = false }
        }
        return max(sound.duration + 0.9, 2)
    }

    func hush() {
        player?.stop()
        player = nil
        playingPlanAudio = false
        if speaking { speaking = false }
    }

    /// 画面を消しても続ける。`onPress` を渡すと、イヤホンのボタンで呼ばれる。
    var isHolding: Bool { silence?.isPlaying == true }

    func hold(title: String = "", onPress: (() -> Void)? = nil) {
        letGo()
        guard Self.isEnabled, let url = Bundle.main.url(forResource: "elder_drop", withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        if let onPress {
            let center = MPRemoteCommandCenter.shared()
            commands = [center.togglePlayPauseCommand, center.playCommand, center.pauseCommand].map { command in
                // iOS が別の糸から呼ぶことがあるので、画面の糸に縛らない。
                (command, command.addTarget { @Sendable _ in Task { @MainActor in onPress() }; return .success })
            }
        }
        sound.numberOfLoops = -1
        sound.volume = 0
        silence = sound
        start(sound)
        guard isHolding else { letGo(); return }
        if onPress != nil {
            MPNowPlayingInfoCenter.default().nowPlayingInfo = [
                MPMediaItemPropertyTitle: title, MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca", ko: "아니짜"), MPNowPlayingInfoPropertyPlaybackRate: 1.0]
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

    func bell(soft: Bool = false) {
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        play("elder_bell", volume: soft ? 0.35 : 1)
    }

    /// 自分でたたくワンタップの鐘。声の設定が「なし」でも、たたいた人に音とふるえを返す。
    func tapBell() {
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        guard let url = Bundle.main.url(forResource: "elder_bell", withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        chime = sound
        start(sound)
    }

    /// `inSitting` は、すわる間。音の設定を変えると、ロック画面の時計が消えるので、そのまま重ねる。
    func drop(inSitting: Bool = false) {
        guard Self.isEnabled, let url = Bundle.main.url(forResource: "elder_drop", withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        droplet = sound
        if inSitting { sound.play() } else { start(sound) }
    }

    /// 電話や、ほかのアプリの音声入力のあと。止められていた「音のない音」を、もう一度流す。
    @discardableResult
    func regain() -> Bool {
        guard let silence else { return false }
        start(silence)
        return isHolding
    }

    private func play(_ name: String, volume: Float = 1) {
        guard Self.isEnabled, let url = Bundle.main.url(forResource: name, withExtension: "m4a"),
              let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        sound.volume = volume
        chime = sound
        start(sound)
    }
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
    /// 途中で鳴る鐘の秒。
    let bells: [Double]
    private let before: Int
    private var rung = 0
    /// 「やめるまで」は、終わりの鐘を十二時間先に置く。
    var total: Double { open ? 43_200 : Double(minutes * 60) }
    private var open: Bool { minutes == 0 }

    private var player: AVPlayer?
    private var observer: Any?
    private var signals: Set<AnyCancellable> = []
    private var commands: [(MPRemoteCommand, Any)] = []
    private var activity: Activity<ElderPracticeAttributes>?

    init(_ sit: ElderPath.Sit) {
        kind = sit.kind
        minutes = sit.minutes
        before = sit.before * 60
        // 眠る前に横になる人は、途中の鐘で起こさない。
        bells = sit.kind == "rest" ? [] : ElderPath.sitBells(total: sit.minutes == 0 ? 43_200 : Double(sit.minutes * 60)) { .random(in: 0...1) }
        // はじめの一言は、声がある時だけ、声でも言う。ない時は、字だけが出ている。
        let hint = ElderPath.hint(sit.kind).flatMap { ElderVoice.url($0) == nil ? nil : $0 }
        let cues = ElderPath.cues(kind: sit.kind, minutes: max(1, sit.minutes, sit.guide), lines: ElderScript.lines, length: ElderVoice.length, hint: hint)
        // 続けた時は、もう話さない。「やめるまで」の時は、「もうすぐ鐘が鳴る」と言わない。
        self.cues = sit.more ? [] : sit.minutes == 0 ? cues.filter { $0.id != "sit.soon" } : cues
    }

    func begin() async {
        guard phase == .preparing, player == nil else { return }
        ElderVoice.shared.hush()
        let composition = AVMutableComposition()
        // 鐘の余韻に声が重なるので、鐘と声は別の線に置く。
        guard let chimes = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid),
              let track = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid) else { return }
        for cue in cues {
            guard let url = ElderVoice.url(cue.id) else { continue }
            await Self.place(url, at: cue.second, in: track)
        }
        if let url = Bundle.main.url(forResource: "elder_bell", withExtension: "m4a") {
            let bell = AVURLAsset(url: url)
            if let source = try? await bell.loadTracks(withMediaType: .audio).first, let range = try? await source.load(.timeRange) {
                for second in [0] + bells + [total] {
                    try? chimes.insertTimeRange(range, of: source, at: CMTime(seconds: second, preferredTimescale: 600))
                }
            }
        }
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
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        UIApplication.shared.isIdleTimerDisabled = true
        phase = .running
        announce()
        startActivity()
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
        // 音を消した人にも、鐘がふるえで分かる。
        while rung < bells.count, bells[rung] <= seconds {
            rung += 1
            UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        }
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
                    // 電話が来たら止まる。終わっても、「続ける」を押すまで待つ。
                    if type == .began { self?.pause() }
                }
            }
            .store(in: &signals)
        let center = MPRemoteCommandCenter.shared()
        commands = [
            (center.playCommand, center.playCommand.addTarget { @Sendable [weak self] _ in Task { @MainActor in self?.resume() }; return .success }),
            (center.pauseCommand, center.pauseCommand.addTarget { @Sendable [weak self] _ in Task { @MainActor in self?.pause() }; return .success })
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

    // 鐘と同じ再生時間軸。画面の更新を待たず、休止中の実時間も加えない。
    private var lastResponseTime = 0.0

    func responseTime() -> Double {
        let current = player?.currentTime().seconds ?? elapsed
        lastResponseTime = min(total, max(lastResponseTime, elapsed, current.isFinite ? current : elapsed))
        return lastResponseTime
    }

    /// 途中で終える。座った秒はそのまま返す。
    func stop() -> Int {
        elapsed = responseTime()
        let seconds = Int(elapsed)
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
        var info: [String: Any] = [
            MPMediaItemPropertyTitle: ElderScript.ui("t." + kind),
            MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca", ko: "아니짜"),
            MPNowPlayingInfoPropertyElapsedPlaybackTime: elapsed,
            MPNowPlayingInfoPropertyPlaybackRate: paused ? 0.0 : 1.0
        ]
        if !open { info[MPMediaItemPropertyPlaybackDuration] = total }
        MPNowPlayingInfoCenter.default().nowPlayingInfo = info
    }

    // MARK: ロック画面とダイナミックアイランド（歩く時だけ。座る時は目を閉じている）

    private var activityState: ElderPracticeAttributes.ContentState {
        .init(endsAt: Date().addingTimeInterval(total - elapsed), left: paused ? Int(open ? Double(before) + elapsed : total - elapsed) : nil,
              since: open ? Date().addingTimeInterval(-elapsed - Double(before)) : nil)
    }

    private func startActivity() {
        guard kind == "walk", ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        let state = activityState
        activity = try? Activity.request(
            attributes: ElderPracticeAttributes(title: ElderScript.ui("t.walk"), line: ElderScript.ui("walk.island"), stop: ElderScript.ui("walk.stop")),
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
