import SwiftUI

/// 座る・歩く。始める前に選ばせない。長さと種類は長老が決めている。
struct ElderSitView: View {
    @StateObject private var sitting: ElderSitting
    @ObservedObject var record: ElderRecord
    let plan: ElderPath.Sit
    let onDeep: () -> Void
    /// もう五分。足せない長さの時は nil。
    let onMore: (() -> Void)?
    let onDone: (_ early: Bool) -> Void
    @State private var early = false
    @State private var counted = false

    init(plan: ElderPath.Sit, record: ElderRecord, onDeep: @escaping () -> Void, onMore: (() -> Void)?,
         onDone: @escaping (_ early: Bool) -> Void) {
        _sitting = StateObject(wrappedValue: ElderSitting(kind: plan.kind, minutes: plan.minutes))
        self.record = record
        self.plan = plan
        self.onDeep = onDeep
        self.onMore = onMore
        self.onDone = onDone
    }

    private var scene: ElderScene { plan.kind == "walk" ? .outdoors : .now }
    private var goesOn: Bool { !early && onMore != nil }
    private var endLine: String {
        if early { return "sit.early" }
        if plan.kind == "walk" { return "walk.end" }
        return goesOn && plan.minutes == 5 ? "sit.more" : "sit.end"
    }

    var body: some View {
        Group {
            if sitting.phase == .finished {
                ElderStage(scene: scene, face: ElderScript.lines[endLine]?.face ?? "laughing", text: ElderScript.text(endLine), joy: early ? ElderJoy(drops: false) : ElderJoy(tile: 1)) {
                    VStack(spacing: AstryxTokens.space.s3) {
                        if plan.full > plan.minutes {
                            Button(ui("d.try"), action: onDeep).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-deep")
                        }
                        if goesOn, let onMore {
                            Button(ui("more5"), action: onMore).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-more")
                        }
                        Button(ui(goesOn ? "enough" : "next")) { onDone(early) }
                            .buttonStyle(ElderButtonStyle(quiet: goesOn)).accessibilityIdentifier("elder-next")
                        if !early, !goesOn, plan.full <= plan.minutes {
                            ElderShareButton(surface: .friend)
                        }
                    }
                }
                .task {
                    // 終わりの鐘の余韻を待ってから話す。
                    if !early { try? await Task.sleep(nanoseconds: 4_000_000_000) }
                    if !Task.isCancelled { ElderVoice.shared.say(endLine) }
                }
            } else {
                ElderStage(scene: scene, face: "blink", text: sitting.lineID.map(ElderScript.text) ?? ui("t." + plan.kind),
                           note: sitting.lineID == nil ? "\(plan.minutes) \(ui("minutes"))" : nil,
                           deep: true, ring: sitting.elapsed / sitting.total, speaker: false,
                           joy: sitting.phase == .running ? ElderJoy(drops: false) : nil) {
                    VStack(spacing: AstryxTokens.space.s2) {
                        Text(remaining)
                            .font(ElderFont.label.monospacedDigit())
                            .foregroundStyle(ElderInk.soft)
                            .accessibilityIdentifier("elder-sit-left")
                        HStack(spacing: AstryxTokens.space.s2) {
                            Button(ui(sitting.paused ? "goon" : "pauseit")) { sitting.paused ? sitting.resume() : sitting.pause() }
                                .accessibilityIdentifier("elder-sit-pause")
                            Button(ui("stop")) {
                                early = true
                                count(sitting.stop())
                                ElderVoice.shared.bell()
                            }
                            .accessibilityIdentifier("elder-sit-stop")
                        }
                        .buttonStyle(ElderButtonStyle(quiet: true))
                    }
                }
            }
        }
        .task { await sitting.begin() }
        .onChange(of: sitting.phase) { phase in
            if phase == .finished, !early { count(plan.minutes * 60) }
        }
        .onDisappear {
            if sitting.phase == .running { count(sitting.stop()) }
            ElderVoice.shared.hush()
        }
    }

    private var remaining: String {
        let left = max(0, Int((sitting.total - sitting.elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    private func count(_ seconds: Int) {
        guard !counted else { return }
        counted = true
        record.sat(seconds: seconds)
        if seconds >= 30 { ElderRecord.practised(plan.kind == "walk" ? .walk : .sit, seconds: seconds) }
    }
}

/// 今日の善いこと。長老が一つ選んで渡す。
struct ElderDeedView: View {
    @ObservedObject var record: ElderRecord
    let onDone: (_ dropped: Bool) -> Void
    @State private var skip = 0
    @State private var answer: String?

    private var week: [String] { ElderPath.week(ending: ElderRecord.dayKey()) }

    var body: some View {
        if let answer {
            ElderTalk(ids: [answer], button: ui("next"), onDone: { onDone(answer == "deed.done") },
                      joy: answer == "deed.done" ? ElderJoy(tile: 2) : nil)
        } else if let deed = ElderPath.deed(record.memory, week: week, skip: skip, lines: ElderScript.lines) {
            ElderStage(face: ElderScript.lines[deed.id]?.face ?? "happy", text: ElderScript.text(deed.id), tag: ui("g." + deed.kind)) {
                VStack(spacing: AstryxTokens.space.s3) {
                    HStack(spacing: AstryxTokens.space.s2) {
                        Button(ui("done")) {
                            let key = ElderRecord.dayKey()
                            record.remember {
                                $0.deeds[key, default: []].append(deed.kind)
                                $0.deedTurn += 1
                            }
                            record.practice { $0.deeds = min(999, ($0.deeds ?? 0) + 1) }
                            ElderRecord.practised(.deed)
                            ElderVoice.shared.bell()
                            answer = "deed.done"
                        }
                        .buttonStyle(ElderButtonStyle())
                        .accessibilityIdentifier("elder-deed-done")
                        Button(ui("another")) { skip += 1 }
                            .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-deed-another")
                    }
                    Button(ui("later")) { answer = "deed.later" }
                        .buttonStyle(ElderButtonStyle(faint: true)).accessibilityIdentifier("elder-deed-later")
                }
            }
            .task(id: deed.id) { ElderVoice.shared.say(deed.id) }
        }
    }
}

/// 五つの鏡。裁かない。難しかった戒は、翌日の戒になる。
struct ElderMirrorView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var index = -1
    @State private var reply: String?
    @State private var hard: [String] = []

    private var name: String { ElderPath.precepts[min(max(index, 0), 4)] }

    var body: some View {
        if index < 0 {
            ElderTalk(ids: ["mirror.open"], button: ui("look"), onDone: { index = 0 }, flows: true)
        } else if index >= ElderPath.precepts.count {
            ElderTalk(ids: [hard.isEmpty ? "mirror.all" : "mirror.some"], button: ui("next"), onDone: onDone,
                      joy: ElderJoy(tile: 3), steps: ElderPath.precepts.count)
                .onAppear { ElderVoice.shared.bell() }
        } else if let reply {
            ElderTalk(ids: [reply], button: ui("next"), onDone: {
                self.reply = nil
                index += 1
            }, flows: true, steps: index + 1)
            .id(reply)
        } else {
            let id = "mirror.\(name).ask"
            ElderStage(face: "happy", text: ElderScript.text(id), note: name == "cloud" ? ui("medicine") : ui("s." + name), steps: index) {
                HStack(spacing: AstryxTokens.space.s2) {
                    Button(ui("kept")) { answer(kept: true) }
                        .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-mirror-kept")
                    Button(ui("hard")) { answer(kept: false) }
                        .buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-mirror-hard")
                }
            }
            .id(id)
            .task(id: id) { ElderVoice.shared.say(id) }
        }
    }

    private func answer(kept: Bool) {
        let current = index, key = name
        record.practice { $0.precepts[current] = kept }
        if !kept { hard.append(key) }
        reply = "mirror.\(key)." + (kept ? "kept" : "hard")
        if kept { ElderVoice.shared.drop() }
        if current == ElderPath.precepts.count - 1 {
            record.remember { $0.hardPrecept = hard.first }
            ElderRecord.practised(.mirror)
            V13Analytics.answered("precepts_kept", String(ElderPath.precepts.count - hard.count))
        }
    }
}

/// 水がめ。つづいた日が一滴ずつたまる。休んだ日は休みの札が守る。札で足りない時も、三日までのあいだなら、同じ日の三種類の修行でつながる。修行した日の合計は残る。
struct ElderJarView: View {
    @ObservedObject var record: ElderRecord
    let dropping: Bool
    let onDone: () -> Void
    @State private var landed = false
    @Environment(\.scenePhase) private var scenePhase
    @State private var firstDropDay: String?
    /// 七日のお祝いの間。`lit` は、ひとつずつ灯していく数。
    @State private var glad = false
    @State private var lit: Int?
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private var progress: PracticeProgress { record.progress }
    private var practisedToday: Bool { progress.practice.doneToday }
    /// 今日はじめての一滴だけが落ちる。二度目の修行で水は増えない。
    private var line: String? { ElderPath.jarLine(row: row, today: practisedToday, mending: progress.mend != nil) }

    private var row: Int { progress.practice.current }
    /// 七つの点。七日続くと、また一つ目から灯る。
    private var week: Int { row == 0 ? 0 : (row - 1) % 7 + 1 }
    /// 今日の一滴になった修行。
    private var today: String {
        let day = record.day
        return [((day.aware ?? 0) > 0, L10n.t6(ko: "알아차림", ja: "気づき", en: "Noticing", es: "Notar", fr: "Remarquer", de: "Bemerken", ptBR: "Notar")),
                ((day.minutes ?? 0) > 0, L10n.t6(ko: "명상", ja: "瞑想", en: "Sitting", es: "Sentada", fr: "Assise", de: "Sitzen", ptBR: "Sentar")),
                ((day.deeds ?? 0) > 0, L10n.t6(ko: "선행", ja: "善行", en: "Good deed", es: "Buena acción", fr: "Bonne action", de: "Gute Tat", ptBR: "Boa ação")),
                (!day.precepts.isEmpty, L10n.t6(ko: "오계", ja: "五戒", en: "Precepts", es: "Preceptos", fr: "Préceptes", de: "Vorsätze", ptBR: "Preceitos"))]
            .filter { $0.0 }.map { $0.1 }.joined(separator: L10n.lang == "ja" ? "、" : ", ")
    }

    /// 日数の札。最初の一滴のあとと、目標に届いた時だけ。つなぎ直す案内とは重ねない。七日のお祝いの日は、たずねるのを次に回す。
    private var asksGoal: Bool {
        progress.mend == nil && !(glad && record.memory.goal == nil) && (landed || !dropping) && ElderPath.asksGoal(record.memory, row: row)
    }

    private var goalDetail: String {
        if ElderPath.goalChoices(row: row).isEmpty {
            return L10n.t6(ko: "이제부터는 세지 않아도 걸을 수 있단다.", ja: "ここからは、数えなくても歩けるよ。", en: "From here you can walk without counting.", es: "Desde aquí puedes caminar sin contar.",
                           fr: "À partir d’ici, tu peux marcher sans compter.", de: "Ab hier kannst du gehen, ohne zu zählen.", ptBR: "Daqui em diante, dá para caminhar sem contar.")
        }
        if record.memory.goal == nil, firstDrop {
            return L10n.t6(ko: "내일도 수행하면 두 번째 한 방울. 쉬어도 쉼표 두 장까지는 지켜 준단다. 정하지 않아도 돼.", ja: "明日も修行すれば、二滴目。休んでも、札が二枚まで守るよ。決めなくても、いい。",
                           en: "Practise tomorrow for a second drop. If you rest, two passes cover you. You don’t have to choose.",
                           es: "Practica mañana y caerá la segunda gota. Si descansas, dos pases te cubren. No hace falta elegir.",
                           fr: "Pratique demain pour une deuxième goutte. Si tu te reposes, deux pauses te couvrent. Tu n’es pas obligé de choisir.",
                           de: "Übe morgen für den zweiten Tropfen. Wenn du ruhst, tragen dich zwei Ruhekarten. Du musst nichts wählen.",
                           ptBR: "Pratique amanhã para a segunda gota. Se descansar, dois passes cobrem você. Não precisa escolher.")
        }
        if record.memory.goal == nil {
            return L10n.t6(ko: "정하지 않아도 돼.", ja: "決めなくても、いい。", en: "You don’t have to choose.", es: "No hace falta elegir.",
                           fr: "Tu n’es pas obligé de choisir.", de: "Du musst nichts wählen.", ptBR: "Não precisa escolher.")
        }
        return L10n.t6(ko: "다음은 어디까지 걸을까? 정하지 않아도 돼.", ja: "次は、どこまで歩こうか。決めなくても、いい。", en: "How far next? You don’t have to choose.", es: "¿Hasta dónde ahora? No hace falta elegir.",
                       fr: "Jusqu’où maintenant ? Tu n’es pas obligé de choisir.", de: "Wie weit als Nächstes? Du musst nichts wählen.", ptBR: "Até onde agora? Não precisa escolher.")
    }

    /// 最初の一滴の日。明日どうなるかを、日数の札の中で言う。
    private var firstDrop: Bool { progress.firstDropToday }

    /// 札が守った日のことを言う。日数や目標の話とは重ねない。
    private var restCard: (title: String, detail: String)? {
        let off = progress.practice.rested
        guard off > 0, progress.mend == nil, !asksGoal else { return nil }
        let title = L10n.t6(ko: "쉼표 \(progress.practice.passes)장 남음", ja: "休みの札　あと\(progress.practice.passes)枚", en: "Rest passes left: \(progress.practice.passes)", es: "Pases de descanso: \(progress.practice.passes)",
                            fr: "Pauses restantes : \(progress.practice.passes)", de: "Ruhekarten übrig: \(progress.practice.passes)", ptBR: "Passes de descanso: \(progress.practice.passes)")
        let one = L10n.t6(ko: "어제는 쉼표가 지켜 주었단다. 쉬는 것도 수행이야.", ja: "昨日は、札が守ってくれた。休むのも、修行のうちだよ。", en: "A pass covered yesterday. Rest is part of practice too.",
                          es: "Un pase cubrió el día de ayer. Descansar también es practicar.", fr: "Une pause a couvert hier. Se reposer, c’est aussi pratiquer.",
                          de: "Eine Ruhekarte hat gestern getragen. Auch Ruhen gehört zum Üben.", ptBR: "Um passe cobriu o dia de ontem. Descansar também é praticar.")
        let two = L10n.t6(ko: "쉬었던 이틀을 쉼표가 지켜 주었단다. 쉬는 것도 수행이야.", ja: "休んだ二日を、札が守ってくれた。休むのも、修行のうちだよ。", en: "Two passes covered your two days off. Rest is part of practice too.",
                          es: "Dos pases cubrieron tus dos días de descanso. Descansar también es practicar.", fr: "Deux pauses ont couvert tes deux jours. Se reposer, c’est aussi pratiquer.",
                          de: "Zwei Ruhekarten haben deine zwei Tage getragen. Auch Ruhen gehört zum Üben.", ptBR: "Dois passes cobriram os seus dois dias. Descansar também é praticar.")
        return (title, off == 1 ? one : two)
    }

    @ViewBuilder private var goalCard: some View {
        ElderCard(title: goalTitle, detail: goalDetail, lit: record.memory.goal != nil)
            .accessibilityIdentifier("elder-goal")
        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: AstryxTokens.space.s3) {
            ForEach(ElderPath.goalChoices(row: row), id: \.self) { days in
                Button(dayCount(days)) {
                    record.remember { $0.choose(goal: days) }
                    ElderVoice.shared.bell()
                }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("elder-goal-\(days)")
            }
        }
    }

    private var goalTitle: String {
        guard let days = record.memory.goal else {
            return L10n.t6(ko: "며칠 동안 걸어 볼까?", ja: "何日、つづけてみようか", en: "How many days shall we walk?", es: "¿Cuántos días caminamos?",
                           fr: "Combien de jours allons-nous marcher ?", de: "Wie viele Tage gehen wir?", ptBR: "Quantos dias vamos caminhar?")
        }
        return L10n.t6(ko: "\(days)일을 이어 왔구나. 기쁘단다.", ja: "\(days)日、つづいたね。うれしいよ。", en: "\(days) days in a row. I am glad.", es: "\(days) días seguidos. Me alegro.",
                       fr: "\(days) jours de suite. Je m’en réjouis.", de: "\(days) Tage in Folge. Das freut mich.", ptBR: "\(days) dias seguidos. Fico feliz.")
    }

    private func mendTitle(_ days: Int) -> String {
        L10n.t6(ko: "지난 \(days)일과 다시 이어질 수 있단다", ja: "前の\(days)日と、つながる道があるよ", en: "Your \(days) days can still join up",
                es: "Tus \(days) días aún pueden unirse", fr: "Tes \(days) jours peuvent encore se rejoindre",
                de: "Deine \(days) Tage können sich noch verbinden", ptBR: "Seus \(days) dias ainda podem se unir")
    }
    private var mendDetail: String {
        L10n.t6(ko: "알아차림, 명상, 선행, 오계. 오늘 세 가지를 하면 이어진단다. 하지 않아도 괜찮아.", ja: "気づき、瞑想、善行、五戒。今日、三つするとつながる。しなくても、いい。",
                en: "Noticing, sitting, a good deed, the precepts. Any three today will join them. It is fine not to.",
                es: "Notar, sentarte, una buena acción, los preceptos. Tres hoy los unen. También está bien no hacerlo.",
                fr: "Remarquer, t’asseoir, une bonne action, les préceptes. Trois aujourd’hui les relient. Ne pas le faire est bien aussi.",
                de: "Bemerken, sitzen, eine gute Tat, die Vorsätze. Drei davon heute verbinden sie. Es ist auch gut, es zu lassen.",
                ptBR: "Notar, sentar, uma boa ação, os preceitos. Três hoje os unem. Também está tudo bem não fazer.")
    }

    var body: some View {
        let days = progress.practiceDays
        let shown = lit ?? (dropping && !landed ? max(0, row - 1) : row)
        let rest = restCard
        let jar = ElderPath.jar(days: shown)
        ElderPanel(title: ui("jar"), text: ElderScript.text(line)) {
            HStack(alignment: .bottom, spacing: AstryxTokens.space.s3) {
                if glad {
                    Image(landed ? "v13-excited" : "v13-happy").resizable().scaledToFit().frame(width: 132, height: 132)
                        .modifier(ElderPop(value: landed)).accessibilityHidden(true)
                }
                ElderJarArt(fill: jar.fill, falling: dropping && !landed && lit == nil)
                    // 札が一枚ふえる日は、長老の言葉が隠れないよう、絵を小さくする。最初の一滴の日は、札の文が長い。
                    // ほかの日も、「友だちに見せる」ボタンの分だけ場所が狭い。
                    .frame(maxWidth: progress.mend != nil || asksGoal || glad ? (firstDrop ? 100 : 140) : 130 + CGFloat(min(jar.size, 6)) * 10)
            }
            VStack(spacing: AstryxTokens.space.s0) {
                Text("\(shown)").font(ElderFont.huge).elderThick(1.3).modifier(ElderPop(value: landed))
                Text(shown == 1 ? ui("inrow.one") : ui("inrow")).font(ElderFont.count).elderThick()
            }
            .accessibilityElement(children: .combine)
            ElderSteps(done: lit ?? (dropping && !landed ? week - 1 : week), all: 7, numbers: true, next: firstDrop ? 2 : nil)
                .accessibilityIdentifier(dropping && !landed ? "elder-jar-dropping" : "elder-jar-steps")
            Text(L10n.t6(ko: "매일 첫 수행을 마치면 한 방울이 쌓여요. 이레 동안 하루도 빠짐없이 해 보세요.",
                         ja: "その日の最初の修行で一滴。七日続けてみよう。",
                         en: "Your first practice each day adds one drop. Try it for seven days in a row.",
                         es: "La primera práctica de cada día suma una gota. Prueba siete días seguidos.",
                         fr: "La première pratique du jour ajoute une goutte. Essaie sept jours de suite.",
                         de: "Die erste Übung am Tag bringt einen Tropfen. Versuch es sieben Tage in Folge.",
                         ptBR: "A primeira prática do dia acrescenta uma gota. Tente por sete dias seguidos."))
                .font(ElderFont.label).multilineTextAlignment(.center)
            Text("\(ui("days")) \(days)")
                .font(ElderFont.label.monospacedDigit())
                .accessibilityLabel("\(ui("days")) \(days)")
                .accessibilityIdentifier("elder-jar-days")
            if asksGoal {
                goalCard
            } else if let goal = record.memory.goal {
                Text(L10n.t6(ko: "목표 \(shown) / \(goal)일", ja: "目標 \(shown) / \(goal)日", en: "Goal \(shown) / \(goal) days", es: "Meta \(shown) / \(goal) días",
                             fr: "Objectif \(shown) / \(goal) jours", de: "Ziel \(shown) / \(goal) Tage", ptBR: "Meta \(shown) / \(goal) dias"))
                    .font(ElderFont.small.monospacedDigit()).foregroundStyle(ElderInk.soft)
                    .accessibilityIdentifier("elder-jar-goal")
            }
            if let mend = progress.mend {
                VStack(spacing: AstryxTokens.space.s2) {
                    ElderCard(title: mendTitle(mend.days), detail: mendDetail)
                    ElderSteps(done: mend.done, all: PracticeProgress.mendKinds)
                }
                .accessibilityElement(children: .combine)
                .accessibilityIdentifier("elder-jar-mend")
            }
            if let rest {
                ElderCard(title: rest.title, detail: rest.detail).accessibilityIdentifier("elder-jar-rest")
            }
            if glad, landed, !asksGoal {
                ElderCard(title: L10n.t6(ko: "이레를 이어 왔구나.", ja: "七日、つづいたね。", en: "Seven days in a row.", es: "Siete días seguidos.", fr: "Sept jours de suite.", de: "Sieben Tage in Folge.", ptBR: "Sete dias seguidos."),
                          detail: L10n.t6(ko: "물독이 가득 찼구나.", ja: "水がめが、いっぱいになったよ。", en: "Your jar is full.", es: "Tu cántaro está lleno.", fr: "Ta jarre est pleine.", de: "Dein Krug ist voll.", ptBR: "O seu jarro está cheio."), lit: true)
                    .accessibilityIdentifier("elder-jar-seven")
            }
            if !today.isEmpty, !asksGoal, !glad {
                ElderCard(title: L10n.t6(ko: "오늘의 한 방울", ja: "今日の一滴", en: "Today’s drop", es: "La gota de hoy", fr: "La goutte du jour", de: "Der Tropfen von heute", ptBR: "A gota de hoje"),
                          detail: today, lit: true)
            }
            // 案内が出る日は、棚卸しを休む。長老の言葉が、ボタンの下に隠れないように。
            if progress.mend == nil, !asksGoal, rest == nil, !glad { shelf }
        } footer: {
            Button(ui("next")) {
                firstDropDay = nil
                if asksGoal { record.remember { $0.leaveGoal(row: row) } }
                onDone()
            }
            .buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
            if days > 0, landed || !dropping, glad || (!asksGoal && progress.mend == nil) {
                ElderShareButton(surface: glad ? .seven : .jar, days: glad ? row : days, fill: ElderPath.jar(days: row).fill)
            } else if days == 0, !dropping, !asksGoal, progress.mend == nil {
                ElderShareButton(surface: .friend)
            }
        }
        .overlay { if dropping, landed { ElderJoy() } }
        .onAppear {
            guard dropping, !landed, ElderPath.celebrates(record.memory, row: row, today: practisedToday) else { return }
            glad = true
            if !reduceMotion { lit = 0 }
        }
        .task {
            // 七日目は、一から六まで順に灯してから、七つ目の一滴を落とす。
            for step in 1...6 where lit != nil {
                try? await Task.sleep(nanoseconds: 330_000_000)
                guard !Task.isCancelled else { return }
                lit = step
            }
            lit = nil
            // しずくが落ち、数がふえて鐘が鳴ってから、長老が話す。
            if dropping {
                if !landed, scenePhase == .active { firstDropDay = ElderRecord.dayKey() }
                try? await Task.sleep(nanoseconds: 700_000_000)
                guard !Task.isCancelled else { return }
                withAnimation { landed = true }
                if glad { record.remember { $0.sevenSeen = true } }
                ElderVoice.shared.drop()
                try? await Task.sleep(nanoseconds: 900_000_000)
                guard !Task.isCancelled else { return }
                ElderVoice.shared.bell()
                try? await Task.sleep(nanoseconds: 900_000_000)
                guard !Task.isCancelled else { return }
            }
            if let line { ElderVoice.shared.say(line) }
        }
        .task(id: landed) {
            guard landed, firstDropDay != nil else { return }
            try? await Task.sleep(nanoseconds: 3_000_000_000)
            guard !Task.isCancelled, scenePhase == .active,
                  ReviewPromptPolicy.isJarMoment(firstDropDay: firstDropDay, today: ElderRecord.dayKey(),
                                                 practiceDays: record.progress.practiceDays, hardDay: record.memory.hardDay)
            else { return }
            firstDropDay = nil
            ReviewPromptCoordinator.shared.requestReviewIfAppropriate()
        }
        .onChange(of: scenePhase) { phase in
            if phase != .active { firstDropDay = nil }
        }
        .onDisappear {
            firstDropDay = nil
            ElderVoice.shared.hush()
        }
    }

    /// 善いことの棚卸し。今週、どの種類をいくつ行ったか。
    private var shelf: some View {
        let done = ElderPath.week(ending: ElderRecord.dayKey()).flatMap { record.memory.deeds[$0] ?? [] }
        return VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
            Text(ui("week")).font(ElderFont.small).foregroundStyle(ElderInk.soft)
            ForEach(ElderPath.deedKinds, id: \.self) { kind in
                let count = done.filter { $0 == kind }.count
                HStack(spacing: AstryxTokens.space.s3) {
                    Text(ui("g." + kind)).frame(maxWidth: .infinity, alignment: .leading)
                    ElderSteps(done: min(count, 7), all: 7).frame(maxWidth: .infinity)
                    Text("\(count)").monospacedDigit()
                }
                .font(ElderFont.label)
                .foregroundStyle(ElderInk.words)
                .accessibilityElement(children: .combine)
            }
        }
    }
}

/// いま、つらい。教えより先に、安全をたずねる。売り物は出さない。
struct ElderHardView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void
    @State private var safe: Bool?

    var body: some View {
        Group {
            switch safe {
            case nil:
                ElderStage(face: "sad", text: ElderScript.text("hard.ask")) {
                    HStack(spacing: AstryxTokens.space.s2) {
                        Button(ui("safe")) {
                            record.notice()
                            safe = true
                        }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-hard-safe")
                        Button(ui("help")) { safe = false }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-hard-help")
                    }
                }
                .task { ElderVoice.shared.say("hard.ask") }
            case true?:
                ElderStage(face: "blink", text: ElderScript.text("hard.safe"), deep: true, joy: ElderJoy(tile: 0)) {
                    VStack(spacing: AstryxTokens.space.s3) {
                        Button(ui("help")) { safe = false }.buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("elder-hard-help")
                        Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
                    }
                }
                .task { ElderVoice.shared.say("hard.safe") }
            case false?:
                ElderPanel(title: ElderScript.text("hard.help")) {
                    CrisisSupportCard()
                } footer: {
                    Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
                }
                .task { ElderVoice.shared.say("hard.help") }
            }
        }
        .onAppear { record.remember { $0.hardDay = ElderRecord.dayKey() } }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

/// 長老が覚えたこと。何を覚え、それで何を変えるかを見せる。一つずつ消せる。
struct ElderLearnedView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void

    private struct Row: Identifiable {
        let id: String
        let title, value, change: String
        let forget: (inout ElderMemory) -> Void
    }

    private var rows: [Row] {
        let memory = record.memory
        var rows: [Row] = []
        if let worry = memory.worry {
            rows.append(Row(id: "worry", title: ui("k.first"), value: ui("w." + worry), change: ui("m." + worry)) { $0.worry = nil })
        }
        if let level = memory.level {
            rows.append(Row(id: "level", title: ui("k.level"), value: ui("l." + level), change: ui("m.level")) { $0.level = nil })
        }
        if let place = memory.place {
            rows.append(Row(id: "place", title: ui("k.place"), value: ui("p." + place), change: ui("m.place")) { $0.place = nil })
        }
        if let hard = memory.hardPrecept {
            rows.append(Row(id: "hard", title: ui("k.hard"), value: ui("s." + hard), change: ui("m.hard")) { $0.hardPrecept = nil })
        }
        if let last = memory.noticed.last {
            rows.append(Row(id: "bell", title: ui("k.bell"), value: ElderPath.clock(last), change: ui("m.bell")) {
                $0.noticed = []
                $0.bells = [:]
                $0.resting = nil
            })
        }
        if let practised = memory.practised {
            rows.append(Row(id: "seat", title: ui("k.seat"), value: ElderPath.clock(practised.minute), change: ui("m.bell")) { $0.practised = nil })
        }
        return rows
    }

    var body: some View {
        ElderPanel(title: ui("learned"), text: ElderScript.text("learn.end")) {
            ForEach(rows) { row in
                HStack(spacing: AstryxTokens.space.s2) {
                    ElderCard(title: row.title + "  " + row.value, detail: row.change)
                    Button(ui("forget")) { record.remember(row.forget) }
                        .font(ElderFont.small)
                        .foregroundStyle(ElderInk.soft)
                        .frame(minWidth: AstryxTokens.size.touch, minHeight: AstryxTokens.size.touch)
                        .contentShape(Rectangle())
                        .accessibilityLabel("\(ui("forget")) \(row.title)")
                        .accessibilityIdentifier("elder-forget-\(row.id)")
                }
            }
        } footer: {
            Button(ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-close")
        }
        .task { ElderVoice.shared.say("learn.end") }
        .onDisappear { ElderVoice.shared.hush() }
    }
}
