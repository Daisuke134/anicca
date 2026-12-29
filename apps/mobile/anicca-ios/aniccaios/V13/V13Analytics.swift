import Foundation
import Mixpanel

/// v13 フローの計測配線 (本人指示 12/10 13:06: v13 も既存と同じイベント分類で計測する)。
/// 既存の AnalyticsEvent 分類をそのまま使い、property の flow="v13" で旧フローと区別する。
/// チャット本文・自由記述は送らない。3問の選択回答は本人が今回の共有を選んだ場合のみ。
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
        AnalyticsManager.shared.trackScreenViewedIfNeeded(screenID: .v13Consent, flowID: "v13-consent")
        AnalyticsManager.shared.track(.onboardingStepViewed, properties: ["flow": flow, "step": "ai_consent"])
    }
    static func consentAgreed() {
        AnalyticsManager.shared.track(.onboardingStepCompleted, properties: ["flow": flow, "step": "ai_consent"])
    }

    static let firstObservedOpenKey = "analytics.v13.firstObservedOpen"

    /// Includes upgrades and reinstalls. Only mark it after resolving the environment.
    static func recordFirstObservedOpen() {
        guard !UserDefaults.standard.bool(forKey: firstObservedOpenKey) else { return }
        AnalyticsManager.shared.track(.firstObservedOpen, properties: ["flow": flow])
    }

    enum PaywallStage: String { case entry, compare, reminder, plans, begun }
    enum PaywallDismissal: String { case free, close }
    static func paywallStage(_ stage: PaywallStage, flowID: String, by: PaywallDismissal? = nil) {
        guard flowID.hasPrefix("v13-") else { return }
        var properties: [String: MixpanelType] = ["flow_id": flowID, "stage": stage.rawValue]
        if let by { properties["by"] = by.rawValue }
        AnalyticsManager.shared.track(by == nil ? .paywallStageViewed : .onboardingPaywallDismissedFree,
                                      properties: properties)
    }

    static func chatLimit(_ event: AnalyticsEvent, noticeID: UUID) {
        AnalyticsManager.shared.track(event, properties: [
            "flow": flow, "surface": "chat", "limit_notice_id": noticeID.uuidString
        ])
    }

    static func milestone(_ milestone: PracticeProgress.Milestone) {
        AnalyticsManager.shared.track(.elderMilestone, properties: ["flow": flow, "milestone": milestone.rawValue])
    }

    /// 長老の場面が1つ出た。どの場面のあとに人がいなくなるかを見る。場面の名前だけで、文も答えも送らない。
    static func scene(_ name: String) {
        AnalyticsManager.shared.track(.elderScene, properties: ["flow": flow, "scene": name])
    }

    typealias SitResult = (exposure: ElderPlan.Exposure, practiceID: UUID, interrupted: Bool)

    static func started(_ sit: ElderPath.Sit, exposure: ElderPlan.Exposure) -> UUID {
        let id = UUID()
        AnalyticsManager.shared.track(.elderScene, properties: [
            "flow": flow, "scene": "room.sit." + sit.kind, "plan_id": exposure.planID,
            "exposure_id": exposure.id.uuidString, "practice_id": id.uuidString, "choice": exposure.choice(sit)
        ])
        return id
    }

    /// どの修行をしたかを数える。
    enum Practice: String { case sermon, aware, sit, walk, deed, mirror }
    /// `by` は「気づいた」だけに付ける。自分で開いて押したか、鐘に気づかされて押したか。
    static func practiced(_ practice: Practice, by: String? = nil, result: SitResult? = nil) {
        var properties: [String: MixpanelType] = ["flow": flow, "practice": practice.rawValue, "voice": elderVoice]
        properties["by"] = by
        if let (shown, id, interrupted) = result {
            properties["plan_id"] = shown.planID
            properties["exposure_id"] = shown.id.uuidString
            properties["practice_id"] = id.uuidString
            properties["outcome"] = interrupted ? "interrupted" : "completed"
        }
        AnalyticsManager.shared.track(.elderPractice, properties: properties)
    }

    /// 音のワークの結果。数と、合図の種類だけ。
    static func worked(_ kind: String, seconds: Int, result: [String: MixpanelType]) {
        AnalyticsManager.shared.track(.elderWork, properties: ["flow": flow, "kind": kind, "seconds": seconds].merging(result) { mine, _ in mine })
    }

    /// 長老の問いに押した答え（悩み、経験、どこで知ったか、いる場所、守れた戒の数）。守れなかった戒の名前は送らない。
    /// 送るものを増やす時は、先にストアの文、プライバシーポリシー、App Store の申告を直す。
    static func answered(_ question: String, _ answer: String) {
        AnalyticsManager.shared.track(.elderAnswer, properties: ["flow": flow, "question": question, "answer": answer])
    }

    /// 「明日の朝、会いに行く」への答え。
    static func morningVisit(_ result: String) {
        AnalyticsManager.shared.track(.notificationPermissionResult, properties: ["flow": flow, "source": "first_minute", "result": result])
    }

    /// 長老がホームで何をすすめたか。`elder_practice` と並べると、すすめた言葉で人が本当に動いた割合がわかる。
    /// 当日の提案そのものを見せた時だけ、受信した計画の番号と今回の表示の番号を付ける。
    static func offered(_ offer: String, textOnly: Bool = false, exposure: ElderPlan.Exposure? = nil) {
        var properties: [String: MixpanelType] = ["flow": flow, "offer": offer, "voice": textOnly ? "text_only" : elderVoice]
        if let exposure {
            properties["plan_id"] = exposure.planID
            properties["exposure_id"] = exposure.id.uuidString
        }
        AnalyticsManager.shared.track(.elderOffer, properties: properties)
    }

    /// 「友だちに見せる」を押した。共有画面の表示と操作の完了は別に数える。
    static func shareTapped(_ surface: String) {
        AnalyticsManager.shared.track(.elderShareTapped, properties: ["flow": flow, "surface": surface])
    }

    static func sharePresented(_ surface: String) {
        AnalyticsManager.shared.track(.elderSharePresented, properties: ["flow": flow, "surface": surface])
    }

    /// iOS が返した完了。コピーや保存も含み、相手への到達はわからない。
    static func shareCompleted(_ surface: String) {
        AnalyticsManager.shared.track(.elderShareCompleted, properties: ["flow": flow, "surface": surface])
    }

    /// 鐘が鳴って二時間のうちに、修行したか。鐘の種類、文の番号、予定の分、時刻の理由だけを送る。
    static func bell(_ rung: ElderMemory.Rung) {
        AnalyticsManager.shared.track(.elderBell, properties: [
            "flow": flow, "kind": rung.kind, "text": rung.text, "minute": rung.minute, "why": rung.why, "practised": rung.practised
        ].merging(lot(rung.lot)) { mine, _ in mine })
    }

    /// 鐘のくじを引いた。結果より先に送るので、そのあと来なかった人も「結果なし」として数えられる。
    static func bellDrawn(_ rung: ElderMemory.Rung) {
        AnalyticsManager.shared.track(.elderBellDrawn, properties: [
            "flow": flow, "kind": rung.kind, "text": rung.text, "minute": rung.minute, "why": rung.why
        ].merging(lot(rung.lot)) { mine, _ in mine })
    }

    /// 夜10時のひとことのくじを引いた。文の番号とくじの割合を、結果より先に送る。
    static func lastCallDrawn(_ call: ElderMemory.Rung) {
        AnalyticsManager.shared.track(.elderLastCallDrawn, properties: [
            "flow": flow, "kind": call.kind, "text": call.text, "minute": call.minute, "why": call.why
        ].merging(lot(call.lot)) { mine, _ in mine })
    }

    /// 夜10時のひとことのあと二時間のうちに、修行したか。文の番号とくじの割合も添える。
    static func lastCall(_ call: ElderMemory.Rung) {
        AnalyticsManager.shared.track(.elderLastCall, properties: [
            "flow": flow, "kind": call.kind, "text": call.text, "minute": call.minute, "why": call.why, "practised": call.practised
        ].merging(lot(call.lot)) { mine, _ in mine })
    }

    /// AIの長老の計画が届いた。計画の番号、話の札、鐘の数、座る種類と長さ、AIの名前。書かれた文は送らない。
    static func planned(_ plan: ElderPlan, practiceDays: Int) {
        var properties: [String: MixpanelType] = [
            "flow": flow, "teaching": plan.teaching, "bells": plan.bells.count, "sit": plan.sit.kind, "minutes": plan.sit.minutes,
            "model": plan.model, "practice_days": practiceDays
        ]
        properties["plan_id"] = plan.planID
        AnalyticsManager.shared.track(.elderPlan, properties: properties)
    }

    /// くじの番号、鳴らしたか、鳴る確率。まかせていない人の鐘には、つかない。
    private static func lot(_ lot: ElderMemory.Lot?) -> [String: MixpanelType] {
        lot.map { ["lot": $0.id, "sent": $0.sent, "chance": $0.chance] } ?? [:]
    }

    private static var elderVoice: String {
        !ElderVoice.speaks ? "text_only" : ElderVoice.isEnabled ? "on" : "off"
    }

    static func tabViewed(_ index: Int) {
        let screen: AnalyticsScreenID
        switch index {
        case 0: screen = .v13Home
        case 1: screen = .v13Interview
        case 2: screen = .v13Practice
        case 3: screen = .v13Chat
        case 4: screen = .v13Growth
        default: return
        }
        AnalyticsManager.shared.trackScreenViewedIfNeeded(screenID: screen, flowID: "v13-tabs")
    }

    @MainActor
    struct Attempt {
        enum Outcome: String { case reply, silence, failure, unconfigured, interrupted }
        let turnID: UUID
        let comedy: Bool
        let retry: Bool
        let attemptID = UUID()
        var properties: [String: MixpanelType] {
            ["turn_id": turnID.uuidString, "attempt_id": attemptID.uuidString,
             "flow": "v13", "is_retry": retry, "surface": comedy ? "comedy" : "chat"]
        }
        func finish(_ outcome: Outcome) {
            var payload = properties
            payload["outcome"] = outcome.rawValue
            AnalyticsManager.shared.track(.chatAttemptFinished, properties: payload)
        }
    }

    static func beginAttempt(turnID: UUID, comedy: Bool, retry: Bool) -> Attempt {
        let attempt = Attempt(turnID: turnID, comedy: comedy, retry: retry)
        AnalyticsManager.shared.track(.chatAttemptStarted, properties: attempt.properties)
        return attempt
    }

    static func chatOpened() {
        AnalyticsManager.shared.track(.talkTabOpened, properties: ["flow": flow])
        AnalyticsManager.shared.track(.sessionStarted, properties: ["flow": flow, "surface": "chat"])
    }
    static func chatClosed() {
        AnalyticsManager.shared.track(.sessionCompleted, properties: ["flow": flow, "surface": "chat"])
    }
    /// 画面に表示された返信を、成功した送信試行に結び付ける。
    static func chatReplyDelivered(deliveryId: String, attemptID: UUID) {
        AnalyticsManager.shared.trackInterventionDelivered(
            deliveryId: deliveryId, messageId: deliveryId,
            candidateIDs: nil, assignedProbability: nil,
            source: "v13_chat", at: Date(), attemptID: attemptID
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

    static func clingingSurveySubmitted(
        _ response: ClingingSurveyResponse,
        permission: DecisionRecorder.SurveyPermission,
        surface: String
    ) {
        guard permission.allows(current: DecisionRecorder.shared.surveyPermission,
                                synthetic: response.isSynthetic) else { return }
        let p: [String: MixpanelType] = [
            "flow": flow,
            "survey_kind": "clinging_v1",
            "overall": response.overall,
            "clinging_relief": response.clingingRelief,
            "silence_awareness": response.silenceAwareness,
            "surface": surface,
        ]
        AnalyticsManager.shared.track(.feedbackFormSubmitted, properties: p)
    }
}
