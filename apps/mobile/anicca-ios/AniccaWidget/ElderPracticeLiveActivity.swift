import ActivityKit
import AppIntents
import SwiftUI
import WidgetKit

/// 始まりと終わりがある修行。
struct ElderPracticeLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: ElderPracticeAttributes.self) { context in
            HStack(spacing: AstryxTokens.space.s3) {
                Elder().frame(width: 48, height: 48)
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
                    HStack(spacing: AstryxTokens.space.s2) {
                        Elder().frame(width: 48, height: 48)
                        Text(context.attributes.title).font(AstryxTokens.font.heading4)
                    }
                }
                DynamicIslandExpandedRegion(.trailing) {
                    Left(state: context.state).font(AstryxTokens.font.heading4)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    VStack(spacing: AstryxTokens.space.s2) {
                        Text(context.attributes.line).font(AstryxTokens.font.supporting)
                            .fixedSize(horizontal: false, vertical: true)
                        if #available(iOS 17.0, *), let stop = context.attributes.stop {
                            Button(stop, intent: ElderWalkStop())
                        }
                    }
                }
            } compactLeading: {
                Elder()
            } compactTrailing: {
                Left(state: context.state).frame(maxWidth: AstryxTokens.space.s12)
            } minimal: {
                Elder()
            }
            .widgetURL(URL(string: "anicca://"))
            .keylineTint(WidgetAppearance.accent)
        }
    }

    private struct Elder: View {
        var body: some View { Image("v13-happy").resizable().scaledToFit().accessibilityHidden(true) }
    }

    private struct Left: View {
        let state: ElderPracticeAttributes.ContentState

        var body: some View {
            Group {
                if let left = state.left {
                    Text(String(format: "%d:%02d", left / 60, left % 60))
                } else if let since = state.since {
                    Text(timerInterval: since...max(since, state.endsAt), countsDown: false)
                } else {
                    Text(timerInterval: Date()...max(Date(), state.endsAt), countsDown: true)
                }
            }
            .monospacedDigit()
            .multilineTextAlignment(.trailing)
        }
    }
}

/// つづく日と、今日はまだであること。急がせないため、「あと何時間」は出さない。日が変わったら数を隠す。
struct ElderRowLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: ElderRowAttributes.self) { context in
            HStack(spacing: AstryxTokens.space.s3) {
                Image(systemName: "drop.fill")
                    .font(AstryxTokens.font.heading2)
                    .foregroundStyle(WidgetAppearance.accent)
                VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                    if !context.isStale { Text(context.attributes.title).font(AstryxTokens.font.heading4) }
                    Text(context.attributes.line).font(AstryxTokens.font.supporting)
                        .fixedSize(horizontal: false, vertical: true)
                }
                Spacer(minLength: 0)
            }
            .foregroundStyle(WidgetAppearance.label)
            .padding(AstryxTokens.space.s4)
            .activityBackgroundTint(WidgetAppearance.background)
            .activitySystemActionForegroundColor(WidgetAppearance.accent)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Image(systemName: "drop.fill").foregroundStyle(WidgetAppearance.water)
                }
                DynamicIslandExpandedRegion(.center) {
                    if !context.isStale { Text(context.attributes.title).font(AstryxTokens.font.heading4) }
                }
                DynamicIslandExpandedRegion(.bottom) {
                    Text(context.attributes.line).font(AstryxTokens.font.supporting)
                        .fixedSize(horizontal: false, vertical: true)
                }
            } compactLeading: {
                Image(systemName: "drop.fill").foregroundStyle(WidgetAppearance.water)
            } compactTrailing: {
                if !context.isStale { Text("\(context.state.days)").monospacedDigit() }
            } minimal: {
                Image(systemName: "drop.fill").foregroundStyle(WidgetAppearance.water)
            }
            .widgetURL(URL(string: "anicca://elder/widget/aware"))
            .keylineTint(WidgetAppearance.water)
        }
    }
}
