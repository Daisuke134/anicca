import SwiftUI

/// 布施（dāna）。したときにだけ、種類をこの端末に残す。しなくても修行はそのまま終われる。
/// 寺院と動物保護団体は、利用者が自分で開く公式ページへの任意のリンク。アプリの中では支払わない。
struct ElderDanaView: View {
    @ObservedObject var record: ElderRecord
    let onDone: () -> Void

    private struct Practice: Identifiable {
        let id: String
        let line: String
    }

    private struct Place: Identifiable {
        let id: String
        let name: String
        let kind: String
        let url: String
    }

    private static let practices: [Practice] = [
        Practice(id: "share", line: "dana.share"),
        Practice(id: "help", line: "dana.help"),
        Practice(id: "dhamma", line: "dana.dhamma"),
        Practice(id: "animal", line: "dana.animal"),
        Practice(id: "temple", line: "dana.temple"),
    ]

    private static let places: [Place] = [
        Place(id: "jtheravada", name: "日本テーラワーダ仏教協会", kind: "temple", url: "https://j-theravada.com/support/dana-online/"),
        Place(id: "abhayagiri", name: "Abhayagiri Monastery", kind: "temple", url: "https://www.abhayagiri.org/support/donations"),
        Place(id: "doubutsukikin", name: "どうぶつ基金", kind: "animal", url: "https://www.doubutukikin.or.jp/"),
        Place(id: "wap", name: "World Animal Protection", kind: "animal", url: "https://www.worldanimalprotection.org/donate"),
    ]

    private var done: [String] { record.day.dana ?? [] }

    private func kindName(_ kind: String) -> String {
        kind == "temple"
            ? L10n.t6(ko: "테라와다 사원·상가", ja: "テーラワーダ寺院・サンガ", en: "Theravāda temple and Sangha",
                      es: "Templo y Sangha theravāda", fr: "Temple et Sangha theravāda",
                      de: "Theravāda-Tempel und Sangha", ptBR: "Templo e Sangha theravāda")
            : L10n.t6(ko: "동물 보호", ja: "動物保護", en: "Animal protection",
                      es: "Protección animal", fr: "Protection animale",
                      de: "Tierschutz", ptBR: "Proteção animal")
    }

    var body: some View {
        ElderPanel(title: ui("dana.title"), text: ui("dana.note"), face: "happy") {
            VStack(spacing: AstryxTokens.space.s2) {
                ForEach(Self.practices) { practice in
                    ElderDanaCard(text: ElderScript.ui(practice.line),
                                  recorded: done.contains(practice.id),
                                  identifier: "elder-dana-record-" + practice.id) {
                        record.recordDana(practice.id)
                    }
                }
                Text(ui("dana.linknote"))
                    .font(ElderFont.small).foregroundStyle(ElderInk.soft)
                    .multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.top, AstryxTokens.space.s3)
                ForEach(Self.places) { place in
                    if let url = URL(string: place.url) {
                        Link(destination: url) {
                            VStack(alignment: .leading, spacing: AstryxTokens.space.s0_5) {
                                Text(place.name).elderThick()
                                Text(kindName(place.kind) + " — " + ui("dana.open"))
                                    .font(ElderFont.small).foregroundStyle(ElderInk.soft)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(AstryxTokens.space.s3)
                            .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
                        }
                        .accessibilityIdentifier("elder-dana-link-" + place.id)
                    }
                }
            }
        } footer: {
            Button(ui("close")) { onDone() }
                .buttonStyle(ElderButtonStyle(quiet: true))
                .accessibilityIdentifier("elder-dana-close")
        }
    }
}

/// 布施の一行。したと本人が言ったときだけ、その種類を端末に残す。
private struct ElderDanaCard: View {
    let text: String
    let recorded: Bool
    let identifier: String
    let onRecord: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s2) {
            Text(text).font(ElderFont.label).elderThick()
                .fixedSize(horizontal: false, vertical: true)
            Button(ui(recorded ? "dana.recorded" : "dana.record"), action: onRecord)
                .buttonStyle(ElderButtonStyle(faint: recorded))
                .disabled(recorded)
                .accessibilityIdentifier(identifier)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(AstryxTokens.space.s3)
        .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.element).fill(ElderInk.veil))
    }
}
