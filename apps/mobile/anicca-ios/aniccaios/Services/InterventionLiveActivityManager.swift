import ActivityKit
import Foundation

enum InterventionLiveActivityManager {
    @MainActor
    static func refresh(now: Date = Date()) async {
        guard ConsentStore.agreed else { return }
        guard ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        let next = await ReminderPlanner.nextScheduledReminder(now: now)
        let snapshot = TodayInterventionStore.shared.snapshot(now: now, nextStagedAt: next)
        let existing = Activity<AniccaWidgetAttributes>.activities

        if snapshot.done {
            for activity in existing {
                await activity.end(nil, dismissalPolicy: .immediate)
            }
            return
        }

        guard !snapshot.line.isEmpty else { return }
        let state = AniccaWidgetAttributes.ContentState(
            line: snapshot.line,
            emoji: snapshot.emoji,
            nextStagedAt: snapshot.nextStagedAt,
            done: false
        )
        let content = ActivityContent(state: state, staleDate: snapshot.nextStagedAt)
        if let activity = existing.first {
            await activity.update(content)
        } else {
            _ = try? Activity.request(
                attributes: AniccaWidgetAttributes(startedAt: now),
                content: content,
                pushType: nil
            )
        }
    }
}
