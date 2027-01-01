import SwiftUI

/// A check-in belongs to the account and first-day record that opened it.
struct ElderReliefView: View {
    struct Visit: Equatable {
        let owner: ChatClient.Owner
        let generation: UUID
        let firstDay: String
        let worry: String
        let milestone: Int
        let today: String

        @MainActor
        func belongs(_ memory: ElderMemory) -> Bool {
            ChatClient.currentOwner() == owner && AppState.shared.chatGeneration == generation
                && memory.firstDay == firstDay && memory.worry == worry
        }

        @MainActor
        func current(_ memory: ElderMemory) -> Bool {
            belongs(memory)
                && today == ElderRecord.dayKey() && memory.hardDay != today
                && memory.relief?.moneyDay != today
        }
    }

    @ObservedObject var record: ElderRecord
    let visit: Visit
    let onDone: (Bool) -> Void
    @Environment(\.scenePhase) private var phase
    @State private var presented = false
    @State private var shownAt: Date?
    /// 答えた時に送れる人だけに入る。nil なら「送ってよい」を出さない。
    @State private var offeredID: String?
    @State private var response = ElderRelief.Response()

    private var question: String { "relief_\(visit.milestone)" }

    var body: some View {
        Group {
            if let answer = response.answer {
                if offeredID != nil {
                    ElderPanel(title: ElderReliefCopy.reply(answer), face: "blink") {
                        Text(ElderReliefCopy.ask).font(ElderFont.small)
                    } footer: {
                        Button(ElderReliefCopy.send) { settle(send: true) }
                            .buttonStyle(ElderButtonStyle(quiet: true))
                            .accessibilityIdentifier("elder-relief-send")
                        Button(ElderReliefCopy.dontSend) { settle(send: false) }
                            .buttonStyle(ElderButtonStyle(quiet: true))
                            .accessibilityIdentifier("elder-relief-dont-send")
                    }
                } else {
                    ElderStage(face: "blink", text: ElderReliefCopy.reply(answer), speaker: false) {
                        Button(ui("next")) { onDone(answer == .heavier) }
                            .buttonStyle(ElderButtonStyle())
                            .accessibilityIdentifier("elder-relief-next")
                    }
                }
            } else {
                ElderPanel(title: ElderReliefCopy.prompt(worry: visit.worry == "none" ? nil : ui("w." + visit.worry))) {
                    ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
                    Text(ElderReliefCopy.local).font(ElderFont.small)
                    VStack(spacing: AstryxTokens.space.s3) {
                        ForEach(ElderRelief.Answer.allCases, id: \.rawValue) { choice in
                            Button(ElderReliefCopy.label(choice)) { submit(choice) }
                                .buttonStyle(ElderButtonStyle(quiet: true))
                                .accessibilityIdentifier("elder-relief-" + choice.rawValue)
                        }
                    }
                } footer: {
                    Button(ElderReliefCopy.skip) { submit(nil) }
                        .buttonStyle(ElderButtonStyle(faint: true))
                        .accessibilityIdentifier("elder-relief-skip")
                }
                .disabled(!presented || response.isClosed)
                .onAppear { show(phase) }
                .onChange(of: phase) { if $0 == .active { show($0) } }
            }
        }
    }

    private func show(_ phase: ScenePhase) {
        guard phase == .active, !response.isClosed else { return }
        guard visit.current(ElderMemory.load(for: visit.owner)),
              !RenewalNotice.scheduledToday(), RenewalNotice.due() == nil else {
            onDone(false)
            return
        }
        guard !presented else { return }
        var claimed = false
        let day = record.dayNumber
        record.remember { memory in
            guard visit.current(memory) else { return }
            var relief = memory.relief ?? ElderRelief()
            claimed = relief.claim(visit.milestone, day: day, worry: memory.worry,
                                   today: visit.today, hardDay: memory.hardDay)
            if claimed { memory.relief = relief }
        }
        guard claimed else { onDone(false); return }
        presented = true
        shownAt = Date()
    }

    private func submit(_ answer: ElderRelief.Answer?) {
        guard phase == .active, presented, response.submit(answer) else { return }
        guard let answer, visit.current(ElderMemory.load(for: visit.owner)) else {
            onDone(false)
            return
        }
        offeredID = AnalyticsManager.shared.reliefShareID
        if answer == .heavier { record.remember { $0.hardDay = visit.today } }
    }

    /// 「送ってよい」を押した人だけ、問いが出たことと答えを送る。つらい日の印は、送るかどうかに関わらず先に付けてある。
    private func settle(send: Bool) {
        guard phase == .active, !response.isSettled, let choice = response.answer else { return }
        let id = offeredID
        let answer = response.settle(send: send, offeredID: id, currentID: AnalyticsManager.shared.reliefShareID)
        if let answer, let id, let shownAt, visit.belongs(ElderMemory.load(for: visit.owner)) {
            record.remember { $0.relief?.recordSent(question, as: id) }
            V13Analytics.reliefAnswered(question, answer.rawValue, shownAt: shownAt)
        }
        onDone(choice == .heavier)
    }
}
