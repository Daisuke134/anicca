import Foundation
import UserNotifications

@Observable
final class OnboardingState {
    // オンボーディングは一度きり。進行と回答を UserDefaults に保存し、再起動で最初に戻らないようにする
    private static let storeKey = "anicca.onboarding.v1"

    var step = 0 { didSet { save() } }
    var points = 0 { didSet { save() } }
    var answers: [String: [String]] = [:] { didSet { save() } }   // choice(multi対応)
    var texts: [String: String] = [:] { didSet { save() } }       // input

    private struct Snapshot: Codable {
        var step: Int
        var points: Int
        var answers: [String: [String]]
        var texts: [String: String]
    }

    init() {
        guard let data = UserDefaults.standard.data(forKey: Self.storeKey),
              let s = try? JSONDecoder().decode(Snapshot.self, from: data) else { return }
        step = max(0, s.step)
        points = s.points
        answers = s.answers
        texts = s.texts
    }

    private func save() {
        let s = Snapshot(step: step, points: points, answers: answers, texts: texts)
        if let data = try? JSONEncoder().encode(s) {
            UserDefaults.standard.set(data, forKey: Self.storeKey)
        }
    }

    var name: String { texts["name"] ?? "" }
    var goal: String { texts["goal"] ?? "" }
    var sleepTitle: String? {
        answers["sleep"]?.first.flatMap { id in
            OnboardingConfig.steps.compactMap { step in
                if case .choice(let key, _, _, let opts) = step.kind, key == "sleep" {
                    return opts.first { $0.id == id }?.title
                }
                return nil
            }.first
        }
    }

    func advance() {
        points += 10
        step += 1
    }

    func requestNotificationPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { _, _ in
            DispatchQueue.main.async { self.advance() }
        }
    }
}
