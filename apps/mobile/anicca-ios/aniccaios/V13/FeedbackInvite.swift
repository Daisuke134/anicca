import SwiftUI

/// ユーザーに直接「使ってみてどうだったか」を聞く入口。
///
/// 手本: YC Startup School「How to Talk to Users」(Eric Migicovsky, The Mom Test が土台)と、
/// Coinbase のブライアン・アームストロングが初期登録者5人に電話で話を聞き、
/// 「買うビットコインを持っていない」という声から Buy ボタンを足した話。
/// - 使い始めて数日たった人に、こちらから一度だけお願いする(受け身のメニューだけにしない)。
/// - 質問は「最後に使ったとき」「何が困ったか」「ほかに何を試したか」。仮定の質問や機能の希望は聞かない。
/// - アプリは何も集めない。ユーザーが自分のメールアプリから送るときだけ届く。
/// 連絡先は Anicca の公開窓口(サイト・SECURITY.md と同じ)。
enum FeedbackInvite {
    static let contactEmail = "contact@aniccaai.com"

    /// このあいだ数(異なる日)アプリを開いた人にだけ、ホームにお願いカードを出す。
    static let activeDaysBeforeAsking = 3

    private static let daysKey = "v13.feedbackInvite.activeDays"
    private static let closedKey = "v13.feedbackInvite.closed"

    /// ホームを開いた日を記録する(同じ日は1回)。直近30日分だけ保持。
    static func recordActiveDay(_ date: Date = Date(), defaults: UserDefaults = .standard) {
        let day = dayString(date)
        var days = defaults.stringArray(forKey: daysKey) ?? []
        guard !days.contains(day) else { return }
        days.append(day)
        defaults.set(Array(days.suffix(30)), forKey: daysKey)
    }

    static func shouldShowCard(defaults: UserDefaults = .standard) -> Bool {
        shouldShow(activeDays: (defaults.stringArray(forKey: daysKey) ?? []).count,
                   closed: defaults.bool(forKey: closedKey))
    }

    /// 判定だけの純関数(テストしやすいように分けている)。
    static func shouldShow(activeDays: Int, closed: Bool) -> Bool {
        !closed && activeDays >= activeDaysBeforeAsking
    }

    /// 送った・閉じた、どちらでも二度と出さない(お願いは一度だけ)。
    static func close(defaults: UserDefaults = .standard) {
        defaults.set(true, forKey: closedKey)
    }

    /// 件名と、YC式の質問を入れたメール下書き。
    static var mailURL: URL? {
        var c = URLComponents()
        c.scheme = "mailto"
        c.path = contactEmail
        c.queryItems = [
            URLQueryItem(name: "subject", value: L10n.t("アニッチャの感想", "Anicca feedback")),
            URLQueryItem(name: "body", value: L10n.t(
                """
                1. 最後にアニッチャを開いたのは、いつ、何をしようとしたときですか?

                2. そのとき、いちばん困ったこと・物足りなかったことは何ですか?

                3. 同じことのために、ほかに試したもの(アプリや方法)はありますか?

                4. 15分ほど話を聞かせてもらえる場合は、都合のよい日時を書いてください。

                """,
                """
                1. When did you last open Anicca, and what were you trying to do?

                2. What was the hardest or most disappointing part of that?

                3. What else have you tried for the same thing (apps or other ways)?

                4. If you are open to a 15-minute chat, tell us a time that works.

                """)),
        ]
        return c.url
    }

    private static func dayString(_ date: Date) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }
}

/// ホームのチャット内に一度だけ出すお願いカード。
struct FeedbackInviteCard: View {
    @Environment(\.openURL) private var openURL
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("使ってみて、どうだった?", "How is Anicca going for you?"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("つくっている人に、正直な感想を教えてください。やめたくなった理由も大歓迎です。",
                                "Tell the people who make it what you honestly think, including anything that made you want to stop."))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer(minLength: 8)
                Button { onClose() } label: {
                    Image(systemName: "xmark")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.grey)
                        .padding(6)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(L10n.t("閉じる", "Close"))
                .accessibilityIdentifier("v13-feedback-close")
            }
            Button {
                if let url = FeedbackInvite.mailURL { openURL(url) }
                onClose()
            } label: {
                Text(L10n.t("感想を送る", "Send feedback"))
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 9)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .background(RoundedRectangle(cornerRadius: 12).fill(Theme.greenEdge).offset(y: 3))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-feedback-send")
        }
        .padding(12)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
        .accessibilityIdentifier("v13-feedback-card")
    }
}
