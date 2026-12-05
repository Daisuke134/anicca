import Foundation

// MARK: - 言語・文言(体験練り込みで変更される前提。すべてここに変数化)
// 出所: files/design/onboarding-v13/screens.md(デザイン承認済み 2026-12-04)

enum L10n {
    // テスト用の上書き(起動引数 -ANICCA_LANG ja / en)。未指定なら端末の言語に従う
    static var lang: String = {
        if let forced = UserDefaults.standard.string(forKey: "ANICCA_LANG"), !forced.isEmpty {
            return forced
        }
        return Locale.current.language.languageCode?.identifier == "ja" ? "ja" : "en"
    }()
    static func t(_ ja: String, _ en: String) -> String { lang == "ja" ? ja : en }
}

enum StepKind {
    case welcome            // 1枚目(I Am ch2型)
    case account            // アカウント(Headspace step4型)
    case input(key: String, placeholder: String, optional: Bool) // 名前/目標
    case choice(key: String, multi: Bool, optional: Bool, options: [ChoiceOption])
    case scale(keys: [String], items: [String]) // 5段階の同意度(ツイン用: Mini-IPIP型)
    case building           // ツイン生成中の演出(実際のシミュ呼び出しとは連動しない)
    case notification       // 通知プライミング(Finch s16型)
    case paywall(index: Int) // Finch s34-37型
}

struct ChoiceOption {
    let id: String
    let title: String
}

struct V13OnboardingStep {
    let kind: StepKind
    let title: String
    let subtitle: String
    let mascot: String      // Resources/img のマスコット名
    let source: String      // 写した元(画面定義書の参照用。UIには出さない)
}

enum OnboardingConfig {

    // MARK: 未決事項(Issueで決定。決まるまで変数のまま)
    static var includeUnder18Option = true      // Issue: 18歳未満の扱い
    static var includeGenderQuestion = true     // Issue: 性別収集の要否・法務
    static var priceYearly = 34.99              // Issue: 価格
    static var priceYearlyList = 69.99          // Issue: 価格(定価表示)
    static var freeTrialDays = 7                // Issue: 無料期間
    static var showPaywall = true               // ソフトペイウォール(スキップ可)

    static var mascotName: String { L10n.t("アニッチャ", "Anicca") }

    static var steps: [V13OnboardingStep] {
        var list: [V13OnboardingStep] = [
            .init(kind: .welcome,
                  title: L10n.t("毎日30秒。\nあなたの分身が育つ", "30 seconds a day.\nYour twin grows"),
                  subtitle: "", mascot: "canonical",
                  source: "I Am ch2 Welcome (screensdesign)"),
            .init(kind: .account,
                  title: L10n.t("アカウントを作ろう", "Create your account"),
                  subtitle: L10n.t("ツインの育ちを保存するために使います", "So we can save your twin"),
                  mascot: "happy", source: "Headspace onboarding step4 (uilane)"),
            .init(kind: .input(key: "name",
                               placeholder: L10n.t("名前", "Name"), optional: false),
                  title: L10n.t("あなたの名前は?", "What is your name?"),
                  subtitle: L10n.t("アニッチャがこう呼びます", "Anicca will call you this"),
                  mascot: "happy", source: "Finch s11 (Revyl Atlas)"),
            .init(kind: .choice(key: "daily", multi: false, optional: false, options: [
                      .init(id: "5", title: L10n.t("1日5分 · カジュアル", "5 min / day · Casual")),
                      .init(id: "10", title: L10n.t("1日10分 · レギュラー", "10 min / day · Regular")),
                      .init(id: "15", title: L10n.t("1日15分 · シリアス", "15 min / day · Serious")),
                      .init(id: "20", title: L10n.t("1日20分 · インテンス", "20 min / day · Intense"))]),
                  title: L10n.t("1日の目標は?", "What is your daily goal?"),
                  subtitle: "", mascot: "happy", source: "Duolingo q7 (screenrove)"),
        ]

        // 年齢(Issue未決: includeUnder18Option)
        var ageOptions: [ChoiceOption] = []
        if includeUnder18Option { ageOptions.append(.init(id: "u18", title: L10n.t("18歳未満", "Under 18"))) }
        ageOptions += ["18-24", "25-34", "35-44", "45-54", "55+"].map { .init(id: $0, title: $0) }
        list.append(.init(kind: .choice(key: "age", multi: false, optional: false, options: ageOptions),
                          title: L10n.t("何歳ですか?", "How old are you?"),
                          subtitle: L10n.t("あなたに合わせるために使います", "This helps us personalize"),
                          mascot: "happy", source: "Finch s18"))

        // 性別(Issue未決: includeGenderQuestion)
        if includeGenderQuestion {
            list.append(.init(kind: .choice(key: "gender", multi: false, optional: false, options: [
                                  .init(id: "m", title: L10n.t("男性", "Male")),
                                  .init(id: "f", title: L10n.t("女性", "Female")),
                                  .init(id: "nb", title: L10n.t("ノンバイナリー", "Non-binary")),
                                  .init(id: "x", title: L10n.t("答えない", "Prefer not to answer"))]),
                              title: L10n.t("性別は?", "What's your gender?"),
                              subtitle: "", mascot: "happy", source: "Finch s19"))
        }

        list += [
            .init(kind: .choice(key: "sleep", multi: false, optional: false, options: [
                      .init(id: "5", title: L10n.t("5時間未満", "Less than 5 hours")),
                      .init(id: "57", title: L10n.t("5-7時間", "5-7 hours")),
                      .init(id: "79", title: L10n.t("7-9時間", "7-9 hours")),
                      .init(id: "9", title: L10n.t("9時間より多い", "More than 9 hours"))]),
                  title: L10n.t("ふだん、夜どれくらい眠る?", "How long do you usually sleep at night?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s21"),
            .init(kind: .choice(key: "morning", multi: false, optional: false, options: [
                      .init(id: "e", title: L10n.t("とても簡単", "Very easy")),
                      .init(id: "m", title: L10n.t("ときどき簡単", "Sometimes easy")),
                      .init(id: "h", title: L10n.t("つらい", "Hard struggle"))]),
                  title: L10n.t("布団から出るのは、どれくらい簡単?", "How easy is it for you to get out of bed?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s22"),
            .init(kind: .choice(key: "mood", multi: false, optional: false, options: [
                      .init(id: "2", title: L10n.t("とても良い", "Very good")),
                      .init(id: "1", title: L10n.t("良い", "Good")),
                      .init(id: "0", title: L10n.t("ふつう", "Okay")),
                      .init(id: "m1", title: L10n.t("悪い", "Bad")),
                      .init(id: "m2", title: L10n.t("とても悪い", "Very bad"))]),
                  title: L10n.t("いまの気分は?", "How is your mood right now?"),
                  subtitle: "", mascot: "happy", source: "I Am ch18"),
            .init(kind: .choice(key: "moodr", multi: true, optional: false, options: [
                      .init(id: "sle", title: L10n.t("睡眠", "Sleep")),
                      .init(id: "wor", title: L10n.t("仕事", "Work")),
                      .init(id: "rel", title: L10n.t("人間関係", "Relationships")),
                      .init(id: "bod", title: L10n.t("体調", "Health")),
                      .init(id: "wea", title: L10n.t("天気", "Weather")),
                      .init(id: "oth", title: L10n.t("ほか", "Other"))]),
                  title: L10n.t("その気分の理由は?", "What is the reason for that mood?"),
                  subtitle: L10n.t("いくつでも", "Pick any"),
                  mascot: "happy", source: "I Am ch19"),
            // ツイン用の質問(出典: Twin-2K-500 CC-BY-4.0 の測定項目に対応。Big Five=Mini-IPIP(IPIPはパブリックドメイン)、リスク/損失=Dean & Ortoleva 型)
            .init(kind: .scale(keys: ["b5_e1"], items: [L10n.t("パーティーでは盛り上げ役だ", "I am the life of the party")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_e2"], items: [L10n.t("あまり自分から話さない", "I don't talk a lot")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_a1"], items: [L10n.t("人の気持ちに共感する", "I sympathize with others' feelings")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_a2"], items: [L10n.t("他人の悩みにはあまり関心がない", "I am not interested in other people's problems")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_c1"], items: [L10n.t("やるべき用事はすぐ片づける", "I get chores done right away")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_c2"], items: [L10n.t("物を元の場所に戻し忘れがち", "I often forget to put things back")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_n1"], items: [L10n.t("気分の波がよくある", "I have frequent mood swings")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_n2"], items: [L10n.t("たいていリラックスしている", "I am relaxed most of the time")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_o1"], items: [L10n.t("想像力が豊かだ", "I have a vivid imagination")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .scale(keys: ["b5_o2"], items: [L10n.t("抽象的な話は理解しにくい", "I have difficulty understanding abstract ideas")]),
                  title: L10n.t("あなたに近いのは?", "How much does this fit you?"),
                  subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ。5段階で選んでね", "So I can talk the way that fits you. Pick 1 to 5"),
                  mascot: "happy", source: "Twin-2K-500 Big Five / Mini-IPIP"),
            .init(kind: .choice(key: "risk", multi: false, optional: false, options: [
                      .init(id: "sure", title: L10n.t("確実に5,000円", "Sure 5,000 yen")),
                      .init(id: "mid", title: L10n.t("どちらでもいい", "Either is fine")),
                      .init(id: "gamble", title: L10n.t("コイン投げで1万円か0円", "Coin flip: 10,000 or 0"))]),
                  title: L10n.t("どっちを選ぶ?", "Which would you take?"),
                  subtitle: L10n.t("あなたの選び方のクセを知るために", "To learn how you decide"), mascot: "happy", source: "Twin-2K-500 risk aversion (Dean & Ortoleva)"),
            .init(kind: .choice(key: "loss", multi: false, optional: false, options: [
                      .init(id: "no", title: L10n.t("やらない", "No")),
                      .init(id: "maybe", title: L10n.t("迷う", "Unsure")),
                      .init(id: "yes", title: L10n.t("やる", "Yes"))]),
                  title: L10n.t("コイン投げで、表なら+1万円、裏なら-5,000円。やる?", "Coin flip: heads +10,000 yen, tails -5,000 yen. Play?"),
                  subtitle: L10n.t("あなたの選び方のクセを知るために", "To learn how you decide"), mascot: "happy", source: "Twin-2K-500 loss aversion (Dean & Ortoleva)"),
            .init(kind: .building,
                  title: L10n.t("あなたのツインをつくっているよ", "Building your twin"),
                  subtitle: L10n.t("答えてくれたことから、ツインが育ち始めます", "Your twin starts growing from your answers"),
                  mascot: "happy", source: "演出のみ(承認18画面には無い追加。ツイン質問のあとに挿入)"),
            .init(kind: .input(key: "goal",
                               placeholder: L10n.t("たとえば: 朝、ちゃんと起きたい", "e.g. wake up on time"),
                               optional: true),
                  title: L10n.t("いま、いちばん叶えたいことは?", "What is your main goal right now?"),
                  subtitle: L10n.t("空のままでもOK", "Optional"),
                  mascot: "happy", source: "I Am ch23"),
            .init(kind: .notification,
                  title: L10n.t("アニッチャから\nリマインドを受け取ろう", "Get reminders\nfrom Anicca"),
                  subtitle: "", mascot: "happy", source: "Finch s16"),
        ]

        // ペイウォール(Issue未決: 価格・無料期間。showPaywall=falseで丸ごとスキップ可能)
        if showPaywall {
            for i in 0..<1 {  // 実課金は既存の RevenueCat ペイウォール(PaywallFlowContainer)を使う。偽の4枚は使わない
                list.append(.init(kind: .paywall(index: i), title: "", subtitle: "",
                                  mascot: i == 1 ? "canonical" : (i == 2 ? "excited" : "happy"),  // モックv13.html準拠: pw2=canonical, pw3=excited
                                  source: "Finch s\(34 + i)"))
            }
        }
        return list
    }
}
