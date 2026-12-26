import SwiftUI

// Astryx's Button, SelectableCard and TextArea, drawn in SwiftUI with AstryxTokens.
// Anatomy and states follow `npx astryx component <Name>`. Which part to use when: DESIGN.md, "iPhone app".

/// Astryx `Button`. One `.primary` per screen; `.secondary` for the other choice; `.ghost` for a quiet way out.
struct AstryxButtonStyle: ButtonStyle {
  enum Variant { case primary, secondary, ghost }

  var variant: Variant = .secondary

  @Environment(\.isEnabled) private var isEnabled
  @Environment(\.accessibilityReduceMotion) private var reduceMotion

  /// Anicca's pressable lower edge, the same 3pt as `variant:primary` in theme/anicca.mjs.
  private static let edgeDepth: CGFloat = 3

  func makeBody(configuration: Configuration) -> some View {
    let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
    let pressed = configuration.isPressed
    let sinks = variant == .primary && pressed && !reduceMotion
    configuration.label
      .font(AstryxTokens.font.label)
      .multilineTextAlignment(.center)
      .foregroundStyle(variant == .primary ? AstryxTokens.color.onAccent : AstryxTokens.color.textPrimary)
      .padding(.horizontal, AstryxTokens.space.s4)
      .padding(.vertical, AstryxTokens.space.s2)
      .frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch)
      .background(shape.fill(pressed ? AstryxTokens.color.overlayPressed : .clear))
      .background(shape.fill(fill))
      .background {
        if variant == .primary && isEnabled {
          shape.fill(AstryxTokens.color.accentEdge).offset(y: sinks ? 0 : Self.edgeDepth)
        }
      }
      .contentShape(shape)
      .offset(y: sinks ? Self.edgeDepth : 0)
      .compositingGroup()  // fade the button as one piece, not layer by layer
      .opacity(isEnabled ? 1 : 0.5)
      .animation(reduceMotion ? nil : .easeOut(duration: AstryxTokens.duration.fast), value: pressed)
  }

  private var fill: Color {
    switch variant {
    case .primary: return AstryxTokens.color.accent
    case .secondary: return AstryxTokens.color.neutral
    case .ghost: return .clear
    }
  }
}

/// Astryx `SelectableCard`: the outline and VoiceOver both say which one is chosen, never color alone.
struct AstryxSelectableStyle: ButtonStyle {
  let isSelected: Bool

  func makeBody(configuration: Configuration) -> some View {
    let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
    configuration.label
      .font(AstryxTokens.font.label)
      .multilineTextAlignment(.center)
      .foregroundStyle(AstryxTokens.color.textPrimary)
      .padding(AstryxTokens.space.s2)
      .frame(maxWidth: .infinity, minHeight: AstryxTokens.size.touch)
      .background(shape.fill(configuration.isPressed ? AstryxTokens.color.overlayPressed : .clear))
      .background(shape.fill(isSelected ? AstryxTokens.color.accentMuted : AstryxTokens.color.backgroundCard))
      .overlay(
        shape.strokeBorder(
          isSelected ? AstryxTokens.color.selectedBorder : AstryxTokens.color.borderControl,
          lineWidth: isSelected ? AstryxTokens.size.selectedBorderWidth : AstryxTokens.size.borderWidth))
      .contentShape(shape)
      .accessibilityAddTraits(isSelected ? .isSelected : [])
  }
}

extension View {
  /// The box around Astryx `TextInput` and `TextArea`. Put the label above it as visible text.
  func astryxField() -> some View {
    let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.element)
    return font(AstryxTokens.font.body)
      .foregroundStyle(AstryxTokens.color.textPrimary)
      .padding(AstryxTokens.space.s3)
      .frame(minHeight: AstryxTokens.size.touch)
      .background(shape.fill(AstryxTokens.color.backgroundSurface))
      .overlay(shape.strokeBorder(AstryxTokens.color.borderControl, lineWidth: AstryxTokens.size.borderWidth))
  }

  /// Astryx `Card`.
  func astryxCard() -> some View {
    let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.container)
    return padding(AstryxTokens.space.s4)
      .background(shape.fill(AstryxTokens.color.backgroundCard))
      .overlay(shape.strokeBorder(AstryxTokens.color.border, lineWidth: AstryxTokens.size.borderWidth))
  }
}
