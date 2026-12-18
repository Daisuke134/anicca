import SwiftUI

struct SignaturePad: View {
    let name: String
    @Binding var signed: Bool

    @State private var strokes: [[CGPoint]] = []
    @State private var current: [CGPoint] = []
    @State private var usesTypedName = false

    var body: some View {
        VStack(spacing: 12) {
            ZStack {
                RoundedRectangle(cornerRadius: 16)
                    .fill(Theme.card)
                    .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.edge))

                if signed && strokes.isEmpty {
                    Text(name)
                        .font(.custom("Snell Roundhand", size: 38))
                        .foregroundStyle(Theme.ink)
                }

                Canvas { context, _ in
                    for stroke in strokes + [current] {
                        guard stroke.count > 1 else { continue }
                        var path = Path()
                        path.move(to: stroke[0])
                        for point in stroke.dropFirst() { path.addLine(to: point) }
                        context.stroke(path, with: .color(Theme.ink), lineWidth: 2.5)
                    }
                }
                .padding(12)

                if !signed {
                    Text(L10n.t6(ja: "ここに指でサイン", en: "Sign here with your finger", es: "Firma aquí con el dedo", fr: "Signe ici avec ton doigt", de: "Hier mit dem Finger unterschreiben", ptBR: "Assine aqui com o dedo"))
                        .font(.caption)
                        .foregroundStyle(Theme.grey)
                }
            }
            .frame(height: 170)
            .contentShape(Rectangle())
            .gesture(
                DragGesture(minimumDistance: 0)
                    .onChanged { value in current.append(value.location) }
                    .onEnded { _ in
                        if !current.isEmpty {
                            strokes.append(current)
                            current = []
                        }
                        usesTypedName = false
                        signed = !strokes.isEmpty
                    }
            )
            .accessibilityIdentifier("v13-sign-pad")

            Button {
                strokes = []
                current = []
                usesTypedName = true
                signed = true
            } label: {
                Text(L10n.t6(ja: "名前でサイン", en: "Sign with my name", es: "Firmar con mi nombre", fr: "Signer avec mon prénom", de: "Mit meinem Namen unterschreiben", ptBR: "Assinar com meu nome"))
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(usesTypedName ? Theme.blue : Theme.ink)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 8)
                    .background(usesTypedName ? Theme.blueSoft : Theme.card)
                    .clipShape(Capsule())
                    .overlay(Capsule().stroke(usesTypedName ? Theme.blueEdge : Theme.edge))
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("v13-sign-name")
        }
        .padding(.horizontal, 20)
    }
}
