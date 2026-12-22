#!/bin/bash
# Run in apps/mobile/anicca-ios. No SDK, network, or generated events.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -f "$tmp/main.swift" "$tmp/check"; rmdir "$tmp"' EXIT
cat >"$tmp/main.swift" <<'SW'
import Foundation
import CoreGraphics
// Read local resources directly so a development-language fallback cannot hide a missing key.
var labels = Set(["paywall_no_payment_now_cancel", "paywall_cancel_anytime_settings"])
for view in ["PaywallVariantBView", "RetentionOfferSheet"] {
    let source = try String(contentsOfFile: "aniccaios/Onboarding/\(view).swift", encoding: .utf8)
    for key in source.components(separatedBy: "\"") where
        key.range(of: "^(paywall|soft_paywall|retention|common)_[a-z_]+$", options: .regularExpression) != nil {
        labels.insert(key)
    }
}
var missing = [String]()
// Exercise the actual strings with distinct markers, including nested billing periods.
for locale in ["en", "ja", "fr", "es", "de", "pt-BR"] {
    let url = URL(fileURLWithPath: "aniccaios/Resources/\(locale).lproj/Localizable.strings")
    let strings = try PropertyListSerialization.propertyList(from: Data(contentsOf: url), format: nil) as! [String: String]
    let absent = labels.filter { key in
        let text = strings[key]?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        return text.isEmpty || text == key
    }
    if !absent.isEmpty {
        missing.append(contentsOf: absent.sorted().map { "\(locale) \($0)" })
        continue
    }
    precondition(Set(["yearly", "monthly", "weekly"].map { strings["paywall_b_plan_" + $0]! }).count == 3)
    precondition(strings["paywall_plan_cta_subscribe"] != strings["paywall_b_cta_trial"])
    for key in ["paywall_plan_price_yearly", "retention_renewal_disclosure"] {
        precondition(strings[key]!.components(separatedBy: "%@").count == 2, "\(locale) \(key)")
    }
}
if !missing.isEmpty {
    print("Missing billing labels:", missing.count, missing.joined(separator: ", "))
    exit(1)
}
print("Six billing locales passed:", labels.count, "keys per locale")
let viewport = CGRect(x: 0, y: 0, width: 320, height: 600)
let frame = CGRect(x: 10, y: 540, width: 300, height: 60)
func observation(_ product: String = "annual", _ offering: String = "soft", _ trial: Bool = true,
                 _ state: PaywallTrialPresentation = .conditional, rect: CGRect = frame,
                 price: Decimal = 4900, currency: String? = "JPY", active: Bool = true, covered: Bool = false) -> PaywallDisclosure? {
    PaywallDisclosure(product: product, offering: offering, hasTrial: trial, presentation: state,
                      price: price, currency: currency, frame: rect, viewport: viewport, active: active, covered: covered)
}
for bad in [CGRect.zero, .null, .infinite, frame.offsetBy(dx: 0, dy: 1),
            frame.offsetBy(dx: -11, dy: 0), frame.offsetBy(dx: 0, dy: -541)] {
    precondition(observation(rect: bad) == nil)
}
precondition(observation(active: false) == nil && observation(covered: true) == nil)
var seen = Set<PaywallDisclosure>()
for item in [observation(), observation(rect: frame.offsetBy(dx: 0, dy: -40)),
             observation("annual", "soft", true, .eligible), observation("annual", "soft", true, .none),
             observation("annual", "soft", false, .none), observation("monthly", "soft", false, .none),
             observation("annual", "hard"), observation()] {
    seen.insert(item!)
}
precondition(seen.count == 6)
precondition(observation()!.priceMicros == 4900000000 && observation()!.currencyCode == "JPY")
precondition(observation(price: Decimal(string: "19.99")!, currency: "USD")!.priceMicros == 19990000)
precondition(observation(price: Decimal(string: "0.001")!, currency: "KWD")!.priceMicros == 1000)
for bad in [Decimal.nan, -1, 0, Decimal(string: "0.0000001")!, Decimal.greatestFiniteMagnitude] {
    precondition(observation(price: bad)!.priceMicros == nil)
}
for bad in [nil, "usd", "", "US", "US1", "USD ", "XXX", "XTS"] as [String?] {
    precondition(observation(currency: bad)!.currencyCode == nil)
}
seen.insert(observation(price: 5000)!)
seen.insert(observation(currency: "USD")!)
precondition(seen.count == 8)
print("Visibility boundaries and disclosure deduplication passed")
SW
# Execute the exact sender with an in-memory sink. No Mixpanel initialization.
src=aniccaios/Onboarding/PaywallVariantBView.swift
grep -Fq 'price: package.storeProduct.price, currency: package.storeProduct.currencyCode,' "$src"
cat >>"$tmp/main.swift" <<'SW'
typealias MixpanelType = Any
enum Signal { case paywallDisclosureVisible }
final class AnalyticsManager {
    static let shared = AnalyticsManager()
    var records = [[String: Any]]()
    func track(_ event: Signal, properties: [String: Any]) { records.append(properties) }
}
final class Sender {
    let flowID = "v13-onboarding"
    var seenDisclosures = Set<PaywallDisclosure>()
SW
sed -n '/^    private func recordDisclosure(/,/^    }$/p' "$src" >> "$tmp/main.swift"
cat >>"$tmp/main.swift" <<'SW'
    func run() {
        recordDisclosure(observation(covered: true))
        recordDisclosure(observation())
        recordDisclosure(observation())
        recordDisclosure(observation(price: Decimal(string: "19.99")!, currency: "USD"))
        recordDisclosure(observation(currency: nil))
        recordDisclosure(observation(price: 0))
    }
}
Sender().run()
let rows = AnalyticsManager.shared.records
precondition(rows.count == 3)
precondition(rows[0]["price_micros"] as? Int == 4900000000 && rows[0]["currency_code"] as? String == "JPY")
precondition(rows[1]["price_micros"] as? Int == 19990000 && rows[1]["currency_code"] as? String == "USD")
for row in rows.suffix(1) {
    precondition(row["price_micros"] == nil && row["currency_code"] == nil)
}
print("Disclosure property pairs passed")
SW
swiftc -swift-version 5 aniccaios/Onboarding/PaywallPackageSelection.swift "$tmp/main.swift" -o "$tmp/check"
"$tmp/check"
grep -Fq '.anchorPreference(key: DisclosureBounds.self' "$src"
grep -Fq '.overlayPreferenceValue(DisclosureBounds.self)' "$src"
grep -Fq 'seenDisclosures.insert(item).inserted' "$src"
grep -Fq 'case paywallDisclosureVisible = "paywall_disclosure_visible"' aniccaios/Services/AnalyticsManager.swift
analytics=aniccaios/Services/AnalyticsManager.swift
echo 'enum Context {' > "$tmp/main.swift"
sed -n '/^    static func analyticsEnvironment(/,/^    }$/p' "$analytics" >> "$tmp/main.swift"
cat >> "$tmp/main.swift" <<'SW'
}
for (receipt, store, simulator, expected) in [
    (nil, nil, true, "simulator"), ("receipt", nil, true, "simulator"),
    ("sandboxReceipt", nil, false, "sandbox"), (nil, nil, false, "unknown"),
    ("other", nil, false, "unknown"), ("receipt", "validation", false, "unknown"),
    ("receipt", nil, false, "unknown"), ("receipt", "production", false, "production"),
    (nil, "sandbox", false, "sandbox")
] as [(String?, String?, Bool, String)] {
    precondition(Context.analyticsEnvironment(receiptName: receipt, verifiedStore: store, simulator: simulator) == expected)
}
print("Analytics environment classification passed")
SW
swiftc "$tmp/main.swift" -o "$tmp/check"
"$tmp/check"
grep -Fq 'let environment = Self.analyticsEnvironment(' "$analytics"
