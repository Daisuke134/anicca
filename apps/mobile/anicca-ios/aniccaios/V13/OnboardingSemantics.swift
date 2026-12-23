import Foundation

/// A one-line intervention for the hours when the first session happens:
/// a sleepless night (22:00–04:59) or a hard morning (05:00–10:59).
enum FirstSessionLine {
    enum Kind: String { case night, morning }

    static func kind(forHour hour: Int) -> Kind? {
        switch hour {
        case 22, 23, 0, 1, 2, 3, 4: return .night
        case 5, 6, 7, 8, 9, 10: return .morning
        default: return nil
        }
    }

    static func text(forHour hour: Int) -> String? {
        guard let kind = kind(forHour: hour) else { return nil }
        switch kind {
        case .night:
            return L10n.t6(
                ja: "眠れない夜は、何も直さなくていい。ひと呼吸だけ。",
                en: "Can't sleep? You don't have to fix anything tonight. One breath is enough.",
                es: "¿No puedes dormir? Esta noche no tienes que arreglar nada. Basta con una respiración.",
                fr: "Tu n'arrives pas à dormir ? Ce soir, tu n'as rien à réparer. Une respiration suffit.",
                de: "Kannst du nicht schlafen? Heute Nacht musst du nichts lösen. Ein Atemzug reicht.",
                ptBR: "Não consegue dormir? Esta noite você não precisa resolver nada. Uma respiração basta.")
        case .morning:
            return L10n.t6(
                ja: "つらい朝は、次の3分だけでいい。",
                en: "Hard morning? You only need the next three minutes.",
                es: "¿Mañana difícil? Solo necesitas los próximos tres minutos.",
                fr: "Matin difficile ? Tu n'as besoin que des trois prochaines minutes.",
                de: "Schwerer Morgen? Du brauchst nur die nächsten drei Minuten.",
                ptBR: "Manhã difícil? Você só precisa dos próximos três minutos.")
        }
    }
}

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
