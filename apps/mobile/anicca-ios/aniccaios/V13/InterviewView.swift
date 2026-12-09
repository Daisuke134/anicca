import SwiftUI

/// 面談(インタビュー)専用画面。チャットの入口バナーからシートで起動する (理想UI: 面談は専用画面)。
/// 1画面1問 (Duolingo 式)。回答はオンボ回答にマージして /manager/twin に送り、
/// ツインのプロフィールを更新する (create は冪等な置換。anicca-ops #1616 実装計画 v1)。
struct InterviewView: View {
    @Environment(OnboardingState.self) private var state
    @Environment(\.dismiss) private var dismiss

    /// 指定時はそのエリアのセッション (面談タブのエリア行から)。nil なら従来のローテーション。
    var area: InterviewQuestion.Area? = nil

    @State private var questions: [InterviewQuestion] = []
    @State private var index = 0
    @State private var selected: Int? = nil
    @State private var freeText = ""
    @State private var sending = false
    @State private var done = false

    private var question: InterviewQuestion? {
        questions.indices.contains(index) ? questions[index] : nil
    }

    var body: some View {
        VStack(spacing: 0) {
            header
            mascot
            Spacer()
            if done {
                Text("ありがとう!教えてくれたこと、ちゃんと覚えたよ")
                    .font(.title2.bold())
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 24)
            } else if let q = question {
                Text(q.text)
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
            questions = area.map { InterviewBank.areaSession($0, answers: state.answers) }
                ?? InterviewBank.nextSession(answers: state.answers)
        }
    }

    // 勝者の型 (#1615): マスコットが全ステップのトーンを運ぶ。緩やかな上下動つき。
    @State private var mascotBobbing = false
    private var mascot: some View {
        Image(done ? "v13-laughing" : "v13-happy")
            .resizable().scaledToFit()
            .frame(height: 88)
            .offset(y: mascotBobbing ? -5 : 0)
            .animation(.easeInOut(duration: 1.6).repeatForever(autoreverses: true), value: mascotBobbing)
            .onAppear { mascotBobbing = true }
            .padding(.top, 8)
            .accessibilityIdentifier("v13-iv-mascot")
    }

    private var header: some View {
        HStack {
            ProgressView(value: Double(min(index, questions.count)), total: Double(max(questions.count, 1)))
                .tint(Theme.green)
            Text("面談")
                .font(.subheadline.bold())
                .foregroundStyle(Theme.grey)
                .padding(.leading, 8)
        }
        .padding(.horizontal, 16)
        .padding(.top, 8)
        .accessibilityIdentifier("v13-iv-progress")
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
                        Text(opt.label)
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
            TextField("ここに書いてね", text: $freeText, axis: .vertical)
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
                Button("とじる") { dismiss() }
                    .buttonStyle(ChunkyButtonStyle())
                    .frame(maxWidth: .infinity, minHeight: 52)
                    .padding(.horizontal, 24)
                    .accessibilityIdentifier("v13-iv-close")
            } else if let q = question {
                Button(index == questions.count - 1 ? "おわり" : "つぎへ") { advance(q) }
                    .buttonStyle(ChunkyButtonStyle())
                    .frame(maxWidth: .infinity, minHeight: 52)
                    .padding(.horizontal, 24)
                    .disabled(!canAdvance(q) || sending)
                    .accessibilityIdentifier("v13-iv-next")
                if q.skippable {
                    Button("あとで") { skip(q) }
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
            // 既存回答とマージして /manager/twin に送る (create は冪等な置換)。
            // オンボ同期 (ChatView.syncTwinIfNeeded) と同じ規約: b5_* と意味値、sleep バンド、goal_text。
            var a: [String: String] = [:]
            for (k, v) in state.answers where k.hasPrefix("b5_") || k == "risk" || k == "loss" {
                if let x = v.first { a[k] = x }
            }
            for (k, v) in OnboardingSemantics.semanticAnswers(answers: state.answers) { a[k] = v }
            if let band = OnboardingSemantics.sleepBand(state.answers["sleep"]?.first) {
                a["sleep"] = band
                a["sleep_band"] = band
            }
            if let g = state.answers["goal_text"]?.first, !g.isEmpty { a["goal_text"] = g }
            if let base = ManagerConfig.baseURL {
                _ = await ChatClient(baseURL: base).createTwin(answers: a)
            }
            sending = false
            done = true
        }
    }
}
