import SwiftUI

struct OnboardingView: View {
    @Environment(OnboardingState.self) private var state

    private var step: V13OnboardingStep {
        // Clamp: after the last step state.step briefly equals steps.count before RootView swaps to ChatView.
        let all = OnboardingConfig.steps
        return all[min(state.step, all.count - 1)]
    }
    /// Maestro 用の安定した id。見た目は変えない。形式: v13-s<2桁の画面番号>-<役割>
    private func axId(_ role: String) -> String { String(format: "v13-s%02d-%@", state.step, role) }

    var body: some View {
        if case .paywall = step.kind {
            // 既存アプリの RevenueCat ペイウォール(購入・復元・価格はオファリング由来)
            PaywallFlowContainer(onPurchaseSuccess: { _ in state.advance() },
                                 onDismiss: { state.advance() },
                                 flowID: "v13-onboarding")
                .accessibilityIdentifier("v13-paywall-real")
        } else {
            onboardingBody
        }
    }

    private var onboardingBody: some View {
        VStack(spacing: 0) {
            header
            Spacer()
            mascot
            Text(step.title)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            if !step.subtitle.isEmpty {
                Text(step.subtitle)
                    .font(.subheadline)
                    .foregroundStyle(Theme.grey)
                    .padding(.top, 6)
            }
            content
                .padding(.top, 24)
            Spacer()
            footer
        }
    }

    private var header: some View {
        HStack {
            ProgressView(value: Double(state.step), total: Double(OnboardingConfig.steps.count))
                .tint(Theme.green)
            Text("★ \(state.points)")
                .font(.subheadline.bold())
                .foregroundStyle(.orange)
                .padding(.leading, 8)
        }
        .padding(.horizontal, 16)
        .padding(.top, 8)
    }

    private var mascot: some View {
        ZStack {
            Circle().fill(Theme.green.opacity(0.15)).frame(width: 140, height: 140)
            Image("v13-" + step.mascot)
                .resizable().scaledToFit().frame(height: 112)
        }
        .padding(.bottom, 16)
    }

    @ViewBuilder
    private var content: some View {
        switch step.kind {
        case .welcome:
            Text(L10n.t("★★★★★\n「朝が楽になった」— 利用者の声", "★★★★★\n\"Mornings got easier\" - a user"))
                .font(.footnote)
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.grey)
        case .account:
            VStack(spacing: 10) {
                accountButton(L10n.t("Appleで続ける", "Continue with Apple"), primary: true).accessibilityIdentifier(axId("account-apple"))
                accountButton(L10n.t("Googleで続ける", "Continue with Google"), primary: false).accessibilityIdentifier(axId("account-google"))
                accountButton(L10n.t("メールで続ける", "Continue with email"), primary: false).accessibilityIdentifier(axId("account-email"))
            }
            .padding(.horizontal, 24)
        case .input(let key, let placeholder, _):
            TextField(placeholder, text: Binding(
                get: { state.texts[key] ?? "" },
                set: { state.texts[key] = $0 }))
                .font(.body)
                .padding(14)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .shadow(color: .black.opacity(0.06), radius: 4, y: 2)
                .accessibilityIdentifier(axId("input"))
                .padding(.horizontal, 24)
        case .choice(let key, let multi, _, let options):
            ChoiceChips(options: options,
                        selected: Binding(
                            get: { state.answers[key] ?? [] },
                            set: { state.answers[key] = $0 }),
                        multi: multi)
        case .scale(let keys, let items):
            VStack(spacing: 14) {
                ForEach(Array(zip(keys, items)), id: \.0) { key, text in
                    VStack(spacing: 6) {
                        Text(text).font(.subheadline).multilineTextAlignment(.center)
                        HStack(spacing: 10) {
                            ForEach(1...5, id: \.self) { n in
                                let on = state.answers[key]?.first == String(n)
                                Button { state.answers[key] = [String(n)] } label: {
                                    Text("\(n)").font(.callout.bold())
                                        .frame(width: 44, height: 44)
                                        .background(on ? Theme.green : Theme.card)
                                        .foregroundStyle(on ? Color.white : Color.primary)
                                        .clipShape(Circle())
                                        .shadow(color: .black.opacity(0.06), radius: 3, y: 1)
                                }
                                .accessibilityIdentifier("v13-scale-\(key)-\(n)")
                            }
                        }
                    }
                }
                Text(L10n.t("質問の出典: Twin-2K-500\n(Toubia et al., CC BY 4.0)", "Questions from Twin-2K-500\n(Toubia et al., CC BY 4.0)"))
                    .font(.caption2).foregroundStyle(Theme.grey).multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true).lineLimit(2)
                    .padding(.horizontal, 40).padding(.top, 6)
            }
            .padding(.horizontal, 16)
        case .building:
            TwinBuildingView()
        case .notification:
            HStack(spacing: 10) {
                Image("v13-happy").resizable().scaledToFit().frame(width: 36, height: 36)
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t("アニッチャ · いま", "Anicca · now")).font(.caption.bold())
                    Text(L10n.t("今夜は、ちょっと話さない?", "How about a short chat tonight?")).font(.caption)
                }
                Spacer()
            }
            .padding(12)
            .background(Theme.card)
            .clipShape(RoundedRectangle(cornerRadius: 14))
            .shadow(color: .black.opacity(0.08), radius: 6, y: 3)
            .padding(.horizontal, 24)
        case .paywall(let index):
            PaywallBody(index: index)
        }
    }

    private func accountButton(_ title: String, primary: Bool) -> some View {
        Button { state.advance() } label: {
            Text(title)
                .font(.body.bold())
                .frame(maxWidth: .infinity)
                .padding(.vertical, 14)
                .background(primary ? Theme.ink : Theme.card)
                .foregroundStyle(primary ? .white : Theme.ink)
                .clipShape(RoundedRectangle(cornerRadius: 26))
                .overlay(RoundedRectangle(cornerRadius: 26).stroke(Theme.grey.opacity(0.4), lineWidth: primary ? 0 : 1))
        }
    }

    @ViewBuilder
    private var footer: some View {
        switch step.kind {
        case .welcome:
            VStack(spacing: 10) {
                nextButton(L10n.t("はじめる", "Get started"))
                Button(L10n.t("ログイン", "I already have an account")) { state.advance() }
                    .font(.subheadline).foregroundStyle(Theme.grey)
                    .accessibilityIdentifier(axId("skip"))
            }
        case .account:
            Button(L10n.t("あとで", "Skip for now")) { state.advance() }
                .font(.subheadline).foregroundStyle(Theme.grey)
                .accessibilityIdentifier(axId("skip"))
                .padding(.bottom, 24)
        case .input(let key, _, let optional):
            nextButton(L10n.t("つぎへ", "Next"))
                .disabled(!optional && (state.texts[key] ?? "").trimmingCharacters(in: .whitespaces).isEmpty)
        case .choice(let key, _, let optional, _):
            nextButton(L10n.t("つぎへ", "Next"))
                .disabled(!optional && (state.answers[key] ?? []).isEmpty)
        case .scale(let keys, _):
            nextButton(L10n.t("つぎへ", "Next"))
                .disabled(keys.contains { (state.answers[$0] ?? []).isEmpty })
        case .building:
            nextButton(L10n.t("つづける", "Continue"))
        case .notification:
            VStack(spacing: 10) {
                nextButton(L10n.t("通知をオンにする", "Turn on notifications")) {
                    state.requestNotificationPermission()
                }
                Button(L10n.t("あとで", "Maybe later")) { state.advance() }
                    .font(.subheadline).foregroundStyle(Theme.grey)
                    .accessibilityIdentifier(axId("skip"))
            }
        case .paywall(let index):
            VStack(spacing: 10) {
                if index == 3 {
                    nextButton(L10n.t("無料トライアルを開始", "Start my free trial now"))
                } else if index == 2 {
                    nextButton(L10n.t("オファー詳細を見る", "See FREE offer details"))
                } else {
                    nextButton(L10n.t("無料オファーを見る", "See my FREE offer"))
                }
                Button(index == 3
                       ? L10n.t("この1回限りのオファーをスキップ", "Skip this one-time offer")
                       : L10n.t("いまはスキップ", "Skip")) { state.advance() }
                    .font(.subheadline).foregroundStyle(Theme.grey)
                    .accessibilityIdentifier(axId("skip"))
            }
        }
    }

    private func nextButton(_ title: String, action: (() -> Void)? = nil) -> some View {
        Button { action?() ?? state.advance() } label: {
            Text(title)
                .font(.body.bold())
                .frame(maxWidth: .infinity)
                .padding(.vertical, 16)
                .background(Theme.ink)
                .foregroundStyle(.white)
                .clipShape(RoundedRectangle(cornerRadius: 28))
        }
        .accessibilityIdentifier(axId("continue"))
        .padding(.horizontal, 20)
        .padding(.bottom, 24)
    }
}

struct ChoiceChips: View {
    let options: [ChoiceOption]
    @Binding var selected: [String]
    let multi: Bool

    var body: some View {
        V13FlowLayout(spacing: 10) {
            ForEach(options) { opt in
                let on = selected.contains(opt.id)
                Text(opt.title)
                    .font(.body)
                    .padding(.horizontal, 18).padding(.vertical, 10)
                    .background(on ? Theme.green.opacity(0.15) : Theme.card)
                    .foregroundStyle(on ? Theme.green : Theme.ink)
                    .clipShape(Capsule())
                    .overlay(Capsule().stroke(on ? Theme.green : Theme.grey.opacity(0.4), lineWidth: 1.5))
                    .onTapGesture {
                        if multi {
                            selected = on ? selected.filter { $0 != opt.id } : selected + [opt.id]
                        } else {
                            selected = [opt.id]
                        }
                    }
                    .accessibilityAddTraits(.isButton)
                    .accessibilityIdentifier("v13-choice-\(opt.id)")
            }
        }
        .padding(.horizontal, 24)
    }
}

extension ChoiceOption: Identifiable {}

struct V13FlowLayout: Layout {
    var spacing: CGFloat = 8
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? 0
        var x: CGFloat = 0, y: CGFloat = 0, rowH: CGFloat = 0
        for v in subviews {
            let s = v.sizeThatFits(.unspecified)
            if x + s.width > width { x = 0; y += rowH + spacing; rowH = 0 }
            x += s.width + spacing
            rowH = max(rowH, s.height)
        }
        return CGSize(width: width, height: y + rowH)
    }
    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        var x = bounds.minX, y = bounds.minY, rowH: CGFloat = 0
        for v in subviews {
            let s = v.sizeThatFits(.unspecified)
            if x + s.width > bounds.maxX { x = bounds.minX; y += rowH + spacing; rowH = 0 }
            v.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(s))
            x += s.width + spacing
            rowH = max(rowH, s.height)
        }
    }
}


/// ツイン生成中の演出。進行表示は時間で進む演出であり、実際のシミュレーション呼び出しとは連動しない。
struct TwinBuildingView: View {
    @State private var progress: Double = 0
    private let lines = [L10n.t("あなたの話し方を読み取り中…", "Reading how you talk..."),
                         L10n.t("ねむりと朝のクセを反映中…", "Adding your sleep and morning habits..."),
                         L10n.t("ツインの最初のかたちができたよ", "Your twin has its first shape")]
    var body: some View {
        VStack(spacing: 12) {
            ProgressView(value: progress).tint(Theme.green).padding(.horizontal, 40)
            Text(lines[min(lines.count - 1, Int(progress * Double(lines.count)))])
                .font(.subheadline).foregroundStyle(Theme.grey)
                .accessibilityIdentifier("v13-building-text")
        }
        .onAppear { withAnimation(.linear(duration: 3.0)) { progress = 0.999 } }
    }
}
