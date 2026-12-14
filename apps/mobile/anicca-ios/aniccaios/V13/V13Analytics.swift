import Foundation
import Mixpanel

/// v13 フローの計測配線 (本人指示 12/10 13:06: v13 も既存と同じイベント分類で計測する)。
/// 既存の AnalyticsEvent 分類をそのまま使い、property の flow="v13" で旧フローと区別する。
/// 回答内容・チャット本文・自由記述フィードバック本文は一切送らない (プライバシー保護方針と同じ)。
@MainActor
enum V13Analytics {
    static let flow = "v13"

    private static func stepName(_ index: Int) -> String {
        let steps = OnboardingConfig.steps
        guard steps.indices.contains(index) else { return "done" }
        switch steps[index].kind {
        case .welcome: return "welcome"
        case .input(let key, _, _): return "input.\(key)"
        case .choice(let key, _, _, _): return "choice.\(key)"
        case .scenario(let key, _): return "scenario.\(key)"
        case .notification: return "notification"
        case .paywall(let index): return "paywall.\(index)"
        }
    }

    static func onboardingStarted() {
        AnalyticsManager.shared.track(.onboardingStarted, properties: ["flow": flow])
    }
    static func onboardingStepViewed(_ index: Int) {
        let p: [String: MixpanelType] = ["flow": flow, "step": stepName(index), "step_index": index]
        AnalyticsManager.shared.track(.onboardingStepViewed, properties: p)
    }
    static func onboardingStepCompleted(_ index: Int) {
        let p: [String: MixpanelType] = ["flow": flow, "step": stepName(index), "step_index": index]
        AnalyticsManager.shared.track(.onboardingStepCompleted, properties: p)
    }
    static func onboardingPaywallArrived() {
        AnalyticsManager.shared.track(.onboardingPaywallArrived, properties: ["flow": flow])
    }
    static func onboardingCompleted() {
        AnalyticsManager.shared.track(.onboardingCompleted, properties: ["flow": flow])
    }

    static func consentViewed() {
        AnalyticsManager.shared.track(.onboardingStepViewed, properties: ["flow": flow, "step": "ai_consent"])
    }
    static func consentAgreed() {
        AnalyticsManager.shared.track(.onboardingStepCompleted, properties: ["flow": flow, "step": "ai_consent"])
    }

    static func chatOpened() {
        AnalyticsManager.shared.track(.talkTabOpened, properties: ["flow": flow])
        AnalyticsManager.shared.track(.sessionStarted, properties: ["flow": flow, "surface": "chat"])
    }
    static func chatClosed() {
        AnalyticsManager.shared.track(.sessionCompleted, properties: ["flow": flow, "surface": "chat"])
    }
    /// チャットの返答が届いた = v13 の intervention 配信。既存の intervention_delivered 分類に載せる。
    static func chatReplyDelivered(deliveryId: String) {
        AnalyticsManager.shared.trackInterventionDelivered(
            deliveryId: deliveryId, messageId: deliveryId,
            candidateIDs: nil, assignedProbability: nil,
            source: "v13_chat", at: Date()
        )
    }
    /// 返答が届いた = 成功。実測レイテンシ(ms)を残し、固まりの実態を計測で可視化する。
    static func chatReplyLatency(latencyMs: Int) {
        AnalyticsManager.shared.track(.chatReplyLatency, properties: ["flow": flow, "latency_ms": latencyMs])
    }
    /// 返答が失敗/期限切れ。理由(timeout / http_<code> / decode / no_token)と実測レイテンシを残す。
    /// サイレントな失敗を PostHog/Mixpanel で見えるようにし、オーナーに聞かなくても分かるようにする。
    static func chatReplyFailed(reason: String, latencyMs: Int) {
        AnalyticsManager.shared.track(.chatReplyFailed, properties: ["flow": flow, "reason": reason, "latency_ms": latencyMs])
    }

    static func interviewOpened() {
        AnalyticsManager.shared.track(.sessionStarted, properties: ["flow": flow, "surface": "interview"])
    }
    static func interviewClosed() {
        AnalyticsManager.shared.track(.sessionCompleted, properties: ["flow": flow, "surface": "interview"])
    }

    static func menuOpened() {
        AnalyticsManager.shared.track(.settingsOpened, properties: ["flow": flow])
    }

    /// 1タップ・アプリ内フィードバック送信 (自由記述テキストは送らず、構造化タグと有無のみ計測)。
    static func feedbackSubmitted(sentiment: String, topic: String, hasNote: Bool, surface: String) {
        let p: [String: MixpanelType] = [
            "flow": flow,
            "sentiment": sentiment,
            "topic": topic,
            "has_note": hasNote,
            "surface": surface,
        ]
        AnalyticsManager.shared.track(.feedbackFormSubmitted, properties: p)
    }

    static func feedbackSkipped(surface: String) {
        let p: [String: MixpanelType] = ["flow": flow, "surface": surface]
        AnalyticsManager.shared.track(.feedbackFormSkipped, properties: p)
    }

    /// Order 3: Boba-style 3-question Clinging Reduction Survey (structured tags only, zero PII).
    static func clingingSurveySubmitted(
        overall: String,
        clingingRelief: String,
        silenceAwareness: String,
        surface: String
    ) {
        let p: [String: MixpanelType] = [
            "flow": flow,
            "survey_kind": "clinging_v1",
            "overall": overall,
            "clinging_relief": clingingRelief,
            "silence_awareness": silenceAwareness,
            "surface": surface,
        ]
        AnalyticsManager.shared.track(.feedbackFormSubmitted, properties: p)
    }

    static func clingingSurveySkipped(surface: String) {
        let p: [String: MixpanelType] = [
            "flow": flow,
            "survey_kind": "clinging_v1",
            "surface": surface,
        ]
        AnalyticsManager.shared.track(.feedbackFormSkipped, properties: p)
    }
}
