import Foundation

/// 面談(インタビュー)の質問バンク v1。
/// 出題は Manager が今日消費するフィールドに限定する (anicca-ops #1616 実装計画 v1)。
/// 文言は質問バンク v0.1 のコンシューマー向け改稿版。勝者の方式: 1画面1問 (Duolingo)、
/// エリア別マイクロインタビューとローテーション (Twineo)。
struct InterviewQuestion {
    enum Kind { case choice, scale, free }
    enum Area: String, CaseIterable {
        case personality, sleep, morning, mood, people, rhythm, goal
        var lastAskedKey: String { "anicca.iv.last.\(rawValue)" }
    }
    struct Option {
        let id: String      // サーバーの SEMANTIC マップが読む選択肢 ID (オンボと同じ規約)
        let label: String   // 表示ラベル (日本語)
        let labelEn: String // 表示ラベル (英語)
        var displayLabel: String { L10n.t(label, labelEn, ko: L10n.koJourney[label]) }
    }
    let id: String          // バンク管理用 ("A1" など)
    let area: Area
    let kind: Kind
    let text: String        // アニッチャの声の問いかけ (日本語)
    let textEn: String      // 問いかけ (英語)
    var displayText: String { L10n.t(text, textEn, ko: L10n.koJourney[text]) }
    let options: [Option]   // choice/scale で使用。free は空
    let twinKey: String     // state.answers / 送信先のキー
    let skippable: Bool

    static let scaleLabels = ["まったく違う", "あまり違う", "どっちとも", "まあそう", "まさにそれ"]
    static let scaleLabelsEn = ["Not me at all", "Not really", "In between", "Kind of me", "That's me"]

    /// scale 用の選択肢を作る (値は 1-5 の文字列、反転はサーバー側が処理するので素の値)
    static func scaleOptions() -> [Option] {
        (0..<5).map { Option(id: String($0 + 1), label: scaleLabels[$0], labelEn: scaleLabelsEn[$0]) }
    }
}

enum InterviewBank {
    static let questions: [InterviewQuestion] = [
        // A. 性格 (scale → b5_*)
        .init(id: "A1", area: .personality, kind: .scale, text: "初めましての人にも、けっこう自分から話しかけちゃうほう?", textEn: "Do you often start conversations with people you just met?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_e1", skippable: false),
        .init(id: "A2", area: .personality, kind: .scale, text: "ひとりの時間って、実はけっこう大事?", textEn: "Is time alone actually pretty important to you?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_e2", skippable: false),
        .init(id: "A3", area: .personality, kind: .scale, text: "相手の気持ち、考えすぎちゃうくらい考えるほう?", textEn: "Do you think about others’ feelings almost too much?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_a1", skippable: false),
        .init(id: "A4", area: .personality, kind: .scale, text: "つい人のあら探しをしちゃうこと、ある?", textEn: "Do you catch yourself finding faults in people?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_a2", skippable: false),
        .init(id: "A5", area: .personality, kind: .scale, text: "やるって決めたことは、最後までやりきるタイプ?", textEn: "Once you decide to do something, do you see it through?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_c1", skippable: false),
        .init(id: "A6", area: .personality, kind: .scale, text: "計画より、その日の気分で動いちゃうこと多い?", textEn: "Do you often go with the mood of the day rather than a plan?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_c2", skippable: false),
        .init(id: "A7", area: .personality, kind: .scale, text: "ちょっとのことでソワソワしちゃうこと、ある?", textEn: "Do little things make you restless?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_n1", skippable: false),
        .init(id: "A8", area: .personality, kind: .scale, text: "しめ切りが迫っても、案外おだやかでいられる?", textEn: "Can you stay calm even with a deadline approaching?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_n2", skippable: false),
        .init(id: "A9", area: .personality, kind: .scale, text: "新しいことって、ワクワクする?", textEn: "Do new things excite you?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_o1", skippable: false),
        .init(id: "A10", area: .personality, kind: .scale, text: "「慣れたやり方があるなら、変えなくてよくない?」って思うほう?", textEn: "Do you think 'if a familiar way works, why change it?'", options: InterviewQuestion.scaleOptions(), twinKey: "b5_o2", skippable: false),
        // B. 睡眠 (choice → sleep)
        .init(id: "B1", area: .sleep, kind: .choice, text: "平日、だいたい何時間くらい寝てる?", textEn: "On weekdays, how many hours do you usually sleep?", options: [
            .init(id: "5", label: "5時間未満", labelEn: "Under 5 hours"), .init(id: "57", label: "5〜7時間", labelEn: "5-7 hours"),
            .init(id: "79", label: "7〜9時間", labelEn: "7-9 hours"), .init(id: "9", label: "9時間以上", labelEn: "9+ hours")], twinKey: "sleep", skippable: false),
        // C. 朝 (choice → morning)
        .init(id: "C1", area: .morning, kind: .choice, text: "朝、布団から出るのって?", textEn: "How is getting out of bed in the morning for you?", options: [
            .init(id: "e", label: "へっちゃら", labelEn: "Easy"), .init(id: "m", label: "たまにラク", labelEn: "Sometimes easy"),
            .init(id: "h", label: "けっこうツラい", labelEn: "Pretty hard")], twinKey: "morning", skippable: false),
        // D. 気分 (choice → overwhelm)
        .init(id: "D1", area: .mood, kind: .choice, text: "頭がパンパンになる感覚って、どのくらいある?", textEn: "How often does your head feel completely full?", options: [
            .init(id: "ow1", label: "ほぼない", labelEn: "Rarely"), .init(id: "ow2", label: "たまに", labelEn: "Sometimes"),
            .init(id: "ow3", label: "よくある", labelEn: "Often"), .init(id: "ow4", label: "いつも", labelEn: "Always")], twinKey: "overwhelm", skippable: false),
        // E. まわりの人 (choice → support)
        .init(id: "E1", area: .people, kind: .choice, text: "つらいとき、頼れる人っている?", textEn: "Do you have people you can count on when things are hard?", options: [
            .init(id: "sp1", label: "たくさんいる", labelEn: "Many"), .init(id: "sp2", label: "数人いる", labelEn: "A few"),
            .init(id: "sp3", label: "1、2人", labelEn: "One or two"), .init(id: "sp4", label: "あんまりいない", labelEn: "Not really")], twinKey: "support", skippable: false),
        // F. 生活リズム (choice → routine)
        .init(id: "F1", area: .rhythm, kind: .choice, text: "いまの毎日のリズム、どう?", textEn: "How is your daily rhythm these days?", options: [
            .init(id: "rt1", label: "気に入ってる", labelEn: "I like it"), .init(id: "rt2", label: "まあまあ", labelEn: "It’s okay"),
            .init(id: "rt3", label: "変えたい", labelEn: "I want to change it")], twinKey: "routine", skippable: false),
        // H. 目標 (free → goal_text として送信。端末では state.goal にも反映)
        .init(id: "H1", area: .goal, kind: .free, text: "いまいちばん叶えたいことって何?", textEn: "What do you want to achieve most right now?", options: [], twinKey: "goal_text", skippable: true),
    ]

    static let sessionLength = 5

    /// 画面に出す学習の進みは、実際に答えた質問の数だけで表す。
    static func answeredCount(_ answers: [String: [String]]) -> Int {
        questions.filter { answers[$0.twinKey]?.first?.isEmpty == false }.count
    }

    /// ローテーション v1: 最も長く出題していないエリアを選び、その中で未回答の問を優先して最大 sessionLength 問。
    /// 全問回答済みのエリアなら先頭から再出題する (再出題間隔の制御は v2、anicca-ops #1616 R-3)。
    static func nextSession(answers: [String: [String]], now: Date = Date()) -> [InterviewQuestion] {
        let defaults = UserDefaults.standard
        let area = InterviewQuestion.Area.allCases.min { a, b in
            defaults.object(forKey: a.lastAskedKey) as? Date ?? .distantPast <
                defaults.object(forKey: b.lastAskedKey) as? Date ?? .distantPast
        } ?? .personality
        let pool = questions.filter { $0.area == area }
        let unanswered = pool.filter { answers[$0.twinKey]?.first?.isEmpty != false }
        return Array((unanswered.isEmpty ? pool : unanswered).prefix(sessionLength))
    }

    static func markAsked(_ area: InterviewQuestion.Area, now: Date = Date()) {
        UserDefaults.standard.set(now, forKey: area.lastAskedKey)
    }
}
