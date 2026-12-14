import SwiftUI

/// Start once for live turns. Typing and manual playback are optional.
struct VoiceDuet: View {
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var audio = DuetAudio()
    @State private var style = DuetStyle.auto
    @State private var draft = ""
    @State private var privateCall = false
    @State private var manual = false
    @AppStorage(ConsentStore.key) private var consent = false
    @State private var gate = DuetPolicy()
    @State private var task: Task<Void, Never>?
    @State private var notice: String?
    @FocusState private var typing: Bool

    private func title(_ mode: DuetStyle) -> String {
        switch mode {
        case .auto: return L10n.t("おまかせ", "Anicca picks")
        case .comic: return L10n.t("漫才・コント", "Comedy duo")
        case .encourage: return L10n.t("背中を押す", "Encourage")
        case .listen: return L10n.t("話を聴く", "Listen")
        }
    }

    private var text: String { draft.trimmingCharacters(in: .whitespacesAndNewlines) }

    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                MascotView(expression: gate.pending ? "thinking" : "happy", height: 100)
                if gate.live != .off {
                    livePanel
                } else if gate.reply == nil {
                    composer
                } else {
                    response
                }
                if let message = audio.errorMessage ?? notice {
                    Text(message).font(.footnote).foregroundStyle(Theme.ink)
                }
            }
            .padding(20)
        }
        .scrollDismissesKeyboard(.interactively)
        // Keep Send above the software keyboard, even with a multiline draft.
        .safeAreaInset(edge: .bottom, spacing: 0) {
            if manual && gate.live == .off && gate.reply == nil {
                controls
                    .padding(.horizontal, 20)
                    .padding(.vertical, 8)
                    .background(Theme.bg)
            }
        }
        .background(Theme.bg.ignoresSafeArea())
        .navigationTitle(L10n.t("声で掛け合う", "Talk with Anicca"))
        .navigationBarTitleDisplayMode(.inline)
        .onDisappear { reset() }
        .onChange(of: consent) { agreed in
            if !agreed { reset() }
        }
        .onChange(of: audio.interruption) { _ in reset(keepDraft: gate.live == .off) }
        .onChange(of: scenePhase) { phase in
            if phase == .background { reset() }
            else if phase == .inactive {
                // Permission sheets briefly deactivate the scene. Never start capturing while inactive.
                if audio.busy { privateCall = false }
                else { reset(keepDraft: gate.live == .off) }
            }
        }
    }

    @ViewBuilder private var composer: some View {
        Text(L10n.t("今日はどんなふうに話そうか？", "How can I be here for you?"))
            .font(.headline).foregroundStyle(Theme.ink)
        Picker(L10n.t("返し方", "Response style"), selection: $style) {
            ForEach(DuetStyle.allCases, id: \.rawValue) { item in
                Text(title(item)).tag(item)
            }
        }
        .pickerStyle(.menu)
        .accessibilityIdentifier("v13-duet-style")
        .onChange(of: style) { _ in reset(keepDraft: true) }
        if !gate.pending {
            Text(L10n.t("先に話しかけてね。ひと息ついたら、声で返すよ。",
                        "You go first. I’ll answer out loud when you pause."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Button { startLive() } label: {
                Label(L10n.t("ライブ会話を始める", "Start live conversation"), systemImage: "waveform")
                    .frame(maxWidth: .infinity, minHeight: 44)
            }
            .buttonStyle(.borderedProminent)
            .disabled(audio.busy || audio.listening)
            .accessibilityIdentifier("v13-duet-live-start")
            Text(L10n.t("発話を端末で文字に変換し、直近2往復と一緒にAIに自動送信します。1回30秒まで、送信ごとに利用枠を使います。周囲の声も入ります。全員の同意を得てください。",
                        "Each turn uses quota. Up to 30 seconds of on-device dictation and two recent exchanges are sent as text automatically. Get consent from everyone nearby."))
                .font(.footnote).foregroundStyle(Theme.grey)
            Divider()
        }
        DisclosureGroup(L10n.t("文字で入力・手動再生", "Type and play manually"), isExpanded: $manual) {
            manualControls
        }
        .onChange(of: manual) { expanded in
            if !expanded { reset(keepDraft: true) }
        }
    }

    @ViewBuilder private var manualControls: some View {
        Toggle(isOn: Binding(
            get: { privateCall },
            set: { enabled in
                reset(keepDraft: true)
                privateCall = enabled
            }
        )) {
            Text(L10n.t("手動送信後に返信を読む", "Speak replies after manual Send"))
        }
        .accessibilityIdentifier("v13-duet-private-call")
        Text(privateCall
            ? L10n.t("送ると、選ばれた返信が端末から流れます。周りに聞こえないか確認してください。",
                     "After Send, the selected reply plays aloud. Check who can hear you.")
            : L10n.t("手動モード。返信を確認し、再生するか自分で選べます。",
                     "Manual mode. Review each reply and choose whether to play it."))
            .font(.footnote).foregroundStyle(Theme.grey)
        TextField(L10n.t("話したいことや、お笑いのお題", "Your thought or comedy setup"),
                  text: $draft, axis: .vertical)
            .lineLimit(2...6).focused($typing)
            .disabled(gate.pending || audio.busy || audio.listening)
            .padding(16).background(Theme.card, in: RoundedRectangle(cornerRadius: 18))
            .accessibilityIdentifier("v13-duet-input")
            .onChange(of: draft) { _ in
                notice = nil
            }
        if gate.failed {
            Text(L10n.t("返信を受け取れませんでした。同じ内容ならもう一度送れます。",
                        "No reply received. Retry the same message without using another turn."))
                .font(.footnote).foregroundStyle(Theme.ink)
        }
        Text(L10n.t("音声は端末内で文字にします（最長30秒）。確認して送ると、この一言・言語・返し方をAIに送ります。YouTubeには送信しません。",
                    "Dictation stays on device for up to 30 seconds. Review before sending this line, language and style to the AI. Nothing goes to YouTube."))
            .font(.footnote).foregroundStyle(Theme.grey)
    }

    private var livePanel: some View {
        VStack(spacing: 16) {
            Text(title(style)).font(.caption.bold()).foregroundStyle(Theme.grey)
            Button(role: .destructive) { reset() } label: {
                Label(L10n.t("ライブ会話を止める", "Stop live conversation"), systemImage: "stop.fill")
                    .frame(maxWidth: .infinity, minHeight: 44)
            }
            .buttonStyle(.borderedProminent)
            .accessibilityIdentifier("v13-duet-live-stop")
            switch gate.live {
            case .listening:
                Text(audio.listening ? L10n.t("聞いています。どうぞ", "Listening. Your turn.")
                                     : L10n.t("マイクを準備中", "Getting the mic ready"))
                Text(draft)
            case .waiting:
                ProgressView(L10n.t("返し方を考え中", "Considering a reply"))
            case .speaking:
                if case .line(_, let line) = gate.reply { Text(line).font(.title3) }
            case .off:
                EmptyView()
            }
        }
        .foregroundStyle(Theme.ink)
    }

    @ViewBuilder private var controls: some View {
        if gate.pending {
            HStack {
                ProgressView()
                Text(L10n.t("返し方を考え中", "Considering a reply"))
                Spacer()
                Button(L10n.t("中止", "Cancel")) { reset() }
            }
        } else {
            HStack(spacing: 12) {
                Button {
                    typing = false
                    if audio.busy || audio.listening {
                        audio.stopListening()
                    } else {
                        let prefix = draft
                        audio.listen(lang: L10n.lang) { transcript in
                            draft = prefix.isEmpty ? transcript : prefix + " " + transcript
                        }
                    }
                } label: {
                    Label(audio.busy || audio.listening ? L10n.t("止める", "Stop") : L10n.t("話す", "Speak"),
                          systemImage: audio.busy || audio.listening ? "stop.fill" : "mic.fill")
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .accessibilityIdentifier("v13-duet-mic")
                .buttonStyle(.bordered)
                Button { send() } label: {
                    Label(gate.failed ? L10n.t("再送", "Retry") : L10n.t("送る", "Send"), systemImage: "arrow.up")
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .buttonStyle(.borderedProminent)
                .disabled(audio.busy || audio.listening || text.isEmpty)
                .accessibilityIdentifier("v13-duet-send")
            }
        }
    }

    @ViewBuilder private var response: some View {
        if let reply = gate.reply {
            VStack(spacing: 12) {
                switch reply {
                case .silence:
                    Text(L10n.t("ここは静かに見守るね。", "I'll give you some space."))
                case .line(let selected, let line):
                    Text(title(selected)).font(.caption.bold()).foregroundStyle(Theme.grey)
                    Text(line).font(.title3).foregroundStyle(Theme.ink).accessibilityIdentifier("v13-duet-line")
                    Button {
                        if audio.speaking {
                            privateCall = false
                            audio.stopAll()
                        } else if gate.reply == reply, scenePhase == .active, ConsentStore.agreed {
                            audio.speak(line, lang: L10n.lang)
                        }
                    } label: {
                        Label(audio.speaking ? L10n.t("読み上げを止める", "Stop speaking") : L10n.t("声に出す", "Play voice"),
                              systemImage: audio.speaking ? "stop.fill" : "speaker.wave.2.fill")
                            .frame(minHeight: 44)
                    }
                    .disabled(audio.busy || audio.listening)
                    .accessibilityIdentifier("v13-duet-play")
                }
                Button(L10n.t("次の一言へ", "Next turn")) { reset(endCall: false) }
            }
            .padding(18).frame(maxWidth: .infinity)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 20))
        }
    }

    private func reset(keepDraft: Bool = false, endCall: Bool = true) {
        typing = false
        if endCall { privateCall = false }
        task?.cancel()
        task = nil
        gate.cancel()
        audio.stopAll()
        if !keepDraft { draft = "" }
        notice = nil
    }

    private var quota: (key: String, count: Int, atLimit: Bool) {
        let day = DateFormatter()
        day.locale = Locale(identifier: "en_US_POSIX")
        day.dateFormat = "yyyy-MM-dd"
        let key = "v13.chat.quota." + day.string(from: Date())
        let count = UserDefaults.standard.integer(forKey: key)
        let atLimit = !ChatView.isEntitled() && count >= ChatView.dailyFreeLimit
        return (key, count, atLimit)
    }

    private var canContinue: Bool {
        ConsentStore.agreed && scenePhase == .active && UIApplication.shared.applicationState == .active
    }

    private func halt(_ message: String) {
        reset()
        notice = message
    }

    private func startLive() {
        guard canContinue, !gate.pending else {
            notice = L10n.t("AIへの送信には同意が必要です。", "Consent is required before sharing with AI.")
            return
        }
        guard !quota.atLimit else {
            notice = L10n.t("今日の無料枠を使い切りました。", "You've reached today's free limit.")
            return
        }
        reset()
        if gate.startLive(consent: ConsentStore.agreed, quotaReached: quota.atLimit) { listenLive() }
    }

    private func listenLive() {
        guard gate.live == .listening, canContinue else { reset(); return }
        guard !quota.atLimit else {
            halt(L10n.t("今日の無料枠を使い切りました。", "You've reached today's free limit."))
            return
        }
        draft = ""
        audio.listen(lang: L10n.lang, onEnd: { line in
            guard gate.live == .listening else { return }
            guard canContinue, let line, !line.isEmpty else {
                halt(audio.errorMessage ?? L10n.t("声を認識できず、ライブ会話を止めました。",
                                                "No clear speech detected. Live conversation stopped."))
                return
            }
            send(liveText: line)
        }) { transcript in
            if gate.live == .listening { draft = transcript }
        }
    }

    private func send(liveText: String? = nil) {
        let live = liveText != nil
        guard !gate.pending, gate.reply == nil, live == (gate.live == .listening) else { return }
        typing = false
        audio.stopAll()
        guard canContinue else {
            halt(L10n.t("AIへの送信には同意が必要です。", "Consent is required before sharing with AI."))
            return
        }
        let input = DuetInput(text: liveText ?? text, style: style, lang: L10n.lang)
        guard input.text.unicodeScalars.count <= 1000 else {
            if live { reset() }
            notice = L10n.t("1,000文字以内にしてください。", "Keep your message under 1,000 characters.")
            return
        }
        let (key, count, atLimit) = quota
        guard let request = gate.begin(input, consent: ConsentStore.agreed, quotaReached: atLimit,
                                       privateCall: privateCall) else {
            if live { reset() }
            if atLimit { notice = L10n.t("今日の無料枠を使い切りました。", "You've reached today's free limit.") }
            return
        }
        if live { draft = "" }
        let interruption = audio.interruption
        if request.charge { UserDefaults.standard.set(count + 1, forKey: key) }
        task = Task { @MainActor in
            let result = await DuetTransport.reply(request.input)
            guard !Task.isCancelled else { return }
            guard canContinue, interruption == audio.interruption else {
                reset()
                return
            }
            let autoplay = gate.finish(request.id, reply: result, canPlay: live || privateCall)
            if live {
                guard let result else {
                    halt(L10n.t("返信を受け取れず、ライブ会話を止めました。",
                                "No reply received. Live conversation stopped."))
                    return
                }
                if result == .silence { listenLive(); return }
                guard let autoplay else { reset(); return }
                audio.speak(autoplay, lang: input.lang) { played in
                    guard gate.live == .speaking else { return }
                    guard played, canContinue else {
                        halt(L10n.t("読み上げが中断されました。", "Playback interrupted."))
                        return
                    }
                    // Leave a short gap for the speaker's acoustic tail before opening the mic.
                    task = Task { @MainActor in
                        do { try await Task.sleep(nanoseconds: 350_000_000) } catch { return }
                        guard interruption == audio.interruption, gate.live == .speaking else { return }
                        gate.playbackEnded()
                        listenLive()
                    }
                }
            } else {
                if gate.reply != nil { typing = false; draft = "" }
                if let autoplay { audio.speak(autoplay, lang: input.lang) }
            }
        }
    }
}

private enum DuetTransport {
    static func reply(_ input: DuetInput) async -> DuetAnswer? {
        guard let base = ManagerConfig.baseURL, let body = try? input.body() else { return nil }
        let client = ChatClient(baseURL: base)
        return await ChatDeadline.run(seconds: 20) {
            for attempt in 0...1 {
                guard !Task.isCancelled, let token = await client.token(refresh: attempt == 1),
                      !Task.isCancelled, await MainActor.run(body: { ConsentStore.agreed && UIApplication.shared.applicationState == .active }) else { return nil }
                var request = URLRequest(url: base.appendingPathComponent("manager/chat"))
                request.httpMethod = "POST"
                request.timeoutInterval = 18
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
                request.httpBody = body
                guard let (data, response) = try? await client.chatSession.data(for: request),
                      let http = response as? HTTPURLResponse else { return nil }
                if http.statusCode == 401 && attempt == 0 { continue }
                guard http.statusCode == 200 else { return nil }
                return await MainActor.run { DuetPolicy.decode(data) }
            }
            return nil
        }
    }
}
