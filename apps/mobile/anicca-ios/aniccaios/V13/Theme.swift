import SwiftUI

enum Theme {
    static let bg = Color(red: 0.996, green: 0.976, blue: 0.945)
    static let green = Color(red: 0.18, green: 0.62, blue: 0.38)
    static let ink = Color(red: 0.12, green: 0.13, blue: 0.17)
    static let grey = Color(red: 0.55, green: 0.56, blue: 0.60)
    static let card = Color.white
    static let greenBright = Color(red: 0.345, green: 0.80, blue: 0.008)   // Duolingo系の主ボタン
    static let greenEdge = Color(red: 0.345, green: 0.655, blue: 0.0)
    static let edge = Color(red: 0.90, green: 0.90, blue: 0.90)
    static let blue = Color(red: 0.094, green: 0.60, blue: 0.84)
    static let blueSoft = Color(red: 0.867, green: 0.957, blue: 1.0)
    static let blueEdge = Color(red: 0.52, green: 0.85, blue: 1.0)
    static let accent = Color(red: 0.95, green: 0.45, blue: 0.30)
}

/// 立体(下に太い縁)の大きなボタン。押すと沈む。無効時はグレー。
/// クイック返信ピル用: 押下で沈む (Duolingo 型の手応え)
struct PillButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.95 : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
    }
}

struct ChunkyButtonStyle: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        let fill = enabled ? Theme.greenBright : Color(red: 0.88, green: 0.88, blue: 0.88)
        let edge = enabled ? Theme.greenEdge : Color(red: 0.78, green: 0.78, blue: 0.78)
        configuration.label
            .foregroundStyle(enabled ? Color.white : Theme.grey)
            .multilineTextAlignment(.center)
            .lineLimit(2)
            .minimumScaleFactor(0.82)
            .padding(.vertical, 14)
            .padding(.horizontal, 20)
            .frame(maxWidth: .infinity)
            .background(fill)
            .clipShape(RoundedRectangle(cornerRadius: 18))
            .background(RoundedRectangle(cornerRadius: 18).fill(edge).offset(y: configuration.isPressed ? 0 : 4))
            .offset(y: configuration.isPressed ? 4 : 0)
            .animation(.easeOut(duration: 0.08), value: configuration.isPressed)
    }
}
