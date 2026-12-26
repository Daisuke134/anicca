import SwiftUI

enum Theme {
    static let bg = Color(red: 0.996, green: 0.976, blue: 0.945)
    // These three were bright green. Old screens use them by name, so the names stay and the colors come from Astryx.
    // Old screens are light only, so the text color stays the light one.
    static let green = Color(uiColor: UIColor(AstryxTokens.color.textAccent)
        .resolvedColor(with: UITraitCollection(userInterfaceStyle: .light)))
    static let ink = Color(red: 0.12, green: 0.13, blue: 0.17)
    static let grey = Color(red: 0.55, green: 0.56, blue: 0.60)
    static let card = Color.white
    static let greenBright = AstryxTokens.color.accent  // text on it: AstryxTokens.color.onAccent
    static let greenEdge = AstryxTokens.color.accentEdge
    static let edge = Color(red: 0.90, green: 0.90, blue: 0.90)
    static let blue = Color(red: 0.094, green: 0.60, blue: 0.84)
    static let blueSoft = Color(red: 0.867, green: 0.957, blue: 1.0)
    static let blueEdge = Color(red: 0.52, green: 0.85, blue: 1.0)
    static let accent = Color(red: 0.95, green: 0.45, blue: 0.30)
}

/// クイック返信ピル用: 押下で沈む (Duolingo 型の手応え)
struct PillButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.95 : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
    }
}

/// 古い画面の主ボタン。見た目は Astryx の主ボタン (AstryxParts.swift) そのもの。新しい画面は AstryxButtonStyle を直接使う。
/// ButtonStyle の makeBody を直接呼ぶと @Environment (無効状態・動きを減らす) が届かないため、Button に包んで渡す。
struct ChunkyButtonStyle: PrimitiveButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        Button(configuration)
            .buttonStyle(AstryxButtonStyle(variant: .primary))
    }
}
