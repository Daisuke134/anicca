import SwiftUI
import WidgetKit

struct ElderEntry: TimelineEntry {
    let date: Date
    let counts: ElderCounts
    var look: ElderLook = .morning
    var lang = "en"
}

struct ElderTimeline: TimelineProvider {
    func placeholder(in context: Context) -> ElderEntry { ElderEntry(date: Date(), counts: ElderCounts()) }

    func getSnapshot(in context: Context, completion: @escaping (ElderEntry) -> Void) {
        completion(ElderEntry(date: Date(), counts: .load(on: Date())))
    }

    /// いまと、顔か日付が変わる時刻。数が増えた時は、アプリが作り直しを頼む。
    func getTimeline(in context: Context, completion: @escaping (Timeline<ElderEntry>) -> Void) {
        let now = Date()
        // Pictures only: the four looks in turn, fifteen seconds each, in two languages, for ten minutes.
        let looks: [ElderLook] = [.morning, .day, .night, .done]
        var entries: [ElderEntry] = []
        for i in 0..<40 {
            let look: ElderLook = looks[i % 4]
            let isDone: Bool = i % 4 == 3
            let counts = ElderCounts(aware: 2, deeds: 1, days: 6, row: isDone ? 7 : 6, done: isDone)
            let start: Date = now.addingTimeInterval(TimeInterval(i * 15))
            let lang: String = (i / 4) % 2 == 0 ? "en" : "ja"
            entries.append(ElderEntry(date: start, counts: counts, look: look, lang: lang))
        }
        completion(Timeline(entries: entries, policy: .atEnd))
    }
}

struct AniccaWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "AniccaWidget", provider: ElderTimeline()) { entry in
            if #available(iOS 17.0, *) {
                ElderCountsView(counts: entry.counts, look: entry.look, lang: entry.lang).containerBackground(for: .widget) { WidgetAppearance.gradient }
            } else {
                ElderCountsView(counts: entry.counts, look: entry.look)
            }
        }
        .configurationDisplayName("Anicca")
        .description(WidgetWords.about)
        .supportedFamilies([.systemSmall, .systemMedium, .accessoryRectangular, .accessoryInline])
    }
}

struct ElderCountsView: View {
    @Environment(\.widgetFamily) private var family
    let counts: ElderCounts
    let look: ElderLook
    var lang = "en"

    private var today: String { "\(WidgetWords.aware) \(counts.aware)  \(WidgetWords.deeds) \(counts.deeds)" }
    private var number: Int { counts.row ?? counts.days }
    private var unit: String { counts.row == nil ? WidgetWords.days : WidgetWords.row }

    private func face(_ side: CGFloat) -> some View {
        Image(look.face).resizable().scaledToFit().frame(width: side, height: side).accessibilityHidden(true)
    }

    private var amount: some View {
        Label("\(number)", systemImage: "drop.fill")
            .font(AstryxTokens.font.heading2.monospacedDigit())
            .foregroundStyle(WidgetAppearance.accent)
    }

    private var row: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
            amount
            Text(unit).font(AstryxTokens.font.supporting)
        }
        .accessibilityElement(children: .combine)
    }

    var body: some View {
        let _ = (WidgetWords.shown = lang)
        switch family {
        case .accessoryInline:
            Label(today, systemImage: "drop.fill")
        case .accessoryRectangular:
            VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                Label(today, systemImage: "drop.fill").font(AstryxTokens.font.label)
                Text("\(number) \(unit)").font(AstryxTokens.font.supporting)
            }
            .minimumScaleFactor(0.7)
            .frame(maxWidth: .infinity, alignment: .leading)
        case .systemMedium:
            HStack(spacing: AstryxTokens.space.s3) {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                    row
                    Spacer(minLength: AstryxTokens.space.s1)
                    Text(WidgetWords.line(look)).font(AstryxTokens.font.label)
                    Text(today).font(AstryxTokens.font.supporting)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
                face(104)
            }
            .minimumScaleFactor(0.7)
            .foregroundStyle(WidgetAppearance.label)
        default:
            VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                HStack(alignment: .center, spacing: AstryxTokens.space.s1) {
                    amount
                    Spacer(minLength: 0)
                    face(56)
                }
                // 顔の横では、「日つづいた修行」が途中で切れる。
                Text(unit).font(AstryxTokens.font.supporting).lineLimit(1)
                Spacer(minLength: 0)
                Text(WidgetWords.line(look)).font(AstryxTokens.font.label)
            }
            .minimumScaleFactor(0.7)
            .foregroundStyle(WidgetAppearance.label)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        }
    }
}
