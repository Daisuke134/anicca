import SwiftUI

/// v13 のルート。最初の一分のあとは、長老の部屋だけ。チャット・面談・タブは無い（「長老と歩く道」）。
struct V13Root: View {
    @StateObject private var state = OnboardingState()
    @ObservedObject private var account = AppState.shared
    @Environment(\.scenePhase) private var scenePhase
    var body: some View {
        ZStack {
            // 部屋では、画面が入れかわる一瞬にこの地が見える。白く光らないよう、部屋の色にする。
            (state.step < OnboardingConfig.steps.count ? Theme.bg : ElderScene.now.ground)
                .ignoresSafeArea()
                .transaction { $0.animation = nil }
            if state.step < OnboardingConfig.steps.count {
                OnboardingView()
            } else {
                ElderRoomView()
                    .id(account.chatGeneration)
                    .onAppear { V13Analytics.tabViewed(0) }
            }
        }
        .environmentObject(state)
        .onOpenURL { url in
            guard url.scheme == "anicca" else { return }
            if url.absoluteString == "anicca://elder/seven-drops", !state.showingOnboardingPaywall {
                state.sevenDropsRequested = true
            } else if SanghaLink.parse(url) != nil, !state.showingOnboardingPaywall {
                state.pendingSanghaURL = url
            } else if url.host == "elder", url.pathComponents.dropFirst().first == "widget", !state.showingOnboardingPaywall,
                      ["morning", "day", "night", "done", "aware"].contains(url.lastPathComponent) {
                // ウィジェットの一言を、開いた部屋の長老も言う。文はリンクから読まない。
                ReminderPlanner.openedID = nil
                ReminderPlanner.openedWord = url.lastPathComponent == "aware" ? ElderScript.text("home.aware") : ElderScript.ui("widget." + url.lastPathComponent)
                NotificationCenter.default.post(name: ReminderPlanner.openChat, object: nil)
            } else if url.host == "quote" {
                let qid = url.lastPathComponent
                if !qid.isEmpty && qid != "quote" {
                    QuoteNavigationCoordinator.shared.request(quoteID: qid, alertBody: nil)
                }
            }
        }
        .animation(.easeInOut(duration: 0.25), value: state.step)
        // ZStack直付けだと子要素のidが隠れる(Maestroが v13-s00-continue を見失う)ため、背景の透明ビューに付ける
        .background(Color.clear.accessibilityIdentifier("v13-root-step-\(state.step)"))
        .onAppear {
            state.jumpToPaywallForScreenshotIfNeeded()
            PracticeSync.shared.start()
        }
        .onChange(of: scenePhase) { phase in
            if phase == .active { PracticeSync.shared.start() }
        }
        .modifier(PracticeSyncPrompt())
    }
}
