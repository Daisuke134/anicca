import Testing
import Foundation
@testable import aniccaios

/// 面談バンクのローカライズ回帰テスト (本人指示 12/9: 日英混在ゼロを全対応言語で証明)。
/// 全16問・全選択肢・5段階ラベルに英訳があり、displayText/displayLabel が言語で切り替わることを固定する。
struct InterviewBankLocalizationTests {

    @Test("every question has a distinct English text")
    func questionEnCoverage() {
        #expect(InterviewBank.questions.count == 16)
        for q in InterviewBank.questions {
            #expect(!q.textEn.isEmpty, "\(q.id) has no textEn")
            #expect(q.textEn != q.text, "\(q.id) textEn must differ from Japanese text")
        }
    }

    @Test("every choice option has an English label")
    func optionEnCoverage() {
        for q in InterviewBank.questions where q.kind == .choice {
            for opt in q.options {
                #expect(!(opt.labelEn ?? "").isEmpty, "\(q.id)/\(opt.id) has no labelEn")
                #expect(opt.labelEn != opt.label, "\(q.id)/\(opt.id) labelEn must differ from Japanese label")
            }
        }
    }

    @Test("scale options have five English labels")
    func scaleEnCoverage() {
        #expect(InterviewQuestion.scaleLabelsEn.count == 5)
        #expect(InterviewQuestion.scaleLabelsEn.allSatisfy { !$0.isEmpty })
        #expect(InterviewBank.questions.contains { $0.kind == .scale })
        for q in InterviewBank.questions where q.kind == .scale {
            #expect(q.options.count == 5, "\(q.id) scale question must offer 5 options")
        }
    }

    @Test("displayText and displayLabel switch on L10n.lang")
    func displaySwitching() {
        let saved = L10n.lang
        defer { L10n.lang = saved }
        let q = InterviewBank.questions[0]
        L10n.lang = "ja"
        #expect(q.displayText == q.text)
        if let opt = q.options.first { #expect(opt.displayLabel == opt.label) }
        L10n.lang = "en"
        #expect(q.displayText == q.textEn)
        if let opt = q.options.first { #expect(opt.displayLabel == opt.labelEn) }
    }

    @Test("no Japanese characters leak into any English string")
    func noJapaneseInEnglish() {
        let japanese = CharacterSet(charactersIn: "\u{3040}"..."\u{30ff}").union(.init(charactersIn: "\u{4e00}"..."\u{9fff}"))
        func hasJapanese(_ s: String) -> Bool { s.rangeOfCharacter(from: japanese) != nil }
        for q in InterviewBank.questions {
            #expect(!hasJapanese(q.textEn), "\(q.id) textEn contains Japanese")
            for opt in q.options {
                if let en = opt.labelEn { #expect(!hasJapanese(en), "\(q.id)/\(opt.id) labelEn contains Japanese") }
            }
            for label in InterviewQuestion.scaleLabelsEn { #expect(!hasJapanese(label)) }
        }
    }

    @Test("progress counts only questions that were answered")
    func answeredCount() {
        #expect(Set(InterviewBank.questions.map(\.twinKey)).count == InterviewBank.questions.count)
        #expect(InterviewBank.answeredCount([:]) == 0)
        #expect(InterviewBank.answeredCount(["sleep": ["79"], "goal_text": [""], "morning": [], "name": ["x"]]) == 1)
        let all = Dictionary(uniqueKeysWithValues: InterviewBank.questions.map { ($0.twinKey, ["1"]) })
        #expect(InterviewBank.answeredCount(all) == InterviewBank.questions.count)
    }
}
