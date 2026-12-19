import SwiftUI
import UIKit

/// ホームの「≡」から開くメニュー。Manager が会話・音声・面談から推論した習慣の確認表示、リマインド設定、Pro、規約を実際に動かす。
struct V13MenuSheet: View {
    @EnvironmentObject private var state: OnboardingState
    @ObservedObject private var copy = UICopyStore.shared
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
                        Label(copy.text(UICopyIntent.menuVoice), systemImage: "waveform")
                    }
                    .accessibilityIdentifier("v13-duet-open")
                }
                Section {
                    if state.habits.isEmpty {
                        Text(copy.text(UICopyIntent.menuHabitsEmpty))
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
                    Text(copy.text(UICopyIntent.menuHabitsHeader))
                        .accessibilityIdentifier("v13-menu-habits")
                }
                Section {
                    Button {
                        if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
                    } label: {
                        Label(copy.text(UICopyIntent.menuReminders), systemImage: "bell")
                    }
                    .accessibilityIdentifier("v13-menu-reminders")
                    Button {
                        dismiss(); onOpenPro()
                    } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            Label(copy.text(UICopyIntent.menuPro), systemImage: "sparkles")
                            // 実際のペイウォール価格 (¥1,500/月・¥6,000/年) と一致させる
                            Text(copy.text(UICopyIntent.menuProPrice))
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
                        Label(copy.text(UICopyIntent.menuFeedback), systemImage: "bubble.left.and.text.bubble.right")
                    }
                    .accessibilityIdentifier("v13-menu-feedback")
                }
                Section(copy.text(UICopyIntent.menuData)) {
                    ResearchConsentToggle()
                        .listRowInsets(EdgeInsets())
                }
                Section(copy.text(UICopyIntent.menuAbout)) {
                    Text(copy.text(UICopyIntent.menuSources))
                        .font(.footnote).foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-menu-sources")
                }
                Section {
                    Link(copy.text(UICopyIntent.menuPrivacy), destination: AppConfig.privacyURL)
                    Link(copy.text(UICopyIntent.menuTerms), destination: AppConfig.termsURL)
                    HStack {
                        Text(copy.text(UICopyIntent.menuVersion))
                        Spacer()
                        Text(version).foregroundStyle(Theme.grey)
                    }
                }
            }
            .navigationTitle(copy.text(UICopyIntent.menuTitle))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button(copy.text(UICopyIntent.menuClose)) { dismiss() } } }
            .onAppear {
                V13Analytics.menuOpened()
                Task { await copy.refresh(); await refreshHabits() }
            }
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
