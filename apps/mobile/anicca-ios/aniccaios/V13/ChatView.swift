import SwiftUI
import UIKit
import StoreKit
import Combine

extension ChatLocalHistory {
    @MainActor static func active() -> ChatLocalHistory? {
        let subject: String
        switch ChatClient.currentOwner() {
        case .member(let id): subject = "member|" + id
        case .guest(let id): subject = "guest|" + id
        case nil: return nil
        }
        return ChatLocalHistory(subject: subject, generation: AppState.shared.chatGeneration)
    }
}

enum ChatScrollCommand: Equatable, Sendable {
    case none
    case scrollToBottom(animated: Bool)
}

/// Pure scroll and motion policy for ChatView.
/// Preserves the reader's position when scrolled up into history and suppresses
/// animation whenever iOS Reduce Motion is active.
struct ChatScrollPolicy: Equatable, Sendable {
    static let defaultBottomPinThreshold: CGFloat = 48
    static let defaultUserScrollUpTolerance: CGFloat = 8

    let bottomPinThreshold: CGFloat
    let userScrollUpTolerance: CGFloat

    private(set) var isPinnedToBottom: Bool = true
    private(set) var hasUnreadBelow: Bool = false
    private(set) var hasPerformedInitialScroll: Bool = false
    private(set) var pinnedScrollOffset: CGFloat = 0
    private(set) var lastScrollOffset: CGFloat = 0

    init(
        bottomPinThreshold: CGFloat = ChatScrollPolicy.defaultBottomPinThreshold,
        userScrollUpTolerance: CGFloat = ChatScrollPolicy.defaultUserScrollUpTolerance
    ) {
        self.bottomPinThreshold = bottomPinThreshold
        self.userScrollUpTolerance = userScrollUpTolerance
    }

    var showJumpToLatest: Bool {
        !isPinnedToBottom && hasUnreadBelow
    }

    static func shouldAnimate(reduceMotion: Bool) -> Bool {
        !reduceMotion
    }

    mutating func updateGeometry(contentHeight: CGFloat, contentMaxY: CGFloat, viewportHeight: CGFloat) {
        guard viewportHeight > 0, contentHeight > 0 else { return }
        let distanceFromBottom = max(0, contentMaxY - viewportHeight)
        let scrollOffset = max(0, contentHeight - contentMaxY)
        lastScrollOffset = scrollOffset

        if contentHeight <= viewportHeight + 1 || distanceFromBottom <= bottomPinThreshold {
            isPinnedToBottom = true
            hasUnreadBelow = false
            pinnedScrollOffset = scrollOffset
            return
        }

        if isPinnedToBottom {
            // Only unpin when the reader moved upward from their anchored offset;
            // content growth or keyboard resize keeps the anchor intact.
            if scrollOffset + userScrollUpTolerance < pinnedScrollOffset {
                isPinnedToBottom = false
            } else if scrollOffset > pinnedScrollOffset {
                pinnedScrollOffset = scrollOffset
            }
        }
    }

    mutating func onAppear(hasMessages: Bool) -> ChatScrollCommand {
        guard !hasPerformedInitialScroll else { return .none }
        hasPerformedInitialScroll = true
        guard hasMessages, isPinnedToBottom else { return .none }
        return .scrollToBottom(animated: false)
    }

    mutating func onMessagesChanged(
        previousCount: Int,
        newCount: Int,
        previousLastID: UUID?,
        newLastID: UUID?,
        newLastFromUser: Bool,
        reduceMotion: Bool
    ) -> ChatScrollCommand {
        let appended = newCount >= previousCount && newLastID != nil && newLastID != previousLastID
        guard appended else { return .none }
        if newLastFromUser {
            isPinnedToBottom = true
            hasUnreadBelow = false
            pinnedScrollOffset = lastScrollOffset
            return .scrollToBottom(animated: Self.shouldAnimate(reduceMotion: reduceMotion))
        }
        guard isPinnedToBottom else {
            hasUnreadBelow = true
            return .none
        }
        return .scrollToBottom(animated: Self.shouldAnimate(reduceMotion: reduceMotion))
    }

    mutating func onPendingChanged(pending: Int, reduceMotion: Bool) -> ChatScrollCommand {
        guard pending > 0, isPinnedToBottom else { return .none }
        return .scrollToBottom(animated: Self.shouldAnimate(reduceMotion: reduceMotion))
    }

    mutating func onInviteAnchorChanged() -> ChatScrollCommand {
        guard isPinnedToBottom else { return .none }
        return .scrollToBottom(animated: false)
    }

    mutating func onKeyboardOrFocus(focused: Bool) -> ChatScrollCommand {
        guard focused, isPinnedToBottom else { return .none }
        return .scrollToBottom(animated: false)
    }

    mutating func jumpToLatest(reduceMotion: Bool) -> ChatScrollCommand {
        isPinnedToBottom = true
        hasUnreadBelow = false
        pinnedScrollOffset = lastScrollOffset
        return .scrollToBottom(animated: Self.shouldAnimate(reduceMotion: reduceMotion))
    }
}

enum ChatExposure {
    static func visible(_ frame: CGRect, header: CGFloat, height: CGFloat, foreground: Bool) -> Bool {
        guard foreground, !frame.isEmpty, height > header else { return false }
        let overlap = min(frame.maxY, height) - max(frame.minY, header)
        return overlap >= min(20, frame.height)
    }
}

@MainActor
final class ChatScrollTracker: ObservableObject {
    private(set) var policy: ChatScrollPolicy
    @Published private(set) var showJumpToLatest: Bool = false

    @Published private(set) var viewportHeight: CGFloat = 0
    private var contentFrame: CGRect = .zero
    private var observedMessageCount: Int
    private var observedLastMessageID: UUID?

    init(
        initialMessageCount: Int = 0,
        initialLastMessageID: UUID? = nil,
        policy: ChatScrollPolicy = ChatScrollPolicy()
    ) {
        self.observedMessageCount = initialMessageCount
        self.observedLastMessageID = initialLastMessageID
        self.policy = policy
        self.showJumpToLatest = policy.showJumpToLatest
    }

    func updateViewportHeight(_ height: CGFloat) {
        guard height != viewportHeight else { return }
        viewportHeight = height
        applyGeometry()
    }

    func updateContentFrame(_ frame: CGRect) {
        guard frame != contentFrame else { return }
        contentFrame = frame
        applyGeometry()
    }

    private func applyGeometry() {
        policy.updateGeometry(
            contentHeight: contentFrame.height,
            contentMaxY: contentFrame.maxY,
            viewportHeight: viewportHeight
        )
        syncPublished()
    }

    func onAppear(messageCount: Int, lastMessageID: UUID?) -> ChatScrollCommand {
        if !policy.hasPerformedInitialScroll {
            observedMessageCount = messageCount
            observedLastMessageID = lastMessageID
        }
        let command = policy.onAppear(hasMessages: messageCount > 0)
        syncPublished()
        return command
    }

    func onMessagesChanged(
        count: Int,
        lastID: UUID?,
        lastFromUser: Bool,
        reduceMotion: Bool
    ) -> ChatScrollCommand {
        let command = policy.onMessagesChanged(
            previousCount: observedMessageCount,
            newCount: count,
            previousLastID: observedLastMessageID,
            newLastID: lastID,
            newLastFromUser: lastFromUser,
            reduceMotion: reduceMotion
        )
        observedMessageCount = count
        observedLastMessageID = lastID
        syncPublished()
        return command
    }

    func onPendingChanged(pending: Int, reduceMotion: Bool) -> ChatScrollCommand {
        let command = policy.onPendingChanged(pending: pending, reduceMotion: reduceMotion)
        syncPublished()
        return command
    }

    func onInviteAnchorChanged() -> ChatScrollCommand {
        let command = policy.onInviteAnchorChanged()
        syncPublished()
        return command
    }

    func onKeyboardOrFocus(focused: Bool) -> ChatScrollCommand {
        let command = policy.onKeyboardOrFocus(focused: focused)
        syncPublished()
        return command
    }

    func jumpToLatest(reduceMotion: Bool) -> ChatScrollCommand {
        let command = policy.jumpToLatest(reduceMotion: reduceMotion)
        syncPublished()
        return command
    }

    private func syncPublished() {
        let next = policy.showJumpToLatest
        if showJumpToLatest != next {
            showJumpToLatest = next
        }
    }
}

/// The conversation stays readable while controls float above it.
struct ChatView: View {
    @EnvironmentObject private var state: OnboardingState
    @State private var draft = ""
    @State private var composerID = UUID()
    @State private var inviteAfter: UUID?
    @State private var messages: [ChatMessage]
    // 非ターンバイターン(Muse式): 返答を待たずに次を送れる。pending=応答待ちの数。
    @State private var outbox = ChatOutbox()
    private var pending: Int { outbox.pending }
    @Binding private var showVoice: Bool
    @State private var quietTurns: Set<UUID> = []
    @State private var comedyCheckIn: UUID?
    // Research IDs never leave the decision-record path. Do not persist invitations in chat history.
    private struct PendingExposure {
        let permission: DecisionRecorder.SurveyPermission?
        let proof: ChatDecisionReceipt?
        let priorTurns: Int
    }
    @State private var unseen: [UUID: (attemptID: UUID, exposure: PendingExposure)] = [:]
    @Environment(\.scenePhase) private var scenePhase
    @State private var chatPresented = false
    @State private var researchReplyID: String?
    @State private var benefit: (id: UUID, invitation: ReplyBenefit)?
    @State private var verifiedReply: UUID?
    private let history: ChatLocalHistory?
    @State private var productionVerified: Bool?
    @State private var awaitingVerification: [(id: UUID, exposure: PendingExposure, shown: Date, responded: Date?)] = []
    @State private var showFeedbackSheet = false
    @State private var showSurveySheet = false
    private var active: Bool { history?.isCurrent(AppState.shared.chatGeneration) == true }
    @State private var checkInReply: String?
    private let onGift: () -> Void
    private let onPractice: () -> Void
    @State private var practice: PracticeLog?
    @State private var practiceCheckIn: PracticeCheckIn.Kind?

    @MainActor init(showVoice: Binding<Bool>, onGift: @escaping () -> Void = {}, onPractice: @escaping () -> Void = {}) {
        _showVoice = showVoice
        self.onGift = onGift
        self.onPractice = onPractice
        let scope = ChatLocalHistory.active()
        self.history = scope
        _messages = State(initialValue: Self.loadMessages(scope))
    }

    // Check again inside the client's asynchronous credential and retry path.
    private func client(for base: URL) -> ChatClient {
        let scope = history
        var client = ChatClient(baseURL: base)
        client.identity = {
            guard scope?.isCurrent(AppState.shared.chatGeneration) == true else { return nil }
            return ChatClient.currentOwner()
        }
        return client
    }

    @StateObject private var scrollTracker = ChatScrollTracker()
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var focused: Bool

    private static let scrollSpaceName = "v13-chat-scroll"

    private func performMotion(_ update: () -> Void) {
        if ChatScrollPolicy.shouldAnimate(reduceMotion: reduceMotion) {
            withAnimation { update() }
        } else {
            var transaction = Transaction()
            transaction.disablesAnimations = true
            withTransaction(transaction, update)
        }
    }

    private func applyScroll(_ command: ChatScrollCommand, with proxy: ScrollViewProxy) {
        guard case .scrollToBottom(let animated) = command else { return }
        if animated && ChatScrollPolicy.shouldAnimate(reduceMotion: reduceMotion) {
            withAnimation { proxy.scrollTo("bottom", anchor: .bottom) }
        } else {
            var transaction = Transaction()
            transaction.disablesAnimations = true
            withTransaction(transaction) {
                proxy.scrollTo("bottom", anchor: .bottom)
            }
        }
    }

    private struct ChatMessage: Identifiable, Equatable, Codable {
        var id = UUID()
        let fromUser: Bool
        let text: String
        var sentAt: Date? = Date()  // Earlier histories decode missing times as nil.
        var isComedy: Bool? = nil  // optional for existing histories
        var isOpening: Bool? = nil
    }

    private static func loadMessages(_ history: ChatLocalHistory?) -> [ChatMessage] {
        guard let d = history?.read(),
              let m = try? JSONDecoder().decode([ChatMessage].self, from: d) else { return [] }
        return m
    }
    private func persist() {
        if let d = try? JSONEncoder().encode(Array(messages.suffix(60))) {
            history?.save(d, current: AppState.shared.chatGeneration)
        }
    }
    /// 直近の往復をテキスト1本にして文脈に載せる(サーバーは単発メッセージ+文脈のみ受け取るため)
    /// オンボ回答からサーバー側のツインを作る(サーバーが受理=200のときだけ済みにする。失敗なら次回また試す)。
    private func syncTwinIfNeeded(base: URL) async {
        let key = "anicca.twin.synced.v1"
        if UserDefaults.standard.bool(forKey: key) { return }
        var a: [String: String] = [:]
        for (k, v) in state.answers where k.hasPrefix("b5_") || k == "risk" || k == "loss" { if let x = v.first { a[k] = x } }
        guard a.keys.contains(where: { $0.hasPrefix("b5_") }) else { return }
        // 選択肢ID("ow3")や日本語の表示文字列("5-7時間")ではなく、言語に依存しない意味値を送る。
        for (k, v) in OnboardingSemantics.semanticAnswers(answers: state.answers) { a[k] = v }
        if let band = OnboardingSemantics.sleepBand(state.answers["sleep"]?.first) {
            a["sleep"] = band        // サーバーのプロフィールは "sleep" を読む
            a["sleep_band"] = band   // 時間帯そのもの(将来のクライアント用)
        }
        // 名前・年齢・性別は送らない。目標文は同意の範囲内(同意画面に明記)でだけ送る。
        if active, await client(for: base).createTwin(answers: a), active { UserDefaults.standard.set(true, forKey: key) }
    }

    private func recentChat() -> String {
        let t = messages.filter { $0.isComedy != true }.suffix(6).map { ($0.fromUser ? "U: " : "A: ") + $0.text }.joined(separator: " | ")
        return String(t.suffix(700))
    }

    private var greeting: String {
        let name = state.name.trimmingCharacters(in: .whitespacesAndNewlines)
        let hello = L10n.t6(
            ko: name.isEmpty ? "안녕하세요." : "안녕하세요, \(name)님.",
            ja: name.isEmpty ? "こんにちは。" : "こんにちは、\(name)。",
            en: name.isEmpty ? "Hi!" : "Hi, \(name)!",
            es: name.isEmpty ? "¡Hola!" : "¡Hola, \(name)!",
            fr: name.isEmpty ? "Bonjour !" : "Bonjour, \(name) !",
            de: name.isEmpty ? "Hallo!" : "Hallo, \(name)!",
            ptBR: name.isEmpty ? "Oi!" : "Oi, \(name)!")
        return hello + "\n" + L10n.t6(ko: "테라와다 불교의 가르침을 바탕으로 이야기하는 AI 노스님 아니짜입니다.",
            ja: "テーラワーダ仏教の教えをもとに話す、AI長老のアニッチャです。",
            en: "I’m Anicca, an AI elder guided by Theravada Buddhism.",
            es: "Soy Anicca, un anciano de IA inspirado en el budismo theravada.",
            fr: "Je suis Anicca, un ancien, une IA qui s’inspire du bouddhisme theravāda pour te guider.",
            de: "Ich bin Anicca, ein KI-Ältester, der dich mit Lehren aus dem Theravada-Buddhismus begleitet.",
            ptBR: "Sou Anicca, um ancião de IA inspirado no budismo theravada.")
    }

    private var canOpenConversation: Bool {
        chatInFront && ConsentStore.agreed && !ReminderPlanner.isPaused &&
            draft.isEmpty && !focused && pending == 0 && outbox.failed.isEmpty &&
            scrollTracker.policy.isPinnedToBottom
    }

    @MainActor private func offerOpening() async {
        let now = Date()
        let prior = messages.last?.id
        let revision = ConsentStore.revision()
        guard canOpenConversation, !Task.isCancelled,
              let base = ManagerConfig.baseURL, let history,
              history.canClaimOpening(now: now, last: messages.last?.sentAt) else { return }
        let band = PersonalizedNudgeSelector.TimeBand.band(forHour: Calendar.current.component(.hour, from: now))
        let preference = DailyWordPlan.current?.theme.preference ?? AppState.shared.syntheticUser.conditioningProfile.desiredState
        let id = UUID()
        guard let text = await client(for: base).opening(id: id, language: L10n.lang,
                                                        timeBand: band.rawValue, preference: preference,
                                                        authorized: { firstAttempt in
            guard !Task.isCancelled, canOpenConversation, ConsentStore.revision() == revision,
                  Calendar.current.isDateInToday(now), messages.last?.id == prior else { return false }
            return !firstAttempt || history.claimOpening(now: Date(), last: messages.last?.sentAt)
        }),
              !Task.isCancelled, canOpenConversation, revision == ConsentStore.revision(),
              Calendar.current.isDateInToday(now), messages.last?.id == prior else { return }
        // This is context for "what do you mean?", not a response to an earlier study invitation.
        researchReplyID = nil
        stimulusId = nil
        messages.append(ChatMessage(id: id, fromUser: false, text: text, isOpening: true))
        persist()
        ReminderPlanner.recordProactiveMessage()
    }

    /// 通知を押して来た本人に、その文を長老の発言として見せる。続けて意味を聞けば recent_chat に入る。
    @MainActor private func showOpenedWord() {
        guard active, ConsentStore.agreed, let word = ReminderPlanner.openedWord else { return }
        let id = ReminderPlanner.openedID.flatMap(ReminderPlanner.messageID) ?? UUID()
        ReminderPlanner.openedWord = nil
        ReminderPlanner.openedID = nil
        guard messages.last?.text != word, !messages.contains(where: { $0.id == id }) else { return }
        researchReplyID = nil
        stimulusId = nil
        messages.append(ChatMessage(id: id, fromUser: false, text: word, isOpening: true))
        persist()
        ReminderPlanner.recordProactiveMessage()
    }

    /// 押さなかった通知の文も、届いた時刻の場所に長老の発言として残す。
    @MainActor private func collectDeliveredWords() async {
        guard active, ConsentStore.agreed else { return }
        let words = await ReminderPlanner.deliveredWords()
        guard active, !Task.isCancelled else { return }
        let known = Set(messages.map(\.id))
        let missing = words.filter { !known.contains($0.id) }
        guard !missing.isEmpty else { return }
        var updated = messages
        for word in missing {
            let place = updated.firstIndex { ($0.sentAt ?? .distantPast) > word.date } ?? updated.endIndex
            updated.insert(ChatMessage(id: word.id, fromUser: false, text: word.text, sentAt: word.date, isOpening: true), at: place)
        }
        researchReplyID = nil
        stimulusId = nil
        messages = updated
        persist()
    }

    private var today: String { PracticeView.dayFormat.string(from: Date()) }

    /// 記録を読み直し、いまの時刻に合う声かけがあれば出す。答えている途中の札は取り替えない。
    @MainActor private func refreshPractice(offer: Bool) {
        guard active else { return }
        practice = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)
        guard offer else { return }
        if practiceCheckIn == .aware { practiceCheckIn = nil }
        guard practiceCheckIn == nil, let practice, ConsentStore.agreed, !ReminderPlanner.isPaused,
              let kind = PracticeCheckIn.due(hour: Calendar.current.component(.hour, from: Date()),
                                             day: practice.days[today] ?? .init()),
              !practice.isClosed(kind.rawValue, on: today) else { return }
        practiceCheckIn = kind
    }

    @MainActor private func recordPractice(_ change: (inout PracticeLog.Day) -> Void) {
        guard active, var log = PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration) else { return }
        var day = log.days[today] ?? .init()
        change(&day)
        log.save(day, for: today, current: AppState.shared.chatGeneration)
        practice = log
    }

    @ViewBuilder private var streakStrip: some View {
        if !focused, let practice {
            PracticeStreakStrip(streaks: PracticeProgress(days: practice.days, today: today).streaks, onOpen: onPractice)
        }
    }

    @ViewBuilder private var checkInCard: some View {
        if let kind = practiceCheckIn, crisisMessageID == nil, let practice {
            PracticeCheckInCard(kind: kind, day: practice.days[today] ?? .init(),
                                streaks: PracticeProgress(days: practice.days, today: today).streaks,
                                record: { change in recordPractice(change) },
                                onDetails: onPractice, onClose: { closeCheckIn() })
                .padding(.vertical, AstryxTokens.space.s1_5)
        }
    }

    @MainActor private func closeCheckIn() {
        if let kind = practiceCheckIn { practice?.close(kind.rawValue, on: today, current: AppState.shared.chatGeneration) }
        performMotion { practiceCheckIn = nil }
    }

    private var headerHeight: CGFloat { focused ? 54 : 112 }

    private func dismissKeyboard() {
        focused = false
        UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
    }

    private func startsGroup(_ message: ChatMessage) -> Bool {
        guard let date = message.sentAt,
              let index = messages.firstIndex(where: { $0.id == message.id }) else { return false }
        guard index > 0, let prior = messages[index - 1].sentAt else { return true }
        return date.timeIntervalSince(prior) >= 300 || !Calendar.current.isDate(date, inSameDayAs: prior)
    }

    var body: some View {
        VStack(spacing: 0) {
            header
            streakStrip
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 5) {
                        bubble(greeting).accessibilityIdentifier("v13-chat-first-message")

                        if inviteAfter == nil { invitations }
                        ForEach(messages) { m in
                            if let date = m.sentAt, startsGroup(m) {
                                Text(date, style: .time)
                                    .font(.caption).foregroundStyle(.secondary)
                                    .frame(maxWidth: .infinity).padding(.vertical, 14)
                            }
                            if m.fromUser {
                                userBubble(m.text)
                                if m.id == crisisMessageID { CrisisSupportCard().padding(.vertical, AstryxTokens.space.s1_5) }
                                if m.id == medicineMessageID, m.id != crisisMessageID { MedicineSupportCard().padding(.vertical, AstryxTokens.space.s1_5) }
                                if quietTurns.contains(m.id) {
                                    Text(L10n.t6(ko: "읽음 · 지금은 지켜보는 중", ja: "既読・いまは見守ります", en: "Read · giving you space",
                                        es: "Leído · Te doy tu espacio", fr: "Lu · Je te laisse un peu de temps",
                                        de: "Gelesen · Ich lasse dir Zeit", ptBR: "Lido · Vou te dar um tempo"))
                                        .font(.footnote).foregroundStyle(Theme.grey)
                                        .frame(maxWidth: .infinity, alignment: .trailing)
                                }
                                if let turn = outbox.failed[m.id] { retryCard(turn) }
                            } else if m.isOpening == true {
                                bubble(m.text).accessibilityIdentifier("v13-chat-opening")
                            } else {
                                bubble(m.text).accessibilityIdentifier("v13-chat-reply")
                                    .background { exposureProbe(m.id) }
                                if comedyCheckIn == m.id { comedyFeedback }
                                if let benefit, benefit.id == m.id {
                                    ratingControl(for: benefit.id, invitation: benefit.invitation)
                                }
                            }
                            if inviteAfter == m.id { invitations }
                        }
                        if pending > 0 { typing }
                        checkInCard
                        Color.clear.frame(height: 1).id("bottom")
                    }
                    .padding(.horizontal, 16)
                    .padding(.top, 10)
                    .padding(.bottom, 8)
                    .background {
                        GeometryReader { geo in
                            let frame = geo.frame(in: .named(Self.scrollSpaceName))
                            Color.clear
                                .onAppear { scrollTracker.updateContentFrame(frame) }
                                .onChange(of: frame) { scrollTracker.updateContentFrame($0) }
                        }
                    }
                }
                .coordinateSpace(name: Self.scrollSpaceName)
                .background {
                    GeometryReader { geo in
                        let height = geo.size.height
                        Color.clear
                            .onAppear { scrollTracker.updateViewportHeight(height) }
                            .onChange(of: height) { scrollTracker.updateViewportHeight($0) }
                    }
                }
                .overlay(alignment: .bottomTrailing) {
                    if scrollTracker.showJumpToLatest {
                        jumpToLatestButton {
                            applyScroll(scrollTracker.jumpToLatest(reduceMotion: reduceMotion), with: proxy)
                        }
                    }
                }
                .scrollDismissesKeyboard(.interactively)
                .contentShape(Rectangle())
                .simultaneousGesture(TapGesture().onEnded { dismissKeyboard() })
                .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardDidShowNotification)) { _ in
                    applyScroll(scrollTracker.onKeyboardOrFocus(focused: focused), with: proxy)
                }
                .onChange(of: inviteAfter) { _ in
                    applyScroll(scrollTracker.onInviteAnchorChanged(), with: proxy)
                }
                .onChange(of: practiceCheckIn) { _ in
                    applyScroll(scrollTracker.onInviteAnchorChanged(), with: proxy)
                }
                .onAppear {
                    applyScroll(
                        scrollTracker.onAppear(messageCount: messages.count, lastMessageID: messages.last?.id),
                        with: proxy
                    )
                }
                .onChange(of: messages) { updated in
                    persist()
                    let command = scrollTracker.onMessagesChanged(
                        count: updated.count,
                        lastID: updated.last?.id,
                        lastFromUser: updated.last?.fromUser == true,
                        reduceMotion: reduceMotion
                    )
                    applyScroll(command, with: proxy)
                }
                .onChange(of: pending) { current in
                    applyScroll(
                        scrollTracker.onPendingChanged(pending: current, reduceMotion: reduceMotion),
                        with: proxy
                    )
                }
                .onChange(of: focused) { active in
                    applyScroll(scrollTracker.onKeyboardOrFocus(focused: active), with: proxy)
                }
            }
            inputBar
        }
        .background(Color(uiColor: .systemBackground).ignoresSafeArea())
        .task(id: canOpenConversation) {
            guard canOpenConversation else { return }
            await offerOpening()
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active && active {
                ReminderPlanner.scheduleNextDays()
                refreshPractice(offer: true)
                Task { await collectDeliveredWords() }
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: PracticeLog.changed)) { _ in refreshPractice(offer: false) }
        .task {
            // 下の logDeliveredOnOpen は通知センターから消すので、先に文を受け取る。
            await collectDeliveredWords()
            let verified = await DecisionRecorder.verifiedProduction()
            guard active, !Task.isCancelled else { return }
            productionVerified = verified
            let waiting = awaitingVerification
            awaitingVerification.removeAll()
            guard verified else { return }
            for item in waiting {
                recordResearchDecision(item.id, pending: item.exposure, shown: item.shown, responded: item.responded)
            }
            ReminderPlanner.logDeliveredOnOpen { id, deliveredAt, openedWithin30m in
                DispatchQueue.main.async {
                    guard active else { return }
                    DecisionRecorder.shared.pushReminder(caseId: id, deliveredAt: deliveredAt,
                                                         outcome: openedWithin30m ? "app_opened" : nil, production: true)
                }
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in showOpenedWord() }
        .sheet(isPresented: $showGate, onDismiss: { V13Analytics.tabViewed(0) }) { gateSheet }
        .sheet(isPresented: $showMenu, onDismiss: { V13Analytics.tabViewed(0) }) {
            V13MenuSheet(onOpenPro: { DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { showGate = true } })
                .analyticsScreen(.v13Menu, flowID: "v13-chat-sheet")
                .environmentObject(state)
                .presentationDetents([.large])
        }
        .sheet(isPresented: $showInterview, onDismiss: { V13Analytics.tabViewed(0) }) {
            InterviewView()
                .analyticsScreen(.v13Interview, flowID: "v13-chat-sheet")
                .environmentObject(state)
        }
        // キーボードが開いたまま面談に入ると、閉じた後もキーボードが残りタブバーを覆う不具合の修正 (12/8)
        .onChange(of: showInterview) { shown in if shown { focused = false } }
        .onDisappear { chatPresented = false; focused = false; V13Analytics.chatClosed() }   // 別タブに移るときもキーボードを閉じる
        .task {
            guard let b = ManagerConfig.baseURL else { return }
            await ChatClient(baseURL: b).warmUp()
            guard active, !Task.isCancelled else { return }
            await syncTwinIfNeeded(base: b)
            await loadTwinChip()
        }
        .onAppear {
            guard active else { return }
            chatPresented = true
            FeedbackInvite.recordActiveDay()
            ClingingSurvey.recordActiveDay()
            V13Analytics.chatOpened()
            // Keep invitations below existing history, but above messages sent after opening.
            inviteAfter = messages.last?.id
            showOpenedWord()
            refreshPractice(offer: true)
            crisisMessageID = messages.last { $0.fromUser && $0.isComedy != true && CrisisSupport.matches($0.text) }?.id
            medicineMessageID = messages.last { $0.fromUser && $0.isComedy != true && MedicineSupport.matches($0.text) }?.id
            showFeedbackInvite = FeedbackInvite.shouldShowCard()
            showClingingSurvey = ClingingSurvey.shouldShowCard()
            ReminderPlanner.scheduleNextDays()
            DecisionRecorder.shared.flushSoon()
        }
    }

    // MARK: 1日の無料枠(ユーザーのメッセージ数)。課金済みなら無制限。
    static let dailyFreeLimit = 5
    @MainActor static var isEntitled: @MainActor () -> Bool = { AppState.shared.subscriptionInfo.isEntitled }   // 既存アプリのRevenueCat権利
    @State private var showGate = false
    @State private var showQuotaNotice = false
    @State private var limitNoticeID: UUID?
    @State private var showMenu = false
    @State private var showInterview = false
    // 相談先の案内は、いちばん新しい該当の発言の下に1枚だけ出す (CrisisSupport.swift)
    @State private var crisisMessageID: UUID?
    @State private var medicineMessageID: UUID?
    // 使い始めて数日の人に一度だけ「感想を聞かせて」をお願いする (FeedbackInvite.swift)
    @State private var showFeedbackInvite = false
    // 7日間利用後に一度だけBoba式3問執着軽減サーベイを尋ねる (ClingingSurvey.swift)
    @State private var showClingingSurvey = false
    private static func quotaKey() -> String {
        let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd"; f.locale = Locale(identifier: "en_US_POSIX")
        return "v13.chat.quota." + f.string(from: Date())
    }
    @MainActor private func quotaReached() -> Bool {
        !ChatView.isEntitled() && UserDefaults.standard.integer(forKey: ChatView.quotaKey()) >= ChatView.dailyFreeLimit
    }
    private func quotaCount() {
        let k = ChatView.quotaKey()
        UserDefaults.standard.set(UserDefaults.standard.integer(forKey: k) + 1, forKey: k)
    }
    @ViewBuilder private var invitations: some View {
        if showFeedbackInvite {
            FeedbackInviteCard(showSheet: $showFeedbackSheet) {
                showFeedbackSheet = false
                FeedbackInvite.close()
                performMotion { showFeedbackInvite = false }
            }
        } else if showClingingSurvey {
            ClingingSurveyCard(showSheet: $showSurveySheet) {
                showSurveySheet = false
                ClingingSurvey.close()
                performMotion { showClingingSurvey = false }
            }
        }
    }

    private func jumpToLatestButton(action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Label(L10n.t6(ko: "최신으로",
                ja: "最新へ", en: "Latest",
                es: "Último", fr: "Récent",
                de: "Neueste", ptBR: "Mais recente"), systemImage: "arrow.down")
                .font(.footnote.weight(.semibold))
                .padding(.horizontal, 14)
                .frame(minHeight: 44)
                .background(.regularMaterial, in: Capsule())
                .overlay(Capsule().stroke(.primary.opacity(0.14), lineWidth: 0.7))
                .contentShape(Capsule())
        }
        .buttonStyle(.plain)
        .foregroundStyle(Color.primary)
        .padding(.trailing, 16)
        .padding(.bottom, 10)
        .accessibilityLabel(L10n.t6(ko: "최신 메시지로 이동",
            ja: "最新のメッセージへ移動", en: "Jump to latest message",
            es: "Ir al último mensaje", fr: "Aller au dernier message",
            de: "Zur neuesten Nachricht springen", ptBR: "Ir para a última mensagem"))
        .accessibilityIdentifier("v13-chat-jump-latest")
    }

    private var gateSheet: some View {
        // 実課金: 既存の RevenueCat ペイウォール。購入成功で枠が外れ、閉じれば明日また話せる。
        PaywallFlowContainer(onPurchaseSuccess: { _ in
                                 showQuotaNotice = false
                                 showGate = false
                             },
                             onDismiss: { showGate = false },
                             flowID: "v13-chat-gate")
            .accessibilityIdentifier("v13-gate")
    }

    // The center is positioned independently of the unequal side controls.
    private var header: some View {
        ZStack(alignment: .top) {
            HStack(spacing: 0) {
                Button {
                    focused = false
                    showMenu = true
                } label: {
                    VStack(spacing: 6) {
                        Capsule().frame(width: 20, height: 1.7)
                        Capsule().frame(width: 20, height: 1.7)
                    }
                    .frame(width: 44, height: 44)
                    .background(.regularMaterial, in: Circle())
                    .overlay(Circle().stroke(.primary.opacity(0.14), lineWidth: 0.7))
                    .contentShape(Rectangle())
                }
                .accessibilityLabel(L10n.t6(ko: "메뉴", ja: "メニュー", en: "Menu",
                    es: "Menú", fr: "Menu",
                    de: "Menü", ptBR: "Menu"))
                .accessibilityIdentifier("v13-menu-button")
                Spacer()
                HStack(spacing: 4) {
                    #if DEBUG || ANICCA_INTERNAL_VOICE
                    Button {
                        focused = false
                        showVoice = true
                    } label: {
                        Image(systemName: "phone").frame(width: 46, height: 44)
                    }
                    .accessibilityLabel(L10n.t6(ko: "음성으로 말하기", ja: "声で話す", en: "Talk to Anicca",
                        es: "Hablar con Anicca", fr: "Parler à Anicca",
                        de: "Mit Anicca sprechen", ptBR: "Falar com a Anicca"))
                    .accessibilityIdentifier("v13-voice-call")
                    .disabled(pending > 0)
                    #endif
                    Button {
                        focused = false
                        onGift()
                    } label: {
                        Image(systemName: "gift").frame(width: 46, height: 44)
                    }
                    .accessibilityLabel(L10n.t6(ko: "친구에게 소개", ja: "友達に紹介", en: "Invite a friend",
                        es: "Invitar a un amigo", fr: "Inviter un ami",
                        de: "Freunde einladen", ptBR: "Convidar alguém"))
                    .accessibilityIdentifier("v13-gift")
                }
                .font(.system(size: 21))
                .background(.regularMaterial, in: Capsule())
                .overlay(Capsule().stroke(.primary.opacity(0.14), lineWidth: 0.7))
            }
            .buttonStyle(.plain)
            .padding(.horizontal, 15)
            VStack(spacing: -5) {
                // The art sits high in its square canvas. Center the drawn body and keep
                // room for the breathing and look-around, so the sprout is never cut.
                MascotView(expression: pending > 0 ? "sleepy" : "happy",
                           height: focused ? 37 : 64, mood: pending > 0 ? .waiting : .idle)
                    .offset(y: focused ? 2.5 : 4.4)
                    .frame(width: focused ? 45 : 78, height: focused ? 45 : 78)
                    .background(Color(uiColor: .secondarySystemBackground), in: Circle())
                    .clipShape(Circle())
                    .overlay(Circle().stroke(.primary.opacity(0.14), lineWidth: 0.7))
                    .zIndex(1)
                if !focused {
                    Text(L10n.t("アニッチャ", "Anicca", ko: "아니짜"))
                        .font(.system(size: 14, weight: .semibold))
                        .padding(.horizontal, 12).frame(height: 34)
                        .background(.regularMaterial, in: Capsule())
                        .overlay(Capsule().stroke(.primary.opacity(0.14), lineWidth: 0.7))
                }
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(L10n.t("アニッチャ", "Anicca", ko: "아니짜"))
            .accessibilityIdentifier("v13-muse-header")
            .onTapGesture { dismissKeyboard() }
        }
        .foregroundStyle(Color.primary)
        .frame(maxWidth: .infinity, minHeight: headerHeight, alignment: .top)
        // Messages scroll below the header, never under it, so the header shares the
        // screen background. A material band here drew a gray edge under the status bar.
        .padding(.top, AstryxTokens.space.s2)
    }

    // MARK: input
    private var canSend: Bool { !draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }

    private var quickReplies: [String] {
        [
            L10n.t("いまから行ってくる", "Doing it now", ko: "지금 다녀올게"),
            L10n.t("あとでやる", "Later", ko: "나중에 할게"),
            L10n.t("ちょっとつらい", "Feeling low", ko: "조금 힘들어"),
            L10n.t6(ko: "같이 한 호흡만 명상해 보고 싶어",
                ja: "一緒にひと呼吸だけ瞑想してみたい",
                en: "Can we meditate for one breath?",
                es: "¿Me guías en una meditación breve con la respiración?",
                fr: "On médite le temps d’une respiration ?",
                de: "Meditieren wir einen Atemzug lang zusammen?",
                ptBR: "Vamos meditar um pouco focando na respiração?"),
            L10n.t6(ko: "후회는 어떻게 내려놓으면 좋을까?",
                ja: "後悔をどう手放せばいい？",
                en: "How can I let go of regret?",
                es: "¿Cómo puedo soltar la culpa?",
                fr: "Comment lâcher prise quand j’ai des regrets ?",
                de: "Wie kann ich Schuldgefühle loslassen?",
                ptBR: "Como posso soltar essa culpa?")
        ]
    }

    // The vertical field inserts a newline for Return. A pasted block can contain
    // any number of newlines and must remain editable without spending a turn.
    private var composerText: Binding<String> {
        // The vertical field may commit more than one edit after Return.
        // A retired control must never write into the next message.
        let editor = composerID
        return Binding(get: { draft }, set: { edited in
            guard editor == composerID else { return }
            if focused, edited == draft + "\n" {
                send()
            } else {
                draft = edited
            }
        })
    }

    private var inputBar: some View {
        let limitVisible = showQuotaNotice && quotaReached()
        return VStack(spacing: 3) {
            if limitVisible { quotaNotice }
            HStack(alignment: .bottom, spacing: 0) {
                addMenu
                if focused {
                    Button { dismissKeyboard() } label: {
                        Image(systemName: "keyboard.chevron.compact.down")
                            .font(.system(size: 18))
                            .frame(width: 44, height: 44)
                    }
                    .accessibilityLabel(L10n.t6(ko: "키보드 닫기", ja: "キーボードを閉じる", en: "Hide keyboard",
                        es: "Ocultar teclado", fr: "Masquer le clavier",
                        de: "Tastatur ausblenden", ptBR: "Ocultar teclado"))
                    .accessibilityIdentifier("v13-chat-dismiss-keyboard")
                }
                TextField(L10n.t6(ko: "메시지", ja: "メッセージ", en: "Message",
                    es: "Mensaje", fr: "Message",
                    de: "Nachricht", ptBR: "Mensagem"), text: composerText, axis: .vertical)
                    .lineLimit(1...4).focused($focused)
                    .font(.body)
                    .submitLabel(.send)
                    .onSubmit { [editor = composerID] in send(editor: editor) }
                    .frame(minHeight: 44)
                    .accessibilityIdentifier("v13-chat-input")
                    .id(composerID)
                if canSend {
                    Button { send() } label: {
                        Image(systemName: "arrow.up.circle.fill").font(.system(size: 29))
                            .frame(width: 44, height: 44)
                    }
                    .accessibilityLabel(L10n.t6(ko: "보내기", ja: "送信", en: "Send",
                        es: "Enviar", fr: "Envoyer",
                        de: "Senden", ptBR: "Enviar"))
                    .accessibilityIdentifier("v13-chat-send")
                }
            }
            .buttonStyle(.plain)
            .foregroundStyle(Color.primary)
            .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 23))
            .overlay(RoundedRectangle(cornerRadius: 23).stroke(.primary.opacity(0.13), lineWidth: 0.7))
            .shadow(color: .black.opacity(0.035), radius: 5, y: 2)
        }
        .padding(.horizontal, 15)
        .padding(.vertical, 9)
        .onChange(of: limitVisible) { visible in
            if !visible { limitNoticeID = nil }
        }
    }

    private var quotaNotice: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(L10n.t6(ko: "오늘의 무료 메시지 한도에 도달했어요. 초안은 그대로 남아 있습니다.", ja: "今日の無料メッセージ上限に達しました。下書きはこのままです。",
                en: "You’ve reached today’s free message limit. Your draft is still here.",
                es: "Has alcanzado el límite gratuito de hoy. Tu borrador sigue aquí.",
                fr: "Tu as atteint la limite gratuite du jour. Ton brouillon reste ici.",
                de: "Du hast das Gratislimit für heute erreicht. Dein Entwurf bleibt hier.",
                ptBR: "Você atingiu o limite gratuito de hoje. Seu rascunho continua aqui."))
                .font(.footnote).foregroundStyle(.secondary)
                .accessibilityIdentifier("v13-chat-limit")
            Button {
                dismissKeyboard()
                if !showGate, let id = limitNoticeID {
                    V13Analytics.chatLimit(.chatLimitPlansTapped, noticeID: id)
                }
                showGate = true
            } label: {
                Text(L10n.t6(ko: "플랜 보기", ja: "プランを見る", en: "View plans", es: "Ver planes",
                    fr: "Voir les offres", de: "Tarife ansehen", ptBR: "Ver planos"))
                    .font(.footnote.weight(.semibold))
                    .frame(minHeight: 44)
            }
            .accessibilityIdentifier("v13-chat-limit-plans")
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .onAppear {
            guard limitNoticeID == nil else { return }
            let id = UUID()
            limitNoticeID = id
            V13Analytics.chatLimit(.chatLimitShown, noticeID: id)
        }
    }

    private var addMenu: some View {
        Menu {
            Button { focused = false; showInterview = true } label: {
                Label(L10n.t("面談", "Interview", ko: "면담"), systemImage: "newspaper")
            }
            .accessibilityIdentifier("v13-iv-open")
            Section(L10n.t6(ko: "빠른 답장", ja: "定型返信", en: "Quick replies",
                es: "Respuestas rápidas", fr: "Réponses rapides",
                de: "Schnellantworten", ptBR: "Respostas rápidas")) {
                ForEach(quickReplies, id: \.self) { q in
                    Button(q) {
                        guard !canSend, V13ChatSendGate.quickReplyAllowed(pending: pending) else { return }
                        draft = q
                        send()
                    }
                    .disabled(canSend || !V13ChatSendGate.quickReplyAllowed(pending: pending))
                    .accessibilityIdentifier("v13-quick-reply")
                }
            }
            if let n = twinMemoryCount {
                Text(L10n.t("ツインの記憶: \(n)件", "Twin memories: \(n)", ko: "트윈의 기억: \(n)개"))
            }
        } label: {
            Image(systemName: "plus").font(.system(size: 20))
                .frame(width: 44, height: 44)
        }
        .accessibilityLabel(L10n.t6(ko: "대화 메뉴", ja: "会話のメニュー", en: "Chat options",
            es: "Opciones de chat", fr: "Options de discussion",
            de: "Chatoptionen", ptBR: "Opções da conversa"))
        .accessibilityIdentifier("v13-chat-add")
    }

    /// 直前のアニッチャの返信 (= 判断 1 件) の ID。次にユーザーが送ったら、その判断への responded を記録する。
    @State private var stimulusId: String? = nil

    private func send(editor: UUID? = nil) {
        guard editor == nil || editor == composerID else { return }
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard active, !text.isEmpty else { return }   // 返答待ちでも送れる
        if outbox.consumeStop(text) {
            composerID = UUID()
            draft = ""
            return
        }
        // 死にたい気持ちを打ち明けた人を、無料回数で止めない。
        let crisis = CrisisSupport.matches(text)
        // 処方された薬をやめる話も同じ。値段の案内より先に、相談先を出す。
        let urgent = crisis || MedicineSupport.matches(text)
        if !urgent && quotaReached() { showQuotaNotice = true; return }
        showQuotaNotice = false
        if !urgent { quotaCount() }
        composerID = UUID()
        draft = ""
        let replyTo = stimulusId
        ReminderPlanner.recordConversation()
        stimulusId = nil
        if let researchReplyID {
            DecisionRecorder.shared.record("responded", caseId: researchReplyID)
        } else if productionVerified == nil, let latest = messages.last?.id,
                  let index = awaitingVerification.lastIndex(where: { $0.id == latest }),
                  awaitingVerification[index].exposure.proof?.choice != "pass",
                  awaitingVerification[index].responded == nil,
                  let permission = awaitingVerification[index].exposure.permission,
                  permission == DecisionRecorder.shared.surveyPermission {
            awaitingVerification[index].responded = Date()
        }
        researchReplyID = nil
        var ctx = ["lang": L10n.lang, "intervention_channel": "chat"]
        let recent = String(recentChat().unicodeScalars.suffix(700))
        if !recent.isEmpty { ctx["recent_chat"] = recent }
        let turn = ChatTurn(text: text, context: ctx, replyTo: replyTo)
        if crisis { crisisMessageID = turn.id }
        if MedicineSupport.matches(text) { medicineMessageID = turn.id }
        submit(turn)
    }

    private func submit(_ turn: ChatTurn) {
        messages.append(ChatMessage(id: turn.id, fromUser: true, text: turn.text, isComedy: turn.comedy != nil))
        if turn.comedy == nil { inferHabitSignal(turn.text) }
        deliver(turn)
    }

    /// 会話メッセージから Manager が習慣を推論し、オントロジーへ反映する。失敗してもチャットは止めない。
    private func inferHabitSignal(_ text: String) {
        guard let base = ManagerConfig.baseURL else { return }
        Task { @MainActor in
            guard active else { return }
            if let habits = await client(for: base).inferHabits(source: "chat", text: text, locale: L10n.lang) {
                state.habits = habits
            }
        }
    }

    private func deliver(_ turn: ChatTurn) {
        let retry = outbox.failed[turn.id] != nil
        guard active, outbox.begin(turn) else { return }
        let attempt = V13Analytics.beginAttempt(turnID: turn.id, comedy: turn.comedy != nil, retry: retry)
        comedyCheckIn = nil
        checkInReply = nil
        benefit = nil
        let priorTurns = messages.filter { $0.fromUser && $0.isComedy != true }.count
        let requestPermission = DecisionRecorder.shared.surveyPermission
        guard let base = ManagerConfig.baseURL else {
            outbox.finish(turn, failed: true)
            attempt.finish(.unconfigured)
            return
        }
        Task { @MainActor in
            guard outbox.canContinue(turn, active: active) else { attempt.finish(.interrupted); return }
            let outcome = await client(for: base).reply(
                to: turn.text, context: turn.context, replyToDeliveryId: turn.replyTo)
            guard outbox.canContinue(turn, active: active) else { attempt.finish(.interrupted); return }
            switch outcome {
            case .silence(let proof):
                guard outbox.finish(turn, failed: false) else { return }
                attempt.finish(.silence)
                quietTurns.insert(turn.id)
                if let proof, turn.comedy == nil, let requestPermission {
                    let pending = PendingExposure(permission: requestPermission, proof: proof,
                        priorTurns: priorTurns)
                    submitResearchDecision(turn.id, pending: pending)
                }
            case .success(let reply, let latencyMs, let proof):
                guard outbox.finish(turn, failed: false) else { return }
                attempt.finish(.reply)
                V13Analytics.chatReplyLatency(latencyMs: latencyMs)
                let message = ChatMessage(fromUser: false, text: reply, isComedy: turn.comedy != nil)
                benefit = nil
                researchReplyID = nil
                if turn.comedy != nil {
                    comedyCheckIn = message.id
                    checkInReply = nil
                    stimulusId = nil
                } else {
                    stimulusId = nil
                    let exposure = PendingExposure(
                        permission: requestPermission, proof: requestPermission == nil ? nil : proof,
                        priorTurns: priorTurns)
                    unseen[message.id] = (attemptID: attempt.attemptID, exposure: exposure)
                }
                messages.append(message)
            case .failure(let reason, let latencyMs):
                guard outbox.finish(turn, failed: true) else { return }
                attempt.finish(.failure)
                V13Analytics.chatReplyFailed(reason: reason, latencyMs: latencyMs)
            }
        }
    }

    private var chatInFront: Bool {
        active && chatPresented && scenePhase == .active &&
            !showGate && !showVoice && !showMenu && !showInterview &&
            !showFeedbackSheet && !showSurveySheet
    }

    @ViewBuilder private func exposureProbe(_ id: UUID) -> some View {
        if unseen[id] != nil {
            GeometryReader { geo in
                let visible = ChatExposure.visible(geo.frame(in: .named(Self.scrollSpaceName)),
                    header: 0, height: scrollTracker.viewportHeight, foreground: chatInFront)
                Color.clear
                    .onAppear { if visible { recordExposure(id) } }
                    .onChange(of: visible) { if $0 { recordExposure(id) } }
            }
        }
    }

    private func recordExposure(_ id: UUID) {
        guard chatInFront, let pending = unseen.removeValue(forKey: id) else { return }
        let latest = messages.last?.id == id
        let sid = "chat-\(UUID().uuidString)"
        if latest { stimulusId = sid }
        V13Analytics.chatReplyDelivered(deliveryId: sid, attemptID: pending.attemptID)
        submitResearchDecision(id, pending: pending.exposure)
    }

    private func submitResearchDecision(_ id: UUID, pending: PendingExposure) {
        guard let permission = pending.permission,
              permission == DecisionRecorder.shared.surveyPermission else { return }
        let shown = Date()
        if productionVerified == nil {
            awaitingVerification.append((id, pending, shown, nil))
        } else if productionVerified == true {
            recordResearchDecision(id, pending: pending, shown: shown)
        }
    }

    private func recordResearchDecision(_ id: UUID, pending: PendingExposure, shown: Date, responded: Date? = nil) {
        let recorder = DecisionRecorder.shared
        guard active, productionVerified == true, let permission = pending.permission,
              permission == recorder.surveyPermission else { return }
        let researchID: String
        if let proof = pending.proof {
            recorder.recordSignedChat(proof, priorTurns: pending.priorTurns, answers: state.answers,
                                      at: shown, production: true, permission: permission)
            guard proof.choice != "pass" else { return }
            researchID = proof.caseID
        } else {
            researchID = "chat-\(UUID().uuidString)"
            recorder.chatReplyShown(caseId: researchID, priorTurns: pending.priorTurns,
                                    answers: state.answers, at: shown, production: true)
        }
        if let responded, responded >= shown {
            recorder.record("responded", caseId: researchID, at: responded)
        }
        guard messages.last?.id == id else { return }
        researchReplyID = researchID
        if let invitation = recorder.benefitInvitation(caseId: researchID, at: shown, issuedMS: pending.proof?.issuedMS) {
            benefit = (id, invitation)
        }
    }

    private func retryCard(_ turn: ChatTurn) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(L10n.t6(ko: "지금은 답장을 받지 못했어요.", ja: "いまは返事を受け取れませんでした。", en: "Couldn't get a reply just now.",
                es: "No se pudo obtener una respuesta.", fr: "Pas de réponse pour le moment.",
                de: "Gerade kam keine Antwort an.", ptBR: "Não foi possível obter uma resposta."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Button { deliver(turn) } label: {
                Label(L10n.t6(ko: "다시 보내기", ja: "もう一度送る", en: "Retry",
                    es: "Reintentar", fr: "Réessayer",
                    de: "Erneut senden", ptBR: "Reenviar"), systemImage: "arrow.clockwise")
                    .font(.footnote.bold()).foregroundStyle(Theme.blue)
                    .frame(minHeight: 44)
            }
            .disabled(turn.comedy != nil && pending > 0)
            .accessibilityIdentifier("v13-chat-retry")
            MemberRecoveryButton()
        }
        .padding(.horizontal, 4)
        .accessibilityIdentifier("v13-chat-offline")
    }

    private func ratingControl(for id: UUID, invitation: ReplyBenefit) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            if verifiedReply == id && invitation.isCurrent(DecisionRecorder.shared.surveyPermission) {
                ReplyBenefitView(submit: { rating in
                    guard active, benefit?.id == id, verifiedReply == id else { return }
                    benefit = nil
                    DecisionRecorder.shared.recordBenefit(rating, for: invitation, production: true)
                }, dismiss: {
                    if benefit?.id == id { benefit = nil }
                })
            }
        }
        .id(id)
        .task {
            #if !DEBUG && !targetEnvironment(simulator)
            guard #available(iOS 16.0, *),
                  let result = try? await AppTransaction.shared,
                  case .verified(let transaction) = result,
                  transaction.environment == .production,
                  !Task.isCancelled, benefit?.id == id,
                  invitation.isCurrent(DecisionRecorder.shared.surveyPermission) else { return }
            // No polling the network. Wait only for a matched receipt in the existing local queue.
            for _ in 0..<30 {
                if DecisionRecorder.shared.canRate(invitation) { break }
                guard !Task.isCancelled, benefit?.id == id,
                      invitation.isCurrent(DecisionRecorder.shared.surveyPermission) else { return }
                try? await Task.sleep(nanoseconds: 1_000_000_000)
            }
            guard !Task.isCancelled, benefit?.id == id,
                  DecisionRecorder.shared.canRate(invitation) else { return }
            let now = Date()
            guard now >= invitation.shownAt, now < invitation.expiresAt else { return }
            verifiedReply = id
            try? await Task.sleep(nanoseconds: UInt64(invitation.expiresAt.timeIntervalSince(now) * 1_000_000_000))
            if !Task.isCancelled, benefit?.id == id { benefit = nil }
            #endif
        }
    }

    @ViewBuilder private var comedyFeedback: some View {
        if let checkInReply {
            Text(checkInReply).font(.footnote).foregroundStyle(Theme.ink)
        } else {
            VStack(alignment: .leading, spacing: 4) {
                Text(L10n.t("いまの気分は？（任意・送信しません）", "How do you feel? Optional, stays here.", ko: "지금 기분은? (선택 · 전송하지 않아요)"))
                    .font(.footnote).foregroundStyle(Theme.grey)
                ViewThatFits(in: .horizontal) {
                    HStack { checkInOptions }
                    VStack(alignment: .leading) { checkInOptions }
                }
            }
            .padding(.leading, 6)
            .accessibilityIdentifier("v13-comedy-check-in")
        }
    }

    @ViewBuilder private var checkInOptions: some View {
        Button(L10n.t("少し楽", "Lighter", ko: "조금 가벼워짐")) {
            checkInReply = L10n.t("ここでひと息つこう。", "Let's take a breather.", ko: "여기서 잠시 쉬어 가요.")
        }
        Button(L10n.t("同じ", "Same", ko: "같아요")) {
            checkInReply = L10n.t("無理に笑わなくて大丈夫。", "No need to force a laugh.", ko: "억지로 웃지 않아도 괜찮아요.")
        }
        Button(L10n.t("つらくなった", "Worse", ko: "힘들어졌어요")) {
            checkInReply = L10n.t("ここで笑いはおしまい。話したいことがあれば聞くよ。", "Let's stop the jokes. I'm here to listen.", ko: "웃음은 여기까지. 하고 싶은 이야기가 있으면 들을게.")
        }
    }

    // MARK: pieces
    private var typing: some View {
        HStack(spacing: 6) {
            Text(L10n.t6(ko: "아니짜가 생각 중", ja: "アニッチャが考え中", en: "Anicca is thinking",
                es: "Anicca está pensando", fr: "Anicca réfléchit",
                de: "Anicca denkt nach", ptBR: "A Anicca está pensando"))
            Text("…")
            Button { outbox.stopWaiting() } label: {
                Image(systemName: "stop.circle.fill")
                    .font(.title2)
                    .frame(width: 44, height: 44)
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel(L10n.t6(ko: "답장 멈추기", ja: "返信を停止", en: "Stop replies",
                es: "Detener respuestas", fr: "Arrêter les réponses",
                de: "Antworten stoppen", ptBR: "Parar respostas"))
            .accessibilityIdentifier("v13-chat-stop")
        }
        .font(.footnote).foregroundStyle(.secondary)
        .padding(.horizontal, 14).padding(.vertical, 9)
        .background(Color(uiColor: .systemGray5), in: Capsule())
        .accessibilityIdentifier("v13-chat-typing")
    }

    @State private var twinMemoryCount: Int? = nil

    private func loadTwinChip() async {
        guard let base = ManagerConfig.baseURL else { return }
        guard active, let rb = await client(for: base).fetchTwin(), active else { return }
        let stats = (rb["stats"] as? [String: Any]) ?? rb
        if let n = (stats["memories"] ?? stats["count"] ?? stats["n"]) as? Int {
            await MainActor.run { if active { twinMemoryCount = n } }
        }
        if let habits = HabitOntologyCoding.decodeHabits(from: rb) {
            await MainActor.run { if active { state.habits = habits } }
        }
    }

    private func bubble(_ text: String) -> some View {
        HStack(spacing: 0) {
            Text(text)
                .font(.body).foregroundStyle(Color.primary)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 15).padding(.vertical, 11)
                .background(Color(uiColor: .systemGray5).opacity(0.88),
                            in: RoundedRectangle(cornerRadius: 21, style: .continuous))
            Spacer(minLength: 23)
        }
    }

    private func userBubble(_ text: String) -> some View {
        HStack(spacing: 0) {
            Spacer(minLength: 28)
            Text(text)
                .font(.body).foregroundStyle(Color(uiColor: .systemBackground))
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 15).padding(.vertical, 11)
                .background(Color(uiColor: .label), in: RoundedRectangle(cornerRadius: 21, style: .continuous))
        }
    }
}

/// A one-off, optional research rating for the reply hosting this view.
struct ReplyBenefitView: View {
    let submit: (ReplyBenefit.Rating) -> Void
    let dismiss: () -> Void
    @State private var presented = false
    @State private var selection: ReplyBenefit.Rating?
    @State private var submitted = false

    var body: some View {
        Button { presented = true } label: {
            Text(L10n.t6(ko: "답장 평가하기 (선택)",
                ja: "返信の感想を伝える（任意）", en: "Rate this reply (optional)",
                es: "Valorar la respuesta (opcional)", fr: "Évaluer la réponse (facultatif)",
                de: "Antwort bewerten (freiwillig)", ptBR: "Avaliar a resposta (opcional)"))
                .font(.footnote)
                .foregroundStyle(Theme.ink.opacity(0.72))
                .padding(.horizontal, 8)
                .frame(minHeight: 44)
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(submitted)
        .accessibilityIdentifier("v13-reply-benefit-open")
        .sheet(isPresented: $presented, onDismiss: {
            selection = nil
            if !submitted { dismiss() }
        }) {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text(L10n.t6(ko: "이 답장을 읽고 기분이 어떻게 달라졌나요?",
                        ja: "この返信を読んで、気持ちはどう変わりましたか？",
                        en: "How did you feel after reading this reply?",
                        es: "¿Cómo te sentiste al leer esta respuesta?",
                        fr: "Comment vous êtes-vous senti après cette réponse ?",
                        de: "Wie ging es dir nach dieser Antwort?",
                        ptBR: "Como você se sentiu ao ler esta resposta?"))
                        .font(.title2.bold())
                        .accessibilityAddTraits(.isHeader)
                    option(.lighter, "lighter", L10n.t6(ko: "조금 가벼워졌어요",
                        ja: "少し楽になった", en: "A little lighter", es: "Un poco mejor",
                        fr: "Un peu mieux", de: "Etwas besser", ptBR: "Um pouco melhor"))
                    option(.same, "same", L10n.t6(ko: "그대로",
                        ja: "変わらない", en: "The same", es: "Igual",
                        fr: "Pareil", de: "Unverändert", ptBR: "Igual"))
                    option(.worse, "worse", L10n.t6(ko: "힘들어졌어요",
                        ja: "つらくなった", en: "Worse", es: "Peor",
                        fr: "Moins bien", de: "Schlechter", ptBR: "Pior"))
                    disclosure
                    sendButton
                    Button { presented = false } label: {
                        Text(L10n.t6(ko: "보내지 않고 닫기",
                            ja: "送らずに閉じる", en: "Close without sending",
                            es: "Cerrar sin enviar", fr: "Fermer sans envoyer",
                            de: "Ohne Senden schließen", ptBR: "Fechar sem enviar"))
                            .frame(maxWidth: .infinity, minHeight: 44)
                            .contentShape(Rectangle())
                    }
                    .accessibilityIdentifier("v13-reply-benefit-close")
                }
                .buttonStyle(.plain)
                .foregroundStyle(Theme.ink)
                .padding(24)
            }
            .background(Theme.bg.ignoresSafeArea())
            .presentationDragIndicator(.visible)
        }
    }

    private func option(_ rating: ReplyBenefit.Rating, _ id: String, _ title: String) -> some View {
        let selected = selection == rating
        return Button { selection = rating } label: {
            HStack {
                Text(title).multilineTextAlignment(.leading)
                Spacer()
                Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                    .accessibilityHidden(true)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .frame(minHeight: 44)
            .background(selected ? Theme.blueSoft : Theme.card, in: RoundedRectangle(cornerRadius: 14))
        }
        .accessibilityAddTraits(selected ? .isSelected : [])
        .accessibilityIdentifier("v13-reply-benefit-\(id)")
    }

    private var disclosure: some View {
        Text(L10n.t6(ko: "답변은 선택입니다. 보내면 연구를 위해 이번 평가, 답변 시각, 가명 처리한 답장 ID를 Anicca에 보냅니다. 대화 본문은 함께 보내지 않습니다.",
            ja: "回答は任意です。送信すると、研究のために今回の評価、回答時刻、仮名化した返信IDを Anicca に送ります。会話の本文は一緒に送りません。",
            en: "This is optional. Sending shares your rating, the time you answered and a pseudonymous reply ID with Anicca for research. No chat text is included.",
            es: "Es opcional. Si envías tu valoración, Anicca recibirá la valoración, la hora y el ID seudónimo de la respuesta para investigación. No se incluye el texto del chat.",
            fr: "Cet avis est facultatif. Si vous l’envoyez, Anicca recevra votre avis, l’heure et l’identifiant pseudonyme de la réponse pour la recherche. Le texte du chat est exclu.",
            de: "Die Teilnahme ist freiwillig. Beim Senden erhält Anicca deine Bewertung, die Uhrzeit und die pseudonyme ID der Antwort für die Forschung. Der Chattext wird nicht mitgesendet.",
            ptBR: "É opcional. Ao enviar, você compartilha sua avaliação, o horário e o ID pseudônimo da resposta com a Anicca para pesquisa. O texto da conversa não é incluído."))
            .font(.subheadline)
    }

    private var sendButton: some View {
        Button {
            guard let selection, !submitted else { return }
            submitted = true
            presented = false
            submit(selection)
        } label: {
            Text(L10n.t6(ko: "이 평가를 연구용으로 보내기",
                ja: "この評価を研究用に送る", en: "Send this rating for research",
                es: "Enviar valoración para investigación", fr: "Envoyer cet avis pour la recherche",
                de: "Bewertung für die Forschung senden", ptBR: "Enviar avaliação para pesquisa"))
                .font(.headline)
                .padding(12)
                .frame(maxWidth: .infinity, minHeight: 44)
                .background(selection == nil ? Theme.edge : Theme.greenBright, in: RoundedRectangle(cornerRadius: 14))
        }
        .disabled(selection == nil || submitted)
        .accessibilityIdentifier("v13-reply-benefit-send")
    }
}

#if DEBUG || ANICCA_INTERNAL_VOICE
/// Kept outside the account-scoped chat history during Apple sign-in.
struct ChatVoiceSheet: View {
    @Binding var showVoice: Bool

    var body: some View {
        NavigationStack {
            VoiceDuet(autoStart: true)
            .analyticsScreen(.v13Voice, flowID: "v13-chat-sheet")
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button(L10n.t6(ko: "닫기", ja: "閉じる", en: "Close",
                            es: "Cerrar", fr: "Fermer",
                            de: "Schließen", ptBR: "Fechar")) { showVoice = false }
                    }
                }
        }
    }
}
#endif
