import Foundation
import Combine

/// An actual self-reported sleep band, not an inferred habit or goal.
/// The UI can resolve `rawValue` against the existing localized sleep choices.
enum FutureSavedContext: String, CaseIterable, Sendable {
    case underFive = "5"
    case fiveToSeven = "57"
    case sevenToNine = "79"
    case overNine = "9"

    static func sleep(fromTwin response: [String: Any]?) -> Self? {
        guard let profile = response?["profile"] as? [String: Any],
              let answer = profile["sleep"] as? String else { return nil }

        // Current iOS writes the language-independent band through OnboardingSemantics.
        if let current = allCases.first(where: { OnboardingSemantics.sleepBand($0.rawValue) == answer }) {
            return current
        }

        // Some saved profiles came from legacy option IDs, normalized by TwinMemory.SEMANTIC.
        switch answer {
        case "under 5 hours": return .underFive
        case "5-7 hours": return .fiveToSeven
        case "7-9 hours": return .sevenToNine
        case "over 9 hours": return .overNine
        default: return nil
        }
    }

}

/// The lifetime of a scoped read, not a user identifier to display or transmit.
struct FutureContextScope: Equatable, Sendable {
    let owner: ChatClient.Owner
    let generation: UUID
    let consentRevision: UUID
    let aiPermissionRevision: String
}

/// An in-memory mirror of an existing, consented Twin response. No network,
/// storage, chat-history extraction, inference, or generation in this adapter.
@MainActor final class FutureSavedContextCache: ObservableObject {
    static let shared = FutureSavedContextCache()

    private struct Record: Equatable {
        let scope: FutureContextScope
        let context: FutureSavedContext
    }

    @Published private var record: Record? = nil
    private var consentRevision = UUID()

    func captureScope() -> FutureContextScope? {
        scope(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration,
              aiConsent: ConsentStore.agreed, aiPermissionRevision: ConsentStore.revision())
    }

    func scope(owner: ChatClient.Owner?, generation: UUID, aiConsent: Bool,
               aiPermissionRevision: String = "legacy") -> FutureContextScope? {
        guard aiConsent, let owner else { return nil }
        return .init(owner: owner, generation: generation, consentRevision: consentRevision,
                     aiPermissionRevision: aiPermissionRevision)
    }

    var currentValue: FutureSavedContext? { value(currentScope: captureScope()) }

    /// Capture the scope before the authenticated GET and pass that exact scope
    /// on return. Malformed/empty readback clears only the same live session.
    func acceptReadback(_ response: [String: Any]?, fetchedFor scope: FutureContextScope) {
        acceptReadback(response, fetchedFor: scope, currentScope: captureScope())
    }

    func acceptReadback(_ response: [String: Any]?, fetchedFor scope: FutureContextScope,
                        currentScope: FutureContextScope?) {
        updateAccess(to: currentScope)
        guard scope == currentScope, scope.consentRevision == consentRevision else { return }
        replace(with: FutureSavedContext.sleep(fromTwin: response).map { Record(scope: scope, context: $0) })
    }

    func value(currentScope: FutureContextScope?) -> FutureSavedContext? {
        guard let currentScope, currentScope.consentRevision == consentRevision,
              let record, record.scope == currentScope else { return nil }
        return record.context
    }

    /// Call on the existing synchronous AI revocation and account boundaries.
    /// A new consent or sign-in must establish a new readback; never restore data.
    func updateAccess(to currentScope: FutureContextScope?) {
        if currentScope == nil { invalidate() }
        else if record?.scope != currentScope { replace(with: nil) }
    }

    func invalidate() {
        consentRevision = UUID()
        replace(with: nil)
    }

    private func replace(with next: Record?) {
        if record != next { record = next }
    }
}
