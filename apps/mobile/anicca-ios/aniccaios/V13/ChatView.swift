import SwiftUI

// チャット1画面(タブなし)= A案 ChatView v2。ゴール・ツインの学びはチャット内カード。
// 返信は Manager(/manager/chat)だけが作る。つながらないときは正直に「つながらない」と出す。
struct ChatView: View {
    @EnvironmentObject private var state: OnboardingState
    @State private var draft = ""
    @State private var messages: [ChatMessage] = ChatView.loadMessages()
    // 非ターンバイターン(Muse式): 返答を待たずに次を送れる。pending=応答待ちの数。
    @State private var outbox = ChatOutbox()
    private var pending: Int { outbox.pending }
    @State private var showVoice = false
    @State private var quietTurns: Set<UUID> = []
    @State private var showComedy = false
    @State private var comedyCheckIn: UUID?
    @State private var checkInReply: String?
    @State private var doneGoals: Set<Int> = []
    // ゴール達成の報酬モーメント (既存 Rive living_home.riv の WordChanged トリガーを鳴らす合図)。
    // チェック時だけ更新し、チェック解除では鳴らさない。
    @State private var rewardToken: String? = nil
    @FocusState private var focused: Bool
    @State private var didInitialScroll = false

    private struct ChatMessage: Identifiable, Equatable, Codable {
        var id = UUID()
        let fromUser: Bool
        let text: String
        var isComedy: Bool? = nil  // optional for existing histories
    }

    private static let storeKey = "v13.chat.messages"
    private static func loadMessages() -> [ChatMessage] {
        guard let d = UserDefaults.standard.data(forKey: storeKey),
              let m = try? JSONDecoder().decode([ChatMessage].self, from: d) else { return [] }
        return m
    }
    private func persist() {
        if let d = try? JSONEncoder().encode(Array(messages.suffix(60))) {
            UserDefaults.standard.set(d, forKey: Self.storeKey)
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
        if await ChatClient(baseURL: base).createTwin(answers: a) { UserDefaults.standard.set(true, forKey: key) }
    }

    private func recentChat() -> String {
        let t = messages.filter { $0.isComedy != true }.suffix(6).map { ($0.fromUser ? "U: " : "A: ") + $0.text }.joined(separator: " | ")
        return String(t.suffix(700))
    }

    private var goals: [String] {
        let custom = state.goal.trimmingCharacters(in: .whitespaces)
        var g = [L10n.t("布団から出る", "Get out of bed"), L10n.t("水を飲む", "Drink water")]
        if !custom.isEmpty { g.append(custom) }
        return g
    }

    var body: some View {
        VStack(spacing: 0) {
            header
            twinChip
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        bubble(L10n.t("はじめまして、\(state.name)! わたしがアニッチャだよ。ここがホーム。話したいときは、いつでもここに来てね",
                                      "Hi \(state.name)! I am Anicca. This is home. Come talk here anytime"))
                            .accessibilityIdentifier("v13-chat-first-message")

                        goalsCard

                        interviewBanner

                        if showFeedbackInvite {
                            FeedbackInviteCard {
                                FeedbackInvite.close()
                                withAnimation { showFeedbackInvite = false }
                            }
                        } else if showClingingSurvey {
                            ClingingSurveyCard {
                                ClingingSurvey.close()
                                withAnimation { showClingingSurvey = false }
                            }
                        }

                        ForEach(messages) { m in
                            if m.fromUser {
                                userBubble(m.text)
                                if quietTurns.contains(m.id) {
                                    Text(L10n.t("既読・いまは見守ります", "Read · giving you space"))
                                        .font(.footnote).foregroundStyle(Theme.grey)
                                        .frame(maxWidth: .infinity, alignment: .trailing)
                                }
                                if let turn = outbox.failed[m.id] { retryCard(turn) }
                            } else {
                                bubble(m.text).accessibilityIdentifier("v13-chat-reply")
                                if comedyCheckIn == m.id { comedyFeedback }
                            }
                        }
                        if pending > 0 { typing }
                        Color.clear.frame(height: 1).id("bottom")
                    }
                    .padding(.horizontal, 16)
                    .padding(.top, 16)
                }
                .scrollDismissesKeyboard(.interactively)
                .onAppear {
                    if !didInitialScroll && messages.isEmpty {
                        didInitialScroll = true
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                            proxy.scrollTo("ivBanner", anchor: .bottom)
                        }
                    }
                }
                .onChange(of: messages) { _ in persist(); withAnimation { proxy.scrollTo("bottom") } }
                .onChange(of: pending) { _ in withAnimation { proxy.scrollTo("bottom") } }
            }
            inputBar
        }
        .background(Theme.bg.ignoresSafeArea())
        .sheet(isPresented: $showGate) { gateSheet }
        .sheet(isPresented: $showVoice) {
            NavigationStack {
                VoiceDuet()
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(L10n.t("閉じる", "Close")) { showVoice = false }
                        }
                    }
            }
        }
        .sheet(isPresented: $showMenu) {
            V13MenuSheet(onOpenPro: { DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { showGate = true } })
                .environmentObject(state)
                .presentationDetents([.large])
        }
        .sheet(isPresented: $showInterview) {
            InterviewView()
                .environmentObject(state)
        }
        // キーボードが開いたまま面談に入ると、閉じた後もキーボードが残りタブバーを覆う不具合の修正 (12/8)
        .onChange(of: showInterview) { shown in if shown { focused = false } }
        .onDisappear { focused = false; V13Analytics.chatClosed() }   // 別タブに移るときもキーボードを閉じる
        .task {
            guard let b = ManagerConfig.baseURL else { return }
            await ChatClient(baseURL: b).warmUp()
            await syncTwinIfNeeded(base: b)
            await loadTwinChip()
        }
        .onAppear {
            FeedbackInvite.recordActiveDay()
            ClingingSurvey.recordActiveDay()
            V13Analytics.chatOpened()
            showFeedbackInvite = FeedbackInvite.shouldShowCard()
            showClingingSurvey = ClingingSurvey.shouldShowCard()
            // 開くたびに7日分を張り直す(窓が尽きないように)。未許可ならシステムが捨てるので無害。
            ReminderPlanner.scheduleNextDays(name: state.name, goal: state.goal)
            // 配信済みの朝夜リマインダーを、研究データへの同意があるときだけ判断+結果として記録する (anicca#9758)。
            ReminderPlanner.logDeliveredOnOpen { id, deliveredAt, openedWithin30m in
                DispatchQueue.main.async {
                    DecisionRecorder.shared.pushReminder(caseId: id, deliveredAt: deliveredAt,
                                                         outcome: openedWithin30m ? "app_opened" : nil)
                }
            }
            DecisionRecorder.shared.flushSoon()
        }
    }

    // MARK: 1日の無料枠(ユーザーのメッセージ数)。課金済みなら無制限。
    static let dailyFreeLimit = 5
    @MainActor static var isEntitled: @MainActor () -> Bool = { AppState.shared.subscriptionInfo.isEntitled }   // 既存アプリのRevenueCat権利
    @State private var showGate = false
    @State private var showMenu = false
    @State private var showInterview = false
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
    // MARK: 面談(インタビュー)の入口。専用画面で深い質問を重ね、ツインの精度を上げる (理想UI、anicca-ops #1616)
    private var interviewBanner: some View {
        Button { focused = false; showInterview = true } label: {
            HStack(spacing: 10) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("5問だけ聞かせて!", "Just 5 questions!"))
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text(L10n.t("答えるほど、わたしの理解が深まるよ", "Every answer makes me understand you better"))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer()
                Text(L10n.t("こたえる", "Answer"))
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .padding(.horizontal, 18)
                    .padding(.vertical, 9)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .background(RoundedRectangle(cornerRadius: 12).fill(Theme.greenEdge).offset(y: 3))
            }
            .padding(12)
            .background(Theme.card)
            .clipShape(RoundedRectangle(cornerRadius: 16))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("v13-iv-open")
        .padding(.bottom, 16)
        .id("ivBanner")
    }

    private var gateSheet: some View {
        // 実課金: 既存の RevenueCat ペイウォール。購入成功で枠が外れ、閉じれば明日また話せる。
        PaywallFlowContainer(onPurchaseSuccess: { _ in showGate = false },
                             onDismiss: { showGate = false },
                             flowID: "v13-chat-gate")
            .accessibilityIdentifier("v13-gate")
    }

    // MARK: header (Muse-style floating circular mascot; zero chat clipping)
    private var header: some View {
        HStack(alignment: .center) {
            Button { showMenu = true } label: {
                Image(systemName: "line.3.horizontal")
                    .foregroundStyle(Theme.ink)
                    .frame(width: 44, height: 44)
                    .background(Theme.card)
                    .clipShape(Circle())
                    .shadow(color: .black.opacity(0.06), radius: 6, y: 2)
            }
            .accessibilityLabel(L10n.t("メニュー", "Menu"))
            .accessibilityIdentifier("v13-menu-button")

            Spacer()

            VStack(spacing: 3) {
                MascotView(
                    expression: pending > 0 ? "thinking" : "happy",
                    height: 44,
                    celebrateToken: rewardToken.map { AnyHashable($0) },
                    celebrateExpression: "laughing"
                )
                .frame(width: 52, height: 52)
                .background(Theme.card)
                .clipShape(Circle())
                .overlay(Circle().stroke(Theme.edge, lineWidth: 1))
                .shadow(color: .black.opacity(0.08), radius: 8, y: 3)

                Text(L10n.t("アニッチャ", "Anicca"))
                    .font(.caption2.bold())
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 10)
                    .padding(.vertical, 3)
                    .background(Theme.card)
                    .clipShape(Capsule())
                    .shadow(color: .black.opacity(0.05), radius: 4, y: 1)
            }
            .accessibilityIdentifier("v13-muse-header")

            Spacer()
            comedyButton

            HStack(spacing: 4) {
                Image(systemName: doneGoals.count == goals.count && !goals.isEmpty ? "checkmark.circle.fill" : "circle")
                    .font(.caption)
                    .foregroundStyle(doneGoals.count == goals.count && !goals.isEmpty ? Theme.green : Theme.grey)
                Text("\(doneGoals.count)/\(goals.count)")
                    .font(.caption.bold())
                    .foregroundStyle(Theme.ink)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(Theme.card)
            .clipShape(Capsule())
            .shadow(color: .black.opacity(0.06), radius: 6, y: 2)
            .accessibilityElement(children: .combine)
            .accessibilityLabel(L10n.t("今日のゴール \(doneGoals.count) / \(goals.count)", "Today's goals \(doneGoals.count) of \(goals.count)"))
            .accessibilityIdentifier("v13-header-goals-pill")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 6)
    }

    // MARK: cards
    private var goalsCard: some View {
        card(title: L10n.t("今日のゴール", "Today"), trailing: "\(doneGoals.count)/\(goals.count)") {
            ForEach(Array(goals.enumerated()), id: \.offset) { i, g in
                Button { toggleGoal(i) } label: { goalRow(g, done: doneGoals.contains(i)) }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-goal-\(i)")
            }
        }
    }

    // MARK: input
    private var canSend: Bool { !draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }

    private var quickReplies: [String] {
        [L10n.t("いまから行ってくる", "Doing it now"), L10n.t("あとでやる", "Later"), L10n.t("ちょっとつらい", "Feeling low")]
    }

    private var inputBar: some View {
        VStack(spacing: 8) {
            if draft.isEmpty && !focused {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 8) {
                        ForEach(quickReplies, id: \.self) { q in
                            Button { guard V13ChatSendGate.quickReplyAllowed(pending: pending) else { return }; draft = q; send() } label: {   // 返答待ち中の連打で同じ文が何通も飛ぶのを防ぐ
                                Text(q).font(.footnote.weight(.semibold)).foregroundStyle(Theme.blue)
                                    .padding(.horizontal, 12).padding(.vertical, 7)
                                    .background(Theme.blueSoft)
                                    .clipShape(Capsule())
                                    .overlay(Capsule().stroke(Theme.blueEdge, lineWidth: 2))
                            }
                            .buttonStyle(PillButtonStyle())
                            .disabled(!V13ChatSendGate.quickReplyAllowed(pending: pending))
                            .opacity(pending > 0 ? 0.5 : 1)
                            .accessibilityIdentifier("v13-quick-reply")
                        }
                    }
                    .padding(.horizontal, 14)
                }
            }
            HStack(alignment: .bottom, spacing: 8) {
                TextField(L10n.t("アニッチャに返事を書く", "Message Anicca"), text: $draft, axis: .vertical)
                    .lineLimit(1...4)
                    .focused($focused)
                    .submitLabel(.send)
                    .onSubmit { send() }
                    .onChange(of: draft) { v in   // 複数行入力では改行キーが改行になるため、改行が入ったら送信する
                        if v.contains("\n") {
                            draft = v.replacingOccurrences(of: "\n", with: "")
                            send()
                        }
                    }
                    .padding(.horizontal, 16).padding(.vertical, 12)
                    .background(Theme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 22))
                    .overlay(RoundedRectangle(cornerRadius: 22).stroke(focused ? Theme.blueEdge : Theme.edge, lineWidth: 2))
                    .accessibilityIdentifier("v13-chat-input")
                if draft.isEmpty {
                    Button { focused = false; showVoice = true } label: {
                        Image(systemName: "waveform")
                            .font(.headline).foregroundStyle(Theme.ink)
                            .frame(width: 46, height: 46)
                            .background(Theme.card, in: Circle())
                    }
                    .accessibilityLabel(L10n.t("声で話す", "Talk to Anicca"))
                    .accessibilityIdentifier("v13-voice-call")
                    .disabled(pending > 0)
                }
                Button { send() } label: {
                    Image(systemName: "arrow.up")
                        .font(.body.bold()).foregroundStyle(.white)
                        .frame(width: 46, height: 46)
                        .background(canSend ? Theme.greenBright : Theme.edge)
                        .clipShape(Circle())
                }
                .disabled(!canSend)
                .accessibilityIdentifier("v13-chat-send")
            }
            .padding(.horizontal, 14)
        }
        .padding(.vertical, 10)
    }

    // MARK: actions
    private func toggleGoal(_ i: Int) {
        let nowDone = !doneGoals.contains(i)
        if nowDone { doneGoals.insert(i); rewardToken = UUID().uuidString } else { doneGoals.remove(i) }
        guard nowDone else { return }
        // 目標達成は、24時間以内に最後に出した介入 (チャット返信か通知) の近い結果として記録する。
        // 目標文・何番目の目標かは送らない (送るのは completed_step という種類と時刻だけ)。
        if let c = DecisionRecorder.shared.latestCase(within: 24 * 3600) {
            DecisionRecorder.shared.record("completed_step", caseId: c)
        }
    }

    /// 直前のアニッチャの返信 (= 判断 1 件) の ID。次にユーザーが送ったら、その判断への responded を記録する。
    @State private var stimulusId: String? = nil

    private func send() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }   // 返答待ちでも送れる
        if quotaReached() { showGate = true; return }
        quotaCount()
        draft = ""
        let replyTo = stimulusId
        stimulusId = nil
        if let replyTo { DecisionRecorder.shared.record("responded", caseId: replyTo) }
        var ctx = ["lang": L10n.lang, "intervention_channel": "chat"]
        let recent = String(recentChat().unicodeScalars.suffix(700))
        if !recent.isEmpty { ctx["recent_chat"] = recent }
        submit(ChatTurn(text: text, context: ctx, replyTo: replyTo))
    }

    private func requestComedy(_ style: ComedyFormat) {
        guard pending == 0 else { return }
        if quotaReached() { showGate = true; return }
        quotaCount()
        submit(style.turn(lang: L10n.lang))
    }

    private func submit(_ turn: ChatTurn) {
        messages.append(ChatMessage(id: turn.id, fromUser: true, text: turn.text, isComedy: turn.comedy != nil))
        deliver(turn)
    }

    private func deliver(_ turn: ChatTurn) {
        guard outbox.begin(turn) else { return }
        comedyCheckIn = nil
        checkInReply = nil
        guard let base = ManagerConfig.baseURL else {
            outbox.finish(turn, failed: true)
            return
        }
        Task { @MainActor in
            let outcome = await ChatClient(baseURL: base).reply(
                to: turn.text, context: turn.context, replyToDeliveryId: turn.replyTo)
            switch outcome {
            case .silence:
                guard outbox.finish(turn, failed: false) else { return }
                quietTurns.insert(turn.id)
            case .success(let reply, let latencyMs):
                guard outbox.finish(turn, failed: false) else { return }
                V13Analytics.chatReplyLatency(latencyMs: latencyMs)
                let message = ChatMessage(fromUser: false, text: reply, isComedy: turn.comedy != nil)
                if turn.comedy != nil {
                    comedyCheckIn = message.id
                    checkInReply = nil
                    stimulusId = nil
                } else {
                    let sid = "chat-\(UUID().uuidString)"
                    stimulusId = sid
                    V13Analytics.chatReplyDelivered(deliveryId: sid)
                    DecisionRecorder.shared.chatReplyShown(caseId: sid,
                                                           priorTurns: messages.filter { $0.fromUser && $0.isComedy != true }.count,
                                                           answers: state.answers)
                }
                messages.append(message)
            case .failure(let reason, let latencyMs):
                guard outbox.finish(turn, failed: true) else { return }
                V13Analytics.chatReplyFailed(reason: reason, latencyMs: latencyMs)
            }
        }
    }

    private func retryCard(_ turn: ChatTurn) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(L10n.t("いまは返事を受け取れませんでした。", "Couldn't get a reply just now."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Button { deliver(turn) } label: {
                Label(L10n.t("もう一度送る", "Retry"), systemImage: "arrow.clockwise")
                    .font(.footnote.bold()).foregroundStyle(Theme.blue)
                    .frame(minHeight: 44)
            }
            .disabled(turn.comedy != nil && pending > 0)
            .accessibilityIdentifier("v13-chat-retry")
        }
        .padding(.horizontal, 4)
        .accessibilityIdentifier("v13-chat-offline")
    }

    private var comedyButton: some View {
        Button { showComedy = true } label: {
            Image(systemName: "theatermasks.fill")
                .foregroundStyle(Theme.ink).frame(width: 44, height: 44)
                .background(Theme.card, in: Circle())
        }
        .disabled(pending > 0)
        .accessibilityIdentifier("v13-comedy")
        .accessibilityLabel(L10n.t("AI芸人とひと笑い", "AI comedian"))
        .confirmationDialog(L10n.t("アニッチャとひと笑い", "A laugh with Anicca"),
                            isPresented: $showComedy, titleVisibility: .visible) {
            Button(L10n.t("日用品の一発ネタ", "Everyday one-liner")) { requestComedy(.oneLiner) }
            Button(L10n.t("大喜利「やさしい目覚まし」", "Comedy challenge: A kind alarm clock")) { requestComedy(.ogiri) }
            Button(L10n.t("やめる", "Cancel"), role: .cancel) {}
        } message: {
            Text(L10n.t("選ぶと1通送信します。", "Your choice sends one message."))
        }
    }

    @ViewBuilder private var comedyFeedback: some View {
        if let checkInReply {
            Text(checkInReply).font(.footnote).foregroundStyle(Theme.ink)
        } else {
            VStack(alignment: .leading, spacing: 4) {
                Text(L10n.t("いまの気分は？（任意・送信しません）", "How do you feel? Optional, stays here."))
                    .font(.footnote).foregroundStyle(Theme.grey)
                ViewThatFits(in: .horizontal) {
                    HStack { checkInOptions }
                    VStack(alignment: .leading) { checkInOptions }
                }
            }
            .padding(.leading, 42)
            .accessibilityIdentifier("v13-comedy-check-in")
        }
    }

    @ViewBuilder private var checkInOptions: some View {
        Button(L10n.t("少し楽", "Lighter")) {
            checkInReply = L10n.t("ここでひと息つこう。", "Let's take a breather.")
        }
        Button(L10n.t("同じ", "Same")) {
            checkInReply = L10n.t("無理に笑わなくて大丈夫。", "No need to force a laugh.")
        }
        Button(L10n.t("つらくなった", "Worse")) {
            checkInReply = L10n.t("ここで笑いはおしまい。話したいことがあれば聞くよ。", "Let's stop the jokes. I'm here to listen.")
        }
    }

    // MARK: pieces
    private var typing: some View {
        HStack(spacing: 8) {
            avatar
            HStack(spacing: 6) {
                Text(L10n.t("アニッチャが考え中", "Anicca is thinking"))
                    .font(.footnote).foregroundStyle(Theme.grey)
                Text("…").font(.body)
            }
            .padding(.horizontal, 14).padding(.vertical, 8)
            .background(Theme.card).clipShape(RoundedRectangle(cornerRadius: 16))
        }
        .accessibilityIdentifier("v13-chat-typing")
    }

    private var avatar: some View {
        Image("v13-happy").resizable().scaledToFit().frame(width: 34, height: 34)
            .background(Theme.green.opacity(0.2)).clipShape(Circle())
    }

    // Simile 要素 (ポジショニング方針 12/9 23:51): ツインの状態チップ。
    // 正直な状態だけを表示する: サーバの GET /twin の stats (記憶件数) が読めたときだけ件数を出し、
    // 読めないときは何も出さない (「シミュレーション中」など実際に起きていない状態は表示しない)。
    @State private var twinMemoryCount: Int? = nil

    @ViewBuilder private var twinChip: some View {
        if let n = twinMemoryCount {
            HStack(spacing: 6) {
                Image(systemName: "circle.hexagongrid.fill")
                    .foregroundStyle(Theme.blue)
                Text(n > 0
                     ? L10n.t("ツインの記憶: \(n)件", "Twin memories: \(n)")
                     : L10n.t("ツインの記憶: まだ0件。面談で教えてね", "Twin memories: 0. Tell me in an interview"))
                    .font(.caption)
                    .foregroundStyle(Theme.ink)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 6)
            .background(Theme.blueSoft)
            .clipShape(Capsule())
            .frame(maxWidth: .infinity)
            .accessibilityIdentifier("v13-twin-chip")
            .padding(.bottom, 6)
        }
    }

    private func loadTwinChip() async {
        guard let base = ManagerConfig.baseURL else { return }
        let client = ChatClient(baseURL: base)
        guard let rb = await client.fetchTwin() else { return }
        let stats = (rb["stats"] as? [String: Any]) ?? rb
        if let n = (stats["memories"] ?? stats["count"] ?? stats["n"]) as? Int {
            await MainActor.run { twinMemoryCount = n }
        }
    }

    private func bubble(_ text: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            avatar
            Text(text)
                .font(.body)
                .padding(12)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 16))
                .shadow(color: .black.opacity(0.05), radius: 3, y: 2)
            Spacer(minLength: 24)
        }
    }

    private func userBubble(_ text: String) -> some View {
        HStack {
            Spacer(minLength: 56)
            Text(text)
                .font(.body)
                .padding(12)
                .background(Color(red: 0.87, green: 0.93, blue: 0.89))
                .clipShape(RoundedRectangle(cornerRadius: 16))
        }
    }

    private func card<Content: View>(title: String, trailing: String?, @ViewBuilder _ content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(title).font(.caption).foregroundStyle(Theme.grey)
                Spacer()
                if let trailing { Text(trailing).font(.caption.bold()).foregroundStyle(Theme.green) }
            }
            content().font(.subheadline)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .shadow(color: .black.opacity(0.05), radius: 3, y: 2)
    }

    private func goalRow(_ text: String, done: Bool) -> some View {
        HStack(spacing: 10) {
            ZStack {
                Circle().stroke(Theme.green, lineWidth: 2)
                if done { Circle().fill(Theme.green); Image(systemName: "checkmark").font(.caption.bold()).foregroundStyle(.white) }
            }
            .frame(width: 22, height: 22)
            Text(text).strikethrough(done).foregroundStyle(done ? Theme.grey : Theme.ink)
            Spacer()
        }
        .padding(10)
        .contentShape(Rectangle())
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Theme.grey.opacity(0.25)))
    }
}
