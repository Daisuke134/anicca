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

/// 面談タブのランディング。勝者の型 (12/9 一次分解: Finch ホームの「情景+状態カード+セクション+密リスト」、
/// Duolingo のプログレスバー+カード行)。空白を置かず、全て実データ (#1615 UI-6)。
/// ツインスコアカードは #1708 A2 のコールドスタート仕様: 実測が支えるまで点数は出さず、進捗と残数だけを示す。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @Environment(OnboardingState.self) private var state
    @State private var showInterview = false
    @State private var selectedArea: InterviewQuestion.Area? = nil

    /// スコア測定が始まる回答数の下限 (#1708 A2: k < K_min の間はスコアを見せない)
    private let scoreMinAnswers = 10

    private var answered: Int { InterviewBank.answeredCount(answers: state.answers) }
    private var total: Int { InterviewBank.questions.count }
    /// 予告・「つぎ」バッジは未回答が残るエリアだけを指す (完了エリアを予告しない)。
    private var nextArea: InterviewQuestion.Area? { InterviewBank.nextAreaWithWork(answers: state.answers) }

    var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    RoomStageView()
                    speech
                    scoreCard
                    areaSection
                }
                .padding(.bottom, 8)
            }
            Button { selectedArea = nil; showInterview = true } label: {
                Text(L10n.t("つぎの面談をはじめる(5問)", "Start the next interview (5 questions)"))
            }
            .buttonStyle(ChunkyButtonStyle())
            .frame(maxWidth: .infinity, minHeight: 52)
            .padding(.horizontal, 24)
            .padding(.bottom, 12)
            .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .fullScreenCover(isPresented: $showInterview) {
            InterviewView(area: selectedArea)
                .environment(state)
        }
        // コンテナへの accessibilityIdentifier は子要素のID(v13-ivtab-start 等)を上書きしてしまうため付けない
    }

    /// アニッチャの吹き出し: 次の測定テーマの予告 (実データ: ローテーションの次エリア)。
    private var speech: some View {
        HStack(alignment: .top, spacing: 8) {
            Image("v13-happy")
                .resizable().scaledToFit()
                .frame(height: 44)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text(teaser)
                .font(.subheadline.bold())
                .foregroundStyle(Theme.ink)
                .padding(12)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 14))
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
        }
        .padding(.horizontal, 16)
    }

    private var teaser: String {
        if answered == 0 {
            return L10n.t("面談で、わたしはもっとあなたを知れる。5問だけ、聞かせて!",
                          "Interviews teach me about you. Just 5 questions!")
        }
        guard let next = nextArea else {
            return L10n.t("全部のエリアを聞けたよ。ありがとう!", "You answered every area. Thank you!")
        }
        let name = L10n.t(next.nameJa, next.nameEn)
        return L10n.t("つぎは『\(name)』のこと、聞かせて", "Next, let me ask about: \(name)")
    }

    /// ツインスコアカード (Duolingo 型プログレス)。点数そのものはサーバ実測が載るまで出さない (#1708 honesty gate)。
    private var scoreCard: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text(L10n.t("ツインスコア", "Twin Score"))
                    .font(.headline)
                    .foregroundStyle(Theme.ink)
                Spacer()
                Text("\(answered)/\(total)")
                    .font(.subheadline.bold())
                    .foregroundStyle(Theme.grey)
            }
            ProgressView(value: Double(answered), total: Double(max(total, 1)))
                .tint(Theme.greenBright)
                .accessibilityIdentifier("v13-ivtab-score-progress")
            Text(scoreNote)
                .font(.footnote)
                .foregroundStyle(Theme.grey)
        }
        .padding(14)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
        .padding(.horizontal, 16)
        .accessibilityIdentifier("v13-ivtab-score")
    }

    private var scoreNote: String {
        if answered < scoreMinAnswers {
            return L10n.t("あと\(scoreMinAnswers - answered)問こたえると、ツインがどれくらいあなたに似てきたか測れるよ",
                          "\(scoreMinAnswers - answered) more answers until we can measure how well your twin knows you")
        }
        return L10n.t("スコアの測定をじゅんび中だよ。測れたらここに出すね",
                      "Getting your score ready. It will appear here once measured")
    }

    /// 面談エリア一覧 (Finch のセクション+密カード行)。状態は全て実データ。
    private var areaSection: some View {
        let doneCount = InterviewQuestion.Area.allCases.filter { area in
            InterviewBank.answeredCount(area: area, answers: state.answers) == InterviewBank.questions.filter { q in q.area == area }.count
        }.count
        return VStack(alignment: .leading, spacing: 8) {
            Text(L10n.t("面談エリア \(doneCount)/7", "Interview areas \(doneCount)/7"))
                .font(.headline)
                .foregroundStyle(Theme.ink)
            ForEach(InterviewQuestion.Area.allCases, id: \.self) { area in
                areaRow(area)
            }
        }
        .padding(.horizontal, 16)
    }

    private func areaRow(_ area: InterviewQuestion.Area) -> some View {
        let pool = InterviewBank.questions.filter { $0.area == area }
        let done = InterviewBank.answeredCount(area: area, answers: state.answers)
        let isNext = area == nextArea && done < pool.count  // nextArea は未完了エリアのみ
        return Button {
            selectedArea = area
            showInterview = true
        } label: {
            HStack(spacing: 12) {
                Text(area.emoji).font(.title3)
                Text(L10n.t(area.nameJa, area.nameEn))
                    .font(.body.bold())
                    .foregroundStyle(Theme.ink)
                Spacer()
                if done >= pool.count {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(Theme.green)
                } else if isNext {
                    Text(L10n.t("つぎ", "Next"))
                        .font(.caption.bold())
                        .foregroundStyle(.white)
                        .padding(.horizontal, 8).padding(.vertical, 3)
                        .background(Theme.greenBright)
                        .clipShape(Capsule())
                } else {
                    Text("\(done)/\(pool.count)")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.grey)
                }
                Image(systemName: "chevron.right")
                    .font(.caption)
                    .foregroundStyle(Theme.grey)
            }
            .padding(12)
            .background(Theme.card)
            .clipShape(RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("v13-ivtab-area-\(area.rawValue)")
    }
}

/// グロース・タブ v1: 紹介の導線だけ。機能の実在しない行は置かない (#1615 UI-6)。
struct GrowthView: View {
    private let storeURL = URL(string: "https://apps.apple.com/jp/app/id6755129214")!

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text("アニッチャを友だちに紹介する")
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
