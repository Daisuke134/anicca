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

    private let sample = #"{"simulated":true,"future":{"week":"A quieter week","month":"A slower morning","environment":"The light on the desk","small_step":"Open the curtains","scene":"morning"}}"#

    func testRequiresAnObservedRoutineAndConsent() throws {
        XCTAssertNil(LifePreview.request(routine: "   ", goal: "sleep", lang: "en", allowed: true))
        XCTAssertNil(LifePreview.request(routine: "read", goal: "", lang: "en", allowed: false))
        let body = try XCTUnwrap(LifePreview.request(routine: " read ", goal: " ", lang: "ja", allowed: true))
        let wire = try XCTUnwrap(JSONSerialization.jsonObject(with: body) as? [String: Any])
        XCTAssertEqual(wire["message"] as? String, "")
        XCTAssertEqual(wire["context"] as? [String: String], ["routine": "read", "lang": "ja", "intervention_channel": "future_preview"])
    }

    func testForecastIsNotAnOrdinaryChatOrAFixedScore() throws {
        let scene = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        XCTAssertEqual(scene.scene, .morning)
        XCTAssertNotEqual(scene.week, scene.month)
        XCTAssertNil(LifePreview.parse(Data(#"{"reply":"Hi","simulated":true}"#.utf8)))
        for (find, replace) in [("true", "false"), ("true", "true,\"degraded\":true"),
                                ("quieter week", "81%"), ("A quieter week", "A slower morning"), ("Open the curtains", "  "),
                                ("morning", "unknown"), ("morning", "unknown%")] {
            let data = Data(sample.replacingOccurrences(of: find, with: replace).utf8)
            XCTAssertNil(LifePreview.parse(data))
        }
    }

    func testEveryEnvironmentAndLanguage() {
        for kind in ["night", "desk", "home", "outdoors", "morning"] {
            let s = sample.replacingOccurrences(of: #""scene":"morning""#, with: #""scene":""# + kind + #"""#)
            XCTAssertEqual(LifePreview.parse(Data(s.utf8))?.scene.rawValue, kind)
        }
        for language in L10n.supportedLocales {
            XCTAssertNotNil(LifePreview.request(routine: "walk", goal: "rest", lang: language, allowed: true))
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
