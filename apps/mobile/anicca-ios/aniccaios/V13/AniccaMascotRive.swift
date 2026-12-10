import SwiftUI
import Combine
import RiveRuntime

/// マスコット (アニッチャ) の状態別モーション (本人指示 12/10 12:18: Rive で待機/喜ぶ/考える/励ます/ゴール達成)。
/// アセットは anicca_mascot.riv (Rive CLI で authoring。State Machine "Mascot" の number input "state":
/// 0=待機 1=喜ぶ 2=考える 3=励ます 4=ゴール達成)。Duolingo がキャラクターアニメに Rive を使うのと同じ方式
/// (出典: https://blog.duolingo.com/world-character-visemes/ )。
private final class AniccaMascotRiveModel: ObservableObject {
    let objectWillChange = ObservableObjectPublisher()
    static let assetName = "anicca_mascot"
    static let artboardName = "AniccaMascot"
    static let stateMachineName = "Mascot"
    static let stateInput = "state"

    let viewModel: RiveViewModel?

    init() {
        guard let url = Bundle.main.url(forResource: Self.assetName, withExtension: "riv"),
              let data = try? Data(contentsOf: url), !data.isEmpty else {
            viewModel = nil
            return
        }
        do {
            let model = try RiveModel(fileName: Self.assetName, loadCdn: false)
            try model.setArtboard(Self.artboardName)
            try model.setStateMachine(Self.stateMachineName)
            viewModel = RiveViewModel(
                model, stateMachineName: Self.stateMachineName,
                fit: .contain, autoPlay: true
            )
        } catch {
            // アセットが読めないときは静かなフォールバック (呼び出し側が静止画を出す)
            viewModel = nil
        }
    }
}

struct AniccaMascotRive: View {
    /// 0=待機 1=喜ぶ 2=考える 3=励ます 4=ゴール達成
    var mascotState: Int = 0
    @StateObject private var animation = AniccaMascotRiveModel()
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private var canAnimate: Bool { scenePhase == .active && !reduceMotion }

    var body: some View {
        Group {
            if let viewModel = animation.viewModel {
                viewModel.view()
                    .onAppear { apply() }
                    .onChange(of: mascotState) { _ in apply() }
                    .onChange(of: canAnimate) { _ in apply() }
            } else {
                // フォールバック: 従来の静止画
                Image("v13-happy")
                    .resizable().scaledToFit()
            }
        }
        .allowsHitTesting(false)
    }

    private func apply() {
        guard let viewModel = animation.viewModel else { return }
        viewModel.setInput(AniccaMascotRiveModel.stateInput, value: Double(mascotState))
        if canAnimate { viewModel.play() } else { viewModel.pause() }
    }
}
