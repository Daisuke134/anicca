// astryx-exception-file: the shared picture is a drawing of one fixed size (360 x 450). Its proportions belong to the picture; text, colors and spacing come from ElderFont, ElderInk and AstryxTokens.
import SwiftUI
import UIKit

/// 友だちに見せる一枚。長老、水がめ、修行した日の数だけ。悩みや答えは、ここへ渡さない。
struct ElderSharePicture: View {
    static let size = CGSize(width: 360, height: 450)
    let surface: ElderShareButton.Surface
    let days: Int
    let fill: Double
    private let scene = ElderScene.now

    private var label: String {
        if surface == .seven {
            return L10n.t6(ja: "日つづけて、心を見た", en: "days of watching my mind", es: "días seguidos observando mi mente",
                           fr: "jours de suite à observer mon esprit", de: "Tage in Folge den Geist beobachtet", ptBR: "dias seguidos observando a mente")
        }
        let one = days == 1
        return L10n.t6(ja: "日、心を見た", en: one ? "day of watching my mind" : "days of watching my mind",
                       es: one ? "día observando mi mente" : "días observando mi mente", fr: one ? "jour à observer mon esprit" : "jours à observer mon esprit",
                       de: one ? "Tag den Geist beobachtet" : "Tage den Geist beobachtet", ptBR: one ? "dia observando a mente" : "dias observando a mente")
    }

    var body: some View {
        VStack(spacing: AstryxTokens.space.s2) {
            HStack(alignment: .bottom, spacing: AstryxTokens.space.s0) {
                // 動く長老（Rive）は絵に写らないので、止まった絵を使う。
                Image("v13-excited").resizable().scaledToFit().frame(width: 200, height: 200)
                ElderJarArt(fill: fill).frame(width: 120)
            }
            Text("\(days)").font(ElderFont.huge).elderThick(1.3)
            Text(label).font(ElderFont.title).elderThick().multilineTextAlignment(.center)
            Text(L10n.t6(ja: "アニッチャ", en: "Anicca", es: "Anicca", fr: "Anicca", de: "Anicca", ptBR: "Anicca"))
                .font(ElderFont.label).elderThick().foregroundStyle(ElderInk.soft)
        }
        .foregroundStyle(ElderInk.words)
        .padding(AstryxTokens.space.s4)
        .frame(width: Self.size.width, height: Self.size.height)
        .background {
            ZStack {
                scene.ground
                Image(scene.image).resizable().scaledToFill()
                ElderInk.shade
                // 絵の中の犬や道が、数と言葉に重ならないようにする。
                LinearGradient(stops: [.init(color: .clear, location: 0.42), .init(color: scene.ground, location: 0.64)], startPoint: .top, endPoint: .bottom)
            }
        }
        .clipped()
        .environment(\.colorScheme, .dark)
        .environment(\.dynamicTypeSize, .large)
    }

    @MainActor func render() -> Image? {
        renderUIImage().map(Image.init(uiImage:))
    }

    @MainActor func renderUIImage() -> UIImage? {
        let renderer = ImageRenderer(content: self)
        renderer.scale = 3
        return renderer.uiImage
    }
}

/// 「友だちに見せる」。絵と、店へのリンクが入った文を、iPhoneの共有の画面へ渡す。
struct ElderShareButton: View {
    /// 押した画面。リンクの ct と計測を、この名前で分ける。
    enum Surface: String { case seven, jar

        /// サイトの入口。ct を残したまま、その人の国の App Store へ送る。
        var link: String { "https://aniccaai.com/go/anicca?ct=app_\(rawValue)" }
    }

    let surface: Surface
    let days: Int
    let fill: Double
    @State private var picture: UIImage?
    @State private var sharing = false

    private var message: String {
        L10n.t6(ja: "いっしょに、1分だけ座らない？", en: "Want to sit with me for just one minute?", es: "¿Te sientas conmigo solo un minuto?",
                fr: "Tu veux t’asseoir avec moi, juste une minute ?", de: "Magst du nur eine Minute mit mir sitzen?", ptBR: "Quer sentar comigo só por um minuto?")
            + "\n" + surface.link
    }

    var body: some View {
        ZStack {
            if let picture {
                Button {
                    guard !sharing else { return }
                    V13Analytics.shareTapped(surface.rawValue)
                    sharing = true
                } label: {
                    Label(L10n.t6(ja: "友だちに見せる", en: "Show a friend", es: "Enseñar a un amigo", fr: "Montrer à un proche",
                                  de: "Freunden zeigen", ptBR: "Mostrar a um amigo"), systemImage: "square.and.arrow.up")
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("elder-share")
                .sheet(isPresented: $sharing) {
                    ShareSheet(items: [picture, message], onComplete: {
                        V13Analytics.shareCompleted(surface.rawValue)
                    }, onPresented: {
                        V13Analytics.sharePresented(surface.rawValue)
                    })
                }
            }
        }
        .onAppear { picture = ElderSharePicture(surface: surface, days: days, fill: fill).renderUIImage() }
    }
}
