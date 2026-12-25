import SwiftUI

/// v13 のルート(オンボーディング→AI同意→4タブ: ホーム/面談/これから/紹介)。
struct V13Root: View {
    @StateObject private var state = OnboardingState()
    // 同意するまでチャット(とツイン同期)を開かない。同意は端末に保存する。
    @State private var consented = ConsentStore.agreed
    var body: some View {
        #if DEBUG
        if CommandLine.arguments.contains("--let-go") { LetGoView() } else { root }
        #else
        root
        #endif
    }

    private var root: some View {
        ZStack {
            Theme.bg.ignoresSafeArea()
            if state.step < OnboardingConfig.steps.count {
                OnboardingView()
            } else if consented {
                MainTabsView()
            } else {
                AIConsentView { consented = true }
            }
        }
        .environmentObject(state)
        .animation(.easeInOut(duration: 0.25), value: state.step)
        // ZStack直付けだと子要素のidが隠れる(Maestroが v13-s00-continue を見失う)ため、背景の透明ビューに付ける
        .background(Color.clear.accessibilityIdentifier("v13-root-step-\(state.step)"))
        .onAppear { state.jumpToPaywallForScreenshotIfNeeded() }
    }
}
