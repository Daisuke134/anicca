import SwiftUI

/// One host-controlled turn. No history, automatic playback, or streaming to an audience.
struct VoiceDuet: View {
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var audio = DuetAudio()
    @State private var style = DuetStyle.auto
    @State private var draft = ""
    @State private var gate = DuetPolicy()
    @State private var task: Task<Void, Never>?
    @State private var notice: String?
    @FocusState private var typing: Bool

    private func title(_ mode: DuetStyle) -> String {
        switch mode {
        case .auto: return L10n.t("おまかせ", "Anicca picks")
        case .comic: return L10n.t("笑いで返す", "Play along")
        case .encourage: return L10n.t("背中を押す", "Encourage")
        case .listen: return L10n.t("話を聴く", "Listen")
        }
    }

    private var text: String { draft.trimmingCharacters(in: .whitespacesAndNewlines) }

    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                MascotView(expression: gate.pending ? "thinking" : "happy", height: 100)
                Text(L10n.t("今日はどんなふうに話そうか？", "How can I be here for you?"))
                    .font(.headline).foregroundStyle(Theme.ink)
                Picker(L10n.t("返し方", "Response style"), selection: $style) {
                    ForEach(DuetStyle.allCases, id: \.rawValue) { item in
                        Text(title(item)).tag(item)
                    }
                }
                .pickerStyle(.menu)
                .accessibilityIdentifier("v13-duet-style")
                .onChange(of: style) { _ in reset() }
                TextField(L10n.t("話したいことや、お笑いのお題", "Your thought or comedy setup"),
                          text: $draft, axis: .vertical)
                    .lineLimit(2...6).focused($typing)
                    .disabled(gate.pending || audio.busy || audio.listening)
                    .padding(16).background(Theme.card, in: RoundedRectangle(cornerRadius: 18))
                    .accessibilityIdentifier("v13-duet-input")
                    .onChange(of: draft) { _ in
                        if gate.reply != nil { audio.stopAll(); gate.cancel() }
                        notice = nil
                    }
                controls
                if let message = audio.errorMessage ?? notice {
                    Text(message).font(.footnote).foregroundStyle(Theme.ink)
                }
                if gate.failed {
                    Text(L10n.t("返信を受け取れませんでした。同じ内容ならもう一度送れます。",
                                "No reply received. Retry the same message without using another turn."))
                        .font(.footnote).foregroundStyle(Theme.ink)
                }
                response
                Text(L10n.t("音声は端末内で文字にします（最長30秒）。送信すると、この一言・言語・返し方をAIに送ります。返信は確認してから再生できます。配信には自動で流れません。",
                            "On-device dictation, up to 30 seconds. Send shares this line, language and style with the AI. Review before playback. No automatic broadcast."))
                    .font(.footnote).foregroundStyle(Theme.grey)
            }
            .padding(20)
        }
        .scrollDismissesKeyboard(.interactively)
        .background(Theme.bg.ignoresSafeArea())
        .navigationTitle(L10n.t("声で掛け合う", "Talk with Anicca"))
        .navigationBarTitleDisplayMode(.inline)
        .onDisappear { reset() }
        .onChange(of: scenePhase) { phase in
            if phase == .background { reset() }
            else if phase == .inactive && !audio.busy { audio.stopAll() }
        }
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
                        if audio.speaking { audio.stopAll() }
                        else { audio.speak(line, lang: L10n.lang) }
                    } label: {
                        Label(audio.speaking ? L10n.t("止める", "Stop") : L10n.t("声に出す", "Play voice"),
                              systemImage: audio.speaking ? "stop.fill" : "speaker.wave.2.fill")
                            .frame(minHeight: 44)
                    }
                    .disabled(audio.busy || audio.listening)
                    .accessibilityIdentifier("v13-duet-play")
                }
                Button(L10n.t("次の一言へ", "Next turn")) { reset() }
            }
            .padding(18).frame(maxWidth: .infinity)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 20))
        }
    }

    private func reset() {
        task?.cancel()
        task = nil
        gate.cancel()
        audio.stopAll()
        draft = ""
        notice = nil
    }

    private func send() {
        typing = false
        audio.stopAll()
        guard ConsentStore.agreed else {
            notice = L10n.t("AIへの送信には同意が必要です。", "Consent is required before sharing with AI.")
            return
        }
        guard text.unicodeScalars.count <= 1000 else {
            notice = L10n.t("1,000文字以内にしてください。", "Keep your message under 1,000 characters.")
            return
        }
        let input = DuetInput(text: text, style: style, lang: L10n.lang)
        let day = DateFormatter()
        day.locale = Locale(identifier: "en_US_POSIX")
        day.dateFormat = "yyyy-MM-dd"
        let key = "v13.chat.quota." + day.string(from: Date())
        let count = UserDefaults.standard.integer(forKey: key)
        let atLimit = !ChatView.isEntitled() && count >= ChatView.dailyFreeLimit
        guard let request = gate.begin(input, consent: ConsentStore.agreed, quotaReached: atLimit) else {
            if atLimit { notice = L10n.t("今日の無料枠を使い切りました。", "You've reached today's free limit.") }
            return
        }
        if request.charge { UserDefaults.standard.set(count + 1, forKey: key) }
        task = Task { @MainActor in
            let result = await DuetTransport.reply(input)
            guard !Task.isCancelled else { return }
            guard ConsentStore.agreed else { gate.cancel(); return }
            gate.finish(request.id, reply: result)
        }
    }
}

private enum DuetTransport {
    static func reply(_ input: DuetInput) async -> DuetAnswer? {
        guard let base = ManagerConfig.baseURL else { return nil }
        let client = ChatClient(baseURL: base)
        return await ChatDeadline.run(seconds: 20) {
            for attempt in 0...1 {
                guard !Task.isCancelled, let token = await client.token(refresh: attempt == 1),
                      !Task.isCancelled, await MainActor.run(body: { ConsentStore.agreed }) else { return nil }
                var request = URLRequest(url: base.appendingPathComponent("manager/chat"))
                request.httpMethod = "POST"
                request.timeoutInterval = 18
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
                request.httpBody = try? JSONSerialization.data(withJSONObject: [
                    "message": input.text, "context": input.context
                ] as [String: Any])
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
