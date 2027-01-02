import AVFoundation
import Combine
import MediaPlayer
import SwiftUI

/// 任意で使える毎日のテーラワーダ実践（三帰依・短い読経/パリッタ・功徳の回向）。
/// すべての文に経典の出典（パーリ語原文・SuttaCentral）を持ち、既存の同じ長老の声で再生する。
struct ElderLiturgy: Decodable, Equatable {
    struct LocalizedText: Decodable, Equatable {
        let ja, en, es, fr, de, ptBR, ko: String

        enum CodingKeys: String, CodingKey {
            case ja, en, es, fr, de, ko
            case ptBR = "pt-BR"
        }

        func value(for lang: String = L10n.lang) -> String {
            switch lang {
            case "ja": return ja
            case "es": return es
            case "fr": return fr
            case "de": return de
            case "pt-BR": return ptBR
            case "ko": return ko
            default: return en
            }
        }
    }

    struct Line: Decodable, Equatable, Identifiable {
        let id: String
        let ref: String
        let face: String
        let pali: String
        let ja, en, es, fr, de, ptBR, ko: String

        enum CodingKeys: String, CodingKey {
            case id, ref, face, pali, ja, en, es, fr, de, ko
            case ptBR = "pt-BR"
        }

        func text(for lang: String = L10n.lang) -> String {
            switch lang {
            case "ja": return ja
            case "es": return es
            case "fr": return fr
            case "de": return de
            case "pt-BR": return ptBR
            case "ko": return ko
            default: return en
            }
        }

        /// バンドル内の既存長老音声ファイル名（拡張子なし）。
        func audioResourceName(for lang: String = L10n.lang) -> String {
            "elder_\(lang)_" + id.replacingOccurrences(of: ".", with: "_")
        }

        func audioURL(for lang: String = L10n.lang, bundle: Bundle = .main) -> URL? {
            bundle.url(forResource: audioResourceName(for: lang), withExtension: "m4a")
        }
    }

    struct Section: Decodable, Equatable, Identifiable {
        let id: String
        let ref: String
        let sourceURLString: String
        let title: LocalizedText
        let sourceLabel: LocalizedText
        let lines: [Line]

        enum CodingKeys: String, CodingKey {
            case id, ref, title, lines
            case sourceURLString = "source_url"
            case sourceLabel = "source_label"
        }

        var sourceURL: URL? { URL(string: sourceURLString) }
    }

    struct Step: Equatable, Identifiable {
        let section: Section
        let line: Line
        let index: Int
        let total: Int
        let isSectionStart: Bool

        var id: String { line.id }
    }

    let sections: [Section]

    static let shared: ElderLiturgy = load()

    static func load(from bundle: Bundle = .main) -> ElderLiturgy {
        guard let url = bundle.url(forResource: "elder-liturgy", withExtension: "json"),
              let data = try? Data(contentsOf: url) else {
            return ElderLiturgy(sections: [])
        }
        return decode(data)
    }

    static func decode(_ data: Data) -> ElderLiturgy {
        (try? JSONDecoder().decode(ElderLiturgy.self, from: data)) ?? ElderLiturgy(sections: [])
    }

    /// 選んだ区分（省略時は三帰依→短い読経→功徳の回向のすべて）を再生順の列にする。
    func steps(sectionID: String? = nil) -> [Step] {
        let picked = sectionID.map { id in sections.filter { $0.id == id } } ?? sections
        let flat: [(Section, Line, Bool)] = picked.flatMap { section in
            section.lines.enumerated().map { offset, line in (section, line, offset == 0) }
        }
        let total = flat.count
        return flat.enumerated().map { index, item in
            Step(section: item.0, line: item.1, index: index, total: total, isSectionStart: item.2)
        }
    }

    var allLines: [Line] { sections.flatMap(\.lines) }

    /// この言語の全節に既存長老のバンドル音声（m4a）がそろっているか。
    func hasBundledAudio(for lang: String = L10n.lang, bundle: Bundle = .main) -> Bool {
        !allLines.isEmpty && allLines.allSatisfy { $0.audioURL(for: lang, bundle: bundle) != nil }
    }

    // MARK: 7言語UI文言

    static var title: String {
        L10n.t6(
            ko: "매일의 삼귀의·독경·회향",
            ja: "毎日の読経と回向",
            en: "Daily Theravada Chanting",
            es: "Recitación diaria Theravāda",
            fr: "Récitation quotidienne Theravāda",
            de: "Tägliche Theravāda-Rezitation",
            ptBR: "Recitação diária Theravāda"
        )
    }

    static var subtitle: String {
        L10n.t6(
            ko: "원할 때만 함께합니다. 삼귀의, 자애경, 공덕 회향을 노스님의 목소리로 듣습니다. 언제든 멈출 수 있습니다.",
            ja: "使いたいときだけ開く、任意の実践です。三帰依、短い読経、功徳の回向を、いつもの長老の声で聴けます。いつでも止められます。",
            en: "Optional practice. Three Refuges, short Mettā Paritta chanting, and Dedication of Merit in the elder’s voice. You can stop at any time.",
            es: "Práctica opcional. Tres refugios, recitación breve de Mettā Paritta y dedicación de méritos con la voz del anciano. Puedes detenerla en cualquier momento.",
            fr: "Pratique facultative. Trois refuges, courte récitation du Mettā Paritta et partage des mérites avec la voix de l’ancien. Tu peux arrêter à tout moment.",
            de: "Freiwillige Praxis. Drei Zufluchten, kurzes Mettā-Paritta und Widmung der Verdienste mit der Stimme des Ältesten. Du kannst jederzeit abbrechen.",
            ptBR: "Prática opcional. Três refúgios, recitação breve do Mettā Paritta e dedicação de méritos na voz do ancião. Você pode parar a qualquer momento."
        )
    }

    static var playAllTitle: String {
        L10n.t6(
            ko: "처음부터 끝까지 듣기",
            ja: "最初から最後まで聴く",
            en: "Play from start to finish",
            es: "Escuchar de principio a fin",
            fr: "Écouter du début à la fin",
            de: "Von Anfang bis Ende hören",
            ptBR: "Ouvir do início ao fim"
        )
    }

    static var pauseTitle: String {
        L10n.t6(ko: "잠시 멈추기", ja: "とめる", en: "Pause", es: "Pausar", fr: "Pause", de: "Pause", ptBR: "Pausar")
    }

    static var resumeTitle: String {
        L10n.t6(ko: "계속하기", ja: "つづける", en: "Resume", es: "Continuar", fr: "Reprendre", de: "Weiter", ptBR: "Continuar")
    }

    static var stopTitle: String {
        L10n.t6(ko: "그만두기", ja: "やめる", en: "End", es: "Terminar", fr: "Arrêter", de: "Beenden", ptBR: "Encerrar")
    }

    static var pausedNote: String {
        L10n.t6(ko: "일시정지 중", ja: "一時停止しています", en: "Paused", es: "En pausa", fr: "En pause", de: "Pausiert", ptBR: "Em pausa")
    }

    static var sourceLinkTitle: String {
        L10n.t6(ko: "경전 원문 보기", ja: "経典の出典を開く", en: "Open scripture source", es: "Abrir fuente del sutta", fr: "Ouvrir la source du sutta", de: "Lehrrede öffnen", ptBR: "Abrir fonte do sutta")
    }

    static var doneTitle: String {
        L10n.t6(ko: "마쳤습니다", ja: "おわりました", en: "Complete", es: "Terminado", fr: "Terminé", de: "Beendet", ptBR: "Concluído")
    }

    static var doneText: String {
        L10n.t6(
            ko: "오늘의 삼귀의와 독경, 회향을 마쳤습니다. 이제 휴대폰을 내려놓고 고요히 머물러도 좋습니다.",
            ja: "今日の読経と回向を終えました。このまま画面を閉じて、静かに過ごしても大丈夫です。",
            en: "You have finished today’s chanting and dedication. You may put the phone down now.",
            es: "Has terminado la recitación y la dedicación de hoy. Ahora puedes dejar el teléfono.",
            fr: "Tu as terminé la récitation et le partage d’aujourd’hui. Tu peux poser le téléphone.",
            de: "Du hast die heutige Rezitation und Widmung beendet. Du kannst das Telefon jetzt weglegen.",
            ptBR: "Você concluiu a recitação e a dedicação de hoje. Agora pode pousar o telefone."
        )
    }

    static var homeTitle: String {
        L10n.t6(ko: "홈으로", ja: "ホームへ", en: "Home", es: "Inicio", fr: "Accueil", de: "Start", ptBR: "Início")
    }

    static func stepCountLabel(_ count: Int) -> String {
        L10n.t6(
            ko: "\(count)절",
            ja: "\(count)節",
            en: "\(count) verses",
            es: "\(count) versos",
            fr: "\(count) stances",
            de: "\(count) Verse",
            ptBR: "\(count) versos"
        )
    }
}

/// 三帰依・読経・回向の連続再生機。
/// 既存の同じ長老の声（m4a）だけを順に再生し、端末の読み上げ音声には落とさない。
/// どの瞬間でも一時停止・即時中止でき、ロック画面からの操作と着信割り込みにも対応する。
@MainActor
final class ElderLiturgyPlayer: NSObject, ObservableObject, AVAudioPlayerDelegate {
    enum State: Equatable { case idle, playing, paused, finished, stopped }

    @Published private(set) var steps: [ElderLiturgy.Step] = []
    @Published private(set) var currentIndex = 0
    @Published private(set) var state: State = .idle
    @Published private(set) var lineProgress = 0.0

    private enum PendingStep { case startCurrent, advanceNext, finishBell }

    private var player: AVAudioPlayer?
    private var bellPlayer: AVAudioPlayer?
    private var playToken = UUID()
    private var pendingTask: Task<Void, Never>?
    private var pendingKind: PendingStep?
    private var pausedPending: PendingStep?
    private var signals: Set<AnyCancellable> = []
    private var commands: [(MPRemoteCommand, Any)] = []

    var currentStep: ElderLiturgy.Step? {
        steps.indices.contains(currentIndex) ? steps[currentIndex] : nil
    }

    var overallProgress: Double {
        guard !steps.isEmpty else { return 0 }
        let base = Double(currentIndex) + max(0, min(1, lineProgress))
        return max(0, min(1, base / Double(steps.count)))
    }

    func start(steps: [ElderLiturgy.Step]) {
        stop()
        guard !steps.isEmpty else { return }
        ElderVoice.shared.hush()
        self.steps = steps
        currentIndex = 0
        lineProgress = 0
        pendingKind = nil
        pausedPending = nil
        state = .playing
        installSystemControls()
        playCurrent(withSectionBell: false)
    }

    func togglePause() {
        switch state {
        case .playing: pause()
        case .paused: resume()
        default: break
        }
    }

    func pause() {
        guard state == .playing else { return }
        state = .paused
        bellPlayer?.stop()
        bellPlayer = nil
        if let player, player.isPlaying {
            player.pause()
        } else if let kind = pendingKind {
            pendingTask?.cancel()
            pendingTask = nil
            pendingKind = nil
            pausedPending = kind
        }
        updateNowPlaying(rate: 0.0)
    }

    func resume() {
        guard state == .paused else { return }
        state = .playing
        configureAudioSession()
        if let pending = pausedPending {
            pausedPending = nil
            switch pending {
            case .startCurrent:
                playCurrent(withSectionBell: false)
            case .advanceNext:
                advanceFrom(index: currentIndex)
            case .finishBell:
                completePlayback()
            }
        } else if let player {
            player.play()
            updateNowPlaying(rate: 1.0)
        } else {
            playCurrent(withSectionBell: false)
        }
    }

    /// いつでも即座に音声を止め、制御とタイマーを解放する。
    func stop() {
        playToken = UUID()
        pendingTask?.cancel()
        pendingTask = nil
        pendingKind = nil
        pausedPending = nil
        player?.stop()
        player = nil
        bellPlayer?.stop()
        bellPlayer = nil
        lineProgress = 0
        teardownSystemControls()
        if state != .idle {
            state = .stopped
        }
    }

    private func playCurrent(withSectionBell: Bool) {
        guard state == .playing, let step = currentStep else { return }
        let token = UUID()
        playToken = token
        lineProgress = 0
        configureAudioSession()

        let startLine: () -> Void = { [weak self] in
            guard let self, self.playToken == token, self.state == .playing else { return }
            self.updateNowPlaying(rate: 1.0)
            if let url = step.line.audioURL(), let sound = try? AVAudioPlayer(contentsOf: url) {
                sound.delegate = self
                // 「音なし」を選んだ人には鳴らさず、文字だけを静かに進める。別音声は使わない。
                sound.volume = ElderVoice.isEnabled ? 1 : 0
                self.player = sound
                sound.play()
            } else {
                // 万一バンドル音声が読めない場合も端末読み上げには落とさず、読む時間だけ文字を表示して進める。
                let waitSeconds = ElderVoice.reading(step.line.text())
                self.scheduleAdvance(after: waitSeconds, token: token)
            }
        }

        if withSectionBell, let bellURL = Bundle.main.url(forResource: "elder_bell", withExtension: "m4a"),
           let bell = try? AVAudioPlayer(contentsOf: bellURL) {
            bell.volume = ElderVoice.isEnabled ? 0.35 : 0
            bellPlayer = bell
            bell.play()
            pendingTask?.cancel()
            pendingKind = .startCurrent
            pendingTask = Task { @MainActor [weak self] in
                try? await Task.sleep(nanoseconds: 1_200_000_000)
                guard !Task.isCancelled, let self, self.playToken == token, self.state == .playing else { return }
                self.pendingTask = nil
                self.pendingKind = nil
                startLine()
            }
        } else {
            startLine()
        }
    }

    private func scheduleAdvance(after seconds: Double, token: UUID) {
        pendingTask?.cancel()
        pendingKind = .advanceNext
        pendingTask = Task { @MainActor [weak self] in
            try? await Task.sleep(nanoseconds: UInt64(max(0.1, seconds) * 1_000_000_000))
            guard !Task.isCancelled, let self, self.playToken == token, self.state == .playing else { return }
            self.pendingTask = nil
            self.pendingKind = nil
            self.advanceFrom(index: self.currentIndex)
        }
    }

    private func advanceFrom(index: Int) {
        guard state == .playing else { return }
        let nextIndex = index + 1
        if steps.indices.contains(nextIndex) {
            let nextStep = steps[nextIndex]
            currentIndex = nextIndex
            playCurrent(withSectionBell: nextStep.isSectionStart)
        } else {
            finishPlayback()
        }
    }

    private func finishPlayback() {
        let token = UUID()
        playToken = token
        pendingTask?.cancel()
        pendingTask = nil
        pendingKind = nil
        player?.stop()
        player = nil
        lineProgress = 1.0
        if ElderVoice.isEnabled, let bellURL = Bundle.main.url(forResource: "elder_bell", withExtension: "m4a"),
           let bell = try? AVAudioPlayer(contentsOf: bellURL) {
            bell.volume = 0.6
            bellPlayer = bell
            bell.play()
            pendingKind = .finishBell
            pendingTask = Task { @MainActor [weak self] in
                try? await Task.sleep(nanoseconds: 1_200_000_000)
                guard !Task.isCancelled, let self, self.playToken == token, self.state == .playing else { return }
                self.pendingTask = nil
                self.pendingKind = nil
                self.completePlayback()
            }
        } else {
            completePlayback()
        }
    }

    private func completePlayback() {
        playToken = UUID()
        pendingTask?.cancel()
        pendingTask = nil
        pendingKind = nil
        pausedPending = nil
        player?.stop()
        player = nil
        bellPlayer?.stop()
        bellPlayer = nil
        lineProgress = 1.0
        teardownSystemControls()
        state = .finished
    }

    nonisolated func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor [weak self] in
            guard let self, self.player === player, self.state == .playing else { return }
            self.player = nil
            self.lineProgress = 1.0
            let token = self.playToken
            // 次の文までひと呼吸おく。途中で「やめる」が押されれば即座に打ち切る。
            self.scheduleAdvance(after: 0.85, token: token)
        }
    }

    private func configureAudioSession() {
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.playback, mode: .spokenAudio)
        try? session.setActive(true)
    }

    private func installSystemControls() {
        teardownSystemControls()
        let center = MPRemoteCommandCenter.shared()
        commands = [
            (center.togglePlayPauseCommand, center.togglePlayPauseCommand.addTarget { @Sendable [weak self] _ in
                Task { @MainActor in self?.togglePause() }; return .success
            }),
            (center.playCommand, center.playCommand.addTarget { @Sendable [weak self] _ in
                Task { @MainActor in self?.resume() }; return .success
            }),
            (center.pauseCommand, center.pauseCommand.addTarget { @Sendable [weak self] _ in
                Task { @MainActor in self?.pause() }; return .success
            })
        ]
        Timer.publish(every: 0.25, on: .main, in: .common).autoconnect().sink { [weak self] _ in
            Task { @MainActor in self?.tickProgress() }
        }.store(in: &signals)
        NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification).sink { [weak self] note in
            guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                  let type = AVAudioSession.InterruptionType(rawValue: raw),
                  type == .began else { return }
            Task { @MainActor in self?.pause() }
        }.store(in: &signals)
    }

    private func teardownSystemControls() {
        signals.removeAll()
        commands.forEach { $0.0.removeTarget($0.1) }
        commands = []
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
    }

    private func tickProgress() {
        guard state == .playing, let player, player.duration > 0 else { return }
        lineProgress = max(0, min(1, player.currentTime / player.duration))
    }

    private func updateNowPlaying(rate: Double) {
        guard let step = currentStep else { return }
        MPNowPlayingInfoCenter.default().nowPlayingInfo = [
            MPMediaItemPropertyTitle: step.section.title.value(),
            MPMediaItemPropertyArtist: L10n.t("アニッチャ", "Anicca", ko: "아니짜"),
            MPNowPlayingInfoPropertyPlaybackRate: rate
        ]
    }
}

/// 毎日のテーラワーダ実践（任意）。一覧から全体または各区分を選び、いつでも中止できる。
struct ElderLiturgyView: View {
    let liturgy: ElderLiturgy
    let onDone: () -> Void
    @State private var activeSteps: [ElderLiturgy.Step]?
    @State private var completedSections: [ElderLiturgy.Section]?

    init(liturgy: ElderLiturgy = .shared, onDone: @escaping () -> Void) {
        self.liturgy = liturgy
        self.onDone = onDone
    }

    var body: some View {
        if let completedSections {
            ElderLiturgyDoneView(sections: completedSections, onDone: onDone)
        } else if let activeSteps {
            ElderLiturgySessionView(
                steps: activeSteps,
                onEnd: {
                    self.activeSteps = nil
                },
                onFinish: {
                    let uniqueIDs = Set(activeSteps.map { $0.section.id })
                    let finished = liturgy.sections.filter { uniqueIDs.contains($0.id) }
                    self.activeSteps = nil
                    self.completedSections = finished
                }
            )
        } else {
            ElderPanel(title: ElderLiturgy.title, text: ElderLiturgy.subtitle, face: "blink") {
                ForEach(liturgy.sections) { section in
                    VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
                        Button {
                            activeSteps = liturgy.steps(sectionID: section.id)
                        } label: {
                            HStack(spacing: AstryxTokens.space.s2) {
                                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                                    Text(section.title.value())
                                        .font(ElderFont.label)
                                        .foregroundStyle(ElderInk.words)
                                        .multilineTextAlignment(.leading)
                                    Text(section.sourceLabel.value())
                                        .font(ElderFont.small)
                                        .foregroundStyle(ElderInk.soft)
                                        .multilineTextAlignment(.leading)
                                }
                                Spacer()
                                Text(ElderLiturgy.stepCountLabel(section.lines.count))
                                    .font(ElderFont.small)
                                    .foregroundStyle(ElderInk.soft)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                        }
                        .buttonStyle(ElderButtonStyle(faint: true))
                        .accessibilityIdentifier("elder-liturgy-section-" + section.id)

                        if let url = section.sourceURL {
                            Link(destination: url) {
                                Text(ElderLiturgy.sourceLinkTitle + " (" + section.ref + ")")
                                    .font(ElderFont.small)
                                    .foregroundStyle(ElderInk.soft)
                                    .underline()
                            }
                            .padding(.horizontal, AstryxTokens.space.s2)
                            .accessibilityIdentifier("elder-liturgy-source-" + section.id)
                        }
                    }
                }
            } footer: {
                Button(ElderLiturgy.playAllTitle) {
                    activeSteps = liturgy.steps()
                }
                .buttonStyle(ElderButtonStyle())
                .accessibilityIdentifier("elder-liturgy-play-all")
                Button(ui("close"), action: onDone)
                    .buttonStyle(ElderButtonStyle(quiet: true))
                    .accessibilityIdentifier("elder-liturgy-close")
            }
        }
    }
}

/// 再生画面。現在の文・パーリ語原文・経典出典を表示し、下にいつも［とめる］と［やめる］を置く。
struct ElderLiturgySessionView: View {
    let steps: [ElderLiturgy.Step]
    let onEnd: () -> Void
    let onFinish: () -> Void
    @StateObject private var player = ElderLiturgyPlayer()

    private var current: ElderLiturgy.Step? { player.currentStep ?? steps.first }

    private var noteText: String {
        guard let step = current else { return "" }
        let counter = "\(step.index + 1) / \(step.total)"
        let status = player.state == .paused ? " · \(ElderLiturgy.pausedNote)" : ""
        return "\(step.line.pali)\n\(step.line.ref) · \(counter)\(status)"
    }

    var body: some View {
        ElderStage(
            scene: .now,
            face: current?.line.face ?? "blink",
            text: current?.line.text() ?? "",
            note: noteText,
            tag: current?.section.title.value(),
            ring: player.overallProgress,
            speaker: false
        ) {
            EmptyView()
        } footer: {
            HStack(spacing: AstryxTokens.space.s3) {
                Button(player.state == .paused ? ElderLiturgy.resumeTitle : ElderLiturgy.pauseTitle) {
                    player.togglePause()
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("elder-liturgy-pause")

                Button(ElderLiturgy.stopTitle) {
                    player.stop()
                    onEnd()
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("elder-liturgy-stop")
            }
        }
        .onAppear { player.start(steps: steps) }
        .onDisappear { player.stop() }
        .onChange(of: player.state) { state in
            guard state == .finished else { return }
            ElderRecord.practised(.sermon, as: "liturgy")
            onFinish()
        }
    }
}

/// 最後まで聴き終えた画面。自動再生はせず、出典を残して静かに閉じられる。
private struct ElderLiturgyDoneView: View {
    let sections: [ElderLiturgy.Section]
    let onDone: () -> Void

    var body: some View {
        ElderPanel(title: ElderLiturgy.doneTitle, text: ElderLiturgy.doneText, face: "happy") {
            ForEach(sections) { section in
                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                    ElderCard(title: section.title.value(), detail: section.sourceLabel.value())
                    if let url = section.sourceURL {
                        Link(destination: url) {
                            Text(ElderLiturgy.sourceLinkTitle + " (" + section.ref + ")")
                                .font(ElderFont.small)
                                .foregroundStyle(ElderInk.soft)
                                .underline()
                        }
                        .padding(.horizontal, AstryxTokens.space.s2)
                        .accessibilityIdentifier("elder-liturgy-done-source-" + section.id)
                    }
                }
            }
        } footer: {
            Button(ElderLiturgy.homeTitle, action: onDone)
                .buttonStyle(ElderButtonStyle())
                .accessibilityIdentifier("elder-liturgy-done")
        }
    }
}
