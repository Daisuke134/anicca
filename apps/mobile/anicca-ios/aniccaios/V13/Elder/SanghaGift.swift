import Foundation

/// Sangha Gift の紹介コードとリンク。コードはこの端末で作る無作為な文字列だけで、
/// 名前・連絡先・答えは含めない。紹介リンクは既存の /go/anicca を通り、App Store の ct にコードを残す。
struct SanghaGiftLink: Equatable {
    let code: String
    /// scheme = anicca://gift, link = https://aniccaai.com/gift, go = https://aniccaai.com/go/anicca?ct=gift_...
    let source: String
}

enum SanghaGift {
    static let codeKey = "v13.sanghaGift.code"
    static let pendingJoinCode = "v13.sanghaGift.pending"
    static let pendingJoinAt = "v13.sanghaGift.pendingAt"
    private static let joinedFlag = "v13.sanghaGift.joined"
    static let pendingLifetime: TimeInterval = 14 * 24 * 60 * 60
    static let codeLength = 10
    static let minCodeLength = 6
    static let maxCodeLength = 20
    static let ctPrefix = "gift_"
    private static let alphabet = Array("ABCDEFGHJKMNPQRSTUVWXYZ23456789")
    private static let hosts: Set<String> = ["aniccaai.com", "www.aniccaai.com"]

    private static func issuedFormat(_ code: String) -> Bool {
        code.count == codeLength && code.allSatisfy { alphabet.contains($0) }
    }

    /// 紹介コードとして使える形にそろえる。英数字だけ、6〜20文字。
    static func normalize(_ raw: String) -> String? {
        let code = raw.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        guard (minCodeLength...maxCodeLength).contains(code.count),
              code.unicodeScalars.allSatisfy({ scalar in
                  (48...57).contains(scalar.value) || (65...90).contains(scalar.value)
              }) else { return nil }
        return code
    }

    /// この端末の紹介コード。無ければ作り、保存する。コードは一度作ったら変えない。
    static func currentCode(defaults: UserDefaults = .standard) -> String {
        if let saved = defaults.string(forKey: codeKey), let code = normalize(saved), issuedFormat(code) { return code }
        let code = freshCode()
        defaults.set(code, forKey: codeKey)
        return code
    }

    static func freshCode() -> String {
        String((0..<codeLength).map { _ in alphabet.randomElement()! })
    }

    /// App Store への入口。インストールしてもアプリにはコードが渡らない。
    static func shareLink(code: String) -> URL? {
        guard let code = normalize(code) else { return nil }
        var components = URLComponents()
        components.scheme = "https"
        components.host = "aniccaai.com"
        components.path = "/go/anicca"
        components.queryItems = [URLQueryItem(name: "ct", value: ctPrefix + code)]
        return components.url
    }

    /// アプリを直接開くディープリンク。
    static func deepLink(code: String) -> URL? {
        guard let code = normalize(code) else { return nil }
        var components = URLComponents()
        components.scheme = "anicca"
        components.host = "gift"
        components.queryItems = [URLQueryItem(name: "ref", value: code)]
        return components.url
    }

    /// 紹介リンクを読む。anicca://gift?ref=CODE、https://aniccaai.com/gift?ref=CODE、
    /// https://aniccaai.com/go/anicca?ct=gift_CODE の3つだけを受け付ける。
    static func parse(_ url: URL) -> SanghaGiftLink? {
        guard let components = URLComponents(url: url, resolvingAgainstBaseURL: false),
              let scheme = components.scheme?.lowercased(),
              let host = components.host?.lowercased() else { return nil }
        let query = Dictionary((components.queryItems ?? []).map {
            ($0.name.lowercased(), $0.value ?? "")
        }, uniquingKeysWith: { first, _ in first })
        let path = components.path.lowercased()

        if scheme == "anicca" {
            guard host == "gift" else { return nil }
            let firstPath = path.split(separator: "/").first.map(String.init) ?? ""
            guard let code = normalize(query["ref"] ?? query["code"] ?? firstPath) else { return nil }
            return SanghaGiftLink(code: code, source: "scheme")
        }
        guard scheme == "https", hosts.contains(host) else { return nil }
        if path == "/gift" || path == "/gift/" {
            guard let code = normalize(query["ref"] ?? query["code"] ?? "") else { return nil }
            return SanghaGiftLink(code: code, source: "link")
        }
        if path == "/go/anicca" {
            let ct = query["ct"] ?? ""
            guard ct.lowercased().hasPrefix(ctPrefix) else { return nil }
            let raw = String(ct.dropFirst(ctPrefix.count))
            guard let code = normalize(raw) else { return nil }
            return SanghaGiftLink(code: code, source: "go")
        }
        if path.hasPrefix("/gift/") {
            let raw = String(path.dropFirst("/gift/".count))
            guard let code = normalize(raw) else { return nil }
            return SanghaGiftLink(code: code, source: "link")
        }
        return nil
    }

    static func rememberPending(_ link: SanghaGiftLink, defaults: UserDefaults = .standard, now: Date = Date()) {
        defaults.set(link.code, forKey: pendingJoinCode)
        defaults.set(now.timeIntervalSince1970, forKey: pendingJoinAt)
    }

    /// 招待リンクから来た人が最初の一分を終えたら、1回だけ joined を数える。期限切れ・壊れた値は消すだけ。
    static func takePendingJoin(defaults: UserDefaults = .standard, now: Date = Date()) -> String? {
        guard let stored = defaults.string(forKey: pendingJoinCode),
              let opened = defaults.object(forKey: pendingJoinAt) as? Double else { return nil }
        defaults.removeObject(forKey: pendingJoinCode)
        defaults.removeObject(forKey: pendingJoinAt)
        guard let code = normalize(stored) else { return nil }
        let age = now.timeIntervalSince1970 - opened
        guard age >= 0, age <= pendingLifetime else { return nil }
        return code
    }

    /// 受け取りは共有文のアプリ用URLに限る。水がめを開くことと新規の帰属は別々に扱う。
    @MainActor @discardableResult
    static func handle(_ url: URL, onboarding: Bool, defaults: UserDefaults = .standard, now: Date = Date()) -> Bool {
        guard let link = parse(url), issuedFormat(link.code),
              url.absoluteString == deepLink(code: link.code)?.absoluteString,
              link.code != defaults.string(forKey: codeKey) else { return false }
        guard onboarding, !defaults.bool(forKey: joinedFlag) else { return true }
        if let stored = defaults.string(forKey: pendingJoinCode), issuedFormat(stored),
           let opened = defaults.object(forKey: pendingJoinAt) as? Double,
           now.timeIntervalSince1970 - opened <= pendingLifetime {
            return true
        }
        rememberPending(link, defaults: defaults, now: now)
        V13Analytics.sanghaGiftOpened(link.code, source: link.source)
        return true
    }

    @MainActor @discardableResult
    static func consumePendingJoin(defaults: UserDefaults = .standard, now: Date = Date()) -> Bool {
        guard let code = takePendingJoin(defaults: defaults, now: now),
              issuedFormat(code), code != defaults.string(forKey: codeKey),
              !defaults.bool(forKey: joinedFlag) else { return false }
        defaults.set(true, forKey: joinedFlag)
        V13Analytics.sanghaGiftJoined(code)
        return true
    }
}
