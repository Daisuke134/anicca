import SwiftUI

/// v13 のルート(オンボーディング→チャット1画面)。
struct V13Root: View {
    @State private var state = OnboardingState()
    var body: some View {
        ZStack {
            Theme.bg.ignoresSafeArea()
            if state.step < OnboardingConfig.steps.count {
                OnboardingView()
            } else {
                ChatView()
            }
        }
        .environment(state)
        .animation(.easeInOut(duration: 0.25), value: state.step)
        .accessibilityIdentifier("v13-root-step-\(state.step)")
        .onAppear { state.jumpToPaywallForScreenshotIfNeeded() }
    }
}
