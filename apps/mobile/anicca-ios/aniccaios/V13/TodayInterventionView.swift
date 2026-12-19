import SwiftUI

struct TodayInterventionView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var snapshot: TodayIntervention?
    @State private var completed = false

    var body: some View {
        VStack(spacing: 18) {
            Spacer()
            MascotView(expression: completed || snapshot?.done == true ? "laughing" : "canonical", height: 132)
            if let snapshot {
                Text(snapshot.emoji)
                    .font(.title)
                    .accessibilityHidden(true)
                Text(snapshot.line)
                    .font(.title3.bold())
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 24)
                    .accessibilityIdentifier("v13-today-line")
                if completed || snapshot.done {
                    Label(L10n.t("今日はできたね", "Done for today"), systemImage: "checkmark.circle.fill")
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.green)
                        .accessibilityIdentifier("v13-today-done-state")
                } else if let next = snapshot.nextStagedAt, next > Date() {
                    HStack(spacing: 6) {
                        Text(L10n.t("次のリマインドまで", "Next reminder in"))
                            .font(.caption)
                            .foregroundStyle(Theme.grey)
                        Text(timerInterval: Date()...next, countsDown: true)
                            .font(.caption.monospacedDigit())
                            .foregroundStyle(Theme.grey)
                    }
                }
            } else {
                ProgressView()
            }
            Spacer()
            if completed || snapshot?.done == true {
                Button(L10n.t("閉じる", "Close")) { dismiss() }
                    .buttonStyle(ChunkyButtonStyle())
                    .accessibilityIdentifier("v13-today-close")
            } else {
                Button(L10n.t("できた", "Done")) { complete() }
                    .buttonStyle(ChunkyButtonStyle())
                    .accessibilityIdentifier("v13-today-done")
                Button(L10n.t("閉じる", "Close")) { dismiss() }
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
                    .accessibilityIdentifier("v13-today-close")
            }
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Theme.bg.ignoresSafeArea())
        .task { await load() }
    }

    @MainActor
    private func load() async {
        let next = await ReminderPlanner.nextScheduledReminder()
        snapshot = TodayInterventionStore.shared.snapshot(nextStagedAt: next)
    }

    @MainActor
    private func complete() {
        TodayInterventionStore.shared.markDone()
        V13Analytics.todayCompleted()
        completed = true
        snapshot = TodayInterventionStore.shared.snapshot()
        Task { await InterventionLiveActivityManager.refresh() }
    }
}
