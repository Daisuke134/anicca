import SwiftUI

/// ホームのマスコット・ステージ (Finch の型: キャラクターが自分の部屋にいる構図)。
/// 背景は既存の Rive アンビエント (living_home.riv、実際に動く Rive ステートマシン)、
/// その上に SwiftUI で描く部屋 (窓・床・ランプ)、最前面にアニッチャ (緩やかな上下動)。
/// 部屋とキャラクターの本格 Rive アセット化は後続 (anicca-ops #1615 UI-1/2/3、期限 12/12)。
struct RoomStageView: View {
    @State private var bobbing = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ZStack(alignment: .bottom) {
            LivingRiveBackground(wordID: nil)
            room
            Image("v13-happy")
                .resizable().scaledToFit()
                .frame(height: 92)
                .offset(y: bobbing && !reduceMotion ? -5 : 0)
                .animation(.easeInOut(duration: 1.6).repeatForever(autoreverses: true), value: bobbing)
                .onAppear { bobbing = true }
                .padding(.bottom, 16)
        }
        .frame(height: 176)
        .frame(maxWidth: .infinity)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 24))
        .overlay(RoundedRectangle(cornerRadius: 24).stroke(Theme.edge, lineWidth: 1))
        .padding(.horizontal, 16)
        .padding(.top, 4)
        .accessibilityIdentifier("v13-mascot-stage")
    }

    /// SwiftUI で描く部屋: 丸窓+朝日、床、ペンダントライト。Finch の絵そのものではなく構図の型のみ。
    private var room: some View {
        ZStack(alignment: .bottom) {
            // 床
            Theme.bg
                .frame(height: 44)
                .overlay(alignment: .top) { Theme.edge.frame(height: 2) }
            // 丸窓と朝日
            VStack {
                HStack {
                    ZStack {
                        Circle()
                            .fill(Theme.blueSoft)
                            .frame(width: 84, height: 84)
                        Circle()
                            .stroke(Theme.card, lineWidth: 6)
                            .frame(width: 84, height: 84)
                        Circle()
                            .fill(Color(red: 1.0, green: 0.85, blue: 0.45))
                            .frame(width: 22, height: 22)
                            .offset(x: 16, y: -12)
                        // 窓の十字
                        Theme.card.frame(width: 6, height: 84)
                        Theme.card.frame(width: 84, height: 6)
                    }
                    .clipShape(Circle().path(in: CGRect(x: 0, y: 0, width: 84, height: 84)))
                    .padding(.leading, 28)
                    Spacer()
                }
                .padding(.top, 18)
                Spacer()
            }
            // ペンダントライト
            VStack(spacing: 0) {
                Theme.grey.frame(width: 2, height: 20)
                Circle()
                    .fill(Color(red: 1.0, green: 0.9, blue: 0.6))
                    .frame(width: 16, height: 16)
                    .shadow(color: Color(red: 1.0, green: 0.9, blue: 0.6).opacity(0.6), radius: 8)
                Spacer()
            }
            .offset(x: 96)
        }
    }
}
