"""SideStore Personal V1.2. Modified for personal use, 2026-12-30. Usage: patch.py <SideStore root>"""
import sys, pathlib
R = pathlib.Path(sys.argv[1])
def r(p, a, b):
    f = R / p; s = f.read_text(encoding="utf-8"); assert s.count(a) == 1, f"{p}: {s.count(a)} matches, {a[:70]!r}"; f.write_text(s.replace(a, b), encoding="utf-8")
# Credits: Project516, GordonFreem3n
F = "Dependencies/SideSign/Sources/Models/Feature.swift"; E = "Dependencies/SideSign/Sources/Models/Entitlement.swift"
r(F, "        case .appGroups:                       self = .appGroups\n", "        case .appGroups:                       self = .appGroups\n        case .healthKit:                       self = .healthKit\n")
r(F, '    static let appGroups: Feature                       = "APG3427HIY"\n', '    static let appGroups: Feature                       = "APG3427HIY"\n    static let healthKit: Feature                       = "HK421J6T7P"\n')
r(F, "    static let freeFeatures: Set<Feature> = [\n        .appGroups,\n", "    static let freeFeatures: Set<Feature> = [\n        .appGroups,\n        .healthKit,\n")
r(F, "    static let paidFeatures: Set<Feature> = [\n        .appGroups,\n", "    static let paidFeatures: Set<Feature> = [\n        .appGroups,\n        .healthKit,\n")
r(E, "    static let freeEntitlements: Set<Entitlement> = [\n        .appGroups,\n", "    static let freeEntitlements: Set<Entitlement> = [\n        .appGroups,\n        .healthKit,\n")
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
r("SideStore/Core/Operations/RefreshGroup.swift", "    var isCellularRefreshGroup: Bool = false\n",
"""    var isCellularRefreshGroup: Bool = false
    var defersInjection: Bool = false
""")
P = "SideStore/Core/Operations/PipelineRunner.swift"
r(P, "            try await ensureMinimuxerReady()\n",
"""            if !group.defersInjection {
                try await ensureMinimuxerReady()
            }
""")
r(P, "let isCellularRefreshGroup = (operationsCount >= 2 && CellularRefreshManager.shared.isCellularMode)\n",
     "let isCellularRefreshGroup = group.defersInjection || (operationsCount >= 2 && CellularRefreshManager.shared.isCellularMode)\n")
r(P, "        if isCellularRefreshGroup && operationsCount >= 2 && ", "        if !group.defersInjection && isCellularRefreshGroup && operationsCount >= 2 && ")
B = "SideStore/Core/Operations/StandaloneOperations/BackgroundRefreshAppsOperation.swift"
r(B, "    var ignoresServerNotFoundError: Bool = true\n",
"""    var ignoresServerNotFoundError: Bool = true
    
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
r(I, A, """@available(iOS 17.0, tvOS 17.0, *)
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
        var reason: String?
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
            try? await DatabaseManager.shared.start()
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
                if connectionProblem != nil { break }
            }
        }
        return report
    }
    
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
M = "Dependencies/minimuxer/"
r(M + "DeviceGateway/Package.swift", """             name: "IDevice",
             url: "https://github.com/SideStore/idevice/releases/download/v0.1.68-ss-3e55c84/idevice-xcframework-v0.1.68-ss-3e55c84.zip#DeviceGateway",
             checksum: "445702d53942597deb4cdec2c4122d16a3f4ac124ce26cd75b68dab3dad92416"
""", """             name: "IDevice",
             path: "../IDevice.xcframework"
""")
C = "    // WirelessPair Constants\n"
r(M + "Common/MinimuxerConstants.swift", C, """    public static let ddiCryptexBaseURL = "https://raw.githubusercontent.com/doronz88/DeveloperDiskImage/03e4af735b4aed4139404f1ca3ad708033abca5a/PersonalizedImages/Xcode_iOS_DDI_Cryptex/"
    public static let ddiCryptexFiles: [(name: String, sha256: String)] = [
        ("BuildManifest.plist", "82dfaea6380c3c4e4c9f2d367b0f8524d3ccf3669ad5ce7d4a4f84b9daed61cb"),
        ("Image.dmg.cryptex_info", "d4cc2a0ac05e7df055e508a121188f046e0c811fb51df3196b47fa6d27631dfc"),
        ("Image.dmg.root_hash", "757685da3dbc0d572682359ae9fb6ddcc53bf46f9af178359d55a03c6d40f500"),
        ("Image.dmg.trustcache", "d679b8aba65c3b38a0effb50c6e64865bcf83501bf614e212bd1343731b540ba"),
        ("Image.dmg", "e4b0de4bdf85edaacd01da60813e19aace08c727acb4ceb0e5309c7a3d2d8cea")
    ]

""" + C)
G = M + "DeviceGateway/DeviceGatewayAPI.swift"
r(G, "    func isDDIMounted() async throws -> Bool\n", """    func isDDIMounted() async throws -> Bool
    func isDDICryptexInstalled() async throws -> Bool
    func installDDICryptex(directory: String) async throws
""")
P = "public protocol DeviceGatewayAPI: AnyObject, Sendable {\n"
r(G, P, """public extension DeviceGatewayAPI {
    func isDDICryptexInstalled() async throws -> Bool { false }
    func installDDICryptex(directory: String) async throws {
        throw DeviceGatewayError(.unsupportedOperation, reason: "DDI cryptex")
    }
}

""" + P)
W = M + "DeviceGateway/idevice/IdeviceGateway.swift"
A = "    private func isDeveloperDiskImageMounted(mounterClient: OpaquePointer) throws -> Bool {\n"
r(W, A, """    private func throwIfFailed(_ step: String, _ err: UnsafeMutablePointer<IdeviceFfiError>?) throws {
        guard let err = err else { return }
        defer { idevice_error_free(err) }
        let msg = getErrorMessage(from: err)
        debugLog("[IdeviceGateway] \\(step) failed: code=\\(err.pointee.code), message=\\(msg)")
        throw IdeviceGatewayError(.serviceError, reason: "\\(step) failed, error: (\\(msg))")
    }

    private func syncIsDDICryptexInstalled() throws -> Bool {
        debugLog("[IdeviceGateway] isDDICryptexInstalled() called")
        try verifyInitialized()
        guard pairingFileType == .rppairing else { return false }
        return try performWithService(connect: cryptexd_connect_rsd, cleanup: { _ in }, serviceName: "cryptexd") { client in
            var installed: UnsafeMutablePointer<InstalledCryptexC>? = nil
            var count: UInt = 0
            try throwIfFailed("Reading the installed cryptexes", cryptexd_copy_installed(client, &installed, &count))
            defer { cryptexd_free_installed(installed, count) }
            guard let installed = installed else { return false }
            return (0..<Int(count)).contains { index in
                installed[index].identifier.map { String(cString: $0) } == "com.apple.MobileAsset.DDI"
            }
        }
    }

    private func syncInstallDDICryptex(directory: String) throws {
        debugLog("[IdeviceGateway] installDDICryptex() called")
        try verifyInitialized()
        guard pairingFileType == .rppairing, let pairingFileData = self.pairingFileData else {
            throw IdeviceGatewayError(.unsupportedOperation, reason: "DDI cryptex without a Remote Pairing file")
        }
        guard let deviceEndpointIp = deviceEndpointIp else {
            throw IdeviceGatewayError(.deviceEndpointIpNotAvailable)
        }

        var assets: OpaquePointer? = nil
        try throwIfFailed("Reading the DDI files", cryptex1_assets_load(directory, &assets))
        defer { cryptex1_assets_free(assets) }

        var tunnelPairing: OpaquePointer? = nil
        try throwIfFailed("Reading the pairing file", pairingFileData.withUnsafeBytes { buf in
            rp_pairing_file_from_bytes(buf.bindMemory(to: UInt8.self).baseAddress, UInt(buf.count), &tunnelPairing)
        })
        defer { rp_pairing_file_free(tunnelPairing) }

        var tunnelAdapter: OpaquePointer? = nil
        var tunnelHandshake: OpaquePointer? = nil
        defer {
            if let tunnelHandshake = tunnelHandshake { rsd_handshake_free(tunnelHandshake) }
            if let tunnelAdapter = tunnelAdapter { adapter_free(tunnelAdapter) }
        }
        try withSockaddr(ip: deviceEndpointIp, port: getPort(for: .rppairing)) { sockaddrPtr, sockaddrLen in
            try throwIfFailed("Connecting to the device", tunnel_create_rppairing_with_options(
                sockaddrPtr,
                sockaddrLen,
                MinimuxerConstants.appName,
                tunnelPairing,
                false,
                nil,
                nil,
                &tunnelAdapter,
                &tunnelHandshake
            ))
        }

        try throwIfFailed("Installing the DDI", cryptexd_install_ddi(tunnelAdapter, tunnelHandshake, assets, nil))
        debugLog("[IdeviceGateway] installDDICryptex() succeeded")
    }

""" + A)
A = "    public func mountDeveloperImage(image: Data, signature: Data) async throws {\n"
r(W, A, """    public func isDDICryptexInstalled() async throws -> Bool {
        try await withFFIDispatch {
            try self.syncIsDDICryptexInstalled()
        }
    }

    public func installDDICryptex(directory: String) async throws {
        try await withFFIDispatch {
            try self.syncInstallDDICryptex(directory: directory)
        }
    }

""" + A)
T = M + "Sources/Services/Mounter.swift"
r(T, "import Foundation\n", "import Foundation\nimport CryptoKit\n")
A = "        let isDDIMounted = try await self.gateway.isDDIMounted()\n"
r(T, A, """        if #available(iOS 26.4, tvOS 26.4, macOS 26.4, *), gateway.pairingFileType == .rppairing {
            return try await mountCryptex(dmgDocsPath: dmgDocsPath)
        }

""" + A)
A = "    private func performMount(major: Int, iosVersion: String?, dmgDocsPath: String) async throws {\n"
r(T, A, """    @available(iOS 26.4, tvOS 26.4, macOS 26.4, *)
    private func mountCryptex(dmgDocsPath: String) async throws -> Bool {
        if try await self.gateway.isDDICryptexInstalled() {
            verboseLog("[minimuxer] mounter: DDI cryptex is already installed. Bypassing mount.")
            return false
        }

        let dir = URL(fileURLWithPath: dmgDocsPath).appendingPathComponent("Cryptex", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        for file in MinimuxerConstants.ddiCryptexFiles {
            try await fetchCryptexFile(name: file.name, sha256: file.sha256, into: dir)
        }

        try await self.gateway.installDDICryptex(directory: dir.path)
        verboseLog("[minimuxer] DDI cryptex installed successfully")
        return true
    }

    @available(iOS 26.4, tvOS 26.4, macOS 26.4, *)
    private func fetchCryptexFile(name: String, sha256: String, into dir: URL) async throws {
        func matches(_ data: Data) -> Bool {
            SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() == sha256
        }

        let localURL = dir.appendingPathComponent(name)
        if let data = try? Data(contentsOf: localURL), matches(data) { return }

        guard let url = URL(string: MinimuxerConstants.ddiCryptexBaseURL + name) else {
            throw MinimuxerError.downloadImage("Invalid DDI URL for \\(name)")
        }
        verboseLog("[minimuxer] Downloading \\(name)...")
        let data: Data
        do {
            data = try await URLSession.shared.data(from: url).0
        } catch {
            throw MinimuxerError.downloadImage("Failed to download \\(name): \\(error.localizedDescription)")
        }
        guard matches(data) else {
            throw MinimuxerError.downloadImage("\\(name) does not match the expected checksum")
        }
        try data.write(to: localURL, options: .atomic)
    }

""" + A)
A = "            try await self.gateway.isDDIMounted()\n"
r(M + "Sources/MinimuxerImpl.swift", A, """            if #available(iOS 26.4, tvOS 26.4, macOS 26.4, *), (try? await self.gateway.isDDICryptexInstalled()) == true {
                return true
            }
            return try await self.gateway.isDDIMounted()
""")
A = "@available(iOS 17.0, tvOS 17.0, *)\nprivate actor SplitRefresh\n"
r(I, A, """@available(iOS 17.0, tvOS 17.0, *)
struct MountDDIIntent: AppIntent, ForegroundContinuableIntent
{
    static var title: LocalizedStringResource = "재부팅 뒤 준비"
    static var description = IntentDescription("폰을 껐다 켠 뒤 한 번 놓습니다. 이미 준비되어 있으면 바로 끝납니다.")
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog
    {
        var answer = "준비하지 못함: 시간이 오래 걸려 멈춤"
        for await event in SplitRefresh.events(after: 27, work: { await SplitRefresh.mountDDI() })
        {
            if let event
            {
                answer = event
                break
            }
            
            do { try await self.requestToContinueInForeground() }
            catch { break }
        }
        return .result(value: answer, dialog: "\\(answer)")
    }
}

""" + A)
A = "    static func updateDatabase(for batch: Batch) async\n"
r(I, A, """    static func mountDDI() async -> String
    {
        do
        {
            let deadline = Date().addingTimeInterval(10)
            while true
            {
                await minimuxer.network.refreshEndpoint()
                guard case .failure(let error) = await minimuxer.core.isReady(withNetworkCheck: true) else { break }
                guard Date() < deadline else { throw error }
                try await Task.sleep(for: .milliseconds(300))
            }
            
            guard minimuxer.core.pairingFileType == .rppairing else { return "준비하지 못함: Remote Pairing 짝 파일이 필요함" }
            return try await minimuxer.core.mountDDI(docsPath: ddiMountPath) ? "준비 끝" : "이미 준비되어 있음"
        }
        catch MinimuxerError.noConnection
        {
            return "준비하지 못함: 와이파이에 연결되어 있지 않음"
        }
        catch MinimuxerError.noVPN, MinimuxerError.invalidVPN
        {
            return "준비하지 못함: 기기 연결용 VPN(LocalDevVPN·Clash Mi)이 꺼져 있음"
        }
        catch MinimuxerError.mount(_, let reason), MinimuxerError.downloadImage(let reason)
        {
            return "준비하지 못함: \\(reason.prefix(200))"
        }
        catch
        {
            return "준비하지 못함: \\(self.reason(for: error))"
        }
    }
    
""" + A)
r("AltStore/Intents/App Intents/AppShortcuts.swift", """                    shortTitle: "Install IPA",
                    systemImageName: "square.and.arrow.down")
""", """                    shortTitle: "Install IPA",
                    systemImageName: "square.and.arrow.down")

        AppShortcut(intent: MountDDIIntent(),
                    phrases: [
                        "Prepare \\(.applicationName) after restart",
                    ],
                    shortTitle: "재부팅 뒤 준비",
                    systemImageName: "hammer")
""")
print("all 31 edits applied")
