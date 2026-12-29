"""Personal patch for SideStore: official source + official SideSign PR 14 (sign-in) + HealthKit for free accounts
+ a refresh split into two Shortcuts actions.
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
# 3. Split refresh: one Shortcuts action downloads the profiles, a second one installs them.
# The shortcut turns cellular data off in between, so SideStore never has to open the Shortcuts app.
r("SideStore/Core/Operations/RefreshGroup.swift", "    var isCellularRefreshGroup: Bool = false\n",
"""    var isCellularRefreshGroup: Bool = false
    var defersInjection: Bool = false // Split refresh: leave the profiles in sharedContext.pendingProfiles.
""")
P = "SideStore/Core/Operations/PipelineRunner.swift"
r(P, "            try await ensureMinimuxerReady()\n",
"""            if !group.defersInjection { // Downloading needs no device connection.
                try await ensureMinimuxerReady()
            }
""")
r(P, "let isCellularRefreshGroup = (operationsCount >= 2 && CellularRefreshManager.shared.isCellularMode)\n",
     "let isCellularRefreshGroup = group.defersInjection || (operationsCount >= 2 && CellularRefreshManager.shared.isCellularMode)\n")
r(P, "        if isCellularRefreshGroup && operationsCount >= 2 && ", "        if !group.defersInjection && isCellularRefreshGroup && operationsCount >= 2 && ")
B = "SideStore/Core/Operations/StandaloneOperations/BackgroundRefreshAppsOperation.swift"
r(B, "    var ignoresServerNotFoundError: Bool = true\n",
"""    var ignoresServerNotFoundError: Bool = true
    
    // Split refresh: collect the profiles instead of installing them. The caller records the result.
    var defersInjection: Bool = false
    private(set) var deferredBatches: [PendingProfileBatch] = []
""")
r(B, "            let group = AppManager.shared.refresh(apps, presentingViewController: nil)\n",
"""            let refreshGroup = RefreshGroup(dbContext: DatabaseManager.shared.persistentContainer.newBackgroundContext())
            refreshGroup.defersInjection = self.defersInjection
            let group = AppManager.shared.refresh(apps, presentingViewController: nil, group: refreshGroup)
""")
r(B, "                self.setProgress(100)\n                continuation.resume(returning: results)\n",
"""                self.setProgress(100)
                if self.defersInjection {
                    self.deferredBatches = Array(group.sharedContext.pendingProfiles.values)
                }
                continuation.resume(returning: results)
""")
D = "    private func scheduleFinishedRefreshingNotification(for result: Result<[String: Result<InstalledApp, Error>], Error>, delay: TimeInterval = 5) {\n"
r(B, D, D + "        guard !self.defersInjection else { return }\n        \n")
I = "AltStore/Intents/App Intents/RefreshAllAppsIntent.swift"
r(I, "import AppIntents\n", "import AppIntents\nimport CoreData\nimport Minimuxer\nimport SideSign\n")
A = "@available(iOS 17.0, tvOS 17.0, *)\nprivate extension RefreshAllAppsIntent\n"
r(I, A, """// Split refresh. Both actions answer with text and never throw:
// a failed action stops the shortcut, which would leave cellular data off.
@available(iOS 17.0, tvOS 17.0, *)
struct PrepareRefreshIntent: AppIntent, ProgressReportingIntent, ForegroundContinuableIntent
{
    static var title: LocalizedStringResource = "갱신 1 · 받아 두기"
    static var description = IntentDescription("모든 앱의 서명 자료를 받아 두기만 합니다. 셀룰러 데이터를 끄기 전에 놓습니다.")
    
    init()
    {
        self.progress.completedUnitCount = 0
        self.progress.totalUnitCount = 1
    }
    
    func perform() async throws -> some IntentResult & ReturnsValue<String>
    {
        await SplitRefresh.shared.store(nil)
        
        let progress = self.progress
        var prepared = SplitRefresh.Prepared(report: .init(reason: "취소됨"))
        
        // Same limit as Refresh All Apps: ask to continue in the foreground at ~27 seconds.
        for await event in SplitRefresh.events(after: 27, work: { await SplitRefresh.prepare(progress: progress) })
        {
            if let event
            {
                prepared = event
                break
            }
            
            do
            {
                try await self.requestToContinueInForeground()
            }
            catch
            {
                prepared = SplitRefresh.Prepared(report: .init(reason: "시간이 오래 걸려 멈춤"))
                break
            }
        }
        
        await SplitRefresh.shared.store(prepared)
        
        let answer = prepared.report.text(success: "받아 둠", partial: "일부만 받아 둠", failure: "받지 못함")
        if prepared.batches.isEmpty
        {
            await SplitRefresh.record(answer, isSuccess: false)
        }
        return .result(value: answer)
    }
}

@available(iOS 17.0, tvOS 17.0, *)
struct InstallRefreshIntent: AppIntent
{
    static var title: LocalizedStringResource = "갱신 2 · 넣기"
    static var description = IntentDescription("받아 둔 서명 자료를 넣습니다. 셀룰러 데이터를 끈 뒤, 다시 켜기 전에 놓습니다.")
    
    func perform() async throws -> some IntentResult & ReturnsValue<String>
    {
        // iOS stops a background action at ~30 seconds, so always answer before that, even if the connection is stuck.
        var report = SplitRefresh.Report(reason: "25초 안에 끝나지 않음")
        for await event in SplitRefresh.events(after: 25, work: { await SplitRefresh.install() })
        {
            if let event { report = event }
            break
        }
        
        let answer = report.text(success: "갱신 완료", partial: "일부만 갱신", failure: "넣지 못함")
        if !report.isRecorded
        {
            await SplitRefresh.record(answer, isSuccess: report.reason == nil)
        }
        if report.done > 0
        {
            Task { await SplitRefresh.updateExpirationNotices() }
        }
        return .result(value: answer)
    }
}

@available(iOS 17.0, tvOS 17.0, *)
private actor SplitRefresh
{
    struct Batch: @unchecked Sendable
    {
        let bundleID: String
        let profiles: [Data]
        let objectID: NSManagedObjectID?
        let certificateStatus: CertificateStatus?
    }
    
    struct Report: Sendable
    {
        var done = 0
        var failed = 0
        var reason: String? // nil if everything worked
        var isRecorded = false
        
        func text(success: String, partial: String, failure: String) -> String
        {
            guard let reason else { return "\\(success) \\(self.done)개" }
            return self.done > 0 ? "\\(partial) \\(self.done)개, 실패 \\(self.failed)개: \\(reason)" : "\\(failure): \\(reason)"
        }
    }
    
    struct Prepared: Sendable
    {
        var batches: [Batch] = []
        var report: Report
        let date = Date()
    }
    
    static let shared = SplitRefresh()
    
    private var prepared: Prepared?
    
    func store(_ prepared: Prepared?)
    {
        self.prepared = prepared
    }
    
    func take() -> Prepared?
    {
        defer { self.prepared = nil }
        return self.prepared
    }
}

@available(iOS 17.0, tvOS 17.0, *)
private extension SplitRefresh
{
    // Emits the result of `work`, and nil once `seconds` have passed. The reader never waits for stuck work.
    static func events<T: Sendable>(after seconds: Double, work: @escaping @Sendable () async -> T) -> AsyncStream<T?>
    {
        return AsyncStream { continuation in
            Task {
                let result = await work()
                continuation.yield(result)
            }
            Task {
                try? await Task.sleep(for: .seconds(seconds))
                continuation.yield(nil)
            }
        }
    }
    
    static func prepare(progress: Progress) async -> Prepared
    {
        do
        {
            try await DatabaseManager.shared.start()
            
            let context = DatabaseManager.shared.persistentContainer.newBackgroundContext()
            defer { withExtendedLifetime(context) {} }
            let installedApps = await context.perform { InstalledApp.fetchAppsForRefreshingAll(in: context) }
            
            // Same as AppManager.backgroundRefresh(), but without installing.
            let operationContext = StandaloneOperationContext(steps: .backgroundRefreshApps,
                                                              dbBackgroundContext: DatabaseManager.shared.persistentContainer.newBackgroundContext())
            let operation = try BackgroundRefreshAppsOperation(installedApps: installedApps, context: operationContext)
            operation.presentsFinishedNotification = false
            operation.defersInjection = true
            progress.addChild(operation.progress, withPendingUnitCount: 1)
            
            let results = try await operation.execute()
            let batches = operation.deferredBatches.map {
                Batch(bundleID: $0.bundleID, profiles: $0.profiles, objectID: $0.app?.objectID, certificateStatus: $0.certStatus)
            }
            
            let bundleIDs = Set(batches.map { $0.bundleID })
            var report = Report(done: batches.count)
            for (bundleID, result) in results where !bundleIDs.contains(bundleID)
            {
                guard case .failure(let error) = result else { continue }
                report.failed += 1
                report.reason = report.reason ?? self.reason(for: error)
            }
            if batches.isEmpty && report.reason == nil
            {
                report.reason = "받을 앱이 없음"
            }
            return Prepared(batches: batches, report: report)
        }
        catch OperationError.noInstalledApps
        {
            return Prepared(report: Report(reason: "갱신할 앱이 없음"))
        }
        catch
        {
            return Prepared(report: Report(reason: self.reason(for: error)))
        }
    }
    
    static func install() async -> Report
    {
        guard let prepared = await SplitRefresh.shared.take() else {
            try? await DatabaseManager.shared.start() // The app was relaunched, and the result still has to be recorded.
            return Report(reason: "받아 둔 것이 없음")
        }
        guard !prepared.batches.isEmpty else {
            var report = prepared.report
            report.isRecorded = true
            return report
        }
        guard Date().timeIntervalSince(prepared.date) < 10 * 60 else {
            return Report(reason: "받아 둔 지 10분이 지나 버림")
        }
        
        var report = Report(failed: prepared.report.failed + prepared.batches.count, reason: prepared.report.reason)
        let connectionProblem = await self.waitForDevice(seconds: 10)
        
        for batch in prepared.batches
        {
            do
            {
                for profile in batch.profiles
                {
                    try await installProvisioningProfiles(profile)
                }
                report.done += 1
                report.failed -= 1
                await self.updateDatabase(for: batch)
            }
            catch
            {
                debugLog("[SplitRefresh] Failed to install profiles for \\(batch.bundleID): \\(error)")
                report.reason = connectionProblem ?? self.reason(for: error)
                if connectionProblem != nil { break } // The others would fail the same way.
            }
        }
        return report
    }
    
    // Returns nil once the device answers, or why it does not.
    static func waitForDevice(seconds: TimeInterval) async -> String?
    {
        let deadline = Date().addingTimeInterval(seconds)
        var problem = "연결이 준비되지 않음"
        repeat
        {
            await minimuxer.network.refreshEndpoint()
            switch await minimuxer.core.isReady(withNetworkCheck: false)
            {
            case .success(true): return nil
            case .success(false): break
            case .failure(let error): problem = self.reason(for: error)
            }
            try? await Task.sleep(for: .milliseconds(200))
        }
        while Date() < deadline
        return problem
    }
    
    static func updateDatabase(for batch: Batch) async
    {
        guard let objectID = batch.objectID else { return }
        let profiles = batch.profiles.compactMap { try? ALTProvisioningProfile(data: $0) }
        
        let context = DatabaseManager.shared.persistentContainer.newBackgroundContext()
        await context.perform {
            do
            {
                guard let installedApp = try context.existingObject(with: objectID) as? InstalledApp else { return }
                if let profile = profiles.first(where: { $0.bundleIdentifier == installedApp.resignedBundleIdentifier }) ?? profiles.first
                {
                    installedApp.update(provisioningProfile: profile)
                }
                for appExtension in installedApp.appExtensions
                {
                    guard let profile = profiles.first(where: { $0.bundleIdentifier == appExtension.resignedBundleIdentifier }) else { continue }
                    appExtension.update(provisioningProfile: profile)
                }
                if let certificateStatus = batch.certificateStatus
                {
                    installedApp.certificateStatus = certificateStatus
                }
                try context.save()
            }
            catch
            {
                debugLog("[SplitRefresh] Failed to update \\(batch.bundleID): \\(error)")
            }
        }
    }
    
    // Settings > Advanced > View Refresh Attempts
    static func record(_ text: String, isSuccess: Bool) async
    {
        guard DatabaseManager.shared.isStarted else { return }
        
        let context = DatabaseManager.shared.persistentContainer.newBackgroundContext()
        await context.perform {
            let result: Result<[String: Result<InstalledApp, Error>], Error>
            if isSuccess
            {
                result = .success([:])
            }
            else
            {
                result = .failure(NSError(domain: "SplitRefresh", code: 1, userInfo: [NSLocalizedDescriptionKey: text]))
            }
            _ = RefreshAttempt(identifier: UUID().uuidString, result: result, context: context)
            
            do { try context.save() }
            catch { debugLog("[SplitRefresh] Failed to save refresh attempt: \\(error)") }
        }
    }
    
    // The download step scheduled the expiration warning and widgets with the old date.
    static func updateExpirationNotices() async
    {
        let context = DatabaseManager.shared.persistentContainer.newBackgroundContext()
        if let sideStore = await context.perform({ InstalledApp.fetchAltStore(in: context) })
        {
            do
            {
                let operationContext = StandaloneOperationContext(steps: .scheduleExpirationWarningNotification, dbBackgroundContext: context)
                let operation = try ScheduleExpirationWarningNotificationOperation(installedApp: sideStore, context: operationContext)
                _ = try await operation.execute()
            }
            catch
            {
                debugLog("[SplitRefresh] Failed to schedule expiration warning: \\(error)")
            }
        }
        await WidgetDataManager.publishCurrentInstalledApps(in: context)
    }
    
    static func reason(for error: Error) -> String
    {
        let text = (error as? MinimuxerError)?.asOperationError.localizedDescription ?? error.localizedDescription
        return String(text.split(whereSeparator: { $0.isNewline }).joined(separator: " ").prefix(120))
    }
}

""" + A)
print("all 18 edits applied")
