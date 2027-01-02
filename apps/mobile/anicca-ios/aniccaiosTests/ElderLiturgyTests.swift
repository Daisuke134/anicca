import XCTest
@testable import aniccaios

final class ElderLiturgyTests: XCTestCase {
    func testBundledLiturgyHasThreeCanonicalSectionsWithSources() {
        let liturgy = ElderLiturgy.load(from: Bundle(for: AppState.self))
        XCTAssertEqual(liturgy.sections.map(\.id), ["refuge", "paritta", "merit"])
        XCTAssertEqual(liturgy.allLines.count, 10)
        for section in liturgy.sections {
            XCTAssertFalse(section.ref.isEmpty, "Missing canonical ref for \(section.id)")
            XCTAssertNotNil(section.sourceURL, "Invalid SuttaCentral URL for \(section.id)")
            XCTAssertTrue(section.sourceURLString.hasPrefix("https://suttacentral.net/"), "Source URL must point to SuttaCentral for \(section.id)")
            for lang in ["ja", "en", "es", "fr", "de", "pt-BR", "ko"] {
                XCTAssertFalse(section.title.value(for: lang).trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                XCTAssertFalse(section.sourceLabel.value(for: lang).trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            for line in section.lines {
                XCTAssertFalse(line.ref.isEmpty, "Missing line ref for \(line.id)")
                XCTAssertFalse(line.pali.isEmpty, "Missing Pali text for \(line.id)")
                for lang in ["ja", "en", "es", "fr", "de", "pt-BR", "ko"] {
                    XCTAssertFalse(line.text(for: lang).trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
        }
    }

    func testStepsOrderFullAndSingleSection() {
        let liturgy = ElderLiturgy.load(from: Bundle(for: AppState.self))
        let allSteps = liturgy.steps()
        XCTAssertEqual(allSteps.count, 10)
        XCTAssertEqual(allSteps.first?.section.id, "refuge")
        XCTAssertEqual(allSteps.last?.section.id, "merit")
        XCTAssertEqual(allSteps.filter(\.isSectionStart).map { $0.section.id }, ["refuge", "paritta", "merit"])
        for (i, step) in allSteps.enumerated() {
            XCTAssertEqual(step.index, i)
            XCTAssertEqual(step.total, 10)
        }

        let parittaOnly = liturgy.steps(sectionID: "paritta")
        XCTAssertEqual(parittaOnly.count, 4)
        XCTAssertTrue(parittaOnly.allSatisfy { $0.section.id == "paritta" })
        XCTAssertEqual(parittaOnly.first?.isSectionStart, true)
        XCTAssertEqual(parittaOnly.dropFirst().allSatisfy { !$0.isSectionStart }, true)
    }

    func testAudioResourceNamesMatchBundledFiles() {
        let bundle = Bundle(for: AppState.self)
        let liturgy = ElderLiturgy.load(from: bundle)
        for lang in ["ja", "en"] {
            XCTAssertTrue(liturgy.hasBundledAudio(for: lang, bundle: bundle), "Missing bundled Elder voice set for \(lang)")
            for line in liturgy.allLines {
                let expected = "elder_\(lang)_\(line.id.replacingOccurrences(of: ".", with: "_"))"
                XCTAssertEqual(line.audioResourceName(for: lang), expected)
                XCTAssertNotNil(line.audioURL(for: lang, bundle: bundle), "Missing bundled Elder voice \(expected).m4a")
            }
        }
    }

    @MainActor
    func testPlayerCanPauseResumeAndStopImmediately() {
        let liturgy = ElderLiturgy.load(from: Bundle(for: AppState.self))
        let player = ElderLiturgyPlayer()
        let steps = liturgy.steps()
        player.start(steps: steps)
        XCTAssertEqual(player.state, .playing)
        XCTAssertEqual(player.currentIndex, 0)

        player.pause()
        XCTAssertEqual(player.state, .paused)

        player.resume()
        XCTAssertEqual(player.state, .playing)

        player.stop()
        XCTAssertEqual(player.state, .stopped)
    }
}
