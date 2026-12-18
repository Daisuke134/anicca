import ActivityKit
import WidgetKit
import SwiftUI

struct AniccaWidgetAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        var line: String
        var emoji: String
        var nextStagedAt: Date?
        var done: Bool
    }
    var startedAt: Date
}

private enum LiveActivityLink {
    static let today = URL(string: "anicca://today")!
    static let done = URL(string: "anicca://today/done")!
}

struct AniccaWidgetLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: AniccaWidgetAttributes.self) { context in
            AniccaLiveActivityLockView(context: context)
                .widgetURL(LiveActivityLink.today)
                .activityBackgroundTint(WidgetAppearance.background)
                .activitySystemActionForegroundColor(WidgetAppearance.accent)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Text("Anicca")
                        .font(.system(.headline, design: .serif))
                        .foregroundStyle(WidgetAppearance.accent)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    Text(context.state.emoji)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    AniccaLiveActivityExpandedView(context: context)
                }
            } compactLeading: {
                Image(systemName: "sun.max")
            } compactTrailing: {
                Text(context.state.emoji)
            } minimal: {
                Image(systemName: "sun.max")
            }
            .widgetURL(LiveActivityLink.today)
            .keylineTint(WidgetAppearance.accent)
        }
    }
}

private struct AniccaLiveActivityLockView: View {
    let context: ActivityViewContext<AniccaWidgetAttributes>

    var body: some View {
        HStack(alignment: .center, spacing: 12) {
            Text(context.state.emoji)
                .font(.title2)

            VStack(alignment: .leading, spacing: 4) {
                Text(context.state.line)
                    .font(.system(.body, design: .serif))
                    .lineLimit(3)
                    .foregroundStyle(WidgetAppearance.label)
                AniccaLiveActivityStatusView(state: context.state)
            }

            Spacer(minLength: 8)

            if !context.state.done {
                Link(destination: LiveActivityLink.done) {
                    Text("できた")
                        .font(.caption.bold())
                        .padding(.horizontal, 12)
                        .padding(.vertical, 7)
                        .background(WidgetAppearance.accent.opacity(0.14))
                        .clipShape(Capsule())
                }
            }
        }
        .padding(16)
    }
}

private struct AniccaLiveActivityExpandedView: View {
    let context: ActivityViewContext<AniccaWidgetAttributes>

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(context.state.line)
                .font(.system(.body, design: .serif))
                .lineLimit(2)
            HStack {
                AniccaLiveActivityStatusView(state: context.state)
                Spacer()
                if !context.state.done {
                    Link(destination: LiveActivityLink.done) {
                        Label("できた", systemImage: "checkmark")
                            .font(.caption.bold())
                    }
                    .foregroundStyle(WidgetAppearance.accent)
                }
            }
        }
    }
}

private struct AniccaLiveActivityStatusView: View {
    let state: AniccaWidgetAttributes.ContentState

    var body: some View {
        if state.done {
            Label("今日はできた", systemImage: "checkmark.circle.fill")
                .font(.caption)
                .foregroundStyle(WidgetAppearance.accent)
        } else if let next = state.nextStagedAt, next > Date() {
            HStack(spacing: 6) {
                Text("次のリマインドまで")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                Text(timerInterval: Date()...next, countsDown: true)
                    .font(.caption.monospacedDigit())
                    .foregroundStyle(.secondary)
            }
        } else {
            Text("今日の一言")
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
    }
}

#if swift(>=5.9)
@available(iOS 17.0, *)
#Preview("Intervention", as: .content, using: AniccaWidgetAttributes(startedAt: Date())) {
    AniccaWidgetLiveActivity()
} contentStates: {
    AniccaWidgetAttributes.ContentState(
        line: "眠れない夜は、ここに来てね。",
        emoji: "🌙",
        nextStagedAt: Date().addingTimeInterval(900),
        done: false
    )
    AniccaWidgetAttributes.ContentState(
        line: "今日は、自分にやさしくできた。",
        emoji: "🪷",
        nextStagedAt: nil,
        done: true
    )
}
#endif
