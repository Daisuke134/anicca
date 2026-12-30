import SwiftUI
import UIKit

/// 1回たたくだけの鐘。音とふるえが返り、今日の「気づいた +1」がひとつ増える。
/// 友だちに送れる。その日の最初の1回のあとだけ、
/// 長老のひとことを出して1分の座りへ進める。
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

    private var shareTitle: String {
        L10n.lang == "ko" ? "친구에게 보내기" : L10n.t6(ko: "친구에게 보내기", ja: "友だちに送る", en: "Send to a friend", es: "Enviar a un amigo",
                fr: "Envoyer à un proche", de: "An Freunde senden", ptBR: "Enviar para um amigo")
    }

    private var shareMessage: String {
        let prompt = L10n.lang == "ko" ? "하루 1분, 종을 한 번만 쳐 보세요." : L10n.t6(ko: "하루 1분, 종을 한 번 울리는 것뿐.",
                             ja: "1日1分、鐘をひとつたたくだけ。", en: "One minute a day, one tap of the bell.",
                             es: "Un minuto al día, un toque de campana.", fr: "Une minute par jour, un coup de cloche.",
                             de: "Eine Minute am Tag, ein Glockenschlag.", ptBR: "Um minuto por dia, uma batida no sino.")
        return "\(word)\n\(prompt)\nhttps://aniccaai.com/go/anicca?ct=app_bell"
    }

    private var sitTitle: String {
        L10n.lang == "ko" ? "1분 앉기" : L10n.t6(ko: "1분 앉기", ja: "1分、坐る", en: "Sit for one minute", es: "Sentarme un minuto",
                fr: "M’asseoir une minute", de: "Eine Minute sitzen", ptBR: "Sentar por um minuto")
    }

    var body: some View {
        Group {
            if let plan = sittingPlan {
                ElderSitView(plan: plan, record: record, onDeep: {}, onMore: {
                    sittingPlan = ElderPath.Sit(kind: plan.kind, minutes: 0, full: 0, more: true)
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
        .background(AstryxTokens.color.backgroundBody.ignoresSafeArea())
        .task(id: showingFirst) {
            // 鐘の余韻を聞いてから、長老が出てくる。
            if showingFirst { try? await Task.sleep(nanoseconds: 1_200_000_000) }
            if !Task.isCancelled { elderCame = showingFirst }
        }
    }

    private var bellScreen: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: AstryxTokens.space.s5) {
                Text(Self.title)
                    .font(AstryxTokens.font.heading2)
                    .foregroundStyle(AstryxTokens.color.heading)
                VStack(spacing: AstryxTokens.space.s4) {
                    Text(word)
                        .font(AstryxTokens.font.heading3)
                        .foregroundStyle(AstryxTokens.color.textPrimary)
                        .multilineTextAlignment(.center)
                    Button(action: tap) {
                        Image(systemName: "bell.fill")
                            .resizable()
                            .scaledToFit()
                            .frame(width: 88, height: 88)
                            .foregroundStyle(AstryxTokens.color.onAccent)
                            .frame(width: 200, height: 200)
                            .background(Circle().fill(AstryxTokens.color.accent))
                    }
                    .buttonStyle(.plain)
                    .scaleEffect(pulse && !reduceMotion ? 0.94 : 1)
                    .animation(reduceMotion ? nil : .easeOut(duration: AstryxTokens.duration.fast), value: pulse)
                    .accessibilityLabel("\(word) \(countText)")
                    .accessibilityIdentifier("one-tap-bell")
                    Text(countText)
                        .font(AstryxTokens.font.label.monospacedDigit())
                        .foregroundStyle(AstryxTokens.color.textSecondary)
                        .accessibilityIdentifier("one-tap-bell-count")
                }
                .frame(maxWidth: .infinity)
                VStack(spacing: AstryxTokens.space.s2) {
                    ShareLink(item: shareMessage) {
                        Label(shareTitle, systemImage: "square.and.arrow.up")
                    }
                    .buttonStyle(AstryxButtonStyle(variant: .secondary))
                    .accessibilityIdentifier("one-tap-bell-share")
                    Button(ui("close")) { dismiss() }
                        .buttonStyle(AstryxButtonStyle(variant: .ghost))
                        .accessibilityIdentifier("one-tap-bell-close")
                }
            }
            .padding(AstryxTokens.space.s5)
        }
        .scrollDismissesKeyboard(.interactively)
    }

    private var firstCard: some View {
        ElderStage(scene: .now, face: ElderScript.lines["home.aware"]?.face ?? "happy",
                   text: ElderScript.text("home.aware"), speaker: false) {
            VStack(spacing: AstryxTokens.space.s3) {
                Button(sitTitle) { sittingPlan = oneMinute }
                    .buttonStyle(AstryxButtonStyle(variant: .primary))
                    .accessibilityIdentifier("one-tap-bell-sit")
                Button(ui("close")) { showingFirst = false }
                    .buttonStyle(AstryxButtonStyle(variant: .ghost))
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
