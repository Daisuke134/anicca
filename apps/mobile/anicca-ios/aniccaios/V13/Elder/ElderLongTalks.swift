import AVFoundation
import Combine
import MediaPlayer
import SwiftUI

/// 長い説法。1話が3分から6分。歩きながら、画面を消して聞ける。声は日本語と英語だけにある。
struct ElderLongTalk: Decodable, Equatable {
    struct Line: Decodable, Equatable {
        let at: Double
        let text: String
        /// この言葉のあと、少し黙る。
        let quiet: Bool
    }

    let id: String
    let title: String
    let seconds: Double
    let lines: [Line]

    static let all: [ElderLongTalk] = {
        guard let url = Bundle.main.url(forResource: "long_talks_" + L10n.lang, withExtension: "json"),
              let data = try? Data(contentsOf: url) else { return [] }
        return (try? JSONDecoder().decode([ElderLongTalk].self, from: data)) ?? []
    }()

    static var title: String { L10n.t("長い説法", "Long talks") }

    var audio: URL? { Bundle.main.url(forResource: "long_\(L10n.lang)_\(id)", withExtension: "m4a") }
    var minutes: Int { max(1, Int((seconds / 60).rounded())) }

    /// いまの時刻に話している文。
    func line(at second: Double) -> Line? { lines.last { $0.at <= second + 0.15 } ?? lines.first }
}

/// 長い話を1本の音で流す。画面を消しても、最後まで続く。
@MainActor
final class ElderLongPlayer: NSObject, ObservableObject, AVAudioPlayerDelegate {
    @Published private(set) var now = 0.0
    @Published private(set) var playing = false
    @Published private(set) var ended = false

    private var player: AVAudioPlayer?
    private var signals: Set<AnyCancellable> = []
    private var commands: [(MPRemoteCommand, Any)] = []

    func start(_ talk: ElderLongTalk) {
        guard player == nil, let url = talk.audio, let sound = try? AVAudioPlayer(contentsOf: url) else { return }
        ElderVoice.shared.hush()
        sound.delegate = self
        // 「音なし」を選んだ人には鳴らさない。言葉はそのまま進む。
        sound.volume = ElderVoice.isEnabled ? 1 : 0
        player = sound
        let center = MPRemoteCommandCenter.shared()
        commands = [center.togglePlayPauseCommand, center.playCommand, center.pauseCommand].map { command in
            (command, command.addTarget { @Sendable [weak self] _ in Task { @MainActor in self?.toggle() }; return .success })
        }
        Timer.publish(every: 0.25, on: .main, in: .common).autoconnect().sink { [weak self] _ in
            Task { @MainActor in self?.tick() }
        }.store(in: &signals)
        // 電話が来たら止まる。本人が［つづける］で、同じ所から聞く。
        NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification).sink { [weak self] _ in
            Task { @MainActor in self?.tick() }
        }.store(in: &signals)
        play()
        MPNowPlayingInfoCenter.default().nowPlayingInfo = [
            MPMediaItemPropertyTitle: talk.title, MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca"),
            MPMediaItemPropertyPlaybackDuration: sound.duration, MPNowPlayingInfoPropertyPlaybackRate: 1.0]
    }

    func toggle() {
        guard let player, !ended else { return }
        if player.isPlaying { player.pause() } else { play() }
        tick()
        MPNowPlayingInfoCenter.default().nowPlayingInfo?[MPNowPlayingInfoPropertyElapsedPlaybackTime] = player.currentTime
        MPNowPlayingInfoCenter.default().nowPlayingInfo?[MPNowPlayingInfoPropertyPlaybackRate] = player.isPlaying ? 1.0 : 0.0
    }

    func stop() {
        player?.stop()
        player = nil
        playing = false
        signals = []
        commands.forEach { $0.0.removeTarget($0.1) }
        commands = []
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
    }

    private func play() {
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.playback, mode: .spokenAudio)
        try? session.setActive(true)
        player?.play()
        tick()
    }

    private func tick() {
        guard let player else { return }
        if playing != player.isPlaying { playing = player.isPlaying }
        if player.isPlaying || player.currentTime > 0 { now = player.currentTime }
    }

    nonisolated func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor in
            guard flag, self.player != nil else { return }
            self.ended = true
        }
    }
}

/// メニューの「長い説法」。選ぶと、そのまま話し始める。終わるか［やめる］で、ここへもどる。
struct ElderLongTalksView: View {
    let onDone: () -> Void
    @State private var talk: ElderLongTalk?

    var body: some View {
        if let talk {
            ElderLongTalkView(talk: talk) { self.talk = nil }
        } else {
            ElderPanel(title: ElderLongTalk.title) {
                ForEach(ElderLongTalk.all, id: \.id) { talk in
                    Button { self.talk = talk } label: {
                        HStack(spacing: AstryxTokens.space.s2) {
                            Text(talk.title).multilineTextAlignment(.leading)
                            Spacer()
                            Text("\(talk.minutes)\(L10n.t("分", " min"))").font(ElderFont.small).foregroundStyle(ElderInk.soft)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .buttonStyle(ElderButtonStyle(faint: true))
                    .accessibilityIdentifier("elder-long-" + talk.id)
                }
            } footer: {
                Button(L10n.t("ホームへ", "Home"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-long-home")
            }
        }
    }
}

/// 話している間。長老は輪の中にいて、輪が進む。下にはいつも［とめる］と［やめる］。
private struct ElderLongTalkView: View {
    let talk: ElderLongTalk
    let onEnd: () -> Void
    @StateObject private var player = ElderLongPlayer()

    private var left: String {
        let seconds = max(0, Int(talk.seconds - player.now))
        let clock = String(format: "%d:%02d", seconds / 60, seconds % 60)
        guard talk.line(at: player.now)?.quiet == true else { return clock }
        return clock + "  " + L10n.t("ここで、少し黙る", "A little silence here")
    }

    var body: some View {
        ElderStage(scene: talk.id == "night" ? .night : .now, face: "blink", text: talk.line(at: player.now)?.text ?? talk.title,
                   note: left, ring: player.now / max(1, talk.seconds), speaker: false) {
            EmptyView()
        } footer: {
            HStack(spacing: AstryxTokens.space.s3) {
                Button(player.playing ? L10n.t("とめる", "Pause") : L10n.t("つづける", "Go on")) { player.toggle() }
                    .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-long-pause")
                Button(L10n.t("やめる", "End"), action: onEnd)
                    .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-long-end")
            }
        }
        .onAppear { player.start(talk) }
        .onDisappear { player.stop() }
        .onChange(of: player.ended) { ended in
            guard ended else { return }
            ElderRecord.practised(.sermon)
            onEnd()
        }
    }
}
