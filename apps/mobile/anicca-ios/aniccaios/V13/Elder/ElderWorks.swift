import AVFoundation
import Mixpanel
import QuartzCore
import SwiftUI

/// 音のワーク。`notice` は心がそれたと気づいたら押す。`beat` は五秒ごとの音に合わせて押す。どちらも目を開けたまま。
@MainActor
struct ElderWorkView: View {
    private enum Phase { case intro, running, done }

    let plan: ElderPath.Sit
    @ObservedObject var record: ElderRecord
    let onDone: (_ practised: Bool) -> Void
    @Environment(\.scenePhase) private var scenePhase
    @State private var phase = Phase.intro
    @State private var begun = 0.0
    @State private var elapsed = 0.0
    @State private var said = ""
    @State private var notices = ElderNotices()
    @State private var beats = ElderBeats()
    /// 鳴らし終えた音の数。
    @State private var rung = 0
    @State private var practised = false
    /// 合図の時刻と、鐘か声かは、くじで決めて比べる。
    @State private var learned = false
    @State private var voice = false

    private var listens: Bool { plan.kind == "beat" }
    private var total: Double { Double(plan.minutes * 60) }
    private var marks: [ElderBeats.Mark] { beats.marks(rung) }
    private var endLine: String {
        guard listens else { return "work.returned" }
        return marks.allSatisfy { $0 == .now } ? "work.here" : "work.late"
    }

    var body: some View {
        switch phase {
        case .intro:
            ElderStage(face: "happy", text: ElderScript.text("work." + plan.kind)) {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(ui("begin")) { begin() }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-begin")
                    Button(ui("notnow")) { onDone(false) }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-work-later")
                }
            }
            .task { ElderVoice.shared.say("work." + plan.kind) }
        case .running:
            ElderStage(face: "happy", text: said.isEmpty ? ui("t." + plan.kind) : said, note: remaining,
                       ring: elapsed / total, speaker: false) {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(action: tap) {
                        Text(ui(listens ? "tap" : "aware")).frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch * 2)
                    }
                    .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-tap")
                    Button(ui("stop")) { finish() }.buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-work-stop")
                }
            }
            .task { await run() }
            .onChange(of: scenePhase) { if $0 == .background { finish() } }
            .onDisappear { if phase == .running { finish() } }
        case .done:
            ElderPanel(title: ui(listens ? "mindpath" : "returned"), text: ElderScript.text(endLine)) {
                if listens { path } else {
                    ElderCard(title: ui("own"), detail: "\(notices.own)")
                    ElderCard(title: ui(voice ? "byvoice" : "bybell"), detail: "\(notices.called)")
                }
            } footer: {
                Button(ui("next")) { onDone(practised) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-done")
            }
            .task {
                try? await Task.sleep(nanoseconds: 3_000_000_000)   // 終わりの鐘の余韻を待つ
                if !Task.isCancelled { ElderVoice.shared.say(endLine) }
            }
        }
    }

    private var remaining: String {
        let left = max(0, Int((total - elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    /// 音ひとつが、丸ひとつ。点数は付けない。
    private var path: some View {
        VStack(spacing: AstryxTokens.space.s4) {
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 18), spacing: AstryxTokens.space.s2)], spacing: AstryxTokens.space.s2) {
                ForEach(Array(marks.enumerated()), id: \.offset) { dot($0.element) }
            }
            VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
                ForEach([("ontime", ElderBeats.Mark.now), ("late", .late), ("missed", .missed)], id: \.0) { name, mark in
                    HStack(spacing: AstryxTokens.space.s2) {
                        dot(mark)
                        Text("\(ui(name)) \(marks.filter { $0 == mark }.count)").font(ElderFont.label)
                    }
                }
            }
        }
        .accessibilityElement(children: .combine)
    }

    private func dot(_ mark: ElderBeats.Mark) -> some View {
        Circle().fill(mark == .now ? ElderInk.lamp : .clear)
            .overlay { Circle().strokeBorder(mark == .missed ? ElderInk.soft : ElderInk.lamp, lineWidth: 3) }
            .frame(width: 18, height: 18)
    }

    private func begin() {
        ElderVoice.shared.hush()
        learned = (record.memory.drifts?.count ?? 0) >= 5 && Bool.random()
        voice = ElderVoice.url("work.call") != nil && Bool.random()
        // 音のワークは、最初の音を0秒とする。押す用意のために三秒あける。
        begun = CACurrentMediaTime() + (listens ? 3 : 0)
        if !listens { ElderVoice.shared.bell() }
        phase = .running
        UIApplication.shared.isIdleTimerDisabled = true
    }

    private func run() async {
        let clock = Task { @MainActor in
            while !Task.isCancelled {
                elapsed = min(total, max(0, CACurrentMediaTime() - begun))
                try? await Task.sleep(nanoseconds: 250_000_000)
            }
        }
        defer { clock.cancel() }
        if listens {
            for beat in 0..<Int(total / ElderBeats.gap) {
                guard await reach(Double(beat) * ElderBeats.gap) else { return }
                ElderVoice.shared.drop()
                rung = beat + 1
            }
            guard await reach(total) else { return }
        } else {
            while true {
                // 押したら、次の合図はそこから数え直す。
                let from = CACurrentMediaTime() - begun, count = notices.own + notices.called
                let next = from + ElderNotices.wait(learned: learned ? record.memory.drifts : nil, roll: .random(in: 0...1))
                guard await reach(min(next, total), unless: { notices.own + notices.called != count }) else { return }
                if notices.own + notices.called != count { continue }
                guard next < total else { break }
                notices.call(at: next)
                if voice { ElderVoice.shared.say("work.call") } else { ElderVoice.shared.bell() }
                guard await reach(min(next + 7, total), unless: { notices.own + notices.called != count }) else { return }
            }
        }
        finish()
    }

    /// その秒まで待つ。途中で画面を離れたら false。
    private func reach(_ second: Double, unless stopped: () -> Bool = { false }) async -> Bool {
        while phase == .running, !Task.isCancelled {
            let left = begun + second - CACurrentMediaTime()
            if left <= 0 || stopped() { return true }
            try? await Task.sleep(nanoseconds: UInt64(min(left, 0.2) * 1_000_000_000))
        }
        return false
    }

    private func tap() {
        let now = CACurrentMediaTime() - begun
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        guard listens else {
            show(ui(notices.tap(at: now) ? "said.own" : "said.back"))
            return
        }
        // イヤホンでは音がおくれて届くので、その分を引く。
        beats.tap(at: now - AVAudioSession.sharedInstance().outputLatency)
    }

    private func show(_ text: String) {
        said = text
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 2_200_000_000)
            if said == text { said = "" }
        }
    }

    private func finish() {
        guard phase == .running else { return }
        let seconds = Int(min(total, max(0, CACurrentMediaTime() - begun)))
        UIApplication.shared.isIdleTimerDisabled = false
        ElderVoice.shared.hush()
        ElderVoice.shared.bell()
        // まだ答えを待っている最後の音は、押せなかった数に入れない。
        if listens, seconds < Int(total), rung > 0, beats.taps[rung - 1] == nil { rung -= 1 }
        phase = .done
        record.sat(seconds: seconds)
        if seconds >= 30 {
            practised = true
            ElderRecord.practised(.sit, seconds: seconds, as: plan.kind)
        }
        if listens {
            let marks = self.marks
            V13Analytics.worked(plan.kind, seconds: seconds, result: [
                "now": marks.filter { $0 == .now }.count, "late": marks.filter { $0 == .late }.count,
                "missed": marks.filter { $0 == .missed }.count, "usual_ms": Int(beats.usual * 1000)])
        } else {
            record.remember { $0.drifts = Array((($0.drifts ?? []) + notices.gaps).suffix(20)) }
            V13Analytics.worked(plan.kind, seconds: seconds, result: [
                "own": notices.own, "called": notices.called, "timing": learned ? "learned" : "random", "sign": voice ? "voice" : "bell"])
        }
    }
}
