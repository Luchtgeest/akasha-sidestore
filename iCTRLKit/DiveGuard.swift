// Modified for personal use, 2026-12-30
import Foundation

enum TailnetGate {
    static func isTailnet(_ a: [UInt8]) -> Bool {
        if a.count == 4 { return a[0] == 100 && a[1] & 0xC0 == 64 }
        return a.count == 16 && Array(a[0..<6]) == [0xfd, 0x7a, 0x11, 0x5c, 0xa1, 0xe0]
    }

    static func admits(peer: [UInt8]?, local: [UInt8]?, own: [[UInt8]]) -> Bool {
        guard let peer, let local, isTailnet(peer), own.contains(local) else { return false }
        return !own.contains(peer)
    }

    static func ownAddresses() -> [[UInt8]] {
        var head: UnsafeMutablePointer<ifaddrs>?
        guard getifaddrs(&head) == 0, let first = head else { return [] }
        defer { freeifaddrs(head) }
        var found: [[UInt8]] = []
        for ptr in sequence(first: first, next: { $0.pointee.ifa_next }) {
            guard String(cString: ptr.pointee.ifa_name).hasPrefix("utun"),
                  let sa = ptr.pointee.ifa_addr else { continue }
            var a: [UInt8] = []
            if sa.pointee.sa_family == sa_family_t(AF_INET) {
                sa.withMemoryRebound(to: sockaddr_in.self, capacity: 1) { p in
                    a = withUnsafeBytes(of: p.pointee.sin_addr) { Array($0) }
                }
            } else if sa.pointee.sa_family == sa_family_t(AF_INET6) {
                sa.withMemoryRebound(to: sockaddr_in6.self, capacity: 1) { p in
                    a = withUnsafeBytes(of: p.pointee.sin6_addr) { Array($0) }
                }
            }
            if isTailnet(a) { found.append(a) }
        }
        return found
    }
}

final class ActionSwitch {
    static let shared = ActionSwitch()
    private let lock = NSLock()
    /// Kept until the owner turns it off on the phone; `keep` is called only from there (or to turn it off).
    private static let key = "diveActionsOn"
    private var on = UserDefaults.standard.bool(forKey: key)
    func keep(_ value: Bool) { UserDefaults.standard.set(value, forKey: Self.key); set(value) }

    var allowed: Bool { lock.lock(); defer { lock.unlock() }; return on }
    func set(_ value: Bool) { lock.lock(); on = value; lock.unlock() }

    static let readMethods: Set<String> = [
        "config", "device_info", "is_locked", "wait", "reset", "logs", "recent_logs",
        "page_source", "view_tree", "ui_tree", "find_element", "screen_text", "ocr", "screenshot",
        "list_apps", "installed_apps", "resolve_app", "search_app", "search_apps",
    ]
    private static let narrowingConfig: Set<String> = ["stop_server", "clear_sessions", "revoke_session_id",
                                                      "intro_name", "intro_set", "intro_own",      // words on the start screen, nothing else
                                                      "known_apps"]      // names to recognise the app in front by, opens nothing

    static func isAction(_ method: String) -> Bool { !readMethods.contains(method) }

    func refusal(method: String, params: [String: JSONValue]?) -> JSONRPCError? {
        if method == "config" {
            for (key, value) in params ?? [:] where key != "_peer_source" && !Self.narrowingConfig.contains(key) {
                if key == "allow_remote_access" || key == "allow_actions", value == .bool(false) { continue }
                return JSONRPCError(code: -32025, message: "config \(key): only the phone can change this", data: nil)
            }
            return nil
        }
        guard Self.isAction(method), !allowed else { return nil }
        return JSONRPCError(code: -32020, message: "\(method) not done: the runner is read-only. Turn actions on from its notification on the phone.", data: nil)
    }
}

final class CallLedger {
    static let shared = CallLedger()

    enum Verdict {
        case run(ticket: String?)
        case answer([String: JSONValue]?, JSONRPCError?)
    }

    private struct Entry {
        let method: String
        let params: [String: JSONValue]
        var result: [String: JSONValue]?
        var error: JSONRPCError?
        var finished = false
    }

    let boot: String
    private let keep: Int
    private let lock = NSLock()
    private var entries: [String: Entry] = [:]
    private var order: [String] = []
    private var highest: [String: Int] = [:]

    init(boot: String = String(UUID().uuidString.prefix(8)).lowercased(), keep: Int = 64) {
        self.boot = boot
        self.keep = keep
    }

    func admit(method: String, params: [String: JSONValue]?, token: String) -> Verdict {
        guard ActionSwitch.isAction(method) else { return .run(ticket: nil) }
        let p = params ?? [:]
        guard let no = p["call_no"]?.intValue, let theirs = p["call_boot"]?.stringValue else {
            return refuse(-32021, "\(method) not done: call_no and call_boot are required")
        }
        guard theirs == boot else {
            return refuse(-32022, "\(method) not done: the runner restarted since call_boot was read. Read the screen again first.")
        }
        lock.lock(); defer { lock.unlock() }
        let ticket = "\(token):\(no)"
        if let e = entries[ticket] {
            guard e.method == method, e.params == p else {
                return refuse(-32024, "\(method) not done: call_no \(no) was already used for another call")
            }
            guard e.finished else {
                return refuse(-32023, "call_no \(no) (\(method)) is still running. Ask again with the same number.")
            }
            var r = e.result
            r?["replayed"] = .bool(true)
            let old = e.error.map {
                JSONRPCError(code: $0.code, message: $0.message, data: ($0.data ?? [:]).merging(["replayed": .bool(true)]) { $1 })
            }
            return .answer(r, old)
        }
        if let top = highest[token], no <= top {
            return refuse(-32024, "\(method) not done: call_no \(no) is older than \(top)", last: top)
        }
        highest[token] = no
        entries[ticket] = Entry(method: method, params: p)
        order.append(ticket)
        while order.count > keep, let i = order.firstIndex(where: { entries[$0]?.finished == true }) {
            entries.removeValue(forKey: order.remove(at: i))
        }
        return .run(ticket: ticket)
    }

    func finish(_ ticket: String?, _ result: [String: JSONValue]?, _ error: JSONRPCError?) {
        guard let ticket else { return }
        lock.lock(); defer { lock.unlock() }
        entries[ticket]?.result = result
        entries[ticket]?.error = error
        entries[ticket]?.finished = true
    }

    private func refuse(_ code: Int, _ message: String, last: Int? = nil) -> Verdict {
        var data: [String: JSONValue] = ["call_boot": .string(boot)]
        if let last { data["call_last"] = .int(last) }
        return .answer(nil, JSONRPCError(code: code, message: message, data: data))
    }
}
