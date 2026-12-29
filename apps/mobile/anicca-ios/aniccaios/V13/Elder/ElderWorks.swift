import AVFoundation
import Combine
import Mixpanel
import QuartzCore
import SwiftUI

/// 音のワーク。どれも目を開けたまま。
/// `notice` は心がそれたと気づいたら押す。`fit` は同じで、鐘の間がその人に合っていく。
/// `beat` は五秒ごとの音に合わせて押す。`gong` は同じで、おくれた時だけ鐘が鳴る。
/// 長老が渡した `beat` では、おくれたその場で鳴らすか、あとで鳴らすかを、くじで決めて比べる。
@MainActor
struct ElderWorkView: View {
    private enum Phase { case intro, running, asking, done }

    let plan: ElderPath.Sit
    @ObservedObject var record: ElderRecord
    let onDone: (_ practised: Bool) -> Void
    @Environment(\.scenePhase) private var scenePhase
    @State private var phase = Phase.intro
    @State private var begun = 0.0
    @State private var sittingID: UUID?
    @State private var elapsed = 0.0
    @State private var said = ""
    @State private var notices = ElderNotices()
    @State private var beats = ElderBeats()
    /// 鳴らし終えた音の数。
    @State private var rung = 0
    @State private var practised = false
    /// 鐘の間を、その人に合わせるか。選ばれていなければ、くじで決めて比べる。
    @State private var fits = false
    @State private var wait = ElderNotices.firstWait
    /// 始める時の、次の鐘までの秒。
    @State private var waitBefore = ElderNotices.firstWait
    /// おくれて鳴った鐘の数。
    @State private var gongs: ElderGongs?
    /// 音で呼ぶか、震えだけか。
    @State private var sign = "sound"
    /// 終わりに、それていた時のことをどう聞くか。
    @State private var group = "none"
    /// イヤホンのボタンで押した数。
    @State private var ear = 0
    /// 始める時に選んだ長さ。true は、やめるまで、ずっと。
    @State private var endless: Bool?
    /// 二分を終えてから、そのまま続けた。
    @State private var wentOn = false

    private var listens: Bool { plan.kind == "beat" || plan.kind == "gong" }
    /// 長さを決めずに、やめるまで続ける。
    private var open: Bool { endless ?? (plan.minutes == 0) }
    private var total: Double { open ? 3600 : Double((plan.minutes == 0 ? 2 : plan.minutes) * 60) }
    private var marks: [ElderBeats.Mark] { beats.marks(rung) }
    private var endLine: String? {
        listens ? beats.endLine(rung) : "work.returned"
    }

    var body: some View {
        switch phase {
        case .intro:
            ElderStage(face: "happy", text: ElderScript.text("work." + plan.kind),
                       note: listens ? (plan.kind == "beat" && !plan.chosen ? ui("sometimes") : nil) : ElderVoice.isEnabled ? ui("pocket") : nil) {
                VStack(spacing: AstryxTokens.space.s3) {
                    if listens {
                        Button(ui("begin")) { begin() }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-begin")
                    } else {
                        Button(ui("two")) { begin(endless: false) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-begin")
                        Button(ui("untilstop")) { begin(endless: true) }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-work-open")
                    }
                    Button(ui("notnow")) { onDone(practised) }.buttonStyle(ElderButtonStyle(quiet: listens, faint: !listens)).accessibilityIdentifier("elder-work-later")
                }
            }
            .task { ElderVoice.shared.say("work." + plan.kind) }
        case .running:
            ElderStage(face: "happy", text: said.isEmpty ? hint : said, note: remaining,
                       ring: open ? nil : elapsed / total, speaker: false) {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(action: { tap() }) {
                        Text(ui(listens ? "tap" : "noticed")).frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch * 2)
                    }
                    .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-tap")
                    Button(ui(open ? "enough" : "stop")) { finish() }.buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-work-stop")
                }
            }
            .task { await run() }
            .onChange(of: scenePhase) { if $0 == .background, listens || sign == "touch" { finish() } }
            // 電話が来たら、そこで終える。
            .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification).receive(on: DispatchQueue.main)) { note in
                if note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.began.rawValue { finish() }
            }
            .onDisappear { if phase == .running { finish() } }
        case .asking:
            ElderStage(face: "happy", text: ui("drift." + group)) {
                VStack(spacing: AstryxTokens.space.s2) {
                    ForEach(ElderNotices.choices(group), id: \.self) { choice in
                        Button(ui("drift." + choice)) { V13Analytics.answered("drift", group + "_" + choice); phase = .done }
                            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-drift-" + choice)
                    }
                }
            }
        case .done:
            ElderPanel(title: ui(listens ? "mindpath" : "returned"), text: endLine.map { ElderScript.text($0) } ?? "") {
                Image("v13-happy").resizable().scaledToFit().frame(height: AstryxTokens.size.touch * 2).accessibilityHidden(true)
                if listens { path } else {
                    HStack(alignment: .top, spacing: AstryxTokens.space.s2) {
                        count(ui("own"), notices.own)
                        count(ui(sign == "touch" ? "bytouch" : "bybell"), notices.called - notices.byVoice)
                        if notices.byVoice > 0 { count(ui("byvoice"), notices.byVoice) }
                    }
                    if !notices.returns.isEmpty { wander }
                    if !notices.replies.isEmpty {
                        ElderCard(title: ui("reply"), detail: String(format: "%.1f ", notices.replies.reduce(0, +) / Double(notices.replies.count)) + ui("seconds"))
                    }
                    if fits { ElderCard(title: ui("nextbell"), detail: "\(Int(waitBefore.rounded())) → \(Int(wait.rounded())) \(ui("seconds"))") }
                }
            } footer: {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(ui("next")) { onDone(practised) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-done")
                    if !listens, !open, elapsed >= total {
                        Button(ui("stayon")) { goOn() }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-work-go-on")
                    }
                }
            }
            .task {
                guard let endLine else { return }
                try? await Task.sleep(nanoseconds: 3_000_000_000)   // 終わりの鐘の余韻を待つ
                if !Task.isCancelled { ElderVoice.shared.say(endLine) }
            }
        }
    }

    /// 始まりの数秒だけ、することを言う。
    private var hint: String {
        ui(elapsed < (listens ? 9 : 6) ? (listens ? "tapnow" : "watch") : "t." + plan.kind)
    }

    private func count(_ title: String, _ number: Int) -> some View {
        VStack(spacing: AstryxTokens.space.s1) {
            Text("\(number)").font(ElderFont.title.monospacedDigit()).elderThick()
            Text(title).font(ElderFont.small).multilineTextAlignment(.center).fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity)
        .padding(AstryxTokens.space.s2)
        .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
        .accessibilityElement(children: .combine)
    }

    private var remaining: String {
        let left = open ? Int(elapsed) : max(0, Int((total - elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    /// 音ひとつが、棒ひとつ。高いほど、押すのがおくれた。点数は付けない。
    private var path: some View {
        let high = AstryxTokens.size.touch * 3, speeds = beats.speeds(rung)
        return VStack(spacing: AstryxTokens.space.s3) {
            HStack(alignment: .bottom, spacing: AstryxTokens.space.s0_5) {
                ForEach(Array(marks.enumerated()), id: \.offset) { beat, mark in
                    if let speed = speeds[beat] {
                        Capsule().fill(mark == .late ? ElderInk.words : ElderInk.lamp)
                            .frame(maxWidth: AstryxTokens.space.s5)
                            .frame(height: high * (0.08 + 0.92 * min(1, max(0, Double(speed)) / 1500)))
                    } else {
                        Capsule().strokeBorder(ElderInk.soft, style: StrokeStyle(lineWidth: 1, dash: [3]))
                            .frame(maxWidth: AstryxTokens.space.s5).frame(height: high)
                    }
                }
            }
            .frame(height: high, alignment: .bottom)
            .accessibilityHidden(true)
            Text(ui("bars")).font(ElderFont.small).foregroundStyle(ElderInk.soft)
            if !beats.taps.isEmpty {
                ElderCard(title: ui("usual"), detail: seconds(beats.usual))
                ElderCard(title: ui("sway"), detail: seconds(beats.sway))
            }
            Text("\(ui("late")) \(marks.filter { $0 == .late }.count)   \(ui("missed")) \(marks.filter { $0 == .missed }.count)").font(ElderFont.small)
            if let gongs { Text("\(ui("gongs")) \(gongs.rung.count)").font(ElderFont.small) }
        }
    }

    /// もどるまでの時間。一回が、棒ひとつ。
    private var wander: some View {
        let high = AstryxTokens.size.touch * 2, longest = max(10, notices.returns.map(\.after).max() ?? 10)
        return VStack(spacing: AstryxTokens.space.s2) {
            HStack(alignment: .bottom, spacing: AstryxTokens.space.s0_5) {
                ForEach(Array(notices.returns.enumerated()), id: \.offset) { _, back in
                    Capsule().fill(back.own ? ElderInk.lamp : ElderInk.soft)
                        .frame(maxWidth: AstryxTokens.space.s5)
                        .frame(height: high * (0.08 + 0.92 * back.after / longest))
                }
            }
            .frame(height: high, alignment: .bottom)
            .accessibilityHidden(true)
            Text(ui("wander")).font(ElderFont.small).foregroundStyle(ElderInk.soft).multilineTextAlignment(.center)
        }
    }

    private func seconds(_ value: Double) -> String { String(format: "%.2f ", value) + ui("seconds") }

    /// 二分のあと、やめるまで続ける。前の二分は、もう記録してある。
    private func goOn() {
        ElderVoice.shared.hush()
        notices = ElderNotices()
        sittingID = nil
        elapsed = 0
        said = ""
        ear = 0
        wentOn = true
        phase = .intro
        begin(endless: true)
    }

    private func begin(endless: Bool? = nil) {
        guard phase == .intro, sittingID == nil else { return }
        self.endless = endless
        ElderVoice.shared.hush()
        fits = plan.kind == "fit" || (plan.kind == "notice" && open && !plan.chosen && Bool.random())
        wait = record.memory.bellWait ?? ElderNotices.firstWait
        waitBefore = wait
        if plan.kind == "gong" { gongs = ElderGongs(later: false) } else if plan.kind == "beat", !plan.chosen { gongs = ElderGongs(later: Bool.random()) }
        if !listens {
            group = record.memory.driftGroup ?? ElderNotices.groups.randomElement()!
            if record.memory.driftGroup == nil { record.remember { $0.driftGroup = group } }
            #if DEBUG || ELDER_SCENES
            // 写真のテストでは、くじを引かない。
            if let scene = UserDefaults.standard.string(forKey: "elderScene") { group = scene == "fit" ? "feel" : "none" }
            #endif
        }
        // 音を消した人には、震えだけで呼ぶ。電車の中でもできる。
        sign = ElderVoice.isEnabled ? "sound" : "touch"
        // 音のワークは、最初の音を0秒とする。押す用意のために三秒あける。
        let preparation = listens ? 3.0 : 0.0
        begun = CACurrentMediaTime() + preparation
        sittingID = ElderRecord.beginSitting(at: Date().addingTimeInterval(preparation))
        phase = .running
        if !listens {
            // 画面を消してポケットに入れても続く。イヤホンのボタンが「気づいた」になる。
            ElderVoice.shared.hold(title: ui("t." + plan.kind)) { tap(fromEar: true) }
            ElderVoice.shared.bell()
        }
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
            let count = Int(total / ElderBeats.gap)
            for beat in 0..<count {
                guard await reach(Double(beat) * ElderBeats.gap) else { return }
                let now = CACurrentMediaTime() - begun
                guard now < total else { break }
                guard beats.shouldPlay(beat, at: now) else { continue }
                ElderVoice.shared.drop()
                rung = beat + 1
                guard gongs != nil else { continue }
                let latency = AVAudioSession.sharedInstance().outputLatency
                guard let late = beats.gongTime(beat, latency: latency) else { continue }
                // 先に押しても、後から鳴らす群の鐘は同じ時点まで待つ。終了時は数えない。
                guard await reach(min(late, total)), phase == .running, !Task.isCancelled else { return }
                let checked = CACurrentMediaTime() - begun
                guard checked < total else { break }
                if gongs?.rings(beat, of: count, beats: beats, at: checked - latency, roll: .random(in: 0..<1)) == true {
                    ElderVoice.shared.bell()
                }
            }
            guard await reach(total) else { return }
        } else {
            var rang = 0.0
            while true {
                // でたらめの時は、前の合図から数える。押すたびに数え直すと、よく気づく人ほど鳴らなくなる。
                // 合わせる時は、もどった所から数え直す。くじで比べる時は、どちらも最初の二分を同じでたらめにする。
                let now = CACurrentMediaTime() - begun, count = notices.returns.count
                let fitting = fits && (plan.kind == "fit" || now >= 120)
                let moved = { fitting && notices.returns.count != count }
                let next = fitting ? now + wait * .random(in: 0.8...1.2) : rang + ElderNotices.wait(roll: .random(in: 0...1))
                guard await reach(min(next, total), unless: moved) else { return }
                if moved() {
                    // 続けて押しただけの時は、数えない。
                    wait = notices.adjusted(wait, since: count)
                    continue
                }
                guard next < total else { break }
                let speaks = sign == "sound" && ElderVoice.url("work.call") != nil && ElderNotices.speaks(roll: .random(in: 0..<1))
                // 次の間隔も七秒の判定も、実際に合図を出す時点から測る。
                let issued = CACurrentMediaTime() - begun
                guard issued < total else { break }
                notices.call(at: issued, voice: speaks)
                rang = issued
                UINotificationFeedbackGenerator().notificationOccurred(.success)
                if speaks {
                    ElderVoice.shared.say("work.call")
                    show(ElderScript.text("work.call"))
                } else { ElderVoice.shared.bell() }
                guard await reach(min(issued + ElderNotices.responseWindow, total), unless: moved) else { return }
                if fitting { wait = notices.adjusted(wait, since: count) }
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

    private func tap(fromEar: Bool = false) {
        let now = CACurrentMediaTime() - begun
        guard phase == .running, now < total else { return }
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        guard listens else {
            show(ui(notices.tap(at: now) ? "said.own" : "said.back"))
            if fromEar { ear += 1 }
            ElderVoice.shared.drop()
            return
        }
        // イヤホンでは音がおくれて届くので、その分を引く。
        let before = beats.taps.count
        beats.tap(at: now - AVAudioSession.sharedInstance().outputLatency)
        guard beats.taps.count > before, rung > 0 else { return }
        let marks = beats.marks(rung)
        if marks[rung - 1] == .late || (rung > 1 && marks[rung - 2] == .missed && marks[rung - 1] != .missed) { show(ui("welcome")) }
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
        let duration = min(total, max(0, CACurrentMediaTime() - begun))
        elapsed = duration
        let seconds = Int(duration)
        if listens {
            rung = beats.finish(played: rung, at: duration - AVAudioSession.sharedInstance().outputLatency)
        } else {
            notices.finish(at: duration)
        }
        UIApplication.shared.isIdleTimerDisabled = false
        ElderVoice.shared.letGo()
        ElderVoice.shared.hush()
        ElderVoice.shared.bell()
        guard let start = ElderRecord.endSitting(sittingID, seconds: seconds) else {
            phase = .done
            return
        }
        phase = notices.returns.isEmpty || group == "none" ? .done : .asking
        let minutes = record.sat(seconds: seconds)
        if seconds >= 30 {
            practised = true
            ElderRecord.practised(.sit, seconds: seconds, minutes: minutes, as: plan.kind, start: start)
        }
        if listens {
            let marks = self.marks
            var result: [String: MixpanelType] = [
                "now": marks.filter { $0 == .now }.count, "late": marks.filter { $0 == .late }.count,
                "missed": marks.filter { $0 == .missed }.count, "chosen": plan.chosen,
                "gongs": gongs?.rung.count ?? 0, "gong_beats": (gongs?.rung ?? []).map(String.init).joined(separator: ","),
                "timing": gongs.map { $0.later ? "later" : "now" } ?? "none",
                "speeds_ms": beats.speeds(rung).map { $0.map(String.init) ?? "-" }.joined(separator: ",")]
            if !beats.taps.isEmpty {
                result.merge(["usual_ms": Int(beats.usual * 1000), "sway_ms": Int(beats.sway * 1000)]) { value, _ in value }
            }
            V13Analytics.worked(plan.kind, seconds: seconds, result: result)
        } else {
            let first = record.memory.bellWait ?? ElderNotices.firstWait
            if fits { record.remember { $0.bellWait = wait } }
            V13Analytics.worked(plan.kind, seconds: seconds, result: [
                "own": notices.own, "called": notices.called, "passed": notices.passed, "returns": notices.log.suffix(200).joined(separator: ","),
                "open": open, "went_on": wentOn, "ear": ear, "timing": fits ? "fit" : "random", "sign": sign, "chosen": plan.chosen, "asked": group,
                "wait_first": Int(first), "wait_last": Int(wait)])
        }
    }
}
