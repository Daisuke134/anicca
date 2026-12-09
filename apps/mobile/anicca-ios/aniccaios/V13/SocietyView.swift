import SwiftUI

/// 実験機能「Society view」。12人のシミュレーション上の人たちが、書いた下書きにどう反応するかを見せる。
/// 実在の人ではなく、AIが書いた架空の反応。未検証で、実際の反応の予測ではない(画面に常に明記する)。
/// 初回は送信内容を説明する同意を取り、同意前は何も送らない。
enum SocietyConsentStore {
    static let key = "anicca.society.consent.v1"
    static var agreed: Bool { UserDefaults.standard.bool(forKey: key) }
}

struct SocietyView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var draft = ""
    @State private var people: [SocietyPerson] = []
    @State private var loading = false
    @State private var failed = false
    @State private var consented = SocietyConsentStore.agreed

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    Text(L10n.t("実験中・未検証", "Experimental, not validated"))
                        .font(.caption.bold()).foregroundStyle(Theme.accent)
                        .accessibilityIdentifier("v13-society-badge")
                    Text(L10n.t("12人のシミュレーション上の人たちが、あなたの下書きにどう反応するかをAIが書きます。実在の人ではなく、実際の反応の予測でもありません。",
                                "AI writes how 12 simulated people might react to your draft. They are not real people, and this is not a prediction of real reactions."))
                        .font(.subheadline).foregroundStyle(Theme.ink)
                    if !consented {
                        Text(L10n.t("送るもの: この画面に書いた下書き(500字まで)と、ツインの性格回答(Big Five)。名前・年齢・性別は送りません。下書きは保存しません。同意するまで送信しません。",
                                    "What is sent: the draft you write here (up to 500 characters) and your twin's personality answers (Big Five). Your name, age and gender are never sent. The draft is not stored. Nothing is sent until you agree."))
                            .font(.footnote).foregroundStyle(Theme.grey)
                        Button {
                            UserDefaults.standard.set(true, forKey: SocietyConsentStore.key); consented = true
                        } label: { Text(L10n.t("同意して使う", "Agree and use")).font(.body.bold()).frame(maxWidth: .infinity).padding(.vertical, 14) }
                            .buttonStyle(ChunkyButtonStyle())
                            .accessibilityIdentifier("v13-society-agree")
                    } else {
                        TextField(L10n.t("例: 今夜は早く寝るよ", "e.g. I'll sleep early tonight"), text: $draft, axis: .vertical)
                            .lineLimit(1...4).textFieldStyle(.roundedBorder)
                            .accessibilityIdentifier("v13-society-draft")
                        Button {
                            run()
                        } label: { Text(loading ? L10n.t("考え中…", "Thinking…") : L10n.t("12人に見てもらう", "Show 12 people")).font(.body.bold()).frame(maxWidth: .infinity).padding(.vertical, 14) }
                            .buttonStyle(ChunkyButtonStyle())
                            .disabled(loading || draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                            .accessibilityIdentifier("v13-society-run")
                        if failed {
                            Text(L10n.t("いま、つながらないみたい。少ししてからもう一度。", "Can't reach it right now. Please try again in a moment."))
                                .font(.footnote).foregroundStyle(Theme.grey)
                                .accessibilityIdentifier("v13-society-failed")
                        }
                        ForEach(people) { p in
                            VStack(alignment: .leading, spacing: 2) {
                                Text(p.who).font(.caption).foregroundStyle(Theme.grey)
                                Text(p.says).font(.body).foregroundStyle(Theme.ink)
                            }
                            .padding(12).frame(maxWidth: .infinity, alignment: .leading)
                            .background(RoundedRectangle(cornerRadius: 12).fill(Color.white))
                        }
                    }
                }
                .padding(20)
            }
            .background(Theme.bg.ignoresSafeArea())
            .navigationTitle(L10n.t("Society view", "Society view"))
            .toolbar { ToolbarItem(placement: .topBarTrailing) { Button(L10n.t("閉じる", "Close")) { dismiss() } } }
        }
    }

    private func run() {
        guard let base = ManagerConfig.baseURL, ConsentStore.agreed, consented else { failed = true; return }
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        loading = true; failed = false; people = []
        Task {
            let r = await ChatClient(baseURL: base).society(message: text)
            await MainActor.run {
                loading = false
                if let r { people = r } else { failed = true }
            }
        }
    }
}
