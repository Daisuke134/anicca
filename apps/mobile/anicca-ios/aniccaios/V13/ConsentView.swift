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
                if declined {
                    Text(L10n.t("同意しないと、エーアイチャットは使えません。オンボーディングの回答は端末の中だけに保存されています。",
                                "Without your agreement the AI chat cannot be used. Your onboarding answers stay on this device."))
                        .font(.footnote).foregroundStyle(Theme.accent)
                }
                Button {
                    V13Analytics.consentAgreed()
                    ConsentStore.agree()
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
