import SwiftUI

/// 面談(インタビュー)専用画面。チャットの入口バナーからシートで起動する (理想UI: 面談は専用画面)。
/// 1画面1問 (Duolingo 式)。回答はオンボ回答にマージして /manager/twin に送り、
/// ツインのプロフィールを更新する (create は冪等な置換。anicca-ops #1616 実装計画 v1)。
struct InterviewView: View {
    @EnvironmentObject private var state: OnboardingState
    @Environment(\.dismiss) private var dismiss

    @State private var questions: [InterviewQuestion] = []
    @State private var index = 0
    @State private var selected: Int? = nil
    @State private var freeText = ""
    @State private var sending = false
    @State private var done = false
    // 保存検証 (本人指示 12/9 23:27): 保存の成否と読み戻しの結果を画面に正直に出す
    @State private var saveOK = false
    @State private var verifiedStats: String? = nil
    private static let pendingSyncKey = "v13.iv.pendingSync"

    private var question: InterviewQuestion? {
        questions.indices.contains(index) ? questions[index] : nil
    }

    var body: some View {
        VStack(spacing: 0) {
            header
            mascot
            answeredGauge
            Spacer()
            if done {
                Text(L10n.t("ありがとう!教えてくれたこと、ちゃんと覚えたよ", "Thanks! I've remembered what you told me", ko: "고마워요! 알려 준 것, 잘 기억했어요."))
                    .font(.title2.bold())
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 24)
                // ツインの学習の見える化 (本人指示 12/9 23:27): 今回覚えた項目数と、サーバー保存の読み戻し結果
                if saveOK {
                    Text(verifiedStats ?? L10n.t("ツインを更新したよ", "Your twin is updated", ko: "트윈을 업데이트했어요."))
                        .font(.subheadline)
                        .foregroundStyle(Theme.green)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 32)
                        .padding(.top, 10)
                        .accessibilityIdentifier("v13-iv-save-ok")
                } else {
                    Text(L10n.t("この端末には保存したよ。サーバーへの同期に失敗したから、あとで自動で送り直すよ", "Saved on this device. Server sync failed - I'll retry automatically later", ko: "이 기기에 저장했어요. 서버 동기화에 실패해서 나중에 자동으로 다시 보낼게요."))
                        .font(.subheadline)
                        .foregroundStyle(Theme.accent)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 32)
                        .padding(.top, 10)
                        .accessibilityIdentifier("v13-iv-save-fail")
                }
            } else if let q = question {
                Text(q.displayText)
                    .font(.title2.bold())
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 24)
                content(q)
                    .padding(.top, 24)
            }
            Spacer()
            footer
        }
        .background(Theme.bg.ignoresSafeArea())
        .onAppear {
            questions = InterviewBank.nextSession(answers: state.answers)
            V13Analytics.interviewOpened()
            // 前回の保存失敗分があれば先に再送する (保存のエラー処理、本人指示 12/9 23:27)
            if UserDefaults.standard.bool(forKey: Self.pendingSyncKey) {
                Task {
                    let (ok, _) = await syncTwin()
                    if ok { UserDefaults.standard.set(false, forKey: Self.pendingSyncKey) }
                }
            }
        }
        .onDisappear { V13Analytics.interviewClosed() }
    }

    // 勝者の型 (#1615): マスコットが全ステップのトーンを運ぶ。
    // 待機は呼吸とまばたき、面談を終えた瞬間に一度だけ跳ねる (MascotView)。
    private var mascot: some View {
        MascotView(expression: done ? "laughing" : "happy", height: 88,
                   celebrateToken: done ? AnyHashable("done") : nil, celebrateExpression: "laughing")
            .padding(.top, 8)
            .accessibilityIdentifier("v13-iv-mascot")
    }

    /// 全問のうち何問に答えたか。ツインの正確さは測っていないので、似ている度合いは出さない。
    private var answeredGauge: some View {
        let answered = InterviewBank.answeredCount(state.answers)
        let total = InterviewBank.questions.count
        let pct = answered * 100 / total
        let milestone = TwinLevelMilestone.current(for: pct)
        return VStack(spacing: 6) {
            HStack(spacing: 6) {
                Image(systemName: milestone.badgeSymbol)
                    .font(.caption.bold())
                    .foregroundStyle(Theme.green)
                Text(milestone.title)
                    .font(.caption.bold())
                    .foregroundStyle(Theme.ink)
                    .animation(.spring(response: 0.4, dampingFraction: 0.75), value: milestone.level)
                Spacer()
                Text("\(L10n.t6(ko: "답한 질문", ja: "答えた質問", en: "Questions answered", es: "Preguntas respondidas", fr: "Questions répondues", de: "Beantwortete Fragen", ptBR: "Perguntas respondidas")) \(answered)/\(total)")
                    .font(.caption.bold().monospacedDigit())
                    .foregroundStyle(Theme.green)
                    .contentTransition(.numericText())
            }
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule()
                        .fill(Theme.edge)
                        .frame(height: 8)
                    Capsule()
                        .fill(Theme.greenBright)
                        .frame(width: geo.size.width * CGFloat(pct) / 100.0, height: 8)
                        .animation(.spring(response: 0.45, dampingFraction: 0.75), value: pct)
                }
            }
            .frame(height: 8)
        }
        .padding(.horizontal, 28)
        .padding(.top, 10)
        .accessibilityIdentifier("v13-iv-answered-gauge")
    }

    private var header: some View {
        HStack {
            if !done {
                Button {
                    dismiss()
                } label: {
                    Image(systemName: "xmark")
                        .font(.body.weight(.semibold))
                        .foregroundStyle(Theme.ink)
                        .frame(minWidth: 44, minHeight: 44)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(Text(L10n.t6(ko: "면담 닫기",
                    ja: "面談を閉じる", en: "Close interview", es: "Cerrar entrevista",
                    fr: "Fermer l’entretien", de: "Gespräch schließen", ptBR: "Fechar entrevista"
                )))
                .accessibilityIdentifier("v13-iv-exit")
            }
            ProgressView(value: Double(min(index, questions.count)), total: Double(max(questions.count, 1)))
                .tint(Theme.green)
                .accessibilityIdentifier("v13-iv-progress")
            Text(L10n.t("面談", "Interview", ko: "면담"))
                .font(.subheadline.bold())
                .foregroundStyle(Theme.grey)
                .padding(.leading, 8)
        }
        .padding(.horizontal, 16)
        .padding(.top, 8)
    }

    @ViewBuilder
    private func content(_ q: InterviewQuestion) -> some View {
        switch q.kind {
        case .choice, .scale:
            VStack(spacing: 12) {
                ForEach(Array(q.options.enumerated()), id: \.offset) { i, opt in
                    Button {
                        selected = i
                    } label: {
                        Text(opt.displayLabel)
                            .font(.body.bold())
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 14)
                            .background(selected == i ? Theme.blueSoft : Theme.card)
                            .clipShape(RoundedRectangle(cornerRadius: 14))
                            .overlay(RoundedRectangle(cornerRadius: 14).stroke(selected == i ? Theme.blue : Theme.edge, lineWidth: 2))
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-iv-\(q.id)-opt\(i)")
                }
            }
            .padding(.horizontal, 24)
        case .free:
            TextField(L10n.t("ここに書いてね", "Write it here", ko: "여기에 써 줘"), text: $freeText, axis: .vertical)
                .lineLimit(3...6)
                .padding(14)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 14))
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
                .padding(.horizontal, 24)
                .accessibilityIdentifier("v13-iv-\(q.id)-input")
        }
    }

    private var footer: some View {
        VStack(spacing: 10) {
            if done {
                if !saveOK {
                    Button(L10n.t(sending ? "同期中..." : "もういちど同期する", sending ? "Syncing..." : "Retry sync", ko: sending ? "동기화 중..." : "다시 동기화하기")) { retrySync() }
                        .buttonStyle(ChunkyButtonStyle())
                        .frame(maxWidth: .infinity, minHeight: 52)
                        .padding(.horizontal, 24)
                        .disabled(sending)
                        .accessibilityIdentifier("v13-iv-retry")
                }
                Button(L10n.t("とじる", "Close", ko: "닫기")) { dismiss() }
                    .buttonStyle(ChunkyButtonStyle())
                    .frame(maxWidth: .infinity, minHeight: 52)
                    .padding(.horizontal, 24)
                    .accessibilityIdentifier("v13-iv-close")
            } else if let q = question {
                Button(L10n.t(index == questions.count - 1 ? "おわり" : "つぎへ", index == questions.count - 1 ? "Done" : "Next", ko: index == questions.count - 1 ? "끝" : "다음")) { advance(q) }
                    .buttonStyle(ChunkyButtonStyle())
                    .frame(maxWidth: .infinity, minHeight: 52)
                    .padding(.horizontal, 24)
                    .disabled(!canAdvance(q) || sending)
                    .accessibilityIdentifier("v13-iv-next")
                if q.skippable {
                    Button(L10n.t("あとで", "Later", ko: "나중에")) { skip(q) }
                        .font(.subheadline)
                        .foregroundStyle(Theme.grey)
                        .accessibilityIdentifier("v13-iv-skip")
                }
            }
        }
        .padding(.bottom, 20)
    }

    private func canAdvance(_ q: InterviewQuestion) -> Bool {
        switch q.kind {
        case .choice, .scale: return selected != nil
        case .free: return !freeText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }
    }

    private func record(_ q: InterviewQuestion) {
        switch q.kind {
        case .choice:
            if let i = selected { state.answers[q.twinKey] = [q.options[i].id] }
        case .scale:
            if let i = selected { state.answers[q.twinKey] = [String(i + 1)] }
        case .free:
            let t = freeText.trimmingCharacters(in: .whitespacesAndNewlines)
            if !t.isEmpty {
                state.answers[q.twinKey] = [t]
                if q.twinKey == "goal_text" { state.texts["goal"] = t }
            }
        }
        selected = nil
        freeText = ""
    }

    private func advance(_ q: InterviewQuestion) {
        record(q)
        if index == questions.count - 1 {
            finish()
        } else {
            index += 1
        }
    }

    private func skip(_ q: InterviewQuestion) {
        selected = nil
        freeText = ""
        if index == questions.count - 1 { finish() } else { index += 1 }
    }

    private func finish() {
        guard let area = questions.first?.area else { dismiss(); return }
        InterviewBank.markAsked(area)
        sending = true
        Task {
            let (ok, statsText) = await syncTwin()
            UserDefaults.standard.set(!ok, forKey: Self.pendingSyncKey)
            saveOK = ok
            verifiedStats = statsText
            sending = false
            done = true
        }
    }

    private func retrySync() {
        guard !sending else { return }
        sending = true
        Task {
            let (ok, statsText) = await syncTwin()
            UserDefaults.standard.set(!ok, forKey: Self.pendingSyncKey)
            saveOK = ok
            verifiedStats = statsText
            sending = false
        }
    }

    /// サーバー /manager/twin に送る回答ペイロードを組み立てる(名前や個人情報は含めない)。
    static func syncPayload(from answers: [String: [String]]) -> [String: String] {
        var a: [String: String] = [:]
        for (k, v) in answers where k.hasPrefix("b5_") || k == "risk" || k == "loss" {
            if let x = v.first { a[k] = x }
        }
        for (k, v) in OnboardingSemantics.semanticAnswers(answers: answers) { a[k] = v }
        if let band = OnboardingSemantics.sleepBand(answers["sleep"]?.first) {
            a["sleep"] = band
            a["sleep_band"] = band
        }
        if let g = answers["goal_text"]?.first, !g.isEmpty { a["goal_text"] = g }
        return a
    }

    /// 面談の回答 (自由記述) から習慣推論へ渡すテキストを作る。名前は含めない。
    static func habitSignalText(from answers: [String: [String]], texts: [String: String]) -> String {
        var parts: [String] = []
        for key in answers.keys.sorted() {
            for v in answers[key] ?? [] {
                let t = v.trimmingCharacters(in: .whitespacesAndNewlines)
                if !t.isEmpty { parts.append(t) }
            }
        }
        for key in texts.keys.sorted() where key != "name" {
            let t = (texts[key] ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
            if !t.isEmpty { parts.append(t) }
        }
        return String(parts.joined(separator: "\n").prefix(2000))
    }

    /// 回答をサーバーのツインに保存し、読み戻して件数を検証する (本人指示 12/9 23:27)。
    /// 戻り値: (保存成功か, 画面に出す検証メッセージ)。失敗は呼び出し側が pendingSyncKey に記録して次回再送。
    private func syncTwin() async -> (Bool, String?) {
        let a = Self.syncPayload(from: state.answers)
        guard let base = ManagerConfig.baseURL else { return (false, nil) }
        let client = ChatClient(baseURL: base)
        let ok = await client.createTwin(answers: a)
        guard ok else { return (false, nil) }
        let signal = Self.habitSignalText(from: state.answers, texts: state.texts)
        if !signal.isEmpty,
           let habits = await client.inferHabits(source: "interview", text: signal, locale: L10n.lang) {
            await MainActor.run { state.habits = habits }
        }
        // 保存検証: 実際に読み戻して件数を確認する
        // GET /twin は stats をトップレベルに展開する (backend http_api.py twin_get: {profile, **stats})
        if let rb = await client.fetchTwin() {
            let stats = (rb["stats"] as? [String: Any]) ?? rb
            if let n = stats["memories"] ?? stats["count"] ?? stats["n"] {
                return (true, L10n.t("ツインを更新したよ (保存確認: \(n)件)", "Twin updated (saved, verified: \(n) memories)", ko: "트윈을 업데이트했어요 (저장 확인: \(n)개)"))
            }
        }
        return (true, L10n.t("ツインを更新したよ (読み戻しは未確認)", "Twin updated (read-back unverified)", ko: "트윈을 업데이트했어요 (다시 읽기 미확인)"))
    }
}
