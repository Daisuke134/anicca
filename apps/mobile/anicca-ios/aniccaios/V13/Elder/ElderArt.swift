// astryx-exception-file: the painted room (sky, ground, mascot, glass, water jar) is a drawing. Its colors and sizes belong to the picture that 成田さん approved on 2026-12-25; text, spacing and touch sizes still come from AstryxTokens.
import SwiftUI

/// 時刻で変わる長老の部屋。上に絵、下に地面。言葉は地面の上に置く。
enum ElderScene: Equatable {
    case morning, outdoors, night

    init(hour: Int) {
        switch hour {
        case 4..<10: self = .morning
        case 10..<18: self = .outdoors
        default: self = .night
        }
    }

    static var now: ElderScene { ElderScene(hour: Calendar.current.component(.hour, from: Date())) }

    /// 長老を描いていない絵。前に立つ長老は ElderFace だけなので、背景には描かない。
    var image: String {
        switch self {
        case .morning: return "elder-room-morning"
        case .outdoors: return "elder-room-outdoors"
        case .night: return "elder-room-night"
        }
    }

    var ground: Color {
        switch self {
        case .morning: return Color(red: 0.478, green: 0.263, blue: 0.169)
        case .outdoors: return Color(red: 0.490, green: 0.275, blue: 0.188)
        case .night: return Color(red: 0.200, green: 0.141, blue: 0.247)
        }
    }
}

enum ElderInk {
    static let words = Color.white
    static let soft = Color.white.opacity(0.78)
    static let veil = Color.white.opacity(0.13)
    static let lamp = Color(red: 0.902, green: 0.635, blue: 0.235)
    static let lampEdge = Color(red: 0.663, green: 0.427, blue: 0.094)
    static let onLamp = Color(red: 0.122, green: 0.129, blue: 0.169)
    static let water = Color(red: 0.486, green: 0.769, blue: 0.863)
    static let clay = Color(red: 0.788, green: 0.541, blue: 0.357)
    static let clayEdge = Color(red: 0.663, green: 0.427, blue: 0.267)
    static let hollow = Color(red: 0.235, green: 0.165, blue: 0.125)
    static let shade = Color.black.opacity(0.42)
    static let dusk = Color.black.opacity(0.72)
    static let snowEdge = Color(red: 0.725, green: 0.702, blue: 0.651)
    static let glow = Color(red: 0.969, green: 0.812, blue: 0.525)
    /// 水がめ、道、覚えたことなど、カードの場面の緑。
    static let leaf = Color(red: 0.106, green: 0.231, blue: 0.169)
    /// 寝る前の話の、終わりの暗さ。#07060c
    static let sleep = Color(red: 0.027, green: 0.024, blue: 0.047)
}

/// 見本と同じ、丸い文字。日本語は iPhone に入っているヒラギノ丸ゴ、ほかの言語は丸い欧文。字の大きさの設定にも従う。
enum ElderFont {
    static let words = make(21, .title3)
    /// 修行の最中の、大きなボタンと時計。
    static let big = make(26, .title)
    static let title = make(23, .title2)
    static let label = make(17, .body)
    static let count = make(18, .headline)
    static let small = make(14, .footnote)
    static let huge = make(66, .largeTitle)

    private static func make(_ size: CGFloat, _ style: Font.TextStyle) -> Font {
        if L10n.lang == "ja" { return .custom("HiraMaruProN-W4", size: size, relativeTo: style).bold() }
        return size > 60 ? .system(size: size, weight: .heavy, design: .rounded) : .system(style, design: .rounded).weight(.bold)
    }
}

/// 丸い字は細いものしか iPhone に入っていない。日本語だけ、少しずらして重ね、見本と同じ太さにする。
private struct ElderThick: ViewModifier {
    let by: CGFloat

    @ViewBuilder func body(content: Content) -> some View {
        if L10n.lang == "ja" {
            content.offset(x: -by).overlay { content.offset(x: by).accessibilityHidden(true).allowsHitTesting(false) }
        } else {
            content
        }
    }
}

extension View {
    func elderThick(_ by: CGFloat = 0.4) -> some View { modifier(ElderThick(by: by)) }

    /// 重ねた字と、切れ目のしるしを、読み上げでは一つの文にする。
    func elderRead(_ text: String) -> some View {
        accessibilityElement(children: .ignore).accessibilityLabel(text).accessibilityAddTraits(.isStaticText)
    }
}

/// 部屋の中のボタン。すすむ＝灯りの色、ほかの道＝白、いつでもある入口＝うすい色。
struct ElderButtonStyle: ButtonStyle {
    var quiet = false
    var faint = false
    /// もう終えたもの。水の色で、影がない。
    var done = false
    /// 修行の最中の「気づいた」「押す」。画面を見なくても押せる大きさ。
    var big = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func makeBody(configuration: Configuration) -> some View {
        let shape = Capsule()
        let down = configuration.isPressed && !reduceMotion
        configuration.label
            .font(big ? ElderFont.big : ElderFont.label)
            .multilineTextAlignment(.center)
            .elderThick()
            .foregroundStyle(faint ? ElderInk.words : ElderInk.onLamp)
            .padding(.horizontal, AstryxTokens.space.s4)
            .padding(.vertical, AstryxTokens.space.s2)
            .frame(maxWidth: .infinity, minHeight: big ? AstryxTokens.size.touch * 3 : AstryxTokens.size.touch)
            .background(shape.fill(done ? ElderInk.water : faint ? ElderInk.veil : quiet ? ElderInk.words : ElderInk.lamp))
            .offset(y: down && !faint ? 4 : 0)
            .background { if !faint, !done { shape.fill(quiet ? ElderInk.snowEdge : ElderInk.lampEdge).offset(y: 5) } }
            .opacity(configuration.isPressed && faint ? 0.6 : 1)
            .contentShape(shape)
            .animation(reduceMotion ? nil : .easeOut(duration: AstryxTokens.duration.fast), value: configuration.isPressed)
    }
}

/// 長老の顔。動く絵にある表情は Rive、ない表情（目を閉じる・悲しむ）は静止画で出す。
struct ElderFace: View {
    let face: String
    var deep = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var breathing = false
    @State private var lift: CGFloat = 0

    /// 息の半分の長さ。見本と同じで、4.6秒で吸い、4.6秒で吐く。言葉もこの長さで替わる。
    static let halfBreath = 4.6

    private var state: Int? { ["happy": 0, "sleepy": 2, "laughing": 3, "excited": 4][face] }

    var body: some View {
        // 枠は長老の体の形。絵のまわりの余白は枠の外へ出すので、足はいつも枠の下に着く。
        Color.clear
            .aspectRatio(757.0 / 1025.0, contentMode: .fit)
            .overlay {
                GeometryReader { g in
                    let side = g.size.width * (state == nil ? 1.585 : 1.72)
                    let sink = g.size.width * (state == nil ? 0.225 : 0.379)
                    Group {
                        if let state { AniccaMascotRive(mascotState: state) } else { Image("v13-" + face).resizable().scaledToFit() }
                    }
                    .frame(width: side, height: side)
                    .position(x: g.size.width / 2, y: g.size.height + sink - side / 2)
                }
            }
        .scaleEffect(x: breathing ? (deep ? 1.14 : 1.015) : 1, y: breathing ? (deep ? 1.14 : 0.985) : 1, anchor: .bottom)
        .animation(reduceMotion ? nil : .easeInOut(duration: deep ? Self.halfBreath : 3.6).repeatForever(autoreverses: true), value: breathing)
        .modifier(ElderSway())
        .offset(y: lift)
        .task {
            // 置き場所が決まってから息を始める。同時だと、場所の移動までくり返して、長老が浮いて見える。
            try? await Task.sleep(nanoseconds: 100_000_000)
            breathing = !reduceMotion
        }
        .task(id: face) {
            // うれしい顔の時は、ひとつ跳ねる。
            guard !reduceMotion, ["excited", "laughing"].contains(face) else { return }
            withAnimation(.easeOut(duration: 0.18)) { lift = -30 }
            try? await Task.sleep(nanoseconds: 180_000_000)
            withAnimation(.spring(response: 0.35, dampingFraction: 0.5)) { lift = 0 }
        }
        .accessibilityHidden(true)
    }
}

/// 声が出ている間だけ、体が小さくゆれる。
struct ElderSway: ViewModifier {
    @ObservedObject var voice = ElderVoice.shared
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func body(content: Content) -> some View {
        let sways = voice.speaking && !reduceMotion
        TimelineView(.animation(minimumInterval: 1.0 / 30, paused: !sways)) { time in
            content.rotationEffect(.degrees(sways ? sin(time.date.timeIntervalSinceReferenceDate * 7) * 1.2 : 0), anchor: .bottom)
        }
    }
}

/// 修行がひとつできた時の動き。鐘の輪が広がり、しずくがはじけ、一滴が上の記録へ飛ぶ。
struct ElderJoy: View {
    /// 飛んでいく先の記録。0から順に、気づき、瞑想、善行、五戒。nil なら飛ばない。
    var tile: Int?
    /// 始まりの鐘と、途中でやめた時は、輪だけ。
    var drops = true
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var out = false
    @State private var landed = false

    var body: some View {
        GeometryReader { g in
            let from = CGPoint(x: g.size.width / 2, y: g.size.height * 0.44)
            if !reduceMotion {
                Circle().stroke(ElderInk.words, lineWidth: 3).frame(width: 60, height: 60)
                    .scaleEffect(out ? 5 : 0.4).opacity(out ? 0 : 0.9).position(from)
                    .animation(.easeOut(duration: 1.8), value: out)
                ForEach(0..<(drops ? 12 : 0), id: \.self) { i in
                    let angle = Double(i) / 12 * 2 * .pi, reach = Double(90 + i % 3 * 38)
                    Image(systemName: "drop.fill").foregroundStyle(ElderInk.water)
                        .offset(x: out ? cos(angle) * reach : 0, y: out ? sin(angle) * reach - 30 : 0)
                        .opacity(out ? 0 : 1).position(from)
                        .animation(.easeOut(duration: 1), value: out)
                }
                if let tile {
                    Image(systemName: "drop.fill").font(.title).foregroundStyle(ElderInk.water)
                        .position(x: landed ? g.size.width * [0.14, 0.38, 0.62, 0.86][tile] : from.x, y: landed ? g.size.height * 0.11 : from.y)
                        .opacity(landed ? 0 : 1)
                        .animation(.easeIn(duration: 0.7), value: landed)
                }
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
        .task {
            try? await Task.sleep(nanoseconds: 60_000_000)
            out = true
            landed = true
        }
    }
}

/// 数が増えた時に、一度だけふくらむ。
struct ElderPop<Value: Equatable>: ViewModifier {
    let value: Value
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var big = false

    func body(content: Content) -> some View {
        content.scaleEffect(big ? 1.16 : 1)
            .onChange(of: value) { _ in
                guard !reduceMotion else { return }
                withAnimation(.easeOut(duration: 0.15).delay(0.6)) { big = true }
                withAnimation(.spring(response: 0.35, dampingFraction: 0.5).delay(0.8)) { big = false }
            }
    }
}

/// 割れるコップ。0は出さない、1はそのまま、2はひび、3は割れた。
struct ElderGlass: View {
    let state: Int

    private struct Half: Shape {
        let left: Bool
        func path(in r: CGRect) -> Path {
            func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: r.minX + x / 150 * r.width, y: r.minY + y / 140 * r.height) }
            var path = Path()
            path.move(to: p(75, 28))
            path.addLine(to: p(left ? 29 : 121, 28))
            path.addLine(to: p(left ? 38 : 112, 122))
            path.addQuadCurve(to: p(left ? 50 : 100, 128), control: p(left ? 40 : 110, 128))
            path.addLine(to: p(75, 128))
            for (x, y) in [(82.0, 104.0), (71, 80), (83, 54)] { path.addLine(to: p(x, y)) }
            path.closeSubpath()
            return path
        }
    }

    private struct Crack: Shape {
        func path(in r: CGRect) -> Path {
            var path = Path()
            for (i, q) in [(75.0, 36.0), (83, 54), (71, 80), (82, 104), (75, 128)].enumerated() {
                let point = CGPoint(x: r.minX + q.0 / 150 * r.width, y: r.minY + q.1 / 140 * r.height)
                if i == 0 { path.move(to: point) } else { path.addLine(to: point) }
            }
            return path
        }
    }

    var body: some View {
        ZStack {
            Half(left: true).fill(Color(red: 0.765, green: 0.902, blue: 0.941))
                .rotationEffect(.degrees(state == 3 ? -24 : 0), anchor: .bottomLeading).offset(x: state == 3 ? -12 : 0)
            Half(left: false).fill(Color(red: 0.561, green: 0.780, blue: 0.863))
                .rotationEffect(.degrees(state == 3 ? 28 : 0), anchor: .bottomTrailing).offset(x: state == 3 ? 12 : 0)
            if state < 3 {
                GeometryReader { g in
                    Ellipse().fill(Color(red: 0.914, green: 0.973, blue: 0.988))
                        .frame(width: g.size.width * 0.613, height: g.size.height * 0.143)
                        .position(x: g.size.width / 2, y: g.size.height * 0.2)
                    Ellipse().fill(Color(red: 0.353, green: 0.655, blue: 0.769))
                        .frame(width: g.size.width * 0.507, height: g.size.height * 0.1)
                        .position(x: g.size.width / 2, y: g.size.height * 0.214)
                }
            }
            if state == 2 { Crack().stroke(Color(red: 0.122, green: 0.247, blue: 0.302), style: StrokeStyle(lineWidth: 3, lineCap: .round, lineJoin: .round)) }
        }
        .aspectRatio(150 / 140, contentMode: .fit)
        .animation(.easeIn(duration: AstryxTokens.duration.medium), value: state)
        .accessibilityHidden(true)
    }
}

/// 水がめ。`fill` は 0 から 1。
struct ElderJarArt: View {
    let fill: Double
    var falling = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var wave = false

    struct Silhouette: Shape {
        func path(in r: CGRect) -> Path {
            func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: r.minX + x / 200 * r.width, y: r.minY + y / 190 * r.height) }
            var path = Path()
            path.move(to: p(62, 42))
            path.addLine(to: p(138, 42))
            path.addQuadCurve(to: p(152, 68), control: p(136, 56))
            path.addQuadCurve(to: p(178, 122), control: p(178, 88))
            path.addQuadCurve(to: p(134, 182), control: p(178, 174))
            path.addLine(to: p(66, 182))
            path.addQuadCurve(to: p(22, 122), control: p(22, 174))
            path.addQuadCurve(to: p(48, 68), control: p(22, 88))
            path.addQuadCurve(to: p(62, 42), control: p(64, 56))
            path.closeSubpath()
            return path
        }
    }

    private struct Water: Shape {
        var level: Double
        var shift: Double
        var animatableData: AnimatablePair<Double, Double> {
            get { AnimatablePair(level, shift) }
            set { level = newValue.first; shift = newValue.second }
        }
        func path(in r: CGRect) -> Path {
            let top = r.minY + r.height * (0.95 - 0.66 * level)
            var path = Path()
            path.move(to: CGPoint(x: r.minX, y: r.maxY))
            for step in 0...40 {
                let x = Double(step) / 40
                path.addLine(to: CGPoint(x: r.minX + r.width * x, y: top + sin(x * .pi * 4 + shift * .pi * 2) * r.height * 0.018))
            }
            path.addLine(to: CGPoint(x: r.maxX, y: r.maxY))
            path.closeSubpath()
            return path
        }
    }

    var body: some View {
        GeometryReader { g in
            ZStack {
                Silhouette().fill(ElderInk.hollow)
                Water(level: fill, shift: wave ? 1 : 0).fill(ElderInk.water).clipShape(Silhouette())
                Silhouette().stroke(ElderInk.clayEdge, lineWidth: g.size.width * 0.045)
                Ellipse().fill(Color(red: 0.878, green: 0.651, blue: 0.471))
                    .frame(width: g.size.width * 0.44, height: g.size.height * 0.095).position(x: g.size.width / 2, y: g.size.height * 0.21)
                Ellipse().fill(ElderInk.hollow)
                    .frame(width: g.size.width * 0.34, height: g.size.height * 0.063).position(x: g.size.width / 2, y: g.size.height * 0.21)
                if falling {
                    Image(systemName: "drop.fill").font(.title).foregroundStyle(ElderInk.water)
                        .position(x: g.size.width / 2, y: g.size.height * 0.02)
                        .transition(.asymmetric(insertion: .opacity, removal: .offset(y: g.size.height * 0.3).combined(with: .opacity)))
                }
            }
        }
        .aspectRatio(200 / 190, contentMode: .fit)
        .animation(reduceMotion ? nil : .spring(response: 0.7, dampingFraction: 0.6), value: fill)
        .animation(reduceMotion ? nil : .linear(duration: 3.2).repeatForever(autoreverses: false), value: wave)
        .onAppear { wave = !reduceMotion }
        .accessibilityHidden(true)
    }
}

/// 座っている間の輪。
struct ElderRing: View {
    let progress: Double

    var body: some View {
        ZStack {
            Circle().stroke(ElderInk.veil, lineWidth: 7)
            Circle().trim(from: 0, to: min(1, max(0, progress)))
                .stroke(ElderInk.lamp, style: StrokeStyle(lineWidth: 7, lineCap: .round))
                .rotationEffect(.degrees(-90))
        }
        .accessibilityHidden(true)
    }
}

/// 久しぶりに開いた人へ。夜空で、雲が左右に開いて、満月が出る。
struct ElderMoonOpens: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var open = false

    var body: some View {
        ZStack {
            Circle().fill(ElderInk.glow).frame(width: 96, height: 96).shadow(color: ElderInk.glow, radius: open ? 28 : 0)
            cloud.offset(x: open ? -130 : -26)
            cloud.offset(x: open ? 130 : 26, y: 12)
        }
        .opacity(open || reduceMotion ? 1 : 0.8)
        .frame(maxWidth: .infinity)
        .accessibilityHidden(true)
        .allowsHitTesting(false)
        .onAppear { withAnimation(reduceMotion ? nil : .easeInOut(duration: 3).delay(0.4)) { open = true } }
    }

    private var cloud: some View {
        ZStack {
            Capsule().frame(width: 120, height: 40)
            Circle().frame(width: 56, height: 56).offset(x: -14, y: -16)
            Circle().frame(width: 44, height: 44).offset(x: 22, y: -12)
        }
        .foregroundStyle(ElderScene.night.ground)
    }
}
