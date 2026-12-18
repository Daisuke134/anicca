import Combine
import Foundation

@MainActor
final class TodayRouter: ObservableObject {
    static let shared = TodayRouter()

    @Published var presented = false

    private init() {}

    func open(source: String) {
        V13Analytics.todayOpened(source: source)
        presented = true
    }

    func openDone(source: String) {
        TodayInterventionStore.shared.markDone()
        V13Analytics.todayCompleted()
        Task { await InterventionLiveActivityManager.refresh() }
        V13Analytics.todayOpened(source: source)
        presented = true
    }
}
