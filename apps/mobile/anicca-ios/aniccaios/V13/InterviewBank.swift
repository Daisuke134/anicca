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
        var emoji: String {
            switch self {
            case .personality: return "🧠"
            case .sleep: return "😴"
            case .morning: return "🌅"
            case .mood: return "💭"
            case .people: return "👥"
            case .rhythm: return "🔄"
            case .goal: return "🎯"
            }
        }
        var nameJa: String {
            switch self {
            case .personality: return "性格"
            case .sleep: return "ねむり"
            case .morning: return "あさ"
            case .mood: return "きもち"
            case .people: return "まわりの人"
            case .rhythm: return "生活リズム"
            case .goal: return "目標"
            }
        }
        var nameEn: String {
            switch self {
            case .personality: return "Personality"
            case .sleep: return "Sleep"
            case .morning: return "Mornings"
            case .mood: return "Mood"
            case .people: return "People"
            case .rhythm: return "Routine"
            case .goal: return "Goals"
            }
        }
    }
    struct Option {
        let id: String      // サーバーの SEMANTIC マップが読む選択肢 ID (オンボと同じ規約)
        let label: String   // 表示ラベル (日本語)
    }
    let id: String          // バンク管理用 ("A1" など)
    let area: Area
    let kind: Kind
    let text: String        // アニッチャの声の問いかけ
    let options: [Option]   // choice/scale で使用。free は空
    let twinKey: String     // state.answers / 送信先のキー
    let skippable: Bool

    static let scaleLabels = ["まったく違う", "あまり違う", "どっちとも", "まあそう", "まさにそれ"]

    /// scale 用の選択肢を作る (値は 1-5 の文字列、反転はサーバー側が処理するので素の値)
    static func scaleOptions() -> [Option] {
        (0..<5).map { Option(id: String($0 + 1), label: scaleLabels[$0]) }
    }
}

enum InterviewBank {
    static let questions: [InterviewQuestion] = [
        // A. 性格 (scale → b5_*)
        .init(id: "A1", area: .personality, kind: .scale, text: "初めましての人にも、けっこう自分から話しかけちゃうほう?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_e1", skippable: false),
        .init(id: "A2", area: .personality, kind: .scale, text: "ひとりの時間って、実はけっこう大事?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_e2", skippable: false),
        .init(id: "A3", area: .personality, kind: .scale, text: "相手の気持ち、考えすぎちゃうくらい考えるほう?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_a1", skippable: false),
        .init(id: "A4", area: .personality, kind: .scale, text: "つい人のあら探しをしちゃうこと、ある?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_a2", skippable: false),
        .init(id: "A5", area: .personality, kind: .scale, text: "やるって決めたことは、最後までやりきるタイプ?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_c1", skippable: false),
        .init(id: "A6", area: .personality, kind: .scale, text: "計画より、その日の気分で動いちゃうこと多い?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_c2", skippable: false),
        .init(id: "A7", area: .personality, kind: .scale, text: "ちょっとのことでソワソワしちゃうこと、ある?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_n1", skippable: false),
        .init(id: "A8", area: .personality, kind: .scale, text: "しめ切りが迫っても、案外おだやかでいられる?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_n2", skippable: false),
        .init(id: "A9", area: .personality, kind: .scale, text: "新しいことって、ワクワクする?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_o1", skippable: false),
        .init(id: "A10", area: .personality, kind: .scale, text: "「慣れたやり方があるなら、変えなくてよくない?」って思うほう?", options: InterviewQuestion.scaleOptions(), twinKey: "b5_o2", skippable: false),
        // B. 睡眠 (choice → sleep)
        .init(id: "B1", area: .sleep, kind: .choice, text: "平日、だいたい何時間くらい寝てる?", options: [
            .init(id: "5", label: "5時間未満"), .init(id: "57", label: "5〜7時間"),
            .init(id: "79", label: "7〜9時間"), .init(id: "9", label: "9時間以上")], twinKey: "sleep", skippable: false),
        // C. 朝 (choice → morning)
        .init(id: "C1", area: .morning, kind: .choice, text: "朝、布団から出るのって?", options: [
            .init(id: "e", label: "へっちゃら"), .init(id: "m", label: "たまにラク"),
            .init(id: "h", label: "けっこうツラい")], twinKey: "morning", skippable: false),
        // D. 気分 (choice → overwhelm)
        .init(id: "D1", area: .mood, kind: .choice, text: "頭がパンパンになる感覚って、どのくらいある?", options: [
            .init(id: "ow1", label: "ほぼない"), .init(id: "ow2", label: "たまに"),
            .init(id: "ow3", label: "よくある"), .init(id: "ow4", label: "いつも")], twinKey: "overwhelm", skippable: false),
        // E. まわりの人 (choice → support)
        .init(id: "E1", area: .people, kind: .choice, text: "つらいとき、頼れる人っている?", options: [
            .init(id: "sp1", label: "たくさんいる"), .init(id: "sp2", label: "数人いる"),
            .init(id: "sp3", label: "1、2人"), .init(id: "sp4", label: "あんまりいない")], twinKey: "support", skippable: false),
        // F. 生活リズム (choice → routine)
        .init(id: "F1", area: .rhythm, kind: .choice, text: "いまの毎日のリズム、どう?", options: [
            .init(id: "rt1", label: "気に入ってる"), .init(id: "rt2", label: "まあまあ"),
            .init(id: "rt3", label: "変えたい")], twinKey: "routine", skippable: false),
        // H. 目標 (free → goal_text として送信。端末では state.goal にも反映)
        .init(id: "H1", area: .goal, kind: .free, text: "いまいちばん叶えたいことって何?", options: [], twinKey: "goal_text", skippable: true),
    ]

    static let sessionLength = 5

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

    /// ローテーションで次に選ばれるエリア (面談タブの予告表示と nextSession で共有するための単一の実装)。
    static func nextArea(now: Date = Date()) -> InterviewQuestion.Area {
        let defaults = UserDefaults.standard
        return InterviewQuestion.Area.allCases.min { a, b in
            defaults.object(forKey: a.lastAskedKey) as? Date ?? .distantPast <
                defaults.object(forKey: b.lastAskedKey) as? Date ?? .distantPast
        } ?? .personality
    }

    /// 面談タブの予告・「つぎ」バッジ用: ローテーション順で、まだ未回答の質問が残っている最初のエリア。
    /// 全エリア完了時は nil (完了状態をそのまま表示する)。
    static func nextAreaWithWork(answers: [String: [String]], now: Date = Date()) -> InterviewQuestion.Area? {
        let first = nextArea(now: now)
        let all = InterviewQuestion.Area.allCases
        guard let startIdx = all.firstIndex(of: first) else { return nil }
        for offset in 0..<all.count {
            let area = all[(startIdx + offset) % all.count]
            if answeredCount(area: area, answers: answers) < questions.filter({ $0.area == area }).count {
                return area
            }
        }
        return nil
    }

    /// 指定エリアのセッション (面談タブのエリア行タップから)。未回答を優先、全問回答済みなら先頭から。
    static func areaSession(_ area: InterviewQuestion.Area, answers: [String: [String]]) -> [InterviewQuestion] {
        let pool = questions.filter { $0.area == area }
        let unanswered = pool.filter { answers[$0.twinKey]?.first?.isEmpty != false }
        return Array((unanswered.isEmpty ? pool : unanswered).prefix(sessionLength))
    }

    /// エリアごとの回答済み数 (実データのみ。面談タブの進捗表示用)。
    static func answeredCount(area: InterviewQuestion.Area, answers: [String: [String]]) -> Int {
        questions.filter { $0.area == area && answers[$0.twinKey]?.first?.isEmpty == false }.count
    }

    /// 全バンクの回答済み数 (ツインスコアカードのプログレス用)。
    static func answeredCount(answers: [String: [String]]) -> Int {
        questions.filter { answers[$0.twinKey]?.first?.isEmpty == false }.count
    }
}
