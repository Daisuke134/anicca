import SwiftUI

extension PracticeProgress {
    init(days: [String: PracticeLog.Day], today: String) {
        self.init(entries: days.mapValues {
            Entry(precepts: $0.precepts, deeds: $0.deeds, minutes: $0.minutes, aware: $0.aware)
        }, today: today)
    }
}

/// 長老からの声かけ。昼は「いま、気づいていますか」、夜は五戒・善行・瞑想の振り返り。
/// 答えは端末の PracticeLog に残し、数だけをサーバーDBへも記録する（PracticeSync）。会話としては送らない。
enum PracticeCheckIn {
    enum Kind: String { case aware, review }

    static func due(hour: Int, day: PracticeLog.Day) -> Kind? {
        switch hour {
        case 5..<17:
            return (day.aware ?? 0) == 0 ? .aware : nil
        case 17..<24:
            let answered = (0..<5).allSatisfy { day.precepts[$0] != nil } && day.deeds != nil && day.minutes != nil
            return answered ? nil : .review
        default:
            return nil   // 日付が変わった後は、どちらの日の記録か分からなくなるので聞かない
        }
    }

    static func adding(_ minutes: Int, to current: Int?) -> Int { min(1440, max(0, current ?? 0) + minutes) }
}

enum PracticeCopy {
    static var allKept: String {
        L10n.t6(ko: "다섯 가지 모두 지켰어요", ja: "五つとも守れた", en: "I kept all five", es: "Seguí los cinco", fr: "J’ai suivi les cinq", de: "Alle fünf eingehalten", ptBR: "Segui os cinco")
    }
    static var awareCount: String {
        L10n.t6(ko: "알아차림으로 돌아온 횟수 (회)", ja: "気づきに戻った（回）", en: "Moments of awareness", es: "Momentos de atención", fr: "Moments d’attention", de: "Achtsame Momente", ptBR: "Momentos de atenção")
    }

    static func name(_ kind: PracticeProgress.Kind) -> String {
        switch kind {
        case .aware: return L10n.t6(ko: "알아차림", ja: "気づき", en: "Awareness", es: "Atención", fr: "Attention", de: "Achtsamkeit", ptBR: "Atenção")
        case .precepts: return L10n.t6(ko: "오계", ja: "五戒", en: "Precepts", es: "Preceptos", fr: "Préceptes", de: "Regeln", ptBR: "Preceitos")
        case .deeds: return L10n.t6(ko: "선행", ja: "善行", en: "Kind acts", es: "Buenas acciones", fr: "Bonnes actions", de: "Gute Taten", ptBR: "Boas ações")
        case .meditation: return L10n.t6(ko: "명상", ja: "瞑想", en: "Meditation", es: "Meditación", fr: "Méditation", de: "Meditation", ptBR: "Meditação")
        }
    }

    static func icon(_ kind: PracticeProgress.Kind) -> String {
        switch kind {
        case .aware: return "eye"
        case .precepts: return "hand.raised"
        case .deeds: return "heart"
        case .meditation: return "leaf"
        }
    }

    static func days(_ count: Int) -> String {
        L10n.t6(ko: "\(count)일 연속", ja: "\(count)日連続", en: count == 1 ? "1 day in a row" : "\(count) days in a row",
                es: count == 1 ? "1 día seguido" : "\(count) días seguidos", fr: count == 1 ? "1 jour de suite" : "\(count) jours de suite",
                de: count == 1 ? "1 Tag in Folge" : "\(count) Tage in Folge", ptBR: count == 1 ? "1 dia seguido" : "\(count) dias seguidos")
    }

    /// 途切れた日を責めない。続いていない時は「今日から」とだけ言う。
    static func status(_ streak: PracticeProgress.Streak) -> String {
        streak.current > 0 ? days(streak.current)
            : L10n.t6(ko: "오늘부터", ja: "今日から", en: "Start today", es: "Empieza hoy", fr: "Dès aujourd’hui", de: "Ab heute", ptBR: "Comece hoje")
    }
}

/// チャットの上にいつも見える、4つの連続日数。押すと振り返りを開く。
struct PracticeStreakStrip: View {
    let streaks: [PracticeProgress.Kind: PracticeProgress.Streak]
    let onOpen: () -> Void

    var body: some View {
        Button(action: onOpen) {
            HStack(spacing: 0) {
                ForEach(PracticeProgress.Kind.allCases, id: \.self) { kind in
                    let streak = streaks[kind]
                    let done = streak?.doneToday == true
                    HStack(spacing: AstryxTokens.space.s1) {
                        Image(systemName: PracticeCopy.icon(kind) + (done ? ".fill" : ""))
                        Text("\(streak?.current ?? 0)").monospacedDigit()
                    }
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(done ? Theme.green : Color.secondary)
                    .frame(maxWidth: .infinity, minHeight: 44)
                }
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .padding(.horizontal, AstryxTokens.space.s4)
        .accessibilityElement(children: .ignore)
        .accessibilityAddTraits(.isButton)
        .accessibilityLabel(PracticeProgress.Kind.allCases.map { kind in
            PracticeCopy.name(kind) + " " + (streaks[kind].map(PracticeCopy.status) ?? "")
        }.joined(separator: ", "))
        .accessibilityIdentifier("v13-streak-strip")
    }
}

/// 振り返りの先頭に置く一覧。1行が1つの実践、点が直近7日（右端が今日）。
struct PracticeStreakBoard: View {
    let streaks: [PracticeProgress.Kind: PracticeProgress.Streak]

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            ForEach(PracticeProgress.Kind.allCases, id: \.self) { kind in
                if let streak = streaks[kind] {
                    VStack(alignment: .leading, spacing: AstryxTokens.space.s1_5) {
                        HStack {
                            Label(PracticeCopy.name(kind), systemImage: PracticeCopy.icon(kind))
                                .font(.subheadline.weight(.semibold))
                            Spacer(minLength: 8)
                            Text(PracticeCopy.status(streak))
                                .font(.subheadline.weight(.bold).monospacedDigit())
                                .foregroundStyle(streak.current > 0 ? Theme.green : Color.secondary)
                        }
                        HStack(spacing: AstryxTokens.space.s1_5) {
                            ForEach(streak.week.indices, id: \.self) { index in
                                Capsule()
                                    .fill(streak.week[index] ? Theme.greenBright : Theme.edge)
                                    .frame(height: 8)
                            }
                        }
                    }
                    .accessibilityElement(children: .ignore)
                    .accessibilityLabel(PracticeCopy.name(kind))
                    .accessibilityValue(PracticeCopy.status(streak))
                }
            }
        }
        .padding(AstryxTokens.space.s4)
        .background(Theme.card, in: RoundedRectangle(cornerRadius: AstryxTokens.radius.container))
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("v13-streak-board")
    }
}

struct PracticeCheckInCard: View {
    let kind: PracticeCheckIn.Kind
    let day: PracticeLog.Day
    let streaks: [PracticeProgress.Kind: PracticeProgress.Streak]
    let record: ((inout PracticeLog.Day) -> Void) -> Void
    let onDetails: () -> Void
    let onClose: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            switch kind {
            case .aware: aware
            case .review: review
            }
        }
        .foregroundStyle(Theme.ink)
        .padding(AstryxTokens.space.s3)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: AstryxTokens.radius.container))
        .overlay(RoundedRectangle(cornerRadius: AstryxTokens.radius.container).stroke(Theme.edge, lineWidth: 1))
        .environment(\.colorScheme, .light)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("v13-checkin-\(kind.rawValue)")
    }

    private func title(_ text: String) -> some View {
        HStack(alignment: .top) {
            Text(text).font(.headline).fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 8)
            Button(action: onClose) {
                Image(systemName: "xmark").font(.caption.bold()).foregroundStyle(Theme.grey)
                    .frame(width: 44, height: 44).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel(L10n.t6(ko: "닫기", ja: "閉じる", en: "Close", es: "Cerrar", fr: "Fermer", de: "Schließen", ptBR: "Fechar"))
            .accessibilityIdentifier("v13-checkin-close")
        }
    }

    @ViewBuilder private var aware: some View {
        if (day.aware ?? 0) == 0 {
            title(L10n.t6(ko: "지금, 알아차리고 있나요?", ja: "いま、気づいていますか。", en: "Are you aware right now?", es: "¿Estás presente ahora?",
                          fr: "Es-tu présent, là ?", de: "Bist du gerade achtsam?", ptBR: "Você está presente agora?"))
            Text(L10n.t6(ko: "발바닥, 숨, 어깨. 그중 하나라도 느끼면 이미 돌아온 거예요.", ja: "足の裏、息、肩。どれか一つ感じたら、もう戻れています。",
                         en: "Feet, breath, shoulders. Feel any one of them and you are back.",
                         es: "Pies, respiración, hombros. Siente uno y ya has vuelto.",
                         fr: "Pieds, souffle, épaules. Sens l’un d’eux et te voilà de retour.",
                         de: "Füße, Atem, Schultern. Spür eines davon, und du bist zurück.",
                         ptBR: "Pés, respiração, ombros. Sinta um deles e você já voltou."))
                .font(.subheadline).fixedSize(horizontal: false, vertical: true)
            Button { record { $0.aware = ($0.aware ?? 0) + 1 } } label: {
                Text(L10n.t6(ko: "지금 알아차렸어요", ja: "いま、気づいた", en: "I’m aware now", es: "Ya estoy presente", fr: "Je suis présent",
                             de: "Jetzt bin ich da", ptBR: "Estou presente"))
            }
            .buttonStyle(ChunkyButtonStyle())
            .padding(.bottom, AstryxTokens.space.s1)
            .accessibilityIdentifier("v13-checkin-aware")
        } else {
            title(L10n.t6(ko: "잘 돌아왔어요.", ja: "おかえりなさい。", en: "Welcome back.", es: "Qué bueno que volviste.", fr: "Te revoilà.",
                          de: "Willkommen zurück.", ptBR: "Que bom que você voltou."))
            if let streak = streaks[.aware] { result(.aware, streak) }
        }
    }

    @ViewBuilder private var review: some View {
        title(L10n.t6(ko: "오늘을 함께 돌아봐요.", ja: "今日を一緒に振り返りましょう。", en: "Let’s look back on today.", es: "Repasemos el día de hoy.",
                      fr: "Revoyons cette journée.", de: "Schauen wir auf den Tag zurück.", ptBR: "Vamos rever o dia de hoje."))
        row(.precepts) {
            if (0..<5).allSatisfy({ day.precepts[$0] != nil }) {
                done
            } else {
                HStack(spacing: AstryxTokens.space.s2) {
                    // 「難しかった」と答えた戒は書きかえない。
                    pill(PracticeCopy.allKept, id: "kept") {
                        record { entry in for index in 0..<5 where entry.precepts[index] == nil { entry.precepts[index] = true } }
                    }
                    pill(L10n.t6(ko: "하나씩", ja: "一つずつ", en: "One by one", es: "Uno a uno", fr: "Un par un", de: "Einzeln", ptBR: "Um a um"),
                         id: "details", action: onDetails)
                }
            }
        }
        Divider()
        row(.deeds) {
            HStack(spacing: AstryxTokens.space.s2) {
                Text("\(day.deeds ?? 0)").font(.headline.monospacedDigit())
                pill("＋1", id: "deed") { record { $0.deeds = ($0.deeds ?? 0) + 1 } }
                if day.deeds == nil { pill(none, id: "deed-zero") { record { $0.deeds = 0 } } }
            }
        }
        Divider()
        row(.meditation) {
            HStack(spacing: AstryxTokens.space.s2) {
                Text(L10n.t6(ko: "\(day.minutes ?? 0)분", ja: "\(day.minutes ?? 0)分", en: "\(day.minutes ?? 0) min", es: "\(day.minutes ?? 0) min",
                             fr: "\(day.minutes ?? 0) min", de: "\(day.minutes ?? 0) Min.", ptBR: "\(day.minutes ?? 0) min"))
                    .font(.headline.monospacedDigit())
                ForEach([5, 15, 60], id: \.self) { minutes in
                    pill("＋\(minutes)", id: "minutes-\(minutes)") {
                        record { $0.minutes = PracticeCheckIn.adding(minutes, to: $0.minutes) }
                    }
                }
                if day.minutes == nil { pill(none, id: "minutes-zero") { record { $0.minutes = 0 } } }
            }
        }
        Button(action: onClose) {
            Text(L10n.t6(ko: "오늘은 여기까지", ja: "今日はここまで", en: "Done for today", es: "Listo por hoy", fr: "C’est tout pour ce soir",
                         de: "Fertig für heute", ptBR: "Por hoje é só"))
        }
        .buttonStyle(ChunkyButtonStyle())
        .padding(.bottom, AstryxTokens.space.s1)
        .accessibilityIdentifier("v13-checkin-done")
    }

    private var none: String {
        L10n.t6(ko: "없음", ja: "なし", en: "None", es: "Nada", fr: "Aucune", de: "Keine", ptBR: "Nenhuma")
    }

    private var done: some View {
        Label(L10n.t6(ko: "기록했어요", ja: "記録しました", en: "Saved", es: "Guardado", fr: "Enregistré", de: "Gespeichert", ptBR: "Salvo"),
              systemImage: "checkmark.circle.fill")
            .font(.subheadline).foregroundStyle(Theme.green)
    }

    private func row<Content: View>(_ kind: PracticeProgress.Kind, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s1_5) {
            HStack {
                Label(PracticeCopy.name(kind), systemImage: PracticeCopy.icon(kind)).font(.subheadline.weight(.semibold))
                Spacer(minLength: 8)
                if let streak = streaks[kind], streak.current > 0 {
                    Text(PracticeCopy.days(streak.current)).font(.caption.weight(.bold)).foregroundStyle(Theme.green)
                }
            }
            content()
        }
    }

    private func result(_ kind: PracticeProgress.Kind, _ streak: PracticeProgress.Streak) -> some View {
        Label(PracticeCopy.name(kind) + " " + PracticeCopy.status(streak), systemImage: PracticeCopy.icon(kind) + ".fill")
            .font(.subheadline.weight(.semibold)).foregroundStyle(Theme.green)
    }

    private func pill(_ text: String, id: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(text).font(.subheadline.weight(.semibold))
                .lineLimit(1).minimumScaleFactor(0.75)
                .padding(.horizontal, AstryxTokens.space.s3).frame(minWidth: 44, minHeight: 44)
                .background(Theme.blueSoft, in: Capsule())
        }
        .buttonStyle(PillButtonStyle())
        .accessibilityIdentifier("v13-checkin-\(id)")
    }
}
