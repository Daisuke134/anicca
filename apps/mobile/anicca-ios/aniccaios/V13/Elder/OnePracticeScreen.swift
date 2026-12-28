import SwiftUI

struct OnePracticeScreen: View {
    private typealias Words = OnePracticeWords
    @Environment(\.scenePhase) private var phase
    @ObservedObject private var account = AppState.shared
    @State private var store = OnePracticeStore()
    @State private var selected: OnePractice.Goal?
    @State private var confirmingErase = false

    var body: some View {
        Group {
            if phase == .active {
                switch store.state {
                case .unavailable:
                    Text(Words.unavailable)
                case .damaged:
                    Form {
                        Text(Words.damaged)
                        eraseButton
                    }
                case .ready:
                    enrollment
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
        .onChange(of: account.chatGeneration) { _ in
            selected = nil
            confirmingErase = false
            store.reload()
        }
        .onChange(of: phase) { if $0 == .active { store.reload() } }
    }

    private var enrollment: some View {
        Form {
            Text(Words.intro)
            Section {
                ForEach(OnePractice.Goal.allCases, id: \.rawValue) { goal in
                    Button { selected = goal } label: {
                        HStack(spacing: AstryxTokens.space.s2) {
                            Text(Words.goal(goal))
                            Spacer()
                            if selected == goal { Image(systemName: "checkmark") }
                        }
                    }
                    .buttonStyle(AstryxSelectableStyle(isSelected: selected == goal))
                    .accessibilityIdentifier("one-practice-goal-" + goal.rawValue)
                }
            }
            Section {
                if selected == .alcohol {
                    Text(Words.alcoholSafety)
                        .accessibilityIdentifier("one-practice-alcohol-safety")
                }
                Text(Words.consent)
                Button(Words.start) {
                    guard let selected else { return }
                    store.start(selected, now: Date())
                    self.selected = nil
                }
                .buttonStyle(AstryxButtonStyle(variant: .primary))
                .disabled(selected == nil)
                .accessibilityIdentifier("one-practice-start")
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
                            store.update { $0.markShown(id: practice.id, day: day, now: Date()) }
                        }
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
            store.update { $0.answer(answer, id: practice.id, day: day, now: Date()) }
            store.reload()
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

    private var eraseButton: some View {
        Button(Words.erase, role: .destructive) { confirmingErase = true }
            .accessibilityIdentifier("one-practice-erase")
            .confirmationDialog(Words.confirmErase, isPresented: $confirmingErase, titleVisibility: .visible) {
                Button(Words.erase, role: .destructive) { store.erase() }
                Button(Words.cancel, role: .cancel) {}
            }
    }
}
