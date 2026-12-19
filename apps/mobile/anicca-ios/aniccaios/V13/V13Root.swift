import SwiftUI

enum OfflineDockCapture {
    static var enabled: Bool {
        #if DEBUG && OFFLINE_DOCK_CAPTURE && targetEnvironment(simulator)
        precondition(ProcessInfo.processInfo.arguments.contains("-offlineDockCapture"),
                     "Offline simulator build requires its volatile capture argument")
        return true
        #else
        return false
        #endif
    }
}

/// v13 のルート(オンボーディング→AI同意→3タブ: ホーム/面談/グロース)。
struct V13Root: View {
    @StateObject private var state = OnboardingState()
    @StateObject private var today = TodayRouter.shared
    // 同意するまでチャット(とツイン同期)を開かない。同意は端末に保存する。
    @State private var consented = ConsentStore.agreed
    var body: some View {
        ZStack {
            Theme.bg.ignoresSafeArea()
            if OfflineDockCapture.enabled {
                MainTabsView()
                    .overlay(alignment: .topTrailing) {
                        Text("offline")
                            .font(.system(size: 1))
                            .foregroundStyle(Color.clear)
                            .accessibilityIdentifier("offline-dock-active")
                            .allowsHitTesting(false)
                    }
            } else if state.step < OnboardingConfig.steps.count {
                OnboardingView()
            } else if consented {
                MainTabsView()
            } else {
                AIConsentView { consented = true }
            }
        }
        .environmentObject(state)
        .fullScreenCover(isPresented: $today.presented) {
            TodayInterventionView()
                .environmentObject(state)
        }
        .animation(.easeInOut(duration: 0.25), value: state.step)
        // ZStack直付けだと子要素のidが隠れる(Maestroが v13-s00-continue を見失う)ため、背景の透明ビューに付ける
        .background(Color.clear.accessibilityIdentifier("v13-root-step-\(state.step)"))
        .onAppear {
            state.jumpToPaywallForScreenshotIfNeeded()
        }
        .onChange(of: state.step) { _ in refreshLiveActivityIfReady() }
        .onChange(of: consented) { _ in refreshLiveActivityIfReady() }
    }

    private func refreshLiveActivityIfReady() {
        guard state.step >= OnboardingConfig.steps.count, consented else { return }
        Task { @MainActor in await InterventionLiveActivityManager.refresh() }
    }
}
