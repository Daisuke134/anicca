import SwiftUI

/// これからの七日。よく続いたワークが多く来ることと、その理由を見せる。
struct ElderWeekView: View {
    let days: [ElderPath.Sit]
    let recent: [ElderPlan.Did]
    let onDone: () -> Void

    private var favorite: (kind: String, minutes: Int)? { ElderPath.favorite(recent) }

    private var why: String {
        guard let n = favorite?.minutes else { return ElderScript.ui("why.mix") }
        return L10n.t6(ko: "지난번에 \(n)분 이어 갔구나. 그래서 더 자주 내어 준단다.", ja: "この前、\(n)分つづけた。だから、多めに出す。", en: "You stayed \(n) minutes last time, so it comes more often.",
                       es: "La última vez seguiste \(n) minutos, así que saldrá más.", fr: "Tu es resté \(n) minutes la dernière fois, alors cela revient plus souvent.",
                       de: "Letztes Mal bist du \(n) Minuten geblieben. Darum kommt es öfter.", ptBR: "Você ficou \(n) minutos da última vez, então aparece mais.")
    }

    private func weekday(_ offset: Int) -> String {
        let format = DateFormatter()
        format.locale = Locale(identifier: L10n.lang)
        format.setLocalizedDateFormatFromTemplate("EEE")
        return format.string(from: Calendar.current.date(byAdding: .day, value: offset, to: Date()) ?? Date())
    }

    private func isNew(_ sit: ElderPath.Sit, at index: Int) -> Bool {
        let kind = sit.kind == "stroll" ? "walk" : sit.kind
        return (sit.isWork || sit.kind == "stand") && !recent.contains { $0.kind == kind } && !days.prefix(index).contains { $0.kind == sit.kind }
    }

    var body: some View {
        ElderPanel(title: ElderScript.ui("sevendays"), text: why) {
            VStack(spacing: AstryxTokens.space.s2) {
                ForEach(Array(days.enumerated()), id: \.offset) { index, sit in
                    let lit = sit.kind == favorite?.kind
                    let named = sit.isWork || sit.kind == "stand"
                    HStack(spacing: AstryxTokens.space.s3) {
                        Text(weekday(index)).bold()
                        Text(ElderScript.ui(named ? "t." + sit.kind : "sit") + (isNew(sit, at: index) ? ElderScript.ui("firsttime") : ""))
                            .frame(maxWidth: .infinity, alignment: .leading)
                        Text(lit && ["notice", "stroll"].contains(sit.kind) ? ElderScript.ui("always") : "\(sit.minutes) \(ElderScript.ui("minutes"))")
                    }
                    .font(ElderFont.label)
                    .foregroundStyle(lit ? ElderInk.leaf : ElderInk.words)
                    .padding(AstryxTokens.space.s3)
                    .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(lit ? ElderInk.lamp : ElderInk.veil))
                    .accessibilityElement(children: .combine)
                }
            }
            .accessibilityIdentifier("elder-week")
        } footer: {
            Button(ElderScript.ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-week-done")
        }
    }
}
