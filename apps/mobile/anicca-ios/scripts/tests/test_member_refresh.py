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
