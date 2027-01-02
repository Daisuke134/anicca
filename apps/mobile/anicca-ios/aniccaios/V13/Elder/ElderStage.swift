import SwiftUI

@MainActor func ui(_ id: String) -> String { ElderScript.ui(id) }

/// 長老の部屋の一場面。上に絵と長老、下の地面に言葉とボタン。すべての場面がこの形を使う。
struct ElderStage<Center: View, Footer: View>: View {
    var scene: ElderScene = .now
    let face: String
    let text: String
    var lineID: String?
    var note: String?
    /// 言葉の上に出す、白い小さな札。
    var tag: String?
    /// 五つのうち、いくつ見たか。
    var steps: Int?
    var deep = false
    var glass = 0
    var ring: Double?
    /// 声のボタンを右上に出す。ホームは自分で並べ、座っている間は出さない。
    var speaker = true
    /// 修行がひとつできた時だけ渡す。
    var joy: ElderJoy?
    /// 開いてすぐの時と、鐘から来た時は、長老がその場でひと跳ねして出てくる。
    var hopsIn = false
    /// 音に合わせて、長老が少しだけ大きくなる。
    var pulse = false
    /// 部屋の絵を出さず、静かな緑だけにする。
    var plain = false
    /// これが変わると、もう一度はねる。新しい知らせを開いた時に使う。
    var hopKey: String?
    /// 寝る前の話で、0から1へ、だんだん暗くなる。
    var dim = 0.0
    /// 大きなボタンを置く時は、下の地面を広くとる。
    var tall = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var drift = false
    @State private var arrived = false
    @ViewBuilder var center: Center
    @ViewBuilder var footer: Footer

    private var lands: Bool { hopsIn && !arrived && !reduceMotion }

    var body: some View {
        GeometryReader { space in
            let ground = tall ? max(space.size.height * 0.5, 340) : max(space.size.height * 0.42, 300)
            ZStack(alignment: .bottom) {
                plain ? ElderInk.leaf : scene.ground
                Image(scene.image)
                    .resizable().scaledToFill()
                    .frame(width: space.size.width, height: space.size.height - ground + space.safeAreaInsets.top)
                    .scaleEffect(drift ? 1.07 : 1)
                    .animation(.easeInOut(duration: 14).repeatForever(autoreverses: true), value: drift)
                    .task {
                        try? await Task.sleep(nanoseconds: 100_000_000)
                        drift = !reduceMotion
                    }
                    .clipped()
                    .frame(maxHeight: .infinity, alignment: .top)
                    .offset(x: glass > 0 ? -AstryxTokens.space.s6 : 0, y: -space.safeAreaInsets.top)   // 時計の下まで空を続ける
                    .animation(reduceMotion ? nil : .easeInOut(duration: AstryxTokens.duration.medium), value: glass > 0)
                    .opacity(plain ? 0 : 1)
                    .accessibilityHidden(true)
                ElderInk.sleep.opacity(dim).accessibilityHidden(true)
                VStack(spacing: AstryxTokens.space.s0) {
                    ZStack(alignment: .bottom) {
                        center
                            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
                        HStack(alignment: .bottom, spacing: AstryxTokens.space.s2) {
                            ZStack {
                                if let ring { ElderRing(progress: ring).padding(-AstryxTokens.space.s6) }
                                ElderFace(face: face, deep: deep, lineID: lineID).opacity(max(0.25, 1 - dim))
                            }
                            .frame(width: space.size.width * (glass > 0 ? 0.42 : 0.46))
                            .scaleEffect(x: lands ? 1.04 : 1, y: lands ? 0.88 : 1, anchor: .bottom)
                            .scaleEffect(pulse && !reduceMotion ? 1.06 : 1, anchor: .bottom)
                            .animation(.easeOut(duration: AstryxTokens.duration.medium), value: pulse)
                            .animation(.spring(response: 0.5, dampingFraction: 0.35), value: arrived)
                            .onAppear { arrived = true }
                            .onChange(of: hopKey) { key in
                                guard key != nil else { return }
                                arrived = false
                                DispatchQueue.main.async { arrived = true }
                            }
                            if glass > 0 {
                                ElderGlass(state: glass).frame(width: space.size.width * 0.42)
                            }
                        }
                        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: glass > 0)
                    }
                    .frame(height: max(0, space.size.height - ground), alignment: .bottom)   // 長老はいつも床に立つ
                    ElderWords(text: text, note: note, tag: tag, steps: steps, fade: max(0.25, 1 - dim)) { footer }
                        .frame(height: ground)
                }
            }
            .frame(width: space.size.width, height: space.size.height)
            .overlay { joy }
            .overlay(alignment: .topTrailing) {
                if speaker { ElderSpeaker().padding(.horizontal, AstryxTokens.space.s3).padding(.top, AstryxTokens.space.s2) }
            }
        }
        .animation(.linear(duration: 1), value: dim)
        .background((plain ? ElderInk.leaf : scene.ground).overlay(ElderInk.sleep.opacity(dim)).ignoresSafeArea())
        .environment(\.colorScheme, .dark)
    }
}

/// 今日の四つの数。どの場面でも、同じ場所に出る。
struct ElderCount: View {
    /// 表の画面では、上に声のボタンがなく、横の余白も表と同じ。
    var inPanel = false
    @EnvironmentObject private var record: ElderRecord

    var body: some View {
        ElderTracker(record: record)
            .padding(.horizontal, inPanel ? AstryxTokens.space.s0 : AstryxTokens.space.s3)
            .padding(.top, inPanel ? AstryxTokens.space.s2 : AstryxTokens.space.s2 + AstryxTokens.size.touch + AstryxTokens.space.s3)
    }
}

extension ElderStage where Center == ElderCount {
    init(scene: ElderScene = .now, face: String, text: String, lineID: String? = nil, note: String? = nil, tag: String? = nil, steps: Int? = nil, deep: Bool = false,
         glass: Int = 0, ring: Double? = nil, speaker: Bool = true, joy: ElderJoy? = nil, hopsIn: Bool = false, pulse: Bool = false, plain: Bool = false, dim: Double = 0, @ViewBuilder footer: () -> Footer) {
        self.init(scene: scene, face: face, text: text, lineID: lineID, note: note, tag: tag, steps: steps, deep: deep, glass: glass, ring: ring, speaker: speaker, joy: joy, hopsIn: hopsIn, pulse: pulse, plain: plain, dim: dim,
                  center: { ElderCount() }, footer: footer)
    }
}

/// 始める前の画面の上。左にメニュー、下に四つの数。メニューを閉じると、ホームに出る。
struct ElderStartBar: View {
    let onMenu: () -> Void

    var body: some View {
        VStack(spacing: AstryxTokens.space.s2) {
            HStack {
                ElderRound(icon: "line.3.horizontal", label: ui("menu"), id: "elder-menu", action: onMenu)
                Spacer()
                ElderSpeaker()
            }
            .padding(.horizontal, AstryxTokens.space.s3)
            .padding(.top, AstryxTokens.space.s2)
            ElderCount()
        }
    }
}

/// 部屋の上に置く丸いボタン。
struct ElderRound: View {
    let icon: String
    let label: String
    let id: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: icon)
                .font(ElderFont.label)
                .foregroundStyle(ElderInk.words)
                .frame(width: AstryxTokens.size.touch, height: AstryxTokens.size.touch)
                .background(ElderInk.shade, in: Circle())
                .contentShape(Circle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
        .accessibilityIdentifier(id)
    }
}

/// 声を出す・止める。声のない言語では出さない。
struct ElderSpeaker: View {
    @AppStorage(ElderVoice.enabledKey) private var voice = true

    var body: some View {
        if ElderVoice.speaks {
            ElderRound(icon: voice ? "speaker.wave.2" : "speaker.slash", label: ui(voice ? "voiceoff" : "voiceon"), id: "elder-voice") {
                ElderVoice.shared.toggle()
            }
        }
    }
}

/// 言葉とボタン。字が大きい設定でも、言葉が長い言語でも、ボタンは下に残る。
struct ElderWords<Footer: View>: View {
    let text: String
    var note: String?
    var tag: String?
    var steps: Int?
    /// 寝る前の話では、言葉だけがうすくなる。ボタンは見えたまま。
    var fade = 1.0
    @ViewBuilder var footer: Footer
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var shown = (text: "", count: 1)

    /// 日本語は、句読点までのまとまりが、話すように順に出る。場所は先に取るので、文字は動かない。
    private var pieces: [String] {
        let text = ElderPath.phrased(text, lang: L10n.lang)
        guard L10n.lang == "ja", !reduceMotion else { return [text] }
        var pieces = [""]
        for letter in text {
            pieces[pieces.count - 1].append(letter)
            if "。、？！".contains(letter) { pieces.append("") }
        }
        return pieces.filter { !$0.isEmpty }
    }

    var body: some View {
        VStack(spacing: AstryxTokens.space.s3) {
            if let steps { ElderSteps(done: steps, all: 5) }
            if let tag {
                Text(tag).font(ElderFont.small).elderThick().foregroundStyle(ElderInk.onLamp)
                    .padding(.horizontal, AstryxTokens.space.s3).padding(.vertical, AstryxTokens.space.s1)
                    .background(Capsule().fill(ElderInk.words))
            }
            ViewThatFits(in: .vertical) {
                words
                ScrollView { words }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
            .opacity(fade)
            footer
        }
        .padding(.horizontal, AstryxTokens.space.s5)
        .padding(.top, AstryxTokens.space.s4)
        .padding(.bottom, AstryxTokens.space.s4)
        .task(id: text) {
            shown = (text, 1)
            while shown.count < pieces.count {
                try? await Task.sleep(nanoseconds: 130_000_000)
                guard !Task.isCancelled else { return }
                shown.count += 1
            }
        }
    }

    private var words: some View {
        VStack(spacing: AstryxTokens.space.s2) {
            pieces.enumerated().reduce(Text(verbatim: "")) { line, piece in
                line + Text(verbatim: piece.element)
                    .foregroundColor(piece.offset < (shown.text == text ? shown.count : 1) ? ElderInk.words : .clear)
            }
                .font(ElderFont.words)
                .multilineTextAlignment(.center)
                .lineSpacing(AstryxTokens.space.s2)
                .fixedSize(horizontal: false, vertical: true)
                .elderThick()
                .elderRead(text)
                .id(text)
                .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: AstryxTokens.space.s3)))
                .accessibilityIdentifier("elder-words")
            if let note, !note.isEmpty {
                Text(note)
                    #if DEBUG || ELDER_SCENES
                    .accessibilityIdentifier("elder-note")
                    #endif
                    .font(ElderFont.small)
                    .foregroundStyle(ElderInk.soft)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .frame(maxWidth: .infinity)
        .animation(.easeOut(duration: AstryxTokens.duration.medium), value: text)
    }
}

/// 覚えたこと、道、十日の記録などの一枚。
struct ElderCard: View {
    let title: String
    let detail: String
    var lit = false

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
            Text(title).font(ElderFont.small).foregroundStyle(lit ? ElderInk.onLamp : ElderInk.words).elderThick()
            Text(detail).font(ElderFont.label).foregroundStyle(lit ? ElderInk.onLamp : ElderInk.glow).elderThick()
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(AstryxTokens.space.s3)
        .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(lit ? ElderInk.lamp : ElderInk.veil))
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(lit ? .isSelected : [])
    }
}

/// 表の行が、上から順に落ちてくる。
private struct ElderLand: ViewModifier {
    let wait: Double
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var landed = false

    func body(content: Content) -> some View {
        content
            .opacity(landed || reduceMotion ? 1 : 0)
            .offset(y: landed || reduceMotion ? 0 : -AstryxTokens.space.s6)
            .onAppear {
                guard !reduceMotion else { return }
                withAnimation(.spring(response: 0.45, dampingFraction: 0.7).delay(wait)) { landed = true }
            }
    }
}

extension View {
    /// `turn` は何番目の行か。`every` は、次の行までの秒。
    func elderLand(_ turn: Int, every: Double = 0.25) -> some View { modifier(ElderLand(wait: 0.3 + Double(turn) * every)) }
}

/// 横の棒。出てくる時に、`from` から `value` まで伸びる。
struct ElderBar: View {
    var from = 0
    let value: Int
    let top: Int
    var lit = true
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var grown = false

    var body: some View {
        GeometryReader { space in
            let shown = grown || reduceMotion ? value : from
            Capsule().fill(ElderInk.veil).overlay(alignment: .leading) {
                Capsule().fill(lit ? ElderInk.lamp : ElderInk.soft)
                    .frame(width: shown <= 0 ? 0 : max(space.size.height, space.size.width * Double(shown) / Double(max(top, 1))))
            }
        }
        .frame(height: AstryxTokens.space.s5)
        .onAppear { withAnimation(reduceMotion ? nil : .easeOut(duration: 0.9).delay(0.4)) { grown = true } }
        .accessibilityHidden(true)
    }
}

/// カードの場面に置く、動かない長老の絵。
struct ElderPicture: View {
    let face: String
    let width: CGFloat

    var body: some View {
        Image("v13-" + face).resizable().scaledToFit().frame(width: width, height: width).accessibilityHidden(true)
    }
}

/// カードを並べる場面。長老の言葉は下、ボタンはいちばん下。
struct ElderPanel<Content: View, Footer: View>: View {
    let title: String
    var text = ""
    /// 題の上に立つ長老。いない場面では nil。
    var face: String?
    /// 表の画面でも、今日の四つの数を上に残す。
    var counts = false
    @ViewBuilder var content: Content
    @ViewBuilder var footer: Footer

    var body: some View {
        VStack(spacing: AstryxTokens.space.s4) {
            ScrollView {
                VStack(spacing: AstryxTokens.space.s3) {
                    if counts { ElderCount(inPanel: true) }
                    if let face { ElderFace(face: face).frame(height: 150).accessibilityHidden(true) }
                    if !title.isEmpty {
                        Text(ElderPath.phrased(title, lang: L10n.lang))
                            .font(ElderFont.title)
                            .multilineTextAlignment(.center)
                            .elderThick()
                            .elderRead(title)
                            .padding(.vertical, AstryxTokens.space.s4)
                            .accessibilityAddTraits(.isHeader)
                    }
                    content
                    if !text.isEmpty {
                        Text(ElderPath.phrased(text, lang: L10n.lang))
                            .font(ElderFont.words)
                            .multilineTextAlignment(.center)
                            .lineSpacing(AstryxTokens.space.s1)
                            .fixedSize(horizontal: false, vertical: true)
                            .elderThick()
                            .elderRead(text)
                            .padding(.top, AstryxTokens.space.s4)
                    }
                }
                .padding(.top, AstryxTokens.space.s4)
            }
            .padding(.top, AstryxTokens.size.borderWidth)   // 端から離すと、送った字が時計の下へ入らない
            VStack(spacing: AstryxTokens.space.s3) { footer }
        }
        .foregroundStyle(ElderInk.words)
        .padding(.horizontal, AstryxTokens.space.s5)
        .padding(.bottom, AstryxTokens.space.s4)
        .background(ElderInk.leaf.ignoresSafeArea())
        .environment(\.colorScheme, .dark)
    }
}

/// 台本の何行かを、順に話す。押すと次へ進む。最後の一行でボタンが出る。
struct ElderTalk: View {
    var scene: ElderScene = .now
    let ids: [String]
    /// AIの長老が書いた文。`ids` の同じ番目の代わりに出す。声は同一の長老の声（Qwen3-TTS /say）を取得して鳴らす。
    var said: [String] = []
    /// サーバー生成された長老の声（m4a）を取得する計画ID。
    var planID: String? = nil
    /// 長老の声が届かない時。音のない説法は出さず、録音のある話に替える。
    var onSilent: () -> Void = {}
    var source = ""
    var glasses: [Int] = []
    let button: String
    let onDone: () -> Void
    var declineButton: String?
    var onDecline: () -> Void = {}
    /// 話し終わると、押さなくても次へ進む。画面を押せば、待たずに進む。
    var flows = false
    var joy: ElderJoy?
    var hopsIn = false
    var steps: Int?
    /// 画面を消しても、最後まで話す。
    var carries = false
    /// 寝る前の話。話が進むほど、画面が暗くなる。
    var darkens = false
    @Environment(\.scenePhase) private var scenePhase
    @State private var index = 0
    @State private var left = false
    /// 画面が消えていて、声だけが先へ進んでいる。
    @State private var carried = false
    /// 長老が作った話の声が、鳴りはじめた。
    @State private var voiced = false
    @State private var voiceless = false

    /// 声が届くまで、話を始めない。
    private var awaitingVoice: Bool {
        planID != nil && index == 0 && !voiced && ElderVoice.isEnabled && !UIAccessibility.isVoiceOverRunning
    }

    /// 画面を読み上げている人は、自分の速さで進めるように、ボタンを出す。
    private var goesOn: Bool { flows && !UIAccessibility.isVoiceOverRunning }

    private var id: String { ids[min(index, ids.count - 1)] }
    private var isLast: Bool { index >= ids.count - 1 }
    private var text: String { awaitingVoice ? "……" : said.indices.contains(index) ? said[index] : ElderScript.text(id) }

    private var note: String? {
        index == said.count - 1 ? source : ElderScript.talkNote(ids, at: index)
    }

    var body: some View {
        ElderStage(scene: scene, face: ElderScript.lines[id]?.face ?? (index % 2 == 0 ? "happy" : "blink"), text: text,
                   lineID: id, note: note, steps: steps,
                   glass: glasses.indices.contains(index) ? glasses[index] : 0, joy: joy, hopsIn: hopsIn,
                   dim: darkens ? Double(index) / Double(ids.count) : 0) {
            if goesOn, isLast {
                Color.clear.frame(height: AstryxTokens.size.touch)
            } else if isLast {
                Button(button, action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
                if let declineButton {
                    Button(declineButton, action: onDecline).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-notnow")
                }
            } else {
                // ひとりでに進み、画面を押せば早く進む。字を出すのは、読み上げを使う人にだけ。
                Button(ui("next")) { advance() }.buttonStyle(ElderButtonStyle(faint: true)).opacity(UIAccessibility.isVoiceOverRunning ? 1 : 0.011)
                    .accessibilityIdentifier("elder-skip")
            }
        }
        .contentShape(Rectangle())
        .onTapGesture { advance() }
        .onChange(of: scenePhase) { phase in
            guard carries, ElderVoice.isEnabled else { return }
            if phase == .background {
                carried = true
                ElderVoice.shared.carry(ids, from: index) { index = $0 }
            } else if phase == .active, carried {
                ElderVoice.shared.letGo()
                carried = false
            }
        }
        .task(id: planID) {
            guard let planID, !planID.isEmpty, let owner = ChatClient.currentOwner(),
                  let base = ManagerConfig.baseURL else { return }
            let generation = AppState.shared.chatGeneration
            let revision = ElderMemory.load(for: owner).lotRevision
            let permitted: @MainActor () -> Bool = {
                guard !Task.isCancelled, ElderVoice.isEnabled, !UIAccessibility.isVoiceOverRunning,
                      id.hasPrefix("plan."), ChatClient.currentOwner() == owner,
                      AppState.shared.chatGeneration == generation, DailyWordPlan.current?.own == nil else { return false }
                let memory = ElderMemory.load(for: owner)
                guard memory.lotRevision == revision,
                      let current = ElderPath.planned(memory, on: ElderRecord.dayKey(), lang: L10n.lang) else { return false }
                return current.planId == planID && current.sermon == said
            }
            for _ in 0..<6 {
                guard permitted() else { return }
                let answer = await ChatClient(baseURL: base).elderPlanVoice(planID: planID, for: owner, permitted: permitted)
                guard permitted() else { return }
                switch answer {
                case .ready(let data):
                    ElderVoice.shared.playPlanAudio(data)
                    if ElderVoice.shared.speaking { voiced = true } else { voiceless = true }
                    return
                case .pending:
                    try? await Task.sleep(nanoseconds: 3_000_000_000)
                case .unavailable:
                    voiceless = true
                    return
                }
            }
        }
        .task(id: "\(index) \(carried) \(planID ?? "")") {
            guard !carried else { return }
            if awaitingVoice {
                for _ in 0..<50 where awaitingVoice && !voiceless {
                    try? await Task.sleep(nanoseconds: 100_000_000)
                }
                guard !Task.isCancelled else { return }
                if awaitingVoice { return onSilent() }
            }
            let wait = ElderVoice.shared.say(id, text: text)
            guard !isLast || goesOn else { return }
            try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
            if id.hasPrefix("plan."), index == said.count - 1 {
                await ElderVoice.shared.waitForPlanAudio()
            }
            if !Task.isCancelled, !carried { advance() }
        }
        .onDisappear {
            if carries { ElderVoice.shared.letGo() }
            ElderVoice.shared.hush()
        }
    }

    private func advance() {
        guard !awaitingVoice else { return }
        guard !isLast else {
            // 続けて押しても、次へ進むのは一度だけ。
            if goesOn, !left {
                left = true
                onDone()
            }
            return
        }
        withAnimation { index += 1 }
        if glasses.indices.contains(index), glasses[index] == 3, glasses[index - 1] != 3 { ElderVoice.shared.drop() }
    }
}

/// いくつ終わったかを、点か棒で見せる。
struct ElderSteps: View {
    let done: Int
    let all: Int
    var numbers = false
    /// 次に灯る印。最初の一滴のあと、明日の場所を見せる。
    var next: Int?
    /// 札が守った、休みの日。
    var rests: Set<Int> = []

    private var restMark: String { L10n.t6(ko: "쉼", ja: "休", en: "R", es: "D", fr: "R", de: "R", ptBR: "D") }

    var body: some View {
        HStack(spacing: AstryxTokens.space.s1_5) {
            ForEach(1...all, id: \.self) { step in
                let lit = step <= done, rest = rests.contains(step)
                if numbers {
                    Text(rest ? restMark : "\(step)").font(ElderFont.small.monospacedDigit())
                        .foregroundStyle(lit || rest ? ElderInk.onLamp : ElderInk.words)
                        .frame(width: AstryxTokens.space.s8, height: AstryxTokens.space.s8)
                        .background(Circle().fill(rest ? ElderInk.lamp : lit ? ElderInk.water : ElderInk.veil))
                        .overlay {
                            if step == next { Circle().strokeBorder(ElderInk.lamp, lineWidth: AstryxTokens.size.selectedBorderWidth) }
                        }
                        .modifier(ElderPop(value: lit))
                } else {
                    Capsule().fill(lit ? ElderInk.lamp : ElderInk.words.opacity(0.3)).frame(height: AstryxTokens.space.s2)
                }
            }
        }
        .animation(.easeOut(duration: AstryxTokens.duration.medium), value: done)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(done) / \(all)")
    }
}

/// 押すだけの問い。文字は打たせない。
struct ElderAsk: View {
    let id: String
    let choices: [(key: String, label: String)]
    /// 答えずに進む道。とばせる問いだけに渡す。
    var onSkip: (() -> Void)?
    let onPick: (String) -> Void

    var body: some View {
        ElderStage(face: "happy", text: ElderScript.text(id)) {
            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: AstryxTokens.space.s2) {
                ForEach(choices, id: \.key) { choice in
                    Button(choice.label) {
                        ElderVoice.shared.bell()
                        onPick(choice.key)
                    }
                    .buttonStyle(ElderButtonStyle(quiet: true))
                    .accessibilityIdentifier("elder-pick-\(choice.key)")
                }
            }
            if let onSkip {
                Button(ui("skip"), action: onSkip).buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-ask-skip")
            }
        }
        .task { ElderVoice.shared.say(id) }
    }
}
