import SwiftUI

// チャット1画面(タブなし)= A案 ChatView v2。ゴール・ツインの学びはチャット内カード。
// 返信は Manager(/manager/chat)だけが作る。つながらないときは正直に「つながらない」と出す。
struct ChatView: View {
    @Environment(OnboardingState.self) private var state
    @State private var draft = ""
    @State private var messages: [ChatMessage] = ChatView.loadMessages()
    // 非ターンバイターン(Muse式): 返答を待たずに次を送れる。pending=応答待ちの数。
    @State private var pending = 0
    @State private var failed = false
    @State private var doneGoals: Set<Int> = []
    @FocusState private var focused: Bool

    private struct ChatMessage: Identifiable, Equatable, Codable {
        var id = UUID()
        let fromUser: Bool
        let text: String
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
        let t = messages.dropLast().suffix(6).map { ($0.fromUser ? "U: " : "A: ") + $0.text }.joined(separator: " | ")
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
            mascotStage
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        bubble(L10n.t("はじめまして、\(state.name)! わたしがアニッチャだよ。ここがホーム。話したいときは、いつでもここに来てね",
                                      "Hi \(state.name)! I am Anicca. This is home. Come talk here anytime"))
                            .accessibilityIdentifier("v13-chat-first-message")

                        goalsCard

                        learnedCard

                        ForEach(messages) { m in
                            if m.fromUser { userBubble(m.text) } else { bubble(m.text) }
                        }
                        if pending > 0 { typing }
                        if failed {
                            Text(L10n.t("いま、アニッチャにつながらないみたい。少ししてからもう一度送ってね", "Can't reach Anicca right now. Please try again in a moment."))
                                .font(.footnote).foregroundStyle(Theme.grey)
                                .padding(.horizontal, 4)
                                .accessibilityIdentifier("v13-chat-offline")
                        }
                        Color.clear.frame(height: 1).id("bottom")
                    }
                    .padding(.horizontal, 16)
                    .padding(.top, 8)
                }
                .scrollDismissesKeyboard(.interactively)
                .onChange(of: messages) { _, _ in persist(); withAnimation { proxy.scrollTo("bottom") } }
                .onChange(of: pending) { _, _ in withAnimation { proxy.scrollTo("bottom") } }
            }
            interviewBanner
            inputBar
        }
        .background(Theme.bg.ignoresSafeArea())
        .sheet(isPresented: $showGate) { gateSheet }
        .sheet(isPresented: $showMenu) {
            V13MenuSheet(streak: streak, onOpenPro: { DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { showGate = true } })
                .environment(state)
        }
        .sheet(isPresented: $showInterview) {
            InterviewView()
                .environment(state)
        }
        .task {
            guard let b = ManagerConfig.baseURL else { return }
            await ChatClient.warmUp(baseURL: b)
            await syncTwinIfNeeded(base: b)
        }
        .onAppear {
            // 開くたびに7日分を張り直す(窓が尽きないように)。未許可ならシステムが捨てるので無害。
            ReminderPlanner.scheduleNextDays(name: state.name, goal: state.goal)
            ReminderPlanner.logDeliveredOnOpen { id, event in
                DispatchQueue.main.async { recordEvent(event, id: id, value: nil) }
            }
        }
    }

    // MARK: 1日の無料枠(ユーザーのメッセージ数)。課金済みなら無制限。
    static let dailyFreeLimit = 5
    @MainActor static var isEntitled: @MainActor () -> Bool = { AppState.shared.subscriptionInfo.isEntitled }   // 既存アプリのRevenueCat権利
    @State private var showGate = false
    @State private var showMenu = false
    @State private var showInterview = false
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
        Button { showInterview = true } label: {
            HStack(spacing: 10) {
                VStack(alignment: .leading, spacing: 2) {
                    Text("5問だけ聞かせて!")
                        .font(.subheadline.bold())
                        .foregroundStyle(Theme.ink)
                    Text("答えるほど、わたしの理解が深まるよ")
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
                Spacer()
                Text("こたえる")
                    .font(.subheadline.bold())
                    .foregroundStyle(.white)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 8)
                    .background(Theme.greenBright)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
            }
            .padding(12)
            .background(Theme.card)
            .clipShape(RoundedRectangle(cornerRadius: 16))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge, lineWidth: 1))
            .padding(.horizontal, 16)
            .padding(.bottom, 6)
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("v13-iv-open")
    }

    private var gateSheet: some View {
        // 実課金: 既存の RevenueCat ペイウォール。購入成功で枠が外れ、閉じれば明日また話せる。
        PaywallFlowContainer(onPurchaseSuccess: { _ in showGate = false },
                             onDismiss: { showGate = false },
                             flowID: "v13-chat-gate")
            .accessibilityIdentifier("v13-gate")
    }

    // MARK: ストリーク(ユーザーが話しかけた日の連続日数)
    private static let daysKey = "v13.chat.days"
    @State private var streak = ChatView.computeStreak()
    private static func dayString(_ d: Date) -> String {
        let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd"; f.locale = Locale(identifier: "en_US_POSIX"); return f.string(from: d)
    }
    private static func computeStreak() -> Int {
        let days = Set(UserDefaults.standard.stringArray(forKey: daysKey) ?? [])
        var d = Date(); var n = 0
        if !days.contains(dayString(d)), let y = Calendar.current.date(byAdding: .day, value: -1, to: d) { d = y }
        while days.contains(dayString(d)) {
            n += 1
            guard let p = Calendar.current.date(byAdding: .day, value: -1, to: d) else { break }
            d = p
        }
        return n
    }
    private func markToday() {
        var days = UserDefaults.standard.stringArray(forKey: ChatView.daysKey) ?? []
        let t = ChatView.dayString(Date())
        if !days.contains(t) { days.append(t); UserDefaults.standard.set(Array(days.suffix(400)), forKey: ChatView.daysKey) }
        streak = ChatView.computeStreak()
    }

    // MARK: マスコット・ステージ (Finch の型: ホームにキャラクターがいる。緩やかな上下動で生きている感じに)
    @State private var mascotBobbing = false
    private var mascotStage: some View {
        Image("v13-happy")
            .resizable().scaledToFit()
            .frame(height: 96)
            .offset(y: mascotBobbing ? -5 : 0)
            .animation(.easeInOut(duration: 1.6).repeatForever(autoreverses: true), value: mascotBobbing)
            .onAppear { mascotBobbing = true }
            .accessibilityIdentifier("v13-mascot-stage")
    }

    // MARK: header
    private var header: some View {
        HStack {
            Button { showMenu = true } label: {
                Image(systemName: "line.3.horizontal")
                    .foregroundStyle(Theme.ink)
                    .frame(width: 44, height: 44)
                    .background(Theme.card).clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .accessibilityLabel(L10n.t("メニュー", "Menu"))
            .accessibilityIdentifier("v13-menu-button")
            Spacer()
            Button { showMenu = true } label: {
                Label("\(streak)", systemImage: "flame.fill")
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.accent)
                    .padding(.horizontal, 14).padding(.vertical, 9)
                    .background(Theme.card).clipShape(Capsule())
            }
            .accessibilityIdentifier("v13-streak-button")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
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

    private var learnedCard: some View {
        card(title: L10n.t("アニッチャが知ったこと", "What Anicca learned"), trailing: nil) {
            Text("・\(L10n.t("目標", "Goal")): \(state.goal.isEmpty ? L10n.t("まだひみつ", "a secret for now") : state.goal)")
            Text("・\(L10n.t("ねむり", "Sleep")): \(state.sleepTitle ?? "--")")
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
                            Button { draft = q; send() } label: {
                                Text(q).font(.footnote.weight(.semibold)).foregroundStyle(Theme.blue)
                                    .padding(.horizontal, 12).padding(.vertical, 7)
                                    .background(Theme.blueSoft)
                                    .clipShape(Capsule())
                                    .overlay(Capsule().stroke(Theme.blueEdge, lineWidth: 2))
                            }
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
        if nowDone { doneGoals.insert(i) } else { doneGoals.remove(i) }
        guard nowDone, let client = ManagerConfig.make() else { return }
        // 目標文そのものは送らない(値は端末内の並び番号だけ)。
        let outcome = ManagerOutcome(deliveryId: "goal-\(i)-\(UUID().uuidString)", event: "goal_done",
                                     value: "goal-\(i)", observedAt: ISO8601DateFormatter().string(from: Date()))
        Task { await client.record(outcome) }
    }

    @State private var stimulusId: String? = nil

    private func recordEvent(_ event: String, id: String, value: String?) {
        guard let client = ManagerConfig.make() else { return }
        let o = ManagerOutcome(deliveryId: id, event: event, value: value, observedAt: ISO8601DateFormatter().string(from: Date()))
        Task { await client.record(o) }
    }

    private func send() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }   // 返答待ちでも送れる
        if quotaReached() { showGate = true; return }
        quotaCount()
        markToday()
        draft = ""
        failed = false
        messages.append(ChatMessage(fromUser: true, text: text))
        // 刺激(直前のアニッチャの発話)への返答は /manager/chat の reply_to_delivery_id に一本化(#1385)。本文は送らない。
        let replyTo = stimulusId; stimulusId = nil
        guard let base = ManagerConfig.baseURL else { failed = true; return }
        pending += 1
        var ctx: [String: String] = ["lang": L10n.lang, "time_zone": TimeZone.current.identifier]
        if let band = OnboardingSemantics.sleepBand(state.answers["sleep"]?.first) { ctx["sleep_band"] = band }
        if !state.goal.isEmpty { ctx["goal_text"] = state.goal }
        let rc = recentChat(); if !rc.isEmpty { ctx["recent_chat"] = rc }
        for (k, v) in state.answers where k.hasPrefix("b5_") || k == "risk" || k == "loss" { if let a = v.first { ctx[k] = a } }
        Task {
            let reply = await ChatClient(baseURL: base).reply(to: text, context: ctx, replyToDeliveryId: replyTo)
            await MainActor.run {
                pending = max(0, pending - 1)
                if let reply {
                    messages.append(ChatMessage(fromUser: false, text: reply))
                    let sid = "chat-\(UUID().uuidString)"; stimulusId = sid
                    recordEvent("delivered", id: sid, value: nil)
                } else { failed = true }
            }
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
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Theme.grey.opacity(0.25)))
    }
}
