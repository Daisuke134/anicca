// astryx-exception-file: the stones are a drawing. Their colors, widths and heights belong to the picture; text, spacing and touch sizes come from ElderFont, ElderInk and AstryxTokens.
import Combine
import Network
import SwiftUI

/// つづいた日の節目にとどく石。いちばん長くつづいた日数で決まるので、休んでもなくならない。
struct ElderStonesView: View {
    let progress: PracticeProgress
    /// 今日とどいた石。
    var fresh: Int?
    let onDone: () -> Void
    @State private var one: Int?
    @State private var placed = false
    @State private var fallen = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    static let days = ElderPath.allMarks.filter { $0.kind == .row }.map(\.count)
    private static let colors = [ElderInk.lamp, ElderInk.clay, Color(red: 0.435, green: 0.635, blue: 0.490),
                                 Color(red: 0.561, green: 0.529, blue: 0.482), Color(red: 0.478, green: 0.416, blue: 0.561),
                                 Color(red: 0.784, green: 0.333, blue: 0.239)]

    /// 今日、節目に届いたか。前に届いた石は、もう一度渡さない。
    static func due(_ progress: PracticeProgress, today: String) -> Int? {
        let row = progress.practice.current
        return progress.practice.doneToday && days.contains(row) && progress.reachedOn[row] == today ? row : nil
    }

    private var has: Int { Self.days.filter { $0 <= progress.practice.longest }.count }

    static func name(_ n: Int) -> String {
        L10n.t6(ko: "\(n)일 연속", ja: "\(n)日つづいた", en: "\(n) days in a row", es: "\(n) días seguidos", fr: "\(n) jours de suite", de: "\(n) Tage in Folge", ptBR: "\(n) dias seguidos")
    }
    static var arrived: String {
        L10n.t6(ko: "오, 돌이 하나 왔구나.", ja: "おや、石がひとつ、とどいたよ。", en: "Oh, a stone has come for you.", es: "Oh, te ha llegado una piedra.",
                fr: "Oh, une pierre est arrivée pour toi.", de: "Oh, ein Stein ist für dich gekommen.", ptBR: "Oh, chegou uma pedra para você.")
    }
    static var look: String {
        L10n.t6(ko: "돌 보기", ja: "石を見る", en: "See the stone", es: "Ver la piedra", fr: "Voir la pierre", de: "Den Stein ansehen", ptBR: "Ver a pedra")
    }
    static var title: String {
        L10n.t6(ko: "쌓은 돌", ja: "積んだ石", en: "Your stones", es: "Tus piedras", fr: "Tes pierres", de: "Deine Steine", ptBR: "Suas pedras")
    }
    private var stays: String {
        L10n.t6(ko: "이 돌은 없어지지 않아. 쉬어도 여기 있단다.", ja: "この石は、なくならない。休んでも、ここにあるよ。", en: "This stone stays. Even if you rest, it is here.", es: "Esta piedra se queda. Aunque descanses, estará aquí.",
                fr: "Cette pierre reste. Même si tu te reposes, elle est là.", de: "Dieser Stein bleibt. Auch wenn du ruhst, ist er hier.", ptBR: "Esta pedra fica. Mesmo que você descanse, ela está aqui.")
    }
    private var ahead: String {
        L10n.t6(ko: "아직 앞에 있는 돌이구나. 오늘 한 걸음만 보면 된단다.", ja: "まだ先の石だね。今日の一歩だけ、見ていればいい。", en: "That stone is still ahead. Look only at today’s step.", es: "Esa piedra aún está por delante. Mira solo el paso de hoy.",
                fr: "Cette pierre est encore devant. Regarde seulement le pas d’aujourd’hui.", de: "Dieser Stein liegt noch vor dir. Sieh nur auf den Schritt von heute.", ptBR: "Essa pedra ainda está adiante. Olhe só para o passo de hoje.")
    }
    private var toNext: String {
        guard let next = Self.days.first(where: { $0 > progress.practice.longest }) else { return stays }
        let left = next - progress.practice.current
        return L10n.t6(ko: "다음 돌까지 \(left)일.", ja: "次の石まで、あと\(left)日。", en: left == 1 ? "One day to the next stone." : "\(left) days to the next stone.",
                       es: left == 1 ? "Falta un día para la próxima piedra." : "Faltan \(left) días para la próxima piedra.",
                       fr: left == 1 ? "Encore un jour avant la prochaine pierre." : "Encore \(left) jours avant la prochaine pierre.",
                       de: left == 1 ? "Noch ein Tag bis zum nächsten Stein." : "Noch \(left) Tage bis zum nächsten Stein.",
                       ptBR: left == 1 ? "Falta um dia para a próxima pedra." : "Faltam \(left) dias para a próxima pedra.")
    }
    private var pileTitle: String {
        L10n.t6(ko: "쌓은 돌 \(has)개", ja: "積んだ石、\(has)つ", en: has == 1 ? "One stone so far" : "\(has) stones so far", es: has == 1 ? "Una piedra hasta hoy" : "\(has) piedras hasta hoy",
                fr: has == 1 ? "Une pierre jusqu’ici" : "\(has) pierres jusqu’ici", de: has == 1 ? "Bisher ein Stein" : "Bisher \(has) Steine", ptBR: has == 1 ? "Uma pedra até agora" : "\(has) pedras até agora")
    }
    private var place: String {
        L10n.t6(ko: "쌓기", ja: "積む", en: "Place it", es: "Colocarla", fr: "La poser", de: "Auflegen", ptBR: "Colocar")
    }
    private var send: String {
        L10n.t6(ko: "이 돌 보내기", ja: "この石を送る", en: "Send this stone", es: "Enviar esta piedra", fr: "Envoyer cette pierre", de: "Diesen Stein senden", ptBR: "Enviar esta pedra")
    }
    private var notYet: String {
        L10n.t6(ko: "아직 오지 않았어요", ja: "まだ、とどいていない", en: "Not here yet", es: "Aún no ha llegado", fr: "Pas encore arrivée", de: "Noch nicht da", ptBR: "Ainda não chegou")
    }
    private func came(_ n: Int) -> String {
        guard let key = progress.reachedOn[n] else { return "" }
        let parts = key.split(separator: "-").compactMap { Int($0) }
        guard parts.count == 3, let date = Calendar(identifier: .gregorian).date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2])) else { return "" }
        let format = DateFormatter()
        format.locale = Locale(identifier: L10n.lang)
        format.setLocalizedDateFormatFromTemplate("Md")
        let day = format.string(from: date)
        return L10n.t6(ko: "\(day)에 왔어요", ja: "\(day)に、とどいた", en: "Came on \(day)", es: "Llegó el \(day)", fr: "Arrivée le \(day)", de: "Gekommen am \(day)", ptBR: "Chegou em \(day)")
    }

    var body: some View {
        if let fresh, !placed { arrival(fresh) } else if let one { single(one) } else { pile }
    }

    private func arrival(_ n: Int) -> some View {
        ElderPanel(title: Self.name(n), text: stays) {
            face("excited")
            stone(n).frame(width: 180, height: 110)
                .offset(y: fallen || reduceMotion ? 0 : -360)
                .animation(.spring(response: 0.5, dampingFraction: 0.6), value: fallen)
        } footer: {
            Button(place) { placed = true }.buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-stone-place")
            ElderShareButton(surface: .seven, days: n, title: send)
        }
        .overlay { if fallen { ElderJoy() } }
        .task {
            fallen = true
            try? await Task.sleep(nanoseconds: 500_000_000)
            if !Task.isCancelled { ElderVoice.shared.bell() }
        }
    }

    private var pile: some View {
        ElderPanel(title: pileTitle, text: toNext) {
            face("happy")
            VStack(spacing: AstryxTokens.space.s1) {
                ForEach(Array(Self.days.enumerated()).reversed(), id: \.element) { index, n in
                    Button { one = n } label: {
                        stone(n).frame(width: 150 + CGFloat(Self.days.count - index) * 22, height: AstryxTokens.size.touch)
                            .overlay { Text(Self.name(n)).font(ElderFont.small).foregroundStyle(ElderInk.words).elderThick() }
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel(Self.name(n) + (index < has ? "" : ". " + notYet))
                    .accessibilityIdentifier("elder-stone-\(n)")
                }
            }
        } footer: {
            Button(ElderScript.ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-stones-done")
        }
    }

    private func single(_ n: Int) -> some View {
        let mine = n <= progress.practice.longest
        return ElderPanel(title: Self.name(n), text: mine ? stays : ahead) {
            face(mine ? "excited" : "blink")
            stone(n).frame(width: 180, height: 110)
            Text(mine ? came(n) : notYet).font(ElderFont.small).foregroundStyle(ElderInk.soft)
        } footer: {
            if mine { ElderShareButton(surface: .seven, days: n, title: send) }
            Button(L10n.t6(ko: "돌아가기", ja: "もどる", en: "Back", es: "Volver", fr: "Retour", de: "Zurück", ptBR: "Voltar")) { one = nil }
                .buttonStyle(ElderButtonStyle(quiet: mine)).accessibilityIdentifier("elder-stone-back")
        }
    }

    private func face(_ name: String) -> some View {
        Image("v13-" + name).resizable().scaledToFit().frame(height: 110).accessibilityHidden(true)
    }

    @ViewBuilder private func stone(_ n: Int) -> some View {
        if n <= progress.practice.longest, let index = Self.days.firstIndex(of: n) {
            Capsule().fill(Self.colors[index % Self.colors.count])
        } else {
            Capsule().strokeBorder(ElderInk.soft, style: StrokeStyle(lineWidth: 1, dash: [4])).background(Capsule().fill(ElderInk.veil))
        }
    }
}

/// 休みの札。何枚あって、何を守るか。
struct ElderPassesView: View {
    let practice: PracticeProgress.Streak
    let onDone: () -> Void

    static var look: String {
        L10n.t6(ko: "쉼표 보기", ja: "休みの札を見る", en: "See your rest passes", es: "Ver tus pases de descanso", fr: "Voir tes pauses", de: "Ruhekarten ansehen", ptBR: "Ver seus passes de descanso")
    }

    /// 残りの枚数と、札の決まり。最後の一枚を使ったあとは、次に休むと切れることを言う。
    static func card(_ practice: PracticeProgress.Streak) -> ElderCard {
        // つづく日が切れた人は、また二枚から始まる。
        let n = practice.current == 0 ? PracticeProgress.passLimit : practice.passes
        let title = L10n.t6(ko: "쉼표 \(n)장 남음", ja: "休みの札　あと\(n)枚", en: "Rest passes left: \(n)", es: "Pases de descanso: \(n)", fr: "Pauses restantes : \(n)", de: "Ruhekarten übrig: \(n)", ptBR: "Passes de descanso: \(n)")
        let last = L10n.t6(ko: "다음에 쉬면 이어 온 날이 끊어진단다.", ja: "次に休むと、つづく日は切れる。", en: "The next day off will break the row.", es: "El próximo descanso romperá la racha.",
                           fr: "Le prochain jour de repos coupera la suite.", de: "Der nächste Ruhetag bricht die Reihe.", ptBR: "O próximo descanso vai quebrar a sequência.")
        let rule = L10n.t6(ko: "쉰 날을 한 장이 지켜 준단다. 이레를 이어 가면 다시 한 장. 돈으로는 살 수 없어.", ja: "休んだ日を、一枚が守る。七日つづくと、また一枚。お金では買えない。",
                           en: "One pass covers a day off. Seven days in a row bring one more. Money cannot buy it.", es: "Un pase cubre un día de descanso. Siete días seguidos traen otro. No se compra con dinero.",
                           fr: "Une pause couvre un jour de repos. Sept jours de suite en apportent une autre. Elle ne s’achète pas.", de: "Eine Karte trägt einen Ruhetag. Sieben Tage in Folge bringen eine neue. Kaufen kann man sie nicht.",
                           ptBR: "Um passe cobre um dia de descanso. Sete dias seguidos trazem outro. Dinheiro não compra.")
        return ElderCard(title: title, detail: n == 0 ? last : rule, lit: n == 0)
    }

    private var rested: Int { practice.doneToday ? 0 : practice.rested }
    private var week: Int { practice.current == 0 ? 0 : (practice.current - 1) % 7 + 1 }
    /// 休んだ次の日は、札が守ったこと。二枚そろっている時は、札を渡す言葉。
    private var line: String? {
        rested > 0 ? "pass.one" : practice.current == 0 || practice.passes == PracticeProgress.passLimit ? "pass.gift" : nil
    }

    var body: some View {
        ElderPanel(title: "", text: ElderScript.text(line)) {
            ElderPicture(face: rested > 0 ? "sleepy" : "happy", width: 117)
            ElderRowCount(row: practice.current)
            ElderSteps(done: week, all: 7, numbers: true, rests: Set((0..<rested).map { week + 1 + $0 }))
            Self.card(practice)
        } footer: {
            Button(ElderScript.ui("next"), action: onDone).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("elder-passes-done")
        }
        .task { if let line { ElderVoice.shared.say(line) } }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

/// 電波があるか。修行はどれも電波がなくても動くので、そのことを伝えるためだけに見る。
@MainActor
final class ElderSignal: ObservableObject {
    @Published private(set) var offline = false
    private let monitor = NWPathMonitor()

    init() {
        monitor.pathUpdateHandler = { @Sendable [weak self] path in
            let offline = path.status != .satisfied
            Task { @MainActor in self?.offline = offline }
        }
        monitor.start(queue: DispatchQueue(label: "elder.signal"))
    }

    deinit { monitor.cancel() }

    static var words: String {
        L10n.t6(ko: "인터넷이 없어도 수행은 모두 할 수 있어요", ja: "電波がなくても、修行はぜんぶできます", en: "No signal needed. Every practice works offline", es: "Sin conexión también puedes hacer todas las prácticas",
                fr: "Toutes les pratiques marchent sans réseau", de: "Alle Übungen gehen auch ohne Netz", ptBR: "Todas as práticas funcionam sem internet")
    }
}
