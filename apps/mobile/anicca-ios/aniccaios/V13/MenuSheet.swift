import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。目標の変更(誤入力の訂正)、リマインド設定、連続日数、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @Environment(OnboardingState.self) private var state
    @Environment(\.dismiss) private var dismiss
    let streak: Int
    let onOpenPro: () -> Void
    @State private var goalDraft = ""
    @State private var showSociety = false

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
                        showSociety = true
                    } label: {
                        Label(L10n.t("Society view(実験中)", "Society view (experimental)"), systemImage: "person.3")
                    }
                    .accessibilityIdentifier("v13-menu-society")
                    Button {
                        dismiss(); onOpenPro()
                    } label: {
                        Label("Anicca Pro", systemImage: "sparkles")
                    }
                    .accessibilityIdentifier("v13-menu-pro")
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
            .sheet(isPresented: $showSociety) { SocietyView() }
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
