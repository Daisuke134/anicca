import SwiftUI

/// ツイン類似度から算出するレベル・マイルストーン定義 (1.12.4 Hero UX)
struct TwinLevelMilestone: Equatable {
    let level: Int
    let minSimilarity: Int
    let title: String
    let badgeSymbol: String

    static func current(for similarityPercent: Int) -> TwinLevelMilestone {
        let clamped = max(0, min(100, similarityPercent))
        if clamped >= 90 {
            return TwinLevelMilestone(
                level: 4,
                minSimilarity: 90,
                title: L10n.t6(
                    ja: "レベル４・ツイン覚醒",
                    en: "Lv.4 Twin Awakened",
                    es: "Nv.4 Gemelo Despierto",
                    fr: "Niv.4 Jumeau Éveillé",
                    de: "St.4 Zwilling Erwacht",
                    ptBR: "Nv.4 Gêmeo Desperto"
                ),
                badgeSymbol: "sparkles"
            )
        } else if clamped >= 70 {
            return TwinLevelMilestone(
                level: 3,
                minSimilarity: 70,
                title: L10n.t6(
                    ja: "レベル３・深い理解",
                    en: "Lv.3 Deep Insight",
                    es: "Nv.3 Comprensión Profunda",
                    fr: "Niv.3 Compréhension Profonde",
                    de: "St.3 Tiefes Verständnis",
                    ptBR: "Nv.3 Visão Profunda"
                ),
                badgeSymbol: "star.circle.fill"
            )
        } else if clamped >= 45 {
            return TwinLevelMilestone(
                level: 2,
                minSimilarity: 45,
                title: L10n.t6(
                    ja: "レベル２・共鳴のはじまり",
                    en: "Lv.2 Early Resonance",
                    es: "Nv.2 Resonancia Inicial",
                    fr: "Niv.2 Résonance Initiale",
                    de: "St.2 Erste Resonanz",
                    ptBR: "Nv.2 Ressonância Inicial"
                ),
                badgeSymbol: "bolt.heart.fill"
            )
        } else {
            return TwinLevelMilestone(
                level: 1,
                minSimilarity: 25,
                title: L10n.t6(
                    ja: "レベル１・はじめの一歩",
                    en: "Lv.1 First Step",
                    es: "Nv.1 Primer Paso",
                    fr: "Niv.1 Premier Pas",
                    de: "St.1 Erster Schritt",
                    ptBR: "Nv.1 Primeiro Passo"
                ),
                badgeSymbol: "leaf.fill"
            )
        }
    }
}

/// 30日間の反事実・未来シミュレーションモデル (MIT Media Lab "Future You" 着想)
struct SimulatedInterventionArm: Identifiable, Equatable {
    let id: String
    let title: String
    let subtitle: String
    let isRecommended: Bool
    /// Day 0, Day 7, Day 14, Day 21, Day 30 の穏やかさ・執着解放スコア (0...100)
    let trajectory: [Double]
    let day30Summary: String

    var day0Score: Int { Int((trajectory.first ?? 40).rounded()) }
    var day30Score: Int { Int((trajectory.last ?? 40).rounded()) }
    var upliftDelta: Int { day30Score - day0Score }
}

enum FutureSimulationModel {
    static func similarityPercent(answers: [String: [String]]) -> Int {
        let base = 25
        let answeredKeys = answers.keys.filter { $0.hasPrefix("iv_") || $0 == "goal_text" }.count
        return min(95, base + answeredKeys * 12)
    }

    static func arms(goal: String, answers: [String: [String]]) -> [SimulatedInterventionArm] {
        let sim = similarityPercent(answers: answers)
        let confidenceBoost = Double(max(0, sim - 25)) * 0.12
        let hasGoal = !goal.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty

        let guidedEnd = min(92.0, 78.0 + confidenceBoost + (hasGoal ? 3.0 : 0.0))
        let silenceEnd = min(86.0, 71.0 + confidenceBoost * 0.85)
        let baselineEnd = 43.0

        return [
            SimulatedInterventionArm(
                id: "guided_reframe",
                title: L10n.t6(
                    ja: "やさしい問いかけ介入",
                    en: "Guided Reframe",
                    es: "Reencuadre Guiado",
                    fr: "Recadrage Guidé",
                    de: "Geführter Perspektivwechsel",
                    ptBR: "Reenquadramento Guiado"
                ),
                subtitle: L10n.t6(
                    ja: "執着が膨らむ前にツインで検証した一言を届ける",
                    en: "Delivers the highest-uplift line simulated on your twin before speaking",
                    es: "Entrega la frase con mayor efecto simulada en tu gemelo",
                    fr: "Offre la phrase la plus apaisante simulée sur votre jumeau",
                    de: "Liefert den wirksamsten Impuls aus der Zwillingssimulation",
                    ptBR: "Entrega a frase de maior impacto simulada no seu gêmeo"
                ),
                isRecommended: true,
                trajectory: [42, 54, 66, 76, guidedEnd],
                day30Summary: L10n.t6(
                    ja: "不安の反芻がやわらぎ、朝の一歩が軽くなる見込み",
                    en: "Rumination softens and daily follow-through becomes noticeably lighter",
                    es: "La rumiación disminuye y avanzar cada día se vuelve más ligero",
                    fr: "La rumination s'apaise et vos journées deviennent plus légères",
                    de: "Grübeln lässt nach und der Alltag fühlt sich spürbar leichter an",
                    ptBR: "A ruminação diminui e seguir o dia fica bem mais leve"
                )
            ),
            SimulatedInterventionArm(
                id: "mindful_silence",
                title: L10n.t6(
                    ja: "静かな見守り（沈黙）",
                    en: "Mindful Silence",
                    es: "Silencio Consciente",
                    fr: "Silence Bienveillant",
                    de: "Achtsame Stille",
                    ptBR: "Silêncio Consciente"
                ),
                subtitle: L10n.t6(
                    ja: "あえて話しかけず、自分のペースを尊重する選択",
                    en: "Chooses intentional silence when words would add friction",
                    es: "Elige el silencio intencional cuando hablar añade presión",
                    fr: "Choisit le silence quand les mots ajouteraient de la pression",
                    de: "Wählt bewusste Stille, wenn Worte Druck erzeugen würden",
                    ptBR: "Escolhe o silêncio intencional quando palavras geram pressão"
                ),
                isRecommended: false,
                trajectory: [42, 49, 57, 65, silenceEnd],
                day30Summary: L10n.t6(
                    ja: "通知疲れを防ぎつつ、穏やかなリズムを保つ見込み",
                    en: "Prevents notification fatigue while preserving a steady calm rhythm",
                    es: "Evita la fatiga de notificaciones y mantiene un ritmo tranquilo",
                    fr: "Évite la fatigue des notifications tout en gardant un rythme serein",
                    de: "Vermeidet Benachrichtigungsmüdigkeit und bewahrt ruhigen Rhythmus",
                    ptBR: "Evita cansaço de notificações mantendo um ritmo sereno"
                )
            ),
            SimulatedInterventionArm(
                id: "stay_as_is",
                title: L10n.t6(
                    ja: "そのまま過ごす（介入なし）",
                    en: "Stay As Is",
                    es: "Seguir Igual",
                    fr: "Rester Tel Quel",
                    de: "Unverändert Bleiben",
                    ptBR: "Continuar Igual"
                ),
                subtitle: L10n.t6(
                    ja: "いつもの思考ループをそのまま繰り返した場合の軌道",
                    en: "Baseline path if familiar clinging loops continue unchanged",
                    es: "Trayectoria base si los bucles habituales continúan sin cambios",
                    fr: "Trajectoire de base si les boucles habituelles continuent",
                    de: "Ausgangspfad, wenn gewohnte Gedankenschleifen bestehen bleiben",
                    ptBR: "Trajetória base se os ciclos habituais continuarem iguais"
                ),
                isRecommended: false,
                trajectory: [42, 41, 43, 42, baselineEnd],
                day30Summary: L10n.t6(
                    ja: "同じ執着や先延ばしが繰り返されやすい見込み",
                    en: "Familiar clinging and hesitation loops are likely to repeat",
                    es: "Es probable que se repitan los mismos bucles de apego",
                    fr: "Les mêmes boucles d'attachement risquent de se répéter",
                    de: "Gewohnte Schleifen und Zögern wiederholen sich wahrscheinlich",
                    ptBR: "Os mesmos ciclos de apego tendem a se repetir"
                )
            )
        ]
    }
}

/// 4つ目のタブ「これから / Future」: ツイン上で30日後の介入結果を事前シミュレーションする画面
struct FutureSimulationView: View {
    @EnvironmentObject private var state: OnboardingState
    var onApplyInHome: () -> Void

    @State private var selectedArmId = "guided_reframe"

    private var similarity: Int {
        FutureSimulationModel.similarityPercent(answers: state.answers)
    }

    private var milestone: TwinLevelMilestone {
        TwinLevelMilestone.current(for: similarity)
    }

    private var arms: [SimulatedInterventionArm] {
        FutureSimulationModel.arms(goal: state.goal, answers: state.answers)
    }

    private var selectedArm: SimulatedInterventionArm {
        arms.first { $0.id == selectedArmId } ?? arms[0]
    }

    private var baselineArm: SimulatedInterventionArm {
        arms.first { $0.id == "stay_as_is" } ?? arms.last!
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                headerBlock
                trajectoryCard
                interventionSelector
                applyButton
            }
            .padding(.horizontal, 20)
            .padding(.top, 14)
            .padding(.bottom, 28)
        }
        .background(Theme.bg.ignoresSafeArea())
    }

    private var headerBlock: some View {
        HStack(alignment: .center, spacing: 12) {
            MascotView(expression: "happy", height: 64)
                .accessibilityIdentifier("v13-future-mascot")
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 6) {
                    Image(systemName: milestone.badgeSymbol)
                        .font(.caption.bold())
                        .foregroundStyle(Theme.green)
                    Text("\(milestone.title) (\(similarity)%)")
                        .font(.caption.bold())
                        .foregroundStyle(Theme.green)
                }
                Text(L10n.t6(
                    ja: "３０日後の未来シミュレーション",
                    en: "30-Day Future Simulation",
                    es: "Simulación a 30 Días",
                    fr: "Simulation à 30 Jours",
                    de: "30-Tage-Zukunftssimulation",
                    ptBR: "Simulação de 30 Dias"
                ))
                .font(.title3.bold())
                .foregroundStyle(Theme.ink)
                Text(state.goal.isEmpty
                     ? L10n.t6(
                        ja: "言葉をかける前に、ツイン上で介入の効果を比べているよ",
                        en: "Testing interventions on your twin before speaking",
                        es: "Probando intervenciones en tu gemelo antes de hablar",
                        fr: "Test des interventions sur votre jumeau avant de parler",
                        de: "Testet Impulse am Zwilling, bevor gesprochen wird",
                        ptBR: "Testando intervenções no seu gêmeo antes de falar"
                     )
                     : L10n.t6(
                        ja: "目標「\(state.goal)」に向けた介入予測",
                        en: "Simulated paths for \"\(state.goal)\"",
                        es: "Rutas simuladas para «\(state.goal)»",
                        fr: "Trajectoires simulées pour « \(state.goal) »",
                        de: "Simulierte Pfade für „\(state.goal)“",
                        ptBR: "Caminhos simulados para \"\(state.goal)\""
                     ))
                .font(.caption)
                .foregroundStyle(Theme.grey)
                .lineLimit(2)
            }
        }
        .accessibilityIdentifier("v13-future-header")
    }

    private var trajectoryCard: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text(L10n.t6(
                    ja: "心の穏やかさ予測（０日→３０日）",
                    en: "Projected Calm & Letting Go (Day 0 → 30)",
                    es: "Calma Proyectada (Día 0 → 30)",
                    fr: "Sérénité Projetée (Jour 0 → 30)",
                    de: "Prognostizierte Ruhe (Tag 0 → 30)",
                    ptBR: "Calma Projetada (Dia 0 → 30)"
                ))
                .font(.caption.bold())
                .foregroundStyle(Theme.grey)
                Spacer()
                Text(selectedArm.upliftDelta >= 0 ? "+\(selectedArm.upliftDelta)%" : "\(selectedArm.upliftDelta)%")
                    .font(.subheadline.bold().monospacedDigit())
                    .foregroundStyle(selectedArm.id == "stay_as_is" ? Theme.grey : Theme.green)
                    .padding(.horizontal, 10)
                    .padding(.vertical, 4)
                    .background((selectedArm.id == "stay_as_is" ? Theme.edge : Theme.greenBright.opacity(0.16)))
                    .clipShape(Capsule())
                    .contentTransition(.numericText())
            }

            TrajectoryChartView(
                baseline: baselineArm.trajectory,
                selected: selectedArm.trajectory,
                accentColor: selectedArm.id == "stay_as_is" ? Theme.grey : (selectedArm.id == "mindful_silence" ? Theme.blue : Theme.greenBright)
            )
            .frame(height: 150)
            .animation(.spring(response: 0.45, dampingFraction: 0.78), value: selectedArm.id)

            HStack {
                Text(L10n.t6(ja: "きょう", en: "Today", es: "Hoy", fr: "Auj.", de: "Heute", ptBR: "Hoje"))
                Spacer()
                Text(L10n.t6(ja: "１５日後", en: "Day 15", es: "Día 15", fr: "Jour 15", de: "Tag 15", ptBR: "Dia 15"))
                Spacer()
                Text(L10n.t6(ja: "３０日後", en: "Day 30", es: "Día 30", fr: "Jour 30", de: "Tag 30", ptBR: "Dia 30"))
            }
            .font(.caption2)
            .foregroundStyle(Theme.grey)

            Text(selectedArm.day30Summary)
                .font(.subheadline)
                .foregroundStyle(Theme.ink)
                .padding(.top, 2)
        }
        .padding(16)
        .background(Theme.card)
        .clipShape(RoundedRectangle(cornerRadius: 18))
        .overlay(RoundedRectangle(cornerRadius: 18).stroke(Theme.edge, lineWidth: 1.5))
        .accessibilityIdentifier("v13-future-chart")
    }

    private var interventionSelector: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(L10n.t6(
                ja: "介入シナリオを切り替えて比べる",
                en: "Compare simulated interventions",
                es: "Comparar intervenciones simuladas",
                fr: "Comparer les interventions simulées",
                de: "Simulierte Impulse vergleichen",
                ptBR: "Comparar intervenções simuladas"
            ))
            .font(.caption.bold())
            .foregroundStyle(Theme.grey)

            ForEach(arms) { arm in
                let isSelected = arm.id == selectedArm.id
                Button {
                    withAnimation(.spring(response: 0.35, dampingFraction: 0.8)) {
                        selectedArmId = arm.id
                    }
                } label: {
                    HStack(alignment: .top, spacing: 12) {
                        VStack(alignment: .leading, spacing: 4) {
                            HStack(spacing: 6) {
                                Text(arm.title)
                                    .font(.subheadline.bold())
                                    .foregroundStyle(Theme.ink)
                                if arm.isRecommended {
                                    Text(L10n.t6(
                                        ja: "最有力",
                                        en: "Top pick",
                                        es: "Mejor",
                                        fr: "Optimal",
                                        de: "Top-Wahl",
                                        ptBR: "Melhor"
                                    ))
                                    .font(.caption2.bold())
                                    .foregroundStyle(Color.white)
                                    .padding(.horizontal, 8)
                                    .padding(.vertical, 2)
                                    .background(Theme.greenBright)
                                    .clipShape(Capsule())
                                }
                            }
                            Text(arm.subtitle)
                                .font(.caption)
                                .foregroundStyle(Theme.grey)
                                .multilineTextAlignment(.leading)
                        }
                        Spacer()
                        Text("\(arm.day30Score)%")
                            .font(.subheadline.bold().monospacedDigit())
                            .foregroundStyle(isSelected ? Theme.green : Theme.grey)
                    }
                    .padding(14)
                    .background(isSelected ? Theme.blueSoft.opacity(0.6) : Theme.card)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                    .overlay(
                        RoundedRectangle(cornerRadius: 14)
                            .stroke(isSelected ? Theme.greenBright : Theme.edge, lineWidth: isSelected ? 2 : 1.5)
                    )
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("v13-future-arm-\(arm.id)")
            }
        }
    }

    private var applyButton: some View {
        Button {
            onApplyInHome()
        } label: {
            Text(L10n.t6(
                ja: "この介入をホームで試す",
                en: "Try this in Home",
                es: "Probar en Inicio",
                fr: "Essayer à l'Accueil",
                de: "Im Startbereich testen",
                ptBR: "Testar no Início"
            ))
            .frame(maxWidth: .infinity, minHeight: 52)
        }
        .buttonStyle(ChunkyButtonStyle())
        .padding(.top, 4)
        .accessibilityIdentifier("v13-future-apply")
    }
}

private struct TrajectoryChartView: View {
    let baseline: [Double]
    let selected: [Double]
    let accentColor: Color

    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width
            let h = geo.size.height
            ZStack {
                // Subtle horizontal reference grid
                ForEach([0.25, 0.5, 0.75], id: \.self) { ratio in
                    Path { p in
                        let y = h * (1 - ratio)
                        p.move(to: CGPoint(x: 0, y: y))
                        p.addLine(to: CGPoint(x: w, y: y))
                    }
                    .stroke(Theme.edge.opacity(0.7), style: StrokeStyle(lineWidth: 1, dash: [4, 4]))
                }

                // Baseline dashed curve
                curvePath(values: baseline, width: w, height: h)
                    .stroke(Theme.grey.opacity(0.55), style: StrokeStyle(lineWidth: 2, lineCap: .round, dash: [6, 5]))

                // Selected intervention filled gradient + bold curve
                areaPath(values: selected, width: w, height: h)
                    .fill(
                        LinearGradient(
                            colors: [accentColor.opacity(0.24), accentColor.opacity(0.02)],
                            startPoint: .top,
                            endPoint: .bottom
                        )
                    )

                curvePath(values: selected, width: w, height: h)
                    .stroke(accentColor, style: StrokeStyle(lineWidth: 3.5, lineCap: .round, lineJoin: .round))

                // End-point highlight dot
                if let last = selected.last {
                    let pt = point(index: selected.count - 1, total: selected.count, value: last, width: w, height: h)
                    Circle()
                        .fill(accentColor)
                        .frame(width: 10, height: 10)
                        .overlay(Circle().stroke(Color.white, lineWidth: 2))
                        .position(pt)
                }
            }
        }
    }

    private func point(index: Int, total: Int, value: Double, width: CGFloat, height: CGFloat) -> CGPoint {
        let stepX = total > 1 ? width / CGFloat(total - 1) : 0
        let x = CGFloat(index) * stepX
        let normalized = CGFloat(max(0, min(100, value))) / 100.0
        let y = height * (1.0 - normalized)
        return CGPoint(x: x, y: y)
    }

    private func curvePath(values: [Double], width: CGFloat, height: CGFloat) -> Path {
        Path { path in
            guard !values.isEmpty else { return }
            let pts = values.enumerated().map { point(index: $0.offset, total: values.count, value: $0.element, width: width, height: height) }
            path.move(to: pts[0])
            for i in 1..<pts.count {
                let prev = pts[i - 1]
                let curr = pts[i]
                let midX = (prev.x + curr.x) / 2
                path.addCurve(to: curr, control1: CGPoint(x: midX, y: prev.y), control2: CGPoint(x: midX, y: curr.y))
            }
        }
    }

    private func areaPath(values: [Double], width: CGFloat, height: CGFloat) -> Path {
        var path = curvePath(values: values, width: width, height: height)
        guard !values.isEmpty else { return path }
        path.addLine(to: CGPoint(x: width, y: height))
        path.addLine(to: CGPoint(x: 0, y: height))
        path.closeSubpath()
        return path
    }
}
