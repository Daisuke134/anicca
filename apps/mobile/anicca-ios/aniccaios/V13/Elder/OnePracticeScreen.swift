import SwiftUI

struct OnePracticeScreen: View {
    private typealias Words = OnePracticeWords
    @Environment(\.scenePhase) private var phase
    @ObservedObject private var account = AppState.shared
    @State private var store = OnePracticeStore()
    @Environment(\.dismiss) private var dismiss
    @State private var eraseTarget: OnePracticeStore.EraseTarget?
    @State private var answerSaveFailed = false
    @State private var cueSaveFailed = false

    var body: some View {
        ZStack {
            if phase == .active {
                switch store.state {
                case .unavailable:
                    Text(Words.unavailable)
                case .pausePending:
                    stopPending(Words.pausePending, canErase: true)
                case .erasePending:
                    stopPending(Words.erasePending, canErase: false)
                case .damaged:
                    Form {
                        Text(Words.damaged)
                        eraseButton
                    }
                case .ready(let goal):
                    enrollment(goal)
                case .active(let practice):
                    // 日ごとの境界に加え、時計が最後の保存時刻に追いついた時も表示を更新する。
                    let boundaries = (0..<15).map { practice.interval(for: $0).end }
                    let updates = Set(boundaries + [practice.startedAt, practice.updatedAt]).sorted()
                    TimelineView(.explicit(updates)) { _ in
                        review(practice, at: Date())
                    }
                }
            }
        }
        .scrollContentBackground(.hidden)
        .background(AstryxTokens.color.backgroundBody)
        .navigationTitle(Words.title)
        .navigationBarTitleDisplayMode(.inline)
        .alert(Words.answerSaveFailed, isPresented: $answerSaveFailed) {}
        .onReceive(NotificationCenter.default.publisher(for: PracticeLog.onePracticeChanged)) { _ in
            eraseTarget = nil
            store.reload()
        }
        .onChange(of: account.chatGeneration) { _ in
            eraseTarget = nil
            answerSaveFailed = false
            cueSaveFailed = false
            store.reload()
        }
        .onChange(of: phase) { next in
            eraseTarget = nil
            if next == .active { store.reload() }
        }
        .onDisappear { eraseTarget = nil }
    }

    private func enrollment(_ goal: OnePractice.Goal) -> some View {
        Form {
            Section {
                Text(Words.goal(goal))
                    .font(AstryxTokens.font.heading3)
                    .foregroundStyle(AstryxTokens.color.heading)
                    .accessibilityIdentifier("one-practice-goal")
                Text(Words.intro)
                if goal == .alcohol {
                    Text(Words.alcoholSafety)
                        .accessibilityIdentifier("one-practice-alcohol-safety")
                }
                Text(Words.consent)
            }
            Section {
                Button(Words.yes) { store.start(goal, now: Date()) }
                    .buttonStyle(AstryxButtonStyle(variant: .primary))
                    .accessibilityIdentifier("one-practice-start")
                Button(Words.notNow) { dismiss() }
                    .buttonStyle(AstryxButtonStyle(variant: .secondary))
                    .accessibilityIdentifier("one-practice-not-now")
            }
        }
    }

    private func review(_ practice: OnePractice, at now: Date) -> some View {
        let clockChanged = now < practice.updatedAt
        return Form {
            Section {
                Text(Words.goal(practice.goal))
                    .font(AstryxTokens.font.heading3)
                    .foregroundStyle(AstryxTokens.color.heading)
                if clockChanged {
                    Text(Words.clockChanged)
                    if practice.paused { Text(Words.paused) }
                } else if practice.paused {
                    Text(Words.paused)
                } else if let day = practice.questionDay(at: now) {
                    let interval = practice.interval(for: day)
                    Text(interval.start.formatted(date: .abbreviated, time: .standard)
                         + " – " + interval.end.formatted(date: .abbreviated, time: .standard))
                    Text(Words.question(practice.goal))
                    response(Words.yes, .yes, practice, day)
                    response(Words.no, .no, practice, day)
                    response(Words.skip, .skip, practice, day)
                } else if let day = practice.cueDay(at: now) {
                    Text(Words.cue(practice.goal))
                        .onAppear {
                            guard phase == .active else { return }
                            store.markShown(id: practice.id, day: day, now: Date()) {
                                cueSaveFailed = true
                            }
                        }
                        .alert(Words.cueSaveFailed, isPresented: $cueSaveFailed) {}
                        .id(day)
                } else {
                    Text(now >= practice.startedAt && practice.currentDay(at: now) == nil ? Words.finished : Words.waiting)
                }
            }
            if clockChanged || practice.paused || practice.currentDay(at: now) != nil || practice.questionDay(at: now) != nil {
                Button(practice.paused ? Words.resume : Words.pause) {
                    store.update { $0.setPaused(!practice.paused, id: practice.id, now: Date()) }
                }
                .buttonStyle(AstryxButtonStyle(variant: .ghost))
                .disabled(practice.paused && clockChanged)
                .accessibilityIdentifier("one-practice-pause")
            }
            Section(Words.summary) { Text(Words.caution) }
            totals(Words.withCue, practice.summary(cue: true, at: now))
            totals(Words.withoutCue, practice.summary(cue: false, at: now))
            eraseButton
        }
    }

    private func response(_ title: String, _ answer: OnePractice.Answer, _ practice: OnePractice, _ day: Int) -> some View {
        Button(title) {
            answerSaveFailed = !store.update { $0.answer(answer, id: practice.id, day: day, now: Date()) }
        }
        .buttonStyle(AstryxButtonStyle(variant: .secondary))
        .accessibilityIdentifier("one-practice-answer-" + answer.rawValue)
    }

    private func totals(_ title: String, _ counts: OnePractice.Summary) -> some View {
        Section(title) {
            LabeledContent(Words.ended, value: String(counts.ended))
            LabeledContent(Words.shown, value: String(counts.shown))
            LabeledContent(Words.answered, value: String(counts.answered))
            LabeledContent(Words.achieved, value: String(counts.achieved))
            if counts.pending > 0 {
                LabeledContent(Words.pending, value: String(counts.pending))
            }
            if counts.pausedDays > 0 {
                LabeledContent(Words.pausedDays, value: String(counts.pausedDays))
            }
            LabeledContent(Words.missing, value: String(counts.missing))
            LabeledContent(Words.skipped, value: String(counts.skipped))
        }
    }

    private func stopPending(_ warning: String, canErase: Bool) -> some View {
        Form {
            Section {
                Text(warning)
                Text(Words.stopUntilRestart)
                Button(Words.retryStop) { [stop = store.stopToRetry] in
                    store.retryStop(confirmed: stop)
                }
                    .accessibilityIdentifier("one-practice-retry-stop")
            }
            if canErase { eraseButton }
        }
    }

    private var eraseButton: some View {
        Button(Words.erase, role: .destructive) { eraseTarget = store.eraseTarget }
            .accessibilityIdentifier("one-practice-erase")
            .confirmationDialog(Words.confirmErase, isPresented: Binding(
                get: { eraseTarget != nil },
                set: { if !$0 { eraseTarget = nil } }
            ), titleVisibility: .visible, presenting: eraseTarget) { target in
                Button(Words.erase, role: .destructive) { store.erase(confirmed: target) }
                Button(Words.cancel, role: .cancel) {}
            }
    }
}
