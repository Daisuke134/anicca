import Foundation

/// オンボーディングの選択肢IDを、言語に依存しない意味値へ変換する。
/// サーバー(models/manager/product/twin_memory.py の SEMANTIC)と同じ語彙に合わせ、
/// ID("ow3" など)や日本語の表示文字列("5-7時間")をそのまま送らない。
enum OnboardingSemantics {
    /// 睡眠: 表示は言語ごとに変わるが、送るのは時間帯だけ("5-7" など)。
    static func sleepBand(_ id: String?) -> String? {
        switch id {
        case "5": return "under-5"
        case "57": return "5-7"
        case "79": return "7-9"
        case "9": return "over-9"
        default: return nil
        }
    }

    static func morning(_ id: String?) -> String? {
        switch id {
        case "e": return "very easy"
        case "m": return "sometimes easy"
        case "h": return "hard struggle"
        default: return nil
        }
    }

    static func overwhelm(_ id: String?) -> String? {
        switch id {
        case "ow1": return "almost never"
        case "ow2": return "sometimes"
        case "ow3": return "often"
        case "ow4": return "almost always"
        default: return nil
        }
    }

    static func support(_ id: String?) -> String? {
        switch id {
        case "sp1": return "a big circle"
        case "sp2": return "a few people"
        case "sp3": return "one or two people"
        case "sp4": return "hardly anyone"
        default: return nil
        }
    }

    static func routine(_ id: String?) -> String? {
        switch id {
        case "rt1": return "happy with current routine"
        case "rt2": return "routine is okay"
        case "rt3": return "wants to improve routine"
        default: return nil
        }
    }

    /// チャット・ツイン送信で共通に使う、意味値だけの辞書。
    /// 名前・年齢・性別・目標文はここに含めない。
    static func semanticAnswers(answers: [String: [String]]) -> [String: String] {
        var out: [String: String] = [:]
        if let band = sleepBand(answers["sleep"]?.first) { out["sleep_band"] = band }
        if let v = morning(answers["morning"]?.first) { out["morning"] = v }
        if let v = overwhelm(answers["overwhelm"]?.first) { out["overwhelm"] = v }
        if let v = support(answers["support"]?.first) { out["support"] = v }
        if let v = routine(answers["routine"]?.first) { out["routine"] = v }
        return out
    }
}
