import Foundation

/// A habit inferred by the Manager model from the person's conversation, voice or interview data.
/// The app never lets the person type a habit or goal in the menu: the server infers it and
/// stores it in the twin ontology; the UI only shows the inferred result for confirmation.
struct InferredHabit: Codable, Equatable, Identifiable {
    let id: String
    let label: String
    let detail: String?
    let confidence: Double?
    let source: String?
    let inferredAt: String?
    let locale: String?
    let model: String?

    enum CodingKeys: String, CodingKey {
        case id, label, detail, confidence, source, locale, model
        case inferredAt = "inferred_at"
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        label = try c.decode(String.self, forKey: .label)
        detail = try c.decodeIfPresent(String.self, forKey: .detail)
        confidence = try c.decodeIfPresent(Double.self, forKey: .confidence)
        source = try c.decodeIfPresent(String.self, forKey: .source)
        inferredAt = try c.decodeIfPresent(String.self, forKey: .inferredAt)
        locale = try c.decodeIfPresent(String.self, forKey: .locale)
        model = try c.decodeIfPresent(String.self, forKey: .model)
    }
}

enum HabitOntologyCoding {
    static func decodeHabits(from object: [String: Any]) -> [InferredHabit]? {
        guard let arr = object["habits"] as? [[String: Any]],
              let payload = try? JSONSerialization.data(withJSONObject: arr) else { return nil }
        return try? JSONDecoder().decode([InferredHabit].self, from: payload)
    }
}
