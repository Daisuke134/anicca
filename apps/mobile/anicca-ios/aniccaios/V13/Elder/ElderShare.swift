// astryx-exception-file: the shared picture is a drawing of one fixed size (360 x 450). Its proportions belong to the picture; text, colors and spacing come from ElderFont, ElderInk and AstryxTokens.
import SwiftUI

/// 友だちに見せる一枚と、「いっしょに座ろう」の招待カード。悩みや答えは、ここへ渡さない。
struct ElderSharePicture: View {
    static let size = CGSize(width: 360, height: 450)
    let surface: ElderShareButton.Surface
    var days: Int = 0
    var fill: Double = 0
    private let scene = ElderScene.now

    private var label: String {
        if surface == .seven {
            return L10n.t6(ko: "일 연속, 마음을 보았다", ja: "日つづけて、心を見た", en: "days of watching my mind", es: "días seguidos observando mi mente",
                           fr: "jours de suite à observer mon esprit", de: "Tage in Folge den Geist beobachtet", ptBR: "dias seguidos observando a mente")
        }
        let one = days == 1
        return L10n.t6(ko: "일, 마음을 보았다", ja: "日、心を見た", en: one ? "day of watching my mind" : "days of watching my mind",
                       es: one ? "día observando mi mente" : "días observando mi mente", fr: one ? "jour à observer mon esprit" : "jours à observer mon esprit",
                       de: one ? "Tag den Geist beobachtet" : "Tage den Geist beobachtet", ptBR: one ? "dia observando a mente" : "dias observando a mente")
    }

    private var friendSubtitle: String {
        L10n.t6(ko: "하루 1분, 노스님과 마음 들여다보기", ja: "1日1分、長老と心を見る", en: "One minute a day with the elder",
                es: "Un minuto al día con el anciano", fr: "Une minute par jour avec l’ancien",
                de: "Eine Minute am Tag mit dem Ältesten", ptBR: "Um minuto por dia com o ancião")
    }

    var body: some View {
        VStack(spacing: AstryxTokens.space.s2) {
            if surface == .friend {
                // 動く長老（Rive）は絵に写らないので、止まった絵を使う。
                Image("v13-happy").resizable().scaledToFit().frame(width: 220, height: 220)
                Text(ElderShareButton.friendHeadline).font(ElderFont.title).elderThick().multilineTextAlignment(.center)
                Text(friendSubtitle).font(ElderFont.label).elderThick().multilineTextAlignment(.center)
            } else {
                HStack(alignment: .bottom, spacing: AstryxTokens.space.s0) {
                    // 動く長老（Rive）は絵に写らないので、止まった絵を使う。
                    Image("v13-excited").resizable().scaledToFit().frame(width: 200, height: 200)
                    ElderJarArt(fill: fill).frame(width: 120)
                }
                Text("\(days)").font(ElderFont.huge).elderThick(1.3)
                Text(label).font(ElderFont.title).elderThick().multilineTextAlignment(.center)
            }
            Text(L10n.t6(ko: "아니짜", ja: "アニッチャ", en: "Anicca", es: "Anicca", fr: "Anicca", de: "Anicca", ptBR: "Anicca"))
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
        let renderer = ImageRenderer(content: self)
        renderer.scale = 3
        return renderer.uiImage.map(Image.init(uiImage:))
    }
}

/// 「友だちに見せる」と「いっしょに座ろう」。絵と、店へのリンクが入った文を、iPhoneの共有の画面へ渡す。
struct ElderShareButton: View {
    /// 押した画面。リンクの ct と計測を、この名前で分ける。
    enum Surface: String { case seven, jar, friend

        /// サイトの入口。ct を残したまま、その人の国の App Store へ送る。
        var link: String { "https://aniccaai.com/go/anicca?ct=app_\(rawValue)" }
    }

    let surface: Surface
    var days: Int = 0
    var fill: Double = 0
    @State private var picture: Image?

    static var friendHeadline: String {
        L10n.t6(ko: "같이 앉자", ja: "いっしょに座ろう", en: "Sit with me", es: "Siéntate conmigo",
                fr: "Assieds-toi avec moi", de: "Sitz mit mir", ptBR: "Sente-se comigo")
    }

    static var friendButtonTitle: String {
        L10n.t6(ko: "같이 앉자", ja: "いっしょに座ろう", en: "Sit with a friend", es: "Sentarse con un amigo",
                fr: "Méditer avec un proche", de: "Mit Freunden sitzen", ptBR: "Sentar com um amigo")
    }

    static var friendRowSubtitle: String {
        L10n.t6(ko: "친구에게 링크 보내기", ja: "友だちにリンクを送る", en: "Send a link to a friend", es: "Envía un enlace a un amigo",
                fr: "Envoyer un lien à un proche", de: "Einen Link an Freunde senden", ptBR: "Enviar um link para um amigo")
    }

    static var friendPrompt: String {
        L10n.t6(ko: "같이 앉자. 하루 1분, 노스님과 함께 마음을 들여다보는 거야.", ja: "いっしょに座ろう。1日1分、長老と心を見るだけ。",
                en: "Let’s sit together. Just one minute a day with the elder.",
                es: "Sentémonos juntos. Solo un minuto al día con el anciano.",
                fr: "Asseyons-nous ensemble. Juste une minute par jour avec l’ancien.",
                de: "Lass uns zusammen sitzen. Nur eine Minute am Tag mit dem Ältesten.",
                ptBR: "Vamos sentar juntos. Só um minuto por dia com o ancião.")
    }

    static func message(for surface: Surface) -> String {
        let prompt = surface == .friend
            ? friendPrompt
            : L10n.t6(ko: "같이 1분만 앉아 볼래?", ja: "いっしょに、1分だけ座らない？", en: "Want to sit with me for just one minute?", es: "¿Te sientas conmigo solo un minuto?",
                      fr: "Tu veux t’asseoir avec moi, juste une minute ?", de: "Magst du nur eine Minute mit mir sitzen?", ptBR: "Quer sentar comigo só por um minuto?")
        return prompt + "\n" + surface.link
    }

    static func previewTitle(for surface: Surface) -> String {
        guard surface == .friend else { return "Anicca" }
        return L10n.t6(ko: "같이 앉자 · 아니짜", ja: "いっしょに座ろう · アニッチャ", en: "Sit with me · Anicca",
                       es: "Siéntate conmigo · Anicca", fr: "Assieds-toi avec moi · Anicca",
                       de: "Sitz mit mir · Anicca", ptBR: "Sente-se comigo · Anicca")
    }

    private var buttonTitle: String {
        surface == .friend
            ? Self.friendButtonTitle
            : L10n.t6(ko: "친구에게 보여 주기", ja: "友だちに見せる", en: "Show a friend", es: "Enseñar a un amigo", fr: "Montrer à un proche",
                      de: "Freunden zeigen", ptBR: "Mostrar a um amigo")
    }

    private var buttonIcon: String { surface == .friend ? "person.2" : "square.and.arrow.up" }
    private var buttonID: String { surface == .friend ? "elder-share-friend" : "elder-share" }

    var body: some View {
        ZStack {
            if let picture {
                ShareLink(item: picture, message: Text(verbatim: Self.message(for: surface)),
                          preview: SharePreview(Self.previewTitle(for: surface), image: picture)) {
                    Label(buttonTitle, systemImage: buttonIcon)
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
                // 送った先はわからない。押したことだけを数える。
                .simultaneousGesture(TapGesture().onEnded { V13Analytics.shareTapped(surface.rawValue) })
                .accessibilityIdentifier(buttonID)
            }
        }
        .onAppear { picture = ElderSharePicture(surface: surface, days: days, fill: fill).render() }
    }
}

/// メニューからいつでも出せる「いっしょに座ろう」の行。サーバーなしで、絵と文と App Store へのリンクを送る。
struct ElderFriendInviteRow: View {
    private let surface: ElderShareButton.Surface = .friend
    @State private var picture: Image?

    private var rowLabel: some View {
        Label {
            VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                Text(ElderShareButton.friendButtonTitle)
                Text(ElderShareButton.friendRowSubtitle)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
        } icon: {
            Image(systemName: "person.2")
        }
    }

    var body: some View {
        Group {
            if let picture {
                ShareLink(item: picture, message: Text(verbatim: ElderShareButton.message(for: surface)),
                          preview: SharePreview(ElderShareButton.previewTitle(for: surface), image: picture)) {
                    rowLabel
                }
            } else if let url = URL(string: surface.link) {
                ShareLink(item: url, message: Text(verbatim: ElderShareButton.friendPrompt)) {
                    rowLabel
                }
            }
        }
        // 送った先はわからない。押したことだけを数える。
        .simultaneousGesture(TapGesture().onEnded { V13Analytics.shareTapped(surface.rawValue) })
        .accessibilityIdentifier("v13-menu-friend")
        .onAppear {
            if picture == nil {
                picture = ElderSharePicture(surface: surface).render()
            }
        }
    }
}
