import Combine
import Foundation
import Network
import SwiftUI

@MainActor
final class PracticeSync: NSObject, ObservableObject {
    static let shared = PracticeSync()

    struct Event: Codable, Equatable {
        var event_id: String = UUID().uuidString
        var type: String
        var local_day: String
        var started_at: String
        var time_source: String
        var duration_s: Int?
        var day_duration_s: Int?
        var day_deeds: Int?
        var day_aware: Int?
        var precepts: [String]
        var locale: String = String(Locale.current.identifier.prefix(64))
        var app_version: String = AppConfig.appVersion
        var build: String = AppConfig.appBuild
        var distribution: String = PracticeSync.distribution
        var is_backfill: Bool
        var is_test: Bool = PracticeSync.distribution == "simulator"
        var training_allowed: Bool
        var work_kind: String?
        var reaction_ms: [Int?]?
        var response_opportunities: Int?
        var completed: Bool?

        func json() -> [String: Any] {
            var flags: [String: Any] = [:]
            for (index, name) in ["harm", "take", "body", "lie", "cloud"].enumerated() {
                let value = index < precepts.count ? precepts[index] : ""
                if value == "yes" { flags[name] = true }
                else if value == "no" { flags[name] = false }
                else { flags[name] = NSNull() }
            }
            func optional(_ value: Int?) -> Any {
                if let value { return value }
                return NSNull()
            }
            var result: [String: Any] = [
                "event_id": event_id, "type": type, "local_day": local_day,
                "started_at": started_at, "time_source": time_source,
                "duration_s": optional(duration_s), "day_duration_s": optional(day_duration_s),
                "day_deeds": optional(day_deeds), "day_aware": optional(day_aware),
                "precepts": flags, "locale": locale, "app_version": app_version,
                "build": build, "distribution": distribution, "is_backfill": is_backfill,
                "is_test": is_test, "training_allowed": training_allowed
            ]
            if let work_kind, let reaction_ms, let response_opportunities, let completed {
                result["work_kind"] = work_kind
                result["reaction_ms"] = reaction_ms.map(optional)
                result["response_opportunities"] = response_opportunities
                result["completed"] = completed
            }
            return result
        }
    }

    private struct State: Codable {
        var enabled = false
        var training = false
        var trainingRevision: Int?
        var revision: Int { trainingRevision ?? 0 }
        var prompted = false
        var migrated = false
        var consentID: String?
        var consentDirty = false
        var pendingDeletions: [String] = []
        var queue: [Event] = []

        private mutating func withdraw() {
            training = false
            consentDirty = true
            for index in queue.indices { queue[index].training_allowed = false }
        }

        mutating func normalizeLegacy() {
            guard trainingRevision == nil else { return }
            trainingRevision = 0
            if enabled && training { withdraw() }
        }

        mutating func changeTraining(_ allow: Bool) {
            guard enabled, training != allow else { return }
            let maximum = Int(Int32.max)
            guard !allow || revision < maximum else { return }
            trainingRevision = min(maximum, revision + 1)
            if allow {
                training = true
                consentDirty = true
            } else {
                withdraw()
            }
        }

        private func matches(_ sent: State) -> Bool {
            enabled && consentID == sent.consentID && revision == sent.revision && training == sent.training
        }

        mutating func acknowledge(_ sent: State, revision accepted: Int, training allowed: Bool) {
            guard matches(sent), allowed == training, accepted >= revision,
                  !allowed || (revision > 0 && accepted == revision) else { return }
            trainingRevision = accepted
            consentDirty = false
        }

        mutating func conflict(_ sent: State, revision current: Int) {
            guard matches(sent), current >= revision else { return }
            trainingRevision = current
            withdraw()
        }
    }

    nonisolated static var distribution: String {
        #if targetEnvironment(simulator)
        return "simulator"
        #else
        let receipt = Bundle.main.appStoreReceiptURL?.lastPathComponent
        if receipt == "sandboxReceipt" { return "testflight_or_sandbox" }
        if receipt == "receipt" { return "app_store" }
        return "unknown"
        #endif
    }

    private let defaults = UserDefaults.standard
    private var flushing = false
    private var retry: Task<Void, Never>?
    private var failures = 0
    private var monitor: NWPathMonitor?
    private var guestTokens: [String: String] = [:]
    @Published private(set) var revision = 0

    private func storage(_ owner: ChatClient.Owner) -> String {
        (PracticeLog.storageKey(for: owner) ?? "") + ".sync.v1"
    }

    private func load(_ owner: ChatClient.Owner) -> State {
        guard let data = defaults.data(forKey: storage(owner)),
              var state = try? JSONDecoder().decode(State.self, from: data) else { return State() }
        state.normalizeLegacy()
        return state
    }

    private func store(_ state: State, _ owner: ChatClient.Owner) {
        if let data = try? JSONEncoder().encode(state) {
            defaults.set(data, forKey: storage(owner))
            revision += 1
        }
    }

    var enabled: Bool {
        guard let owner = ChatClient.currentOwner() else { return false }
        return load(owner).enabled
    }
    var training: Bool {
        guard let owner = ChatClient.currentOwner() else { return false }
        return load(owner).training
    }
    var needsPrompt: Bool {
        guard let owner = ChatClient.currentOwner() else { return false }
        return !load(owner).prompted
    }

    func markPrompted() {
        guard let owner = ChatClient.currentOwner() else { return }
        var state = load(owner)
        state.prompted = true
        store(state, owner)
    }

    // Storage is on by default with in-app disclosure. Model training remains opt-in.
    // A saved state means the user or account deletion already made a choice.
    private func initializeStorage(_ owner: ChatClient.Owner) {
        guard defaults.object(forKey: storage(owner)) == nil else { return }
        setEnabled(true, owner: owner)
        var state = load(owner)
        state.prompted = false
        store(state, owner)
    }

    private override init() {
        super.init()
        // Synchronous delivery keeps the offline queue durable before save returns.
        NotificationCenter.default.addObserver(self, selector: #selector(didRecord(_:)),
                                               name: Notification.Name("v13.practice.syncRecorded"), object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(didErase(_:)),
                                               name: Notification.Name("v13.practice.syncErased"), object: nil)
    }

    @objc private func didRecord(_ notification: Notification) {
        guard let info = notification.userInfo,
              let owner = info["owner"] as? ChatClient.Owner,
              let before = info["before"] as? PracticeLog.Day,
              let after = info["after"] as? PracticeLog.Day,
              let day = info["day"] as? String else { return }
        recorded(owner: owner, before: before, after: after, day: day)
    }

    @objc private func didErase(_ notification: Notification) {
        guard let owner = notification.userInfo?["owner"] as? ChatClient.Owner else { return }
        setEnabled(false, owner: owner)
    }

    func start() {
        if let owner = ChatClient.currentOwner() { initializeStorage(owner) }
        if monitor == nil {
            let monitor = NWPathMonitor()
            var previous = false
            monitor.pathUpdateHandler = { path in
                let online = path.status == .satisfied
                if online && !previous {
                    Task { @MainActor in PracticeSync.shared.flushSoon() }
                }
                previous = online
            }
            monitor.start(queue: DispatchQueue(label: "ai.anicca.practice-sync"))
            self.monitor = monitor
        }
        if let owner = ChatClient.currentOwner() {
            var state = load(owner)
            if state.enabled && !state.migrated {
                migrate(&state, owner: owner)
                store(state, owner)
            }
        }
        flushSoon()
    }

    func setEnabled(_ enabled: Bool) {
        guard let owner = ChatClient.currentOwner() else { return }
        setEnabled(enabled, owner: owner)
    }

    func setEnabled(_ enabled: Bool, owner: ChatClient.Owner) {
        var state = load(owner)
        guard state.enabled != enabled else { return }
        state.prompted = true
        if enabled {
            state.enabled = true
            state.training = false
            state.trainingRevision = 0
            state.consentID = UUID().uuidString
            state.consentDirty = true
            state.migrated = false
            migrate(&state, owner: owner)
        } else {
            if let id = state.consentID { state.pendingDeletions.append(id) }
            state.enabled = false
            state.training = false
            state.trainingRevision = nil
            state.consentID = nil
            state.consentDirty = false
            state.migrated = false
            state.queue = []
        }
        store(state, owner)
        flushSoon()
    }

    func setTraining(_ training: Bool) {
        guard let owner = ChatClient.currentOwner() else { return }
        var state = load(owner)
        guard state.enabled, state.training != training else { return }
        state.changeTraining(training)
        store(state, owner)
        flushSoon()
    }

    private func events(before: PracticeLog.Day, after: PracticeLog.Day, day: String,
                        backfill: Bool, training: Bool) -> [Event] {
        let before = before.synced, after = after.synced
        var types: [String] = []
        if after == PracticeLog.Day() {
            if before != after { types.append("day_cleared") }
        } else {
            if before.minutes != after.minutes { types.append("meditation") }
            if before.precepts != after.precepts { types.append("precepts") }
            if before.deeds != after.deeds { types.append("good_deed") }
            if before.aware != after.aware { types.append("awareness") }
            let complete: (PracticeLog.Day) -> Bool = { value in
                (0..<5).allSatisfy { value.precepts[$0] != nil } && value.deeds != nil && value.minutes != nil
            }
            if !backfill && !complete(before) && complete(after) { types.append("nightly_review") }
        }
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withInternetDateTime]
        let historical = backfill || day != PracticeView.dayFormat.string(from: Date())
        let date = historical ? (PracticeView.dayFormat.date(from: day) ?? Date()) : Date()
        let flags = (0..<5).map { index -> String in
            guard let value = after.precepts[index] else { return "" }
            return value ? "yes" : "no"
        }
        return types.map { type in
            var duration: Int?
            if type == "meditation", let minutes = after.minutes {
                let previous = before.minutes ?? 0
                duration = minutes >= previous ? min(1440, minutes - previous) * 60 : nil
            }
            func bound(_ value: Int?, multiplier: Int = 1) -> Int? {
                value.map { min(86400, max(0, $0 * multiplier)) }
            }
            return Event(type: type, local_day: day, started_at: formatter.string(from: date),
                         time_source: historical ? "local_day" : "recorded",
                         duration_s: duration, day_duration_s: bound(after.minutes, multiplier: 60),
                         day_deeds: bound(after.deeds), day_aware: bound(after.aware),
                         precepts: flags, is_backfill: backfill, training_allowed: training)
        }
    }

    private func migrate(_ state: inout State, owner: ChatClient.Owner) {
        guard let log = PracticeLog(owner: owner, generation: AppState.shared.chatGeneration) else { return }
        for day in log.days.keys.sorted() {
            if let value = log.days[day], value.synced != PracticeLog.Day() {
                state.queue += events(before: .init(), after: value, day: day, backfill: true, training: state.training)
            }
        }
        state.migrated = true
    }

    struct WorkConsent {
        let id: String
        let trainingRevision: Int?
    }

    func workConsent() -> WorkConsent? {
        guard let owner = ChatClient.currentOwner() else { return nil }
        initializeStorage(owner)
        let state = load(owner)
        guard state.enabled, let id = state.consentID else { return nil }
        return WorkConsent(id: id, trainingRevision: state.training ? state.revision : nil)
    }

    // endSitting has consumed this UUID and checked the owner and generation.
    func recordWork(_ consent: WorkConsent?, id: UUID?, kind: String, start: Date,
                    seconds: Int, completed: Bool, reactions: [Int?]) {
        guard let consent, let id, let owner = ChatClient.currentOwner() else { return }
        var state = load(owner)
        guard state.enabled, state.consentID == consent.id,
              !state.queue.contains(where: { $0.event_id == id.uuidString }) else { return }
        let samples = reactions.prefix(200).map { $0.map { min(86_400_000, max(-5000, $0)) } }
        state.queue.append(Event(
            event_id: id.uuidString, type: "work_session", local_day: PracticeView.dayFormat.string(from: start),
            started_at: ISO8601DateFormatter().string(from: start), time_source: "recorded",
            duration_s: min(43_200, max(0, seconds)), precepts: [], is_backfill: false,
            training_allowed: state.training && consent.trainingRevision == state.revision,
            work_kind: kind, reaction_ms: samples,
            response_opportunities: min(100_000, reactions.count), completed: completed))
        store(state, owner)
        flushSoon()
    }

    func recorded(owner: ChatClient.Owner, before: PracticeLog.Day, after: PracticeLog.Day, day: String) {
        guard before.synced != after.synced else { return }
        if defaults.object(forKey: storage(owner)) == nil {
            // The current record is already saved locally, so the initial upload includes it.
            initializeStorage(owner)
            return
        }
        var state = load(owner)
        guard state.enabled else { return }
        if !state.migrated {
            migrate(&state, owner: owner)
        } else {
            state.queue += events(before: before, after: after, day: day, backfill: false, training: state.training)
        }
        store(state, owner)
        flushSoon()
    }

    func flushSoon() {
        Task { @MainActor in await self.flush() }
    }

    private enum Failure: Error { case retry, unauthorized, consent, rejected, changed, staleTraining(Int) }

    private func token(owner: ChatClient.Owner, refresh: Bool) async throws -> String {
        switch owner {
        case .member:
            var request = URLRequest(url: AppConfig.proxyBaseURL)
            try await NetworkSessionManager.shared.setAuthHeaders(for: &request, forceRefresh: refresh)
            guard ChatClient.currentOwner() == owner,
                  let header = request.value(forHTTPHeaderField: "Authorization"),
                  header.hasPrefix("Bearer ") else { throw Failure.retry }
            return String(header.dropFirst(7))
        case .guest(let device):
            if !refresh, let token = guestTokens[device] { return token }
            var request = URLRequest(url: AppConfig.proxyBaseURL.appendingPathComponent("mobile/practice/guest"))
            request.httpMethod = "POST"
            request.timeoutInterval = 20
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try JSONSerialization.data(withJSONObject: ["device_id": device])
            let (data, response) = try await URLSession.shared.data(for: request)
            guard (response as? HTTPURLResponse)?.statusCode == 200,
                  let object = try JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let token = object["token"] as? String else { throw Failure.retry }
            guestTokens[device] = token
            return token
        }
    }

    // Authorization may suspend long enough for a withdrawal or a new storage session.
    private static func mayPost(_ suffix: String, body: [String: Any], state: State) -> Bool {
        guard state.enabled, state.pendingDeletions.isEmpty,
              (body["training_revision"] as? Int) == state.revision,
              let id = body["consent_id"] as? String, id == state.consentID else { return false }
        switch suffix {
        case "consent": return state.consentDirty && (body["training"] as? Bool) == state.training
        case "events": return !state.consentDirty
        default: return false
        }
    }

    private func send(_ method: String, _ suffix: String, body: [String: Any],
                      owner: ChatClient.Owner, refresh: Bool = false) async throws -> [String: Any] {
        let auth = try await token(owner: owner, refresh: refresh)
        guard ChatClient.currentOwner() == owner else { throw Failure.retry }
        if method == "POST", !Self.mayPost(suffix, body: body, state: load(owner)) {
            throw Failure.changed
        }
        var url = AppConfig.proxyBaseURL.appendingPathComponent("mobile/practice")
        if !suffix.isEmpty { url = url.appendingPathComponent(suffix) }
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 20
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer " + auth, forHTTPHeaderField: "Authorization")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let status = (response as? HTTPURLResponse)?.statusCode else { throw Failure.retry }
        if status == 401 {
            if refresh { throw Failure.retry }
            return try await send(method, suffix, body: body, owner: owner, refresh: true)
        }
        if status == 409, suffix == "consent",
           let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           result["error"] as? String == "stale_training_consent" {
            guard let current = result["training_revision"] as? Int,
                  (0...Int(Int32.max)).contains(current) else { throw Failure.retry }
            throw Failure.staleTraining(current)
        }
        if status == 403 || status == 409 { throw Failure.consent }
        if status == 400 { throw Failure.rejected }
        guard (200..<300).contains(status) else { throw Failure.retry }
        return (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:]
    }

    private func hasWork(_ state: State) -> Bool {
        !state.pendingDeletions.isEmpty || (state.enabled && (state.consentDirty || !state.queue.isEmpty))
    }

    func flush() async {
        guard !flushing else { return }
        flushing = true
        defer { flushing = false }
        var resolvingConflict = false
        do {
            while let owner = ChatClient.currentOwner() {
                let state = load(owner)
                guard hasWork(state) else { break }
                if let deletion = state.pendingDeletions.first {
                    _ = try await send("DELETE", "", body: ["consent_id": deletion], owner: owner)
                    var latest = load(owner)
                    latest.pendingDeletions.removeAll { $0 == deletion }
                    store(latest, owner)
                    continue
                }
                guard let consent = state.consentID else { break }
                do {
                    if state.consentDirty {
                        let result = try await send("POST", "consent", body: [
                            "consent_id": consent, "sync": true, "training": state.training,
                            "training_revision": state.revision,
                            "policy_version": "practice-sync-v1"
                        ], owner: owner)
                        guard result["sync"] as? Bool == true,
                              let accepted = result["training_revision"] as? Int,
                              (state.revision...Int(Int32.max)).contains(accepted),
                              let allowed = result["training"] as? Bool, allowed == state.training,
                              !allowed || (state.revision > 0 && accepted == state.revision)
                        else { throw Failure.retry }
                        var latest = load(owner)
                        latest.acknowledge(state, revision: accepted, training: allowed)
                        store(latest, owner)
                        resolvingConflict = false
                        continue
                    }
                    let batch = Array(state.queue.prefix(25))
                    guard !batch.isEmpty else { break }
                    let response = try await send("POST", "events", body: [
                        "consent_id": consent, "training_revision": state.revision,
                        "events": batch.map { $0.json() }
                    ], owner: owner)
                    guard let accepted = response["accepted"] as? [String] else { throw Failure.retry }
                    let ids = Set(batch.map { $0.event_id }).intersection(Set(accepted))
                    guard !ids.isEmpty else { throw Failure.retry }
                    var latest = load(owner)
                    if latest.consentID == consent {
                        latest.queue.removeAll { ids.contains($0.event_id) }
                        store(latest, owner)
                    }
                } catch Failure.changed {
                    continue // Rebuild the request from current state, including pending deletion.
                } catch Failure.staleTraining(let current) {
                    var latest = load(owner)
                    latest.conflict(state, revision: current)
                    store(latest, owner)
                    // Retry OFF once. A repeated conflict uses normal backoff.
                    guard !resolvingConflict, current >= state.revision else { throw Failure.retry }
                    resolvingConflict = true
                } catch Failure.consent {
                    var latest = load(owner)
                    if latest.consentID == consent {
                        latest.enabled = false
                        latest.training = false
                        latest.trainingRevision = nil
                        latest.queue = []
                        latest.consentDirty = false
                        latest.consentID = nil
                        latest.migrated = false
                        store(latest, owner)
                    }
                }
            }
            failures = 0
            retry?.cancel()
            retry = nil
        } catch {
            failures += 1
            let seconds = min(300, 5 * (1 << min(failures - 1, 6)))
            retry?.cancel()
            retry = Task { @MainActor in
                try? await Task.sleep(nanoseconds: UInt64(seconds) * 1_000_000_000)
                guard !Task.isCancelled else { return }
                PracticeSync.shared.flushSoon()
            }
        }
    }
}



struct PracticeSyncSettings: View {
    @ObservedObject private var sync = PracticeSync.shared
    @ObservedObject private var account = AppState.shared

    static var sessionDisclosure: String {
        L10n.t6(
            ko: "서버 저장은 기본적으로 켜져 있습니다. 켜져 있으면 새 명상과 연습의 종류, 시작 시각, 소요 시간, 완료 여부, 신호 수와 처음 200개 신호의 반응 시간 및 미응답을 저장합니다.",
            ja: "サーバー保存の初期設定はオンです。オンの間は新しい瞑想やワークの種類、開始時刻、所要時間、完了の有無、合図の回数と最初の200回までの反応時間・未反応を保存します。",
            en: "Server storage is on by default. While on, it saves the type, start time, duration, completion status and cue count for new meditations and exercises, plus reaction times and missed cues for the first 200 cues.",
            es: "El guardado en el servidor está activado por defecto. Guarda el tipo, la hora de inicio, la duración, si terminaste y el número de señales de cada nueva meditación o ejercicio, con los tiempos de reacción y las señales sin respuesta de las primeras 200.",
            fr: "L’enregistrement sur le serveur est activé par défaut. Il conserve le type, l’heure de début, la durée, le statut de fin et le nombre de signaux de chaque nouvelle méditation ou exercice, ainsi que les temps de réaction et les signaux sans réponse pour les 200 premiers signaux.",
            de: "Die Serverspeicherung ist standardmäßig aktiv. Für neue Meditationen und Übungen speichert sie Art, Startzeit, Dauer, Abschluss und Anzahl der Signale. Für die ersten 200 Signale erfasst sie Reaktionszeiten und Signale ohne Reaktion.",
            ptBR: "O salvamento no servidor vem ativado por padrão. Para cada nova meditação ou exercício, ele registra o tipo, horário de início, duração, se houve conclusão e número de sinais. Para os primeiros 200 sinais, registra os tempos de reação e os sinais sem resposta.")
    }

    static var disclosure: String {
        Self.sessionDisclosure + " " + L10n.t6(
            ko: "이전 및 새 명상, 오계, 선행, 알아차림, 저녁 성찰 기록도 Anicca 서버에 저장합니다. 이 동기화에는 대화나 자유 입력이 포함되지 않습니다. 끄면 연결 시 서버의 실천 기록이 삭제됩니다. 기기 내 집계와 연습 결과를 포함한 제품 분석은 계속되며 연구 이용 동의는 바뀌지 않습니다.",
            ja: "瞑想・五戒・善行・気づき・夜の振り返りの過去と今後の記録もAniccaのサーバーに保存します。この同期に会話や自由記述は含みません。オフにすると、通信できる時にサーバー上の実践記録を削除します。端末内の集計とワークの反応を含む製品分析は続き、研究利用への同意は変わりません。",
            en: "Anicca also saves past and new records of meditation, precepts, good deeds, awareness and nightly reviews. This sync excludes chats and free text. Turning it off deletes these practice records from the server when online. On-device totals and product analytics, including exercise responses, continue. Your research consent is unchanged.",
            es: "Anicca también guarda registros anteriores y nuevos de meditación, preceptos, buenas acciones, atención y reflexión nocturna. Esta sincronización excluye chats y texto libre. Al desactivarla, los registros del servidor se borran cuando hay conexión. Siguen los totales locales y el análisis del producto, incluidas las respuestas a ejercicios. Tu consentimiento para investigación no cambia.",
            fr: "Anicca conserve aussi les anciens et nouveaux relevés de méditation, préceptes, bonnes actions, attention et bilan du soir. Cette synchronisation exclut les conversations et textes libres. Si vous la désactivez, les relevés du serveur sont supprimés dès la connexion. Les totaux locaux et l’analyse du produit, y compris les réactions aux exercices, continuent. Votre consentement à la recherche reste inchangé.",
            de: "Anicca speichert auch bisherige und neue Einträge zu Meditation, Übungsregeln, guten Taten, Achtsamkeit und Abendrückblick. Diese Synchronisierung enthält keine Chats oder Freitexte. Beim Ausschalten werden die Einträge online vom Server gelöscht. Lokale Zählungen und Produktanalysen einschließlich der Reaktionen bei Übungen laufen weiter. Deine Einwilligung zur Forschung bleibt unverändert.",
            ptBR: "A Anicca também salva registros anteriores e novos de meditação, preceitos, boas ações, atenção e reflexão noturna. Esta sincronização exclui conversas e texto livre. Ao desativar, os registros do servidor são excluídos quando houver conexão. Os totais locais e a análise do produto, incluindo as respostas aos exercícios, continuam. Seu consentimento para pesquisa não muda.")
    }

    static var syncTitle: String {
        L10n.t6(ko: "실천 기록을 서버에 저장", ja: "実践の記録をサーバーに保存", en: "Save practice records to server",
                es: "Guardar la práctica en el servidor", fr: "Enregistrer la pratique sur le serveur",
                de: "Praxisaufzeichnungen auf Server speichern", ptBR: "Salvar registros da prática no servidor")
    }

    static var trainingTitle: String {
        L10n.t6(ko: "모델 학습에 사용 허용", ja: "モデルの学習にも使う", en: "Allow use for model training",
                es: "Permitir el uso para entrenar modelos", fr: "Autoriser l'entraînement des modèles",
                de: "Für Modelltraining verwenden", ptBR: "Permitir uso no treinamento de modelos")
    }

    var body: some View {
        VStack(alignment: .leading, spacing: AstryxTokens.space.s3) {
            Toggle(Self.syncTitle, isOn: Binding(get: { sync.enabled }, set: { sync.setEnabled($0) }))
                .accessibilityIdentifier("v13-practice-sync")
            Text(Self.disclosure)
                .font(.footnote)
                .foregroundStyle(AstryxTokens.color.textSecondary)
                .fixedSize(horizontal: false, vertical: true)
            Toggle(Self.trainingTitle, isOn: Binding(get: { sync.training }, set: { sync.setTraining($0) }))
                .disabled(!sync.enabled)
                .accessibilityIdentifier("v13-practice-training")
            Text(L10n.t6(
                ko: "선택 사항이며 기본값은 꺼짐입니다. 저장된 실천 기록은 동의한 범위에서만 모델 학습에 사용합니다. 끄면 이후 학습에서 제외됩니다.",
                ja: "任意で、初期設定はオフです。保存した実践記録のうち、同意した範囲だけをモデルの学習に使います。オフにすると以後の学習から外します。",
                en: "Optional and off by default. Only saved practice records covered by your consent may be used for model training. Turning this off excludes them from future training.",
                es: "Opcional y desactivado por defecto. Solo se pueden usar los registros guardados que cubre tu consentimiento. Al desactivarlo, se excluyen de futuros entrenamientos.",
                fr: "Facultatif et désactivé par défaut. Seuls les relevés enregistrés couverts par votre consentement peuvent servir à l’entraînement. Désactivez cette option pour les exclure des entraînements futurs.",
                de: "Freiwillig und standardmäßig aus. Nur gespeicherte Einträge, für die du eingewilligt hast, dürfen zum Training verwendet werden. Beim Ausschalten werden sie von künftigem Training ausgeschlossen.",
                ptBR: "Opcional e desativado por padrão. Só os registros salvos cobertos pelo seu consentimento podem ser usados no treinamento. Ao desativar, eles ficam fora de treinamentos futuros."))
                .font(.footnote)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(.vertical, AstryxTokens.space.s2)
    }
}

struct PracticeSyncPrompt: ViewModifier {
    @ObservedObject private var account = AppState.shared

    func body(content: Content) -> some View {
        content
            .onReceive(account.$authStatus) { _ in
                Task { @MainActor in PracticeSync.shared.start() }
            }
    }
}
