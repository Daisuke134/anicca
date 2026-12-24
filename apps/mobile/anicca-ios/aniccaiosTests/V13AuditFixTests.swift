import Testing
import Foundation
@testable import aniccaios

/// v13 監査修正(2026-12-06)の回帰テスト。
/// 送信ペイロードが「言語に依存しない意味値」になっていることを固定する。
/// (結果の記録 observed_at は DecisionRecorderTests が v2 スキーマで固定する。)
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

    @Test("interview sync payload strips name and preserves semantic + b5 + goal fields")
    func interviewSyncPayload() {
        let answers: [String: [String]] = [
            "b5_e1": ["4"],
            "sleep": ["57"],
            "morning": ["m"],
            "goal_text": ["sleep earlier"],
            "name": ["ShouldNotLeak"],
        ]
        let payload = InterviewView.syncPayload(from: answers)
        #expect(payload["b5_e1"] == "4")
        #expect(payload["sleep"] == "5-7")
        #expect(payload["sleep_band"] == "5-7")
        #expect(payload["morning"] == "sometimes easy")
        #expect(payload["goal_text"] == "sleep earlier")
        #expect(payload["name"] == nil)
        #expect(ChatClient.twinDeadlineSeconds <= 60)
        #expect(ChatClient.twinDeadlineSeconds > 20)
    }
}
