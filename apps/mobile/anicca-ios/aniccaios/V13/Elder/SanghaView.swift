import SwiftUI
import UIKit

/// In-app Buddhist "Sit Together" (Insight Timer pattern) and "Friend Streak" (Duolingo pattern, max 5).
/// Uses AstryxTokens, AstryxButtonStyle, AstryxSelectableStyle, `.astryxCard()`, `.astryxField()`,
/// and reuses Anicca's real ElderSitting timer and ElderRecord logging.
struct SanghaView: View {
    var initialURL: URL? = nil
    var onClose: (() -> Void)? = nil

    @Environment(\.scenePhase) private var phase
    @ObservedObject private var account = AppState.shared
    @StateObject private var store = SanghaStore()
    @StateObject private var realtime = SanghaRealtimeClient()
    @StateObject private var record = ElderRecord()

    private struct ActiveSit: Identifiable {
        let id = UUID()
        let plan: ElderPath.Sit
        let owner: ChatClient.Owner?
        let generation: UUID

        @MainActor init(plan: ElderPath.Sit) {
            self.plan = plan
            owner = ChatClient.currentOwner()
            generation = AppState.shared.chatGeneration
        }

        @MainActor var isCurrent: Bool {
            owner != nil && owner == ChatClient.currentOwner() && generation == AppState.shared.chatGeneration
        }
    }

    @State private var selectedMinutes = SitTogetherSchedule.defaultDuration
    @State private var activeSit: ActiveSit?
    @State private var showAddSheet = false
    @State private var codeInput = ""
    @State private var nameInput = ""
    @State private var addErrorText: String?
    @State private var shareItems: [Any] = []
    @State private var showShareSheet = false
    @State private var friendToRemove: FriendStreak?
    @State private var handledInitialURL = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: AstryxTokens.space.s5) {
                sitTogetherCard
                friendStreakSection
            }
            .padding(.horizontal, AstryxTokens.space.s4)
            .padding(.vertical, AstryxTokens.space.s4)
        }
        .background(AstryxTokens.color.backgroundBody.ignoresSafeArea())
        .navigationTitle(SanghaWords.navTitle)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            if let onClose {
                ToolbarItem(placement: .topBarTrailing) {
                    Button(SanghaWords.close, action: onClose)
                        .accessibilityIdentifier("sangha-close")
                }
            }
        }
        .onAppear {
            store.reload()
            record.reload()
            if let code = store.board?.myCode {
                realtime.joinRoom(myCode: code)
            }
            handleInitialURLIfNeeded()
            Task { await refreshRemoteFriendCheckins() }
        }
        .onDisappear {
            realtime.leaveRoom()
        }
        .onChange(of: account.chatGeneration) { _ in
            activeSit = nil
            realtime.leaveRoom()
            store.reload()
            if let code = store.board?.myCode { realtime.joinRoom(myCode: code) }
            record.reload()
        }
        .onChange(of: phase) { next in
            if next == .active {
                store.syncFromPracticeLog()
                record.reload()
                Task { await refreshRemoteFriendCheckins() }
            }
        }
        .fullScreenCover(item: $activeSit) { session in
            SitTogetherSessionView(
                plan: session.plan,
                record: record,
                realtime: realtime,
                myCode: store.board?.myCode ?? "",
                isCurrent: { session.isCurrent },
                onFinished: { completed in
                    guard activeSit?.id == session.id else { return }
                    if completed, session.isCurrent {
                        store.recordTogetherSit()
                        if let code = store.board?.myCode {
                            let day = ElderRecord.dayKey()
                            Task { @MainActor in
                                guard session.isCurrent, store.board?.myCode == code else { return }
                                await realtime.publishDailyCheckin(myCode: code, day: day)
                            }
                        }
                    }
                    activeSit = nil
                }
            )
        }
        .sheet(isPresented: $showAddSheet) {
            addFriendSheet
        }
        .sheet(isPresented: $showShareSheet) {
            ShareSheet(items: shareItems)
        }
        .confirmationDialog(
            SanghaWords.removeConfirmTitle,
            isPresented: Binding(
                get: { friendToRemove != nil },
                set: { if !$0 { friendToRemove = nil } }
            ),
            titleVisibility: .visible
        ) {
            if let friend = friendToRemove {
                Button(SanghaWords.removeFriend, role: .destructive) {
                    store.removeFriend(code: friend.id)
                    friendToRemove = nil
                }
            }
            Button(SanghaWords.cancel, role: .cancel) { friendToRemove = nil }
        }
        .background(Color.clear.accessibilityIdentifier("v13-sangha-screen"))
    }

    private var sitTogetherCard: some View {
        let slot = SitTogetherSchedule.nextBell(after: Date())
        let slotText = SanghaWords.nextBellSlot(
            SitTogetherSchedule.formattedTime(slot.start),
            inMinutes: slot.minutesUntil
        )

        return VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            Text(SanghaWords.sitSectionTitle)
                .font(AstryxTokens.font.heading3)
                .foregroundStyle(AstryxTokens.color.heading)
                .accessibilityAddTraits(.isHeader)

            Text(SanghaWords.sitSectionSubtitle)
                .font(AstryxTokens.font.supporting)
                .foregroundStyle(AstryxTokens.color.textSecondary)
                .fixedSize(horizontal: false, vertical: true)

            HStack(spacing: AstryxTokens.space.s2) {
                Image(systemName: "person.2.wave.2")
                    .foregroundStyle(AstryxTokens.color.iconAccent)
                    .accessibilityHidden(true)
                Text(presenceHeadline)
                    .font(AstryxTokens.font.label)
                    .foregroundStyle(AstryxTokens.color.textPrimary)
            }
            .accessibilityIdentifier("sangha-live-status")

            Text(slotText)
                .font(AstryxTokens.font.supporting)
                .foregroundStyle(AstryxTokens.color.textSecondary)
                .accessibilityIdentifier("sangha-next-bell")

            HStack(spacing: AstryxTokens.space.s2) {
                ForEach(SitTogetherSchedule.durations, id: \.self) { minutes in
                    Button(SanghaWords.minutesOption(minutes)) {
                        selectedMinutes = minutes
                    }
                    .buttonStyle(AstryxSelectableStyle(isSelected: selectedMinutes == minutes))
                    .accessibilityIdentifier("sangha-min-\(minutes)")
                }
            }

            Button(SanghaWords.startSitTogether) {
                activeSit = ActiveSit(plan: ElderPath.Sit(kind: "breath", minutes: selectedMinutes, full: selectedMinutes, chosen: true))
            }
            .buttonStyle(AstryxButtonStyle(variant: .primary))
            .accessibilityIdentifier("sangha-start-sit")
        }
        .astryxCard()
    }

    private var friendStreakSection: some View {
        let board = store.board
        let friends = board?.friends ?? []
        let today = ElderRecord.dayKey()

        return VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            HStack {
                Text(SanghaWords.friendSectionTitle)
                    .font(AstryxTokens.font.heading3)
                    .foregroundStyle(AstryxTokens.color.heading)
                    .accessibilityAddTraits(.isHeader)
                Spacer()
                Text(SanghaWords.slotProgress(friends.count, max: FriendStreakBoard.maxFriends))
                    .font(AstryxTokens.font.supporting)
                    .foregroundStyle(AstryxTokens.color.textSecondary)
                    .accessibilityIdentifier("sangha-friend-count")
            }

            Text(SanghaWords.friendSectionSubtitle)
                .font(AstryxTokens.font.supporting)
                .foregroundStyle(AstryxTokens.color.textSecondary)
                .fixedSize(horizontal: false, vertical: true)

            if let myCode = board?.myCode {
                HStack {
                    VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                        Text(SanghaWords.myCodeLabel)
                            .font(AstryxTokens.font.supporting)
                            .foregroundStyle(AstryxTokens.color.textSecondary)
                        Text(FriendStreakBoard.formattedCode(myCode))
                            .font(AstryxTokens.font.heading4.monospaced())
                            .foregroundStyle(AstryxTokens.color.textPrimary)
                            .accessibilityIdentifier("sangha-my-code")
                    }
                    Spacer()
                }
                .padding(AstryxTokens.space.s3)
                .background(
                    RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
                        .fill(AstryxTokens.color.backgroundMuted)
                )

                Button(SanghaWords.shareInviteButton) {
                    let link = SanghaLink.inviteURL(code: myCode, day: today, done: store.myDoneToday)
                    shareItems = [SanghaWords.inviteShareMessage(code: myCode, deepLink: link)]
                    showShareSheet = true
                }
                .buttonStyle(AstryxButtonStyle(variant: .secondary))
                .accessibilityIdentifier("sangha-share-invite")

                if board?.isFull == false {
                    Button(SanghaWords.addFriendButton) {
                        codeInput = ""
                        nameInput = ""
                        addErrorText = nil
                        showAddSheet = true
                    }
                    .buttonStyle(AstryxButtonStyle(variant: .ghost))
                    .accessibilityIdentifier("sangha-add-friend")
                }
            }

            if friends.isEmpty {
                Text(SanghaWords.emptyFriends)
                    .font(AstryxTokens.font.supporting)
                    .foregroundStyle(AstryxTokens.color.textSecondary)
                    .fixedSize(horizontal: false, vertical: true)
                    .padding(.top, AstryxTokens.space.s1)
                    .accessibilityIdentifier("sangha-empty-friends")
            } else {
                VStack(spacing: AstryxTokens.space.s3) {
                    ForEach(friends) { friend in
                        friendRow(friend, today: today, myCode: board?.myCode ?? "")
                    }
                }
            }
        }
        .astryxCard()
    }

    private func friendRow(_ friend: FriendStreak, today: String, myCode: String) -> some View {
        let summary = friend.summary(today: today)
        return VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
            HStack(alignment: .firstTextBaseline) {
                Text(friend.displayName)
                    .font(AstryxTokens.font.heading4)
                    .foregroundStyle(AstryxTokens.color.textPrimary)
                Spacer()
                Text(SanghaWords.sharedDays(summary.current))
                    .font(AstryxTokens.font.label)
                    .foregroundStyle(summary.current > 0 ? AstryxTokens.color.textAccent : AstryxTokens.color.textSecondary)
            }

            Text(SanghaWords.todayStatus(summary))
                .font(AstryxTokens.font.supporting)
                .foregroundStyle(AstryxTokens.color.textSecondary)

            switch summary.state {
            case .bothDone:
                Button(summary.rejoicedToday ? SanghaWords.rejoicedDone : SanghaWords.rejoiceButton) {
                    store.markRejoiced(code: friend.id, day: today)
                    realtime.sendRejoice(myCode: myCode)
                    ElderVoice.shared.bell()
                }
                .buttonStyle(AstryxButtonStyle(variant: .secondary))
                .disabled(summary.rejoicedToday)
                .accessibilityIdentifier("sangha-rejoice-\(friend.id)")

            case .waitingOnFriend:
                Button(SanghaWords.gentleNudgeButton) {
                    store.markNudged(code: friend.id, day: today)
                    let link = SanghaLink.inviteURL(code: myCode, day: today, done: true)
                    shareItems = [SanghaWords.gentleNudgeMessage(friendName: friend.displayName, myCode: myCode, deepLink: link)]
                    showShareSheet = true
                }
                .buttonStyle(AstryxButtonStyle(variant: .secondary))
                .accessibilityIdentifier("sangha-nudge-\(friend.id)")

            case .waitingOnMe, .openToday:
                Button(SanghaWords.startSitTogether) {
                    activeSit = ActiveSit(plan: ElderPath.Sit(kind: "breath", minutes: selectedMinutes, full: selectedMinutes, chosen: true))
                }
                .buttonStyle(AstryxButtonStyle(variant: .secondary))
            }

            HStack(spacing: AstryxTokens.space.s2) {
                if !summary.friendDoneToday {
                    Button(SanghaWords.markFriendDone) {
                        store.recordFriendPractice(code: friend.id, day: today)
                    }
                    .buttonStyle(AstryxButtonStyle(variant: .ghost))
                    .accessibilityIdentifier("sangha-friend-done-\(friend.id)")
                }
                Button(SanghaWords.removeFriend) {
                    friendToRemove = friend
                }
                .buttonStyle(AstryxButtonStyle(variant: .ghost))
                .accessibilityIdentifier("sangha-remove-\(friend.id)")
            }
        }
        .padding(AstryxTokens.space.s3)
        .background(
            RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
                .fill(AstryxTokens.color.backgroundMuted)
        )
        .accessibilityIdentifier("sangha-friend-row-\(friend.id)")
    }

    private var addFriendSheet: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: AstryxTokens.space.s4) {
                    VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                        Text(SanghaWords.codeFieldLabel)
                            .font(AstryxTokens.font.label)
                            .foregroundStyle(AstryxTokens.color.textPrimary)
                        TextField("ANICCA-XXXXXX", text: $codeInput)
                            .textInputAutocapitalization(.characters)
                            .autocorrectionDisabled()
                            .astryxField()
                            .accessibilityIdentifier("sangha-code-field")
                    }

                    VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
                        Text(SanghaWords.nameFieldLabel)
                            .font(AstryxTokens.font.label)
                            .foregroundStyle(AstryxTokens.color.textPrimary)
                        TextField("", text: $nameInput)
                            .astryxField()
                            .accessibilityIdentifier("sangha-name-field")
                    }

                    if let addErrorText {
                        Text(addErrorText)
                            .font(AstryxTokens.font.supporting)
                            .foregroundStyle(AstryxTokens.color.textError)
                            .accessibilityIdentifier("sangha-add-error")
                    }

                    Button(SanghaWords.connectConfirm) {
                        guard let parsed = SanghaLink.parseUserInput(codeInput) else {
                            addErrorText = SanghaWords.addError(.invalidCode)
                            return
                        }
                        let chosenName = nameInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                            ? parsed.name : nameInput
                        let result = store.addOrUpdateFriend(
                            rawCode: parsed.code,
                            name: chosenName,
                            friendDoneDay: parsed.done ? parsed.day : nil
                        )
                        if let error = SanghaWords.addError(result) {
                            addErrorText = error
                        } else {
                            showAddSheet = false
                        }
                    }
                    .buttonStyle(AstryxButtonStyle(variant: .primary))
                    .accessibilityIdentifier("sangha-connect-confirm")

                    Button(SanghaWords.cancel) {
                        showAddSheet = false
                    }
                    .buttonStyle(AstryxButtonStyle(variant: .ghost))
                }
                .padding(AstryxTokens.space.s4)
            }
            .background(AstryxTokens.color.backgroundBody.ignoresSafeArea())
            .navigationTitle(SanghaWords.addSheetTitle)
            .navigationBarTitleDisplayMode(.inline)
        }
    }

    private var presenceHeadline: String {
        switch realtime.presence.source {
        case let .live(count, _):
            return SanghaWords.liveSitters(count)
        case .localOnly:
            return SanghaWords.localSitStatus
        }
    }

    private func handleInitialURLIfNeeded() {
        guard !handledInitialURL, let initialURL, let link = SanghaLink.parse(initialURL) else { return }
        handledInitialURL = true
        switch link {
        case .friendInvite:
            _ = store.importLink(link)
        case .sitTogether(let minutes):
            if let minutes { selectedMinutes = minutes }
            activeSit = ActiveSit(plan: ElderPath.Sit(kind: "breath", minutes: selectedMinutes, full: selectedMinutes, chosen: true))
        case .openBoard:
            break
        }
    }

    private func refreshRemoteFriendCheckins() async {
        guard let friends = store.board?.friends, !friends.isEmpty else { return }
        let today = ElderRecord.dayKey()
        guard let owner = ChatClient.currentOwner() else { return }
        let generation = AppState.shared.chatGeneration
        let completedCodes = await realtime.fetchFriendCheckins(codes: friends.map(\.id), day: today)
        guard owner == ChatClient.currentOwner(), generation == AppState.shared.chatGeneration else { return }
        for code in completedCodes {
            store.recordFriendPractice(code: code, day: today)
        }
    }
}

/// Real sitting session inside Sit Together, reusing Anicca's ElderSitting, ElderStage,
/// ElderVoice bell, and ElderRecord logging, plus live presence & post-sit rejoicing (随喜).
private struct SitTogetherSessionView: View {
    let plan: ElderPath.Sit
    @ObservedObject var record: ElderRecord
    @ObservedObject var realtime: SanghaRealtimeClient
    let myCode: String
    let isCurrent: @MainActor () -> Bool
    let onFinished: (_ completed: Bool) -> Void

    @StateObject private var sitting: ElderSitting
    @State private var notices = ElderNotices()
    @State private var workConsent: PracticeSync.WorkConsent?
    @State private var early = false
    @State private var counted = false
    @State private var recorded = false
    @State private var rejoiced = false

    init(plan: ElderPath.Sit, record: ElderRecord, realtime: SanghaRealtimeClient, myCode: String,
         isCurrent: @escaping @MainActor () -> Bool, onFinished: @escaping (Bool) -> Void) {
        self.plan = plan
        self.record = record
        self.realtime = realtime
        self.myCode = myCode
        self.isCurrent = isCurrent
        self.onFinished = onFinished
        _sitting = StateObject(wrappedValue: ElderSitting(plan))
    }

    var body: some View {
        Group {
            if sitting.phase == .finished {
                ElderPanel(title: SanghaWords.sitFinishedTitle, text: SanghaWords.sitFinishedBody) {
                    ElderPicture(face: "laughing", width: AstryxTokens.space.s12 * 3)
                    Text(togetherLine(Int(sitting.elapsed)))
                        .font(ElderFont.words)
                        .elderThick()
                        .multilineTextAlignment(.center)
                    if notices.own + notices.called > 0 {
                        Text(returnedLine(notices.own + notices.called))
                            .font(ElderFont.label)
                            .foregroundStyle(ElderInk.soft)
                            .multilineTextAlignment(.center)
                    }
                } footer: {
                    Button(rejoiced ? SanghaWords.rejoicedDone : SanghaWords.sendRejoice) {
                        guard isCurrent(), recorded else { return }
                        rejoiced = true
                        realtime.sendRejoice(myCode: myCode)
                        ElderVoice.shared.bell()
                    }
                    .buttonStyle(ElderButtonStyle(quiet: true))
                    .disabled(rejoiced)
                    .accessibilityIdentifier("sangha-sit-rejoice")

                    Button(ui("next")) {
                        onFinished(!early && recorded && isCurrent())
                    }
                    .buttonStyle(ElderButtonStyle())
                    .accessibilityIdentifier("sangha-sit-done")
                }
                .overlay { ElderJoy(drops: !early) }
            } else {
                ElderStage(
                    scene: .now,
                    face: "blink",
                    text: sitting.paused ? ui("paused") : SanghaWords.sitTogetherInProgress,
                    deep: true,
                    ring: sitting.total > 0 ? sitting.elapsed / sitting.total : nil,
                    speaker: false,
                    joy: sitting.phase == .running ? ElderJoy(drops: false) : nil,
                    plain: true,
                    tall: true
                ) {
                    VStack(spacing: AstryxTokens.space.s2) {
                        if case let .live(count, _) = realtime.presence.source {
                            Text(SanghaWords.liveSitters(count))
                                .font(ElderFont.small)
                                .foregroundStyle(ElderInk.soft)
                                .padding(.top, AstryxTokens.space.s4)
                        }
                    }
                } footer: {
                    VStack(spacing: AstryxTokens.space.s3) {
                        Text(remainingText)
                            .font(ElderFont.big.monospacedDigit())
                            .foregroundStyle(ElderInk.soft)
                            .accessibilityIdentifier("sangha-sit-timer")
                        if sitting.paused {
                            Button(ui("goon"), action: sitting.resume)
                                .buttonStyle(ElderButtonStyle(big: true))
                        } else {
                            Button(ui("noticed"), action: tapNotice)
                                .buttonStyle(ElderButtonStyle(big: true))
                                .accessibilityIdentifier("sangha-sit-notice")
                        }
                        Button(ui("stophere"), action: stopEarly)
                            .buttonStyle(ElderButtonStyle(faint: true))
                            .accessibilityIdentifier("sangha-sit-stop")
                    }
                }
            }
        }
        .task {
            guard isCurrent() else { return }
            if sitting.phase == .preparing { workConsent = PracticeSync.shared.workConsent() }
            await sitting.begin()
        }
        .onChange(of: sitting.phase) { phase in
            if phase == .finished, !early { recordSession(Int(sitting.elapsed), interrupted: false) }
        }
        .onDisappear {
            if sitting.phase == .running {
                recordSession(sitting.stop(), interrupted: true)
            } else if sitting.phase == .finished, !early {
                recordSession(Int(sitting.elapsed), interrupted: false)
            }
            ElderVoice.shared.hush()
        }
    }

    private var remainingText: String {
        let left = max(0, Int((sitting.total - sitting.elapsed).rounded(.up)))
        return String(format: "%d:%02d", left / 60, left % 60)
    }

    private func tapNotice() {
        guard sitting.phase == .running, !sitting.paused else { return }
        notices.tap(at: sitting.responseTime(), bells: sitting.bells)
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        ElderVoice.shared.drop(inSitting: true)
    }

    private func stopEarly() {
        guard sitting.phase != .finished else { return }
        let seconds = sitting.stop()
        early = seconds < 30
        recordSession(seconds, interrupted: early)
        ElderVoice.shared.bell()
        if early {
            onFinished(false)
        }
    }

    private func keepNotices() {
        guard notices.own + notices.called > 0 else { return }
        record.recordWorkNotices(own: notices.own, called: notices.called)
    }

    private func recordSession(_ seconds: Int, interrupted: Bool) {
        guard !counted else { return }
        counted = true
        guard let start = ElderRecord.endSitting(sitting.sittingID, seconds: seconds), isCurrent() else { return }
        recorded = true
        notices.finish(at: sitting.elapsed, bells: sitting.bells)
        PracticeSync.shared.recordWork(workConsent, id: sitting.sittingID, kind: "shared", start: start,
                                       seconds: seconds, completed: !interrupted && sitting.elapsed >= sitting.total,
                                       reactions: notices.reactionMS)
        keepNotices()
        let minutes = record.sat(seconds: seconds, finished: !interrupted)
        if seconds >= 30 {
            ElderRecord.practised(.sit, seconds: seconds, minutes: minutes, as: "breath", start: start, early: interrupted)
        }
    }
}
