import WidgetKit
import SwiftUI

// MARK: - Timeline Entry
struct DailyDhammaEntry: TimelineEntry {
    let date: Date
    let verseText: String
    let verseSource: String
}

// MARK: - Timeline Provider
struct DailyDhammaProvider: TimelineProvider {
    // Verse data matching verses.ts (genuine F. Max Müller 1881 Dhammapada, free verses id 1-8)
    let defaultVerses = [
        ("For hatred does not cease by hatred at any time: hatred ceases by love, this is an old rule.", "Dhammapada, Verse 5"),
        ("‘All created things perish,’ he who knows and sees this becomes passive in pain; this is the way to purity.", "Dhammapada, Verse 277"),
        ("Through zeal knowledge is gotten, through lack of zeal knowledge is lost.", "Dhammapada, Verse 282"),
        ("If a man speaks or acts with a pure thought, happiness follows him, like a shadow that never leaves him.", "Dhammapada, Verse 2"),
        ("Even though a speech be a thousand, but made up of senseless words, one word of sense is better, which if a man hears, he becomes quiet.", "Dhammapada, Verse 100"),
        ("If one man conquer in battle a thousand times thousand men, and if another conquer himself, he is the greatest of conquerors.", "Dhammapada, Verse 103"),
        ("Self is the lord of self, who else could be the lord? With self well subdued, a man finds a lord such as few can find.", "Dhammapada, Verse 160"),
        ("Let a man overcome anger by love, let him overcome evil by good; let him overcome the greedy by liberality, the liar by truth!", "Dhammapada, Verse 223")
    ]

    func placeholder(in context: Context) -> DailyDhammaEntry {
        DailyDhammaEntry(
            date: Date(),
            verseText: "For hatred does not cease by hatred at any time: hatred ceases by love, this is an old rule.",
            verseSource: "Dhammapada, Verse 5"
        )
    }

    func getSnapshot(in context: Context, completion: @escaping (DailyDhammaEntry) -> ()) {
        completion(getDailyEntry())
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<DailyDhammaEntry>) -> ()) {
        let entry = getDailyEntry()

        // Update at midnight local time
        let calendar = Calendar.current
        let tomorrow = calendar.startOfDay(for: calendar.date(byAdding: .day, value: 1, to: Date())!)

        let timeline = Timeline(entries: [entry], policy: .after(tomorrow))
        completion(timeline)
    }

    private func getDailyEntry() -> DailyDhammaEntry {
        let calendar = Calendar.current
        let dayOfYear = calendar.ordinality(of: .day, in: .year, for: Date()) ?? 1
        let index = (dayOfYear - 1) % defaultVerses.count
        let verse = defaultVerses[index]

        return DailyDhammaEntry(date: Date(), verseText: verse.0, verseSource: verse.1)
    }
}

// MARK: - Widget Views
struct DailyDhammaWidgetView: View {
    let entry: DailyDhammaEntry
    @Environment(\.widgetFamily) var family

    var body: some View {
        switch family {
        case .accessoryRectangular:
            AccessoryRectangularView(entry: entry)
        case .accessoryCircular:
            AccessoryCircularView()
        case .accessoryInline:
            AccessoryInlineView(entry: entry)
        case .systemSmall:
            SmallWidgetView(entry: entry)
        case .systemMedium:
            MediumWidgetView(entry: entry)
        default:
            SmallWidgetView(entry: entry)
        }
    }
}

// MARK: - Lock Screen Rectangular
struct AccessoryRectangularView: View {
    let entry: DailyDhammaEntry

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            HStack {
                Image(systemName: "leaf.fill")
                    .font(.caption2)
                Text("Daily Dhamma")
                    .font(.caption2)
                    .fontWeight(.semibold)
            }
            Text(truncateText(entry.verseText, maxLength: 60))
                .font(.caption)
                .lineLimit(2)
        }
        .containerBackground(for: .widget) {
            AccessoryWidgetBackground()
        }
    }
}

// MARK: - Lock Screen Circular
struct AccessoryCircularView: View {
    var body: some View {
        ZStack {
            AccessoryWidgetBackground()
            Image(systemName: "leaf.fill")
                .font(.title2)
        }
        .containerBackground(for: .widget) { }
    }
}

// MARK: - Lock Screen Inline
struct AccessoryInlineView: View {
    let entry: DailyDhammaEntry

    var body: some View {
        ViewThatFits {
            Text("\u{1FAB7} \(truncateText(entry.verseText, maxLength: 30))")
            Text("\u{1FAB7} Daily Dhamma")
        }
    }
}

// MARK: - Home Screen Small
struct SmallWidgetView: View {
    let entry: DailyDhammaEntry

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "leaf.fill")
                    .foregroundColor(Color("AccentColor"))
                Text("Daily Dhamma")
                    .font(.caption)
                    .fontWeight(.semibold)
            }

            Text(truncateText(entry.verseText, maxLength: 80))
                .font(.caption)
                .lineLimit(4)

            Spacer()

            Text(entry.verseSource)
                .font(.caption2)
                .foregroundColor(.secondary)
        }
        .padding()
        .containerBackground(for: .widget) {
            Color("WidgetBackground")
        }
    }
}

// MARK: - Home Screen Medium
struct MediumWidgetView: View {
    let entry: DailyDhammaEntry

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Image(systemName: "leaf.fill")
                        .foregroundColor(Color("AccentColor"))
                    Text("Daily Dhamma")
                        .font(.subheadline)
                        .fontWeight(.semibold)
                }

                Text(entry.verseText)
                    .font(.callout)
                    .lineLimit(3)

                Spacer()

                Text(entry.verseSource)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            Spacer()
        }
        .padding()
        .containerBackground(for: .widget) {
            Color("WidgetBackground")
        }
    }
}

// MARK: - Helper
func truncateText(_ text: String, maxLength: Int) -> String {
    if text.count <= maxLength {
        return text
    }
    let truncated = String(text.prefix(maxLength - 3))
    return truncated + "..."
}

// MARK: - Widget Configuration
@main
struct DailyDhammaWidget: Widget {
    let kind: String = "com.dailydhamma.app.widget"

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: DailyDhammaProvider()) { entry in
            DailyDhammaWidgetView(entry: entry)
        }
        .configurationDisplayName("Daily Dhamma")
        .description("Today's Buddhist wisdom from the Dhammapada")
        .supportedFamilies([
            .systemSmall,
            .systemMedium,
            .accessoryCircular,
            .accessoryRectangular,
            .accessoryInline
        ])
    }
}

// MARK: - Preview (for Xcode development)
#Preview(as: .accessoryRectangular) {
    DailyDhammaWidget()
} timeline: {
    DailyDhammaEntry(date: .now, verseText: "For hatred does not cease by hatred at any time: hatred ceases by love, this is an old rule.", verseSource: "Dhammapada, Verse 5")
}
