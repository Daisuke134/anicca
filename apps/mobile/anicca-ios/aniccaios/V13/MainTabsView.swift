import SwiftUI
import UIKit

/// One dock across all five destinations. Keep TabView's independent tab state.
struct MainTabsView: View {
    @ObservedObject private var account = AppState.shared
    @State private var tab = 0
    @State private var keyboardVisible = false

    var body: some View {
        // TabView may ignore a parent's safeAreaInset, placing the text field
        // under the dock. Reserve distinct layout space for both hit targets.
        VStack(spacing: 0) {
            TabView(selection: $tab) {
                ChatView(onGift: { tab = 4 }).id(account.chatGeneration).tag(0).toolbar(.hidden, for: .tabBar)
                InterviewHomeView().tag(1).toolbar(.hidden, for: .tabBar)
                FutureSimulationView().tag(2).toolbar(.hidden, for: .tabBar)
                DailyGoalsView().tag(3).toolbar(.hidden, for: .tabBar)
                GrowthView().tag(4).toolbar(.hidden, for: .tabBar)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if !keyboardVisible {
                dock.fixedSize(horizontal: false, vertical: true)
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillShowNotification)) { _ in
            keyboardVisible = true
        }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillHideNotification)) { _ in
            keyboardVisible = false
        }
        .onAppear { V13Analytics.tabViewed(tab) }
        .onChange(of: tab) { selected in
            V13Analytics.tabViewed(selected)
            UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        }
    }

    private var dock: some View {
        HStack(spacing: 0) {
            item(0, "bubble.left", L10n.t6(ja: "ホーム", en: "Home", es: "Inicio", fr: "Accueil", de: "Start", ptBR: "Início"))
            item(1, "newspaper", L10n.t6(ja: "面談", en: "Interview", es: "Entrevista", fr: "Entretien", de: "Gespräch", ptBR: "Entrevista"))
            item(2, "lightbulb", L10n.t6(ja: "これから", en: "Future", es: "Futuro", fr: "Futur", de: "Zukunft", ptBR: "Futuro"))
            item(3, "checkmark.square", L10n.t("今日のゴール", "Today's goals"))
            item(4, "square.grid.2x2", L10n.t6(ja: "紹介", en: "Share", es: "Invitar", fr: "Partage", de: "Teilen", ptBR: "Indicar"))
        }
        .padding(4)
        .background(.ultraThinMaterial, in: Capsule())
        .overlay(Capsule().stroke(.primary.opacity(0.10), lineWidth: 0.7))
        .shadow(color: .black.opacity(0.06), radius: 7, y: 3)
        .padding(.horizontal, 20)
        .padding(.bottom, 1)
        .background(Color(uiColor: .systemBackground))
        .accessibilityElement(children: .contain)

    }

    private func item(_ index: Int, _ icon: String, _ label: String) -> some View {
        Button { tab = index } label: {
            Image(systemName: icon)
                .font(.system(size: 21, weight: .medium))
                .foregroundStyle(Color.primary)
                .frame(maxWidth: .infinity, minHeight: 52)
                .background(Color.primary.opacity(tab == index ? 0.075 : 0), in: Capsule())
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
        .accessibilityAddTraits(tab == index ? .isSelected : [])
        .accessibilityIdentifier("v13-tab-\(index)")
    }
}

/// §19.1 Implicit-Goal Low-Friction Surface:
/// Removes mandatory 2-goal checklist chores in favor of a calm, optional single grounding step.
/// Latent needs are inferred silently in TemporalPersonalGraph + Ontology v2; existing
/// accessibility identifiers (v13-tab-3, v13-goal-0, v13-header-goals-pill) remain stable.
private struct DailyGoalsView: View {
    @EnvironmentObject private var state: OnboardingState
    @State private var doneGoals: Set<Int> = []
    // ゴール達成の報酬モーメント (既存 Rive living_home.riv の WordChanged トリガーを鳴らす合図)。
    // チェック時だけ更新し、チェック解除では鳴らさない。
    @State private var rewardToken: String? = nil

    var body: some View {
        ScrollView {
            MascotView(expression: "happy", height: 116,
                       celebrateToken: rewardToken.map { AnyHashable($0) }, celebrateExpression: "laughing")
                .padding(.top, 32)
            Text(L10n.t("目標を決めなくても大丈夫。会話から自動で寄り添うよ",
                        "No need to pick goals. Anicca adapts quietly from your chats."))
                .font(.footnote)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 28)
                .padding(.top, 8)
                .accessibilityIdentifier("v13-implicit-goal-note")
            goalsCard.padding(20)
        }
        .background(Theme.bg.ignoresSafeArea())
    }

    private var goals: [String] {
        let custom = state.goal.trimmingCharacters(in: .whitespaces)
        if !custom.isEmpty {
            return [custom]
        }
        return [L10n.t("ひと息つく", "Take one breath")]
    }

    private var goalsCard: some View {
        card(title: L10n.t("いまのひと息（任意）", "A quiet step (optional)"), trailing: "\(doneGoals.count)/\(goals.count)") {
            ForEach(Array(goals.enumerated()), id: \.offset) { i, g in
                Button { toggleGoal(i) } label: { goalRow(g, done: doneGoals.contains(i)) }
                    .buttonStyle(.plain)
                    .accessibilityValue(doneGoals.contains(i) ? L10n.t("達成", "Completed") : L10n.t("未達成", "Not completed"))
                    .accessibilityIdentifier("v13-goal-\(i)")
            }
        }
    }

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

    private func card<Content: View>(title: String, trailing: String?, @ViewBuilder _ content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(title).font(.caption).foregroundStyle(Theme.grey)
                Spacer()
                if let trailing {
                    Text(trailing).font(.caption.bold()).foregroundStyle(Theme.green)
                        .accessibilityLabel(L10n.t("今日のゴール \(trailing)", "Today's goals \(trailing)"))
                        .accessibilityIdentifier("v13-header-goals-pill")
                }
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
        .frame(minHeight: 44)
        .contentShape(Rectangle())
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Theme.grey.opacity(0.25)))
    }
}

/// 面談タブのランディング。アニッチャが面談の意味を説明し、大きなボタンで面談を始める。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @EnvironmentObject private var state: OnboardingState
    @State private var showInterview = false

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            // タブは何度も開く画面なので待機 (呼吸) だけ。大きな動きは達成の瞬間に取っておく。
            MascotView(expression: "excited", height: 120)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text(L10n.t("面談で、わたしはもっとあなたを知れる", "Interviews help me know you better"))
                .padding(.top, 8)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(L10n.t("5問だけの短い面談。答えるほど、あなたのツインが正確になるよ", "A short 5-question interview. Every answer makes your twin more accurate"))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            Button { showInterview = true } label: { Text(L10n.t("面談をはじめる", "Start interview")) }
                .buttonStyle(ChunkyButtonStyle())
                .frame(maxWidth: .infinity, minHeight: 52)
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
                .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .fullScreenCover(isPresented: $showInterview) {
            InterviewView()
                .environmentObject(state)
        }
        // コンテナへの accessibilityIdentifier は子要素のID(v13-ivtab-start 等)を上書きしてしまうため付けない
    }
}

/// グロース・タブ v1: 紹介の導線だけ。機能の実在しない行は置かない (#1615 UI-6)。
struct GrowthView: View {
    private let storeURL = URL(string: "https://apps.apple.com/jp/app/id6755129214")!

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text(L10n.t("アニッチャを友だちに紹介する", "Share Anicca with a friend"))
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(L10n.t("朝が変わるきっかけを、大切な人にも", "Better mornings, for someone you care about"))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            // モック (12/10 01:48 本人提示) と同じ、マスコット2体 (本人+友だち)。
            // 紹介カウンタは計測基盤が存在しないため置かない (実在しない数値は見せない)。
            HStack(alignment: .bottom, spacing: -18) {
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 92)
                    .opacity(0.85)
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 168)
            }
            .frame(maxWidth: .infinity)
            .padding(.top, 20)
            .accessibilityHidden(true)
            Spacer()
            ShareLink(item: storeURL) {
                Text(L10n.t("紹介リンクを送る", "Send invite link"))
                    .frame(maxWidth: .infinity, minHeight: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .padding(.horizontal, 24)
            .padding(.bottom, 32)
            .accessibilityIdentifier("v13-growth-share")
        }
        .background(Theme.bg.ignoresSafeArea())
        // 同上: v13-growth-share を潰さないようコンテナには付けない
    }
}
