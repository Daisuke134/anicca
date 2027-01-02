import Foundation

/// 長老のことば。台本は elder-script.json の一か所。画面にも通知にも声にも、同じ文を使う。
struct ElderLine: Codable, Equatable, Identifiable {
    let id: String
    let face: String
    let ref: String
    let ja, en, es, fr, de, ptBR: String
    var ko: String? = nil

    enum CodingKeys: String, CodingKey {
        case id, face, ref, ja, en, es, fr, de, ko
        case ptBR = "pt-BR"
    }

    var text: String { L10n.t6(ko: ko, ja: ja, en: en, es: es, fr: fr, de: de, ptBR: ptBR) }
}

enum ElderScript {
    static let lines: [String: ElderLine] = {
        guard let url = Bundle.main.url(forResource: "elder-script", withExtension: "json"),
              let data = try? Data(contentsOf: url) else { return [:] }
        return decode(data)
    }()

    static func decode(_ data: Data) -> [String: ElderLine] {
        let rows = (try? JSONDecoder().decode([ElderLine].self, from: data)) ?? []
        return Dictionary(rows.map { ($0.id, $0) }, uniquingKeysWith: { first, _ in first })
    }

    static func text(_ id: String?) -> String { id.flatMap { lines[$0]?.text } ?? "" }

    /// 法話の結びと、次に続く戒には、それぞれ表示中の文の出典を添える。
    static func talkNote(_ ids: [String], at index: Int, in lines: [String: ElderLine] = ElderScript.lines) -> String? {
        guard ids.indices.contains(index) else { return nil }
        if ids.last?.hasPrefix("precept.") == true, index >= ids.count - 2 {
            let ref = lines[ids[index]]?.ref
            return ref?.isEmpty == false ? ref : nil
        }
        // 戒は、話のあとの別の画面で渡す。話の最後の文には、その出典を出す。
        if index == ids.count - 1, ids[index].hasPrefix("sermon.") {
            let ref = lines[ids[index]]?.ref
            return ref?.isEmpty == false ? ref : nil
        }
        return ids.count > 2 && index < ids.count - 1 ? "\(index + 1) / \(ids.count)" : nil
    }

    static func ui(_ id: String) -> String { text("ui." + id) }
    /// 通知で出す文。声で話す文が長い時は、枠におさまる短い文を使う。
    static func notice(_ id: String) -> ElderLine? { lines["ui.push." + id] ?? lines[id] }
    /// 届いた通知の文から、台本の番号へもどる。
    /// 知らせの問いに「気づいた」と押した時の、返事の番号。
    static func reply(to key: String?) -> String? {
        guard let key else { return nil }
        if key.hasPrefix("recall.") { return "ui.reply.night" }
        let id = "ui.reply." + (key.split(separator: ".").last.map(String.init) ?? "")
        return lines[id] == nil ? nil : id
    }

    /// 「毎日のひとこと」の録音がない言語で、鐘が届ける言葉。どの時刻にも合い、七言語とも録音がある。
    static let calls = ["home.sit", "ui.longend.lute", "ui.longend.drop", "ui.longend.gift", "ui.longend.bowl", "ui.longend.raft"]
    static func isCall(_ id: String) -> Bool { !id.hasPrefix("ui.") || calls.contains(id) }

    static func pushed(_ text: String) -> String? {
        lines.values.first { $0.id.hasPrefix("ui.push.") && $0.text == text }.map { String($0.id.dropFirst(8)) }
            ?? lines.values.first { isCall($0.id) && $0.text == text }?.id
    }

    /// 通知を押して開いた言葉を、どの声で言うか。通知の短い文に声があれば、その文のまま。まだ無ければ、元の長い文を見せて、その声で言う。
    /// 声と字が、ちがう文になることはない。どちらの声もない文は、字だけになる。
    static func opening(_ key: String?, word: String, in lines: [String: ElderLine] = ElderScript.lines, recorded: (String) -> Bool) -> (id: String, text: String) {
        guard let key else { return ("word", word) }
        let short = "ui.push." + key
        if !recorded(short), let line = lines[key], recorded(key) { return (key, line.text) }
        return (lines[short] != nil || lines[key] == nil ? short : key, word)
    }

    // 休んだ理由は決めつけない。以前に自分を責めると答えた人の時だけ、その悩みに触れる。
    static func returnLines(worry: String?, streak: Int) -> [String] {
        var ids = ["return.1"]
        if worry == "blame" { ids.append("worry.blame.1") }
        if streak == 0 { ids.append("return.3") }
        return ids
    }

    /// `sermon.glass` なら `sermon.glass.1`、`.2` … を順に返す。
    static func ids(_ prefix: String, in lines: [String: ElderLine] = ElderScript.lines) -> [String] {
        var found: [String] = []
        while lines["\(prefix).\(found.count + 1)"] != nil { found.append("\(prefix).\(found.count + 1)") }
        return found
    }
}

/// 夜10時のひとこと。文は last-call.json の6つ。
struct LastCallLine: Codable, Equatable, Identifiable {
    let id: String
    let ja, en, es, fr, de, ptBR: String
    let ko: String?

    enum CodingKeys: String, CodingKey {
        case id, ja, en, es, fr, de, ko
        case ptBR = "pt-BR"
    }

    var text: String { L10n.t6(ko: ko, ja: ja, en: en, es: es, fr: fr, de: de, ptBR: ptBR) }
}

enum ElderLastCall {
    static let lines: [LastCallLine] = {
        guard let url = Bundle.main.url(forResource: "last-call", withExtension: "json"),
              let data = try? Data(contentsOf: url) else { return [] }
        return decode(data)
    }()

    static func decode(_ data: Data) -> [LastCallLine] {
        (try? JSONDecoder().decode([LastCallLine].self, from: data)) ?? []
    }

    static func line(_ id: String) -> LastCallLine? { lines.first { $0.id == id } }
    static func has(_ text: String) -> Bool { lines.contains { [$0.ja, $0.en, $0.es, $0.fr, $0.de, $0.ptBR, $0.ko].contains(text) } }
}

/// 本人の反応から覚えたこと。この端末に、本人ごとに置く。押した答えは V13Analytics.answered でも送る。
struct ElderMemory: Codable, Equatable {
    var worry: String?
    var level: String?
    var place: String?
    /// 直近の夜に「難しかった」と答えた戒。
    var hardPrecept: String?
    /// 通知のボタンを押した時刻（0時からの分）。新しいものが後ろ。
    var noticed: [Int] = []
    /// 鐘の時刻ごとの、直近の結果（押した・押さなかった）。
    var bells: [Int: [Bool]] = [:]
    /// 返事をした鐘の時刻と、どこまで数えたか。
    var answered: [Date] = []
    var bellsCounted: Date?
    /// 自分で鐘を鳴らし、一分の案内を見た現地日。通知への返事は含めない。
    var manualBellDay: String?
    var sermonsHeard = 0
    var sermonDay: String?
    /// いまの一巡で聞いた説法。十四を聞き終えたら、新しい一巡になる。
    var round: [String]?
    /// 日付ごとの、行った善いことの種類。
    var deeds: [String: [String]] = [:]
    var deedTurn = 0
    /// 善行の提案を受け取った日。実践の記録とは分ける。
    var deedAcknowledgedDay: String?
    var acknowledgedDeedID: String?
    /// 1分に満たない秒は、記録した日だけ合算する。
    var spareSeconds = 0
    var spareDay: String?
    var historySpareSeconds: Int?
    var sitDays = 0
    var lastSitDay: String?
    var firstDay: String?
    var lastDay: String?
    var hardDay: String? {
        didSet {
            // 再予約が走る前にアプリを閉じても、これからの鐘だけを比較から外す。
            guard let day = hardDay, day != oldValue else { return }
            excludeUnplanned(after: Date(), keeping: [], only: day)
        }
    }
    /// 本人が「いま、つらい」を開いた日と時刻。この端末の中だけに置き、どこへも送らない。つらくなりやすい時刻に、長老から声をかけるために使う。
    var hardTimes: [Moment]?
    /// 寝る前の説法を、最後に聞き終えた時。
    var bedtimeAt: Date?
    /// 長老から渡した長い説法。聞いた順。
    var longTold: [String]?
    var longDay: String?
    var offeredTen = false
    /// 二十の一座を、つかったか。一度きり。
    var tasteUsed: Bool?
    /// 二十の一座を「いつもの長さで」にした日。同じ日にはもう一度聞かない。
    var tasteDay: String?
    var greetedHundred = false
    /// 瞑想の道を、どの段まで見せたか。
    var pathShown: Int?
    var learnedShown: Bool?
    var monthShown: Bool?
    var relief: ElderRelief?
    /// 七日のお祝いを見せたか。一度だけ。
    var sevenSeen: Bool?
    /// 「いつ声をかけるかは、わたしが決めるよ」を見せた日。一度だけ。
    var timesDay: String?
    /// 直近に修行した日の、最初の修行。「気づいた」を押しただけの日は入れない。
    var practised: Practised?
    /// 休みにした鐘の、いつもの時刻。先に休んだものが前。
    var resting: [Int]?
    /// 休みの鐘がある間に、アプリを使った日。
    var cameDays: [String]?
    /// 予約した鐘。二時間たったら結果を一度だけ送って消す。
    var rung: [Rung]?
    /// 鐘のくじを聞いたうえで「まかせる」を押したか。押していない人の鐘は、くじで休ませない。
    var lots: Bool? {
        didSet {
            guard lots != true || oldValue != true else { return }
            guard !(oldValue == nil && lots == true) else { return }
            // 同意をはずした時と、入れ直した時に、前の記録が戻らないようにする。
            lastCalls = nil
            // 同じ文を残すが、再同意後は確定済みの文として新しいIDで扱う。
            lastDraws = lastDraws?.mapValues { draw in
                LastDraw(id: UUID().uuidString, line: draw.line, chance: 1, previousShown: draw.previousShown)
            }
            // 同じ日のくじを引き直さない。古い draws だけが戻っても前回の比較は復活させない。
            lotRevision = UUID()
            for day in (draws ?? [:]).keys { draws?[day]?.assignments = nil }
        }
    }
    private(set) var lotRevision: UUID?
    /// 日ごとに引いたくじ。直近七日分。
    var draws: [String: Draw]?
    /// AIの長老が考えた一日。作った日と、その次の日に使う。
    var plan: ElderPlan?
    /// 今日の分をたずねた日。返事が使えなくても、その日はもうたずねない。
    var planAsked: String?
    /// 聞いた話の札。同じ話を二度しないため。
    var told: [String]?
    /// 最後に聞いた説法。「もう一度」で使う。AIの長老の話なら `lastPlan` に入る。
    var lastSermon: String?
    var lastPlan: ElderPlan?
    /// 直近の修行。時刻と種類と長さだけ。
    var recent: [ElderPlan.Did]?
    /// 「あなたに合っていく鐘」の、次の鐘までの秒。前の回の続きから始める。
    var bellWait: Double?
    /// 気づきのワークのあと、何を聞く組か。一度だけくじで決めて、変えない。
    var driftGroup: String?
    /// 日常で気づいた時。自分でか、鐘でか。端末の中だけに置く。
    var moments: [Moment]?
    /// 夜10時のひとことを、最後に見せた日。文の id → 日付。いちばん古い文から出す。
    var lastShown: [String: String]?
    /// 夜10時のひとことを、はじめに見せる順。人ごとに一度だけくじで決める。
    var lastOrder: [String]?
    /// 日ごとに引いた夜10時のひとことのくじ。直近七日分。
    var lastDraws: [String: LastDraw]?
    /// 予約した夜10時のひとこと。二時間たったら、練習したかを一度だけ送って消す。
    var lastCalls: [Rung]?

    struct Moment: Codable, Equatable {
        let day: String
        let minute: Int
        let own: Bool
        // 旧版は自動で開いた支援画面にも own が付いた。入口が分かる記録だけで時刻を決める。
        var fromHardMenu: Bool?
    }

    mutating func moment(on day: String, minute: Int, own: Bool) {
        moments = Array(((moments ?? []) + [Moment(day: day, minute: minute, own: own)]).suffix(700))
    }

    mutating func saidHard(on day: String, minute: Int) {
        hardTimes = Array(((hardTimes ?? []) + [Moment(day: day, minute: minute, own: true, fromHardMenu: true)]).suffix(20))
    }

    /// 今夜の寝る前の話は、もう聞いたか。朝4時までは、前の夜の続き。
    func slept(now: Date, calendar: Calendar) -> Bool {
        bedtimeAt.map { calendar.isDate($0.addingTimeInterval(-4 * 3600), inSameDayAs: now.addingTimeInterval(-4 * 3600)) } ?? false
    }

    /// 夜10時のひとことのくじ。一日に一度だけ引き、予約を作り直しても同じ文にする。
    struct LastDraw: Codable, Equatable {
        let id: String
        /// 文の id（call.teeth など）。
        let line: String
        /// その文が選ばれる割合。はじめのくじで、まだ見せていない文が減るごとに上がる。
        let chance: Double
        /// この日の選定より前に、その文を見せた日。つらい日へ切り替えた時に戻すため。
        var previousShown: String? = nil
        /// 同意のもとで `elder_last_call_drawn` を送ったか。
        var lotRecorded: Bool? = nil
    }

    /// 一日に一度だけ引く。予約を何度作り直しても、その日の結果は変わらない。
    struct Draw: Codable, Equatable {
        let id: String
        /// 0から9。0〜7なら、朝・昼・夕方・夜のどれか一つを休ませる。
        let roll: Int
        /// 一つの鐘が鳴る確率。
        static let chance = 0.8
        // 旧版のくじには初回の割付がない。再予約から補わない。
        var assignments: [String: Assignment]?
        var revision: UUID?

        /// つらいと言った日と、休むと五時間より長くあく鐘（kept）は、必ず鳴らす。
        func lot(_ slot: Int, hard: Bool, kept: Bool = false) -> Lot {
            Lot(id: "\(id).\(slot)", sent: hard || kept || roll / 2 != slot, chance: hard || kept ? 1 : Self.chance)
        }
    }

    struct Lot: Codable, Equatable {
        let id: String
        /// 送る側への割付。予約の成功・端末への配信・本人の受領を表さない。
        let sent: Bool
        let chance: Double
    }

    mutating func draw(on day: String, id: String = UUID().uuidString, roll: Int = .random(in: 0..<10)) -> (draw: Draw, new: Bool)? {
        guard lots == true else { return nil }
        if let known = draws?[day] { return (known, false) }
        let drawn = Draw(id: id, roll: roll, assignments: [:], revision: lotRevision)
        var all = draws ?? [:]
        all[day] = drawn
        for old in all.keys.sorted().dropLast(7) { all[old] = nil }
        draws = all
        return (drawn, true)
    }

    /// 夜10時のひとことのくじを引く。はじめの順は人ごとのくじで決め、最後に見せてからいちばん長くたった文を出す。
    mutating func lastCallDraw(on day: String, hard: Bool, ids: [String] = ElderPath.callLines,
                               shuffle: ([String]) -> [String] = { $0.shuffled() }) -> (draw: LastDraw, new: Bool) {
        if let known = lastDraws?[day] {
            if !hard || known.line == "call.heavy" { return (known, false) }
            // つらいと言った日は、先に引いた文があっても重い文だけにする。見せていない旧文の既出印は戻す。
            var seen = lastShown ?? [:]
            if seen[known.line] == day { seen[known.line] = known.previousShown }
            let heavy = LastDraw(id: UUID().uuidString, line: "call.heavy", chance: 1, previousShown: seen["call.heavy"])
            var all = lastDraws ?? [:]
            all[day] = heavy
            lastDraws = all
            seen["call.heavy"] = day
            lastShown = seen
            return (heavy, true)
        }
        if lastOrder == nil { lastOrder = shuffle(ids) }
        let order = lastOrder ?? ids
        let shown = lastShown ?? [:]
        let line = ElderPath.lastCallLine(hard: hard, order: order, shown: shown, ids: ids)
        let unseen = ids.filter { shown[$0] == nil }.count
        let drawn = LastDraw(id: UUID().uuidString, line: line, chance: hard || unseen == 0 ? 1 : 1 / Double(unseen),
                             previousShown: shown[line])
        var all = lastDraws ?? [:]
        all[day] = drawn
        for old in all.keys.sorted().dropLast(7) { all[old] = nil }
        lastDraws = all
        var seen = shown
        seen[line] = day
        lastShown = seen
        return (drawn, true)
    }

    /// 初回の割付と、比較から外すかを端末内にだけ残す。理由は記録しない。
    struct Assignment: Codable, Equatable {
        let original: Rung
        var excluded: Bool
        var taken = false
        /// 再予約で古い鐘を外してから新しい鐘を保存するまでの未完数。
        var replacing: Int?

        func matches(_ bell: Rung) -> Bool {
            var plan = bell
            plan.practised = original.practised
            return plan == original
        }
    }

    /// 今回の予約は従来どおり lot.sent で決め、変更後に元へ戻しても比較には戻さない。
    mutating func register(_ bell: Rung, on day: String, firstPlan: Bool, duplicate: Bool = false) -> Bool {
        guard lots == true, let lot = bell.lot, let draw = draws?[day],
              draw.revision == lotRevision, let slots = draw.assignments else { return false }
        if let prior = slots[lot.id] {
            if firstPlan || duplicate || !prior.matches(bell) { draws?[day]?.assignments?[lot.id]?.excluded = true }
            return false
        }
        guard firstPlan, !duplicate else { return false }
        let eligible = lot.chance == Draw.chance && hardDay != day
        draws?[day]?.assignments?[lot.id] = Assignment(original: bell, excluded: !eligible)
        return eligible
    }

    mutating func excludeUnplanned(after now: Date, keeping ids: Set<String>, only date: String? = nil) {
        for (day, draw) in draws ?? [:] where date == nil || day == date {
            for (id, slot) in draw.assignments ?? [:] where slot.original.at > now && !ids.contains(id) {
                draws?[day]?.assignments?[id]?.excluded = true
            }
        }
    }

    /// 移動後の現地日付で引き直さず、保存時の割付を探す。複数の日に同じIDがあれば使わない。
    func comparable(_ bell: Rung) -> Bool {
        guard lots == true, bell.unfinished == nil, let lot = bell.lot,
              lot.chance == Draw.chance, let draws else { return false }
        let matches = draws.values.filter { $0.assignments?[lot.id] != nil }
        guard matches.count == 1, let draw = matches.first, draw.revision == lotRevision,
              let slot = draw.assignments?[lot.id] else { return false }
        return !slot.excluded && slot.replacing == nil && slot.matches(bell)
    }

    struct Practised: Codable, Equatable {
        var day: String
        var minute: Int
        /// 座ったか。ほかの修行なら false。
        var sat: Bool
    }

    struct Rung: Codable, Equatable {
        let at: Date
        let kind, text: String
        let minute: Int
        let why: String
        var practised = false
        var lot: Lot?
        /// この鐘の後、始めたが結果がまだ分からない一座の数。端末だけ。開始時刻は保存しない。
        var unfinished: Int?

        func includes(_ date: Date) -> Bool { (0..<7200).contains(date.timeIntervalSince(at)) }
    }

    /// 三秒の準備中に、開始予定より早い鐘の予約が作り直されることもある。
    mutating func appendRung(_ bells: [Rung], activeStarts: [Date]) {
        for var bell in bells {
            var unfinished = activeStarts.filter(bell.includes).count
            if let id = bell.lot?.id {
                for (day, draw) in draws ?? [:] {
                    guard let slot = draw.assignments?[id], let previous = slot.replacing,
                          slot.matches(bell) else { continue }
                    unfinished = max(unfinished, previous)
                    draws?[day]?.assignments?[id]?.replacing = nil
                }
            }
            if unfinished > 0 { bell.unfinished = unfinished }
            if rung == nil { rung = [] }
            rung?.append(bell)
        }
    }

    /// 通知の再予約を端末に頼んでいる間にも、準備中の開始・停止が起こり得る。
    private mutating func adjustReplacement(at start: Date, by delta: Int) {
        for (day, draw) in draws ?? [:] {
            for (id, slot) in draw.assignments ?? [:] {
                guard let n = slot.replacing, slot.original.includes(start) else { continue }
                draws?[day]?.assignments?[id]?.replacing = n + delta > 0 ? n + delta : nil
            }
        }
    }

    mutating func beginSitting(at start: Date) {
        adjustReplacement(at: start, by: 1)
        func update(_ bell: Rung) -> Rung {
            guard !bell.practised, bell.includes(start) else { return bell }
            var bell = bell
            bell.unfinished = (bell.unfinished ?? 0) + 1
            return bell
        }
        rung = rung?.map(update)
        lastCalls = lastCalls?.map(update)
    }

    /// 三十秒に満たない停止が確かめられた分だけを取り消す。強制終了した前の一座は未確認のまま。
    mutating func cancelSitting(at start: Date) {
        adjustReplacement(at: start, by: -1)
        func update(_ bell: Rung) -> Rung {
            guard let n = bell.unfinished, bell.includes(start) else { return bell }
            var bell = bell
            bell.unfinished = n > 1 ? n - 1 : nil
            return bell
        }
        rung = rung?.map(update)
        lastCalls = lastCalls?.map(update)
    }

    mutating func practise(at date: Date, day: String, minute: Int, sat: Bool, kind: String? = nil, minutes: Int = 0) {
        if practised?.day != day { practised = Practised(day: day, minute: minute, sat: sat) }
        if let kind { recent = Array(((recent ?? []) + [.init(minute: minute, kind: kind, minutes: minutes)]).suffix(14)) }
        func update(_ bell: Rung) -> Rung {
            var bell = bell
            if bell.includes(date) {
                bell.practised = true
                bell.unfinished = nil
            }
            return bell
        }
        rung = rung?.map(update)
        lastCalls = lastCalls?.map(update)
    }

    /// 二時間たった鐘を取り出す。まだ鳴っていない鐘は、予約を作り直すのでここで捨てる。
    /// 期限内に始めた一座が終わるまでは、実践の有無を確定しない。判定の二時間は延ばさない。
    mutating func takeRung(now: Date, activeStarts: [Date] = []) -> [Rung] {
        func ready(_ bell: Rung) -> Bool {
            now.timeIntervalSince(bell.at) >= 7200 &&
                !activeStarts.contains(where: bell.includes)
        }
        let pending = rung ?? []
        let past = pending.filter { $0.at <= now }
        rung = past.filter { !ready($0) }
        for bell in pending where bell.at > now {
            guard let n = bell.unfinished, let id = bell.lot?.id else { continue }
            for (day, draw) in draws ?? [:] where draw.assignments?[id] != nil {
                draws?[day]?.assignments?[id]?.replacing = n
            }
        }
        let byID = Dictionary(grouping: pending.compactMap { $0.lot?.id }, by: { $0 })
        var taken = Set<String>()
        for (day, draw) in draws ?? [:] {
            for (id, slot) in draw.assignments ?? [:] {
                if slot.taken { taken.insert(id) }
                if (byID[id]?.count ?? 0) > 1 { draws?[day]?.assignments?[id]?.excluded = true }
                if byID[id] != nil && ready(slot.original) {
                    draws?[day]?.assignments?[id]?.taken = true
                }
            }
        }
        return past.filter { bell in
            // 再起動で進行中の座が途切れた場合、無実践とみなさず結果を欠測にする。
            guard ready(bell), bell.unfinished == nil else { return false }
            guard let id = bell.lot?.id else { return true }
            return byID[id]?.count == 1 && !taken.contains(id)
        }
    }

    /// 二時間たった夜10時のひとことを取り出す。結果は一度だけ送って消す。
    /// 期限内に始めた一座が終わるまでは、実践の有無を確定しない。判定の二時間は延ばさない。
    mutating func takeLastCalls(now: Date, activeStarts: [Date] = []) -> [Rung] {
        guard lots == true else {
            lastCalls = nil
            return []
        }
        func ready(_ call: Rung) -> Bool {
            now.timeIntervalSince(call.at) >= 7200 &&
                !activeStarts.contains(where: call.includes)
        }
        let past = (lastCalls ?? []).filter { $0.at <= now }
        lastCalls = past.filter { !ready($0) }
        return past.filter { ready($0) && $0.unfinished == nil }
    }

    /// ずらした先でも五回続けて返事のない鐘を、休みにする。修行の時刻を知らない人には、鐘を一つは残す。
    mutating func settle(usual: [Int]) {
        for (minute, moved) in zip(usual, ElderPath.shifted(usual, outcomes: bells)) where moved != minute {
            let silent = bells[moved] ?? [], rested = resting ?? []
            guard silent.count >= 5, !silent.contains(true), !rested.contains(minute),
                  practised != nil || rested.count < usual.count - 1 else { continue }
            resting = rested + [minute]
            cameDays = nil
        }
    }

    /// 七日のうちに三日使ったら、休みの鐘を一つ、いつもの時刻に戻す。
    mutating func came(on day: String) {
        guard var rested = resting, !rested.isEmpty else { return }
        let week = ElderPath.week(ending: day)
        cameDays = (cameDays ?? []).filter { week.contains($0) && $0 != day } + [day]
        guard cameDays?.count == 3 else { return }
        let back = rested.removeFirst()
        for minute in [back, back + 45, back - 45] { bells[minute] = nil }
        resting = rested
        cameDays = nil
    }

    /// 一分に足りなくても、座ったことは見せる。
    func satBriefly(on day: String) -> Bool { spareDay == day && spareSeconds > 0 }

    mutating func addSit(seconds: Int, on day: String, finished: Bool = true) -> (journal: Int, history: Int) {
        guard seconds > 0 else { return (0, 0) }
        let sameDay = spareDay == day
        let total = (sameDay ? spareSeconds : 0) + seconds
        // 長老に記録しない短い中断は、実践の前でも後でも日誌だけに含める。
        let eligible = (sameDay ? historySpareSeconds ?? 0 : 0) + (seconds >= 30 ? seconds : 0)
        spareDay = day
        spareSeconds = total % 60
        historySpareSeconds = eligible % 60
        // 途中でやめた日は、長さをのばさない。
        if finished, seconds >= 30, lastSitDay != day { sitDays += 1; lastSitDay = day }
        return (total / 60, eligible / 60)
    }

    mutating func ring(_ minute: Int, answered: Bool) {
        bells[minute] = Array(((bells[minute] ?? []) + [answered]).suffix(5))
        if answered { noticed = Array((noticed + [minute]).suffix(20)) }
    }

    mutating func answer(_ bell: Date, minute: Int) {
        guard !answered.contains(where: { abs($0.timeIntervalSince(bell)) < 120 }) else { return }
        answered = Array((answered + [bell]).suffix(20))
        ring(minute, answered: true)
    }

    /// 鳴ってから一時間たっても返事のない鐘を、一度だけ数える。
    mutating func countSilent(_ rung: [Date], now: Date, minute: (Date) -> Int) {
        let until = now.addingTimeInterval(-3600)
        for bell in rung where bell <= until && bell > (bellsCounted ?? .distantPast) {
            if !answered.contains(where: { abs($0.timeIntervalSince(bell)) < 120 }) { ring(minute(bell), answered: false) }
        }
        bellsCounted = max(bellsCounted ?? .distantPast, until)
    }
}

/// 音に合わせて押すワーク。音の間を、五秒固定（物差し）と、二秒から十秒のばらばらに分ける。
struct ElderBeats: Equatable {
    enum Mark: Equatable { case now, late, missed }
    enum Spacing: String, Equatable { case fixed, jitter }
    static let gap = 5.0
    static let jitterMin = 2.0
    static let jitterMax = 10.0
    private static let lead = 0.45
    let spacing: Spacing
    let seed: UInt64
    /// ばらばらの時の、拍が始まる秒。長く続けても、毎回はじめから足し直さない。
    private let starts: [Double]
    private(set) var taps: [Int: Double] = [:]
    private var skipped: Set<Int> = []

    private var requested: [Int: Double] = [:]
    private var pending: [Int: [Double]] = [:]

    init(spacing: Spacing = .fixed, seed: UInt64 = 0) {
        self.spacing = spacing
        self.seed = seed
        var starts: [Double] = []
        if spacing == .jitter {
            var at = 0.0
            for beat in 0...8192 {
                starts.append(at)
                at += Self.interval(beat, seed: seed)
            }
        }
        self.starts = starts
    }

    /// ばらばらの時の、拍の間。二秒から十秒を種から決める。
    private static func interval(_ beat: Int, seed: UInt64) -> Double {
        var x = seed &+ UInt64(beat &+ 1) &* 0x9E3779B97F4A7C15
        x ^= x >> 30
        x &*= 0xBF58476D1CE4E5B9
        x ^= x >> 27
        x &*= 0x94D049BB133111EB
        x ^= x >> 31
        let unit = Double(x >> 11) / Double(1 << 53)
        return jitterMin + (jitterMax - jitterMin) * unit
    }

    /// 拍が始まる秒。はじめの拍は零秒。
    func onset(_ beat: Int) -> Double {
        guard beat > 0 else { return 0 }
        return spacing == .fixed ? Double(beat) * Self.gap : starts[min(beat, starts.count - 1)]
    }

    /// その秒を含む拍。
    private func beatIndex(at second: Double) -> Int? {
        guard second >= 0 else { return nil }
        var low = 0, high = 1
        while onset(high) <= second {
            low = high
            high *= 2
            if high > 8192 { return nil }
        }
        while low + 1 < high {
            let mid = (low + high) / 2
            if onset(mid) <= second { low = mid } else { high = mid }
        }
        return low
    }

    /// この長さの中で始まる拍の数。
    func count(total: Double) -> Int {
        var n = 0
        while n < 4096, onset(n) < total { n += 1 }
        return n
    }

    /// 間隔を保つ。先押し幅以上に遅れた音を追いかけて鳴らすと、次の音の反応と混ざる。
    mutating func shouldPlay(_ beat: Int, at second: Double) -> Bool {
        guard requested[beat] == nil, !skipped.contains(beat) else { return false }
        let early = pending.removeValue(forKey: beat) ?? []
        guard second < onset(beat) + Self.lead else {
            skipped.insert(beat)
            taps[beat] = nil
            return false
        }
        requested[beat] = second
        taps[beat] = early.first { $0 >= second - Self.lead }.map { $0 - second }
        return true
    }

    /// おくれを知らせる鐘も、拍を実際に頼んだ時点の速さと出力の遅れに合わせる。
    func gongTime(_ beat: Int, latency: Double) -> Double? {
        requested[beat].map { $0 + limit + latency }
    }

    /// 実際に出した音から、次の音の先押しが始まるまで。
    fileprivate func contains(_ beat: Int, at second: Double) -> Bool {
        guard let start = requested[beat] else { return false }
        return start <= second && second < onset(beat + 1) - Self.lead
    }

    /// 速さは音を頼んだ時刻から測る。先押しは実際に音を頼んでから範囲内の最初の一回を確定する。
    @discardableResult
    mutating func tap(at second: Double) -> Int? {
        guard second >= -Self.lead else { return nil }
        guard let beat = beatIndex(at: second + Self.lead) else { return nil }
        guard !skipped.contains(beat) else { return nil }
        if requested[beat] == nil { pending[beat, default: []].append(second) }
        guard taps[beat] == nil else { return nil }
        let start = requested[beat] ?? onset(beat)
        guard second >= start - Self.lead else { return nil }
        taps[beat] = second - start
        return beat
    }

    /// finish の速度列と同じく、出さなかった拍は飛ばす。未判定の最後の音は速度列の直後になる。
    fileprivate func issuedIndex(of beat: Int) -> Int {
        beat - skipped.filter { $0 < beat }.count
    }

    /// 鳴らなかった音への先押しは、速さの集計にも含めない。
    /// まだ押せる最後の音だけを未判定にする。時刻は tap と同じく音の遅れを引いた値。
    mutating func finish(played: Int, at second: Double) -> Int {
        var issued = (0..<played).filter { !skipped.contains($0) }
        if let last = issued.last, taps[last] == nil, second < onset(last + 1) - Self.lead {
            issued.removeLast()
        }
        var answers: [Int: Double] = [:]
        for (index, beat) in issued.enumerated() { answers[index] = taps[beat] }
        taps = answers
        skipped.removeAll()
        requested.removeAll()
        pending.removeAll()
        return issued.count
    }

    /// その人の、いつもの速さ（まん中の値）。
    var usual: Double {
        let sorted = taps.values.sorted()
        guard !sorted.isEmpty else { return 0 }
        return (sorted[(sorted.count - 1) / 2] + sorted[sorted.count / 2]) / 2
    }

    /// 速さのゆれ（標準偏差、秒）。心がそれると大きくなりやすい。
    var sway: Double {
        guard !taps.isEmpty else { return 0 }
        let mean = taps.values.reduce(0, +) / Double(taps.count)
        return (taps.values.reduce(0) { $0 + ($1 - mean) * ($1 - mean) } / Double(taps.count)).squareRoot()
    }

    /// 音ごとの速さ（ミリ秒）。押せなかった音は nil、音より先に押した時は0より小さい。
    func speeds(_ count: Int) -> [Int?] { (0..<count).map { taps[$0].map { Int(($0 * 1000).rounded()) } } }

    /// いつもより0.3秒おくれたら「おくれた」。ただし0.7秒までは、おくれにしない。1.3秒をすぎたら、いつも遅い人でもおくれ。
    var limit: Double { max(0.7, min(usual, 1) + 0.3) }

    func marks(_ count: Int) -> [Mark] {
        let limit = self.limit
        return (0..<count).map { beat in taps[beat].map { $0 > limit ? .late : .now } ?? .missed }
    }

    /// おくれた音か、押せなかった音があれば、心が出かけていたかもしれないと言う。
    func endLine(_ count: Int) -> String? {
        let results = marks(count)
        guard !results.isEmpty, !taps.isEmpty else { return nil }
        return results.allSatisfy { $0 == .now } ? "work.here" : "work.late"
    }
}

/// おくれた時の鐘。その場か、2〜6拍あとに鳴らす。終了や拍の見送りで鳴らないこともある。
struct ElderGongs: Equatable {
    let later: Bool
    private(set) var rung: [Int] = []
    private var checkedBeat: Int?
    private var row = 0
    private var due: Set<Int> = []

    init(later: Bool) { self.later = later }

    /// 両群とも待ち時間を終えてから一度だけ判定し、直後に呼び出す鐘だけを記録する。
    mutating func rings(_ beat: Int, of count: Int, beats: ElderBeats, at second: Double, roll: Double) -> Bool {
        guard beat > (checkedBeat ?? -1), beat < count, beats.contains(beat, at: second) else { return false }
        // 拍が飛んでも、直前に鳴らした音を遅れて押していれば再開する。
        if let previous = checkedBeat, beats.taps[previous] != nil { row = 0 }
        checkedBeat = beat
        let calls = beats.taps[beat] == nil && row < 3
        if calls { row += 1 }
        if calls, later {
            let target = beat + 2 + Int(roll * 5)
            if target < count, let free = (target..<count).first(where: { !due.contains($0) }) {
                due.insert(free)
            }
        }
        let rings = later ? due.remove(beat) != nil : calls
        if rings { rung.append(beats.issuedIndex(of: beat)) }
        return rings
    }
}

/// 気づいたら押すワーク。自分で気づいた数と、合図で気づいた数を分けて数える。
struct ElderNotices: Equatable {
    static let responseWindow = 7.0
    private(set) var own = 0
    private(set) var called = 0
    /// 気づかれずに過ぎた合図。
    private(set) var passed = 0
    /// 一回ごとの記録。始まりからの秒。合図でもどった時は、合図から押すまでのミリ秒を足す（33+2100）。
    /// 気づかれずに過ぎた合図は 80-。
    private(set) var log: [String] = []
    private(set) var returns: [Return] = []
    /// 合図から押すまでの秒。
    private(set) var replies: [Double] = []
    private(set) var reactionMS: [Int?] = []
    private var nextBell = 0
    private var last = 0.0
    private var call: Double?

    /// `after` は、始まりか、前にもどった時からの秒。
    struct Return: Equatable { let own: Bool; let after: Double }

    mutating func call(at second: Double) {
        finish(at: second)
        call = second
    }

    private mutating func pass() {
        guard let call else { return }
        passed += 1
        reactionMS.append(nil)
        log.append("\(Int(call))-")
        self.call = nil
    }

    /// 次の合図が来ないまま終わっても、七秒待てた合図だけを一度数える。
    mutating func finish(at second: Double) {
        if let call, second - call >= Self.responseWindow { pass() }
        call = nil
    }

    /// 押した。自分で気づいたのなら true。合図から七秒のうちなら、合図で気づいた分。
    @discardableResult
    mutating func tap(at second: Double) -> Bool {
        let mine = call.map { second - $0 >= Self.responseWindow } ?? true
        if mine {
            pass()
            own += 1
            log.append("\(Int(second))")
        } else if let call {
            called += 1
            let delay = second - call
            replies.append(delay)
            let ms = Int(delay * 1000)
            reactionMS.append(ms)
            log.append("\(Int(second))+\(ms)")
        }
        returns.append(Return(own: mine, after: second - last))
        call = nil
        last = second
        return mine
    }

    // タップのない区間も、実際に経過した鐘だけを一度ずつ判定する。
    private mutating func advance(to second: Double, bells: [Double]) {
        while nextBell < bells.count, bells[nextBell] <= second {
            call(at: bells[nextBell])
            nextBell += 1
        }
    }

    mutating func finish(at second: Double, bells: [Double]) {
        advance(to: second, bells: bells)
        finish(at: second)
    }

    @discardableResult
    mutating func tap(at second: Double, bells: [Double]) -> Bool {
        advance(to: second, bells: bells)
        return tap(at: second)
    }

    /// 次の合図までの秒。15〜35秒のどこか。夜は、間を長く。
    static func wait(roll: Double, night: Bool = false) -> Double { (15 + 20 * roll) * (night ? 2 : 1) }

    /// それていた時のことを、どう聞くか。感じを聞く組と、考えを聞く組をくらべる。
    static let groups = ["feel", "think"]
    static func choices(_ group: String) -> [String] {
        switch group {
        case "feel": return ["foggy", "restless", "heavy", "unsure"]
        case "think": return ["ahead", "past", "someone", "unsure"]
        default: return []
        }
    }

    /// 人に合わせる時の、初めの秒。
    static let firstWait = 20.0

    /// 自分で気づけたら、次の鐘を10%遠く。鐘でもどったら20%近く（MediTrain、Ziegler 2019 と同じ割合）。
    static func fitted(_ wait: Double, own: Bool) -> Double { min(600, max(10, wait * (own ? 1.1 : 0.8))) }

    /// 無回答・中断や連打では変えない。七秒の境界は tap と同じ判定を使う。
    func adjusted(_ wait: Double, since index: Int) -> Double {
        guard returns.indices.contains(index) else { return wait }
        let first = returns[index]
        guard first.after >= 5 else { return wait }
        return Self.fitted(wait, own: first.own)
    }

    /// 合図から七秒たっても押されなければ、鐘でもどった時と同じだけ、次を近くする。
    func adjusted(_ wait: Double, since index: Int, unanswered: Bool) -> Double {
        unanswered && returns.count == index ? Self.fitted(wait, own: false) : adjusted(wait, since: index)
    }
}

/// AIの長老が、その人のために考えた一日。鐘の時刻と文、説法を一つ、座る長さ。
struct ElderPlan: Codable, Equatable {
    struct Bell: Codable, Equatable { let minute: Int; let text: String }
    struct Sit: Codable, Equatable { let kind: String; let minutes: Int }
    struct Did: Codable, Equatable { let minute: Int; let kind: String; let minutes: Int }

    let teaching, source: String
    let bells: [Bell]
    let sermon: [String]
    let sit: Sit
    let model: String
    /// この端末で足す。作った日と、その時の言葉。
    var day: String?
    var lang: String?
    /// サーバーが発行した計画ID。長老の声（Qwen3-TTS /say）を取得する鍵になる。
    var planId: String? = nil

    enum CodingKeys: String, CodingKey {
        case teaching, source, bells, sermon, sit, model, day, lang
        case planId = "plan_id"
    }

    /// サーバーでも見ているが、画面と通知に出す前に、もう一度たしかめる。
    var isFit: Bool {
        let times = bells.map(\.minute)
        func good(_ text: String, _ most: Int) -> Bool {
            !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && text.count <= most
        }
        return times.count <= 3 && times.allSatisfy { (ElderPath.earliestBell...ElderPath.latestBell).contains($0) }
            && zip(times, times.dropFirst()).allSatisfy { $1 - $0 >= 60 } && bells.allSatisfy { good($0.text, 120) }
            && (4...6).contains(sermon.count) && sermon.allSatisfy { good($0, 240) }
            && good(teaching, 40) && good(source, 20) && good(model, 80) && (1...60).contains(sit.minutes)
    }

    /// 端末の説法と同じ教えの札。
    static let cards = ["arrows": "arrows", "lute": "strings", "kuyami": "one_night", "rock": "winds",
                        "raft": "raft", "leaves": "leaves", "mother": "mother"]
}

extension ElderMemory {
    /// AIの長老に伝えること。押した答えの記号と、時刻と、回数だけ。日記や自由に書いた文、どの戒が難しかったかは入れない。
    func known(language: String, day: Int, precepts: [Int], utcOffset: Int) -> [String: Any] {
        let rungBells = bells.sorted { ($1.value.count, $0.key) < ($0.value.count, $1.key) }.prefix(24)
        return ["language": language, "worry": worry ?? NSNull(), "level": level ?? NSNull(), "place": place ?? NSNull(),
                "day": max(1, day), "precepts": Array(precepts.suffix(7)), "hard": false, "utc_offset": utcOffset,
                "practised": (recent ?? []).map { ["minute": $0.minute, "kind": $0.kind, "minutes": min(600, $0.minutes)] as [String: Any] },
                "bells": rungBells.map { ["minute": $0.key, "rung": $0.value.count, "answered": $0.value.filter { $0 }.count] },
                "told": toldCards]
    }

    /// 前の版で聞いた話も数える。まだ話していない、いまの計画の話も、くり返さない。
    var toldCards: [String] {
        let before = told ?? (0..<min(sermonsHeard, ElderPath.sermons.count)).compactMap {
            ElderPlan.cards[ElderPath.sermon(heard: $0, worry: worry)]
        }
        return Set(before + [plan?.teaching].compactMap { $0 }).sorted()
    }

    /// いまの一巡で聞いた説法。前の版から来た人は、前の順番から数える。
    var roundSoFar: [String] {
        round ?? (0..<min(sermonsHeard, ElderPath.sermons.count)).map { ElderPath.sermon(heard: $0, worry: worry) }
    }

    /// 「いま、つらい」と感想をたずねた日は、練習後に料金を案内しない。
    func mayOfferDeep(on day: String) -> Bool {
        hardDay != day && relief?.avoidsMoney(on: day) != true
    }

    /// まかせると言った人に、一日一度。つらいと言った日は、たずねない。
    func asksPlan(on day: String) -> Bool { lots != false && planAsked != day } // デフォルトON（本人2027-01-02）。未設定でも全員に届く。つらい日こそ個別化する。明示的に止めた人だけ止まる。

    /// 説法を聞き終えた。どちらの長老の話でも、聞いた話として覚える。
    mutating func heard(_ name: String?, _ made: ElderPlan?, on day: String) {
        if told == nil { told = toldCards.filter { $0 != plan?.teaching } }
        if let card = made?.teaching ?? name.flatMap({ ElderPlan.cards[$0] }), told?.contains(card) != true { told?.append(card) }
        let before = roundSoFar
        round = (name != nil && Set(before).isSuperset(of: ElderPath.sermons) ? [] : before) + [name].compactMap { $0 }
        (lastSermon, lastPlan) = (name, made)
        sermonDay = day
        sermonsHeard += 1
    }
}

/// 長老が次に何をするか。時刻、その日の記録、覚えたことだけで決まる。画面を持たないので、そのまま試験できる。
enum ElderPath {
    static let precepts = ["harm", "take", "body", "lie", "cloud"]
    static let deedKinds = ["give", "keep", "grow"]
    static let sermons = ["glass", "arrows", "kurabe", "lute", "kotoba", "guest", "kuyami",
                          "rock", "isogi", "raft", "chou", "leaves", "yoru", "mother"]

    /// 寝る前の説法。静かに終わる話だけを、日ごとに順番で。
    static func bedtime(day: Int) -> String {
        let quiet = ["yoru", "lute", "chou", "leaves", "mother"]
        return quiet[((day % quiet.count) + quiet.count) % quiet.count]
    }

    /// 途中の回答を「難しかった」に数えない。5問に答えた日の0は残す。
    static func keptIfComplete(_ answers: [Int: Bool]) -> Int? {
        let recorded = precepts.indices.compactMap { answers[$0] }
        guard recorded.count == precepts.count else { return nil }
        return recorded.filter { $0 }.count
    }

    // MARK: 今日の説法と戒

    /// 一つの教えでつながる一日。説法のほかに、すわる種類、その日の戒、昼の言葉（鐘の文か、毎日のひとこと）。
    struct Menu: Equatable { let sit, precept, noon: String }
    static let menus: [String: Menu] = [
        "glass": Menu(sit: "feel", precept: "take", noon: "clinging-4"), "arrows": Menu(sit: "feel", precept: "lie", noon: "worry-2"),
        "kurabe": Menu(sit: "mind", precept: "lie", noon: "bell.open"), "lute": Menu(sit: "body", precept: "cloud", noon: "worry-7"),
        "kotoba": Menu(sit: "kind", precept: "lie", noon: "bell.speech"), "guest": Menu(sit: "mind", precept: "harm", noon: "anger-3"),
        "kuyami": Menu(sit: "kind", precept: "lie", noon: "regret-3"), "rock": Menu(sit: "feel", precept: "lie", noon: "common-3"),
        "isogi": Menu(sit: "body", precept: "harm", noon: "bell.walk"), "raft": Menu(sit: "just", precept: "take", noon: "clinging-2"),
        "chou": Menu(sit: "just", precept: "body", noon: "bell.taste"), "leaves": Menu(sit: "breath", precept: "take", noon: "aware-3"),
        "yoru": Menu(sit: "body", precept: "cloud", noon: "bell.open"), "mother": Menu(sit: "kind", precept: "harm", noon: "lonely-3")]

    /// 最初の日に押した重さと、いつもいる場所に合う説法。前にあるものほど、先に話す。
    static let fits = ["words": ["arrows", "kotoba", "guest", "mother", "rock", "kuyami"], "work": ["lute", "isogi", "kotoba", "rock", "arrows"],
                       "future": ["isogi", "leaves", "arrows", "chou", "raft"], "blame": ["mother", "kuyami", "rock", "kurabe"],
                       "sleep": ["yoru", "lute", "chou", "arrows"], "none": ["chou", "glass", "leaves"]]
    static let placeFits = ["work": ["lute", "isogi", "kotoba", "rock"], "family": ["kotoba", "guest", "mother", "kuyami"],
                            "school": ["kurabe", "leaves", "rock"], "alone": ["mother", "yoru", "kuyami"]]

    /// 前の版で話した順番。前の版で聞いた話を知るためだけに使う。
    static func sermon(heard: Int, worry: String?) -> String {
        let opening = ["words": "arrows", "work": "lute", "future": "isogi", "blame": "mother", "sleep": "yoru", "none": "chou"]
        let first = worry.flatMap { opening[$0] } ?? "glass"
        // 先のことが不安な人に、「必ず割れる」のコップの話は最後にする。
        let late = worry == "future" ? ["glass"] : []
        let order = [first] + sermons.filter { $0 != first && !late.contains($0) } + late
        return order[((heard % order.count) + order.count) % order.count]
    }

    /// 次の説法。まだ話していない中から、重さ、場所、前の夜に難しかった戒に、いちばん合うもの。AIの長老から聞いた話は、あとにする。
    static func sermon(_ memory: ElderMemory) -> String {
        let told = memory.roundSoFar, over = Set(told).isSuperset(of: sermons)
        let left = sermons.filter { over ? $0 != told.last : !told.contains($0) }
        guard !told.isEmpty else { return memory.worry.flatMap { fits[$0]?.first } ?? "glass" }
        func score(_ name: String) -> Int {
            // 先のことが不安な人に、「必ず割れる」のコップの話は最後にする。
            if memory.worry == "future", name == "glass" { return -99 }
            var score = memory.worry.flatMap { fits[$0]?.firstIndex(of: name) }.map { 10 - $0 } ?? 0
            if placeFits[memory.place ?? ""]?.contains(name) == true { score += 2 }
            if let hard = memory.hardPrecept, menus[name]?.precept == hard { score += 20 }
            if memory.told != nil, let card = ElderPlan.cards[name], memory.toldCards.contains(card) { score -= 50 }
            return score
        }
        return left.reduce(left[0]) { score($1) > score($0) ? $1 : $0 }
    }

    /// 今日の話を選んだわけ。本当に点になった理由だけを、強い順に一つ。どれでもない時は nil で、まだ聞いていない話を順に話している。
    static func why(_ name: String, _ memory: ElderMemory) -> String? {
        if let hard = memory.hardPrecept, menus[name]?.precept == hard { return "hard" }
        if let worry = memory.worry, fits[worry]?.contains(name) == true { return "worry" }
        if let place = memory.place, placeFits[place]?.contains(name) == true { return "place" }
        return nil
    }

    /// その日の説法。聞いた日は、聞いた話。AIの長老の話を聞いた日は nil。
    static func menuSermon(_ memory: ElderMemory, on day: String) -> String? {
        memory.sermonDay == day ? memory.lastSermon : sermon(memory)
    }

    /// その日の説法につながる鐘。朝は説法の最初の一行、昼は同じ教えの言葉、夜は「今朝の話は、どうだった」。
    /// 朝に聞けなかった日の次の朝と、まだ聞いていない日の夜は nil で、いつもの言葉になる。
    static func menuBell(_ memory: ElderMemory, on day: String, today: String, minute: Int, last: Int) -> String? {
        guard let name = menuSermon(memory, on: day) else { return nil }
        let heard = memory.sermonDay == day
        if minute < 11 * 60 {
            let rangToday = day != today && memory.sermonDay != today && memory.firstDay != today
            return heard || rangToday ? nil : "sermon.\(name).1"
        }
        if minute == last, minute >= 17 * 60 {
            guard !heard else { return "recall." + name }
            guard memory.deedAcknowledgedDay != day else { return "bell.forgot" }
            // 話をまだ聞いていない夜は、忘れていたことに気づく問いと、今週まだない善いことを、一日おきに。
            let done = Set(week(ending: day).flatMap { memory.deeds[$0] ?? [] })
            guard let missing = deedOrder(memory, week: week(ending: day)).first(where: { !done.contains($0) }), (Int(day.suffix(2)) ?? 0) % 2 == 1 else { return "bell.forgot" }
            return "nudge." + missing
        }
        return menus[name]?.noon
    }

    /// すわる種類を、その日の説法に合わせる。まだ習っていない種類と、夜の決まりは変えない。
    static func sit(_ usual: Sit, menu name: String?, days: Int, level: String?, hour: Int) -> Sit {
        guard let kind = name.flatMap({ menus[$0]?.sit }), (4..<21).contains(hour),
              walked(days: days, level: level) >= (["breath": 0, "kind": 3, "body": 7, "feel": 14, "mind": 30][kind] ?? 60) else { return usual }
        return Sit(kind: kind, minutes: usual.minutes, full: usual.full, more: usual.more)
    }

    /// 前の夜に難しかった戒があれば、それ。なければ、その日の説法に合う戒。
    static func precept(for name: String?, teaching: String? = nil, heard: Int, hard: String?) -> String {
        if let hard, precepts.contains(hard) { return hard }
        let sermon = name ?? teaching.flatMap { card in ElderPlan.cards.first { $0.value == card }?.key }
        return sermon.flatMap { menus[$0]?.precept } ?? precept(heard: heard, hard: nil)
    }

    /// その日に使ってよい、AIの長老の計画。作った日と次の日だけ。まかせていない人と、つらい日には使わない。
    static func planned(_ memory: ElderMemory, on day: String, lang: String) -> ElderPlan? {
        guard memory.lots == true, memory.hardDay != day, let plan = memory.plan, plan.lang == lang, let made = plan.day,
              week(ending: day).suffix(2).contains(made) else { return nil }
        return plan
    }

    /// まだ話していない計画の説法。
    static func plannedSermon(_ memory: ElderMemory, on day: String, lang: String) -> ElderPlan? {
        planned(memory, on: day, lang: lang).flatMap { memory.told?.contains($0.teaching) == true ? nil : $0 }
    }

    /// 前の夜に難しかった戒があれば、それ。なければ順番に。
    static func precept(heard: Int, hard: String?) -> String {
        if let hard, precepts.contains(hard) { return hard }
        return precepts[(((heard + 3) % 5) + 5) % 5]
    }

    // MARK: ホームで渡す一つ

    enum Offer: String { case sermon, sit, aware, deed, mirror, walk, jar, night, done, long, bedtime }

    struct Today: Equatable {
        var aware = 0
        var minutes = 0
        var deeds = 0
        var deedAcknowledged = false
        var mirrored = false
        var heard = false
        /// 今夜の寝る前の話を、聞き終えた。
        var bedtime = false
        /// 今日の長い説法が、まだある。声のない言語では、いつも false。
        var long = false
    }

    /// 長老から渡す、今日の長い説法。まだ渡していない話を順に、一回りしたら、いちばん前に渡した話から。夜の話は昼に出さない。
    static func longTalk(_ ids: [String], told: [String]) -> String? {
        let day = ids.filter { $0 != "night" }
        return day.first { !told.contains($0) } ?? day.min { (told.lastIndex(of: $0) ?? -1) < (told.lastIndex(of: $1) ?? -1) }
    }

    /// 体験の一日と同じ順。朝は短い説法からすわる、昼は善いことから歩く、夕方はすわる、夜は寝る前の説法。
    static func offer(hour: Int, today: Today) -> Offer {
        switch hour {
        case 0..<4: return today.bedtime ? .night : .bedtime
        case 4..<11:
            if !today.heard { return .sermon }
            if today.minutes == 0 { return .sit }
            if today.aware == 0 { return .aware }
            return today.long ? .long : .done
        case 11..<17:
            // 昼は、善いこと →［わかった］→ 歩く。
            if today.deeds == 0 && !today.deedAcknowledged { return .deed }
            if today.minutes == 0 { return .walk }
            if today.aware == 0 { return .aware }
            return today.long ? .long : .done
        case 17..<21:
            if today.minutes == 0 { return .sit }
            if today.deeds == 0 && !today.deedAcknowledged { return .deed }
            return today.mirrored ? .jar : .mirror
        default:
            return today.bedtime ? .jar : .bedtime
        }
    }

    // MARK: 言葉の切れ目

    /// 日本語の行が、語の途中で変わらないようにする。変わってよいのは、句読点のあとと、ひらがなから漢字・カタカナ・かぎかっこへ移る所だけ。
    static func phrased(_ text: String, lang: String) -> String {
        guard lang == "ja" else { return text }
        func isHiragana(_ letter: Character) -> Bool { letter.unicodeScalars.allSatisfy { (0x3041...0x309F).contains($0.value) } }
        var result = ""
        var last: Character?
        for letter in text {
            if let last {
                let ends = "、。？！…」 ".contains(last)
                let starts = isHiragana(last) && !isHiragana(letter) && !"、。？！…」ー".contains(letter)
                if !(ends || starts) { result.append("\u{2060}") }
            }
            result.append(letter)
            last = letter
        }
        return result
    }

    // MARK: 座る長さと種類

    static let freeMinutes = 15
    static let sitLengths = [5, 10, 15, 20, 30, 45, 60]

    /// 曜日ごとのワーク。木は歩く、金は立つ、土は気づいたら押す、日は一週おきに音に合わせて押す。ほかの日はすわる。
    /// よく続く物は週に三回。同じ物は二日続けない。音に合わせて押すワークは、音のない人には出さない。夜と、つらい日は、いつものまま。
    /// `weekday` は日曜が1。
    static func variety(_ usual: Sit, days: Int, weekday: Int, hour: Int, sound: Bool, hard: Bool,
                        recent: [ElderPlan.Did] = []) -> Sit {
        guard days >= 4, (4..<21).contains(hour), !hard else { return usual }
        let kinds = ["stand", "notice", "walk"] + (sound ? ["beat"] : [])
        var stayed: [String: Int] = [:]
        for item in recent where kinds.contains(item.kind) { stayed[item.kind, default: 0] += max(0, item.minutes) }
        let favorite = kinds.filter { (stayed[$0] ?? 0) > 0 }.reduce(nil as String?) { best, kind in
            best.map { (stayed[kind] ?? 0) > (stayed[$0] ?? 0) ? kind : $0 } ?? kind
        }
        if let favorite, favoriteDays[favorite]?.contains(weekday) == true { return varied(favorite, usual: usual) }
        let usualDays = [5: "walk", 6: "stand", 7: "notice"]
        let kind = weekday == 1 && sound && days / 7 % 2 == 1 ? "beat" : usualDays[weekday]
        return kind.map { varied($0, usual: usual) } ?? usual
    }

    /// よく続く物が来る三日。どれも、となりの日とは重ならない。
    private static let favoriteDays = ["notice": [2, 4, 7], "stand": [2, 4, 6], "walk": [1, 3, 5], "beat": [1, 3, 5]]

    /// 食べる気づきの日。火曜の昼は「今日は、ひと口目だけ。」
    static func bites(weekday: Int) -> Bool { weekday == 3 }

    /// 同じ時間帯に二度つづけて長く座った人には、それを次からのいつもの一座にする。朝は長さを、夜は慈しみを覚える。
    static func habit(recent: [ElderPlan.Did], usual: Sit, hour: Int, deep: Bool) -> Sit? {
        let morning = (4..<11).contains(hour)
        guard morning || hour >= 17 else { return nil }
        let sits = ["breath", "body", "feel", "mind", "kind", "open", "lie"]
        let last = recent.filter { sits.contains($0.kind) && (morning ? (240..<660).contains($0.minute) : $0.minute >= 1020) }.suffix(2)
        guard last.count == 2, let shortest = last.map(\.minutes).min(), shortest >= 10,
              morning || last.allSatisfy({ $0.kind == "kind" }) else { return nil }
        let minutes = min(shortest / 5 * 5, deep ? 60 : freeMinutes)
        guard !morning || minutes > usual.minutes else { return nil }
        return Sit(kind: morning ? usual.kind : "kind", minutes: minutes, full: max(minutes, usual.full))
    }

    /// よく続いたワークと、いちばん長く続けた分。二分より長く続けた物がなければ nil。
    static func favorite(_ recent: [ElderPlan.Did]) -> (kind: String, minutes: Int)? {
        let kinds = ["stand", "notice", "walk", "beat"]
        var stayed: [String: Int] = [:]
        for item in recent where kinds.contains(item.kind) { stayed[item.kind, default: 0] += max(0, item.minutes) }
        guard let top = kinds.max(by: { (stayed[$0] ?? 0) < (stayed[$1] ?? 0) }),
              let longest = recent.filter({ $0.kind == top }).map(\.minutes).max(), longest > 2 else { return nil }
        return (top == "walk" ? "stroll" : top, longest)
    }

    private static func varied(_ kind: String, usual: Sit) -> Sit {
        switch kind {
        case "notice": return Sit(kind: "notice", minutes: 2, full: 2)
        case "stand": return Sit(kind: "stand", minutes: 2, full: 2)
        case "beat": return Sit(kind: "beat", minutes: 5, full: 5)
        case "walk": return Sit(kind: "stroll", minutes: 2, full: 2)
        default: return usual
        }
    }

    static func hasDeepAccess(entitled: Bool, until: Date?, now: Date = Date()) -> Bool {
        entitled && (until.map { $0 > now } ?? true)
    }

    /// お試しが、たったいま始まったか。買い直しや復元で「はじまったよ」と言わないため。
    static func trialJustBegan(trial: Bool, bought: Date?, end: Date?, now: Date = Date()) -> Bool {
        guard trial, let bought, let end else { return false }
        let passed = now.timeIntervalSince(bought)
        return end > now && passed >= 0 && passed < 600
    }

    /// 昼の間は、だれでも長さを選べる。無料の人は15分まで。
    static func canChooseLength(hour: Int) -> Bool { (4..<21).contains(hour) }

    static func opens(_ minutes: Int, deep: Bool) -> Bool { deep || minutes <= freeMinutes }

    static let tasteMinutes = 20
    static let tasteDays = 3

    /// 無料の人に、一度だけ二十の一座を開けるか。深い修行の人と、つらい日や別の案内を出した日には出さない。
    /// 「いつもの長さで」を選んだ日はもう聞かず、次に開いた日にまた開ける。
    static func tasteAvailable(sitDays: Int, deep: Bool, used: Bool?,
                               declinedDay: String? = nil, today: String? = nil,
                               hardDay: String? = nil, avoidsMoney: Bool = false) -> Bool {
        guard !deep, sitDays >= tasteDays, used != true, !avoidsMoney else { return false }
        if let today {
            guard declinedDay != today, hardDay != today else { return false }
        }
        return true
    }

    /// AIの長老が選んだ種類と長さ。夜ふけは、いつもの決まりのまま。無料の人は15分まで。
    static func sit(_ usual: Sit, planned: ElderPlan.Sit?, hour: Int, deep: Bool = false) -> Sit {
        guard let planned, hour >= 4 else { return usual }
        let kinds = ["breath": "breath", "body": "body", "feel": "feel", "mind": "mind", "kind": "kind", "lie": "rest", "open": "just"]
        let minutes = max(1, min(planned.minutes, deep ? 60 : freeMinutes))
        return Sit(kind: kinds[planned.kind] ?? usual.kind, minutes: minutes, full: max(minutes, usual.full))
    }

    /// 日が変わっても同じ長さで、夜でも横にならずに座れる二十の一座。
    static func tasteSit(days: Int, level: String?, worry: String?) -> Sit {
        let base = sit(days: days, level: level, worry: worry, hour: 12, deep: false)
        return Sit(kind: base.kind, minutes: tasteMinutes, full: tasteMinutes)
    }

    /// 続ける時、先ほどの決まった分はすでに記録済み。時計と上限にだけ含める。
    struct WorkLength {
        let kind: String
        let minutes: Int
        let wentOn: Bool

        private var listens: Bool { kind == "beat" || kind == "gong" }
        /// 上のボタンの、決まった長さ。
        private var usual: Int { listens ? 5 : 2 }
        var previous: Int { wentOn ? usual * 60 : 0 }
        var seconds: Double {
            if minutes > 0 { return Double(minutes * 60) }
            return Double((listens ? 10_800 : 43_200) - previous)
        }
        var label: String { minutes == 0 ? "until_stop" : "\(minutes)min" }

        func canContinue(saved: Int) -> Bool {
            minutes == usual && !wentOn && saved == usual * 60
        }
    }

    struct Sit: Equatable {
        let kind: String
        let minutes: Int
        /// 深い修行に入れば座れる長さ。いまの長さと同じなら案内しない。
        let full: Int
        /// 「このまま、ずっと」で続けた一座。導きのことばは、もう言わない。
        var more = false
        /// 続ける前に、もう過ぎた分。時計は0にもどさない。
        var before = 0
        /// やめるまで続ける時（`minutes` は0）に、はじめの何分ぶんを導くか。そのあとは静けさだけ。
        var guide = 0
        /// 同じ瞑想を、やめるまで続ける形。
        var untilStop: Sit { Sit(kind: kind, minutes: 0, full: 0, guide: minutes) }
        /// メニューから本人が選んだ。くじを引かず、選んだとおりに動かす。
        var chosen = false

        func workLength(pick: Int?, wentOn: Bool) -> WorkLength {
            WorkLength(kind: kind, minutes: pick ?? minutes, wentOn: wentOn)
        }

        /// 音のワーク。
        var isWork: Bool { ["notice", "fit", "beat", "gong", "stroll"].contains(kind) }
    }

    static func sit(days: Int, level: String?, worry: String?, hour: Int, deep: Bool, chosenMinutes: Int? = nil) -> Sit {
        let n = walked(days: days, level: level)
        let full: Int
        switch n {
        case ..<3: full = 1
        case ..<7: full = 3
        case ..<14: full = 5
        case ..<30: full = 10
        case ..<45: full = 15
        case ..<60: full = 20
        case ..<90: full = 30
        case ..<180: full = 45
        default: full = 60
        }
        let minutes = deep ? full : min(full, freeMinutes)
        if hour >= 21 || hour < 4 {
            // 同じ「眠れない」でも、怒りには慈しみ、考えすぎには呼吸、疲れた人には横になる瞑想（AN 9.1、6.55）。
            let kind = ["words": "kind", "future": "breath", "work": "breath"][worry ?? ""] ?? "rest"
            // 夜ふけは、一分だけ。眠るほうが先。
            let short = hour < 4 ? 1 : min(10, minutes)
            return Sit(kind: kind, minutes: short, full: short)
        }
        let order: [String]
        switch n {
        case ..<7: order = ["breath"]
        case ..<14: order = ["breath", "body"]
        case ..<30: order = ["body", "feel", "breath"]
        case ..<60: order = ["mind", "breath", "body", "kind", "feel"]
        default: order = ["mind", "just", "body", "kind", "feel", "just"]
        }
        var kind = order[n % order.count]
        // 人の言葉に傷ついている人、自分を責める人には、慈しみを多めに。
        if ["words", "blame"].contains(worry ?? ""), n >= 3, n % 3 == 0 { kind = "kind" }
        if let chosenMinutes, canChooseLength(hour: hour), opens(chosenMinutes, deep: deep), sitLengths.contains(chosenMinutes) {
            return Sit(kind: kind, minutes: chosenMinutes, full: chosenMinutes)
        }
        return Sit(kind: kind, minutes: minutes, full: full)
    }

    /// 座った日の数に、はじめから慣れていた分を足す。長さも道の段も、この数で決まる。
    static func walked(days: Int, level: String?) -> Int {
        (["sometimes": 7, "daily": 30][level ?? ""] ?? 0) + max(0, days)
    }

    /// 瞑想の道の五段。`until` は、その段が終わる `walked` の数。
    static let path: [(until: Int, kind: String, from: Int, to: Int)] = [
        (7, "breath", 1, 3), (14, "body", 5, 5), (30, "feel", 10, 10), (60, "mind", 15, 20), (.max, "just", 30, 60)]

    static func pathStep(days: Int, level: String?) -> Int {
        let n = walked(days: days, level: level)
        return path.firstIndex { n < $0.until } ?? path.count - 1
    }

    /// 夜ふけにかける言葉。重いものによって、説き方を変える。
    static func nightLine(_ worry: String?) -> String { nightLines(worry)[0] }

    /// 押さなくても、順に進む。
    static func nightLines(_ worry: String?) -> [String] {
        ["words": ["night.anger", "sit.kind.1", "night.turn"], "blame": ["night.fought", "night.blame", "worry.sleep.1"],
         "future": ["worry.future.1", "night.count"], "work": ["worry.future.1", "night.count"]][worry ?? ""] ?? ["home.night"]
    }

    struct Cue: Equatable {
        let second: Double
        let id: String
    }

    /// すわる・歩く間の、はじめの一言。
    static func hint(_ kind: String) -> String? {
        switch kind {
        case "walk": return "ui.hint.walk"
        case "stand", "kind", "rest": return nil
        default: return "ui.hint.sit"
        }
    }

    /// 導きのことばを置く時刻。長く座るほど言葉の間をあけ、静けさを増やす。
    /// `length` は、その文を話すのにかかる秒。声と声が重ならないように使う。`hint` は、声のあるはじめの一言。
    static func cues(kind: String, minutes: Int, lines: [String: ElderLine], length: (String) -> Double, hint: String? = nil) -> [Cue] {
        let total = Double(minutes * 60)
        let closing = total - 25
        var result: [Cue] = []
        var at = 4.0
        let gap = minutes <= 1 ? 3.0 : minutes <= 5 ? 9.0 : 18.0
        let limit = minutes <= 1 ? total - 4 : closing
        var ids = ElderScript.ids(kind == "walk" ? "walk" : "sit." + kind, in: lines)
        // 息を見ていても、考えは来る。来た時の知り方を、三つ目のあとに言う。
        if kind == "breath", lines["sit.mind.2"] != nil { ids.insert("sit.mind.2", at: min(3, ids.count)) }
        if let hint { ids.insert(hint, at: 0) }
        // 短い修行でも、最後の文（すべての命）は言う。入りきらない時は中の文から省く。
        func fits(_ list: [String]) -> Bool {
            var t = 4.0
            for id in list {
                let end = t + length(id)
                if !(end < limit) { return false }
                t = end + gap
            }
            return true
        }
        if !fits(ids), ids.count > 2 {
            var kept = Array(ids.dropLast())
            while kept.count > 1, !fits(kept + [ids.last!]) { kept.removeLast() }
            if fits(kept + [ids.last!]) { ids = kept + [ids.last!] }
        }
        for id in ids {
            let end = at + length(id)
            guard end < limit else { break }
            result.append(Cue(second: at, id: id))
            at = end + gap
        }
        let back = ElderScript.ids("back", in: lines)
        let quiet = minutes <= 1 ? 7.0 : minutes <= 5 ? 45.0 : minutes <= 15 ? 100.0 : 240.0
        var turn = 0
        at += quiet - gap
        while !back.isEmpty {
            // 横になる人を、足の話で起こさない。
            let id = back[turn % (["rest", "walk", "stand"].contains(kind) ? min(3, back.count) : back.count)]
            let end = at + length(id)
            guard end < (minutes <= 1 ? total - 4 : closing - 10) else { break }
            result.append(Cue(second: at, id: id))
            at = end + quiet
            turn += 1
            if minutes <= 1 { break }   // 一分の間は、一度だけ。
        }
        if minutes >= 3, kind != "rest", lines["sit.soon"] != nil { result.append(Cue(second: closing, id: "sit.soon")) }
        return result
    }

    /// すわる、歩く、立つ、慈しみの間の鐘。はじめは20〜40秒、そのあとは20〜60秒おき。終わりの鐘とは重ねない。
    static func sitBells(total: Double, roll: () -> Double) -> [Double] {
        var bells: [Double] = []
        var at = 20 + 20 * roll()
        while at <= total - 20 {
            bells.append(at)
            at += 20 + 40 * roll()
        }
        return bells
    }

    // MARK: 善いこと

    /// 実践の少ない種類から。同数のときは「わかった」のたびに次の種類を先頭にする。
    private static func deedOrder(_ memory: ElderMemory, week: [String]) -> [String] {
        let done = week.flatMap { memory.deeds[$0] ?? [] }
        let first = max(0, memory.deedTurn) % deedKinds.count
        let rotated = Array(deedKinds.dropFirst(first) + deedKinds.prefix(first))
        return rotated.sorted { a, b in
            let x = done.filter { $0 == a }.count
            let y = done.filter { $0 == b }.count
            return x < y
        }
    }

    static func deed(_ memory: ElderMemory, week: [String], skip: Int, lines: [String: ElderLine]) -> (kind: String, id: String)? {
        if skip == 0, let day = week.last, memory.deedAcknowledgedDay == day,
           let id = memory.acknowledgedDeedID, lines[id] != nil,
           let kind = deedKinds.first(where: { id.hasPrefix("deed." + $0 + ".") }) {
            return (kind, id)
        }
        let order = deedOrder(memory, week: week)
        let kind = order[((skip % 3) + 3) % 3]
        let ids = ElderScript.ids("deed." + kind, in: lines)
        guard !ids.isEmpty else { return nil }
        return (kind, ids[(memory.deedTurn + skip / 3) % ids.count])
    }

    // MARK: 水がめ

    /// つづいた日が水になる。休みの札で守れないほどあくと、空に戻る。つづいて、いっぱいになったら、器だけが大きくなる。
    /// `rested` は札が守った日数。`mend` は、つなぎ直せる日に、三つのうちいくつしたか。一つでもしたら、今日することの案内だけを出す。
    static func jarLine(row: Int, today: Bool, rested: Int = 0, mend: Int? = nil) -> String? {
        if let mend { return mend == 0 ? "jar.empty" : nil }
        guard today else { return rested > 0 ? "pass.one" : row == 0 ? "jar.room" : "jar.yet" }
        if row > 0, jar(days: row).fill == 1 { return "jar.full" }
        if row > 1, jar(days: row - 1).fill == 1 { return "jar.bigger" }
        if rested > 0 { return "pass.one" }
        return row == 2 ? "pass.gift" : row > 50 ? "jar.walk" : "jar.more"
    }

    /// 百日のあとの声かけ。101日目の朝、休んだ次の朝、井戸になった日。`total` は修行した日の合計。
    static func beyond(total: Int, practice: PracticeProgress.Streak, hour: Int) -> String? {
        guard total >= 100 else { return nil }
        if !practice.doneToday, practice.rested > 0 { return "beyond.rest" }
        if total == 100, !practice.doneToday, practice.current > 0, (4..<11).contains(hour) { return "beyond.first" }
        return total == 300 ? "beyond.well" : nil
    }

    static func jar(days: Int) -> (size: Int, holds: Int, fill: Double) {
        let steps = [7, 100, 300, 1000]   // 椀、水がめ、井戸、川。その先は海
        var size = steps.firstIndex { days <= $0 } ?? steps.count
        var holds = size < steps.count ? steps[size] : 0
        if holds == 0 {
            holds = ((days + 999) / 1000) * 1000
            size = steps.count - 1 + holds / 1000 - 1
        }
        return (size, holds, min(1, Double(max(0, days)) / Double(holds)))
    }

    /// いま、どの器か。0が椀、4が海。
    static func vessel(days: Int) -> Int { [7, 100, 300, 1000].firstIndex { days <= $0 } ?? 4 }

    /// カメラの横に、つづく日を出すか。夕方からで、今日の修行がまだの時だけ。一日に一度なので、消した人にはその日もう出さない。
    static func showsRow(row: Int, doneToday: Bool, hour: Int, shown: Bool) -> Bool {
        row > 0 && !doneToday && hour >= 16 && !shown
    }

    /// 七日のお祝い。つづく日が七になった、その日のうちに一度だけ。
    static func celebrates(_ memory: ElderMemory, row: Int, today: Bool) -> Bool { today && row == 7 && memory.sevenSeen != true }

    /// 「いつ声をかけるかは、わたしが決めるよ」を、今日見せるか。はじめての次の日からで、手で決めた人には見せない。
    /// くじの話がなかった版で見た人には、もう一度だけ見せる。
    /// 七日のお祝い（今日つなぎ直して七日になりうる日も）、楽になったかの問い、値段の画面、つらい日とは重ねず、次の日へ回す。
    static func tellsTimes(_ memory: ElderMemory, day: Int, today: String, row: Int, mend: Int?, byHand: Bool) -> Bool {
        day >= 2 && (memory.timesDay == nil || memory.lots == nil && memory.timesDay != today) && !byHand && row != 7 && mend != 6 && memory.hardDay != today
            && memory.relief?.avoidsMoney(on: today) != true && memory.relief?.moneyDay != today
    }

    // MARK: しるし

    struct Mark: Hashable {
        enum Kind { case drop, row, aware }
        let kind: Kind
        let count: Int
    }

    /// 渡す順。どれも PracticeLog に残っている数だけで決まるので、もらった日は別に保存しない。
    static let allMarks: [Mark] = [
        .init(kind: .drop, count: 1), .init(kind: .row, count: 3), .init(kind: .aware, count: 10), .init(kind: .row, count: 7),
        .init(kind: .row, count: 14), .init(kind: .aware, count: 50), .init(kind: .row, count: 30), .init(kind: .row, count: 50),
        .init(kind: .aware, count: 100), .init(kind: .row, count: 100)]

    /// `longest` はいちばん長くつづいた日数。あとで途切れても、もらったしるしは残る。
    static func marks(practiceDays: Int, longest: Int, aware: Int) -> [Mark] {
        allMarks.filter { mark in
            switch mark.kind {
            case .drop: return practiceDays >= mark.count
            case .row: return longest >= mark.count
            case .aware: return aware >= mark.count
            }
        }
    }

    // MARK: 30日

    /// 歩きはじめの一週間と、四週目の合計。
    static func month(from first: String, value: (String) -> Int) -> (first: Int, last: Int) {
        guard let start = date(first) else { return (0, 0) }
        func sum(_ range: Range<Int>) -> Int {
            range.compactMap { civil.date(byAdding: .day, value: $0, to: start).map(key) }.reduce(0) { $0 + value($1) }
        }
        return (sum(0..<7), sum(21..<28))
    }

    /// いちばんよく座った時刻の、時。同じ時に二度座るまでは、決めつけない。
    static func bestHour(_ recent: [ElderPlan.Did]) -> Int? {
        Dictionary(grouping: recent.filter { $0.minutes > 0 }, by: { $0.minute / 60 })
            .filter { $0.value.count >= 2 }.max { ($0.value.count, $0.key) < ($1.value.count, $1.key) }?.key
    }

    // MARK: 来ない日

    /// 最後に開いた日から数えて、静かに声をかける日と、その日の文。
    /// はじめの七日は毎日ひとこと、ちがう文で。そのあとは、離れるほど間をあける（成田さん、2027-01-01）。
    /// 開いた日とその翌日はいつもの鐘。「昨日は会えなかったね」は、丸一日来なかった人にだけ言う。
    /// gone.* の文と時刻は、成田さんがさわって決めた体験のとおり。時刻のない日は、その人の朝の鐘の時刻。
    static let away: [(day: Int, id: String, minute: Int?)] = [
        (2, "gone.1", 1200), (3, "gone.2", 750), (4, "gone.3", 1260), (5, "home.walk", nil), (6, "home.deed", nil), (7, "home.aware", nil), (8, "gone.7", 1200),
        (11, "home.sit", nil), (15, "away.14", nil), (22, "home.walk", nil), (31, "gone.30", 1200), (61, "home.aware", nil), (91, "home.sit", nil), (121, "home.aware", nil), (151, "home.sit", nil),
        (181, "home.aware", nil), (211, "home.sit", nil), (241, "home.aware", nil), (271, "home.sit", nil), (301, "home.aware", nil), (331, "home.sit", nil), (361, "home.aware", nil)]
    /// 開かなくても、日中の鐘を鳴らしつづける日数。一日四つの十日分と来ない日の声かけで、iPhoneが預かる64の中におさまる。
    static let bellDays = 10
    /// くじで鐘を休ませるのは、今日と明日だけ。先の日は、その日が近づいてから引く。
    static let lotDays = 2

    /// つらくなりやすい時刻。この60日に、別の二日以上、一時間以内の近い時刻で「いま、つらい」を開いた人だけ。当てずっぽうでは言わない。
    /// 眠っている時間（0時〜5時）には鳴らさない。
    static func hardHour(_ memory: ElderMemory, on today: String) -> Int? {
        guard let end = date(today) else { return nil }
        let recent = (memory.hardTimes ?? []).filter { time in
            guard time.fromHardMenu == true, let day = date(time.day) else { return false }
            return (0...(60 * 86_400)).contains(end.timeIntervalSince(day)) && time.minute >= earliestBell
        }
        return recent.last { last in recent.contains { $0.day != last.day && abs($0.minute - last.minute) <= 60 } }?.minute
    }

    /// メニューの「日常の気づき」。その時刻に合う問い。昼はひと口目、午後は歩く時、夜は忘れていた時。
    static func dailyBell(_ hour: Int) -> String { (4..<15).contains(hour) ? "bell.taste" : (15..<20).contains(hour) ? "bell.walk" : "bell.forgot" }

    static func missed(from last: String?, to today: String) -> Int {
        let calendar = civil
        guard let last, let a = date(last), let b = date(today),
              let days = calendar.dateComponents([.day], from: a, to: b).day else { return 0 }
        return max(0, days - 1)
    }

    // MARK: 昼の鐘

    /// 昼の鐘でたずねること。八日で一まわり。間の日は、ほかの言葉を届ける。
    static let noonBells = ["bell.taste", "bell.open", "bell.walk", "bell.speech"]
    /// いちばん長くいる場所で、出やすい心。その場所の人には、この鐘が八日に二度来る。
    static let placeBells = ["work": "bell.speech", "family": "bell.speech", "school": "bell.open", "alone": "bell.open"]

    static func noonBell(day: Int, place: String?) -> String? {
        let turn = ((day % 8) + 8) % 8
        if turn % 2 == 0 { return noonBells[turn / 2] }
        guard let id = placeBells[place ?? ""], let index = noonBells.firstIndex(of: id) else { return nil }
        return turn == (index * 2 + 3) % 8 ? id : nil
    }

    // MARK: 鐘の時刻

    /// 本人が選べる鐘の時刻。朝5時から夜9時半まで。
    static let earliestBell = 5 * 60, latestBell = 21 * 60 + 30

    static func clock(_ minute: Int) -> String { String(format: "%d:%02d", minute / 60, minute % 60) }

    static func pickable(_ minute: Int) -> Int { min(latestBell, max(earliestBell, minute)) }

    /// 手で決める時、その鐘を置ける範囲。前後の鐘と60分あける。前の版の時刻がつまっていて、置けない時は nil。
    private static func room(_ index: Int, in minutes: [Int]) -> ClosedRange<Int>? {
        let low = index > 0 ? max(earliestBell, minutes[index - 1] + 60) : earliestBell
        let high = index + 1 < minutes.count ? min(latestBell, minutes[index + 1] - 60) : latestBell
        return low <= high ? low...high : nil
    }

    /// 鐘を一つ動かす。前後の鐘は追いこせない。動かしていない鐘は、前の版で決めた22時などもそのまま。
    static func move(_ index: Int, to minute: Int, in minutes: [Int]) -> [Int] {
        guard minutes.indices.contains(index), minute != minutes[index], let room = room(index, in: minutes) else { return minutes }
        var moved = minutes
        moved[index] = min(room.upperBound, max(room.lowerBound, minute))
        return moved
    }

    /// 時刻を選ぶ部品に見せる範囲。いまの時刻は、範囲の外でも見せる。
    static func shown(_ index: Int, in minutes: [Int]) -> ClosedRange<Int> {
        guard minutes.indices.contains(index) else { return earliestBell...latestBell } // 回数をへらした直後
        let now = minutes[index], room = room(index, in: minutes) ?? now...now
        return min(now, room.lowerBound)...max(now, room.upperBound)
    }

    /// その鐘を、その時刻にした理由。画面の文と計測の両方に使う。
    enum Why: String {
        case practice, often, moved, watching, new, rest, plan
        /// 自分で気づけるようになったので、休ませた鐘。
        case own
        var silent: Bool { self == .rest || self == .own }
    }

    struct Bell: Equatable {
        /// 朝0、昼1、夕方2、夜3。
        let slot: Int
        let minute: Int
        let why: Why
    }

    /// 修行した時刻の30分前。夜中0時から4時までの修行は、前の夜の続きとして、いちばん遅い鐘にする。
    static func practiceBell(_ minute: Int) -> Int { minute < 4 * 60 ? latestBell : pickable(minute - 30) }

    /// 長老が決める鐘。修行の時刻にいちばん近い鐘を置きかえ、残りは返事を見てずらすか休む。
    /// ずらした鐘が修行の鐘に60分より近づく時は、いつもの時刻のままにする。
    static func bells(_ memory: ElderMemory, usual: [Int], plan: ElderPlan? = nil) -> [Bell] {
        if let plan {
            let chosen = Set(plan.bells.map(\.minute))
            return planMinutes(plan, usual: usual).enumerated().map { Bell(slot: $0.offset, minute: $0.element, why: chosen.contains($0.element) ? .plan : .watching) }
        }
        let moved = shifted(usual, outcomes: memory.bells)
        let practice = memory.practised.map { practiceBell($0.minute) }
        let nearest = practice.flatMap { bell in usual.indices.min { abs(usual[$0] - bell) < abs(usual[$1] - bell) } }
        func bell(_ slot: Int, rests: Bool) -> Bell {
            let restoreTime = !rests && usual.count == 4
            if !restoreTime, slot == nearest, let practice { return Bell(slot: slot, minute: practice, why: .practice) }
            // 朝と夜の鐘は残し、昼の一つだけを減らす。
            if rests, slot == 1, usual.count >= 3, noticesAlone(memory) { return Bell(slot: slot, minute: usual[slot], why: .own) }
            if memory.resting?.contains(usual[slot]) == true {
                if rests { return Bell(slot: slot, minute: usual[slot], why: .rest) }
                return Bell(slot: slot, minute: usual[slot], why: .watching)
            }
            let minute = restoreTime || practice.map { abs($0 - moved[slot]) < 60 } == true ? usual[slot] : moved[slot]
            let answers = memory.bells[minute] ?? []
            let why: Why = answers.filter { $0 }.count >= 3 ? .often : minute != usual[slot] ? .moved : answers.isEmpty ? .new : .watching
            return Bell(slot: slot, minute: minute, why: why)
        }
        var all = usual.indices.map { bell($0, rests: true) }
        // 4枠の自動時刻は、手前の確定時刻と次の元の時刻の両方を守りながら動かす。
        if usual.count == 4 {
            for slot in all.indices where all[slot].minute != usual[slot] {
                let before = slot == 0 ? bellDay.lowerBound : all[slot - 1].minute
                let after = slot + 1 == usual.count ? bellDay.upperBound : usual[slot + 1]
                if all[slot].minute - before > longestGap || after - all[slot].minute > longestGap {
                    all[slot] = bell(slot, rests: false)
                }
            }
        }
        var rung = all.map(\.minute)
        for slot in all.indices where all[slot].why.silent {
            if opensGap(all[slot].minute, in: rung) { all[slot] = bell(slot, rests: false) }
            else { rung.removeAll { $0 == all[slot].minute } }
        }
        return all
    }

    /// 起きている間の、鐘と鐘のいちばん長い間（成田さん 2027-01-01）。朝の鐘から夜の鐘までを一日として数える。
    static let longestGap = 5 * 60, bellDay = 8 * 60...20 * 60

    /// その鐘を休ませると、次の鐘まで五時間より長くあくか。あくなら、休ませない。
    static func opensGap(_ minute: Int, in minutes: [Int]) -> Bool {
        let before = minutes.filter { $0 < minute }.max() ?? min(minute, bellDay.lowerBound)
        let after = minutes.filter { $0 > minute }.min() ?? max(minute, bellDay.upperBound)
        return after - before > longestGap
    }

    /// AIの長老が考えた日に鳴る時刻。考えた時刻はそのままにし、五時間より長くあく所だけ、いつもの鐘で埋める。鐘を一つも置かなかった日は、休みの日としてそのままにする。
    static func planMinutes(_ plan: ElderPlan, usual: [Int]) -> [Int] {
        var times = plan.bells.map(\.minute).sorted()
        guard let first = times.first, let last = times.last, let morning = usual.first, let evening = usual.last else { return times }
        if first - bellDay.lowerBound > longestGap { times.insert(morning, at: 0) }
        if bellDay.upperBound - last > longestGap { times.append(evening) }
        var index = 1
        while index < times.count {
            let before = times[index - 1], after = times[index]
            if after - before > longestGap {
                let room = (before + 120)...min(before + longestGap, after - 60)
                times.insert(usual.last { room.contains($0) } ?? room.upperBound, at: index)
            }
            index += 1
        }
        return times
    }

    /// 実際に鳴る時刻。本人が選んだ時刻は動かさない。
    static func minutes(chosen: [Int]?, usual: [Int], memory: ElderMemory) -> [Int] {
        chosen ?? bells(memory, usual: usual).filter { !$0.why.silent }.map(\.minute)
    }

    /// この七日、ほとんど自分で気づけている。
    static func noticesAlone(_ memory: ElderMemory) -> Bool {
        guard let day = memory.lastDay else { return false }
        let days = Set(week(ending: day)), recent = (memory.moments ?? []).filter { days.contains($0.day) }
        let own = recent.filter(\.own).count
        return own >= 14 && own >= (recent.count - own) * 4
    }

    /// 前の日に修行したか。「昨日の席」の文は、その次の日だけに使う。
    static func seatIsOpen(_ memory: ElderMemory, on day: String) -> Bool {
        memory.practised.map { week(ending: day).dropLast().last == $0.day } ?? false
    }

    /// 夜10時の、その日最後のひとこと。その日の修行がまだの人みんなに、一度だけ。続いた日が0の人にも届ける。
    /// 修行した日は、もう次の日の分になる。次の日も来ない人に毎晩は声をかけないので、その先は予約しない。
    static func lastCall(now: Date, doneToday: Bool, quiet: [Date], bells: [Int], calendar: Calendar) -> Date? {
        guard !bells.contains(where: { $0 > latestBell }),
              let day = calendar.date(byAdding: .day, value: doneToday ? 1 : 0, to: now),
              let fire = calendar.date(bySettingHour: 22, minute: 0, second: 0, of: day), fire > now,
              !quiet.contains(where: { fire.timeIntervalSince($0) < 3600 }) else { return nil }
        return fire
    }

    /// 夜10時のひとことの6つの文。last-call.json と同じ順。
    static let callLines = ["call.teeth", "call.bed", "call.heavy", "call.sleepy", "call.drop", "call.good"]

    /// 最後に見せてからいちばん長くたった文を返す。はじめの順は人ごとのくじ（order）。
    /// つらいと言った日は、重い文だけにする。
    static func lastCallLine(hard: Bool, order: [String], shown: [String: String], ids: [String] = callLines) -> String {
        if hard { return "call.heavy" }
        let full = order.filter { ids.contains($0) } + ids.filter { !order.contains($0) }
        if let never = full.first(where: { shown[$0] == nil }) { return never }
        return full.min { a, b in
            let (da, db) = (shown[a] ?? "", shown[b] ?? "")
            return da != db ? da < db : (full.firstIndex(of: a) ?? 0) < (full.firstIndex(of: b) ?? 0)
        } ?? ids[0]
    }

    /// 最初の日に押した重さを、朝の言葉の題に変える。
    static func theme(for worry: String?) -> String {
        ["words": "anger", "work": "worry", "future": "worry", "blame": "regret", "sleep": "worry"][worry ?? ""] ?? "any"
    }

    /// 五回続けて返事のない鐘だけ、45分ずらす。朝8時より前と夜9時より後には動かさない。
    static func shifted(_ minutes: [Int], outcomes: [Int: [Bool]]) -> [Int] {
        minutes.map { minute in
            let recent = outcomes[minute] ?? []
            guard recent.count >= 5, !recent.contains(true) else { return minute }
            let later = minute + 45
            let moved = later <= 21 * 60 && !minutes.contains(where: { $0 > minute && $0 - later < 60 }) ? later : minute - 45
            return moved >= 8 * 60 && moved <= 21 * 60 && !minutes.contains(moved) ? moved : minute
        }.sorted()
    }

    // MARK: 日付

    private static var civil: Calendar {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        return calendar
    }

    private static func date(_ key: String) -> Date? {
        let parts = key.split(separator: "-").compactMap { Int($0) }
        guard parts.count == 3 else { return nil }
        return civil.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2]))
    }

    /// その日で終わる七日分の日付。
    static func week(ending today: String) -> [String] {
        guard let end = date(today) else { return [today] }
        return (0..<7).reversed().compactMap { back in
            civil.date(byAdding: .day, value: -back, to: end).map(key)
        }
    }

    private static func key(_ date: Date) -> String {
        let c = civil.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", c.year ?? 0, c.month ?? 0, c.day ?? 0)
    }
}
