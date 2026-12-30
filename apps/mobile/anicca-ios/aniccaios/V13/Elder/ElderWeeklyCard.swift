// astryx-exception-file: the weekly insight card is a fixed-size (360 x 640, rendered at 3x = 1080 x 1920) share image. Its proportions belong to the card; text, colors and spacing come from ElderFont, ElderInk and AstryxTokens.
import SwiftUI
import UIKit

/// 直近7日（今日を含む）の civil day だけで作る、週次の気づき。名前・答え・本文は入らない。
struct WeeklyInsight: Equatable {
    static let window = 7
    let startKey: String
    let endKey: String
    let practicedDays: Int
    let awareCount: Int
    let minutes: Int

    init(days: [String: PracticeLog.Day], today: String) {
        let keys = Self.dayKeys(ending: today)
        startKey = keys.first ?? today
        endKey = keys.last ?? today
        var practiced = 0
        var aware = 0
        var total = 0
        for key in keys {
            guard let day = days[key] else { continue }
            if Self.isPractice(day) { practiced += 1 }
            aware += max(0, day.aware ?? 0)
            if let value = day.minutes, (0...1440).contains(value) { total += value }
        }
        practicedDays = practiced
        awareCount = aware
        minutes = total
    }

    /// PracticeProgress と同じ数え方。記録のない日・ゼロだけの日は数えない。
    static func isPractice(_ day: PracticeLog.Day) -> Bool {
        if let value = day.minutes, (0...1440).contains(value), value > 0 { return true }
        if let value = day.deeds, value > 0 { return true }
        if let value = day.aware, value > 0 { return true }
        return day.precepts.keys.contains { (0..<5).contains($0) }
    }

    static func dayKeys(ending today: String) -> [String] {
        guard today.utf8.count == 10 else { return [] }
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        let formatter = DateFormatter()
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        formatter.isLenient = false
        guard let date = formatter.date(from: today), formatter.string(from: date) == today else { return [] }
        return (-(window - 1)...0).compactMap { delta in
            calendar.date(byAdding: .day, value: delta, to: date).map { formatter.string(from: $0) }
        }
    }
}

enum WeeklyCardSurface: String {
    case week = "weekly_card"
    case gift = "gift"
}

enum ElderWeeklyCardCopy {
    static func title(_ surface: WeeklyCardSurface) -> String {
        switch surface {
        case .week:
            return L10n.t6(ko: "이번 주의 깨달음", ja: "今週の気づき", en: "This week's noticing",
                           es: "Lo notado esta semana", fr: "Ce que tu as remarqué cette semaine",
                           de: "Was du diese Woche bemerkt hast", ptBR: "O que você notou esta semana")
        case .gift:
            return L10n.t6(ko: "7일의 고요를 선물해요", ja: "7日間の静けさを贈る", en: "Gift seven quiet days",
                           es: "Regala siete días de calma", fr: "Offre sept jours de calme",
                           de: "Schenke sieben stille Tage", ptBR: "Presenteie sete dias de calma")
        }
    }

    static func practicedCaption(_ count: Int) -> String {
        L10n.t6(ko: "\(count)일 머문 날", ja: "\(count)日、立ち止まった", en: count == 1 ? "\(count) day you paused" : "\(count) days you paused",
                es: count == 1 ? "\(count) día que paraste" : "\(count) días que paraste",
                fr: count == 1 ? "\(count) jour où tu t’es arrêté" : "\(count) jours où tu t’es arrêté",
                de: count == 1 ? "\(count) Tag, an dem du innehieltest" : "\(count) Tage, an denen du innehieltest",
                ptBR: count == 1 ? "\(count) dia em que parou" : "\(count) dias em que parou")
    }

    static func awareCaption(_ count: Int) -> String {
        L10n.t6(ko: "\(count)번 알아차림", ja: "\(count)回、気づいた", en: count == 1 ? "\(count) moment noticed" : "\(count) moments noticed",
                es: count == 1 ? "\(count) momento notado" : "\(count) momentos notados",
                fr: count == 1 ? "\(count) instant remarqué" : "\(count) instants remarqués",
                de: count == 1 ? "\(count) bemerkter Moment" : "\(count) bemerkte Momente",
                ptBR: count == 1 ? "\(count) momento notado" : "\(count) momentos notados")
    }

    static func minutesCaption(_ count: Int) -> String {
        L10n.t6(ko: "\(count)분 앉음", ja: "\(count)分、座った", en: count == 1 ? "\(count) minute sat" : "\(count) minutes sat",
                es: count == 1 ? "\(count) minuto sentado" : "\(count) minutos sentado",
                fr: count == 1 ? "\(count) minute assis" : "\(count) minutes assis",
                de: count == 1 ? "\(count) Minute gesessen" : "\(count) Minuten gesessen",
                ptBR: count == 1 ? "\(count) minuto sentado" : "\(count) minutos sentado")
    }

    static func sharePrompt(_ insight: WeeklyInsight, surface: WeeklyCardSurface) -> String {
        switch surface {
        case .week:
            return L10n.t6(ko: "이번 주 \(insight.practicedDays)일 멈춰 서서 \(insight.awareCount)번 알아차렸어. 괜찮으면 7일의 고요를 선물할게.",
                           ja: "今週、\(insight.practicedDays)日立ち止まり、\(insight.awareCount)回気づけたよ。よかったら7日間の静けさを贈るね。",
                           en: "This week I paused on \(insight.practicedDays) days and noticed \(insight.awareCount) times. If you like, I would gift you seven quiet days.",
                           es: "Esta semana paré \(insight.practicedDays) días y noté \(insight.awareCount) veces. Si quieres, te regalo siete días de calma.",
                           fr: "Cette semaine, je me suis arrêté \(insight.practicedDays) jours et j’ai remarqué \(insight.awareCount) fois. Si tu veux, je t’offre sept jours de calme.",
                           de: "Diese Woche hielt ich an \(insight.practicedDays) Tagen inne und bemerkte \(insight.awareCount) Mal. Wenn du magst, schenke ich dir sieben stille Tage.",
                           ptBR: "Nesta semana parei em \(insight.practicedDays) dias e notei \(insight.awareCount) vezes. Se quiser, presenteio você com sete dias de calma.")
        case .gift:
            return L10n.t6(ko: "괜찮으면 7일의 고요를 선물할게.", ja: "よかったら、7日間の静けさを贈るね。",
                           en: "If you like, I would gift you seven quiet days.", es: "Si quieres, te regalo siete días de calma.",
                           fr: "Si tu veux, je t’offre sept jours de calme.", de: "Wenn du magst, schenke ich dir sieben stille Tage.",
                           ptBR: "Se quiser, presenteio você com sete dias de calma.")
        }
    }

    static func shareText(_ insight: WeeklyInsight, code: String, surface: WeeklyCardSurface) -> String {
        let link = SanghaGift.shareLink(code: code)?.absoluteString ?? "https://aniccaai.com"
        return sharePrompt(insight, surface: surface) + "\n" + link
    }

    static func rowTitle(_ surface: WeeklyCardSurface) -> String {
        switch surface {
        case .week: return title(.week)
        case .gift: return "Sangha Gift"
        }
    }

    static func rowValue(_ surface: WeeklyCardSurface) -> String {
        switch surface {
        case .week:
            return L10n.t6(ko: "공유하기", ja: "共有する", en: "Share", es: "Compartir", fr: "Partager", de: "Teilen", ptBR: "Compartilhar")
        case .gift:
            return L10n.t6(ko: "7일의 고요", ja: "7日間の静けさ", en: "7 quiet days", es: "7 días de calma",
                           fr: "7 jours de calme", de: "7 stille Tage", ptBR: "7 dias de calma")
        }
    }

    static var sent: String {
        L10n.t6(ko: "보냈어요", ja: "送りました", en: "Sent", es: "Enviado", fr: "Envoyé", de: "Gesendet", ptBR: "Enviado")
    }
}

/// 週次の気づきカード。共有画像として 1080 x 1920 に描く。
struct WeeklyInsightCardView: View {
    static let size = CGSize(width: 360, height: 640)
    let insight: WeeklyInsight
    let code: String
    let surface: WeeklyCardSurface
    private let scene = ElderScene.now

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
            Text(L10n.t6(ko: "아니짜", ja: "アニッチャ", en: "Anicca", es: "Anicca", fr: "Anicca", de: "Anicca", ptBR: "Anicca"))
                .font(ElderFont.label)
                .elderThick()
                .foregroundStyle(ElderInk.soft)
            Text(ElderWeeklyCardCopy.title(surface))
                .font(ElderFont.title)
                .elderThick()
                .fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 0)
            VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
                Text(ElderWeeklyCardCopy.practicedCaption(insight.practicedDays))
                    .font(ElderFont.label)
                    .elderThick()
                Text(ElderWeeklyCardCopy.awareCaption(insight.awareCount))
                    .font(ElderFont.label)
                    .elderThick()
                if insight.minutes > 0 {
                    Text(ElderWeeklyCardCopy.minutesCaption(insight.minutes))
                        .font(ElderFont.label)
                        .elderThick()
                }
            }
            Spacer(minLength: 0)
            Text(verbatim: "aniccaai.com")
                .font(ElderFont.small)
                .foregroundStyle(ElderInk.soft)
        }
        .padding(AstryxTokens.space.s6)
        .frame(width: Self.size.width, height: Self.size.height, alignment: .topLeading)
        .background {
            ZStack {
                scene.ground
                Image(scene.image).resizable().scaledToFill()
                ElderInk.shade
                LinearGradient(colors: [.clear, scene.ground.opacity(0.9)], startPoint: .center, endPoint: .bottom)
            }
        }
        .clipped()
        .foregroundStyle(ElderInk.words)
        .environment(\.colorScheme, .dark)
        .environment(\.dynamicTypeSize, .large)
    }

    @MainActor func renderUIImage() -> UIImage? {
        let renderer = ImageRenderer(content: self)
        renderer.scale = 3
        renderer.isOpaque = true
        return renderer.uiImage
    }
}

/// メニューから週次の気づきカードと Sangha Gift を送る。送った時だけ Mixpanel の共有を数える。
struct WeeklyCardShareRow: View {
    let surface: WeeklyCardSurface
    @State private var picture: UIImage?
    @State private var sharing = false
    @State private var sent = false

    private var code: String { SanghaGift.currentCode() }

    private var insight: WeeklyInsight {
        let days = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)?.days ?? [:]
        return WeeklyInsight(days: days, today: ElderRecord.dayKey())
    }

    private var items: [Any] {
        let text = ElderWeeklyCardCopy.shareText(insight, code: code, surface: surface)
        if let picture { return [picture, text] }
        return [text]
    }

    var body: some View {
        Button {
            guard !sharing else { return }
            sharing = true
        } label: {
            ElderMenuRow(title: ElderWeeklyCardCopy.rowTitle(surface), value: ElderWeeklyCardCopy.rowValue(surface))
                .opacity(sent ? 0 : 1)
                .overlay {
                    if sent {
                        Text(ElderWeeklyCardCopy.sent).font(ElderFont.label)
                    }
                }
        }
        .accessibilityIdentifier(surface == .week ? "v13-menu-weekly-card" : "v13-menu-gift")
        .onAppear {
            if picture == nil {
                picture = WeeklyInsightCardView(insight: insight, code: code, surface: surface).renderUIImage()
            }
        }
        .task(id: sent) {
            guard sent else { return }
            try? await Task.sleep(nanoseconds: 2_500_000_000)
            sent = false
        }
        .sheet(isPresented: $sharing) {
            ShareSheet(items: items, onComplete: nil, onPresented: nil, onSent: {
                sent = true
                switch surface {
                case .week:
                    V13Analytics.weeklyCardShared(code, surface: surface.rawValue)
                case .gift:
                    V13Analytics.sanghaGiftShared(code, surface: surface.rawValue)
                }
            })
        }
    }
}
