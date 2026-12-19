import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。Manager が会話・音声・面談から推論した習慣の確認表示、リマインド設定、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @EnvironmentObject private var state: OnboardingState
    @Environment(\.dismiss) private var dismiss
    let onOpenPro: () -> Void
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
                Section {
                    if state.habits.isEmpty {
                        Text(L10n.t("会話や声、面談から見つけた習慣がここに表示されます。入力は要りません。",
                                    "Habits I notice in our conversations, voice and interviews appear here. No input needed."))
                            .font(.footnote)
                            .foregroundStyle(Theme.grey)
                            .accessibilityIdentifier("v13-menu-habits-empty")
                    } else {
                        ForEach(state.habits) { habit in
                            VStack(alignment: .leading, spacing: 2) {
                                Text(habit.label)
                                    .foregroundStyle(Theme.ink)
                                if let detail = habit.detail, !detail.isEmpty {
                                    Text(detail)
                                        .font(.caption)
                                        .foregroundStyle(Theme.grey)
                                }
                            }
                            .accessibilityElement(children: .combine)
                            .accessibilityIdentifier("v13-menu-habit-row")
                        }
                    }
                } header: {
                    Text(L10n.t("アニッチャが推論した習慣", "Habits Anicca inferred"))
                        .accessibilityIdentifier("v13-menu-habits")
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
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(L10n.t("閉じる", "Done")) { dismiss() } } }
            .onAppear { V13Analytics.menuOpened(); Task { await refreshHabits() } }
            .sheet(isPresented: $showFeedbackSheet) {
                V13FeedbackSheet(surface: "menu")
            }
        }
        .accessibilityIdentifier("v13-menu")
    }

    /// サーバーのツイン (オントロジー) に保存された推論習慣を読み戻す。手入力は廃止した。
    private func refreshHabits() async {
        guard let base = ManagerConfig.baseURL else { return }
        guard let rb = await ChatClient(baseURL: base).fetchTwin() else { return }
        if let habits = HabitOntologyCoding.decodeHabits(from: rb) {
            await MainActor.run { state.habits = habits }
        }
    }
}
