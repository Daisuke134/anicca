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
    @State private var consent = ElderRelief.ViewConsent(build: AnalyticsManager.shared.elderTestBuild)
    @State private var presented = false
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
            } else if case .pending = consent {
                ElderPanel(title: ElderReliefCopy.trialTitle) {
                    Text(ElderReliefCopy.trialNotice).font(ElderFont.small)
                    Button(ElderReliefCopy.keepLocal) { choose(false) }
                        .buttonStyle(ElderButtonStyle(quiet: true))
                        .accessibilityIdentifier("elder-relief-local")
                    Button(ElderReliefCopy.shareView) { choose(true) }
                        .buttonStyle(ElderButtonStyle(quiet: true))
                        .accessibilityIdentifier("elder-relief-share-view")
                } footer: { EmptyView() }
            } else {
                ElderPanel(title: ElderReliefCopy.prompt(worry: visit.worry == "none" ? nil : ui("w." + visit.worry))) {
                    ElderFace(face: "happy").frame(height: 110).accessibilityHidden(true)
                    if offeredBuild != nil {
                        Toggle(ElderReliefCopy.share, isOn: $share)
                            .font(ElderFont.small)
                            .accessibilityIdentifier("elder-relief-share")
                    } else {
                        Text(ElderReliefCopy.local).font(ElderFont.small)
                    }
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
                .onChange(of: phase) {
                    if $0 == .active { show($0) } else {
                        share = false
                        offeredBuild = nil
                        consent = .local
                    }
                }
            }
        }
    }

    private func choose(_ shareView: Bool) {
        guard phase == .active else { return }
        guard visit.current(ElderMemory.load(for: visit.owner)) else { onDone(false); return }
        consent.choose(share: shareView, currentBuild: AnalyticsManager.shared.elderTestBuild)
    }

    private func show(_ phase: ScenePhase) {
        guard phase == .active, !response.isClosed else {
            // 選択直後、問いの初回表示前に前面を離れた場合も許可を持ち越さない。
            if phase != .active { consent = .local }
            return
        }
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
        offeredBuild = consent.takeBuild(currentBuild: AnalyticsManager.shared.elderTestBuild)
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
