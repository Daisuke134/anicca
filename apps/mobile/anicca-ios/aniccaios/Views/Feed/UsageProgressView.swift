import SwiftUI
import Combine

@MainActor
final class UsageProgressModel: ObservableObject {
    private let store = UsageDayStore()
    @Published private(set) var days: Set<String> = []
    var earnedMilestones: [Int] { store.earnedMilestones }

    init() { days = store.days }

    func recordToday() {
        store.record()
        if days != store.days { days = store.days }
    }
}

/// Lives above onboarding and sheets so every foreground app-use day counts.
struct UsageDayTracking: ViewModifier {
    @Environment(\.scenePhase) private var scenePhase
    @EnvironmentObject private var progress: UsageProgressModel
    private let timer = Timer.publish(every: 30, on: .main, in: .common).autoconnect()

    func body(content: Content) -> some View {
        content
            .onAppear { recordIfActive() }
            .onChange(of: scenePhase) { _ in recordIfActive() }
            .onReceive(timer) { _ in recordIfActive() }
            .onReceive(NotificationCenter.default.publisher(for: UIApplication.significantTimeChangeNotification)) { _ in
                recordIfActive()
            }
    }

    private func recordIfActive() {
        if scenePhase == .active { progress.recordToday() }
    }
}

struct UsageProgressView: View {
    @EnvironmentObject private var progress: UsageProgressModel
    @Environment(\.locale) private var locale
    @State private var selectedMonth = Date()

    private var calendar: Calendar {
        var value = Calendar(identifier: .gregorian)
        value.locale = locale
        value.timeZone = .current
        return value
    }

    private var monthStart: Date {
        calendar.dateInterval(of: .month, for: selectedMonth)!.start
    }

    private var monthKey: String { String(UsageDayStore.dayKey(monthStart).prefix(7)) }
    private var firstMonthKey: String {
        min(progress.days.min().map { String($0.prefix(7)) } ?? monthKey,
            String(UsageDayStore.dayKey(Date()).prefix(7)))
    }
    private var lastMonthKey: String {
        max(progress.days.max().map { String($0.prefix(7)) } ?? monthKey,
            String(UsageDayStore.dayKey(Date()).prefix(7)))
    }
    private var leadingDays: Int {
        (calendar.component(.weekday, from: monthStart) - calendar.firstWeekday + 7) % 7
    }
    private var dayCount: Int { calendar.range(of: .day, in: .month, for: monthStart)!.count }

    var body: some View {
        ScrollView {
            VStack(spacing: 24) {
                VStack(spacing: 8) {
                    Text(progress.days.count.formatted())
                        .font(.system(.largeTitle, design: .serif).bold())
                        .accessibilityIdentifier("progress-total-days")
                    Text("progress_total_days").font(.headline)
                    Text("progress_kept_forever")
                        .font(.subheadline)
                        .foregroundStyle(AppTheme.Colors.secondaryLabel)
                        .multilineTextAlignment(.center)
                }
                calendarCard
                ForEach(progress.earnedMilestones, id: \.self) { milestone in
                    Label {
                        Text(String(format: String(localized: "progress_milestone_format"), milestone))
                    } icon: {
                        Image(systemName: "star.circle.fill")
                            .foregroundStyle(AppTheme.Colors.accent)
                    }
                    .font(.headline)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding()
                    .background(AppTheme.Colors.cardBackground, in: RoundedRectangle(cornerRadius: 18))
                    .accessibilityIdentifier("progress-milestone-\(milestone)")
                }
            }
            .padding(24)
        }
        .foregroundStyle(AppTheme.Colors.label)
        .background(AppBackground())
        .navigationTitle(String(localized: "progress_title"))
        .navigationBarTitleDisplayMode(.inline)
    }

    private var calendarCard: some View {
        VStack(spacing: 16) {
            HStack {
                monthButton(-1, symbol: "chevron.left", label: "progress_previous_month", disabled: monthKey <= firstMonthKey)
                Spacer(minLength: 0)
                Text(formattedDate(monthStart, template: "yMMMM"))
                    .font(.headline)
                    .multilineTextAlignment(.center)
                    .accessibilityAddTraits(.isHeader)
                Spacer(minLength: 0)
                monthButton(1, symbol: "chevron.right", label: "progress_next_month", disabled: monthKey >= lastMonthKey)
            }
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 2), count: 7), spacing: 10) {
                ForEach(0..<7, id: \.self) { index in
                    Text(calendar.veryShortStandaloneWeekdaySymbols[(index + calendar.firstWeekday - 1) % 7])
                        .font(.caption)
                        .foregroundStyle(AppTheme.Colors.secondaryLabel)
                        .accessibilityHidden(true)
                }
                ForEach(0..<(leadingDays + dayCount), id: \.self) { index in
                    if index < leadingDays {
                        Color.clear.frame(height: 36).accessibilityHidden(true)
                    } else {
                        dayCell(index - leadingDays + 1)
                    }
                }
            }
            Label(String(localized: "progress_used_day"), systemImage: "checkmark.circle.fill")
                .font(.caption)
                .foregroundStyle(AppTheme.Colors.secondaryLabel)
        }
        .padding(16)
        .background(AppTheme.Colors.cardBackground, in: RoundedRectangle(cornerRadius: 18))
    }

    private func dayCell(_ day: Int) -> some View {
        let date = calendar.date(byAdding: .day, value: day - 1, to: monthStart)!
        let used = progress.days.contains(UsageDayStore.dayKey(date))
        return VStack(spacing: 2) {
            Text(day.formatted()).font(.subheadline)
            Image(systemName: "checkmark").font(.system(size: 8, weight: .bold))
                .opacity(used ? 1 : 0)
        }
        .frame(maxWidth: .infinity, minHeight: 36)
        .foregroundStyle(used ? .white : AppTheme.Colors.label)
        .background(used ? AppTheme.Colors.accent : .clear, in: RoundedRectangle(cornerRadius: 8))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(formattedDate(date, template: "yMMMMd"))
        .accessibilityValue(used ? String(localized: "progress_used_day") : "")
    }

    private func formattedDate(_ date: Date, template: String) -> String {
        let formatter = DateFormatter()
        formatter.locale = locale
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.setLocalizedDateFormatFromTemplate(template)
        return formatter.string(from: date)
    }

    private func monthButton(_ offset: Int, symbol: String, label: String, disabled: Bool) -> some View {
        Button {
            if let month = calendar.date(byAdding: .month, value: offset, to: monthStart) {
                selectedMonth = month
            }
        } label: {
            Image(systemName: symbol).frame(width: 44, height: 44)
        }
        .disabled(disabled)
        .accessibilityLabel(String(localized: String.LocalizationValue(label)))
    }
}
