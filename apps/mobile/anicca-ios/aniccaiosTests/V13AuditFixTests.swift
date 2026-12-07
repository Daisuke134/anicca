import Testing
import Foundation
@testable import aniccaios

/// v13 監査修正(2026-12-06)の回帰テスト。
/// 送信ペイロードが「言語に依存しない意味値」と「observed_at」になっていることを固定する。
struct V13AuditFixTests {

    @Test("sleep id becomes a language-independent band")
    func sleepBand() {
        #expect(OnboardingSemantics.sleepBand("5") == "under-5")
        #expect(OnboardingSemantics.sleepBand("57") == "5-7")
        #expect(OnboardingSemantics.sleepBand("79") == "7-9")
        #expect(OnboardingSemantics.sleepBand("9") == "over-9")
        #expect(OnboardingSemantics.sleepBand(nil) == nil)
    }

    @Test("option ids become semantic values, never ow3-style ids")
    func semanticAnswers() {
        let answers: [String: [String]] = [
            "sleep": ["57"], "morning": ["h"], "overwhelm": ["ow3"],
            "support": ["sp4"], "routine": ["rt3"],
        ]
        let out = OnboardingSemantics.semanticAnswers(answers: answers)
        #expect(out["sleep_band"] == "5-7")
        #expect(out["morning"] == "hard struggle")
        #expect(out["overwhelm"] == "often")
        #expect(out["support"] == "hardly anyone")
        #expect(out["routine"] == "wants to improve routine")
        #expect(!out.values.contains("ow3"))
    }

    @Test("outcome encodes observed_at, not at")
    func outcomeTimeKey() throws {
        let o = ManagerOutcome(deliveryId: "goal-2", event: "goal_done", value: "goal-2",
                               observedAt: "2026-12-07T00:00:00Z")
        let data = try JSONEncoder().encode(o)
        let json = try #require(JSONSerialization.jsonObject(with: data) as? [String: Any])
        #expect(json["observed_at"] as? String == "2026-12-07T00:00:00Z")
        #expect(json["at"] == nil)
        #expect(json["delivery_id"] as? String == "goal-2")
    }
}
