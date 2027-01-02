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
    let onMenu: () -> Void
    let onDone: (_ practised: Bool) -> Void
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage(ElderVoice.enabledKey) private var voice = true
    @State private var phase = Phase.intro
    @State private var begun = 0.0
    @State private var sittingID: UUID?
    @State private var startOnFirstBeat: (owner: ChatClient.Owner?, generation: UUID)?
    @State private var elapsed = 0.0
    @State private var said = ""
    /// 音が鳴ったところ。長老が、いっしょに少し大きくなる。
    @State private var pulse = false
    @State private var notices = ElderNotices()
    @State private var workConsent: PracticeSync.WorkConsent?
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
    /// 選んだ長さ。0 は、やめるまで続ける。
    @State private var pick: Int? = nil
    /// 決まった長さで終わったあと、「このまま、ずっと」続けたか。
    @State private var wentOn = false
    /// 夜（21時から4時）。鐘を小さく、間を長く、終わりの鐘は鳴らさない。
    @State private var night = false

    /// 電話や音声入力で、音を止められた時刻。
    @State private var cut: Double?

    @State private var savedSeconds = 0
    @State private var savedOwner: ChatClient.Owner?
    @State private var savedGeneration: UUID?

    private var listens: Bool { plan.kind == "beat" || plan.kind == "gong" }
    private var walks: Bool { plan.kind == "stroll" }
    /// 始める前の言葉。
    private var introLine: String {
        if plan.kind == "gong" { return "ui.gongwork" }
        return walks ? "ui.today." + plan.kind : "work." + plan.kind
    }
    /// 何分いっしょにいたか。一分より短い時は、秒で言う。
    private var together: String { togetherLine(length.previous + Int(elapsed)) }
    private var canGoOn: Bool {
        length.canContinue(saved: savedSeconds) && savedGeneration == AppState.shared.chatGeneration
            && savedOwner == ChatClient.currentOwner()
    }
    private var length: ElderPath.WorkLength { plan.workLength(pick: pick, wentOn: wentOn) }
    /// 長さを決めずに、やめるまで続ける。
    private var open: Bool { length.minutes == 0 }
    private var total: Double { length.seconds }
    private var marks: [ElderBeats.Mark] { beats.marks(rung) }
    private var endLine: String? {
        listens ? beats.endLine(rung) : "work.returned"
    }

    var body: some View {
        switch phase {
        case .intro:
            ElderStage(scene: walks ? .outdoors : .now, face: "happy", text: ElderScript.text(introLine),
                       note: plan.kind == "gong" ? ui("eyesopen") : listens ? (!plan.chosen ? ui("sometimes") : nil) : ElderVoice.isEnabled ? ui("pocket") : nil, speaker: false) {
                ElderStartBar(onMenu: onMenu)
            } footer: {
                VStack(spacing: AstryxTokens.space.s3) {
                    if listens, !voice {
                        // 音に合わせるので、声を消している人には、先に音を出してもらう。
                        Button(ui("voiceon")) { ElderVoice.shared.toggle() }
                            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-sound")
                    } else if listens {
                        Button("\(plan.minutes) \(ui("minutes"))") { begin() }
                            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-begin")
                    } else {
                        Button(ui("twoMinutes")) { begin(pick: 2) }
                            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-two")
                    }
                    if !listens || voice {
                        Button(ui("until")) { begin(pick: 0) }
                            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-work-until")
                    }
                }
            }
            .task { ElderVoice.shared.say(introLine) }
        case .running:
            awake
            .task { await run() }
            // ほかのアプリへ移った時も、鐘を鳴らして終わらせず、止まって待つ。画面を消して続けるワークは、そのまま続ける。
            .onChange(of: scenePhase) { now in
                if now == .background, cut == nil, listens || sign == "touch" || !ElderVoice.shared.isHolding {
                    cut = CACurrentMediaTime()
                } else if now == .active { goBack() }
            }
            // 電話や、ほかのアプリの音声入力の間は、止まって待つ。終わったら続きから。鐘を鳴らして終わらせない。
            .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification).receive(on: DispatchQueue.main)) { note in
                if note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.began.rawValue {
                    if cut == nil { cut = CACurrentMediaTime() }
                } else if !listens || scenePhase == .active { goBack() }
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
            .task { ElderVoice.shared.say("ui.drift." + group) }
        case .done:
            ElderPanel(title: listens ? ui("mindpath") : walks ? together : ui("returned"), text: endLine.map { ElderScript.text($0) } ?? "") {
                Image("v13-happy").resizable().scaledToFit().frame(height: AstryxTokens.size.touch * 2).accessibilityHidden(true)
                if listens { path } else {
                    HStack(alignment: .top, spacing: AstryxTokens.space.s2) {
                        count(ui("own"), notices.own)
                        count(ui(sign == "touch" ? "bytouch" : "bybell"), notices.called)
                    }
                    if !notices.returns.isEmpty { wander }
                    if !notices.replies.isEmpty {
                        ElderCard(title: ui("reply"), detail: String(format: "%.1f ", notices.replies.reduce(0, +) / Double(notices.replies.count)) + ui("seconds"))
                    }
                    if fits { ElderCard(title: ui("nextbell"), detail: "\(Int(waitBefore.rounded())) → \(Int(wait.rounded())) \(ui("seconds"))") }
                }
            } footer: {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(ui(listens ? "next" : "finish")) { onDone(practised) }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-work-done")
                    if canGoOn {
                        Button(ui("stay")) { goOn() }
                            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-work-stay")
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

    private var awake: some View {
        ElderStage(scene: walks ? .outdoors : .now, face: "happy", text: said.isEmpty ? hint : said,
                   // 気づいたら押す間は、のこり時間でせかさない。
                   note: listens || walks ? remaining : nil,
                   ring: open || !(listens || walks) ? nil : elapsed / total, speaker: false, pulse: pulse, tall: true) { EmptyView() } footer: {
            VStack(spacing: AstryxTokens.space.s3) {
                Button(ui(listens ? "tap" : "noticed")) { tap() }
                .buttonStyle(ElderButtonStyle(big: true)).accessibilityIdentifier("elder-work-tap")
                Button(ui("stophere")) { finish(reachedEnd: open) }.buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-work-stop")
            }
        }
    }

    /// 始まりの数秒だけ、することを言う。
    private var hint: String {
        if walks, elapsed < 8 { return ui("hint.stroll") }
        return ui(elapsed < (listens ? 9 : 6) ? (listens ? "tapnow" : "watch") : "t." + plan.kind)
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
        let left = open ? length.previous + Int(elapsed) : max(0, Int((total - elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    /// 音ひとつが、棒ひとつ。高いほど、押すのがおくれた。点数は付けない。
    private var path: some View {
        let high = AstryxTokens.size.touch * 3, speeds = beats.speeds(rung)
        let hidden = max(0, rung - 60)   // 長く続けた時は、終わりの六十だけを描く
        return VStack(spacing: AstryxTokens.space.s3) {
            HStack(alignment: .bottom, spacing: AstryxTokens.space.s0_5) {
                ForEach(Array(marks.enumerated().dropFirst(hidden)), id: \.offset) { beat, mark in
                    if let speed = speeds[beat] {
                        Capsule().fill(mark == .late ? AstryxTokens.color.error : ElderInk.lamp)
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

    private func begin(pick selected: Int? = nil) {
        guard phase == .intro, sittingID == nil else { return }
        pick = selected
        ElderVoice.shared.hush()
        let hour = Calendar.current.component(.hour, from: Date())
        night = hour >= 21 || hour < 4
        fits = plan.kind == "fit" || (plan.kind == "notice" && open && !plan.chosen && Bool.random())
        wait = record.memory.bellWait ?? ElderNotices.firstWait
        waitBefore = wait
        // 続ける時は、くじを引き直さない。さっきと同じ鳴り方のまま続く。
        if wentOn { gongs = gongs.map { ElderGongs(later: $0.later) } }
        else if plan.kind == "gong" { gongs = ElderGongs(later: false) } else if plan.kind == "beat", !plan.chosen { gongs = ElderGongs(later: Bool.random()) }
        // 音は、いつも五秒ごと。くじで間を変えない。
        if listens { beats = ElderBeats() }
        if !listens {
            // 前の版で「聞かない組」だった人も、どちらかの問いに入れ直す。
            let drawn = record.memory.driftGroup.flatMap { ElderNotices.groups.contains($0) ? $0 : nil }
            group = drawn ?? ElderNotices.groups.randomElement()!
            if drawn == nil { record.remember { $0.driftGroup = group } }
            #if DEBUG || ELDER_SCENES
            // 写真のテストでは、くじを引かない。
            if let scene = UserDefaults.standard.string(forKey: "elderScene") { group = scene == "fit" ? "feel" : "none" }
            #endif
        }
        // 音を消した人には、震えだけで呼ぶ。電車の中でもできる。
        sign = ElderVoice.isEnabled ? "sound" : "touch"
        // 音のワークは、最初の音を0秒とする。押す用意のために、1.5秒あける。
        let preparation = listens ? 1.5 : 0.0
        begun = CACurrentMediaTime() + preparation
        workConsent = PracticeSync.shared.workConsent()
        if listens {
            startOnFirstBeat = (ChatClient.currentOwner(), AppState.shared.chatGeneration)
        } else {
            sittingID = ElderRecord.beginSitting()
        }
        phase = .running
        if !listens {
            // 画面を消してポケットに入れても続く。イヤホンのボタンが「気づいた」になる。
            ElderVoice.shared.hold(title: ui("t." + plan.kind)) { tap(fromEar: true) }
            ElderVoice.shared.bell(soft: night)
        }
        UIApplication.shared.isIdleTimerDisabled = true
    }

    private func run() async {
        let clock = Task { @MainActor in
            while !Task.isCancelled {
                if cut == nil { elapsed = min(total, max(0, CACurrentMediaTime() - begun)) }
                try? await Task.sleep(nanoseconds: 250_000_000)
            }
        }
        var session = sittingID
        defer {
            clock.cancel()
            if Task.isCancelled, sittingID == session { finish(quiet: true) }
        }
        if listens {
            let count = beats.count(total: total)
            for beat in 0..<count {
                guard await reach(beats.onset(beat)) else { return }
                let now = CACurrentMediaTime() - begun
                guard now < total else { break }
                guard phase == .running, !Task.isCancelled, sittingID == session else { return }
                guard beats.shouldPlay(beat, at: now) else { continue }
                let issued = Date()
                ElderVoice.shared.drop()
                // 準備中に閉じた時や、見送った音では実践を開始しない。
                if rung == 0, let startOnFirstBeat,
                   startOnFirstBeat.owner == ChatClient.currentOwner(),
                   startOnFirstBeat.generation == AppState.shared.chatGeneration {
                    sittingID = ElderRecord.beginSitting(at: issued)
                    session = sittingID
                }
                beatOnce()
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
                let pace = night ? 2.0 : 1.0
                let next = fitting ? now + wait * .random(in: 0.8...1.2) * pace : rang + ElderNotices.wait(roll: .random(in: 0...1), night: night)
                guard await reach(min(next, total), unless: moved) else { return }
                if moved() {
                    // 続けて押しただけの時は、数えない。
                    wait = notices.adjusted(wait, since: count)
                    continue
                }
                guard next < total else { break }
                // 次の間隔も七秒の判定も、実際に合図を出す時点から測る。
                let issued = CACurrentMediaTime() - begun
                guard issued < total else { break }
                notices.call(at: issued)
                rang = issued
                UINotificationFeedbackGenerator().notificationOccurred(.success)
                ElderVoice.shared.bell(soft: night)   // 合図は鐘だけ
                guard await reach(min(issued + ElderNotices.responseWindow, total), unless: moved) else { return }
                if fitting { wait = notices.adjusted(wait, since: count, unanswered: issued + ElderNotices.responseWindow <= total && !moved()) }
            }
        }
        guard !Task.isCancelled, sittingID == session else { return }
        finish(reachedEnd: true)
    }

    /// その秒まで待つ。途中で画面を離れたら false。
    private func reach(_ second: Double, unless stopped: () -> Bool = { false }) async -> Bool {
        while phase == .running, !Task.isCancelled {
            let left = begun + second - CACurrentMediaTime()
            if cut == nil, left <= 0 || stopped() { return true }
            try? await Task.sleep(nanoseconds: UInt64(min(max(left, 0.05), 0.2) * 1_000_000_000))
        }
        return false
    }

    /// 止まっていた分だけ始まりをずらして、続きから進める。
    private func goBack() {
        guard phase == .running, let cut else { return }
        // 長く離れていた時は、離れた所までを記録して、鐘を鳴らさずに終える。
        if CACurrentMediaTime() - cut > 600 { return finish(quiet: true) }
        begun += CACurrentMediaTime() - cut
        self.cut = nil
        if !listens { ElderVoice.shared.regain() }
    }

    private func tap(fromEar: Bool = false) {
        goBack()
        guard phase == .running else { return }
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

    private func beatOnce() {
        pulse = true
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 260_000_000)
            pulse = false
        }
    }

    private func show(_ text: String) {
        said = text
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 2_200_000_000)
            if said == text { said = "" }
        }
    }

    /// 決まった長さで終わったあと、そのまま「やめるまで」続ける。
    private func goOn() {
        guard phase == .done, canGoOn else { return }
        wentOn = true
        savedSeconds = 0
        ear = 0
        rung = 0
        notices = ElderNotices()
        elapsed = 0
        said = ""
        sittingID = nil
        phase = .intro
        begin(pick: 0)
    }

    private func finish(reachedEnd: Bool = false, quiet: Bool = false) {
        guard phase == .running else { return }
        let duration = min(total, max(0, (cut ?? CACurrentMediaTime()) - begun))
        cut = nil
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
        if !night, !quiet { ElderVoice.shared.bell() }
        guard let start = ElderRecord.endSitting(sittingID, seconds: seconds) else {
            phase = .done
            return
        }
        PracticeSync.shared.recordWork(workConsent, id: sittingID, kind: plan.kind, start: start,
                                       seconds: seconds, completed: reachedEnd,
                                       reactions: listens ? beats.speeds(rung) : notices.reactionMS)
        phase = notices.returns.isEmpty || walks || group == "none" ? .done : .asking
        let before = record.day.minutes ?? 0
        let minutes = record.sat(seconds: seconds, finished: reachedEnd)
        // sat は日誌を再読する。途中でやめた時や保存できなかった時は、続きをすすめない。
        if reachedEnd, length.canContinue(saved: seconds), record.day.minutes == before + length.minutes,
           record.memory.spareDay == ElderRecord.dayKey() {
            savedSeconds = seconds
            savedOwner = ChatClient.currentOwner()
            savedGeneration = AppState.shared.chatGeneration
        }
        if seconds >= 30 {
            practised = reachedEnd   // 途中で止めた時は、すぐホームへ
            ElderRecord.practised(walks ? .walk : .sit, seconds: seconds, minutes: minutes, as: plan.kind, start: start, early: !reachedEnd)
        }
        if listens {
            let marks = self.marks
            var result: [String: MixpanelType] = [
                "now": marks.filter { $0 == .now }.count, "late": marks.filter { $0 == .late }.count,
                "missed": marks.filter { $0 == .missed }.count, "chosen": plan.chosen,
                "gongs": gongs?.rung.count ?? 0, "gong_beats": (gongs?.rung ?? []).suffix(120).map(String.init).joined(separator: ","),
                "timing": gongs.map { $0.later ? "later" : "now" } ?? "none",
                "spacing": beats.spacing.rawValue, "length": length.label, "went_on": wentOn,
                "speeds_ms": beats.speeds(rung).suffix(120).map { $0.map(String.init) ?? "-" }.joined(separator: ",")]
            if !beats.taps.isEmpty {
                result.merge(["usual_ms": Int(beats.usual * 1000), "sway_ms": Int(beats.sway * 1000)]) { value, _ in value }
            }
            V13Analytics.worked(plan.kind, seconds: seconds, result: result)
        } else {
            if notices.own + notices.called > 0 {
                record.recordWorkNotices(own: notices.own, called: notices.called)
            }
            let first = record.memory.bellWait ?? ElderNotices.firstWait
            if fits { record.remember { $0.bellWait = wait } }
            V13Analytics.worked(plan.kind, seconds: seconds, result: [
                "own": notices.own, "called": notices.called, "passed": notices.passed, "returns": notices.log.suffix(200).joined(separator: ","),
                "open": open, "ear": ear, "timing": fits ? "fit" : "random", "sign": sign, "chosen": plan.chosen, "asked": group,
                "wait_first": Int(first), "wait_last": Int(wait),
                "length": length.label, "went_on": wentOn])
        }
    }
}
