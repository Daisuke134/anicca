import SwiftUI

/// ホーム上部のマスコット・ステージ v2 (本人指示 12/9 23:27: 枠付き部屋イラストを廃止し、
/// Duolingo/Finch の型 = フルブリードのキャラクター + 進捗に寄せる)。
/// 背景は既存の Rive アンビエント (living_home.riv、実際に動く Rive ステートマシン) を全面に、
/// 中央に大きなアニッチャ (緩やかな上下動)、右上に今日の進捗ピル (Duolingo のストリーク帯の型)。
struct RoomStageView: View {
    var done: Int = 0
    var total: Int = 0
    /// ゴール達成時に変わるトークン。変更で既存 Rive の WordChanged トリガーが鳴り、
    /// マスコットが一瞬 excited になる (報酬モーメント。本人指示 12/9 23:25 の「既存Riveでアニメ」)。
    var rewardToken: String? = nil
    /// マスコットの状態 (0=待機 1=喜ぶ 2=考える 3=励ます)。4=ゴール達成は rewardToken から自動で鳴る
    var mascotState: Int = 0
    @State private var celebrating = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ZStack(alignment: .bottom) {
            LivingRiveBackground(wordID: rewardToken)
            // 進捗ピル (Duolingo の上部ステータス帯の型: 今日の達成を常時表示)
            if total > 0 {
                VStack {
                    HStack {
                        Spacer()
                        HStack(spacing: 5) {
                            Image(systemName: done >= total ? "checkmark.circle.fill" : "circle")
                                .foregroundStyle(done >= total ? Theme.greenBright : Theme.grey)
                            Text("\(done)/\(total)")
                                .font(.footnote.bold())
                                .foregroundStyle(Theme.ink)
                            Text(L10n.t("今日", "Today", ko: "오늘"))
                                .font(.footnote)
                                .foregroundStyle(Theme.grey)
                        }
                        .padding(.horizontal, 12)
                        .padding(.vertical, 7)
                        .background(.ultraThinMaterial)
                        .clipShape(Capsule())
                        .padding(.trailing, 16)
                        .padding(.top, 10)
                    }
                    Spacer()
                }
            }
            // Rive マスコット (状態別モーション。本人指示 12/10 12:18)。報酬モーメントは 4=ゴール達成、普段は mascotState
            AniccaMascotRive(mascotState: celebrating ? 4 : mascotState)
                .frame(height: 132)
                .onChange(of: rewardToken) { _ in
                    guard !reduceMotion else { return }
                    celebrating = true
                    DispatchQueue.main.asyncAfter(deadline: .now() + 1.2) { celebrating = false }
                }
                .padding(.bottom, 14)
        }
        .frame(height: 208)
        .frame(maxWidth: .infinity)
        // 枠線・角丸カード・左右パディングは付けない (フルブリード。勝者の実UIの型)
        .accessibilityIdentifier("v13-mascot-stage")
        .accessibilityElement(children: .combine)
        .accessibilityLabel(L10n.t("アニッチャ。今日のゴール \(done) / \(total)", "Anicca. Today's goals \(done) of \(total)", ko: "아니짜. 오늘의 목표 \(done) / \(total)"))
    }
}
