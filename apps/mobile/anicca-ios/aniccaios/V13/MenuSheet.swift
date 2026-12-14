import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。目標の変更(誤入力の訂正)、リマインド設定、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @EnvironmentObject private var state: OnboardingState
    @Environment(\.dismiss) private var dismiss
    let onOpenPro: () -> Void
    @State private var goalDraft = ""
    @State private var showFeedbackSheet = false

    private var version: String {
        let v = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "-"
        let b = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "-"
        return "\(v) (\(b))"
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    NavigationLink {
                        VoiceDuet()
                    } label: {
                        Label(L10n.t("声で掛け合う", "Talk with Anicca"), systemImage: "waveform")
                    }
                    .accessibilityIdentifier("v13-duet-open")
                }
                Section(L10n.t("目標", "Goal")) {
                    TextField(L10n.t("いちばん叶えたいこと", "What you want most"), text: $goalDraft)
                        .submitLabel(.done)
                        .onSubmit { saveGoal() }
                        .accessibilityIdentifier("v13-menu-goal")
                    Button(L10n.t("目標を保存", "Save goal")) { saveGoal() }
                        .accessibilityIdentifier("v13-menu-goal-save")
                }
                Section {
                    Button {
                        if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
                    } label: {
                        Label(L10n.t("リマインドの設定(通知)", "Reminders (notifications)"), systemImage: "bell")
                    }
                    .accessibilityIdentifier("v13-menu-reminders")
                    Button {
                        dismiss(); onOpenPro()
                    } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            Label(L10n.t("アニッチャ プロ", "Anicca Pro"), systemImage: "sparkles")
                            // 実際のペイウォール価格 (¥1,500/月・¥6,000/年) と一致させる
                            Text(L10n.t("月1,500円・年6,000円", "JPY 1,500/mo or 6,000/yr"))
                                .font(.caption)
                                .foregroundStyle(Theme.grey)
                        }
                    }
                    .accessibilityIdentifier("v13-menu-pro")
                }
                Section {
                    Button {
                        showFeedbackSheet = true
                    } label: {
                        Label(L10n.t("つくっている人に感想を送る", "Send feedback to the makers"), systemImage: "bubble.left.and.text.bubble.right")
                    }
                    .accessibilityIdentifier("v13-menu-feedback")
                }
                Section(L10n.t("データ", "Data")) {
                    ResearchConsentToggle()
                        .listRowInsets(EdgeInsets())
                }
                Section(L10n.t("このアプリについて", "About")) {
                    Text(L10n.t("性格の質問は、ビッグファイブ44項目(ビーエフアイ44／ジョンら(1999))を参考にした独自の言い回しです。ビーエフアイ44そのものではありません。",
                                "The personality questions use our own wording informed by the 44-item Big Five (BFI-44; John et al., 1999). They are not the BFI-44 itself."))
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
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(L10n.t("閉じる", "Done")) { saveGoal(); dismiss() } } }
            .onAppear { goalDraft = state.goal; V13Analytics.menuOpened() }
            .sheet(isPresented: $showFeedbackSheet) {
                V13FeedbackSheet(surface: "menu")
            }
        }
        .accessibilityIdentifier("v13-menu")
    }

    private func saveGoal() {
        state.texts["goal"] = goalDraft.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}
