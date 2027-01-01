import SwiftUI
import UIKit

/// 1回たたくだけの鐘。音とふるえが返り、今日の「気づいた +1」がひとつ増える。
/// その日の最初の1回のあとだけ、長老のひとことを出して1分の座りへ進める。
struct OneTapBellView: View {
    @ObservedObject var record: ElderRecord
    @Environment(\.dismiss) private var dismiss
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var elderCame = false
    @State private var showingFirst = false
    @State private var sittingPlan: ElderPath.Sit?
    @State private var pulse = false

    private var word: String {
        L10n.lang == "ko" ? "알아차림 +1" : L10n.t6(ko: "알아차림 +1", ja: "気づいた +1", en: "noticed +1", es: "notado +1",
                fr: "remarqué +1", de: "bemerkt +1", ptBR: "notado +1")
    }

    /// この画面で、たたいた数。
    @State private var count = 0

    private var oneMinute: ElderPath.Sit { ElderPath.Sit(kind: "breath", minutes: 1, full: 1) }

    static var title: String {
        L10n.lang == "ko" ? "종" : L10n.t6(ko: "종", ja: "鐘", en: "Bell", es: "Campana", fr: "Cloche", de: "Glocke", ptBR: "Sino")
    }

    private var countText: String {
        L10n.lang == "ko" ? "\(count)회" : L10n.t6(ko: "\(count)번", ja: "\(count)回", en: "\(count) times", es: "\(count) veces",
                fr: "\(count) fois", de: "\(count) Mal", ptBR: "\(count) vezes")
    }

    private var sitTitle: String {
        L10n.lang == "ko" ? "1분 앉기" : L10n.t6(ko: "1분 앉기", ja: "1分、坐る", en: "Sit for one minute", es: "Sentarme un minuto",
                fr: "M’asseoir une minute", de: "Eine Minute sitzen", ptBR: "Sentar por um minuto")
    }

    var body: some View {
        Group {
            if let plan = sittingPlan {
                ElderSitView(plan: plan, record: record, onDeep: {}, onMore: {
                    sittingPlan = ElderPath.Sit(kind: plan.kind, minutes: 0, full: 0, more: true, before: plan.before + plan.minutes)
                }) { _ in
                    sittingPlan = nil
                    showingFirst = false
                }
                .id(plan.more)
            } else if elderCame {
                firstCard
            } else {
                bellScreen
            }
        }
        .environmentObject(record)
        .background(ElderInk.leaf.ignoresSafeArea())
        .task(id: showingFirst) {
            // 鐘の余韻を聞いてから、長老が出てくる。
            if showingFirst { try? await Task.sleep(nanoseconds: 1_200_000_000) }
            if !Task.isCancelled { elderCame = showingFirst }
        }
    }

    private var bellScreen: some View {
        ElderPanel(title: word) {
            Button(action: tap) {
                Image(systemName: "bell.fill")
                    .resizable()
                    .scaledToFit()
                    .frame(width: 72, height: 72)
                    .foregroundStyle(ElderInk.onLamp)
                    .frame(width: 200, height: 200)
                    .background(Circle().fill(ElderInk.lamp))
            }
            .buttonStyle(.plain)
            .scaleEffect(pulse && !reduceMotion ? 0.94 : 1)
            .animation(reduceMotion ? nil : .easeOut(duration: AstryxTokens.duration.fast), value: pulse)
            .padding(.vertical, AstryxTokens.space.s6)
            .accessibilityLabel("\(word) \(countText)")
            .accessibilityIdentifier("one-tap-bell")
            Text(countText)
                .font(ElderFont.label.monospacedDigit())
                .elderThick()
                .accessibilityIdentifier("one-tap-bell-count")
        } footer: {
            Button(ui("next")) { dismiss() }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("one-tap-bell-close")
        }
    }

    private var firstCard: some View {
        ElderStage(scene: .now, face: ElderScript.lines["home.aware"]?.face ?? "happy",
                   text: ElderScript.text("home.aware"), speaker: false) {
            VStack(spacing: AstryxTokens.space.s3) {
                Button(sitTitle) { sittingPlan = oneMinute }
                    .buttonStyle(ElderButtonStyle())
                    .accessibilityIdentifier("one-tap-bell-sit")
                Button(ui("close")) { showingFirst = false }
                    .buttonStyle(ElderButtonStyle(quiet: true))
                    .accessibilityIdentifier("one-tap-bell-first-close")
            }
        }
        .task { ElderVoice.shared.say("home.aware") }
        .onDisappear { ElderVoice.shared.hush() }
    }

    private func tap() {
        let today = ElderRecord.dayKey()
        count += 1
        if record.notice(on: today) {
            V13Analytics.practiced(.aware, by: "self")
            if record.memory.manualBellDay != today {
                record.rememberBell { $0.manualBellDay = today }
                showingFirst = record.memory.manualBellDay == today
            }
        }
        ElderVoice.shared.tapBell()
        pulse = true
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 180_000_000)
            pulse = false
        }
    }
}
