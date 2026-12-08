import SwiftUI
import UIKit

/// 理想UIの3タブ骨格 (オーナー 12/8 16:44「Tab design and all — follow Finch and Duolingo」)。
/// 勝者の型に倣う: 下タブはアイコン+ラベル、選択色は Duolingo 系の明るい緑 (Theme.greenBright)、
/// 各タブに空白・プレースホルダを置かない (#1615 UI-6)。
/// ホーム=チャット (体験の中心)、面談=専用画面 (深い質問→ツイン)、グロース=紹介の導線。
struct MainTabsView: View {
    @State private var tab = 0

    var body: some View {
        TabView(selection: $tab) {
            ChatView()
                .tabItem { Label("ホーム", systemImage: "message.fill") }
                .tag(0)
            InterviewHomeView()
                .tabItem { Label("面談", systemImage: "questionmark.bubble.fill") }
                .tag(1)
            GrowthView()
                .tabItem { Label("グロース", systemImage: "person.2.fill") }
                .tag(2)
        }
        .tint(Theme.greenBright)
        // タブ切替時にキーボードを必ず閉じる (開いたままだとタブバーを覆う不具合の修正、12/8)
        .onChange(of: tab) { _, _ in
            UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        }
        .accessibilityIdentifier("v13-tabs")
    }
}

/// 面談タブのランディング。アニッチャが面談の意味を説明し、大きなボタンで面談を始める。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @Environment(OnboardingState.self) private var state
    @State private var showInterview = false

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Image("v13-excited")
                .resizable().scaledToFit()
                .frame(height: 120)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text("面談で、わたしはもっとあなたを知れる")
                .padding(.top, 8)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text("5問だけの短い面談。答えるほど、あなたのツインが正確になるよ")
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            Button { showInterview = true } label: { Text("面談をはじめる") }
                .buttonStyle(ChunkyButtonStyle())
                .frame(maxWidth: .infinity, minHeight: 52)
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
                .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .fullScreenCover(isPresented: $showInterview) {
            InterviewView()
                .environment(state)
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
            Text("Aniccaを友だちに紹介する")
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text("朝が変わるきっかけを、大切な人にも")
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            ShareLink(item: storeURL) {
                Text("紹介リンクを送る")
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
