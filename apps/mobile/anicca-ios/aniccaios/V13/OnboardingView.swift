import SwiftUI

struct OnboardingView: View {
    @EnvironmentObject private var state: OnboardingState
    @StateObject private var elder = ElderRecord()
    /// 案内を閉じた人、始めた人への、長老のひとこと。
    @State private var reply: String?

    private enum Phase { case practicing, checking, asking, finished }
    @State private var phase = Phase.practicing

    private var step: V13OnboardingStep {
        // Clamp: after the last step state.step briefly equals steps.count before RootView swaps to ChatView.
        let all = OnboardingConfig.steps
        return all[min(state.step, all.count - 1)]
    }
    /// Maestro 用の安定した id。見た目は変えない。形式: v13-s<2桁の画面番号>-<役割>
    private func axId(_ role: String) -> String { String(format: "v13-s%02d-%@", state.step, role) }

    var body: some View {
        Group {
            if case .paywall = step.kind {
                // 既存アプリの RevenueCat ペイウォール(購入・復元・価格はオファリング由来)
                PaywallFlowContainer(onPurchaseSuccess: { _ in state.advance() },
                                     onDismiss: { state.advance() },
                                     flowID: "v13-onboarding")
                    .background(Color.clear.accessibilityIdentifier("v13-paywall-real"))
            } else if case .welcome = step.kind, OnboardingConfig.steps.count == 1 {
                if let reply {
                    ElderTalk(ids: [reply], button: ui("next"), onDone: { state.advance() }, flows: true,
                              joy: reply == "renew.on" ? ElderJoy() : nil)
                        .environmentObject(elder)
                        .onAppear { if reply == "renew.on" { ElderVoice.shared.bell() } }
                } else if state.offering {
                    PaywallFlowContainer(onPurchaseSuccess: { _ in reply = "renew.on" },
                                         onDismiss: { if reply == nil { reply = "offer.stay" } },
                                         flowID: "v13-onboarding", plansFirst: false)
                } else if phase == .asking {
                    ElderAsk(id: "ui.why", choices: ["calm", "sleep", "release", "self"].map {
                        ("why-" + $0, ui("why." + $0))
                    }, onSkip: { finishWhy(skipped: true) }) { _ in finishWhy(skipped: false) }
                        .environmentObject(elder)
                        .onReceive(AppState.shared.$subscriptionInfo) { info in
                            if info.isEntitled && phase == .asking {
                                phase = .finished
                                state.advance()
                            }
                        }
                } else if phase == .checking {
                    ProgressView().task {
                        let refreshed = await SubscriptionManager.shared.refreshCustomerInfo()
                        guard !Task.isCancelled else { return }
                        resolveMembership(refreshed)
                    }
                } else {
                    ElderFirstMinuteView(record: elder, asksHeard: true) { finishFirstMinute() }
                }
            } else {
                onboardingBody
            }
        }
        .onAppear {
            if state.step == 0 { V13Analytics.onboardingStarted() }
            V13Analytics.onboardingStepViewed(state.step)
        }
        .onChange(of: state.step) { newStep in
            if newStep < OnboardingConfig.steps.count {
                V13Analytics.onboardingStepViewed(newStep)
                if case .paywall = OnboardingConfig.steps[newStep].kind {
                    V13Analytics.onboardingPaywallArrived()
                }
            }
        }
    }

    private func finishFirstMinute() {
        guard phase == .practicing else { return }
        phase = .checking
        V13Analytics.firstWorkCompleted()
        if ChatView.isEntitled() { resolveMembership(true) }
    }

    private func resolveMembership(_ refreshed: Bool?) {
        guard phase == .checking else { return }
        if PaywallPresentationPolicy.shouldPresent(refreshedIsEntitled: refreshed, cachedIsEntitled: ChatView.isEntitled()) {
            phase = .asking
        } else {
            phase = .finished
            state.advance()
        }
    }

    private func finishWhy(skipped: Bool) {
        guard phase == .asking else { return }
        phase = .finished
        guard !ChatView.isEntitled() else { state.advance(); return }
        V13Analytics.answered("why", skipped ? "skipped" : "answered")
        state.offering = true
        V13Analytics.onboardingPaywallArrived()
    }

    private var onboardingBody: some View {
        VStack(spacing: 0) {
            // 1画面だけの入口に、進み具合や点数は出さない。
            if OnboardingConfig.steps.count > 1 { header }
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
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 24)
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
        // 背景の円は MascotView の光 (待機 0.15・跳ねる時に明るく・sleepy の画面では暗く)。
        MascotView(expression: step.mascot, height: 112, mood: mascotMood, showsGlow: true)
            .frame(width: 140, height: 140)
            .padding(.bottom, 16)
    }

    /// 画面ごとの気分: excited の画面は登場時に一度跳ね、sleepy の画面は待ちの動き。
    private var mascotMood: MascotMood {
        switch step.mascot {
        case "excited": return .happy
        case "sleepy": return .waiting
        default: return .idle
        }
    }

    @ViewBuilder
    private var content: some View {
        switch step.kind {
        case .welcome:
            EmptyView()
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
        case .scenario(let key, let options):
            VStack(spacing: 12) {
                ForEach(options, id: \.id) { opt in
                    let on = state.answers[key]?.first == opt.id
                    Button {
                        state.answers[key] = [opt.id]
                        for (k, v) in opt.values { state.answers[k] = [v] }
                    } label: {
                        Text(opt.title)
                            .font(.body.weight(.semibold))
                            .multilineTextAlignment(.leading)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(.horizontal, 18).padding(.vertical, 15)
                            .foregroundStyle(on ? Theme.blue : Theme.ink)
                            .background(on ? Theme.blueSoft : Theme.card)
                            .clipShape(RoundedRectangle(cornerRadius: 18))
                            .overlay(RoundedRectangle(cornerRadius: 18).stroke(on ? Theme.blueEdge : Theme.edge, lineWidth: 2))
                            .background(RoundedRectangle(cornerRadius: 18).fill(on ? Theme.blueEdge : Theme.edge).offset(y: 4))
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-scn-\(key)-\(opt.id)")
                }
            }
            .padding(.horizontal, 20)
        case .notification:
            HStack(spacing: 10) {
                Image("v13-happy").resizable().scaledToFit().frame(width: 36, height: 36)
                VStack(alignment: .leading, spacing: 2) {
                    Text(L10n.t6(ko: "아니짜 · 지금", ja: "アニッチャ · いま", en: "Anicca · now",
                                 es: "Anicca · ahora", fr: "Anicca · maintenant", de: "Anicca · jetzt", ptBR: "Anicca · agora")).font(.caption.bold())
                    Text(L10n.t6(ko: "오늘 밤, 잠깐 이야기할까?", ja: "今夜は、ちょっと話さない?", en: "How about a short chat tonight?",
                                 es: "¿Charlamos un rato esta noche?", fr: "On discute un peu ce soir ?", de: "Wollen wir heute Abend kurz reden?", ptBR: "Que tal conversar um pouco hoje à noite?")).font(.caption)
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

    @ViewBuilder
    private var footer: some View {
        switch step.kind {
        case .welcome:
            VStack(spacing: 10) {
                nextButton(L10n.t6(ko: "시작하기", ja: "はじめる", en: "Get started",
                                   es: "Empezar", fr: "Commencer", de: "Los geht’s", ptBR: "Começar"))
            }
        case .input(let key, _, let optional):
            nextButton(L10n.t6(ko: "다음", ja: "つぎへ", en: "Next",
                               es: "Siguiente", fr: "Suivant", de: "Weiter", ptBR: "Avançar"))
                .disabled(!optional && (state.texts[key] ?? "").trimmingCharacters(in: .whitespaces).isEmpty)
        case .choice(let key, _, let optional, _):
            nextButton(L10n.t6(ko: "다음", ja: "つぎへ", en: "Next",
                               es: "Siguiente", fr: "Suivant", de: "Weiter", ptBR: "Avançar"))
                .disabled(!optional && (state.answers[key] ?? []).isEmpty)
        case .scenario(let key, _):
            nextButton(L10n.t6(ko: "다음", ja: "つぎへ", en: "Next",
                               es: "Siguiente", fr: "Suivant", de: "Weiter", ptBR: "Avançar"))
                .disabled((state.answers[key] ?? []).isEmpty)
        case .notification:
            VStack(spacing: 10) {
                nextButton(L10n.t6(ko: "알림 켜기", ja: "通知をオンにする", en: "Turn on notifications",
                                   es: "Activar notificaciones", fr: "Activer les notifications", de: "Mitteilungen aktivieren", ptBR: "Ativar notificações")) {
                    state.requestNotificationPermission()
                }
                Button(L10n.t6(ko: "나중에", ja: "あとで", en: "Maybe later",
                               es: "Quizá más tarde", fr: "Peut-être plus tard", de: "Vielleicht später", ptBR: "Talvez mais tarde")) { state.skipNotificationPermission() }
                    .font(.subheadline).foregroundStyle(Theme.grey)
                    .accessibilityIdentifier(axId("skip"))
            }
        case .paywall(let index):
            VStack(spacing: 10) {
                if index == 3 {
                    nextButton(L10n.t6(ko: "무료 체험 시작하기", ja: "無料トライアルを開始", en: "Start my free trial now",
                                       es: "Empezar mi prueba gratuita", fr: "Commencer mon essai gratuit", de: "Kostenlos testen", ptBR: "Iniciar meu teste grátis"))
                } else if index == 2 {
                    nextButton(L10n.t6(ko: "무료 혜택 자세히 보기", ja: "オファー詳細を見る", en: "See FREE offer details",
                                       es: "Ver detalles de la oferta gratuita", fr: "Voir les détails de l’offre gratuite", de: "Details zum Gratisangebot", ptBR: "Ver detalhes da oferta grátis"))
                } else {
                    nextButton(L10n.t6(ko: "무료 혜택 보기", ja: "無料オファーを見る", en: "See my FREE offer",
                                       es: "Ver mi oferta gratuita", fr: "Voir mon offre gratuite", de: "Mein Gratisangebot ansehen", ptBR: "Ver minha oferta grátis"))
                }
                Button(index == 3
                       ? L10n.t6(ko: "이 일회성 혜택 건너뛰기", ja: "この1回限りのオファーをスキップ", en: "Skip this one-time offer",
                                 es: "Omitir esta oferta única", fr: "Passer cette offre unique", de: "Einmaliges Angebot überspringen", ptBR: "Pular esta oferta única")
                       : L10n.t6(ko: "지금은 건너뛰기", ja: "いまはスキップ", en: "Skip",
                                 es: "Omitir", fr: "Passer", de: "Überspringen", ptBR: "Pular")) { state.advance() }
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
        }
        .buttonStyle(ChunkyButtonStyle())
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
        ScrollView {
            VStack(spacing: 12) {
                ForEach(options) { opt in
                    let on = selected.contains(opt.id)
                    Button {
                        if multi {
                            selected = on ? selected.filter { $0 != opt.id } : selected + [opt.id]
                        } else {
                            selected = [opt.id]
                        }
                    } label: {
                        HStack {
                            Text(opt.title)
                                .font(.body.weight(.semibold))
                                .multilineTextAlignment(.leading)
                            Spacer(minLength: 8)
                            if multi {
                                Image(systemName: on ? "checkmark.circle.fill" : "circle")
                                    .foregroundStyle(on ? Theme.blue : Theme.edge)
                            }
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal, 18).padding(.vertical, 15)
                        .foregroundStyle(on ? Theme.blue : Theme.ink)
                        .background(on ? Theme.blueSoft : Theme.card)
                        .clipShape(RoundedRectangle(cornerRadius: 18))
                        .overlay(RoundedRectangle(cornerRadius: 18).stroke(on ? Theme.blueEdge : Theme.edge, lineWidth: 2))
                        .background(RoundedRectangle(cornerRadius: 18).fill(on ? Theme.blueEdge : Theme.edge).offset(y: 4))
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("v13-choice-\(opt.id)")
                }
            }
            .padding(.horizontal, 20).padding(.bottom, 8)
        }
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
