import SwiftUI
import XCTest
@testable import aniccaios

// TEMPORARY: renders the screen before and after, so the pull request can show both. Removed before merge.
@MainActor
final class AstryxBeforeAfterTests: XCTestCase {
    func testRender() throws {
        for lang in ["en", "ja"] {
            L10n.lang = lang
            for (mode, style) in [("light", UIUserInterfaceStyle.light), ("dark", .dark)] {
                try shot("before-sheet-\(lang)-\(mode)", OldV13FeedbackSheet(surface: "x"), style)
                try shot("after-sheet-\(lang)-\(mode)", V13FeedbackSheet(surface: "x"), style)
            }
            try shot("before-card-\(lang)-light", chat(OldFeedbackInviteCard(showSheet: .constant(false)) {}), .light)
            try shot("after-card-\(lang)-light", chat(FeedbackInviteCard(showSheet: .constant(false)) {}), .light)
            try shot("after-card-\(lang)-dark", chat(FeedbackInviteCard(showSheet: .constant(false)) {}), .dark)
        }
        XCTFail("temporary: pictures are in the log")
    }

    private func chat(_ card: some View) -> some View {
        VStack { card; Spacer() }.padding(16).background(Theme.bg.ignoresSafeArea())
    }

    private func shot(_ name: String, _ view: some View, _ style: UIUserInterfaceStyle) throws {
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let window = UIWindow(windowScene: scene)
        window.frame = CGRect(x: 0, y: 0, width: 390, height: 844)
        window.overrideUserInterfaceStyle = style
        window.rootViewController = UIHostingController(rootView: view)
        window.makeKeyAndVisible()
        RunLoop.main.run(until: Date().addingTimeInterval(1.5))
        let format = UIGraphicsImageRendererFormat()
        format.scale = 2
        let image = UIGraphicsImageRenderer(bounds: window.bounds, format: format).image { _ in
            window.drawHierarchy(in: window.bounds, afterScreenUpdates: true)
        }
        window.isHidden = true
        let data = try XCTUnwrap(image.jpegData(compressionQuality: 0.8)).base64EncodedString()
        print("ASTRYXSHOT \(name) \(data)")
    }
}

/// 1タップで感想を送れるアプリ内フィードバックシート(メール未設定でも完結)。
struct OldV13FeedbackSheet: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL

    let surface: String
    let onSubmitted: (() -> Void)?

    @State private var selectedSentiment: FeedbackInvite.Sentiment?
    @State private var selectedTopic: FeedbackInvite.Topic = .replies
    @State private var note = ""
    @State private var submitted = false

    init(surface: String, onSubmitted: (() -> Void)? = nil) {
        self.surface = surface
        self.onSubmitted = onSubmitted
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    if submitted {
                        thankYouSection
                    } else {
                        formSection
                    }
                }
                .padding(20)
            }
            .navigationTitle(L10n.t("感想を送る", "Send feedback"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(L10n.t("閉じる", "Close")) {
                        if !submitted {
                            V13Analytics.feedbackSkipped(surface: surface)
                        }
                        dismiss()
                    }
                    .accessibilityIdentifier("v13-feedback-sheet-close")
                }
            }
        }
        .accessibilityIdentifier("v13-feedback-sheet")
    }

    private var formSection: some View {
        VStack(alignment: .leading, spacing: 20) {
            VStack(alignment: .leading, spacing: 6) {
                Text(L10n.t("使ってみて、どうでしたか?", "How is Anicca feeling so far?"))
                    .font(.headline)
                    .foregroundStyle(Theme.ink)
                Text(L10n.t("1タップで届きます。やめたくなった理由や小さな違和感も大歓迎です。",
                            "Takes one tap. Honest reactions—including anything frustrating—help most."))
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
            }

            HStack(spacing: 10) {
                ForEach(FeedbackInvite.Sentiment.allCases) { item in
                    let active = selectedSentiment == item
                    Button {
                        selectedSentiment = item
                    } label: {
                        VStack(spacing: 6) {
                            Text(item.emoji).font(.title2)
                            Text(item.label)
                                .font(.caption.bold())
                                .foregroundStyle(active ? .white : Theme.ink)
                                .lineLimit(1)
                                .minimumScaleFactor(0.8)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 12)
                        .background(active ? Theme.greenBright : Theme.card)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                        .overlay(
                            RoundedRectangle(cornerRadius: 14)
                                .stroke(active ? Theme.greenEdge : Theme.edge, lineWidth: active ? 2 : 1)
                        )
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-feedback-sentiment-\(item.rawValue)")
                }
            }

            VStack(alignment: .leading, spacing: 10) {
                Text(L10n.t("いちばん関係あること", "What is it mostly about?"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 110), spacing: 8)], spacing: 8) {
                    ForEach(FeedbackInvite.Topic.allCases) { topic in
                        let active = selectedTopic == topic
                        Button {
                            selectedTopic = topic
                        } label: {
                            Text(topic.label)
                                .font(.caption.bold())
                                .foregroundStyle(active ? .white : Theme.ink)
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 9)
                                .padding(.horizontal, 8)
                                .background(active ? Theme.greenBright : Theme.card)
                                .clipShape(RoundedRectangle(cornerRadius: 10))
                                .overlay(
                                    RoundedRectangle(cornerRadius: 10)
                                        .stroke(active ? Theme.greenEdge : Theme.edge, lineWidth: 1)
                                )
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("v13-feedback-topic-\(topic.rawValue)")
                    }
                }
            }

            VStack(alignment: .leading, spacing: 8) {
                Text(L10n.t("ひとことメモ (任意)", "Quick note (optional)"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                TextField(
                    L10n.t("最後に使ったとき、何がよかった・困りましたか?", "What worked well or felt frustrating last time?"),
                    text: $note,
                    axis: .vertical
                )
                .lineLimit(3...6)
                .padding(12)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Theme.edge, lineWidth: 1))
                .accessibilityIdentifier("v13-feedback-note")
            }

            Button {
                submit()
            } label: {
                Text(L10n.t("感想を送る", "Submit feedback"))
                    .font(.headline)
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 13)
                    .background(selectedSentiment == nil ? Theme.grey : Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .buttonStyle(.plain)
            .disabled(selectedSentiment == nil)
            .accessibilityIdentifier("v13-feedback-submit")

            if let mail = FeedbackInvite.mailURL(sentiment: selectedSentiment, topic: selectedTopic, note: note) {
                Button {
                    openURL(mail)
                } label: {
                    Label(
                        L10n.t("つくっている人にメールで詳しく送る", "Email the founders directly"),
                        systemImage: "envelope"
                    )
                    .font(.footnote.bold())
                    .foregroundStyle(Theme.grey)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 8)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("v13-feedback-email-fallback")
            }
        }
    }

    private var thankYouSection: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text(L10n.t("ありがとうございます!", "Thank you!"))
                .font(.title3.bold())
                .foregroundStyle(Theme.ink)
            Text(L10n.t("いただいた反応は、次のアップデートに活かします。もし詳しいエピソードや15分ほどお話しいただける場合は、下のボタンからそのままメールを送れます。",
                        "Your feedback goes straight into our next update. If you have more details or are open to a 15-minute chat with the founders, tap below."))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)

            if let mail = FeedbackInvite.mailURL(sentiment: selectedSentiment, topic: selectedTopic, note: note) {
                Button {
                    openURL(mail)
                } label: {
                    Label(
                        L10n.t("創業者にメールで詳しく伝える", "Send details by email"),
                        systemImage: "envelope.fill"
                    )
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("v13-feedback-thankyou-email")
            }

            Button {
                dismiss()
            } label: {
                Text(L10n.t("チャットに戻る", "Back to chat"))
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.ink)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(Theme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 1))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-feedback-thankyou-done")
        }
        .accessibilityIdentifier("v13-feedback-thankyou")
    }

    private func submit() {
        guard let sentiment = selectedSentiment else { return }
        let hasNote = !note.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        V13Analytics.feedbackSubmitted(
            sentiment: sentiment.rawValue,
            topic: selectedTopic.rawValue,
            hasNote: hasNote,
            surface: surface
        )
        FeedbackInvite.close()
        submitted = true
        onSubmitted?()
    }
}

/// ホームのチャット内に一度だけ出すお願いカード。
struct OldFeedbackInviteCard: View {
    @Binding var showSheet: Bool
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
                Button {
                    V13Analytics.feedbackSkipped(surface: "card")
                    onClose()
                } label: {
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
                showSheet = true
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
        .sheet(isPresented: $showSheet) {
            OldV13FeedbackSheet(surface: "card") {
                onClose()
            }
        }
    }
}
