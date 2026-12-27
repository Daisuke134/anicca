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
        func current(_ memory: ElderMemory) -> Bool {
            ChatClient.currentOwner() == owner && AppState.shared.chatGeneration == generation
                && memory.firstDay == firstDay && memory.worry == worry
                && today == ElderRecord.dayKey() && memory.hardDay != today
                && memory.relief?.moneyDay != today
        }
    }

    @ObservedObject var record: ElderRecord
    let visit: Visit
    let onDone: (Bool) -> Void
    @Environment(\.scenePhase) private var phase
    @State private var presented = false
    @State private var invitationBuild: String?
    @State private var offeredBuild: String?
    @State private var share = false
    @State private var response = ElderRelief.Response()

    private var question: String { "relief_\(visit.milestone)" }

    var body: some View {
        Group {
            if let answer = response.answer {
                ElderStage(face: "blink", text: ElderReliefCopy.reply(answer), speaker: false) {
                    Button(ui("next")) { onDone(answer == .heavier) }
                        .buttonStyle(ElderButtonStyle())
                        .accessibilityIdentifier("elder-relief-next")
                }
            } else if invitationBuild != nil {
                ElderPanel(title: ElderReliefCopy.permission) {
                    Text(ElderReliefCopy.invitation).font(ElderFont.small)
                        .fixedSize(horizontal: false, vertical: true)
                    Button(ElderReliefCopy.onDevice) { show(phase, shareView: false) }
                        .buttonStyle(ElderButtonStyle(quiet: true))
                        .accessibilityIdentifier("elder-relief-local")
                    Button(ElderReliefCopy.allowView) { show(phase, shareView: true) }
                        .buttonStyle(ElderButtonStyle(quiet: true))
                        .accessibilityIdentifier("elder-relief-allow-view")
                } footer: { EmptyView() }
            } else if presented {
                ElderPanel(title: ElderReliefCopy.prompt(worry: visit.worry == "none" ? nil : ui("w." + visit.worry))) {
                    ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
                    if offeredBuild != nil {
                        Text(ElderReliefCopy.trialNotice).font(ElderFont.small)
                        Toggle(ElderReliefCopy.share, isOn: $share)
                            .font(ElderFont.small)
                            .accessibilityIdentifier("elder-relief-share")
                    } else {
                        Text(ElderReliefCopy.local).font(ElderFont.small)
                    }
                    ForEach(ElderRelief.Answer.allCases, id: \.rawValue) { choice in
                        Button(ElderReliefCopy.label(choice)) { submit(choice) }
                            .buttonStyle(ElderButtonStyle(quiet: true))
                            .accessibilityIdentifier("elder-relief-" + choice.rawValue)
                    }
                } footer: {
                    Button(ElderReliefCopy.skip) { submit(nil) }
                        .buttonStyle(ElderButtonStyle(faint: true))
                        .accessibilityIdentifier("elder-relief-skip")
                }
                .disabled(response.isClosed)
            } else {
                Color.clear
            }
        }
        .onAppear { show(phase) }
        .onChange(of: phase) { if $0 == .active { show($0) } else { share = false } }
    }

    private func show(_ phase: ScenePhase, shareView: Bool? = nil) {
        guard phase == .active, !response.isClosed else { return }
        guard visit.current(ElderMemory.load(for: visit.owner)),
              !RenewalNotice.scheduledToday(), RenewalNotice.due() == nil else {
            onDone(false)
            return
        }
        guard !presented else { return }
        let build = AnalyticsManager.shared.elderTestBuild
        if shareView == nil, let build {
            invitationBuild = build
            return
        }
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
        offeredBuild = shareView == true && invitationBuild == build ? build : nil
        invitationBuild = nil
        presented = true
        if offeredBuild != nil { V13Analytics.offered(question, textOnly: true) }
    }

    private func submit(_ answer: ElderRelief.Answer?) {
        guard phase == .active, presented, response.submit(answer) else { return }
        guard let answer, visit.current(ElderMemory.load(for: visit.owner)) else {
            onDone(false)
            return
        }
        if response.shareable(optedIn: share, offeredBuild: offeredBuild,
                              currentBuild: AnalyticsManager.shared.elderTestBuild) {
            V13Analytics.answered(question, answer.rawValue)
        }
        if answer == .heavier { record.remember { $0.hardDay = visit.today } }
    }
}
