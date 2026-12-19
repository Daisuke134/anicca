"""Execute the real offering-refresh method with deterministic fake SDK calls.

No store, RevenueCat account, device, network, receipt, or purchase is used.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

APP_ROOT = Path(__file__).resolve().parents[2]
MANAGER = APP_ROOT / "aniccaios/Services/SubscriptionManager.swift"
POLICY = APP_ROOT / "aniccaios/Onboarding/PaywallPackageSelection.swift"
FIXTURE = r'''
import Foundation

struct FakeFailure: Error {}

struct Offering {
    let identifier: String
}

struct Offerings {
    let current: Offering?
    var all: [String: Offering] { [:] }
}

@MainActor final class Purchases {
    static let shared = Purchases()
    var appUserID = "synthetic-first"
    private(set) var requests = 0
    var callbacks = [Int: CheckedContinuation<Offerings, Error>]()
    func offerings() async throws -> Offerings {
        requests += 1
        let number = requests
        return try await withCheckedThrowingContinuation { callbacks[number] = $0 }
    }
    func complete(_ number: Int, _ value: String?) {
        guard let callback = callbacks.removeValue(forKey: number) else { fatalError("Not in flight") }
        if let value { callback.resume(returning: Offerings(current: Offering(identifier: value))) }
        else { callback.resume(throwing: FakeFailure()) }
    }
}

@MainActor struct Storefront {
    static var region = "JPN"
    static var reads = 0
    static var current: Storefront? {
        get async {
            reads += 1
            return Storefront(countryCode: region)
        }
    }
    let countryCode: String
}

@MainActor final class AppState {
    static let shared = AppState()
    var currentStorefrontCountryCode: String?
    var cachedOfferingStorefrontCountryCode: String?
    var storefrontRevision = 0
    var cachedOffering: Offering?
    func updateOffering(_ value: Offering?, storefrontCountryCode: String? = nil) {
        cachedOffering = value
        cachedOfferingStorefrontCountryCode = storefrontCountryCode?.uppercased()
    }
    func recordStorefrontCountryCode(_ code: String?) {
        guard currentStorefrontCountryCode != code?.uppercased() else { return }
        currentStorefrontCountryCode = code?.uppercased()
        storefrontRevision += 1
        cachedOfferingStorefrontCountryCode = nil
    }
}

@MainActor final class Subject {
    private var offerings: Offerings?
    // EXTRACT_FIELDS
    private var isConfigured = true
    private static func resolveAniccaOffering(from offerings: Offerings) -> Offering? { offerings.current }
    // EXTRACT_METHOD
}

@main struct Runner {
    @MainActor static func until(_ ready: () -> Bool) async {
        for _ in 0..<5000 {
            if ready() { return }
            await Task.yield()
        }
        fatalError("Fixture did not enter its expected state")
    }

    @MainActor static func main() async {
        let sdk = Purchases.shared
        let subject = Subject()
        let state = AppState.shared
        state.recordStorefrontCountryCode("JPN")
        state.updateOffering(Offering(identifier: "confirmed"), storefrontCountryCode: "JPN")
        let a = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 1 }
        let b = Task { await subject.refreshOfferings() }
        await until { Storefront.reads >= 2 }
        let requestCount = sdk.requests
        let preserved = state.cachedOfferingStorefrontCountryCode == "JPN"
        sdk.complete(1, "jp")
        if requestCount == 2 { sdk.complete(2, "jp") }
        let r1 = await a.value
        let r2 = await b.value
        print("overlap calls=\(requestCount) caller_results=\(r1),\(r2) preserved_while_refreshing=\(preserved)")
        guard requestCount == 1, r1, r2, preserved else { exit(1) }

        let failed = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 2 }
        sdk.complete(2, nil)
        let failedResult = await failed.value
        precondition(!failedResult && state.cachedOffering?.identifier == "jp" && state.cachedOfferingStorefrontCountryCode == "JPN")

        let old = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 3 }
        Storefront.region = "USA"
        let next = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 4 }
        sdk.complete(4, "us")
        let newResult = await next.value
        sdk.complete(3, "old-jp")
        let oldResult = await old.value
        precondition(newResult && !oldResult && state.cachedOffering?.identifier == "us" && state.cachedOfferingStorefrontCountryCode == "USA")

        let formerAccount = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 5 }
        sdk.appUserID = "synthetic-new"
        let newAccount = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 6 }
        sdk.complete(6, "new-account")
        let newAccountResult = await newAccount.value
        sdk.complete(5, "old-account")
        let formerAccountResult = await formerAccount.value
        precondition(newAccountResult && !formerAccountResult && state.cachedOffering?.identifier == "new-account")

        let dismissedView = Task { await subject.refreshOfferings() }
        await until { sdk.requests == 7 }
        let readsBeforeSecondCaller = Storefront.reads
        let stillWaiting = Task { await subject.refreshOfferings() }
        await until { Storefront.reads > readsBeforeSecondCaller }
        dismissedView.cancel()
        sdk.complete(7, "retained")
        let dismissedResult = await dismissedView.value
        let waitingResult = await stillWaiting.value
        precondition(!dismissedResult && waitingResult && sdk.requests == 7)
        print("same-store failure, new-store supersession, new-account supersession and dismissed caller: 4/4")
    }
}
'''


@unittest.skipUnless(shutil.which("swiftc"), "Swift compiler is required for offering concurrency replay")
class OfferingRefreshSingleFlight(unittest.TestCase):
    def test_refresh_coalesces_and_ignores_replaced_scope(self):
        source = MANAGER.read_text()
        fields = [line for line in source.splitlines()
                  if "private var offeringsRefreshGeneration" in line
                  or "private var offeringRefresh:" in line]
        self.assertTrue(fields)
        start = source.index("    @discardableResult\n    func refreshOfferings()")
        end = source.index("    func refreshCustomerInfo()", start)
        harness = FIXTURE.replace("    // EXTRACT_FIELDS", "\n".join(fields)).replace(
            "    // EXTRACT_METHOD", source[start:end]
        )
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            swift_file = temp / "Harness.swift"
            binary = temp / "test-offering-refresh"
            swift_file.write_text(harness)
            compile_result = subprocess.run(
                ["swiftc", "-swift-version", "5", str(POLICY), str(swift_file), "-o", str(binary)],
                capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("overlap calls=1 caller_results=true,true preserved_while_refreshing=true", result.stdout)
            self.assertIn("supersession and dismissed caller: 4/4", result.stdout)


if __name__ == "__main__":
    unittest.main()
