import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。目標の変更(誤入力の訂正)、リマインド設定、連続日数、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @Environment(OnboardingState.self) private var state
    @Environment(\.dismiss) private var dismiss
    let streak: Int
    let onOpenPro: () -> Void
    @State private var goalDraft = ""
    @AppStorage("anicca.twin.learning.v1") private var twinLearning = false
    @State private var askLearning = false
    @State private var forgetMsg = ""

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    var body: some View {
        NavigationStack {
            List {
                Section(L10n.t("目標", "Goal")) {
                    TextField(L10n.t("いちばん叶えたいこと", "What you want most"), text: $goalDraft)
                        .submitLabel(.done)
                        .onSubmit { saveGoal() }
                        .accessibilityIdentifier("v13-menu-goal")
                    Button(L10n.t("目標を保存", "Save goal")) { saveGoal() }
                        .accessibilityIdentifier("v13-menu-goal-save")
                }
                Section {
                    HStack {
                        Label(L10n.t("連続日数", "Streak"), systemImage: "flame.fill").foregroundStyle(Theme.accent)
                        Spacer()
                        Text(L10n.t("\(streak)日", "\(streak) days")).foregroundStyle(Theme.grey)
                    }
                    Button {
                        if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
                    } label: {
                        Label(L10n.t("リマインドの設定(通知)", "Reminders (notifications)"), systemImage: "bell")
                    }
                    .accessibilityIdentifier("v13-menu-reminders")
                    Button {
                        dismiss(); onOpenPro()
                    } label: {
                        Label("Anicca Pro", systemImage: "sparkles")
                    }
                    .accessibilityIdentifier("v13-menu-pro")
                }
                Section(L10n.t("アニッチャの学習", "Anicca learning")) {
                    Toggle(L10n.t("チャットからアニッチャに学ばせる", "Let Anicca learn from my chats"), isOn: Binding(
                        get: { twinLearning },
                        set: { on in if on { askLearning = true } else { twinLearning = false } }))
                        .accessibilityIdentifier("v13-menu-twin-learning")
                    Text(L10n.t("初期設定はオフです。オンにすると、チャットで送ったメッセージの要点がこの端末の匿名IDに紐づいて保存され、アニッチャとチャット返信に使われます。名前や連絡先は送りません。いつでもオフにでき、保存済みの内容は下のボタンで消せます。",
                                "Off by default. When on, the gist of messages you send in chat is saved under your anonymous ID and used for Anicca and chat replies. Your name and contacts are not sent. Turn it off any time, and delete what was saved with the button below."))
                        .font(.footnote).foregroundStyle(Theme.grey)
                    Button(L10n.t("学んだ内容を消す", "Delete what Anicca learned")) {
                        Task {
                            guard let b = ManagerConfig.baseURL else { return }
                            let ok = await ChatClient(baseURL: b).forgetTwinMemories()
                            forgetMsg = ok ? L10n.t("消しました", "Deleted") : L10n.t("消せませんでした。あとでもう一度", "Could not delete. Try again later")
                        }
                    }
                    .accessibilityIdentifier("v13-menu-twin-forget")
                    if !forgetMsg.isEmpty { Text(forgetMsg).font(.footnote).foregroundStyle(Theme.grey) }
                }
                Section(L10n.t("このアプリについて", "About")) {
                    Text(L10n.t("ツインの性格尺度は Twin-2K-500（Big Five 44項目・BFI-44／John et al., 1999、CC BY 4.0）に基づきます。アプリの5つの場面質問は、その項目群を参考にした独自の言い回しで、BFI-44そのものではありません。",
                                "The twin's personality scale follows Twin-2K-500, which uses the 44-item Big Five (BFI-44; John et al., 1999, CC BY 4.0). The app's five scenario questions are our own wording informed by those items; they are not the BFI-44 itself."))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-sources")
                }
                Section {
                    Link(L10n.t("プライバシー", "Privacy"), destination: AppConfig.privacyURL)
                    Link(L10n.t("利用規約", "Terms"), destination: AppConfig.termsURL)
                    HStack {
                        Text(L10n.t("バージョン", "Version"))
                        Spacer()
                        Text(version).foregroundStyle(Theme.grey)
                    }
                }
            }
            .navigationTitle(L10n.t("メニュー", "Menu"))
            .alert(L10n.t("チャットからアニッチャに学ばせますか?", "Let Anicca learn from your chats?"), isPresented: $askLearning) {
                Button(L10n.t("オンにする", "Turn on")) { twinLearning = true }
                Button(L10n.t("やめる", "Not now"), role: .cancel) { }
            } message: {
                Text(L10n.t("チャットで送ったメッセージの要点を、匿名IDに紐づけて保存し、アニッチャと返信に使います。名前・連絡先は送りません。設定からいつでもオフにでき、保存済みの内容も消せます。",
                            "The gist of messages you send in chat is saved under your anonymous ID and used for Anicca and replies. Your name and contacts are not sent. You can turn this off any time in Settings and delete what was saved."))
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(L10n.t("閉じる", "Done")) { saveGoal(); dismiss() } } }
            .onAppear { goalDraft = state.goal }
        }
        .accessibilityIdentifier("v13-menu")
    }

    private func saveGoal() {
        state.texts["goal"] = goalDraft.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}
