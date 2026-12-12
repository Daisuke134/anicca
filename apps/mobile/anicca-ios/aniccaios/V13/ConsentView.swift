import SwiftUI

/// 最初のチャット前に出すAI送信の同意画面(ガイドライン 5.1.2)。
/// 同意するまで、チャット・ツイン同期・会話の送信は一切行わない。
enum ConsentStore {
    static let key = "anicca.ai.consent.v1"
    static var agreed: Bool { UserDefaults.standard.bool(forKey: key) }
    static func agree() { UserDefaults.standard.set(true, forKey: key) }
    /// メニューから同意を取り消したとき用(次に開いたとき同意画面に戻る)
    static func revoke() { UserDefaults.standard.removeObject(forKey: key) }
}

struct AIConsentView: View {
    let onAgree: () -> Void
    @State private var declined = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Image("v13-happy").resizable().scaledToFit().frame(height: 88)
                    .frame(maxWidth: .infinity)
                    .padding(.top, 24)
                Text(L10n.t("エーアイと話す前に", "Before you chat"))
                    .font(.title2.bold()).foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                Text(L10n.t("アニッチャの返事は、エーアイモデルが作ります。返事を作るために、次のデータを私たちの中継サーバー経由でエーアイモデルの提供元へ送ります。",
                            "Anicca's replies are written by an AI model. To write them, the app sends the following data through our relay server to the AI model provider."))
                    .font(.subheadline).foregroundStyle(Theme.ink)
                VStack(alignment: .leading, spacing: 6) {
                    bullet(L10n.t("あなたが書いたメッセージと直近の会話", "The messages you write and the recent conversation"))
                    bullet(L10n.t("目標(あなたが入力したこと)", "Your goal (what you typed)"))
                    bullet(L10n.t("性格に関する回答(ビッグファイブ)", "Your personality answers (Big Five)"))
                    bullet(L10n.t("睡眠・朝・気分などのオンボーディング回答", "Onboarding answers such as sleep, mornings and mood"))
                }
                .font(.subheadline)
                Text(L10n.t("名前・年齢・性別は送りません。同意するまで送信は行いません。",
                            "Your name, age and gender are never sent. Nothing is sent until you agree."))
                    .font(.footnote).foregroundStyle(Theme.grey)
                ResearchConsentToggle()
                if declined {
                    Text(L10n.t("同意しないと、エーアイチャットは使えません。オンボーディングの回答は端末の中だけに保存されています。",
                                "Without your agreement the AI chat cannot be used. Your onboarding answers stay on this device."))
                        .font(.footnote).foregroundStyle(Theme.accent)
                }
                Button {
                    ConsentStore.agree()
                    V13Analytics.consentAgreed()
                    onAgree()
                } label: {
                    Text(L10n.t("同意して始める", "Agree and start"))
                        .font(.body.bold()).frame(maxWidth: .infinity).padding(.vertical, 16)
                }
                .buttonStyle(ChunkyButtonStyle())
                .accessibilityIdentifier("v13-consent-agree")

                if !declined {
                    Button(L10n.t("同意しない", "Not now")) { declined = true }
                        .font(.subheadline).foregroundStyle(Theme.grey)
                        .frame(maxWidth: .infinity)
                        .accessibilityIdentifier("v13-consent-decline")
                }

                HStack(spacing: 16) {
                    Link(L10n.t("プライバシーポリシー", "Privacy policy"), destination: AppConfig.privacyURL)
                    Link(L10n.t("利用規約", "Terms"), destination: AppConfig.termsURL)
                }
                .font(.footnote)
                .frame(maxWidth: .infinity)
                .padding(.bottom, 24)
            }
            .padding(.horizontal, 24)
        }
        .background(Theme.bg.ignoresSafeArea())
        .accessibilityIdentifier("v13-consent")
        .onAppear { V13Analytics.consentViewed() }
    }

    private func bullet(_ text: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            Text("•").foregroundStyle(Theme.green)
            Text(text)
        }
    }
}

/// 研究データ (介入と結果の記録) への任意の同意スイッチ。既定はオフ。オフでもアプリは全部使える (ガイドライン 5.1.2(i))。
/// 同意画面とメニューの両方に置き、いつでも変えられるようにする。送る内容は DecisionRecorder.swift の冒頭を参照。
struct ResearchConsentToggle: View {
    @State private var on = ResearchConsent.agreed

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Toggle(isOn: Binding(get: { on }, set: { v in on = v; ResearchConsent.set(v) })) {
                Text(L10n.t("研究データとして使ってよい(任意)", "Allow use as research data (optional)"))
                    .font(.subheadline.bold()).foregroundStyle(Theme.ink)
            }
            .tint(Theme.green)
            .accessibilityIdentifier("v13-research-consent")
            Text(L10n.t("アニッチャがいつ話しかけ、そのあと返事や目標の達成があったかを、どうすれば役に立てるかの研究に使います。送るのは種類・時刻・ランダムなIDだけで、メッセージ・目標の文・名前は送りません。オフでも全部の機能が使えて、いつでもメニューから変えられます。オフにすると、それまでの記録は研究に使いません。",
                        "We study when Anicca reaches out and whether a reply or a finished goal follows, to learn how to help. Only the type, the time and random IDs are sent, never your messages, your goal text or your name. Everything works with this off, and you can change it anytime in the menu. Turning it off stops us from using your earlier records for research."))
                .font(.footnote).foregroundStyle(Theme.grey)
        }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}
