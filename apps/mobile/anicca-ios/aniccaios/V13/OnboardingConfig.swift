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
    case input(key: String, placeholder: String, optional: Bool) // 名前/目標
    case choice(key: String, multi: Bool, optional: Bool, options: [ChoiceOption])
    case scenario(key: String, options: [ScenarioOption]) // 自然な場面の質問(ツイン用)。1つ選ぶと対応する複数キーの値が入る
    case notification       // 通知プライミング(Finch s16型)
    case paywall(index: Int) // Finch s34-37型
}

struct ScenarioOption {
    let id: String
    let title: String
    let values: [String: String]   // answers にまとめてセットするキーと値(Big Five 2項目など)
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

    /// Big Five 1特性ぶんの場面質問。key は b5_<trait>1(正方向)と b5_<trait>2(逆転項目)に同時に値を入れる。
    private static func trait(_ t: String, ja: String, en: String, opts: [(String, String)]) -> V13OnboardingStep {
        let levels: [(String, String)] = [("5", "1"), ("4", "2"), ("2", "4"), ("1", "5")]
        let options = opts.enumerated().map { i, o in
            ScenarioOption(id: "\(t)\(i)", title: L10n.t(o.0, o.1), values: ["b5_\(t)1": levels[i].0, "b5_\(t)2": levels[i].1])
        }
        return .init(kind: .scenario(key: "scn_\(t)", options: options),
                     title: L10n.t(ja, en),
                     subtitle: L10n.t("あなたに合う話し方をつくるために聞くよ", "So I can talk the way that fits you"),
                     mascot: "happy", source: "Mini-IPIP style scenario (public domain items), reworded")
    }

    static var mascotName: String { L10n.t("アニッチャ", "Anicca") }

    static var steps: [V13OnboardingStep] {
        var list: [V13OnboardingStep] = [
            .init(kind: .welcome,
                  title: L10n.t("毎日30秒。\nあなたの分身が育つ", "30 seconds a day.\nYour twin grows"),
                  subtitle: "", mascot: "canonical",
                  source: "I Am ch2 Welcome (screensdesign)"),
            .init(kind: .input(key: "name",
                               placeholder: L10n.t("名前", "Name"), optional: false),
                  title: L10n.t("あなたの名前は?", "What is your name?"),
                  subtitle: L10n.t("アニッチャがこう呼びます", "Anicca will call you this"),
                  mascot: "happy", source: "Finch s11 (Revyl Atlas)"),
            .init(kind: .notification,
                  title: L10n.t("アニッチャから\nリマインドを受け取ろう", "Get reminders\nfrom Anicca"),
                  subtitle: "", mascot: "happy", source: "Finch s16"),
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
        list.append(.init(kind: .choice(key: "age", multi: false, optional: true, options: ageOptions),
                          title: L10n.t("何歳ですか?", "How old are you?"),
                          subtitle: L10n.t("あなたに合わせるために使います", "This helps us personalize"),
                          mascot: "happy", source: "Finch s18"))

        // 性別(Issue未決: includeGenderQuestion)
        if includeGenderQuestion {
            list.append(.init(kind: .choice(key: "gender", multi: false, optional: true, options: [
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
            // Finch s24-s26 「How's Life」3問(Revyl Atlas で題材を確認)。選択肢の文言は言い換え。
            .init(kind: .choice(key: "overwhelm", multi: false, optional: false, options: [
                      .init(id: "ow1", title: L10n.t("ほとんどない", "Almost never")),
                      .init(id: "ow2", title: L10n.t("ときどき", "Sometimes")),
                      .init(id: "ow3", title: L10n.t("よくある", "Often")),
                      .init(id: "ow4", title: L10n.t("ほとんどいつも", "Almost always"))]),
                  title: L10n.t("圧倒されると感じることは、どれくらいある?", "How often do you feel overwhelmed?"),
                  subtitle: "", mascot: "happy", source: "Finch s24 (Revyl Atlas)"),
            .init(kind: .choice(key: "support", multi: false, optional: false, options: [
                      .init(id: "sp1", title: L10n.t("たくさんいる", "A big circle")),
                      .init(id: "sp2", title: L10n.t("数人いる", "A few people")),
                      .init(id: "sp3", title: L10n.t("ひとりかふたり", "One or two")),
                      .init(id: "sp4", title: L10n.t("ほとんどいない", "Hardly anyone"))]),
                  title: L10n.t("頼れる人は、どれくらいいる?", "How big is your support network?"),
                  subtitle: "", mascot: "happy", source: "Finch s25 (Revyl Atlas)"),
            .init(kind: .choice(key: "routine", multi: false, optional: false, options: [
                      .init(id: "rt1", title: L10n.t("満足している", "Happy with it")),
                      .init(id: "rt2", title: L10n.t("まあまあ", "It's okay")),
                      .init(id: "rt3", title: L10n.t("整えたい", "I want to improve it"))]),
                  title: L10n.t("いまの毎日のリズムには、満足してる?", "How satisfied are you with your routine?"),
                  subtitle: "", mascot: "happy", source: "Finch s26 (Revyl Atlas)"),
            // ツイン用の質問(自然な場面形式)。測る特性は従来と同じ。
            // Big Five は Mini-IPIP 型(IPIPはパブリックドメイン)の各特性2項目(正方向 x1 / 逆転 x2)。
            // 1つの選択肢が両方の値を入れる: 高い→(5,1) / やや高い→(4,2) / やや低い→(2,4) / 低い→(1,5)。
            // リスク/損失は Twin-2K-500(CC BY 4.0)の項目と同じ金額・同じ選択の意味で、言い回しだけ変えている。
            trait("e", ja: "休みの日は、どうすごすのが好き?",
                  en: "How do you like to spend a free day?",
                  opts: [("友だちと大勢でわいわい", "Out with a big group of friends"),
                         ("気の合う数人でゆっくり", "Relaxing with a few close friends"),
                         ("家で静かに、ときどき人と", "Quiet at home, some company now and then"),
                         ("ひとりの時間がいちばん", "Time alone is best")]),
            trait("a", ja: "友だちが落ち込んで連絡してきたら?", en: "A friend reaches out feeling down. You...",
                  opts: [("すぐ会って、とことん聞く", "Meet up and listen for as long as it takes"),
                         ("時間を作って話を聞く", "Make time to listen"),
                         ("励ましのメッセージを送る", "Send an encouraging message"),
                         ("そっとしておく", "Give them space")]),
            trait("c", ja: "やることがあるとき、どうする?", en: "When you have something to do, you...",
                  opts: [("すぐ片づける", "Do it right away"),
                         ("段取りを決めてから", "Plan first, then do it"),
                         ("気分が乗ったら", "Wait until I feel like it"),
                         ("ギリギリまで後回し", "Put it off until the last minute")]),
            trait("n", ja: "予定が急に変わったら?", en: "Your plans suddenly change. You...",
                  opts: [("ずっと気になる", "Keep thinking about it"),
                         ("少しモヤモヤする", "Feel a bit uneasy"),
                         ("わりと切り替えられる", "Switch gears fairly easily"),
                         ("まったく気にしない", "Don't mind at all")]),
            trait("o", ja: "新しいことや、むずかしい話は?", en: "New things and big abstract ideas?",
                  opts: [("大好き、もっと知りたい", "Love them, I want to know more"),
                         ("面白そうなら試す", "I try them if they look fun"),
                         ("実用的な話のほうがいい", "I prefer practical things"),
                         ("慣れたやり方がいちばん", "Familiar ways are best")]),
            .init(kind: .choice(key: "risk", multi: false, optional: false, options: [
                      .init(id: "sure", title: L10n.t("確実に5,000円分の商品券", "A sure 5,000 yen voucher")),
                      .init(id: "mid", title: L10n.t("どっちでもいいかな", "Either is fine")),
                      .init(id: "gamble", title: L10n.t("くじで1万円分(はずれは0円)", "A lottery: 10,000 yen or nothing"))]),
                  title: L10n.t("商店街の福引!\nどっちにする?", "Neighborhood raffle!\nWhich would you take?"),
                  subtitle: L10n.t("あなたの選び方を知るために", "To learn how you decide"), mascot: "excited", source: "Twin-2K-500 risk aversion (Dean & Ortoleva), reworded"),
            .init(kind: .choice(key: "loss", multi: false, optional: false, options: [
                      .init(id: "no", title: L10n.t("のらない", "No")),
                      .init(id: "maybe", title: L10n.t("迷う", "Unsure")),
                      .init(id: "yes", title: L10n.t("のる", "Yes"))]),
                  title: L10n.t("友だちが「コイン勝負しよう」。\n勝てば+1万円、負ければ-5,000円。のる?", "A friend says \"coin flip?\"\nHeads +10,000 yen, tails -5,000 yen. In?"),
                  subtitle: L10n.t("あなたの選び方を知るために", "To learn how you decide"), mascot: "excited", source: "Twin-2K-500 loss aversion (Dean & Ortoleva), reworded"),
            .init(kind: .input(key: "goal",
                               placeholder: L10n.t("たとえば: 朝、ちゃんと起きたい", "e.g. wake up on time"),
                               optional: true),
                  title: L10n.t("いま、いちばん叶えたいことは?", "What is your main goal right now?"),
                  subtitle: L10n.t("空のままでもOK", "Optional"),
                  mascot: "happy", source: "I Am ch23"),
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
