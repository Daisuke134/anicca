import XCTest

/// The first minute as a person goes through it: two breaths, two answers, "No, thank you" to the plans.
/// Ends on the consent screen. Ids come from V13/Elder/ and Onboarding/PaywallIntroSteps.swift.
@MainActor
enum ElderFirstMinute {
    static func pass(_ app: XCUIApplication, seen: (String) -> Void = { _ in },
                     file: StaticString = #filePath, line: UInt = #line) {
        func wait(_ id: String, _ seconds: TimeInterval = 30) -> XCUIElement {
            let button = app.buttons.matching(identifier: id).firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: seconds), "Missing \(id)", file: file, line: line)
            return button
        }
        func press(_ button: XCUIElement) {
            button.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
        // The words move on by themselves, so wait for the last line instead of racing it.
        press(wait("elder-next", 60))
        press(wait("elder-next"))
        let worry = wait("elder-pick-none")
        seen("worry")
        press(worry)
        press(wait("elder-next", 60))
        press(wait("elder-pick-never"))
        press(wait("elder-next"))
        press(wait("elder-next"))
        let free = wait("paywall-entry-free")
        seen("path")
        press(free)
    }
}
