import SwiftUI

/// Form-free default Future tab. No automatic data request or synthetic personal prediction.
struct FutureSupportView: View {
    @ObservedObject private var account = AppState.shared
    @ObservedObject private var saved = FutureSavedContextCache.shared
    @AppStorage(ConsentStore.key) private var hasAIConsent = false
    let onOpenChat: () -> Void

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text(L10n.t6(ko: "앞으로", ja: "これから", en: "Looking ahead", es: "Mirar hacia adelante",
                    fr: "Et maintenant ?", de: "Nach vorn schauen", ptBR: "Olhando para frente"))
                    .font(.title.bold()).accessibilityAddTraits(.isHeader)
                    .accessibilityIdentifier("v13-future-title")
                Image("v13-happy")
                    .resizable()
                    .scaledToFit()
                    .frame(height: 88)
                    .accessibilityHidden(true)
                Label {
                    VStack(alignment: .leading, spacing: 6) {
                        Text(L10n.t6(ko: "먼저 한숨 돌리기", ja: "まずひと息", en: "Take a moment", es: "Tómate un momento",
                            fr: "Prends un instant", de: "Nimm dir einen Moment", ptBR: "Reserve um momento"))
                            .font(.headline)
                        Text(L10n.t6(ko: "다음에 무엇을 할지 망설여지면 지금 신경 쓰이는 것 하나를 마음속으로 말해 보세요. 여기에 입력할 필요는 없어요.",
                            ja: "次に何をするか迷ったら、いま気になっていることを一つ、心の中で言葉にしてみて。ここに入力する必要はありません。",
                            en: "Not sure what to do next? Name one thing on your mind, just to yourself. There’s nothing to fill in.",
                            es: "¿No sabes qué hacer ahora? Ponle palabras a algo que te ronda, solo para ti. No hay que rellenar nada.",
                            fr: "Tu ne sais pas quoi faire ensuite ? Mets des mots sur une chose qui te préoccupe, juste pour toi. Rien à remplir.",
                            de: "Nicht sicher, was als Nächstes kommt? Benenne für dich eine Sache, die dich gerade beschäftigt. Du musst nichts ausfüllen.",
                            ptBR: "Não sabe o que fazer agora? Dê nome a algo que está na sua cabeça, só para você. Não precisa preencher nada."))
                            .foregroundStyle(.secondary)
                    }
                } icon: { Image(systemName: "sparkle") }
                .accessibilityIdentifier("v13-future-guided-support")

                if hasAIConsent, let context = saved.currentValue {
                    let sleepLabel = pastSleepLabel(context)
                    Label(L10n.t6(ko: "전에 답한 수면 시간: \(sleepLabel)", ja: "前に答えた睡眠時間：\(sleepLabel)", en: "Sleep you reported earlier: \(sleepLabel)",
                        es: "Sueño que indicaste antes: \(sleepLabel)", fr: "Sommeil déclaré plus tôt : \(sleepLabel)",
                        de: "Deine frühere Schlafangabe: \(sleepLabel)", ptBR: "Sono que você informou antes: \(sleepLabel)"),
                        systemImage: "moon")
                        .accessibilityIdentifier("v13-future-saved-context")
                }

                if hasAIConsent {
                    Button(action: onOpenChat) {
                        Label(L10n.t6(ko: "아니짜와 이야기하기", ja: "アニッチャと話す", en: "Talk with Anicca", es: "Hablar con Anicca",
                            fr: "Parler avec Anicca", de: "Mit Anicca sprechen", ptBR: "Conversar com a Anicca"),
                            systemImage: "bubble.left")
                            .frame(minHeight: 44)
                    }
                    .buttonStyle(.borderedProminent)
                    .accessibilityIdentifier("v13-future-open-chat")
                }
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 22)
            .frame(maxWidth: 620, alignment: .leading)
            .frame(maxWidth: .infinity)
        }
        .background(Color(uiColor: .systemBackground))
        .onChange(of: hasAIConsent) { _ in refreshScope() }
        .onChange(of: account.chatGeneration) { _ in refreshScope() }
    }

    private func refreshScope() {
        saved.updateAccess(to: saved.captureScope())
    }

    private func pastSleepLabel(_ value: FutureSavedContext) -> String {
        switch value {
        case .underFive:
            return L10n.t6(ko: "5시간 미만", ja: "5時間未満", en: "under 5 hours", es: "menos de 5 horas",
                fr: "moins de 5 heures", de: "unter 5 Stunden", ptBR: "menos de 5 horas")
        case .fiveToSeven:
            return L10n.t6(ko: "5~7시간", ja: "5〜7時間", en: "5–7 hours", es: "5–7 horas",
                fr: "5 à 7 heures", de: "5–7 Stunden", ptBR: "5–7 horas")
        case .sevenToNine:
            return L10n.t6(ko: "7~9시간", ja: "7〜9時間", en: "7–9 hours", es: "7–9 horas",
                fr: "7 à 9 heures", de: "7–9 Stunden", ptBR: "7–9 horas")
        case .overNine:
            return L10n.t6(ko: "9시간 이상", ja: "9時間より多い", en: "more than 9 hours", es: "más de 9 horas",
                fr: "plus de 9 heures", de: "mehr als 9 Stunden", ptBR: "mais de 9 horas")
        }
    }
}
