import SwiftUI

/// ホーム上部のマスコット・ステージ v2 (本人指示 12/9 23:27: 枠付き部屋イラストを廃止し、
/// Duolingo/Finch の型 = フルブリードのキャラクター + 進捗に寄せる)。
/// 背景は既存の Rive アンビエント (living_home.riv、実際に動く Rive ステートマシン) を全面に、
/// 中央に大きなアニッチャ (呼吸・まばたき・達成時のジャンプ)、右上に今日の進捗ピル (Duolingo のストリーク帯の型)。
struct RoomStageView: View {
    var done: Int = 0
    var total: Int = 0
    /// ゴール達成時に変わるトークン。変更で既存 Rive の WordChanged トリガーが鳴り、
    /// マスコットが excited の顔で一度跳ねる (報酬モーメント。本人指示 12/9 23:25 の「既存Riveでアニメ」)。
    var rewardToken: String? = nil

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
                            Text(L10n.t("今日", "Today"))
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
            // 待機は呼吸とまばたきだけ。ゴール達成 (rewardToken の変化) で一度だけ跳ねて、
            // 着地で潰れ、軽い触覚を返す (MascotView の出典参照)。
            MascotView(expression: "happy", height: 132, celebrateToken: rewardToken)
                .padding(.bottom, 14)
        }
        .frame(height: 208)
        .frame(maxWidth: .infinity)
        // 枠線・角丸カード・左右パディングは付けない (フルブリード。勝者の実UIの型)
        .accessibilityIdentifier("v13-mascot-stage")
        .accessibilityElement(children: .combine)
        .accessibilityLabel(L10n.t("アニッチャ。今日のゴール \(done) / \(total)", "Anicca. Today's goals \(done) of \(total)"))
    }
}
