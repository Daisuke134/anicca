import XCTest
@testable import aniccaios

final class FutureSimulationTests: XCTestCase {
    func testSixLocaleHelperReturnsAllLocales() {
        let original = L10n.lang
        defer { L10n.lang = original }

        let cases: [(String, String)] = [
            ("ja", "これから"),
            ("en", "Future"),
            ("es", "Futuro"),
            ("fr", "Futur"),
            ("de", "Zukunft"),
            ("pt-BR", "FuturoBR")
        ]
        for (locale, expected) in cases {
            L10n.lang = locale
            let value = L10n.t6(ja: "これから", en: "Future", es: "Futuro", fr: "Futur", de: "Zukunft", ptBR: "FuturoBR")
            XCTAssertEqual(value, expected, "Mismatch for locale \(locale)")
        }
    }

    func testFutureSimulationProducesThreeValidArmsWithRecommendedWinner() {
        let arms = FutureSimulationModel.arms(goal: "朝ちゃんと起きたい", answers: ["iv_a1": ["opt1"], "iv_a2": ["opt2"]])
        XCTAssertEqual(arms.count, 3)
        XCTAssertEqual(arms.filter { $0.isRecommended }.count, 1)

        let recommended = arms.first { $0.isRecommended }!
        let baseline = arms.first { $0.id == "stay_as_is" }!
        XCTAssertGreaterThan(recommended.day30Score, baseline.day30Score)
        for arm in arms {
            XCTAssertEqual(arm.trajectory.count, 5)
            for point in arm.trajectory {
                XCTAssertGreaterThanOrEqual(point, 0)
                XCTAssertLessThanOrEqual(point, 100)
            }
        }
    }

    func testTwinLevelMilestonesProgressMonotonicallyAndHaveNoLatinInJapanese() {
        let original = L10n.lang
        defer { L10n.lang = original }
        L10n.lang = "ja"

        let lv1 = TwinLevelMilestone.current(for: 25)
        let lv2 = TwinLevelMilestone.current(for: 50)
        let lv3 = TwinLevelMilestone.current(for: 75)
        let lv4 = TwinLevelMilestone.current(for: 92)

        XCTAssertEqual([lv1.level, lv2.level, lv3.level, lv4.level], [1, 2, 3, 4])
        let latin = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
        for m in [lv1, lv2, lv3, lv4] {
            XCTAssertNil(m.title.rangeOfCharacter(from: latin), "Japanese milestone must not contain Latin chars: \(m.title)")
        }
    }
}
