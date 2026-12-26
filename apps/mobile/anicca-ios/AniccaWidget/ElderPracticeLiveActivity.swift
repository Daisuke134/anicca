import ActivityKit
import SwiftUI
import WidgetKit

/// 始まりと終わりがある修行にだけ使う。連続日数や「あと何時間」は出さない。
struct ElderPracticeLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: ElderPracticeAttributes.self) { context in
            HStack(spacing: AstryxTokens.space.s3) {
                Image(systemName: "figure.walk")
                    .font(AstryxTokens.font.heading2)
                    .foregroundStyle(WidgetAppearance.accent)
                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                    Text(context.attributes.title).font(AstryxTokens.font.heading4)
                    Text(context.attributes.line).font(AstryxTokens.font.supporting)
                        .fixedSize(horizontal: false, vertical: true)
                }
                Spacer(minLength: AstryxTokens.space.s2)
                Left(state: context.state).font(AstryxTokens.font.heading2)
            }
            .foregroundStyle(WidgetAppearance.label)
            .padding(AstryxTokens.space.s4)
            .activityBackgroundTint(WidgetAppearance.background)
            .activitySystemActionForegroundColor(WidgetAppearance.accent)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Label(context.attributes.title, systemImage: "figure.walk").font(AstryxTokens.font.heading4)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    Left(state: context.state).font(AstryxTokens.font.heading4)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    Text(context.attributes.line).font(AstryxTokens.font.supporting)
                        .fixedSize(horizontal: false, vertical: true)
                }
            } compactLeading: {
                Image(systemName: "figure.walk")
            } compactTrailing: {
                Left(state: context.state).frame(maxWidth: AstryxTokens.space.s12)
            } minimal: {
                Image(systemName: "figure.walk")
            }
            .widgetURL(URL(string: "anicca://"))
            .keylineTint(WidgetAppearance.accent)
        }
    }

    private struct Left: View {
        let state: ElderPracticeAttributes.ContentState

        var body: some View {
            Group {
                if let left = state.left {
                    Text(String(format: "%d:%02d", left / 60, left % 60))
                } else {
                    Text(timerInterval: Date()...max(Date(), state.endsAt), countsDown: true)
                }
            }
            .monospacedDigit()
            .multilineTextAlignment(.trailing)
        }
    }
}
