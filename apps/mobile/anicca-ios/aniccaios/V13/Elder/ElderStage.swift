import SwiftUI

@MainActor func ui(_ id: String) -> String { ElderScript.ui(id) }

/// 長老の部屋の一場面。上に絵と長老、下の地面に言葉とボタン。すべての場面がこの形を使う。
struct ElderStage<Center: View, Footer: View>: View {
    var scene: ElderScene = .now
    let face: String
    let text: String
    var note: String?
    var deep = false
    var glass = 0
    var ring: Double?
    /// 声のボタンを右上に出す。ホームは自分で並べ、座っている間は出さない。
    var speaker = true
    @ViewBuilder var center: Center
    @ViewBuilder var footer: Footer

    var body: some View {
        GeometryReader { space in
            let ground = max(space.size.height * 0.42, 300)
            ZStack(alignment: .bottom) {
                scene.ground
                Image(scene.image)
                    .resizable().scaledToFill()
                    .frame(width: space.size.width, height: space.size.height - ground + space.safeAreaInsets.top)
                    .clipped()
                    .frame(maxHeight: .infinity, alignment: .top)
                    .offset(y: -space.safeAreaInsets.top)   // 時計の下まで空を続ける
                    .accessibilityHidden(true)
                VStack(spacing: AstryxTokens.space.s0) {
                    ZStack(alignment: .bottom) {
                        center
                            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
                        HStack(alignment: .bottom, spacing: AstryxTokens.space.s2) {
                            if glass > 0 {
                                ElderGlass(state: glass).frame(width: space.size.width * 0.3)
                            }
                            ZStack {
                                if let ring { ElderRing(progress: ring).padding(-AstryxTokens.space.s6) }
                                ElderFace(face: face, deep: deep)
                            }
                            .frame(width: space.size.width * (glass > 0 ? 0.36 : 0.46))
                        }
                        .animation(.easeInOut(duration: AstryxTokens.duration.medium), value: glass > 0)
                    }
                    .frame(height: max(0, space.size.height - ground))
                    ElderWords(text: text, note: note) { footer }
                        .frame(height: ground)
                }
            }
            .frame(width: space.size.width, height: space.size.height)
            .overlay(alignment: .topTrailing) {
                if speaker { ElderSpeaker().padding(.horizontal, AstryxTokens.space.s3).padding(.top, AstryxTokens.space.s2) }
            }
        }
        .background(scene.ground.ignoresSafeArea())
        .environment(\.colorScheme, .dark)
    }
}

extension ElderStage where Center == EmptyView {
    init(scene: ElderScene = .now, face: String, text: String, note: String? = nil, deep: Bool = false,
         glass: Int = 0, ring: Double? = nil, speaker: Bool = true, @ViewBuilder footer: () -> Footer) {
        self.init(scene: scene, face: face, text: text, note: note, deep: deep, glass: glass, ring: ring, speaker: speaker,
                  center: { EmptyView() }, footer: footer)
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
                .font(AstryxTokens.font.label)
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
    @ViewBuilder var footer: Footer
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        VStack(spacing: AstryxTokens.space.s3) {
            ViewThatFits(in: .vertical) {
                words
                ScrollView { words }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            footer
        }
        .padding(.horizontal, AstryxTokens.space.s5)
        .padding(.top, AstryxTokens.space.s4)
        .padding(.bottom, AstryxTokens.space.s4)
    }

    private var words: some View {
        VStack(spacing: AstryxTokens.space.s2) {
            Text(text)
                .font(AstryxTokens.font.heading3)
                .foregroundStyle(ElderInk.words)
                .multilineTextAlignment(.center)
                .lineSpacing(AstryxTokens.space.s1)
                .fixedSize(horizontal: false, vertical: true)
                .id(text)
                .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: AstryxTokens.space.s3)))
                .accessibilityIdentifier("elder-words")
            if let note, !note.isEmpty {
                Text(note)
                    .font(AstryxTokens.font.supporting)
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
            Text(title).font(AstryxTokens.font.supporting).foregroundStyle(ElderInk.soft)
            Text(detail).font(AstryxTokens.font.label).foregroundStyle(ElderInk.words)
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(AstryxTokens.space.s3)
        .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
        .overlay {
            if lit { RoundedRectangle(cornerRadius: AstryxTokens.radius.element).strokeBorder(ElderInk.lamp, lineWidth: AstryxTokens.size.selectedBorderWidth) }
        }
        .accessibilityElement(children: .combine)
    }
}

/// カードを並べる場面。長老の言葉は下、ボタンはいちばん下。
struct ElderPanel<Content: View, Footer: View>: View {
    let title: String
    var text = ""
    @ViewBuilder var content: Content
    @ViewBuilder var footer: Footer

    var body: some View {
        VStack(spacing: AstryxTokens.space.s4) {
            ScrollView {
                VStack(spacing: AstryxTokens.space.s3) {
                    Text(title)
                        .font(AstryxTokens.font.heading2)
                        .multilineTextAlignment(.center)
                        .padding(.vertical, AstryxTokens.space.s4)
                        .accessibilityAddTraits(.isHeader)
                    content
                    if !text.isEmpty {
                        Text(text)
                            .font(AstryxTokens.font.heading3)
                            .multilineTextAlignment(.center)
                            .lineSpacing(AstryxTokens.space.s1)
                            .fixedSize(horizontal: false, vertical: true)
                            .padding(.top, AstryxTokens.space.s4)
                    }
                }
                .padding(.top, AstryxTokens.space.s8)
            }
            VStack(spacing: AstryxTokens.space.s3) { footer }
        }
        .foregroundStyle(ElderInk.words)
        .padding(.horizontal, AstryxTokens.space.s5)
        .padding(.bottom, AstryxTokens.space.s4)
        .background(ElderScene.now.ground.ignoresSafeArea())
        .environment(\.colorScheme, .dark)
    }
}

/// 台本の何行かを、順に話す。押すと次へ進む。最後の一行でボタンが出る。
struct ElderTalk: View {
    var scene: ElderScene = .now
    let ids: [String]
    var glasses: [Int] = []
    let button: String
    let onDone: () -> Void
    var declineButton: String?
    var onDecline: () -> Void = {}
    @State private var index = 0

    private var id: String { ids[min(index, ids.count - 1)] }
    private var isLast: Bool { index >= ids.count - 1 }

    var body: some View {
        ElderStage(scene: scene, face: ElderScript.lines[id]?.face ?? "happy", text: ElderScript.text(id),
                   note: ids.count > 2 && !isLast ? "\(index + 1) / \(ids.count)" : nil,
                   glass: glasses.indices.contains(index) ? glasses[index] : 0) {
            if isLast {
                Button(button, action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-next")
                if let declineButton {
                    Button(declineButton, action: onDecline).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-notnow")
                }
            } else {
                Button(ui("next")) { advance() }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-skip")
            }
        }
        .contentShape(Rectangle())
        .onTapGesture { advance() }
        .task(id: index) {
            let wait = ElderVoice.shared.say(id)
            guard !isLast else { return }
            try? await Task.sleep(nanoseconds: UInt64(wait * 1_000_000_000))
            if !Task.isCancelled { advance() }
        }
        .onDisappear { ElderVoice.shared.hush() }
    }

    private func advance() {
        guard !isLast else { return }
        withAnimation { index += 1 }
        if glasses.indices.contains(index), glasses[index] == 3, glasses[index - 1] != 3 { ElderVoice.shared.drop() }
    }
}

/// 押すだけの問い。文字は打たせない。
struct ElderAsk: View {
    let id: String
    let choices: [(key: String, label: String)]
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
        }
        .task { ElderVoice.shared.say(id) }
    }
}
