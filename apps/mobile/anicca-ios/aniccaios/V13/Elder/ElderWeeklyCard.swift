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
            return L10n.t6(ko: "함께 일주일 동안 연습해요", ja: "一緒に七日、練習しよう", en: "Let’s practice together for a week",
                           es: "Practiquemos juntos una semana", fr: "Pratiquons ensemble une semaine",
                           de: "Üben wir eine Woche zusammen", ptBR: "Vamos praticar juntos por uma semana")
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
        let invitation = title(.gift)
        guard surface == .week else { return invitation }
        let days = insight.practicedDays, count = insight.awareCount
        let week = L10n.t6(ko: "이번 주 \(days)일 멈춰 서서 \(count)번 알아차렸어.",
                           ja: "今週、\(days)日立ち止まり、\(count)回気づけたよ。",
                           en: "This week I paused on \(days) days and noticed \(count) times.",
                           es: "Esta semana paré \(days) días y noté \(count) veces.",
                           fr: "Cette semaine, je me suis arrêté \(days) jours et j’ai remarqué \(count) fois.",
                           de: "Diese Woche hielt ich an \(days) Tagen inne und bemerkte \(count) Mal.",
                           ptBR: "Nesta semana parei em \(days) dias e notei \(count) vezes.")
        return week + " " + invitation
    }

    static func shareText(_ insight: WeeklyInsight, code: String, surface: WeeklyCardSurface) -> String {
        let prompt = sharePrompt(insight, surface: surface)
        guard let store = SanghaGift.shareLink(code: code), let app = SanghaGift.deepLink(code: code) else { return prompt }
        let open = L10n.t6(ko: "설치 후 이 메시지에서 열어 주세요.", ja: "インストールしたら、このメッセージに戻って開いてね。",
                           en: "Once installed, come back to this message and open Anicca.",
                           es: "Tras instalar la app, vuelve a este mensaje y abre Anicca.",
                           fr: "Après l’installation, reviens à ce message et ouvre Anicca.",
                           de: "Nach der Installation komm zu dieser Nachricht zurück und öffne Anicca.",
                           ptBR: "Depois de instalar, volte a esta mensagem e abra o Anicca.")
        return [prompt, store.absoluteString, open, app.absoluteString].joined(separator: "\n")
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
            return L10n.t6(ko: "초대하기", ja: "招待する", en: "Invite", es: "Invitar",
                           fr: "Inviter", de: "Einladen", ptBR: "Convidar")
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
    @State private var items: [Any] = []
    @State private var sharing = false
    @State private var sent = false

    private var code: String { SanghaGift.currentCode() }

    private var insight: WeeklyInsight {
        guard surface == .week else { return WeeklyInsight(days: [:], today: ElderRecord.dayKey()) }
        let days = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)?.days ?? [:]
        return WeeklyInsight(days: days, today: ElderRecord.dayKey())
    }

    private func shareItems() -> [Any] {
        let insight = self.insight
        let text = ElderWeeklyCardCopy.shareText(insight, code: code, surface: surface)
        guard surface == .week else { return [text] }
        if let picture = WeeklyInsightCardView(insight: insight, surface: surface).renderUIImage() {
            return [picture, text]
        }
        return [text]
    }

    var body: some View {
        Button {
            guard !sharing else { return }
            items = shareItems()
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
        .task(id: sent) {
            guard sent else { return }
            try? await Task.sleep(nanoseconds: 2_500_000_000)
            sent = false
        }
        .sheet(isPresented: $sharing, onDismiss: { items = [] }) {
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
