import SwiftUI
import WidgetKit

struct ElderEntry: TimelineEntry {
    let date: Date
    let counts: ElderCounts
    private var hour: Int { Calendar.current.component(.hour, from: date) }
    var look: ElderLook { ElderLook(hour: hour, done: counts.done) }
    var room: String { ElderLook.room(hour: hour) }
}

struct ElderTimeline: TimelineProvider {
    func placeholder(in context: Context) -> ElderEntry { ElderEntry(date: Date(), counts: ElderCounts()) }

    func getSnapshot(in context: Context, completion: @escaping (ElderEntry) -> Void) {
        completion(ElderEntry(date: Date(), counts: .load(on: Date())))
    }

    /// いまと、顔か日付が変わる時刻。数が増えた時は、アプリが作り直しを頼む。
    func getTimeline(in context: Context, completion: @escaping (Timeline<ElderEntry>) -> Void) {
        let now = Date()
        let entries = ([now] + ElderLook.turns(after: now, calendar: .current)).map { ElderEntry(date: $0, counts: .load(on: $0)) }
        completion(Timeline(entries: entries, policy: .atEnd))
    }
}

struct AniccaWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "AniccaWidget", provider: ElderTimeline()) { entry in
            ElderCountsView(counts: entry.counts, look: entry.look).modifier(ElderRoomBackground(room: entry.room))
                .widgetURL(URL(string: "anicca://elder/widget/\(entry.look)"))
        }
        .configurationDisplayName("Anicca")
        .description(WidgetWords.about)
        .supportedFamilies([.systemSmall, .systemMedium, .accessoryRectangular, .accessoryInline])
    }
}

/// 後ろの部屋の絵。字が読めるように、少し暗くする。鍵の画面の小さい形には敷かない。
private struct ElderRoomBackground: ViewModifier {
    let room: String
    @Environment(\.widgetFamily) private var family

    private var picture: some View {
        Color.clear
            .overlay(alignment: .top) { Image(room).resizable().scaledToFill() }
            .overlay(WidgetAppearance.dusk)
            .clipped()
    }

    func body(content: Content) -> some View {
        if #available(iOS 17.0, *) {
            content.containerBackground(for: .widget) { picture }
        } else if family == .systemSmall || family == .systemMedium {
            content.padding().background(picture)
        } else {
            content
        }
    }
}

struct ElderCountsView: View {
    @Environment(\.widgetFamily) private var family
    let counts: ElderCounts
    let look: ElderLook

    private var today: String { "\(WidgetWords.aware) \(counts.aware)  \(WidgetWords.deeds) \(counts.deeds)" }
    private var number: Int { counts.row ?? counts.days }
    private var unit: String { counts.row == nil ? WidgetWords.days : WidgetWords.row }

    /// はばの4割まで大きくする。
    private func face(_ side: CGFloat) -> some View {
        Image(look.face).resizable().scaledToFit().frame(minWidth: 44, maxWidth: side, maxHeight: side).accessibilityHidden(true)
    }

    private func amount(_ font: Font) -> some View {
        HStack(spacing: AstryxTokens.space.s1) {
            Image(systemName: "drop.fill").font(AstryxTokens.font.heading3)
            Text("\(number)").font(font.bold().monospacedDigit()).lineLimit(1).minimumScaleFactor(0.5)
        }
            .layoutPriority(1) // 数が切れるより、顔が少し小さくなる方がいい。
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("\(number) \(unit)")
    }

    var body: some View {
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
                    amount(AstryxTokens.font.display)
                    Text(WidgetWords.line(look)).font(AstryxTokens.font.label.bold())
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
                face(146)
            }
            .minimumScaleFactor(0.7)
            .foregroundStyle(WidgetAppearance.water)
        default:
            VStack(alignment: .leading, spacing: 0) {
                HStack(alignment: .center, spacing: AstryxTokens.space.s1) {
                    amount(AstryxTokens.font.heading1)
                    Spacer(minLength: 0)
                    face(60)
                }
                Spacer(minLength: 0)
                Text(WidgetWords.line(look)).font(AstryxTokens.font.label.bold())
            }
            .minimumScaleFactor(0.7)
            .foregroundStyle(WidgetAppearance.water)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        }
    }
}
