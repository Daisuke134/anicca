import SwiftUI

/// 一日のまとめ。気づいた時刻を、一本の線に丸でならべる。うまった丸は自分で、輪は鐘で。
struct ElderDayView: View {
    let memory: ElderMemory
    let sitTitle: String
    let onSit: () -> Void
    let onDone: () -> Void

    static func today(_ memory: ElderMemory) -> [ElderMemory.Moment] {
        let day = ElderRecord.dayKey()
        return (memory.moments ?? []).filter { $0.day == day }
    }

    private var moments: [ElderMemory.Moment] { Self.today(memory) }

    private var text: String {
        if moments.isEmpty { return ui("day.zero") }
        if ElderPath.noticesAlone(memory) { return ui("day.few") }
        let n = moments.count
        return L10n.t6(ko: "오늘은 \(n)번 돌아왔구나. 앉으면 더 깊어진단다.", ja: "今日は、\(n)回もどれたね。すわると、もっと深まるよ。", en: "You came back \(n)× today. Sitting takes it deeper.",
                       es: "Hoy volviste \(n)×. Al sentarte, se hace más profundo.", fr: "Tu es revenu \(n)× aujourd’hui. S’asseoir approfondit cela.",
                       de: "Heute bist du \(n)× zurückgekehrt. Im Sitzen wird es tiefer.", ptBR: "Você voltou \(n)× hoje. Sentar aprofunda isso.")
    }

    var body: some View {
        ElderPanel(title: L10n.t6(ko: "\(moments.count)번, 알아차림으로 돌아왔어요", ja: "\(moments.count)回、気づきにもどった", en: "Back to noticing \(moments.count)×", es: "De vuelta a la atención \(moments.count)×",
                                  fr: "Revenu à l’attention \(moments.count)×", de: "\(moments.count)× zurück zur Achtsamkeit", ptBR: "De volta à atenção \(moments.count)×"), text: text) {
            ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
            line
            HStack(spacing: AstryxTokens.space.s4) {
                legend(true, "\(ui("day.own"))  \(moments.filter(\.own).count)")
                legend(false, "\(ui("day.bell"))  \(moments.filter { !$0.own }.count)")
            }
        } footer: {
            Button(sitTitle, action: onSit).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-day-sit")
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-day-next")
        }
    }

    /// 朝五時から夜十二時まで。その前の気づきは、左のはしに置く。
    private var line: some View {
        let dot = AstryxTokens.space.s4
        return VStack(spacing: AstryxTokens.space.s1) {
            GeometryReader { space in
                ZStack(alignment: .leading) {
                    Capsule().fill(ElderInk.veil).frame(height: 2)
                    ForEach(Array(moments.enumerated()), id: \.offset) { _, moment in
                        mark(moment.own, dot).offset(x: (space.size.width - dot) * CGFloat(max(0, moment.minute - 300)) / 1140)
                    }
                }
                .frame(maxHeight: .infinity)
            }
            .frame(height: AstryxTokens.space.s8)
            HStack {
                ForEach([5, 12, 18, 24], id: \.self) { hour in
                    if hour > 5 { Spacer() }
                    Text("\(hour)").font(ElderFont.small.monospacedDigit()).foregroundStyle(ElderInk.soft)
                }
            }
        }
        .accessibilityHidden(true)
    }

    @ViewBuilder private func mark(_ own: Bool, _ size: CGFloat) -> some View {
        if own { Circle().fill(ElderInk.lamp).frame(width: size, height: size) }
        else { Circle().strokeBorder(ElderInk.lamp, lineWidth: 2).background(Circle().fill(ElderInk.leaf)).frame(width: size, height: size) }
    }

    private func legend(_ own: Bool, _ title: String) -> some View {
        HStack(spacing: AstryxTokens.space.s1_5) {
            mark(own, AstryxTokens.space.s3)
            Text(title).font(ElderFont.small)
        }
        .accessibilityElement(children: .combine)
    }
}

/// 夜10時の知らせを開いた人へ。息をひとつして、今日を終える。
struct ElderLastBreathView: View {
    private enum Step { case come, breathing, done }
    /// 水がめの水と、つづく日。
    let fill: Double
    let row: Int
    let onBreath: () -> Void
    let onStop: () -> Void
    let onDone: () -> Void
    @State private var step = Step.come

    var body: some View {
        switch step {
        case .come:
            ElderStage(face: "blink", text: ui("last.come")) {
                VStack(spacing: AstryxTokens.space.s3) {
                    Button(ui("last.breath")) { step = .breathing }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-last-breath")
                    Button(ui("notnow"), action: onStop).buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-last-later")
                }
            }
            .task { ElderVoice.shared.say("ui.last.come") }
        case .breathing:
            ElderStage(face: "blink", text: ui("last.inout"), deep: true, speaker: false) {
                Button(ui("stophere"), action: onStop).buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-last-stop")
            }
            .task {
                ElderVoice.shared.say("ui.last.inout")
                try? await Task.sleep(nanoseconds: UInt64(ElderFace.halfBreath * 2 * 1_000_000_000))
                guard !Task.isCancelled else { return }
                onBreath()
                step = .done
            }
        case .done:
            ElderStage(face: "sleepy", text: ui("last.done"), joy: ElderJoy(tile: 0)) {
                VStack(spacing: AstryxTokens.space.s1) {
                    ElderJarArt(fill: fill, falling: true).frame(width: 110, height: 105)
                    Text("\(row)").font(ElderFont.title.monospacedDigit()).foregroundStyle(ElderInk.glow)
                }
                .padding(.top, AstryxTokens.space.s12)
                .accessibilityElement(children: .combine)
            } footer: {
                Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-last-done")
            }
            .task { ElderVoice.shared.say("ui.last.done") }
        }
    }
}

/// 息をひとつ。押す物はなく、吸って、吐いたら、ひとりで次へ進む。
struct ElderOneBreathView<Footer: View>: View {
    let onDone: () -> Void
    @ViewBuilder var footer: Footer

    var body: some View {
        ElderStage(face: "blink", text: ui("last.inout"), deep: true, speaker: false) { EmptyView() } footer: { footer }
            .task {
                ElderVoice.shared.bell()
                try? await Task.sleep(nanoseconds: 900_000_000)
                guard !Task.isCancelled else { return }
                ElderVoice.shared.say("ui.last.inout")
                try? await Task.sleep(nanoseconds: UInt64((6.5 - 0.9) * 1_000_000_000))
                guard !Task.isCancelled else { return }
                ElderVoice.shared.bell()
                onDone()
            }
    }
}

/// 寝る前の話が終わったあと。暗いまま、何も鳴らさない。どこを押しても、ホームへもどる。
struct ElderDarkView: View {
    let onDone: () -> Void

    var body: some View {
        ElderInk.sleep.ignoresSafeArea()
            .overlay(alignment: .topLeading) {
                ElderRound(icon: "line.3.horizontal", label: ui("goback"), id: "elder-dark", action: onDone)
                    .opacity(0.25)
                    .padding(.horizontal, AstryxTokens.space.s3)
                    .padding(.top, AstryxTokens.space.s2)
            }
            .contentShape(Rectangle())
            .onTapGesture(perform: onDone)
            .environment(\.colorScheme, .dark)
    }
}

/// 聞いた話。新しい順に七つ。押すと、その話をもう一度聞ける。
struct ElderHeardView: View {
    let names: [String]
    let onPick: (String) -> Void
    let onDone: () -> Void

    var body: some View {
        ElderPanel(title: ui("heardtales"), text: names.isEmpty ? ui("heardnone") : "") {
            ForEach(Array(names.suffix(7).reversed()), id: \.self) { name in
                Button { onPick(name) } label: {
                    Text(ElderScript.text("sermon.\(name).1")).multilineTextAlignment(.leading).frame(maxWidth: .infinity, alignment: .leading)
                }
                .buttonStyle(ElderButtonStyle(faint: true))
                .accessibilityIdentifier("elder-heard-" + name)
            }
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-heard-done")
        }
    }
}

/// 長老の説法一覧（全14本）。メニューからいつでも好きな説法を聞ける。
struct ElderSermonCatalogView: View {
    let names: [String]
    let heard: [String]
    let onPick: (String) -> Void
    let onDone: () -> Void

    static var title: String {
        L10n.t6(ko: "노스님의 설법", ja: "長老の説法", en: "Elder’s sermons", es: "Enseñanzas del anciano",
                fr: "Paroles de l’ancien", de: "Worte des Ältesten", ptBR: "Palavras do ancião")
    }

    var body: some View {
        ElderPanel(title: Self.title, text: "") {
            ForEach(names, id: \.self) { name in
                let ref = ElderScript.lines["sermon.\(name).1"]?.ref ?? ""
                let done = heard.contains(name)
                Button { onPick(name) } label: {
                    HStack(spacing: AstryxTokens.space.s2) {
                        VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                            Text(ElderScript.text("sermon.\(name).1")).multilineTextAlignment(.leading)
                            if !ref.isEmpty {
                                Text(ref).font(ElderFont.small).foregroundStyle(ElderInk.soft)
                            }
                        }
                        Spacer()
                        if done {
                            Image(systemName: "checkmark").font(ElderFont.small).foregroundStyle(ElderInk.soft)
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .buttonStyle(ElderButtonStyle(faint: true))
                .accessibilityIdentifier("elder-sermon-" + name)
            }
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-sermons-done")
        }
    }
}
