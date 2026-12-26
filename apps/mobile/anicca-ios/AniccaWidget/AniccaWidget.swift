import SwiftUI
import WidgetKit

struct ElderEntry: TimelineEntry {
    let date: Date
    let counts: ElderCounts
}

struct ElderTimeline: TimelineProvider {
    func placeholder(in context: Context) -> ElderEntry { ElderEntry(date: Date(), counts: ElderCounts()) }

    func getSnapshot(in context: Context, completion: @escaping (ElderEntry) -> Void) {
        completion(ElderEntry(date: Date(), counts: .load(on: Date())))
    }

    /// いまと、次の午前0時。数が増えた時は、アプリが作り直しを頼む。
    func getTimeline(in context: Context, completion: @escaping (Timeline<ElderEntry>) -> Void) {
        let now = Date()
        let midnight = Calendar.current.nextDate(after: now, matching: DateComponents(hour: 0, minute: 0), matchingPolicy: .nextTime)
        let entries = [now, midnight].compactMap { $0 }.map { ElderEntry(date: $0, counts: .load(on: $0)) }
        completion(Timeline(entries: entries, policy: .atEnd))
    }
}

struct AniccaWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "AniccaWidget", provider: ElderTimeline()) { entry in
            if #available(iOS 17.0, *) {
                ElderCountsView(counts: entry.counts).containerBackground(for: .widget) { WidgetAppearance.gradient }
            } else {
                ElderCountsView(counts: entry.counts)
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

    private var today: String { "\(WidgetWords.aware) \(counts.aware)  \(WidgetWords.deeds) \(counts.deeds)" }

    var body: some View {
        switch family {
        case .accessoryInline:
            Label(today, systemImage: "drop.fill")
        case .accessoryRectangular:
            VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                Label(today, systemImage: "drop.fill").font(AstryxTokens.font.label)
                Text("\(WidgetWords.days) \(counts.days)").font(AstryxTokens.font.supporting)
            }
            .minimumScaleFactor(0.7)
            .frame(maxWidth: .infinity, alignment: .leading)
        default:
            VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                Label("\(counts.days)", systemImage: "drop.fill")
                    .font(AstryxTokens.font.heading2.monospacedDigit())
                    .foregroundStyle(WidgetAppearance.accent)
                Text(WidgetWords.days).font(AstryxTokens.font.supporting)
                Spacer(minLength: AstryxTokens.space.s1)
                Text("\(WidgetWords.aware) \(counts.aware)").font(AstryxTokens.font.label)
                Text("\(WidgetWords.deeds) \(counts.deeds)").font(AstryxTokens.font.label)
            }
            .minimumScaleFactor(0.7)
            .foregroundStyle(WidgetAppearance.label)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        }
    }
}
