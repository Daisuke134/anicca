import SwiftUI
import UserNotifications

/// Paywall intro flow (1.12.1): entry (Premium / Free) -> free vs Premium table -> trial-end reminder day -> plan cards.
/// Structure follows the winners (Duolingo: choose, compare, reminder, plans; close = stay free). Copy and art are Anicca's own.
enum PaywallIntro {
    /// Days before the end of the 3-day trial at which the reminder fires.
    static let trialDays = 3

    static func reminderDate(daysBefore: Int, from now: Date = Date(), calendar: Calendar = .current) -> Date {
        calendar.date(byAdding: .day, value: trialDays - daysBefore, to: now) ?? now
    }

    static func scheduleReminder(daysBefore: Int) {
        let center = UNUserNotificationCenter.current()
        let content = UNMutableNotificationContent()
        content.title = L10n.t6(ja: "トライアルがまもなく終わります", en: "Your free trial ends soon",
                                es: "Tu prueba gratuita termina pronto", fr: "Votre essai gratuit se termine bientôt",
                                de: "Dein kostenloser Test endet bald", ptBR: "Seu teste grátis termina em breve")
        content.body = L10n.t6(ja: "続けない場合は、設定からいつでも解約できます。", en: "If you don't want to continue, you can cancel anytime in Settings.",
                               es: "Si no quieres continuar, puedes cancelar en cualquier momento en Ajustes.", fr: "Si vous ne souhaitez pas continuer, vous pouvez résilier à tout moment dans Réglages.",
                               de: "Wenn du nicht weitermachen möchtest, kannst du jederzeit in den Einstellungen kündigen.", ptBR: "Se não quiser continuar, você pode cancelar a qualquer momento nos Ajustes.")
        content.sound = .default
        var fire = Calendar.current.dateComponents([.year, .month, .day], from: reminderDate(daysBefore: daysBefore))
        fire.hour = 10
        let trigger = UNCalendarNotificationTrigger(dateMatching: fire, repeats: false)
        center.removePendingNotificationRequests(withIdentifiers: ["paywall-trial-reminder"])
        center.add(UNNotificationRequest(identifier: "paywall-trial-reminder", content: content, trigger: trigger))
    }

    static func dayLabel(daysBefore: Int) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == "ja" ? "ja_JP" : L10n.lang == "en" ? "en_US" : L10n.lang)
        f.setLocalizedDateFormatFromTemplate("MMMd")
        return f.string(from: reminderDate(daysBefore: daysBefore))
    }
}

private struct IntroScaffold<Content: View>: View {
    let mascot: String
    let title: String
    let cta: String
    let ctaID: String
    let action: () -> Void
    @ViewBuilder var content: Content

    var body: some View {
        VStack(spacing: 16) {
            Spacer().frame(height: 36)
            Image("v13-" + mascot).resizable().scaledToFit().frame(height: 120)
                .accessibilityHidden(true)
            Text(title)
                .font(.system(size: 24, weight: .bold, design: .rounded))
                .foregroundStyle(Theme.ink)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 24)
            content
            Spacer(minLength: 8)
            Button(action: action) {
                Text(cta).font(.system(size: 17, weight: .bold)).frame(maxWidth: .infinity).frame(height: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .accessibilityIdentifier(ctaID)
            .padding(.horizontal, 24)
            .padding(.bottom, 24)
        }
    }
}

struct PaywallEntryStepView: View {
    enum Choice { case premium, free }
    @State private var choice: Choice?  // the person picks; nothing is chosen for them
    let onPremium: () -> Void
    let onFree: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            Spacer().frame(height: 36)
            HStack(alignment: .center, spacing: 12) {
                Image("v13-happy").resizable().scaledToFit().frame(width: 84, height: 84).accessibilityHidden(true)
                Text(L10n.t6(ja: "どう始めますか?", en: "How shall we start?", es: "¿Cómo empezamos?", fr: "Comment commencer ?", de: "Wie möchtest du starten?", ptBR: "Como vamos começar?"))
                    .font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                    .padding(14)
                    .background(RoundedRectangle(cornerRadius: 14).fill(.white))
                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
            }.padding(.horizontal, 24)
            option(.premium, title: L10n.t6(ja: "プレミアム", en: "Premium", es: "Premium", fr: "Premium", de: "Premium", ptBR: "Premium"), sub: L10n.t6(ja: "アニッチャと、1日5通を超えて話せる", en: "Keep talking with Anicca beyond 5 messages a day", es: "Habla con Anicca más de 5 veces al día", fr: "Échangez plus de 5 messages par jour avec Anicca", de: "Mehr als 5 Nachrichten pro Tag mit Anicca", ptBR: "Converse com a Anicca além de 5 mensagens por dia"),
                   badge: L10n.t6(ja: "おすすめ", en: "BEST VALUE", es: "RECOMENDADO", fr: "CONSEILLÉ", de: "EMPFOHLEN", ptBR: "RECOMENDADO"), id: "paywall-entry-premium")
            option(.free, title: L10n.t6(ja: "無料で使う", en: "Use for free", es: "Usar gratis", fr: "Utiliser gratuitement", de: "Kostenlos nutzen", ptBR: "Usar grátis"), sub: L10n.t6(ja: "短い質問・1日5通のチャット・小さな毎日のゴール", en: "Short questions, 5 messages a day, small daily goals", es: "Preguntas breves, 5 mensajes al día y pequeños objetivos", fr: "Questions courtes, 5 messages par jour et petits objectifs", de: "Kurze Fragen, 5 Nachrichten pro Tag und kleine Ziele", ptBR: "Perguntas rápidas, 5 mensagens por dia e pequenas metas"),
                   badge: nil, id: "paywall-entry-free")
            Spacer()
            Button {
                choice == .premium ? onPremium() : onFree()
            } label: {
                Text(L10n.t6(ja: "続ける", en: "Continue", es: "Continuar", fr: "Continuer", de: "Weiter", ptBR: "Continuar")).font(.system(size: 17, weight: .bold)).frame(maxWidth: .infinity).frame(height: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .disabled(choice == nil)
            .accessibilityIdentifier("paywall-entry-continue")
            .padding(.horizontal, 24).padding(.bottom, 24)
        }
    }

    private func option(_ c: Choice, title: String, sub: String, badge: String?, id: String) -> some View {
        let selected = choice == c
        return Button { choice = c } label: {
            VStack(alignment: .leading, spacing: 6) {
                Text(title).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                Text(sub).font(.system(size: 13)).foregroundStyle(Theme.grey)
            }
            .frame(maxWidth: .infinity, alignment: .leading).padding(18)
            .background(RoundedRectangle(cornerRadius: 16).fill(selected ? Theme.green.opacity(0.12) : .white))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(selected ? Theme.green : Theme.edge, lineWidth: selected ? 3 : 2))
            .overlay(alignment: .topTrailing) {
                if let badge {
                    Text(badge).font(.system(size: 12, weight: .bold)).foregroundStyle(.white)
                        .padding(.horizontal, 10).padding(.vertical, 4).background(Capsule().fill(Theme.green)).offset(x: -8, y: -12)
                }
            }
        }
        .buttonStyle(.plain).accessibilityIdentifier(id).padding(.horizontal, 24)
    }
}

struct PaywallCompareStepView: View {
    let next: () -> Void
    private let rows: [(String, String, String)] = [
        (L10n.t6(ja: "アニッチャとのチャット", en: "Chat with Anicca", es: "Chat con Anicca", fr: "Discussion avec Anicca", de: "Chat mit Anicca", ptBR: "Conversa com a Anicca"), L10n.t6(ja: "5通/日", en: "5/day", es: "5 al día", fr: "5/jour", de: "5 pro Tag", ptBR: "5 por dia"), L10n.t6(ja: "無制限", en: "Unlimited", es: "Sin límite", fr: "Illimité", de: "Unbegrenzt", ptBR: "Ilimitado")),
        (L10n.t6(ja: "短い質問", en: "Short questions", es: "Preguntas breves", fr: "Questions courtes", de: "Kurze Fragen", ptBR: "Perguntas rápidas"), "✓", "✓"),
        (L10n.t6(ja: "小さな毎日のゴール", en: "Small daily goals", es: "Pequeños objetivos diarios", fr: "Petits objectifs quotidiens", de: "Kleine Tagesziele", ptBR: "Pequenas metas diárias"), "✓", "✓"),
    ]

    var body: some View {
        IntroScaffold(mascot: "excited",
                      title: L10n.t6(ja: "プレミアムで、アニッチャと\nもっと話せます", en: "With Premium, keep talking\nwith Anicca", es: "Habla más con Anicca con Premium", fr: "Échangez davantage avec Anicca grâce à Premium", de: "Mit Premium länger mit Anicca chatten", ptBR: "Converse mais com a Anicca com o Premium"),
                      cta: L10n.t6(ja: "続ける", en: "Continue", es: "Continuar", fr: "Continuer", de: "Weiter", ptBR: "Continuar"), ctaID: "paywall-compare-continue", action: next) {
            VStack(spacing: 0) {
                HStack {
                    Spacer()
                    Text(L10n.t6(ja: "無料", en: "FREE", es: "GRATIS", fr: "GRATUIT", de: "GRATIS", ptBR: "GRÁTIS")).font(.system(size: 13, weight: .bold)).foregroundStyle(Theme.grey).frame(width: 70)
                    Text(L10n.t6(ja: "プレミアム", en: "Premium", es: "Premium", fr: "Premium", de: "Premium", ptBR: "Premium")).font(.system(size: 13, weight: .bold)).foregroundStyle(Theme.green).frame(width: 86)
                }.padding(.vertical, 10)
                ForEach(Array(rows.enumerated()), id: \.offset) { _, r in
                    HStack {
                        Text(r.0).font(.system(size: 14)).foregroundStyle(Theme.ink)
                        Spacer()
                        Text(r.1).font(.system(size: 14)).foregroundStyle(Theme.grey).frame(width: 70)
                        Text(r.2).font(.system(size: r.2 == "✓" ? 18 : 13, weight: .bold)).foregroundStyle(Theme.green).frame(width: 86).minimumScaleFactor(0.7).lineLimit(1)
                    }.padding(.vertical, 14)
                }
            }.padding(.horizontal, 24)
        }
    }
}

struct PaywallReminderStepView: View {
    let next: () -> Void
    @State private var daysBefore = 2

    var body: some View {
        IntroScaffold(mascot: "canonical",
                      title: L10n.t6(ja: "トライアル終了前に\nいつお知らせしますか?", en: "When should we remind you\nbefore your trial ends?",
                                     es: "¿Cuándo quieres que te avisemos\nantes de que termine la prueba?", fr: "Quand souhaitez-vous un rappel\navant la fin de votre essai ?",
                                     de: "Wann möchtest du vor dem Ende\ndeines Tests erinnert werden?", ptBR: "Quando quer receber um lembrete\nantes do fim do teste?"),
                      cta: L10n.t6(ja: "3日間 無料で始める", en: "Start my 3 free days",
                                   es: "Empezar mis 3 días gratis", fr: "Commencer mes 3 jours gratuits",
                                   de: "3 Tage kostenlos testen", ptBR: "Começar meus 3 dias grátis"), ctaID: "paywall-reminder-continue",
                      action: {
                          PaywallIntro.scheduleReminder(daysBefore: daysBefore)
                          next()
                      }) {
            VStack(spacing: 12) {
                row(2, L10n.t6(ja: "2日前", en: "2 days before",
                               es: "2 días antes", fr: "2 jours avant",
                               de: "2 Tage vorher", ptBR: "2 dias antes"))
                row(1, L10n.t6(ja: "1日前", en: "1 day before",
                               es: "1 día antes", fr: "1 jour avant",
                               de: "1 Tag vorher", ptBR: "1 dia antes"))
                Text(L10n.t6(ja: "解約は簡単。ペナルティや手数料はありません。", en: "Easy to cancel. No penalties or fees.",
                             es: "Cancelar es fácil. Sin penalizaciones ni comisiones.", fr: "Résiliation facile, sans pénalités ni frais.",
                             de: "Einfach kündigen. Keine Vertragsstrafen oder Gebühren.", ptBR: "É fácil cancelar. Sem multas nem taxas."))
                    .font(.system(size: 13)).foregroundStyle(Theme.grey).padding(.top, 8)
            }.padding(.horizontal, 24)
        }
    }

    private func row(_ d: Int, _ label: String) -> some View {
        let selected = daysBefore == d
        return Button { daysBefore = d } label: {
            HStack {
                Text(label).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                Spacer()
                Text(PaywallIntro.dayLabel(daysBefore: d)).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
            }
            .padding(18)
            .background(RoundedRectangle(cornerRadius: 16).fill(selected ? Theme.green.opacity(0.12) : .white))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(selected ? Theme.green : Theme.edge, lineWidth: selected ? 3 : 2))
        }
        .buttonStyle(.plain).accessibilityIdentifier("paywall-reminder-\(d)")
    }
}
