"""Personal patch for SideStore: official source + official SideSign PR 14 (sign-in) + HealthKit for free accounts.
Usage: patch.py <SideStore root>. Base: SideStore a6cb0e7, SideSign 8f21547. Stops unless every spot matches exactly once."""
import sys, pathlib
R = pathlib.Path(sys.argv[1])
def r(p, a, b):
    f = R / p; s = f.read_text(encoding="utf-8"); assert s.count(a) == 1, f"{p}: {s.count(a)} matches, {a[:70]!r}"; f.write_text(s.replace(a, b), encoding="utf-8")
# 1. HealthKit: Apple allows it for free accounts (supported capabilities table). Same id as fastlane app_service.rb
F = "Dependencies/SideSign/Sources/Models/Feature.swift"; E = "Dependencies/SideSign/Sources/Models/Entitlement.swift"
r(F, "        case .appGroups:                       self = .appGroups\n", "        case .appGroups:                       self = .appGroups\n        case .healthKit:                       self = .healthKit\n")
r(F, '    static let appGroups: Feature                       = "APG3427HIY"\n', '    static let appGroups: Feature                       = "APG3427HIY"\n    static let healthKit: Feature                       = "HK421J6T7P"\n')
r(F, "    static let freeFeatures: Set<Feature> = [\n        .appGroups,\n", "    static let freeFeatures: Set<Feature> = [\n        .appGroups,\n        .healthKit,\n")
r(F, "    static let paidFeatures: Set<Feature> = [\n        .appGroups,\n", "    static let paidFeatures: Set<Feature> = [\n        .appGroups,\n        .healthKit,\n")
r(E, "    static let freeEntitlements: Set<Entitlement> = [\n        .appGroups,\n", "    static let freeEntitlements: Set<Entitlement> = [\n        .appGroups,\n        .healthKit,\n")
# 2. Sign-in: on -29004 try again with a new device identity, 3 tries at most. Idea: Project516, GordonFreem3n
r("SideStore/Core/Anisette/AnisetteConfigManager.swift", "    private nonisolated var configFileURL: URL {\n",
"""    public nonisolated func resetIdentity() {
        anisetteAdiBlob = nil
        anisetteIdentifier = nil
        SideSign.AnisetteDataManager.shared.clearCache()
    }

    private nonisolated var configFileURL: URL {
""")
S = "SideStore/Core/Operations/StandaloneOperations/SignInOperation.swift"
r(S, "try await self.signIn(appleID: appleID, password: password)\n", "try await self.signInWithRetry(appleID: appleID, password: password)\n")
r(S, "    private func signIn(appleID: String, password: String) async throws -> (ALTAccount, ALTAppleAPISession) {\n",
"""    private func signInWithRetry(appleID: String, password: String) async throws -> (ALTAccount, ALTAppleAPISession) {
        for attempt in 1..<3 {
            do {
                return try await self.signIn(appleID: appleID, password: password)
            } catch ALTServerError.underlyingError(code: -29004, message: _) {
                if self.isCancelled { throw OperationError.cancelled }
                self.debugLog("[SignInOperation] identity rejected (\\(attempt)), retrying with a new one")
                AnisetteConfigManager.shared.resetIdentity()
                try await Task.sleep(nanoseconds: 5_000_000_000)
            }
        }
        return try await self.signIn(appleID: appleID, password: password)
    }

    private func signIn(appleID: String, password: String) async throws -> (ALTAccount, ALTAppleAPISession) {
""")
print("all 8 edits applied")
