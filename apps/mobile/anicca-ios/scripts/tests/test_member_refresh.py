"""Use the production header method with in-memory accounts and offline refresh."""
from pathlib import Path
import shutil
import subprocess
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/Services/NetworkSessionManager.swift"

STUBS = """
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
struct Member {
    var userId = "member"
    var jwtAccessToken: String?
    var accessTokenExpiresAt: Date?
}
enum Status {
    case signedIn(Member), signedOut
    var accessToken: String? {
        if case .signedIn(let c) = self { return c.jwtAccessToken }
        return nil
    }
}
@MainActor final class AppState {
    static let shared = AppState()
    var authStatus = Status.signedOut
    var chatGeneration = UUID()
}
@MainActor final class NetworkSessionManager {
    var refreshed: Member?
    func refreshIfNeeded(owner: String) async throws {
        print("refresh", owner)
        if let refreshed { AppState.shared.authStatus = .signedIn(refreshed) }
    }
}
"""

CASES = """
@MainActor func check() async throws {
    let manager = NetworkSessionManager()
    let url = URL(string: "https://example.invalid")!
    for token in [nil, "", "valid"] as [String?] {
        AppState.shared.authStatus = .signedIn(Member(jwtAccessToken: token))
        manager.refreshed = Member(jwtAccessToken: "new")
        var request = URLRequest(url: url)
        try await manager.setAuthHeaders(for: &request)
        print(request.value(forHTTPHeaderField: "Authorization") ?? "none")
    }
    for replacement in [nil, Member(userId: "other", jwtAccessToken: "other-token")] {
        AppState.shared.authStatus = .signedIn(Member())
        manager.refreshed = replacement
        var request = URLRequest(url: url)
        do {
            try await manager.setAuthHeaders(for: &request)
            print("unexpected success")
        } catch NetworkSessionManager.AuthError.notAuthenticated {}
        print(request.value(forHTTPHeaderField: "Authorization") ?? "none")
    }
}
try await check()
"""


@unittest.skipUnless(shutil.which("swift"), "Swift required")
class MemberRefresh(unittest.TestCase):
    def test_session_reentry(self):
        source = SOURCE.read_text()
        auth = (SOURCE.parents[1] / "AppState.swift").read_text()
        state = auth[auth.index("    struct MemberRecovery"):auth.index("    @Published private(set) var userProfile")]
        profile = (SOURCE.parents[1] / "Models/UserProfile.swift").read_text()
        coordinator = (SOURCE.parents[1] / "Authentication/AuthCoordinator.swift").read_text()
        recover = coordinator[coordinator.index("    func recover("):coordinator.index("    private func exchange(")]
        helpers = source[source.index("extension NetworkSessionManager {"):source.index("// MARK: - v0.3")]
        code = STUBS.split("struct Member")[0] + profile[profile.index("struct UserCredentials:"):]
        code += auth[auth.index("extension AuthStatus {"):auth.index("enum PurchaseEnvironmentStatus")]
        code += """
@MainActor final class AppState {
    static let shared = AppState()
    func saveUserCredentials(_ member: UserCredentials) {}
""" + state.replace("@Published private(set) ", "") + auth[
            auth.index("    func updateAccessToken("):auth.index("    func clearUserCredentials(")] + """
}
func Member() -> UserCredentials { UserCredentials(userId: "member", displayName: "", email: nil) }
@MainActor enum KeychainService {
    static var saved: Data?
    static var locked = false
    static func load(account: String) -> Data? { locked ? nil : saved }
    static func read(account: String) throws -> Data? {
        if locked { throw URLError(.cannotOpenFile) }
        return saved
    }
    static func save(_ data: Data, account: String) throws { saved = data }
}
enum AppConfig { static let proxyBaseURL = URL(string: "https://example.invalid")! }
@MainActor final class NetworkSessionManager {
    var status = 401
    var error = "invalid_refresh_token"
    var beforeReply: (() -> Void)?
    var session: NetworkSessionManager { self }
    private var pendingRefresh: (owner: String, generation: UUID, token: Data, id: UUID, task: Task<Void, Error>)?
    func data(for req: URLRequest) async throws -> (Data, URLResponse) {
        if status == 0 { throw URLError(.notConnectedToInternet) }
        beforeReply?()
        return (try JSONSerialization.data(withJSONObject: ["error":error]),
            HTTPURLResponse(url:req.url!,statusCode:status,httpVersion:nil,headerFields:nil)!)
    }
}
""" + helpers + """
struct ASAuthorization { let credential: Any }
struct ASAuthorizationAppleIDCredential {
    let identityToken: Data? = Data("fixture".utf8)
    let user: String
}
@MainActor final class AuthCoordinator {
    var exchanges = 0
    func exchange(identityToken: String, nonce: String, userId: String) async throws -> [String: Any] {
        exchanges += 1
        return ["userId":userId, "token":"new", "refreshToken":"rotated"]
    }
""" + recover + """
}
@MainActor func check() async {
    let manager = NetworkSessionManager()
    let app = AppState.shared
    for mode in ["locked","offline","server","other","changed","rotated","absent","invalid"] {
        app.authStatus = .signedOut
        app.authStatus = .signedIn(Member())
        KeychainService.saved = mode == "absent" ? nil : Data("old".utf8)
        KeychainService.locked = mode == "locked"
        manager.status = mode == "server" ? 500 : mode == "offline" ? 0 : 401
        manager.error = mode == "other" ? "other" : "invalid_refresh_token"
        manager.beforeReply = {
            if mode == "changed" { app.authStatus = .signedOut; app.authStatus = .signedIn(Member()) }
            if mode == "rotated" { KeychainService.saved = Data("rotated".utf8) }
        }
        var req = URLRequest(url: AppConfig.proxyBaseURL)
        try? await manager.setAuthHeaders(for: &req)
        print(mode, app.memberRecovery != nil)
    }
    guard let recovery = app.memberRecovery else { return }
    let id = app.chatGeneration
    let login = AuthCoordinator()
    await login.recover(recovery, nonce: "", result: .failure(URLError(.cancelled)))
    print(login.exchanges, app.chatGeneration == id, app.memberRecovery == recovery)
    for user in ["other", "member"] {
        let credential = ASAuthorizationAppleIDCredential(user: user)
        await login.recover(recovery, nonce: "fixture", result: .success(ASAuthorization(credential: credential)))
        if user == "other" {
            print(app.authStatus.accessToken == nil, KeychainService.saved == Data("old".utf8))
        }
    }
    print(app.chatGeneration == id, app.memberRecovery == nil, app.authStatus.accessToken == "new")
    app.authStatus = .signedOut
    app.authStatus = .signedIn(Member())
    app.renew(recovery, member: "member", token: "stale", refresh: "stale", expiresAt: nil)
    print(app.authStatus.accessToken == nil, KeychainService.saved == Data("rotated".utf8))
}
await check()
"""
        run = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[:1500])
        self.assertEqual(run.stdout.splitlines(), [
            "locked false", "offline false", "server false", "other false", "changed false",
            "rotated false", "absent true", "invalid true", "0 true true",
            "true true", "true true true", "true true"
        ])

    def test_member_recovery(self):
        source = SOURCE.read_text()
        start = source.index("extension NetworkSessionManager {")
        end = source.index("private func refreshIfNeeded", start)
        code = STUBS + source[start:end] + "}\n" + CASES
        run = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[:1000])
        self.assertEqual(run.stdout.splitlines(), [
            "refresh member", "Bearer new", "refresh member", "Bearer new", "Bearer valid",
            "refresh member", "none", "refresh member", "none",
        ])


if __name__ == "__main__":
    unittest.main()
