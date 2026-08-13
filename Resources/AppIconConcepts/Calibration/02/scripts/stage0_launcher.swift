import AppKit
import CoreGraphics
import CryptoKit
import Darwin
import Foundation

let schemaVersion = 1
let launcherName = "cal02-native-stage0-launcher"
let repoRoot: String = {
    // The compile wrapper passes this source as an absolute path. Deriving the
    // repository from that reviewed source location keeps a worktree build
    // bound to its own checkout instead of silently operating on the primary
    // checkout.
    let sourcePath = #filePath
    let sourceURL = sourcePath.hasPrefix("/")
        ? URL(fileURLWithPath: sourcePath)
        : URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(sourcePath)
    var url = sourceURL.standardizedFileURL.deletingLastPathComponent()
    for _ in 0..<5 { url.deleteLastPathComponent() }
    return url.standardizedFileURL.path
}()
let calibrationRoot = "\(repoRoot)/Resources/AppIconConcepts/Calibration/02"
let attemptRoot = "\(repoRoot)/.build/app-icon-calibration/02/attempts"
let staticAuditPath = "\(calibrationRoot)/control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
let contentManifestPath = "\(calibrationRoot)/review/native-stage0-content-manifest.json"
let frozenProofManifestPath = "\(calibrationRoot)/review/frozen-proof-manifest.json"
let fixedDAGPath = "\(calibrationRoot)/stage0-fixed-dag.json"
let reviewAllowedSignersPath = "\(calibrationRoot)/review/stage0-review-allowed-signers"
let reviewAuthorizationNamespace = "glean-cal02-stage0-review-v1"
let reviewAuthorizationPrincipal = "glean-cal02-review"
let productionSourcePath = "\(calibrationRoot)/scripts/stage0_launcher.swift"
let productionHashPath = "\(calibrationRoot)/review/stage0-launcher.sha256"
let testHashPath = "\(calibrationRoot)/review/stage0-launcher-selftest.sha256"
let roundLockRoot = "\(repoRoot)/.build/app-icon-calibration/02/locks"
let pollIntervalUsec: useconds_t = 50_000
let maxSampleGapSeconds = 0.250
let heartbeatLimitSeconds = 0.500
let terminationGraceSeconds = 2.0
let maxTerminationLatencySeconds = 3.0
let targetBundleIDs = ["org.blenderfoundation.blender", "org.inkscape.Inkscape", "com.apple.IconComposer"]
let targetExecutableFragments = [
    "/Applications/Blender.app/Contents/",
    "/Applications/Inkscape.app/Contents/",
    "/Applications/Xcode.app/Contents/Applications/Icon Composer.app/Contents/",
    "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/",
]
let targetBundleContentsMarkers = Set([
    "/Blender.app/Contents/",
    "/Inkscape.app/Contents/",
    "/Icon Composer.app/Contents/",
    "/Icon Composer 2 Beta.app/Contents/",
])
let exactTargetExecutables = Set([
    "/Applications/Blender.app/Contents/MacOS/Blender",
    "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    "/Applications/Xcode.app/Contents/Applications/Icon Composer.app/Contents/MacOS/Icon Composer",
    "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool",
    "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/MacOS/Icon Composer",
])
let targetProcessNames = Set(["Blender", "Icon Composer", "ictool", "inkscape"])
let forbiddenProductionEnvPrefixes = [
    "CAL02_STAGE0",
    "CAL02_SUPERVISOR",
    "CAL02_LAUNCHER_FIXTURE",
    "CAL02_TEST",
]
let noForkSandboxExecutable = "/usr/bin/sandbox-exec"
let noForkSandboxExecutableSHA256 = "e3d7a792c58a5d3783d2f7274c82d70062393830d8cb1ded713ca554a470bd2f"
let noForkSandboxCodeIdentifier = "com.apple.sandbox-exec"
let noForkSandboxPlatformIdentifier = "26"
let noForkSandboxProfile = "(version 1)(allow default)(deny process-fork)"
let noForkSandboxProfileSHA256 = "dbd367a1e00dd2df2b7cd1e7fb82e167c9f2a7f376cfed2ab08ea2fff57e68f7"
let noForkEnvelopeTargets = Set(["Blender", "Inkscape", "Icon Composer"])
let exactProtectedPaths = [
    "APPLE_APP_MAP.md",
    "AppleAppBlueprint.yaml",
    "Package.swift",
    "Resources/AppIcon.icon",
    "Resources/AppIconConcepts/ArchivalPacket.icon",
    "Resources/AppIconConcepts/Palettes",
    "Sources",
    "build-app.sh",
]

let currentExecutablePath: String = {
    var size: UInt32 = 0
    _ = _NSGetExecutablePath(nil, &size)
    guard size > 0 else { fatalError("cannot size current executable path") }
    var buffer = [CChar](repeating: 0, count: Int(size) + 1)
    guard _NSGetExecutablePath(&buffer, &size) == 0 else {
        fatalError("cannot resolve current executable path")
    }
    let raw = String(cString: buffer)
    let absolute = raw.hasPrefix("/")
        ? raw
        : URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(raw).path
    var resolved = [CChar](repeating: 0, count: Int(PATH_MAX))
    guard realpath(absolute, &resolved) != nil else {
        fatalError("cannot canonicalize current executable path: \(absolute)")
    }
    return String(cString: resolved)
}()

#if CAL02_SELFTEST
let testBinaryPath = currentExecutablePath
let productionBinaryPath = URL(fileURLWithPath: currentExecutablePath)
    .deletingLastPathComponent()
    .appendingPathComponent("cal02_stage0_launcher")
    .path
#else
let productionBinaryPath = currentExecutablePath
let testBinaryPath = URL(fileURLWithPath: currentExecutablePath)
    .deletingLastPathComponent()
    .appendingPathComponent("cal02_stage0_launcher_selftest")
    .path
#endif

struct ReviewAuthorizationCapsule: Codable {
    let schemaVersion: Int
    let authorizationID: String
    let attemptID: String
    let gitCommit: String
    let gitTree: String
    let upstreamCommit: String
    let fixedPlanSHA256: String
    let fixedDAGSHA256: String
    let swiftSourceSHA256: [String: String]
    let productionBinarySHA256: String
    let sealedPreflightSHA256: String
    let sealedPreflightStatus: String
    let sealedPreflightBundlePath: String
    let sealedPreflightBundleManifestSHA256: String
    let sealedPreflightProcessInventorySHA256: String
    let sealedPreflightLauncherBinarySHA256: String
    let sealedPreflightSelftestSHA256: String
    let sealedPreflightStaticAuditSHA256: String
    let contractReviewVerdictSHA256: String
    let contractReviewVerdictPath: String
    let contractReviewStatus: String
    let contractReviewerIdentity: String
    let nativeReviewVerdictSHA256: String
    let nativeReviewVerdictPath: String
    let nativeReviewStatus: String
    let nativeReviewerIdentity: String
    let oneUseNonce: String
    let issuedAt: String
    let expiresAt: String

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case authorizationID = "authorization_id"
        case attemptID = "attempt_id"
        case gitCommit = "git_commit"
        case gitTree = "git_tree"
        case upstreamCommit = "upstream_commit"
        case fixedPlanSHA256 = "fixed_plan_sha256"
        case fixedDAGSHA256 = "fixed_dag_sha256"
        case swiftSourceSHA256 = "swift_source_sha256"
        case productionBinarySHA256 = "production_binary_sha256"
        case sealedPreflightSHA256 = "sealed_preflight_sha256"
        case sealedPreflightStatus = "sealed_preflight_status"
        case sealedPreflightBundlePath = "sealed_preflight_bundle_path"
        case sealedPreflightBundleManifestSHA256 = "sealed_preflight_bundle_manifest_sha256"
        case sealedPreflightProcessInventorySHA256 = "sealed_preflight_process_inventory_sha256"
        case sealedPreflightLauncherBinarySHA256 = "sealed_preflight_launcher_binary_sha256"
        case sealedPreflightSelftestSHA256 = "sealed_preflight_selftest_sha256"
        case sealedPreflightStaticAuditSHA256 = "sealed_preflight_static_audit_sha256"
        case contractReviewVerdictSHA256 = "contract_review_verdict_sha256"
        case contractReviewVerdictPath = "contract_review_verdict_path"
        case contractReviewStatus = "contract_review_status"
        case contractReviewerIdentity = "contract_reviewer_identity"
        case nativeReviewVerdictSHA256 = "native_review_verdict_sha256"
        case nativeReviewVerdictPath = "native_review_verdict_path"
        case nativeReviewStatus = "native_review_status"
        case nativeReviewerIdentity = "native_reviewer_identity"
        case oneUseNonce = "one_use_nonce"
        case issuedAt = "issued_at"
        case expiresAt = "expires_at"
    }
}

struct IndependentReviewVerdict: Codable {
    let schemaVersion: Int
    let verdictID: String
    let reviewerIdentity: String
    let status: String
    let gitCommit: String
    let gitTree: String
    let fixedPlanSHA256: String
    let fixedDAGSHA256: String
    let productionBinarySHA256: String
    let sealedPreflightSHA256: String

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case verdictID = "verdict_id"
        case reviewerIdentity = "reviewer_identity"
        case status
        case gitCommit = "git_commit"
        case gitTree = "git_tree"
        case fixedPlanSHA256 = "fixed_plan_sha256"
        case fixedDAGSHA256 = "fixed_dag_sha256"
        case productionBinarySHA256 = "production_binary_sha256"
        case sealedPreflightSHA256 = "sealed_preflight_sha256"
    }
}

struct SealedPreflightSeal: Codable {
    let schemaVersion: Int
    let nonce: String
    let bundleJSONSHA256: String
    let status: String

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case nonce
        case bundleJSONSHA256 = "bundle_json_sha256"
        case status
    }
}

let toolchainValidationInputIDs = [
    "toolchain_blender_version",
    "toolchain_inkscape_version",
    "toolchain_ictool_version",
    "toolchain_ictool_help",
]

let cp02AcceptanceInputIDs = [
    "toolchain_blender_version",
    "toolchain_inkscape_version",
    "toolchain_ictool_version",
    "toolchain_ictool_help",
    "create_cp02_blend",
    "audit_cp02_first",
    "audit_cp02_reopen_before_edit",
    "edit_cp02_one_handle",
    "audit_cp02_second",
    "audit_cp02_reopen_after_edit",
    "edit_cp02_unrelated_3d",
    "audit_cp02_after_unrelated_3d",
    "serialize_cp02_primary",
    "serialize_cp02_det_pass_1",
    "serialize_cp02_det_pass_2",
    "serialize_cp02_reopen_det_pass_1",
    "serialize_cp02_reopen_det_pass_2",
    "serialize_cp02_unrelated_3d",
    "render_cp02_blender_mask",
    "inkscape_export_1024",
    "inkscape_export_128",
    "inkscape_export_32",
    "inkscape_export_16",
    "inkscape_export_4096",
    "produce_cp02_alpha_parity",
    "inkscape_query_all",
    "ictool_render_Default",
    "ictool_render_Dark",
    "ictool_render_ClearLight",
    "ictool_render_ClearDark",
    "ictool_render_TintedLight",
    "ictool_render_TintedDark",
    "validate_toolchain_report",
]

let finalManifestValidationIDs = cp02AcceptanceInputIDs + ["validate_cp02_full_report"]
let forkCapableValidationCommandIDs = [
    "produce_cp02_alpha_parity",
    "validate_toolchain_report",
    "validate_cp02_full_report",
]
let noForkEnvelopeCommandIDs = finalManifestValidationIDs.filter {
    !forkCapableValidationCommandIDs.contains($0)
}

struct CommandSpec: Codable {
    let index: Int
    let id: String
    let target: String
    let argv: [String]
    let timeoutSeconds: Int
    let reportPath: String
    let dependsOn: [String]
    let expectedOutputs: [String]

    enum CodingKeys: String, CodingKey {
        case index, id, target, argv
        case timeoutSeconds = "timeout_seconds"
        case reportPath = "report_path"
        case dependsOn = "depends_on"
        case expectedOutputs = "expected_outputs"
    }
}

struct FixedDAGRowSets: Codable {
    let toolchainValidation: [String]
    let cp02Acceptance: [String]
    let finalManifest: [String]

    enum CodingKeys: String, CodingKey {
        case toolchainValidation = "toolchain_validation"
        case cp02Acceptance = "cp02_acceptance"
        case finalManifest = "final_manifest"
    }
}

struct FixedDAGContract: Codable {
    let schemaVersion: Int
    let planID: String
    let attemptID: String
    let commands: [CommandSpec]
    let rowSets: FixedDAGRowSets
    let protectedPaths: [String]
    let reviewedInputs: [String]
    let swiftSources: [String]

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case planID = "plan_id"
        case attemptID = "attempt_id"
        case commands
        case rowSets = "row_sets"
        case protectedPaths = "protected_paths"
        case reviewedInputs = "reviewed_inputs"
        case swiftSources = "swift_sources"
    }
}

struct TargetSpec {
    let name: String
    let bundleID: String
    let processNames: [String]
    let executableRoot: String
}

let targets: [String: TargetSpec] = [
    "Blender": TargetSpec(name: "Blender", bundleID: "org.blenderfoundation.blender", processNames: ["Blender"], executableRoot: "/Applications/Blender.app/Contents/"),
    "Inkscape": TargetSpec(name: "Inkscape", bundleID: "org.inkscape.Inkscape", processNames: ["Inkscape"], executableRoot: "/Applications/Inkscape.app/Contents/"),
    "Icon Composer": TargetSpec(name: "Icon Composer", bundleID: "com.apple.IconComposer", processNames: ["Icon Composer", "ictool"], executableRoot: "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/"),
    "Validation": TargetSpec(name: "Validation", bundleID: "org.example.cal02.validation", processNames: ["python3"], executableRoot: "/usr/bin/"),
    "NonTargetFixture": TargetSpec(name: "NonTargetFixture", bundleID: "org.example.cal02.fixture", processNames: ["sleep", "sh"], executableRoot: "/bin/"),
]

struct LaunchPlan: Codable {
    let attemptID: String
    let attemptDir: String
    let logPath: String
    let dagHash: String
    let fixedPlanHash: String
    let protectedPaths: [String]
    let reviewedInputs: [String]
    let swiftSources: [String]
    let commands: [CommandSpec]
}

struct ProcessDiscovery {
    let descendants: [pid_t]
    let childPath: String
    let descendantPaths: [String: String]
    let childIdentity: StableProcessIdentity
    let descendantIdentities: [StableProcessIdentity]
}

struct SpawnedChild {
    let pid: pid_t
    let pgid: pid_t
    let stdoutPath: String
    let stderrPath: String
}

#if CAL02_SELFTEST
protocol SupervisionFaultProvider {
    func beforeProbe(sampleIndex: Int, elapsedSeconds: Double)
    func beforeGraceProbe(sampleIndex: Int, elapsedSeconds: Double)
    func frontmostUnavailable(sampleIndex: Int, elapsedSeconds: Double) -> Bool
    func activationRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]]
    func sessionRows(sampleIndex: Int, elapsedSeconds: Double) -> [[String: Any]]
    func windowRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]]?
}

extension SupervisionFaultProvider {
    func beforeProbe(sampleIndex: Int, elapsedSeconds: Double) {}
    func beforeGraceProbe(sampleIndex: Int, elapsedSeconds: Double) {}
    func frontmostUnavailable(sampleIndex: Int, elapsedSeconds: Double) -> Bool { false }
    func activationRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]] { [] }
    func sessionRows(sampleIndex: Int, elapsedSeconds: Double) -> [[String: Any]] { [] }
    func windowRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]]? { nil }
}
#endif

/// The production build compiles only the parameterless live-probe behavior.
/// Synthetic detector inputs and delay hooks exist solely in CAL02_SELFTEST.
struct SupervisionProbeController {
#if CAL02_SELFTEST
    private let faultProvider: SupervisionFaultProvider?
    let allowedKnownTargetWindowOwnerPIDs: Set<pid_t>

    init(
        faultProvider: SupervisionFaultProvider? = nil,
        allowedKnownTargetWindowOwnerPIDs: Set<pid_t> = []
    ) {
        self.faultProvider = faultProvider
        self.allowedKnownTargetWindowOwnerPIDs = allowedKnownTargetWindowOwnerPIDs
    }
#else
    let allowedKnownTargetWindowOwnerPIDs = Set<pid_t>()

    init() {}
#endif

    func beforeProbe(sampleIndex: Int, elapsedSeconds: Double) {
#if CAL02_SELFTEST
        faultProvider?.beforeProbe(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds)
#endif
    }

    func beforeGraceProbe(sampleIndex: Int, elapsedSeconds: Double) {
#if CAL02_SELFTEST
        faultProvider?.beforeGraceProbe(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds)
#endif
    }

    func sampledFrontmostIdentity(sampleIndex: Int, elapsedSeconds: Double) -> [String: Any]? {
#if CAL02_SELFTEST
        if faultProvider?.frontmostUnavailable(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds) == true {
            return nil
        }
#endif
        return frontmostIdentity()
    }

    func activationRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]] {
#if CAL02_SELFTEST
        return faultProvider?.activationRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds, childPID: childPID) ?? []
#else
        return []
#endif
    }

    func sessionRows(sampleIndex: Int, elapsedSeconds: Double) -> [[String: Any]] {
#if CAL02_SELFTEST
        return faultProvider?.sessionRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds) ?? []
#else
        return []
#endif
    }

    func windowRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]]? {
#if CAL02_SELFTEST
        return faultProvider?.windowRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds, childPID: childPID)
#else
        return nil
#endif
    }
}

struct SupervisionProbeSample {
    let frontmost: [String: Any]
    let activations: [[String: Any]]
    let sessions: [[String: Any]]
    let windowFailures: [String]
    let windowRows: [[String: Any]]
}

func collectSupervisionProbeSample(
    recorder: SentinelEventRecorder,
    childPID: pid_t,
    descendants: [pid_t],
    target: TargetSpec,
    sampleIndex: Int,
    elapsedSeconds: Double,
    probeController: SupervisionProbeController
) throws -> SupervisionProbeSample {
    probeController.beforeProbe(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds)
    guard let frontmost = probeController.sampledFrontmostIdentity(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds) else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "NSWorkspace frontmost identity is nil"])
    }
    let recorded = recorder.snapshot()
    let activations = recorded.activations + probeController.activationRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds, childPID: childPID)
    let sessions = recorded.sessions + probeController.sessionRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds)
    let windows = sampleWindowViolation(
        childPID: childPID,
        descendants: descendants,
        target: target,
        allowedKnownTargetWindowOwnerPIDs: probeController.allowedKnownTargetWindowOwnerPIDs,
        suppliedWindowRows: probeController.windowRows(sampleIndex: sampleIndex, elapsedSeconds: elapsedSeconds, childPID: childPID)
    )
    return SupervisionProbeSample(
        frontmost: frontmost,
        activations: activations,
        sessions: sessions,
        windowFailures: windows.failures,
        windowRows: windows.rows
    )
}

final class SentinelEventRecorder {
    private let lock = NSLock()
    private var activationRows: [[String: Any]] = []
    private var sessionRows: [[String: Any]] = []

    func recordActivation(_ note: Notification) {
        let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication
        let row: [String: Any] = [
            "event": "activation",
            "at": wallStamp(),
            "pid": Int(app?.processIdentifier ?? -1),
            "bundle_id": app?.bundleIdentifier ?? "",
            "localized_name": app?.localizedName ?? "",
            "path": app?.executableURL?.path ?? "",
        ]
        lock.lock()
        activationRows.append(row)
        lock.unlock()
    }

    func recordSession(_ name: String) {
        lock.lock()
        sessionRows.append(["event": name, "at": wallStamp()])
        lock.unlock()
    }

    func snapshot() -> (activations: [[String: Any]], sessions: [[String: Any]]) {
        lock.lock()
        defer { lock.unlock() }
        return (activationRows, sessionRows)
    }
}

func fail(_ message: String, code: Int32 = 64) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(code)
}

func sha256Data(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}

func sha256File(_ path: String) throws -> String {
    if path == repoRoot || path.hasPrefix(repoRoot + "/") {
        return try sha256Data(secureEvidenceRoot().readExistingFile(absolutePath: path))
    }
    return try sha256Data(Data(contentsOf: URL(fileURLWithPath: path)))
}

/// A typed JSON tree keeps numeric canonicalization consistent with Python's
/// `json.dumps(..., sort_keys=True, separators=(",", ":"))`. Foundation's
/// JSONSerialization re-expands some parsed doubles (notably 0.05) to a longer
/// decimal spelling, which changes the full-plan digest even though the JSON
/// value is identical.
indirect enum PythonCompatibleJSONValue: Codable {
    case null
    case boolean(Bool)
    case integer(Int64)
    case number(Double)
    case string(String)
    case array([PythonCompatibleJSONValue])
    case object([String: PythonCompatibleJSONValue])

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if container.decodeNil() {
            self = .null
        } else if let value = try? container.decode(Bool.self) {
            self = .boolean(value)
        } else if let value = try? container.decode(Int64.self) {
            self = .integer(value)
        } else if let value = try? container.decode(Double.self) {
            guard value.isFinite else {
                throw DecodingError.dataCorruptedError(in: container, debugDescription: "non-finite JSON number")
            }
            self = .number(value)
        } else if let value = try? container.decode(String.self) {
            self = .string(value)
        } else if let value = try? container.decode([PythonCompatibleJSONValue].self) {
            self = .array(value)
        } else if let value = try? container.decode([String: PythonCompatibleJSONValue].self) {
            self = .object(value)
        } else {
            throw DecodingError.dataCorruptedError(in: container, debugDescription: "unsupported JSON value")
        }
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        switch self {
        case .null:
            try container.encodeNil()
        case .boolean(let value):
            try container.encode(value)
        case .integer(let value):
            try container.encode(value)
        case .number(let value):
            try container.encode(value)
        case .string(let value):
            try container.encode(value)
        case .array(let value):
            try container.encode(value)
        case .object(let value):
            try container.encode(value)
        }
    }
}

func canonicalJSONData<T: Encodable>(_ value: T) throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
    return try encoder.encode(value)
}

func fixedProcessPolicyObject() -> [String: Any] {
    [
        "schema_version": schemaVersion,
        "policy_id": "cal02-target-no-fork-envelope-v1",
        "sandbox_executable": noForkSandboxExecutable,
        "sandbox_executable_sha256": noForkSandboxExecutableSHA256,
        "sandbox_code_identifier": noForkSandboxCodeIdentifier,
        "sandbox_platform_identifier": noForkSandboxPlatformIdentifier,
        "sandbox_profile": noForkSandboxProfile,
        "sandbox_profile_sha256": noForkSandboxProfileSHA256,
        "covered_targets": noForkEnvelopeTargets.sorted(),
        "covered_command_ids": noForkEnvelopeCommandIDs,
        "fork_capable_validation_command_ids": forkCapableValidationCommandIDs,
    ]
}

func fixedProcessPolicySHA256() throws -> String {
    let data = try JSONSerialization.data(
        withJSONObject: fixedProcessPolicyObject(),
        options: [.sortedKeys, .withoutEscapingSlashes]
    )
    return sha256Data(data)
}

func jsonObject(_ path: String) throws -> [String: Any] {
    let data = path.hasPrefix(repoRoot + "/")
        ? try secureEvidenceRoot().readExistingFile(absolutePath: path)
        : try Data(contentsOf: URL(fileURLWithPath: path))
    guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        throw NSError(domain: "cal02", code: 1, userInfo: [NSLocalizedDescriptionKey: "JSON root is not an object: \(path)"])
    }
    return object
}

func monotonicSeconds() -> Double {
    var ts = timespec()
    clock_gettime(CLOCK_MONOTONIC, &ts)
    return Double(ts.tv_sec) + Double(ts.tv_nsec) / 1_000_000_000.0
}

func wallStamp() -> String {
    ISO8601DateFormatter().string(from: Date())
}

func secureEvidenceRoot() throws -> SecureEvidenceRoot {
    try SecureEvidenceRoot(rootPath: repoRoot)
}

func writeAtomicJSON(_ value: Any, to path: String) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
    try secureEvidenceRoot().replaceFileDurably(absolutePath: path, data: data + Data("\n".utf8))
}

func writeExclusiveJSON(_ value: Any, to path: String) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted]) + Data("\n".utf8)
    try secureEvidenceRoot().createExclusiveFile(absolutePath: path, data: data)
}

func createExclusiveEmptyFile(_ path: String) throws {
    try secureEvidenceRoot().createExclusiveFile(absolutePath: path)
}

func appendJSONLine(_ value: Any, to path: String) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]) + Data("\n".utf8)
    try secureEvidenceRoot().appendExistingFile(absolutePath: path, data: data)
}

func canonicalExistingPath(_ path: String) throws -> String {
    var resolved = [CChar](repeating: 0, count: Int(PATH_MAX))
    guard realpath(path, &resolved) != nil else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "realpath failed for \(path)"])
    }
    return String(cString: resolved)
}

func ensureNoForbiddenProductionEnvironment() throws {
    let env = ProcessInfo.processInfo.environment
    for key in env.keys {
        if forbiddenProductionEnvPrefixes.contains(where: { key.hasPrefix($0) }) {
            throw NSError(domain: "cal02", code: 2, userInfo: [NSLocalizedDescriptionKey: "production launcher rejects fixture/authorization environment variable \(key)"])
        }
    }
}

func parseProductionArguments(_ args: [String]) throws -> (attemptID: String, outputRoot: String, authorizationPath: String, signaturePath: String) {
    var attemptID: String?
    var outputRoot: String?
    var authorizationPath: String?
    var signaturePath: String?
    var index = 0
    while index < args.count {
        let arg = args[index]
        switch arg {
        case "--attempt-id":
            index += 1
            guard index < args.count else { throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "--attempt-id requires a value"]) }
            attemptID = args[index]
        case "--output-root":
            index += 1
            guard index < args.count else { throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "--output-root requires a value"]) }
            outputRoot = args[index]
        case "--review-authorization":
            index += 1
            guard index < args.count else { throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "--review-authorization requires a value"]) }
            authorizationPath = args[index]
        case "--review-signature":
            index += 1
            guard index < args.count else { throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "--review-signature requires a value"]) }
            signaturePath = args[index]
        default:
            throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "production launcher accepts only --attempt-id, --output-root, --review-authorization, and --review-signature, not \(arg)"])
        }
        index += 1
    }
    guard let attemptID, let outputRoot, let authorizationPath, let signaturePath else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "missing --attempt-id, --output-root, --review-authorization, or --review-signature"])
    }
    guard attemptID == "CAL02-A1" else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "unsupported attempt id \(attemptID); only CAL02-A1 is currently authorized"])
    }
    let resolved = try canonicalExistingPath(outputRoot)
    let canonicalAttemptRoot = try canonicalExistingPath(attemptRoot)
    guard resolved == canonicalAttemptRoot || resolved.hasPrefix(canonicalAttemptRoot + "/") else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "output root must be under \(canonicalAttemptRoot) and must not escape by symlink"])
    }
    for (label, path) in [("review authorization", authorizationPath), ("review signature", signaturePath)] {
        guard path.hasPrefix("/") else {
            throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "\(label) path must be absolute"])
        }
        var statBuffer = stat()
        guard lstat(path, &statBuffer) == 0, (statBuffer.st_mode & S_IFMT) == S_IFREG else {
            throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "\(label) must be an existing regular no-follow file"])
        }
    }
    return (attemptID, resolved, authorizationPath, signaturePath)
}

func validateExactFixedDAGObject(_ root: [String: Any], contract: FixedDAGContract) throws {
    let rootKeys: Set<String> = [
        "attempt_id", "commands", "placeholders", "plan_id", "preflight",
        "protected_paths", "reviewed_inputs", "row_sets", "schema_version",
        "swift_sources", "target_identity",
    ]
    guard Set(root.keys) == rootKeys else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG root field set mismatch"])
    }
    guard let placeholders = root["placeholders"] as? [String: String], placeholders == [
        "attempt_dir": "${ATTEMPT_DIR}",
        "build_root": "${BUILD_ROOT}",
        "bundle_dir": "${BUNDLE_DIR}",
        "repo_root": "${REPO_ROOT}",
    ] else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG placeholder contract mismatch"])
    }
    guard let rawCommands = root["commands"] as? [[String: Any]], rawCommands.count == contract.commands.count else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG command inventory is malformed"])
    }
    let commandKeys: Set<String> = ["argv", "depends_on", "expected_outputs", "id", "index", "report_path", "target", "timeout_seconds"]
    let allowedPlaceholders = ["${ATTEMPT_DIR}", "${REPO_ROOT}"]
    for (index, raw) in rawCommands.enumerated() {
        let row = contract.commands[index]
        guard Set(raw.keys) == commandKeys,
              row.index == index,
              !row.id.isEmpty,
              targets[row.target] != nil,
              !row.argv.isEmpty,
              row.argv.allSatisfy({ !$0.isEmpty }),
              (1...900).contains(row.timeoutSeconds),
              row.reportPath.hasPrefix("${ATTEMPT_DIR}/reports/"),
              row.expectedOutputs.allSatisfy({ $0.hasPrefix("${ATTEMPT_DIR}/") }),
              Set(row.expectedOutputs).count == row.expectedOutputs.count,
              row.argv.allSatisfy({ value in
                  var residue = value
                  for placeholder in allowedPlaceholders { residue = residue.replacingOccurrences(of: placeholder, with: "") }
                  return !residue.contains("${")
              }) else {
            throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG command row \(index) failed exact native validation"])
        }
    }
    guard Set(contract.reviewedInputs).count == contract.reviewedInputs.count,
          contract.protectedPaths == exactProtectedPaths,
          Set(contract.protectedPaths).count == contract.protectedPaths.count,
          Set(contract.swiftSources).count == contract.swiftSources.count,
          Set(contract.swiftSources).isSubset(of: Set(contract.reviewedInputs)),
          contract.reviewedInputs.contains("Resources/AppIconConcepts/Calibration/02/stage0-fixed-dag.json"),
          contract.reviewedInputs.contains("Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json"),
          contract.reviewedInputs.contains("Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json"),
          contract.reviewedInputs.contains("Resources/AppIconConcepts/Calibration/02/review/stage0-review-allowed-signers"),
          Set(contract.swiftSources) == Set([
              "Resources/AppIconConcepts/Calibration/02/scripts/native/SecureEvidence.swift",
              "Resources/AppIconConcepts/Calibration/02/scripts/native/ProcessSafety.swift",
              "Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift",
          ]),
          (contract.protectedPaths + contract.reviewedInputs + contract.swiftSources).allSatisfy({ value in
              !value.isEmpty && !value.hasPrefix("/") && !value.split(separator: "/").contains("..")
          }) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG protected/reviewed-input/native-source inventory mismatch"])
    }
    let actualNoForkIDs = contract.commands.filter {
        noForkEnvelopeTargets.contains($0.target)
    }.map(\.id)
    let actualValidationIDs = contract.commands.filter {
        $0.target == "Validation"
    }.map(\.id)
    guard actualNoForkIDs == noForkEnvelopeCommandIDs,
          actualValidationIDs == forkCapableValidationCommandIDs,
          contract.commands.allSatisfy({ row in
              row.target == "Validation" || noForkEnvelopeTargets.contains(row.target)
          }),
          sha256Data(Data(noForkSandboxProfile.utf8)) == noForkSandboxProfileSHA256 else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG command inventory differs from the exact native process-policy contract"])
    }
    guard let preflight = root["preflight"] as? [String: Any],
          Set(preflight.keys) == ["commands", "max_sample_gap_seconds", "sample_interval_seconds"],
          (preflight["max_sample_gap_seconds"] as? NSNumber)?.doubleValue == maxSampleGapSeconds,
          let sampleInterval = (preflight["sample_interval_seconds"] as? NSNumber)?.doubleValue,
          sampleInterval > 0,
          sampleInterval <= 0.1 else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG preflight timing contract mismatch"])
    }
    guard let targetIdentity = root["target_identity"] as? [String: Any],
          Set(targetIdentity.keys) == [
              "bundle_ids", "classification", "exact_executables", "identity_scope",
              "non_target_host_target_mapping_policy", "process_names", "unresolved_main_executable_policy",
          ],
          targetIdentity["identity_scope"] as? String == "target-owned-process-v1",
          targetIdentity["classification"] as? String == "stable-pid-start-main-executable-bundle-or-process-name",
          targetIdentity["unresolved_main_executable_policy"] as? String == "audit-token-bound-complete-executable-vm-map-fail-closed",
          targetIdentity["non_target_host_target_mapping_policy"] as? String == "not-target-owned-and-not-a-sentinel-target",
          Set(targetIdentity["bundle_ids"] as? [String] ?? []) == Set(targetBundleIDs),
          Set(targetIdentity["exact_executables"] as? [String] ?? []) == exactTargetExecutables,
          Set(targetIdentity["process_names"] as? [String] ?? []) == targetProcessNames else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG target identity contract differs from the native classifier"])
    }
}

func buildPlan(attemptID: String, outputRoot: String) throws -> LaunchPlan {
    let stamp = wallStamp().replacingOccurrences(of: ":", with: "").replacingOccurrences(of: "-", with: "")
    let attemptDir = "\(outputRoot)/\(attemptID)-\(stamp)-\(getpid())"
    let logPath = "\(attemptDir)/logs/native-stage0-launcher.jsonl"
    let raw = try secureEvidenceRoot().readExistingFile(absolutePath: fixedDAGPath)
    let contract = try JSONDecoder().decode(FixedDAGContract.self, from: raw)
    guard let rawObject = try JSONSerialization.jsonObject(with: raw) as? [String: Any] else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "tracked fixed-DAG JSON root is malformed"])
    }
    try validateExactFixedDAGObject(rawObject, contract: contract)
    guard contract.schemaVersion == 1,
          contract.planID == "cal02-stage0-fixed-dag-v1",
          contract.attemptID == attemptID,
          contract.commands.count == finalManifestValidationIDs.count,
          contract.rowSets.toolchainValidation == toolchainValidationInputIDs,
          contract.rowSets.cp02Acceptance == cp02AcceptanceInputIDs,
          contract.rowSets.finalManifest == finalManifestValidationIDs,
          contract.commands.map(\.id) == finalManifestValidationIDs,
          contract.commands.enumerated().allSatisfy({ index, row in
              row.index == index && row.dependsOn == (index == 0 ? [] : [contract.commands[index - 1].id])
          }),
          contract.swiftSources.contains("Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift") else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "tracked fixed-DAG contract failed native structural validation"])
    }
    func expand(_ value: String) throws -> String {
        let expanded = value
            .replacingOccurrences(of: "${ATTEMPT_DIR}", with: attemptDir)
            .replacingOccurrences(of: "${REPO_ROOT}", with: repoRoot)
        guard !expanded.contains("${") else {
            throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "unexpanded or unsupported fixed-DAG placeholder in \(value)"])
        }
        return expanded
    }
    let rows = try contract.commands.map { row in
        CommandSpec(
            index: row.index,
            id: row.id,
            target: row.target,
            argv: try row.argv.map(expand),
            timeoutSeconds: row.timeoutSeconds,
            reportPath: try expand(row.reportPath),
            dependsOn: row.dependsOn,
            expectedOutputs: try row.expectedOutputs.map(expand)
        )
    }
    guard rows.allSatisfy({ row in
        row.reportPath.hasPrefix(attemptDir + "/reports/")
            && row.expectedOutputs.allSatisfy({ $0.hasPrefix(attemptDir + "/") })
    }) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "expanded fixed-DAG evidence path escapes the attempt directory"])
    }
    let canonicalPlan = try JSONDecoder().decode(PythonCompatibleJSONValue.self, from: raw)
    guard case .object(let canonicalPlanObject) = canonicalPlan,
          let canonicalCommands = canonicalPlanObject["commands"] else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "tracked fixed-DAG canonical JSON shape is malformed"])
    }
    let dagData = try canonicalJSONData(canonicalCommands)
    let planData = try canonicalJSONData(canonicalPlan)
    return LaunchPlan(
        attemptID: attemptID,
        attemptDir: attemptDir,
        logPath: logPath,
        dagHash: sha256Data(dagData),
        fixedPlanHash: sha256Data(planData),
        protectedPaths: contract.protectedPaths,
        reviewedInputs: contract.reviewedInputs,
        swiftSources: contract.swiftSources,
        commands: rows
    )
}

func makeFreshAttemptDirectory(_ path: String) throws {
    try secureEvidenceRoot().createExclusiveDirectory(absolutePath: path)
}

func validateStaticEvidenceManifest(plan: LaunchPlan) throws {
    let manifest = try jsonObject(contentManifestPath)
    guard manifest["status"] as? String == "AUDIT_READY" else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "content manifest is not AUDIT_READY"])
    }
    guard manifest["production_launcher_source_sha256"] as? String == (try sha256File(productionSourcePath)) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "production launcher source hash drift"])
    }
    guard manifest["production_launcher_binary_sha256"] as? String == (try sha256File(productionBinaryPath)) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "production launcher binary hash drift"])
    }
    guard manifest["frozen_dag_sha256"] as? String == plan.dagHash else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "native launcher DAG hash drift"])
    }
    guard manifest["fixed_plan_sha256"] as? String == plan.fixedPlanHash else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "native fixed plan hash drift"])
    }
    guard let sourceHashes = manifest["swift_source_sha256"] as? [String: String],
          Set(sourceHashes.keys) == Set(plan.swiftSources),
          try plan.swiftSources.allSatisfy({ relative in
              sourceHashes[relative] == (try sha256File("\(repoRoot)/\(relative)"))
          }) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "native Swift source inventory/hash drift"])
    }
    let audit = try jsonObject(staticAuditPath)
    guard audit["status"] as? String == "passed" else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "static audit is not passed"])
    }
    guard manifest["static_audit_sha256"] as? String == (try sha256File(staticAuditPath)) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "static audit hash drift"])
    }
    guard manifest["frozen_proof_manifest_sha256"] as? String == (try sha256File(frozenProofManifestPath)) else {
        throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "frozen proof manifest hash drift"])
    }
}

func runOutput(_ argv: [String], timeout: TimeInterval = 30) throws -> (Int32, String, String) {
    let result = try runBoundedCommand(argv, timeout: timeout)
    return (result.exitCode, result.stdout, result.stderr)
}

func gitHeadCommit() throws -> String {
    let (status, stdout, stderr) = try runOutput(["/usr/bin/git", "-C", repoRoot, "rev-parse", "HEAD"], timeout: 30)
    if status != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git rev-parse HEAD failed: \(stderr)"])
    }
    return stdout.trimmingCharacters(in: .whitespacesAndNewlines)
}

func gitHeadTree() throws -> String {
    let (status, stdout, stderr) = try runOutput(["/usr/bin/git", "-C", repoRoot, "rev-parse", "HEAD^{tree}"], timeout: 30)
    if status != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git rev-parse HEAD^{tree} failed: \(stderr)"])
    }
    return stdout.trimmingCharacters(in: .whitespacesAndNewlines)
}

func gitBranchTip() throws -> String {
    let (status, stdout, stderr) = try runOutput(["/usr/bin/git", "-C", repoRoot, "rev-parse", "@{upstream}"], timeout: 30)
    if status != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git upstream branch tip lookup failed: \(stderr)"])
    }
    return stdout.trimmingCharacters(in: .whitespacesAndNewlines)
}

func validateProtectedPathContract(_ protectedPaths: [String]) throws {
    guard protectedPaths == exactProtectedPaths,
          Set(protectedPaths).count == protectedPaths.count,
          protectedPaths.allSatisfy({ value in
              !value.isEmpty && !value.hasPrefix("/") && !value.split(separator: "/").contains("..")
          }) else {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "fixed-DAG protected-path inventory does not exactly match the native reviewed contract"])
    }
}

func validateCleanReviewedInputs(plan: LaunchPlan) throws {
    try validateProtectedPathContract(plan.protectedPaths)
    let scopes = Array(Set(
        plan.protectedPaths
            + plan.reviewedInputs
            + ["Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md"]
    )).sorted()
    let statusArgv = [
        "/usr/bin/git", "-C", repoRoot, "status", "--porcelain=v1", "-z",
        "--untracked-files=all", "--",
    ] + scopes
    let (status, stdout, stderr) = try runOutput(statusArgv, timeout: 30)
    if status != 0 || !stdout.isEmpty {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "reviewed/protected inputs are not clean before target launch"])
    }
    let diffArgv = [
        "/usr/bin/git", "-C", repoRoot, "diff", "--name-only", "-z", "HEAD", "--",
    ] + scopes
    let (diffStatus, diffStdout, diffStderr) = try runOutput(diffArgv, timeout: 30)
    if diffStatus != 0 || !diffStdout.isEmpty {
        let diagnostic = diffStatus != 0 ? (diffStderr.isEmpty ? stderr : diffStderr) : "tracked protected input drift"
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "reviewed/protected input diff check failed before target launch: \(diagnostic)"])
    }
}

func validateNoForkSandboxExecutable() throws -> [String: Any] {
    var statBuffer = stat()
    guard lstat(noForkSandboxExecutable, &statBuffer) == 0,
          (statBuffer.st_mode & S_IFMT) == S_IFREG else {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "security-critical sandbox-exec path is missing, symlinked, or non-regular"])
    }
    let executableSHA256 = try sha256File(noForkSandboxExecutable)
    guard executableSHA256 == noForkSandboxExecutableSHA256 else {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "security-critical sandbox-exec SHA-256 drift"])
    }
    let verify = try runOutput(["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", noForkSandboxExecutable], timeout: 30)
    let display = try runOutput(["/usr/bin/codesign", "-dv", "--verbose=4", noForkSandboxExecutable], timeout: 30)
    let verifyText = verify.1 + verify.2
    let displayText = display.1 + display.2
    guard verify.0 == 0,
          verifyText.contains("valid on disk"),
          verifyText.contains("satisfies its Designated Requirement"),
          display.0 == 0,
          displayText.contains("Identifier=\(noForkSandboxCodeIdentifier)"),
          displayText.contains("Platform identifier=\(noForkSandboxPlatformIdentifier)") else {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "security-critical sandbox-exec code-signing identity failed exact validation"])
    }
    return [
        "path": noForkSandboxExecutable,
        "sha256": executableSHA256,
        "code_identifier": noForkSandboxCodeIdentifier,
        "platform_identifier": noForkSandboxPlatformIdentifier,
        "profile": noForkSandboxProfile,
        "profile_sha256": noForkSandboxProfileSHA256,
        "codesign_verified": true,
    ]
}

func validateToolchainMetadataBeforeTargets() throws -> [[String: Any]] {
    _ = try validateNoForkSandboxExecutable()
    struct Check {
        let label: String
        let argv: [String]
        let accepted: Set<Int32>
        let required: [String]
    }
    let blender = "/Applications/Blender.app"
    let blenderExe = "\(blender)/Contents/MacOS/Blender"
    let inkscape = "/Applications/Inkscape.app"
    let inkscapeExe = "\(inkscape)/Contents/MacOS/inkscape"
    let icon = "/Users/miyawaki/Applications/Icon Composer 2 Beta.app"
    let iconExe = "\(icon)/Contents/MacOS/Icon Composer"
    let ictool = "\(icon)/Contents/Executables/ictool"
    let iconDMG = "\(repoRoot)/.build/app-icon-calibration/01/installers/Icon_Composer_2_beta_4.dmg"
    let checks: [Check] = [
        Check(label: "sandbox-exec-sha256", argv: ["/usr/bin/shasum", "-a", "256", noForkSandboxExecutable], accepted: [0], required: [noForkSandboxExecutableSHA256]),
        Check(label: "sandbox-exec-codesign-verify", argv: ["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", noForkSandboxExecutable], accepted: [0], required: ["valid on disk", "satisfies its Designated Requirement"]),
        Check(label: "sandbox-exec-codesign-display", argv: ["/usr/bin/codesign", "-dv", "--verbose=4", noForkSandboxExecutable], accepted: [0], required: ["Identifier=\(noForkSandboxCodeIdentifier)", "Platform identifier=\(noForkSandboxPlatformIdentifier)"]),
        Check(label: "darwin-host", argv: ["/usr/bin/uname", "-s"], accepted: [0], required: ["Darwin"]),
        Check(label: "arm64-host", argv: ["/usr/bin/uname", "-m"], accepted: [0], required: ["arm64"]),
        Check(label: "blender-bundle-id", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "\(blender)/Contents/Info.plist"], accepted: [0], required: ["org.blenderfoundation.blender"]),
        Check(label: "blender-short-version", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleShortVersionString", "\(blender)/Contents/Info.plist"], accepted: [0], required: ["5.2.0"]),
        Check(label: "blender-file", argv: ["/usr/bin/file", blenderExe], accepted: [0], required: ["Mach-O 64-bit executable arm64"]),
        Check(label: "blender-sha256", argv: ["/usr/bin/shasum", "-a", "256", blenderExe], accepted: [0], required: ["60ba7a9b6743f7acf101274361fa76409e382ae07cd2007ce07dea30f6b129f2"]),
        Check(label: "blender-codesign-verify", argv: ["/usr/bin/codesign", "--verify", "--deep", "--strict", "--verbose=2", blender], accepted: [0], required: ["valid on disk", "satisfies its Designated Requirement"]),
        Check(label: "blender-codesign-display", argv: ["/usr/bin/codesign", "-dv", "--verbose=4", blender], accepted: [0], required: ["Identifier=org.blenderfoundation.blender", "TeamIdentifier=68UA947AUU"]),
        Check(label: "blender-spctl", argv: ["/usr/sbin/spctl", "--assess", "--type", "execute", "--verbose=4", blender], accepted: [0], required: ["accepted"]),
        Check(label: "blender-cask", argv: ["/opt/homebrew/bin/brew", "info", "--cask", "--json=v2", "blender"], accepted: [0], required: ["\"version\"", "5.2.0", "https://download.blender.org/release/Blender5.2/blender-5.2.0-macos-arm64.dmg", "ed4d8390166dec5ea0a2813a03db6221f206ce016442be7f59f41d760972568a"]),
        Check(label: "inkscape-bundle-id", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "\(inkscape)/Contents/Info.plist"], accepted: [0], required: ["org.inkscape.Inkscape"]),
        Check(label: "inkscape-short-version", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleShortVersionString", "\(inkscape)/Contents/Info.plist"], accepted: [0], required: ["1.4.4"]),
        Check(label: "inkscape-file", argv: ["/usr/bin/file", inkscapeExe], accepted: [0], required: ["arm64"]),
        Check(label: "inkscape-sha256", argv: ["/usr/bin/shasum", "-a", "256", inkscapeExe], accepted: [0], required: ["bc6f69314a2da068749dbd5c5e8e41948be63f81b60e5e171c1a01174ba1518d"]),
        Check(label: "inkscape-codesign-verify", argv: ["/usr/bin/codesign", "--verify", "--deep", "--strict", "--verbose=2", inkscape], accepted: [0], required: ["valid on disk", "satisfies its Designated Requirement"]),
        Check(label: "inkscape-codesign-display", argv: ["/usr/bin/codesign", "-dv", "--verbose=4", inkscape], accepted: [0], required: ["Identifier=org.inkscape.Inkscape", "TeamIdentifier=SW3D6BB6A6"]),
        Check(label: "inkscape-spctl", argv: ["/usr/sbin/spctl", "--assess", "--type", "execute", "--verbose=4", inkscape], accepted: [0], required: ["accepted"]),
        Check(label: "inkscape-cask", argv: ["/opt/homebrew/bin/brew", "info", "--cask", "--json=v2", "inkscape"], accepted: [0], required: ["\"version\"", "1.4.4", "https://media.inkscape.org/dl/resources/file/Inkscape-1.4.4_arm64.dmg", "eacca94ab01e59467cdd5452a2867c3734450f9a4cfb3346956cc9b07f34f3f1"]),
        Check(label: "icon-bundle-id", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "\(icon)/Contents/Info.plist"], accepted: [0], required: ["com.apple.IconComposer"]),
        Check(label: "icon-short-version", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleShortVersionString", "\(icon)/Contents/Info.plist"], accepted: [0], required: ["2.0"]),
        Check(label: "icon-build", argv: ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleVersion", "\(icon)/Contents/Info.plist"], accepted: [0], required: ["121"]),
        Check(label: "icon-file", argv: ["/usr/bin/file", iconExe], accepted: [0], required: ["arm64"]),
        Check(label: "icon-sha256", argv: ["/usr/bin/shasum", "-a", "256", iconExe], accepted: [0], required: ["85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91"]),
        Check(label: "icon-codesign-verify", argv: ["/usr/bin/codesign", "--verify", "--deep", "--strict", "--verbose=2", icon], accepted: [0], required: ["valid on disk", "satisfies its Designated Requirement"]),
        Check(label: "icon-codesign-display", argv: ["/usr/bin/codesign", "-dv", "--verbose=4", icon], accepted: [0], required: ["Identifier=com.apple.IconComposer", "TeamIdentifier=59GAB85EFG"]),
        Check(label: "icon-spctl-valid-code", argv: ["/usr/sbin/spctl", "--assess", "--type", "execute", "--verbose=4", icon], accepted: [0, 3], required: ["code is valid"]),
        Check(label: "icon-dmg-sha256", argv: ["/usr/bin/shasum", "-a", "256", iconDMG], accepted: [0], required: ["46d1ad52054d75269d42615975e0ff1581a6c45c8fb1d38f9aec8f8160679e06"]),
        Check(label: "ictool-file", argv: ["/usr/bin/file", ictool], accepted: [0], required: ["arm64"]),
        Check(label: "ictool-sha256", argv: ["/usr/bin/shasum", "-a", "256", ictool], accepted: [0], required: ["4b50b1ad7e24d8547c2d3cafda88b2c5c1a77dae0d24451849f4dd69f86fe7af"]),
        Check(label: "ictool-codesign-verify", argv: ["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", ictool], accepted: [0], required: ["valid on disk", "satisfies its Designated Requirement"]),
        Check(label: "ictool-codesign-display", argv: ["/usr/bin/codesign", "-dv", "--verbose=4", ictool], accepted: [0], required: ["Identifier=com.apple.IconComposerTool", "TeamIdentifier=59GAB85EFG"]),
        Check(label: "declared-ictool-generation-27", argv: ["/usr/bin/grep", "-F", "--", "--design-generation <26 or 27>", "\(calibrationRoot)/toolchain-lock.json"], accepted: [0], required: ["--design-generation <26 or 27>"]),
    ]
    var evidence: [[String: Any]] = []
    for check in checks {
        let (code, stdout, stderr) = try runOutput(check.argv, timeout: 120)
        let combined = stdout + "\n" + stderr
        var failures: [String] = []
        if !check.accepted.contains(code) {
            failures.append("exit code \(code) not in \(Array(check.accepted).sorted())")
        }
        for needle in check.required {
            if !combined.contains(needle) {
                failures.append("missing \(needle)")
            }
        }
        let row: [String: Any] = [
            "label": check.label,
            "argv": check.argv,
            "exit_code": code,
            "accepted_exit_codes": Array(check.accepted).sorted(),
            "required_text": check.required,
            "stdout_sha256": sha256Data(Data(stdout.utf8)),
            "stderr_sha256": sha256Data(Data(stderr.utf8)),
            "status": failures.isEmpty ? "passed" : "failed",
            "failures": failures,
        ]
        evidence.append(row)
        if !failures.isEmpty {
            throw NSError(domain: "cal02", code: 5, userInfo: [NSLocalizedDescriptionKey: "strict pre-target toolchain metadata failed for \(check.label): \(failures.joined(separator: "; "))"])
        }
    }
    return evidence
}

func relativeToRepo(_ path: String) throws -> String {
    let canonical = try canonicalExistingPath(path)
    let root = try canonicalExistingPath(repoRoot)
    guard canonical.hasPrefix(root + "/") else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "path is outside repo: \(path)"])
    }
    return String(canonical.dropFirst(root.count + 1))
}

func gitBlobForRepoPath(_ rel: String) throws -> String {
    let (code, stdout, stderr) = try runOutput(
        ["/usr/bin/git", "-C", repoRoot, "ls-tree", "-z", "HEAD", "--", rel],
        timeout: 30
    )
    if code != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree failed for \(rel): \(stderr)"])
    }
    let records = stdout.split(separator: "\0", omittingEmptySubsequences: true)
    guard records.count == 1 else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree expected exactly one record for \(rel), observed \(records.count)"])
    }
    let record = String(records[0])
    guard let tab = record.firstIndex(of: "\t") else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree malformed record without TAB for \(rel): \(record)"])
    }
    let header = record[..<tab]
    let path = String(record[record.index(after: tab)...])
    guard path == rel else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree unexpected path for \(rel): \(path)"])
    }
    let headerParts = header.split(separator: " ")
    guard headerParts.count == 3, headerParts[1] == "blob" else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree malformed blob header for \(rel): \(header)"])
    }
    return String(headerParts[2])
}

func validateReviewedInputTree(_ plan: LaunchPlan) throws -> [[String: String]] {
    var rows: [[String: String]] = []
    for relative in plan.reviewedInputs.sorted() {
        let absolute = "\(repoRoot)/\(relative)"
        let canonical = try canonicalExistingPath(absolute)
        guard canonical == absolute else {
            throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "reviewed input is a symlink or alias: \(relative)"])
        }
        var statBuffer = stat()
        guard lstat(absolute, &statBuffer) == 0, (statBuffer.st_mode & S_IFMT) == S_IFREG else {
            throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "reviewed input is not a regular file: \(relative)"])
        }
        let expectedBlob = try gitBlobForRepoPath(relative)
        let (hashCode, observedBlob, hashError) = try runOutput(["/usr/bin/git", "-C", repoRoot, "hash-object", "--", relative], timeout: 30)
        guard hashCode == 0, observedBlob.trimmingCharacters(in: .whitespacesAndNewlines) == expectedBlob else {
            throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "reviewed input differs from HEAD: \(relative): \(hashError)"])
        }
        rows.append([
            "path": relative,
            "sha256": try sha256File(absolute),
            "git_blob": expectedBlob,
        ])
    }
    return rows
}

func strictSHA256(_ value: String, label: String) throws -> String {
    let valid = value.count == 64 && value.utf8.allSatisfy { byte in
        (48...57).contains(byte) || (97...102).contains(byte)
    }
    guard valid else {
        throw NSError(domain: "cal02.review-authorization", code: 40, userInfo: [NSLocalizedDescriptionKey: "\(label) is not a lowercase SHA-256"])
    }
    return value
}

func decodeCanonicalJSON<T: Codable>(_ type: T.Type, from data: Data, label: String) throws -> T {
    let value = try JSONDecoder().decode(type, from: data)
    let canonical = try canonicalJSONData(value)
    guard data == canonical || data == canonical + Data("\n".utf8) else {
        throw NSError(
            domain: "cal02.review-authorization",
            code: 40,
            userInfo: [NSLocalizedDescriptionKey: "\(label) is not exact canonical JSON"]
        )
    }
    return value
}

func requireString(_ object: [String: Any], _ key: String, equals expected: String, label: String) throws {
    guard object[key] as? String == expected else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label).\(key) mismatch"])
    }
}

func requireEmptyFailures(_ object: [String: Any], label: String) throws {
    guard let failures = object["failures"] as? [Any], failures.isEmpty else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) does not contain an empty failures array"])
    }
}

func readExternalRegularFile(_ path: String, maximumBytes: Int) throws -> Data {
    let fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)
    guard fd >= 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "open external review evidence failed for \(path)"])
    }
    defer { close(fd) }
    var statBuffer = stat()
    guard fstat(fd, &statBuffer) == 0,
          (statBuffer.st_mode & S_IFMT) == S_IFREG,
          statBuffer.st_size >= 0,
          statBuffer.st_size <= maximumBytes else {
        throw NSError(domain: "cal02.review-authorization", code: 41, userInfo: [NSLocalizedDescriptionKey: "external review evidence is not a bounded regular file: \(path)"])
    }
    var output = Data()
    var buffer = [UInt8](repeating: 0, count: 16 * 1024)
    while true {
        let count = Darwin.read(fd, &buffer, buffer.count)
        if count < 0 {
            if errno == EINTR { continue }
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "read external review evidence failed for \(path)"])
        }
        if count == 0 { break }
        output.append(contentsOf: buffer.prefix(count))
        guard output.count <= maximumBytes else {
            throw NSError(domain: "cal02.review-authorization", code: 41, userInfo: [NSLocalizedDescriptionKey: "external review evidence grew beyond its bound: \(path)"])
        }
    }
    return output
}

func parseUTCDate(_ value: String, label: String) throws -> Date {
    let formatter = ISO8601DateFormatter()
    formatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
    if let date = formatter.date(from: value) { return date }
    formatter.formatOptions = [.withInternetDateTime]
    guard let date = formatter.date(from: value) else {
        throw NSError(domain: "cal02.review-authorization", code: 42, userInfo: [NSLocalizedDescriptionKey: "\(label) is not an ISO-8601 timestamp"])
    }
    return date
}

func verifyReviewSignature(authorizationPath: String, signaturePath: String) throws -> (authorization: Data, signature: Data, allowedSignersSHA256: String) {
    let authorizationData = try readExternalRegularFile(authorizationPath, maximumBytes: 1024 * 1024)
    let signatureData = try readExternalRegularFile(signaturePath, maximumBytes: 1024 * 1024)
    guard String(data: signatureData, encoding: .utf8)?.contains("BEGIN SSH SIGNATURE") == true else {
        throw NSError(domain: "cal02.review-authorization", code: 43, userInfo: [NSLocalizedDescriptionKey: "review signature is not an armored SSH signature"])
    }
    let snapshotRoot = "\(repoRoot)/.build/app-icon-calibration/02/review-authorization-snapshots"
    try secureEvidenceRoot().ensureDirectory(absolutePath: snapshotRoot)
    let snapshotID = "\(getpid())-\(UUID().uuidString)"
    let authorizationSnapshotPath = "\(snapshotRoot)/authorization-\(snapshotID).json"
    let signatureSnapshotPath = "\(snapshotRoot)/signature-\(snapshotID).sig"
    let allowedSignersSnapshotPath = "\(snapshotRoot)/allowed-signers-\(snapshotID)"
    let allowedSignersData = try secureEvidenceRoot().readExistingFile(absolutePath: reviewAllowedSignersPath, maximumBytes: 1024 * 1024)
    try secureEvidenceRoot().createExclusiveFile(absolutePath: authorizationSnapshotPath, data: authorizationData)
    try secureEvidenceRoot().createExclusiveFile(absolutePath: signatureSnapshotPath, data: signatureData)
    try secureEvidenceRoot().createExclusiveFile(absolutePath: allowedSignersSnapshotPath, data: allowedSignersData)
    let signerRelative = "Resources/AppIconConcepts/Calibration/02/review/stage0-review-allowed-signers"
    let expectedSignerBlob = try gitBlobForRepoPath(signerRelative)
    let signerBlobResult = try runBoundedCommand(
        ["/usr/bin/git", "-C", repoRoot, "hash-object", "--", allowedSignersSnapshotPath],
        timeout: 15,
        outputLimitBytes: 1024 * 1024
    )
    guard signerBlobResult.exitCode == 0,
          signerBlobResult.stdout.trimmingCharacters(in: .whitespacesAndNewlines) == expectedSignerBlob else {
        throw NSError(domain: "cal02.review-authorization", code: 43, userInfo: [NSLocalizedDescriptionKey: "snapshotted allowed-signers bytes differ from the reviewed Git blob"])
    }
    let command = [
        "/usr/bin/ssh-keygen", "-Y", "verify",
        "-f", allowedSignersSnapshotPath,
        "-I", reviewAuthorizationPrincipal,
        "-n", reviewAuthorizationNamespace,
        "-s", signatureSnapshotPath,
    ]
    let result = try runBoundedCommand(
        command,
        timeout: 15,
        outputLimitBytes: 1024 * 1024,
        standardInputPath: authorizationSnapshotPath
    )
    guard result.exitCode == 0, (result.stdout + result.stderr).contains("Good") else {
        throw NSError(domain: "cal02.review-authorization", code: 43, userInfo: [NSLocalizedDescriptionKey: "external review signature verification failed: \(result.stdout) \(result.stderr)"])
    }
    return (authorizationData, signatureData, sha256Data(allowedSignersData))
}

func validateTargetObserver(_ observer: [String: Any], label: String) throws -> [[String: Any]] {
    try requireEmptyFailures(observer, label: label)
    guard let baseline = observer["baseline"] as? [[String: Any]],
          let sampleCount = (observer["sample_count"] as? NSNumber)?.intValue, sampleCount > 0,
          let samples = observer["samples"] as? [[String: Any]], samples.count == sampleCount,
          let maxGap = (observer["max_observed_gap_seconds"] as? NSNumber)?.doubleValue,
          let allowedGap = (observer["max_sample_gap_seconds"] as? NSNumber)?.doubleValue,
          allowedGap > 0, allowedGap <= maxSampleGapSeconds,
          maxGap <= allowedGap else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) does not prove a continuous exact-baseline interval"])
    }
    guard let baselineHash = observer["baseline_sha256"] as? String else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) lacks its baseline digest"])
    }
    _ = try strictSHA256(baselineHash, label: "\(label).baseline_sha256")
    let baselineBytes = try JSONSerialization.data(withJSONObject: baseline, options: [.sortedKeys, .withoutEscapingSlashes])
    guard sha256Data(baselineBytes) == baselineHash,
          samples.allSatisfy({ row in
              row["matches_baseline"] as? Bool == true
                  && row["observed_sha256"] as? String == baselineHash
                  && row["error"] == nil
          }) else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) observed target-process baseline drift or an unresolved identity sample"])
    }
    return baseline
}

func validateBoundStream(
    _ stream: [String: Any],
    expectedRelativePath: String,
    bundlePath: String,
    label: String
) throws {
    guard stream["path"] as? String == expectedRelativePath,
          let expectedHash = stream["sha256"] as? String,
          let expectedSize = (stream["size"] as? NSNumber)?.intValue,
          expectedSize >= 0 else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) stream metadata mismatch"])
    }
    _ = try strictSHA256(expectedHash, label: "\(label).sha256")
    let bytes = try secureEvidenceRoot().readExistingFile(
        absolutePath: "\(bundlePath)/\(expectedRelativePath)",
        maximumBytes: 64 * 1024 * 1024
    )
    guard bytes.count == expectedSize, sha256Data(bytes) == expectedHash else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(label) stream bytes do not match bundle.json"])
    }
}

func expandedPreflightRows(bundlePath: String) throws -> [[String: Any]] {
    let root = try jsonObject(fixedDAGPath)
    guard let preflight = root["preflight"] as? [String: Any],
          let rows = preflight["commands"] as? [[String: Any]], !rows.isEmpty else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "tracked preflight command plan is missing"])
    }
    return try rows.map { row in
        guard Set(row.keys) == ["argv", "expected_outputs", "id", "timeout_seconds"],
              let id = row["id"] as? String,
              let argv = row["argv"] as? [String],
              let expectedOutputs = row["expected_outputs"] as? [String],
              let timeout = (row["timeout_seconds"] as? NSNumber)?.intValue else {
            throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "tracked preflight command row is malformed"])
        }
        func expand(_ value: String) throws -> String {
            let expanded = value
                .replacingOccurrences(of: "${REPO_ROOT}", with: repoRoot)
                .replacingOccurrences(of: "${BUNDLE_DIR}", with: bundlePath)
            guard !expanded.contains("${") else {
                throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "unsupported preflight placeholder in \(value)"])
            }
            return expanded
        }
        return [
            "id": id,
            "argv": try argv.map(expand),
            "timeout_seconds": timeout,
            "expected_outputs": try expectedOutputs.map(expand),
        ]
    }
}

func validatePreflightCommandEvidence(_ bundle: [String: Any], bundlePath: String) throws {
    let expectedRows = try expandedPreflightRows(bundlePath: bundlePath)
    guard let commandPlan = bundle["command_plan"] as? [[String: Any]],
          let resultRows = bundle["commands"] as? [[String: Any]],
          commandPlan.count == expectedRows.count,
          resultRows.count == expectedRows.count else {
        throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "sealed preflight command coverage is incomplete"])
    }
    for index in expectedRows.indices {
        let expected = expectedRows[index]
        let planRow = commandPlan[index]
        let result = resultRows[index]
        guard planRow["id"] as? String == expected["id"] as? String,
              planRow["argv"] as? [String] == expected["argv"] as? [String],
              (planRow["timeout_seconds"] as? NSNumber)?.intValue == expected["timeout_seconds"] as? Int,
              planRow["expected_outputs"] as? [String] == expected["expected_outputs"] as? [String],
              result["id"] as? String == expected["id"] as? String,
              result["argv"] as? [String] == expected["argv"] as? [String],
              (result["timeout_seconds"] as? NSNumber)?.intValue == expected["timeout_seconds"] as? Int,
              result["status"] as? String == "passed",
              (result["exit_code"] as? NSNumber)?.intValue == 0,
              result["timed_out"] as? Bool == false,
              let commandID = expected["id"] as? String,
              let stdout = result["stdout"] as? [String: Any],
              let stderr = result["stderr"] as? [String: Any] else {
            throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "sealed preflight command row \(index) does not exactly match the tracked plan"])
        }
        try validateBoundStream(stdout, expectedRelativePath: "streams/\(commandID).stdout", bundlePath: bundlePath, label: "\(commandID).stdout")
        try validateBoundStream(stderr, expectedRelativePath: "streams/\(commandID).stderr", bundlePath: bundlePath, label: "\(commandID).stderr")
        let expectedOutputPaths = expected["expected_outputs"] as? [String] ?? []
        let outputRows = result["outputs"] as? [[String: Any]] ?? []
        guard outputRows.count == expectedOutputPaths.count else {
            throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(commandID) output evidence count mismatch"])
        }
        for (outputIndex, absolutePath) in expectedOutputPaths.enumerated() {
            guard absolutePath.hasPrefix(bundlePath + "/"),
                  absolutePath.count > bundlePath.count + 1 else {
                throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(commandID) expected output escapes bundle"])
            }
            let relative = String(absolutePath.dropFirst(bundlePath.count + 1))
            let row = outputRows[outputIndex]
            guard row["path"] as? String == relative,
                  row["safe_regular_file"] as? Bool == true,
                  let expectedHash = row["sha256"] as? String,
                  let expectedSize = (row["size"] as? NSNumber)?.intValue,
                  expectedSize >= 0 else {
                throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(commandID) output evidence is malformed"])
            }
            let bytes = try secureEvidenceRoot().readExistingFile(absolutePath: absolutePath, maximumBytes: 512 * 1024 * 1024)
            guard bytes.count == expectedSize, sha256Data(bytes) == expectedHash else {
                throw NSError(domain: "cal02.review-authorization", code: 45, userInfo: [NSLocalizedDescriptionKey: "\(commandID) output bytes do not match bundle evidence"])
            }
        }
    }
}

func validateIndependentVerdict(
    path: String,
    expectedPath: String,
    expectedSHA256: String,
    expectedVerdictID: String,
    expectedReviewer: String,
    capsule: ReviewAuthorizationCapsule
) throws -> IndependentReviewVerdict {
    guard path == expectedPath else {
        throw NSError(domain: "cal02.review-authorization", code: 46, userInfo: [NSLocalizedDescriptionKey: "review verdict path is not the canonical nonce-bound path for \(expectedReviewer)"])
    }
    let bytes = try secureEvidenceRoot().readExistingFile(absolutePath: path, maximumBytes: 1024 * 1024)
    guard sha256Data(bytes) == expectedSHA256 else {
        throw NSError(domain: "cal02.review-authorization", code: 46, userInfo: [NSLocalizedDescriptionKey: "review verdict bytes do not match signed hash for \(expectedReviewer)"])
    }
    let verdict = try decodeCanonicalJSON(IndependentReviewVerdict.self, from: bytes, label: "\(expectedReviewer) verdict")
    guard verdict.schemaVersion == 1,
          verdict.verdictID == expectedVerdictID,
          verdict.reviewerIdentity == expectedReviewer,
          verdict.status == "PASS",
          verdict.gitCommit == capsule.gitCommit,
          verdict.gitTree == capsule.gitTree,
          verdict.fixedPlanSHA256 == capsule.fixedPlanSHA256,
          verdict.fixedDAGSHA256 == capsule.fixedDAGSHA256,
          verdict.productionBinarySHA256 == capsule.productionBinarySHA256,
          verdict.sealedPreflightSHA256 == capsule.sealedPreflightSHA256 else {
        throw NSError(domain: "cal02.review-authorization", code: 46, userInfo: [NSLocalizedDescriptionKey: "review verdict does not name the exact PASS state for \(expectedReviewer)"])
    }
    return verdict
}

func validateExternalDependencySnapshot(_ snapshot: [String: Any], label: String) throws {
    let expectedKeys: Set<String> = [
        "root", "head", "tree", "status_porcelain_z_sha256", "dirty_paths",
        "dirty_entries", "policy", "snapshot_sha256",
    ]
    guard Set(snapshot.keys) == expectedKeys,
          snapshot["root"] as? String == "/Users/miyawaki/tools/apple-app-tools",
          let head = snapshot["head"] as? String, head.count == 40,
          let tree = snapshot["tree"] as? String, tree.count == 40,
          let statusHash = snapshot["status_porcelain_z_sha256"] as? String,
          let dirtyPaths = snapshot["dirty_paths"] as? [String],
          let dirtyEntries = snapshot["dirty_entries"] as? [[String: Any]],
          dirtyPaths.count == dirtyEntries.count,
          snapshot["policy"] as? String == "user-owned dirty checkout; read-only provenance for swift test",
          let snapshotHash = snapshot["snapshot_sha256"] as? String else {
        throw NSError(domain: "cal02.review-authorization", code: 48, userInfo: [NSLocalizedDescriptionKey: "\(label) has an invalid external-dependency snapshot shape"])
    }
    _ = try strictSHA256(statusHash, label: "\(label).status_porcelain_z_sha256")
    _ = try strictSHA256(snapshotHash, label: "\(label).snapshot_sha256")
    guard dirtyPaths == dirtyPaths.sorted(),
          Set(dirtyPaths).count == dirtyPaths.count else {
        throw NSError(domain: "cal02.review-authorization", code: 48, userInfo: [NSLocalizedDescriptionKey: "\(label) dirty path inventory is not exact and ordered"])
    }
    for (index, entry) in dirtyEntries.enumerated() {
        guard Set(entry.keys) == ["path", "kind", "size", "sha256", "symlink_target"],
              entry["path"] as? String == dirtyPaths[index],
              let kind = entry["kind"] as? String,
              ["file", "symlink", "missing"].contains(kind) else {
            throw NSError(domain: "cal02.review-authorization", code: 48, userInfo: [NSLocalizedDescriptionKey: "\(label) dirty entry \(index) is malformed"])
        }
        if kind == "file" {
            guard let hash = entry["sha256"] as? String,
                  (entry["size"] as? NSNumber)?.intValue ?? -1 >= 0,
                  entry["symlink_target"] is NSNull else {
                throw NSError(domain: "cal02.review-authorization", code: 48, userInfo: [NSLocalizedDescriptionKey: "\(label) dirty file entry \(index) is malformed"])
            }
            _ = try strictSHA256(hash, label: "\(label).dirty_entries[\(index)].sha256")
        }
    }
    var unhashed = snapshot
    unhashed.removeValue(forKey: "snapshot_sha256")
    let bytes = try JSONSerialization.data(withJSONObject: unhashed, options: [.sortedKeys, .withoutEscapingSlashes])
    guard sha256Data(bytes) == snapshotHash else {
        throw NSError(domain: "cal02.review-authorization", code: 48, userInfo: [NSLocalizedDescriptionKey: "\(label) snapshot digest does not recompute"])
    }
}

func validateSealedPreflight(
    capsule: ReviewAuthorizationCapsule,
    plan: LaunchPlan
) throws -> [String: Any] {
    let expectedBundlePath = "\(repoRoot)/.build/app-icon-calibration/02/preflight-bundles/preflight-\(capsule.oneUseNonce)"
    guard capsule.sealedPreflightBundlePath == expectedBundlePath,
          try canonicalExistingPath(expectedBundlePath) == expectedBundlePath else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight bundle is not the canonical nonce-bound directory"])
    }
    let sealPath = "\(expectedBundlePath)/SEAL.json"
    let bundleJSONPath = "\(expectedBundlePath)/bundle.json"
    let processInventoryPath = "\(expectedBundlePath)/artifacts/target-process-inventory.json"
    let launcherCopyPath = "\(expectedBundlePath)/artifacts/cal02_stage0_launcher"
    let selftestPath = "\(expectedBundlePath)/artifacts/native-launcher-selftest.json"
    let staticAuditCopyPath = "\(expectedBundlePath)/artifacts/static-audit.json"
    let sealBytes = try secureEvidenceRoot().readExistingFile(absolutePath: sealPath, maximumBytes: 1024 * 1024)
    let bundleBytes = try secureEvidenceRoot().readExistingFile(absolutePath: bundleJSONPath, maximumBytes: 64 * 1024 * 1024)
    let inventoryBytes = try secureEvidenceRoot().readExistingFile(absolutePath: processInventoryPath, maximumBytes: 64 * 1024 * 1024)
    let launcherBytes = try secureEvidenceRoot().readExistingFile(absolutePath: launcherCopyPath, maximumBytes: 512 * 1024 * 1024)
    let selftestBytes = try secureEvidenceRoot().readExistingFile(absolutePath: selftestPath, maximumBytes: 64 * 1024 * 1024)
    let staticAuditBytes = try secureEvidenceRoot().readExistingFile(absolutePath: staticAuditCopyPath, maximumBytes: 64 * 1024 * 1024)
    guard sha256Data(sealBytes) == capsule.sealedPreflightSHA256,
          sha256Data(bundleBytes) == capsule.sealedPreflightBundleManifestSHA256,
          sha256Data(inventoryBytes) == capsule.sealedPreflightProcessInventorySHA256,
          sha256Data(launcherBytes) == capsule.sealedPreflightLauncherBinarySHA256,
          sha256Data(selftestBytes) == capsule.sealedPreflightSelftestSHA256,
          sha256Data(staticAuditBytes) == capsule.sealedPreflightStaticAuditSHA256,
          sha256Data(launcherBytes) == capsule.productionBinarySHA256,
          try sha256File(productionBinaryPath) == capsule.productionBinarySHA256,
          productionBinaryPath == launcherCopyPath else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight artifacts do not match the signed hashes or current executable"])
    }
    let seal = try decodeCanonicalJSON(SealedPreflightSeal.self, from: sealBytes, label: "preflight SEAL.json")
    guard seal.schemaVersion == 1,
          seal.nonce == capsule.oneUseNonce,
          seal.status == "passed",
          seal.bundleJSONSHA256 == capsule.sealedPreflightBundleManifestSHA256 else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "preflight seal is not a passed seal for the signed bundle"])
    }
    guard let bundle = try JSONSerialization.jsonObject(with: bundleBytes) as? [String: Any],
          (bundle["schema_version"] as? NSNumber)?.intValue == 1,
          bundle["bundle_kind"] as? String == "cal02-target-free-preflight-v1",
          bundle["nonce"] as? String == capsule.oneUseNonce,
          bundle["status"] as? String == "passed",
          bundle["production_launcher_executed"] as? Bool == false else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight bundle is not a passed target-free bundle"])
    }
    try requireEmptyFailures(bundle, label: "sealed preflight bundle")
    guard let repo = bundle["repo"] as? [String: Any],
          repo["root"] as? String == repoRoot,
          repo["head"] as? String == capsule.gitCommit,
          repo["tree"] as? String == capsule.gitTree,
          repo["upstream"] as? String == capsule.upstreamCommit,
          let bundlePlan = bundle["plan"] as? [String: Any],
          bundlePlan["path"] as? String == "Resources/AppIconConcepts/Calibration/02/stage0-fixed-dag.json",
          bundlePlan["file_sha256"] as? String == (try sha256File(fixedDAGPath)),
          bundlePlan["canonical_sha256"] as? String == plan.fixedPlanHash,
          bundlePlan["fixed_dag_sha256"] as? String == plan.dagHash else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight repository/plan binding mismatch"])
    }
    guard let reviewedInputs = bundle["reviewed_inputs"] as? [[String: Any]],
          reviewedInputs.count == plan.reviewedInputs.count,
          Set(reviewedInputs.compactMap({ $0["path"] as? String })) == Set(plan.reviewedInputs),
          try reviewedInputs.allSatisfy({ row in
              guard let relative = row["path"] as? String,
                    let hash = row["sha256"] as? String,
                    let size = (row["size"] as? NSNumber)?.intValue else { return false }
              let bytes = try secureEvidenceRoot().readExistingFile(absolutePath: "\(repoRoot)/\(relative)", maximumBytes: 512 * 1024 * 1024)
              return bytes.count == size && sha256Data(bytes) == hash
          }) else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight reviewed-input inventory mismatch"])
    }
    guard let a1 = bundle["a1_namespace"] as? [String: Any], a1["unchanged"] as? Bool == true,
          let externalDependencies = bundle["external_dependencies"] as? [String: Any],
          Set(externalDependencies.keys) == ["apple_app_tools"],
          let appleAppTools = externalDependencies["apple_app_tools"] as? [String: Any],
          Set(appleAppTools.keys) == ["before", "after", "unchanged"],
          appleAppTools["unchanged"] as? Bool == true,
          let appleAppToolsBefore = appleAppTools["before"] as? [String: Any],
          let appleAppToolsAfter = appleAppTools["after"] as? [String: Any],
          let state = bundle["repository_state"] as? [String: Any],
          (state["dirty_paths_before"] as? [Any])?.isEmpty == true,
          (state["dirty_paths_after"] as? [Any])?.isEmpty == true,
          (state["protected_diff_before"] as? [Any])?.isEmpty == true,
          (state["protected_diff_after"] as? [Any])?.isEmpty == true,
          let observer = bundle["target_observer"] as? [String: Any] else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed preflight repository/A1/observer evidence is incomplete"])
    }
    try validateExternalDependencySnapshot(appleAppToolsBefore, label: "apple-app-tools before")
    try validateExternalDependencySnapshot(appleAppToolsAfter, label: "apple-app-tools after")
    let appleBeforeBytes = try JSONSerialization.data(withJSONObject: appleAppToolsBefore, options: [.sortedKeys, .withoutEscapingSlashes])
    let appleAfterBytes = try JSONSerialization.data(withJSONObject: appleAppToolsAfter, options: [.sortedKeys, .withoutEscapingSlashes])
    guard appleBeforeBytes == appleAfterBytes else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "user-owned apple-app-tools provenance changed during sealed preflight"])
    }
    let signedTargetBaseline = try validateTargetObserver(observer, label: "sealed preflight target observer")
    guard let inventory = try JSONSerialization.jsonObject(with: inventoryBytes) as? [String: Any],
          (inventory["schema_version"] as? NSNumber)?.intValue == 1,
          inventory["status"] as? String == "passed" else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "target process inventory artifact is malformed"])
    }
    let inventoryTargetBaseline = try validateTargetObserver(inventory, label: "sealed target process inventory")
    // The standalone artifact adds only its envelope fields. Compare the exact
    // observer payload on both sides, including both sampling-contract values;
    // otherwise validation above can require max_sample_gap_seconds and this
    // equality check can make every valid sealed bundle impossible to accept.
    let inventoryComparable = inventory.filter { $0.key != "schema_version" && $0.key != "status" }
    let inventoryObserverBytes = try JSONSerialization.data(withJSONObject: inventoryComparable, options: [.sortedKeys, .withoutEscapingSlashes])
    let observerComparable = observer
    let observerComparableBytes = try JSONSerialization.data(withJSONObject: observerComparable, options: [.sortedKeys, .withoutEscapingSlashes])
    guard observerComparableBytes == inventoryObserverBytes,
          signedTargetBaseline.count == inventoryTargetBaseline.count else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "standalone target process inventory differs from bundle observer evidence"])
    }
    guard let selftest = try JSONSerialization.jsonObject(with: selftestBytes) as? [String: Any],
          (selftest["schema_version"] as? NSNumber)?.intValue == 1,
          selftest["status"] as? String == "passed",
          selftest["target_invocations_started"] as? Bool == false,
          selftest["production_binary_sha256"] as? String == capsule.productionBinarySHA256,
          let selftestBinaryHash = selftest["binary_sha256"] as? String,
          selftestBinaryHash == (try sha256File(testBinaryPath)) else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed native selftest does not bind the sibling test-only binary and production binary"])
    }
    try requireEmptyFailures(selftest, label: "sealed native selftest")
    guard let staticAudit = try JSONSerialization.jsonObject(with: staticAuditBytes) as? [String: Any],
          (staticAudit["schema_version"] as? NSNumber)?.intValue == 1,
          staticAudit["status"] as? String == "passed" else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "sealed static audit is not passed"])
    }
    try requireEmptyFailures(staticAudit, label: "sealed static audit")
    try validatePreflightCommandEvidence(bundle, bundlePath: expectedBundlePath)
    return [
        "bundle_path": expectedBundlePath,
        "seal_path": sealPath,
        "seal_sha256": capsule.sealedPreflightSHA256,
        "bundle_json_path": bundleJSONPath,
        "bundle_json_sha256": capsule.sealedPreflightBundleManifestSHA256,
        "process_inventory_path": processInventoryPath,
        "process_inventory_sha256": capsule.sealedPreflightProcessInventorySHA256,
        "launcher_copy_path": launcherCopyPath,
        "launcher_copy_sha256": capsule.sealedPreflightLauncherBinarySHA256,
        "selftest_path": selftestPath,
        "selftest_sha256": capsule.sealedPreflightSelftestSHA256,
        "static_audit_path": staticAuditCopyPath,
        "static_audit_sha256": capsule.sealedPreflightStaticAuditSHA256,
        "target_process_baseline": signedTargetBaseline,
    ]
}

func validateReviewAuthorization(
    plan: LaunchPlan,
    authorizationPath: String,
    signaturePath: String,
    gitCommit: String,
    gitTree: String,
    upstreamCommit: String
) throws -> [String: Any] {
    let verified = try verifyReviewSignature(authorizationPath: authorizationPath, signaturePath: signaturePath)
    let raw = verified.authorization
    let capsule = try decodeCanonicalJSON(ReviewAuthorizationCapsule.self, from: raw, label: "review authorization capsule")
    let now = Date()
    let issued = try parseUTCDate(capsule.issuedAt, label: "issued_at")
    let expires = try parseUTCDate(capsule.expiresAt, label: "expires_at")
    guard capsule.schemaVersion == 1,
          capsule.authorizationID == "cal02-stage0-review-authorization-v1",
          capsule.attemptID == plan.attemptID,
          capsule.gitCommit == gitCommit,
          capsule.gitTree == gitTree,
          capsule.upstreamCommit == upstreamCommit,
          capsule.fixedPlanSHA256 == plan.fixedPlanHash,
          capsule.fixedDAGSHA256 == plan.dagHash,
          capsule.productionBinarySHA256 == (try sha256File(productionBinaryPath)),
          capsule.sealedPreflightStatus == "PASS",
          capsule.contractReviewStatus == "PASS",
          capsule.nativeReviewStatus == "PASS",
          capsule.contractReviewerIdentity == "cal02_contract_reaudit",
          capsule.nativeReviewerIdentity == "cal02_native_reaudit",
          Set(capsule.swiftSourceSHA256.keys) == Set(plan.swiftSources),
          try plan.swiftSources.allSatisfy({ capsule.swiftSourceSHA256[$0] == (try sha256File("\(repoRoot)/\($0)")) }),
          capsule.oneUseNonce.count >= 32,
          capsule.oneUseNonce.utf8.allSatisfy({ byte in (48...57).contains(byte) || (97...122).contains(byte) || byte == 45 }),
          issued <= now.addingTimeInterval(60),
          expires > issued,
          expires > now,
          expires.timeIntervalSince(issued) <= 24 * 60 * 60 else {
        throw NSError(domain: "cal02.review-authorization", code: 44, userInfo: [NSLocalizedDescriptionKey: "signed review authorization does not bind the exact runnable state or validity interval"])
    }
    _ = try strictSHA256(capsule.sealedPreflightSHA256, label: "sealed_preflight_sha256")
    _ = try strictSHA256(capsule.sealedPreflightBundleManifestSHA256, label: "sealed_preflight_bundle_manifest_sha256")
    _ = try strictSHA256(capsule.sealedPreflightProcessInventorySHA256, label: "sealed_preflight_process_inventory_sha256")
    _ = try strictSHA256(capsule.sealedPreflightLauncherBinarySHA256, label: "sealed_preflight_launcher_binary_sha256")
    _ = try strictSHA256(capsule.sealedPreflightSelftestSHA256, label: "sealed_preflight_selftest_sha256")
    _ = try strictSHA256(capsule.sealedPreflightStaticAuditSHA256, label: "sealed_preflight_static_audit_sha256")
    guard capsule.sealedPreflightLauncherBinarySHA256 == capsule.productionBinarySHA256 else {
        throw NSError(domain: "cal02.review-authorization", code: 44, userInfo: [NSLocalizedDescriptionKey: "sealed preflight launcher hash does not match the authorized production binary"])
    }
    _ = try strictSHA256(capsule.contractReviewVerdictSHA256, label: "contract_review_verdict_sha256")
    _ = try strictSHA256(capsule.nativeReviewVerdictSHA256, label: "native_review_verdict_sha256")
    let sealedPreflight = try validateSealedPreflight(capsule: capsule, plan: plan)
    guard let signedTargetBaseline = sealedPreflight["target_process_baseline"] as? [[String: Any]],
          try targetProcessSnapshotMatches(signedTargetBaseline) else {
        throw NSError(domain: "cal02.review-authorization", code: 47, userInfo: [NSLocalizedDescriptionKey: "current exact target-process snapshot differs from the signed sealed-preflight baseline before nonce consumption"])
    }
    let verdictRoot = "\(repoRoot)/.build/app-icon-calibration/02/review-verdicts"
    let contractVerdict = try validateIndependentVerdict(
        path: capsule.contractReviewVerdictPath,
        expectedPath: "\(verdictRoot)/cal02_contract_reaudit-\(capsule.oneUseNonce).json",
        expectedSHA256: capsule.contractReviewVerdictSHA256,
        expectedVerdictID: "cal02-contract-reaudit-verdict-v1",
        expectedReviewer: "cal02_contract_reaudit",
        capsule: capsule
    )
    let nativeVerdict = try validateIndependentVerdict(
        path: capsule.nativeReviewVerdictPath,
        expectedPath: "\(verdictRoot)/cal02_native_reaudit-\(capsule.oneUseNonce).json",
        expectedSHA256: capsule.nativeReviewVerdictSHA256,
        expectedVerdictID: "cal02-native-reaudit-verdict-v1",
        expectedReviewer: "cal02_native_reaudit",
        capsule: capsule
    )
    let nonceLock = "\(roundLockRoot)/review-nonce-\(capsule.oneUseNonce).consumed.json"
    try writeExclusiveJSON([
        "schema_version": schemaVersion,
        "authorization_sha256": sha256Data(raw),
        "signature_sha256": sha256Data(verified.signature),
        "one_use_nonce": capsule.oneUseNonce,
        "attempt_id": plan.attemptID,
        "git_commit": gitCommit,
        "git_tree": gitTree,
        "fixed_plan_sha256": plan.fixedPlanHash,
        "fixed_dag_sha256": plan.dagHash,
        "consumed_at": wallStamp(),
    ], to: nonceLock)
    return [
        "authorization_path": authorizationPath,
        "authorization_sha256": sha256Data(raw),
        "signature_path": signaturePath,
        "signature_sha256": sha256Data(verified.signature),
        "allowed_signers_path": reviewAllowedSignersPath,
        "allowed_signers_sha256": verified.allowedSignersSHA256,
        "principal": reviewAuthorizationPrincipal,
        "namespace": reviewAuthorizationNamespace,
        "one_use_nonce_lock": nonceLock,
        "sealed_preflight_sha256": capsule.sealedPreflightSHA256,
        "sealed_preflight_status": capsule.sealedPreflightStatus,
        "sealed_preflight_bundle_manifest_sha256": capsule.sealedPreflightBundleManifestSHA256,
        "sealed_preflight_process_inventory_sha256": capsule.sealedPreflightProcessInventorySHA256,
        "sealed_preflight_launcher_binary_sha256": capsule.sealedPreflightLauncherBinarySHA256,
        "sealed_preflight_selftest_sha256": capsule.sealedPreflightSelftestSHA256,
        "sealed_preflight_static_audit_sha256": capsule.sealedPreflightStaticAuditSHA256,
        "sealed_preflight": sealedPreflight,
        "contract_review_verdict_path": capsule.contractReviewVerdictPath,
        "contract_review_verdict_sha256": capsule.contractReviewVerdictSHA256,
        "contract_review_status": contractVerdict.status,
        "contract_reviewer_identity": contractVerdict.reviewerIdentity,
        "native_review_verdict_path": capsule.nativeReviewVerdictPath,
        "native_review_verdict_sha256": capsule.nativeReviewVerdictSHA256,
        "native_review_status": nativeVerdict.status,
        "native_reviewer_identity": nativeVerdict.reviewerIdentity,
        "issued_at": capsule.issuedAt,
        "expires_at": capsule.expiresAt,
    ]
}

func frozenProofInventory() throws -> [String: Any] {
    let artifactRoot = "\(repoRoot)/Resources/AppIconConcepts/ArchivalPacket.icon"
    let enumerator = FileManager.default.enumerator(atPath: artifactRoot)
    var files: [[String: String]] = []
    while let item = enumerator?.nextObject() as? String {
        let path = "\(artifactRoot)/\(item)"
        var isDir: ObjCBool = false
        guard FileManager.default.fileExists(atPath: path, isDirectory: &isDir), !isDir.boolValue else { continue }
        let rel = try relativeToRepo(path)
        files.append(["path": rel, "sha256": try sha256File(path), "git_blob": try gitBlobForRepoPath(rel)])
    }
    files.sort { ($0["path"] ?? "") < ($1["path"] ?? "") }
    let pythonJSONTupleText = "[" + files.map { row in
        "[\"\(row["path"] ?? "")\", \"\(row["sha256"] ?? "")\", \"\(row["git_blob"] ?? "")\"]"
    }.joined(separator: ", ") + "]"
    return ["files": files, "inventory_sha256": sha256Data(Data(pythonJSONTupleText.utf8))]
}

func validateFrozenProofBeforeIctool() throws -> [String: Any] {
    let manifest = try jsonObject(frozenProofManifestPath)
    guard manifest["artifact"] as? String == "Resources/AppIconConcepts/ArchivalPacket.icon" else {
        throw NSError(domain: "cal02", code: 9, userInfo: [NSLocalizedDescriptionKey: "frozen proof manifest artifact mismatch"])
    }
    let inventory = try frozenProofInventory()
    guard manifest["inventory_sha256"] as? String == inventory["inventory_sha256"] as? String else {
        throw NSError(domain: "cal02", code: 9, userInfo: [NSLocalizedDescriptionKey: "frozen proof inventory SHA-256 mismatch"])
    }
    guard let manifestFileObjects = manifest["files"] as? [[String: Any]],
          let observedFiles = inventory["files"] as? [[String: String]],
          manifestFileObjects.map({ object in
              [
                  "path": object["path"] as? String ?? "",
                  "sha256": object["sha256"] as? String ?? "",
                  "git_blob": object["git_blob"] as? String ?? "",
              ]
          }) == observedFiles else {
        throw NSError(domain: "cal02", code: 9, userInfo: [NSLocalizedDescriptionKey: "frozen proof file inventory/hash/git-blob mismatch"])
    }
    return [
        "artifact": "Resources/AppIconConcepts/ArchivalPacket.icon",
        "manifest": frozenProofManifestPath,
        "manifest_sha256": try sha256File(frozenProofManifestPath),
        "inventory_sha256": inventory["inventory_sha256"] ?? "",
        "file_count": (inventory["files"] as? [[String: String]])?.count ?? 0,
    ]
}

func commandRowsForManifest(_ reports: [[String: Any]]) throws -> [[String: Any]] {
    try reports.map { row in
        var out = row
        guard let reportPath = row["report_path"] as? String, !reportPath.isEmpty else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "command report row lacks a report_path"])
        }
        out["report_sha256"] = try sha256File(reportPath)
        return out
    }
}

func writeTargetResultsInput(plan: LaunchPlan, reports: [[String: Any]]) throws {
    let targetRows = reports.filter { row in
        guard let id = row["command_id"] as? String else { return false }
        return toolchainValidationInputIDs.contains(id)
    }
    guard targetRows.compactMap({ $0["command_id"] as? String }) == toolchainValidationInputIDs else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "toolchain validator input row set/order mismatch"])
    }
    try writeExclusiveJSON([
        "schema_version": schemaVersion,
        "producer": launcherName,
        "row_set": "toolchain-validation-input-v1",
        "expected_command_ids": toolchainValidationInputIDs,
        "attempt_id": plan.attemptID,
        "attempt_dir": plan.attemptDir,
        "dag_hash": plan.dagHash,
        "fixed_plan_sha256": plan.fixedPlanHash,
        "native_log_evidence": try validateExactJSONLLog(plan: plan, reports: reports),
        "reports": try commandRowsForManifest(targetRows),
    ], to: "\(plan.attemptDir)/validation/native-target-results.json")
}

func writeAcceptanceInput(plan: LaunchPlan, reports: [[String: Any]]) throws {
    let observed = reports.compactMap { $0["command_id"] as? String }
    guard observed == cp02AcceptanceInputIDs else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "CP02 acceptance input row set/order mismatch before validator: \(observed)"])
    }
    try writeExclusiveJSON([
        "schema_version": schemaVersion,
        "producer": launcherName,
        "row_set": "cp02-acceptance-input-v1",
        "expected_command_ids": cp02AcceptanceInputIDs,
        "validated_later_by": "final-manifest-validation-v1",
        "attempt_id": plan.attemptID,
        "attempt_dir": plan.attemptDir,
        "status": "pending_full_acceptance",
        "dag_hash": plan.dagHash,
        "fixed_plan_sha256": plan.fixedPlanHash,
        "native_log_evidence": try validateExactJSONLLog(plan: plan, reports: reports),
        "reports": try commandRowsForManifest(reports),
    ], to: "\(plan.attemptDir)/validation/native-stage0-acceptance-input.json")
}

func validateFinalManifestRows(plan: LaunchPlan, reports: [[String: Any]]) throws -> [String: Any] {
    func intValue(_ value: Any?) -> Int? {
        if let int = value as? Int { return int }
        if let int32 = value as? Int32 { return Int(int32) }
        if let number = value as? NSNumber { return number.intValue }
        return nil
    }
    let observed = reports.compactMap { $0["command_id"] as? String }
    guard observed == finalManifestValidationIDs else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "final manifest row set/order mismatch: \(observed)"])
    }
    guard reports.count == plan.commands.count, plan.commands.count == finalManifestValidationIDs.count else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "final manifest command count mismatch"])
    }
    guard reports.suffix(2).map({ $0["command_id"] as? String ?? "" }) == ["validate_toolchain_report", "validate_cp02_full_report"],
          reports.suffix(2).allSatisfy({ $0["outcome"] as? String == "passed" && intValue($0["child_exit_code"]) == 0 }) else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "mandatory validation rows did not pass"])
    }
    for (index, row) in reports.enumerated() {
        let command = plan.commands[index]
        let expectedStdout = command.reportPath + ".stdout"
        let expectedStderr = command.reportPath + ".stderr"
        let actualReportHash = try sha256File(command.reportPath)
        let actualStdoutHash = try sha256File(expectedStdout)
        let actualStderrHash = try sha256File(expectedStderr)
        let expectedArtifacts = try commandOutputArtifactHashes(command)
        let expectedSpawnArgv = try executionArgv(for: command)
        let actualArtifacts = row["output_artifact_hashes"] as? [[String: String]] ?? []
        let descendantDeath = row["descendant_pid_death"] as? [[String: Any]] ?? []
        let watchdog = row["watchdog"] as? [String: Any]
        guard row["command_id"] as? String == command.id,
              row["command_index"] as? Int == command.index,
              row["target"] as? String == command.target,
              row["dag_hash"] as? String == plan.dagHash,
              row["fixed_plan_sha256"] as? String == plan.fixedPlanHash,
              row["attempt_id"] as? String == plan.attemptID,
              row["attempt_dir"] as? String == plan.attemptDir,
              row["argv"] as? [String] == command.argv,
              row["argv_sha256"] as? String == sha256Data(try canonicalJSONData(command.argv)),
              row["spawn_argv"] as? [String] == expectedSpawnArgv,
              row["spawn_argv_sha256"] as? String == sha256Data(try canonicalJSONData(expectedSpawnArgv)),
              row["process_policy_sha256"] as? String == (try fixedProcessPolicySHA256()),
              row["report_path"] as? String == command.reportPath,
              row["report_path_under_attempt_dir"] as? Bool == true,
              row["report_sha256"] as? String == actualReportHash,
              row["stdout_path"] as? String == expectedStdout,
              row["stdout_sha256"] as? String == actualStdoutHash,
              row["stderr_path"] as? String == expectedStderr,
              row["stderr_sha256"] as? String == actualStderrHash,
              row["outcome"] as? String == "passed",
              intValue(row["child_exit_code"]) == 0,
              row["direct_child_pid_dead"] as? Bool == true,
              row["final_group_absent"] as? Bool == true,
              (row["violations"] as? [String] ?? []).isEmpty,
              (row["cleanup_identity_failures"] as? [String] ?? []).isEmpty,
              watchdog?["fired"] as? Bool == false,
              descendantDeath.allSatisfy({ $0["dead"] as? Bool == true && $0["identity_changed"] as? Bool == false }),
              actualArtifacts == expectedArtifacts,
              actualArtifacts.allSatisfy({ !($0["sha256"] ?? "").isEmpty }) else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "final manifest row binding mismatch for \(command.id)"])
        }
        let rawReport = try jsonObject(command.reportPath)
        var expectedRaw = row
        expectedRaw.removeValue(forKey: "report_sha256")
        let rawData = try JSONSerialization.data(withJSONObject: rawReport, options: [.sortedKeys])
        let expectedRawData = try JSONSerialization.data(withJSONObject: expectedRaw, options: [.sortedKeys])
        guard rawData == expectedRawData else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "in-memory/report-file mismatch for \(command.id)"])
        }
    }
    return try validateExactJSONLLog(plan: plan, reports: reports)
}

func validateExactJSONLLog(plan: LaunchPlan, reports: [[String: Any]]) throws -> [String: Any] {
    let data = try secureEvidenceRoot().readExistingFile(absolutePath: plan.logPath)
    guard let text = String(data: data, encoding: .utf8), text.hasSuffix("\n") else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "native JSONL log is not newline-terminated UTF-8"])
    }
    let lines = text.split(separator: "\n", omittingEmptySubsequences: true)
    guard !reports.isEmpty,
          reports.count <= plan.commands.count,
          lines.count == reports.count,
          reports.compactMap({ $0["command_id"] as? String }) == Array(finalManifestValidationIDs.prefix(reports.count)) else {
        throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "native JSONL log row count mismatch"])
    }
    for (index, line) in lines.enumerated() {
        guard let object = try JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any] else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "native JSONL row \(index) is not an object"])
        }
        var expected = reports[index]
        expected.removeValue(forKey: "report_sha256")
        let objectData = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
        let expectedData = try JSONSerialization.data(withJSONObject: expected, options: [.sortedKeys])
        guard objectData == expectedData else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "native JSONL row \(index) does not exactly match its command report"])
        }
    }
    return [
        "path": plan.logPath,
        "sha256": sha256Data(data),
        "byte_count": data.count,
        "row_count": lines.count,
        "command_ids": reports.compactMap { $0["command_id"] as? String },
    ]
}

func acquireRoundConsumptionLock(plan: LaunchPlan) throws -> String {
    let lockPath = "\(roundLockRoot)/CAL02-A1.consumed.lock.json"
    try writeExclusiveJSON([
        "schema_version": schemaVersion,
        "attempt_id": plan.attemptID,
        "attempt_dir": plan.attemptDir,
        "output_root": URL(fileURLWithPath: plan.attemptDir).deletingLastPathComponent().path,
        "dag_hash": plan.dagHash,
        "launcher": productionBinaryPath,
        "launcher_binary_sha256": try sha256File(productionBinaryPath),
        "launcher_source_sha256": try sha256File(productionSourcePath),
        "static_audit_sha256": try sha256File(staticAuditPath),
        "frozen_proof_manifest_sha256": try sha256File(frozenProofManifestPath),
        "status": "reserved_before_first_child_spawn",
        "created_at": wallStamp(),
        "recovery_semantics": "Only the parent/orchestrator may remove or mark this round-level lock after reviewing a durable failed pre-spawn record.",
    ], to: lockPath)
    return lockPath
}

func frontmostIdentity() -> [String: Any]? {
    guard let app = NSWorkspace.shared.frontmostApplication else { return nil }
    return [
        "pid": Int(app.processIdentifier),
        "bundle_id": app.bundleIdentifier ?? "",
        "localized_name": app.localizedName ?? "",
        "path": app.executableURL?.path ?? "",
    ]
}

func pidPath(_ pid: pid_t) -> String? {
    var buffer = [CChar](repeating: 0, count: 4096)
    let count = proc_pidpath(pid, &buffer, UInt32(buffer.count))
    if count <= 0 { return nil }
    return String(cString: buffer)
}

func executableBundleID(_ path: String) throws -> String? {
    let parts = URL(fileURLWithPath: path).pathComponents
    guard let appIndex = parts.lastIndex(where: { $0.hasSuffix(".app") }) else { return nil }
    let appPath = NSString.path(withComponents: Array(parts.prefix(appIndex + 1)))
    let infoPath = "\(appPath)/Contents/Info.plist"
    let bytes = try Data(contentsOf: URL(fileURLWithPath: infoPath), options: [.mappedIfSafe])
    guard let plist = try PropertyListSerialization.propertyList(from: bytes, format: nil) as? [String: Any] else {
        throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "target bundle Info.plist is malformed for \(path)"])
    }
    guard let value = plist["CFBundleIdentifier"] as? String, !value.isEmpty else {
        throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "target bundle identifier is missing for \(path)"])
    }
    return value
}

func containingAppContentsRoot(_ path: String) -> String? {
    let parts = URL(fileURLWithPath: path).standardizedFileURL.pathComponents
    guard let appIndex = parts.lastIndex(where: { $0.hasSuffix(".app") }) else { return nil }
    return NSString.path(withComponents: Array(parts.prefix(appIndex + 1))) + "/Contents/"
}

func targetPathCandidate(_ path: String, acceptedPrefixes: Set<String>) -> Bool {
    exactTargetExecutables.contains(path)
        || acceptedPrefixes.contains(where: { path.hasPrefix($0) })
        || targetBundleContentsMarkers.contains(where: { path.contains($0) })
        || targetProcessNames.contains(URL(fileURLWithPath: path).lastPathComponent)
}

/// Adds live translocation roots without narrowing the exhaustive PID scan.
/// A target-like NSWorkspace row with incomplete identity is an uncertainty,
/// not permission to ignore the row.
func liveTargetExecutablePrefixesChecked() throws -> Set<String> {
    var prefixes = Set(targetExecutableFragments)
    let staticPrefixes = prefixes
    for app in NSWorkspace.shared.runningApplications {
        let bundleID = app.bundleIdentifier ?? ""
        let path = app.executableURL?.path ?? ""
        let localizedName = app.localizedName ?? ""
        let name = localizedName.isEmpty ? URL(fileURLWithPath: path).lastPathComponent : localizedName
        let looksTarget = targetBundleIDs.contains(bundleID)
            || targetProcessNames.contains(name)
            || (!path.isEmpty && targetPathCandidate(path, acceptedPrefixes: staticPrefixes))
        guard looksTarget else { continue }
        guard app.processIdentifier > 0, !bundleID.isEmpty, !path.isEmpty,
              let contentsRoot = containingAppContentsRoot(path) else {
            throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "NSWorkspace returned an incomplete target-like application identity"])
        }
        prefixes.insert(contentsRoot)
    }
    return prefixes
}

func auditedMappingTargets(
    _ snapshot: AuditedExecutableMappingSnapshot,
    acceptedPrefixes: Set<String>
) -> [AuditedExecutableMapping] {
    snapshot.executableMappings.filter { mapping in
        targetPathCandidate(mapping.path, acceptedPrefixes: acceptedPrefixes)
    }.sorted { left, right in
        if (left.offset == 0) != (right.offset == 0) { return left.offset == 0 }
        if left.address != right.address { return left.address < right.address }
        return left.path < right.path
    }
}

func currentExactTargetProcessSnapshot() throws -> [[String: Any]] {
    var rows: [[String: Any]] = []
    let acceptedPrefixes = try liveTargetExecutablePrefixesChecked()
    for pid in try allPIDsChecked() {
        if let preliminaryPath = pidPath(pid),
           !targetPathCandidate(preliminaryPath, acceptedPrefixes: acceptedPrefixes) {
            continue
        }
        let executablePath: String
        let startSeconds: UInt64
        let startMicroseconds: UInt64
        let pidVersion: Int32
        let identityKind: String
        do {
            let preliminary = try stableProcessIdentityChecked(pid)
            guard targetPathCandidate(preliminary.executablePath, acceptedPrefixes: acceptedPrefixes) else { continue }
            do {
                let identity = try auditedMainExecutableIdentityChecked(pid)
                guard targetPathCandidate(identity.executablePath, acceptedPrefixes: acceptedPrefixes) else { continue }
                executablePath = identity.executablePath
                startSeconds = identity.startSeconds
                startMicroseconds = identity.startMicroseconds
                pidVersion = identity.pidVersion
                identityKind = "audit-token-bound-main-executable"
            } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(EIO) {
                let audited = try auditedExecutableMappingsChecked(pid)
                let targetMappings = auditedMappingTargets(audited, acceptedPrefixes: acceptedPrefixes)
                guard let representative = targetMappings.first else { continue }
                executablePath = representative.path
                startSeconds = audited.startSeconds
                startMicroseconds = audited.startMicroseconds
                pidVersion = audited.pidVersion
                identityKind = "audit-token-bound-executable-mappings"
            }
        } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(ESRCH) {
            continue
        } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(EIO) {
            // Keep the exhaustive all-PID scan. A still-live PID whose main
            // path was unlinked is inspected as one stable execution using
            // TASK_AUDIT_TOKEN pidversion plus every regular executable VM
            // mapping. Only a complete non-target mapping set may be skipped.
            let audited = try auditedExecutableMappingsChecked(pid)
            let targetMappings = auditedMappingTargets(audited, acceptedPrefixes: acceptedPrefixes)
            guard let representative = targetMappings.first else { continue }
            executablePath = representative.path
            startSeconds = audited.startSeconds
            startMicroseconds = audited.startMicroseconds
            pidVersion = audited.pidVersion
            identityKind = "audit-token-bound-executable-mappings"
        }
        let name = URL(fileURLWithPath: executablePath).lastPathComponent
        let bundleID = try executableBundleID(executablePath)
        var bsd = proc_bsdinfo()
        let observed = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &bsd, Int32(MemoryLayout<proc_bsdinfo>.size))
        guard observed == Int32(MemoryLayout<proc_bsdinfo>.size),
              bsd.pbi_pid == UInt32(pid),
              bsd.pbi_start_tvsec == startSeconds,
              UInt64(bsd.pbi_start_tvusec) == startMicroseconds else {
            throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "proc_pidinfo parent/group resolution failed for target pid \(pid)"])
        }
        let pgid = getpgid(pid)
        guard pgid >= 0 else {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "getpgid failed for target pid \(pid)"])
        }
        rows.append([
            "pid": Int(pid),
            "ppid": Int(bsd.pbi_ppid),
            "pgid": Int(pgid),
            "start_seconds": startSeconds,
            "start_microseconds": startMicroseconds,
            "pidversion": Int(pidVersion),
            "identity_kind": identityKind,
            "executable": executablePath,
            "bundle_id": bundleID ?? NSNull(),
            "process_name": name,
        ])
    }
    return rows.sorted { left, right in
        let lp = left["pid"] as? Int ?? -1
        let rp = right["pid"] as? Int ?? -1
        if lp != rp { return lp < rp }
        let ls = (left["start_seconds"] as? NSNumber)?.uint64Value ?? 0
        let rs = (right["start_seconds"] as? NSNumber)?.uint64Value ?? 0
        if ls != rs { return ls < rs }
        return ((left["start_microseconds"] as? NSNumber)?.uint64Value ?? 0) < ((right["start_microseconds"] as? NSNumber)?.uint64Value ?? 0)
    }
}

func targetProcessSnapshotMatches(_ expected: [[String: Any]]) throws -> Bool {
    let current = try currentExactTargetProcessSnapshot()
    let expectedBytes = try JSONSerialization.data(withJSONObject: expected, options: [.sortedKeys, .withoutEscapingSlashes])
    let currentBytes = try JSONSerialization.data(withJSONObject: current, options: [.sortedKeys, .withoutEscapingSlashes])
    return expectedBytes == currentBytes
}

func validatedIdentityIsTarget(_ identity: [String: Any]?, label: String) throws -> Bool {
    guard let identity,
          let pidValue = identity["pid"] as? Int, pidValue > 0,
          let bundle = identity["bundle_id"] as? String, !bundle.isEmpty,
          let path = identity["path"] as? String, !path.isEmpty else {
        throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "\(label) identity is nil, incomplete, or malformed"])
    }
    let processIdentity = try stableProcessIdentityChecked(pid_t(pidValue))
    guard processIdentity.executablePath == path else {
        throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "\(label) executable path differs from proc identity for pid \(pidValue)"])
    }
    guard let observedBundle = try executableBundleID(path), observedBundle == bundle else {
        throw NSError(domain: "cal02", code: 19, userInfo: [NSLocalizedDescriptionKey: "\(label) bundle identity differs from the executable for pid \(pidValue)"])
    }
    return targetBundleIDs.contains(bundle)
        || exactTargetExecutables.contains(path)
        || targetExecutableFragments.contains(where: { path.hasPrefix($0) })
}

func processGroupHasMembers(_ pgid: pid_t) -> Bool {
    if pgid <= 0 { return true }
    if kill(-pgid, 0) == 0 { return true }
    if errno == ESRCH { return false }
    // EPERM or an unexpected probe error must never be interpreted as group
    // absence by a cleanup path.
    return true
}

func processGroupHasMembersChecked(_ pgid: pid_t) throws -> Bool {
    !(try processGroupIdentitiesChecked(pgid)).isEmpty
}

func descendantPIDsChecked(root pid: pid_t) throws -> [pid_t] {
    let (code, stdout, stderr) = try runOutput(["/bin/ps", "-axo", "pid=,ppid="], timeout: 10)
    if code != 0 {
        throw NSError(domain: "cal02", code: 21, userInfo: [NSLocalizedDescriptionKey: "bounded process ancestry scan failed: \(stderr)"])
    }
    var parentByPID: [pid_t: pid_t] = [:]
    for line in stdout.split(separator: "\n") {
        let parts = line.split(separator: " ")
        if parts.count >= 2, let child = Int32(parts[0]), let parent = Int32(parts[1]) {
            parentByPID[child] = parent
        }
    }
    var out: [pid_t] = []
    for candidate in parentByPID.keys {
        var current = candidate
        var seen = Set<pid_t>()
        while let parent = parentByPID[current], !seen.contains(current) {
            if parent == pid {
                out.append(candidate)
                break
            }
            seen.insert(current)
            current = parent
        }
    }
    return out.sorted()
}

func discoverChildProcess(_ pid: pid_t) throws -> ProcessDiscovery {
    let childIdentity = try stableProcessIdentityChecked(pid)
    let childPath = childIdentity.executablePath
    let descendants = try descendantPIDsChecked(root: pid)
    var descendantPaths: [String: String] = [:]
    var descendantIdentities: [StableProcessIdentity] = []
    for descendant in descendants {
        let identity = try stableProcessIdentityChecked(descendant)
        descendantIdentities.append(identity)
        descendantPaths[String(descendant)] = identity.executablePath
    }
    return ProcessDiscovery(
        descendants: descendants,
        childPath: childPath,
        descendantPaths: descendantPaths,
        childIdentity: childIdentity,
        descendantIdentities: descendantIdentities
    )
}

func terminateGroup(pgid: pid_t, heartbeat: () -> Void = {}) -> [[String: Any]] {
    var chronology: [[String: Any]] = []
    let start = monotonicSeconds()
    chronology.append(["event": "TERM", "at": wallStamp(), "pgid": Int(pgid)])
    kill(-pgid, SIGTERM)
    while monotonicSeconds() - start < terminationGraceSeconds {
        heartbeat()
        if !processGroupHasMembers(pgid) {
            chronology.append(["event": "group_absent_after_TERM", "at": wallStamp(), "group_has_members": false])
            return chronology
        }
        usleep(50_000)
    }
    chronology.append(["event": "KILL", "at": wallStamp(), "pgid": Int(pgid)])
    kill(-pgid, SIGKILL)
    let killStart = monotonicSeconds()
    while monotonicSeconds() - killStart < 0.35 {
        heartbeat()
        if !processGroupHasMembers(pgid) {
            chronology.append(["event": "group_absent_after_KILL", "at": wallStamp(), "group_has_members": false])
            return chronology
        }
        usleep(50_000)
    }
    chronology.append(["event": "group_still_present", "at": wallStamp(), "group_has_members": true])
    return chronology
}

func spawnCommand(_ argv: [String], stdoutPath: String, stderrPath: String) throws -> SpawnedChild {
    guard !argv.isEmpty else {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "empty argv"])
    }
    let evidence = try secureEvidenceRoot()
    try evidence.ensureDirectory(absolutePath: URL(fileURLWithPath: stdoutPath).deletingLastPathComponent().path)
    let stdoutFD = try evidence.createExclusiveWritableDescriptor(absolutePath: stdoutPath)
    let stderrFD: Int32
    do {
        stderrFD = try evidence.createExclusiveWritableDescriptor(absolutePath: stderrPath)
    } catch {
        close(stdoutFD)
        throw error
    }
    defer {
        close(stdoutFD)
        close(stderrFD)
    }
    var actions: posix_spawn_file_actions_t?
    var attr: posix_spawnattr_t?
    if posix_spawn_file_actions_init(&actions) != 0 || posix_spawnattr_init(&attr) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn init failed"])
    }
    defer {
        posix_spawn_file_actions_destroy(&actions)
        posix_spawnattr_destroy(&attr)
    }
    let flags = Int16(POSIX_SPAWN_SETPGROUP)
    if posix_spawnattr_setflags(&attr, flags) != 0 || posix_spawnattr_setpgroup(&attr, 0) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn setpgroup failed"])
    }
    if posix_spawn_file_actions_adddup2(&actions, stdoutFD, STDOUT_FILENO) != 0 ||
        posix_spawn_file_actions_adddup2(&actions, stderrFD, STDERR_FILENO) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn descriptor-rooted stdout/stderr setup failed"])
    }
    let env = [
        "PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin",
        "HOME=\(NSHomeDirectory())",
        "TMPDIR=\(NSTemporaryDirectory())",
        "LC_ALL=C",
    ]
    var cargv = argv.map { strdup($0) } + [nil]
    var cenv = env.map { strdup($0) } + [nil]
    defer {
        for ptr in cargv where ptr != nil { free(ptr) }
        for ptr in cenv where ptr != nil { free(ptr) }
    }
    var pid: pid_t = 0
    let rc = posix_spawn(&pid, argv[0], &actions, &attr, &cargv, &cenv)
    if rc != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(rc), userInfo: [NSLocalizedDescriptionKey: "posix_spawn failed for \(argv[0])"])
    }
    let observedPGID = getpgid(pid)
    if observedPGID != pid {
        _ = kill(-pid, SIGKILL)
        _ = kill(pid, SIGKILL)
        _ = waitChildBlocking(pid, timeout: 1.0)
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "child process group was not atomically established: pid \(pid) pgid \(observedPGID)"])
    }
    return SpawnedChild(pid: pid, pgid: observedPGID, stdoutPath: stdoutPath, stderrPath: stderrPath)
}

func executionArgv(for command: CommandSpec) throws -> [String] {
    let reviewedTargetRow = noForkEnvelopeCommandIDs.contains(command.id)
        && noForkEnvelopeTargets.contains(command.target)
#if CAL02_SELFTEST
    let measuredNoForkFixture = command.id == "immediate_double_fork_denied_by_production_envelope"
        && command.target == "Blender"
#else
    let measuredNoForkFixture = false
#endif
    if reviewedTargetRow || measuredNoForkFixture {
        return [noForkSandboxExecutable, "-p", noForkSandboxProfile, "--"] + command.argv
    }
    if forkCapableValidationCommandIDs.contains(command.id) && command.target == "Validation" {
        return command.argv
    }
#if CAL02_SELFTEST
    if command.target == "NonTargetFixture" {
        return command.argv
    }
#endif
    throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "command target \(command.target) has no reviewed native execution envelope"])
}

func pidIsRunning(_ pid: pid_t) -> Bool {
    if pid <= 0 { return false }
    if kill(pid, 0) == 0 { return true }
    return errno == EPERM
}

func waitChildNonblocking(_ pid: pid_t) -> Int32? {
    var status: Int32 = 0
    let result = waitpid(pid, &status, WNOHANG)
    if result == pid { return status }
    return nil
}

func waitChildBlocking(_ pid: pid_t, timeout: Double) -> Int32? {
    let deadline = monotonicSeconds() + timeout
    while monotonicSeconds() < deadline {
        if let status = waitChildNonblocking(pid) { return status }
        usleep(20_000)
    }
    return nil
}

func exitCode(_ waitStatus: Int32?) -> Int32 {
    guard let waitStatus else { return -999 }
    if (waitStatus & 0x7f) == 0 { return (waitStatus >> 8) & 0xff }
    if (waitStatus & 0x7f) != 0x7f { return -(waitStatus & 0x7f) }
    return -998
}

func sampleWindowViolation(
    childPID: pid_t,
    descendants: [pid_t],
    target: TargetSpec,
    allowedKnownTargetWindowOwnerPIDs: Set<pid_t> = [],
    suppliedWindowRows: [[String: Any]]? = nil
) -> (failures: [String], rows: [[String: Any]]) {
    let list: [[String: Any]]
    if let suppliedWindowRows {
        list = suppliedWindowRows
    } else {
        guard let liveRows = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else {
            return (["CGWindowListCopyWindowInfo returned nil or malformed"], [])
        }
        list = liveRows
    }
    let relevant = Set(([childPID] + descendants).filter { $0 > 0 })
    var failures: [String] = []
    var rows: [[String: Any]] = []
    for row in list {
        guard let owner = row[kCGWindowOwnerPID as String] as? Int else {
            failures.append("malformed required CoreGraphics owner PID field")
            continue
        }
        let ownerPID = pid_t(owner)
        let ownerPath = pidPath(ownerPID)
        let relevantOwner = relevant.contains(ownerPID)
        if ownerPath == nil {
            failures.append("proc_pidpath failed for on-screen window owner pid \(owner); target identity is uncertain")
            continue
        }
        let ownerName = URL(fileURLWithPath: ownerPath!).lastPathComponent
        let bundleID: String?
        do {
            bundleID = try executableBundleID(ownerPath!)
        } catch {
            failures.append("bundle identity resolution failed for on-screen window owner pid \(owner): \(error.localizedDescription)")
            continue
        }
        let knownTargetOwner = exactTargetExecutables.contains(ownerPath!)
            || targetExecutableFragments.contains(where: { ownerPath!.hasPrefix($0) })
            || targetProcessNames.contains(ownerName)
            || (bundleID.map(targetBundleIDs.contains) ?? false)
        let allowedUnchangedBaselineTarget = knownTargetOwner && allowedKnownTargetWindowOwnerPIDs.contains(ownerPID)
        if relevantOwner || (knownTargetOwner && !allowedUnchangedBaselineTarget) {
            guard let alpha = row[kCGWindowAlpha as String] as? Double,
                  let bounds = row[kCGWindowBounds as String] as? [String: Any],
                  let width = bounds["Width"] as? Double,
                  let height = bounds["Height"] as? Double else {
                failures.append("malformed required CoreGraphics target-descendant window fields")
                continue
            }
            let visible = alpha > 0 && width > 0 && height > 0 && width.isFinite && height.isFinite
            let out: [String: Any] = [
                "window_number": row[kCGWindowNumber as String] ?? NSNull(),
                "layer": row[kCGWindowLayer as String] ?? NSNull(),
                "bounds": bounds,
                "alpha": alpha,
                "owner_pid": owner,
                "owner_path": ownerPath!,
                "owner_bundle_id": bundleID ?? NSNull(),
                "owner_is_known_target": knownTargetOwner,
                "supervised_target": target.name,
                "visible_positive_area": visible,
            ]
            rows.append(out)
            if visible {
                failures.append("target-owned onscreen finite positive-area alpha-greater-than-zero window appeared")
            }
        }
    }
    return (failures, rows)
}

func commandOutputArtifactHashes(_ command: CommandSpec) throws -> [[String: String]] {
    try command.expectedOutputs.map { path in
        var statBuffer = stat()
        guard lstat(path, &statBuffer) == 0 else {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "declared output is missing: \(path)"])
        }
        guard (statBuffer.st_mode & S_IFMT) == S_IFREG else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "declared output is not a regular no-follow file: \(path)"])
        }
        let hash = try sha256File(path)
        guard !hash.isEmpty else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "declared output hash is empty: \(path)"])
        }
        return ["path": path, "sha256": hash]
    }
}

func runSupervised(
    _ command: CommandSpec,
    logPath: String,
    dagHash: String,
    fixedPlanHash: String,
    attemptID: String,
    attemptDir: String,
    probeController: SupervisionProbeController = SupervisionProbeController()
) throws -> [String: Any] {
    guard let target = targets[command.target] else {
        throw NSError(domain: "cal02", code: 6, userInfo: [NSLocalizedDescriptionKey: "unknown target \(command.target)"])
    }
    let recorder = SentinelEventRecorder()
    let nc = NSWorkspace.shared.notificationCenter
    let activationObserver = nc.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: nil) { note in
        recorder.recordActivation(note)
    }
    let sleepObserver = nc.addObserver(forName: NSWorkspace.willSleepNotification, object: nil, queue: nil) { _ in
        recorder.recordSession("will_sleep")
    }
    let resignObserver = nc.addObserver(forName: NSWorkspace.sessionDidResignActiveNotification, object: nil, queue: nil) { _ in
        recorder.recordSession("session_did_resign_active")
    }
    defer {
        nc.removeObserver(activationObserver)
        nc.removeObserver(sleepObserver)
        nc.removeObserver(resignObserver)
    }
    guard let baselineFirst = frontmostIdentity() else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "NSWorkspace frontmost identity is nil before child spawn"])
    }
    if try validatedIdentityIsTarget(baselineFirst, label: "first baseline frontmost") {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target application frontmost before child spawn"])
    }
    RunLoop.current.run(mode: .default, before: Date(timeIntervalSinceNow: 0.1))
    guard let baseline = frontmostIdentity() else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "NSWorkspace frontmost identity is nil during stable pre-spawn baseline"])
    }
    if try validatedIdentityIsTarget(baseline, label: "second baseline frontmost") {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target application frontmost during stable pre-spawn baseline"])
    }
    let firstBaselineBytes = try JSONSerialization.data(withJSONObject: baselineFirst, options: [.sortedKeys, .withoutEscapingSlashes])
    let secondBaselineBytes = try JSONSerialization.data(withJSONObject: baseline, options: [.sortedKeys, .withoutEscapingSlashes])
    let baselineTransitionEvidence: Any = firstBaselineBytes == secondBaselineBytes
        ? NSNull()
        : "frontmost identity did not remain stable across the two pre-spawn reads; both identities were independently verified non-target, so the transition was allowed"
    let preSpawnEvents = recorder.snapshot()
    for event in preSpawnEvents.activations {
        if try validatedIdentityIsTarget(event, label: "pre-spawn activation") {
            throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target application activation observed before child spawn"])
        }
    }
    guard preSpawnEvents.sessions.isEmpty else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "session/sleep event observed before child spawn"])
    }
    let (preSpawnWindowFailures, preSpawnTargetWindows) = sampleWindowViolation(
        childPID: 0,
        descendants: [],
        target: target,
        allowedKnownTargetWindowOwnerPIDs: probeController.allowedKnownTargetWindowOwnerPIDs
    )
    guard preSpawnWindowFailures.isEmpty, preSpawnTargetWindows.isEmpty else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target window or target-window identity uncertainty exists before child spawn: \(preSpawnWindowFailures)"])
    }
    let started = wallStamp()
    let stdoutPath = command.reportPath + ".stdout"
    let stderrPath = command.reportPath + ".stderr"
    let effectiveArgv = try executionArgv(for: command)
    let child = try spawnCommand(effectiveArgv, stdoutPath: stdoutPath, stderrPath: stderrPath)
    let childPID = child.pid
    let pgid = child.pgid
    let cleanupLease: ProcessGroupCleanupLease
    do {
        cleanupLease = try ProcessGroupCleanupLease(childPID: childPID, pgid: pgid)
    } catch {
        let chronology = terminateGroup(pgid: pgid)
        _ = waitChildBlocking(childPID, timeout: 1.0)
        throw NSError(domain: "cal02", code: 25, userInfo: [NSLocalizedDescriptionKey: "cleanup ownership could not be installed after spawn: \(error.localizedDescription); chronology=\(chronology)"])
    }
    let cleanupInstalled = true
    let watchdog = IndependentProcessWatchdog(
        pgid: pgid,
        heartbeatLimit: heartbeatLimitSeconds,
        refreshOwnership: { [weak cleanupLease] in
            guard let cleanupLease else { return "cleanup lease disappeared while target was live" }
            do {
                try cleanupLease.record(processGroupIdentitiesChecked(pgid))
                try cleanupLease.refreshTrackedIdentities()
                return nil
            } catch {
                return "independent process-group identity refresh failed: \(error.localizedDescription)"
            }
        },
        emergencyCleanup: { [weak cleanupLease] in cleanupLease?.emergencyTerminateTrackedIdentities() }
    )
    watchdog.start()
    defer { watchdog.stop() }
    var discovery: ProcessDiscovery
    do {
        try cleanupLease.record(processGroupIdentitiesChecked(pgid))
        discovery = try discoverChildProcess(childPID)
        try cleanupLease.record(discovery.descendantIdentities)
        try cleanupLease.refreshTrackedIdentities()
    } catch {
        watchdog.stop()
        let cleanup = cleanupLease.finish()
        _ = waitChildBlocking(childPID, timeout: 1.0)
        let streamSyncFailures = [stdoutPath, stderrPath].compactMap { path -> String? in
            do { try secureEvidenceRoot().synchronizeExistingFile(absolutePath: path); return nil }
            catch { return error.localizedDescription }
        }
        let groupAbsent = try !processGroupHasMembersChecked(pgid)
        let report: [String: Any] = [
            "schema_version": schemaVersion,
            "launcher": launcherName,
            "attempt_id": attemptID,
            "attempt_dir": attemptDir,
            "dag_hash": dagHash,
            "fixed_plan_sha256": fixedPlanHash,
            "production_launcher_source_sha256": try sha256File(productionSourcePath),
            "production_launcher_binary_sha256": try sha256File(productionBinaryPath),
            "static_audit_sha256": try sha256File(staticAuditPath),
            "frozen_proof_manifest_sha256": try sha256File(frozenProofManifestPath),
            "command_id": command.id,
            "command_index": command.index,
            "target": command.target,
            "argv": command.argv,
            "argv_sha256": sha256Data(try canonicalJSONData(command.argv)),
            "spawn_argv": effectiveArgv,
            "spawn_argv_sha256": sha256Data(try canonicalJSONData(effectiveArgv)),
            "process_policy_sha256": try fixedProcessPolicySHA256(),
            "stdout_path": stdoutPath,
            "stdout_sha256": try sha256File(stdoutPath),
            "stderr_path": stderrPath,
            "stderr_sha256": try sha256File(stderrPath),
            "report_path": command.reportPath,
            "report_path_under_attempt_dir": command.reportPath.hasPrefix(attemptDir + "/"),
            "started_at": started,
            "completed_at": wallStamp(),
            "baseline_identity": baseline,
            "final_identity": frontmostIdentity() ?? NSNull(),
            "child_live": [
                "pid": Int(childPID),
                "pgid": Int(pgid),
                "discovery_error": error.localizedDescription,
                "cleanup_ownership_installed": cleanupInstalled,
                "execution_argv": effectiveArgv,
                "execution_argv_sha256": sha256Data(try canonicalJSONData(effectiveArgv)),
                "process_fork_policy": noForkEnvelopeTargets.contains(command.target) ? "sandbox-exec deny process-fork" : "tracked descendants with fail-closed cleanup",
            ],
            "child_exit_code": exitCode(nil),
            "direct_child_pid_dead": !pidIsRunning(childPID),
            "ever_seen_descendant_paths": [:],
            "descendant_pids_checked": [],
            "descendant_pid_death": [],
            "violations": [error.localizedDescription] + streamSyncFailures,
            "samples": [],
            "sample_count": 0,
            "target_windows": [],
            "termination_chronology": cleanup.chronology,
            "cleanup_identity_failures": cleanup.identityFailures,
            "watchdog": watchdog.snapshot(),
            "final_group_absent": groupAbsent && cleanup.allTrackedProcessesAbsent,
            "max_termination_latency_seconds": 0,
            "post_exit_grace_seconds_measured": 0,
            "outcome": "failed",
        ]
        try writeExclusiveJSON(report, to: command.reportPath)
        try appendJSONLine(report, to: logPath)
        return report
    }
    var everSeenDescendantPaths = discovery.descendantPaths
    let childLive: [String: Any] = [
        "pid": Int(childPID),
        "pgid": Int(pgid),
        "child_path": discovery.childPath,
        "descendants": discovery.descendants.map(Int.init),
        "descendant_paths": discovery.descendantPaths,
        "cleanup_ownership_installed": cleanupInstalled,
        "execution_argv": effectiveArgv,
        "execution_argv_sha256": sha256Data(try canonicalJSONData(effectiveArgv)),
        "process_fork_policy": noForkEnvelopeTargets.contains(command.target) ? "sandbox-exec deny process-fork" : "tracked descendants with fail-closed cleanup",
        "at": wallStamp(),
    ]
    var samples: [[String: Any]] = []
    var violations: [String] = []
    var targetWindows: [[String: Any]] = []
    var apiLatencies: [Double] = []
    var focusTimeline: [[String: Any]] = [["event": "baseline", "identity": baseline, "at": wallStamp()]]
    var lastSample = monotonicSeconds()
    let supervisionStarted = lastSample
    let deadline = lastSample + Double(command.timeoutSeconds)
    var firstViolationTime: Double?
    var waitStatus: Int32?
    var performedInitialSample = false
    func noteViolation(_ message: String) {
        violations.append(message)
        firstViolationTime = firstViolationTime ?? monotonicSeconds()
    }
    while true {
        let now = monotonicSeconds()
        if performedInitialSample && now - lastSample > maxSampleGapSeconds {
            noteViolation("max sample gap exceeded 250 ms")
            break
        }
        watchdog.heartbeat(now)
        if performedInitialSample, let status = waitChildNonblocking(childPID) {
            waitStatus = status
            break
        }
        lastSample = now
        let apiStart = monotonicSeconds()
        let probe: SupervisionProbeSample
        do {
            probe = try collectSupervisionProbeSample(
                recorder: recorder,
                childPID: childPID,
                descendants: discovery.descendants,
                target: target,
                sampleIndex: samples.count,
                elapsedSeconds: now - supervisionStarted,
                probeController: probeController
            )
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        let directProbeLatency = monotonicSeconds() - apiStart
        if directProbeLatency > maxSampleGapSeconds {
            apiLatencies.append(directProbeLatency)
            targetWindows.append(contentsOf: probe.windowRows)
            noteViolation("sentinel API sampling latency exceeded 250 ms")
            break
        }
        let frontmost = probe.frontmost
        do {
            if try validatedIdentityIsTarget(frontmost, label: "sampled frontmost") {
                noteViolation("target application became frontmost")
                break
            }
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        for event in probe.activations {
            do {
                if try validatedIdentityIsTarget(event, label: "activation notification") {
                    noteViolation("target application activation notification observed")
                    break
                }
            } catch {
                noteViolation(error.localizedDescription)
                break
            }
        }
        if !violations.isEmpty { break }
        if !probe.sessions.isEmpty {
            noteViolation("session/sleep event observed during supervised target")
            break
        }
        do {
            try cleanupLease.record(processGroupIdentitiesChecked(pgid))
            discovery = try discoverChildProcess(childPID)
            try cleanupLease.record(discovery.descendantIdentities)
            try cleanupLease.refreshTrackedIdentities()
            for (pid, path) in discovery.descendantPaths {
                everSeenDescendantPaths[pid] = path
            }
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        let apiLatency = monotonicSeconds() - apiStart
        apiLatencies.append(apiLatency)
        if apiLatency > maxSampleGapSeconds {
            noteViolation("sentinel API sampling latency exceeded 250 ms")
            break
        }
        targetWindows.append(contentsOf: probe.windowRows)
        if !probe.windowFailures.isEmpty {
            for failure in probe.windowFailures { noteViolation(failure) }
            break
        }
        focusTimeline.append(["event": "sample", "identity": frontmost, "at": wallStamp()])
        samples.append([
            "sampled_at": wallStamp(),
            "monotonic_seconds": now,
            "frontmost_identity": frontmost,
            "descendants": discovery.descendants.map(Int.init),
            "descendant_paths": discovery.descendantPaths,
            "api_latency_seconds": apiLatencies.last ?? 0,
        ])
        performedInitialSample = true
        if now > deadline {
            noteViolation("target timeout exceeded")
            break
        }
        RunLoop.current.run(mode: .default, before: Date())
        usleep(pollIntervalUsec)
    }
    let watchdogBeforeCleanup = watchdog.snapshot()
    if watchdogBeforeCleanup["fired"] as? Bool == true {
        noteViolation("independent watchdog observed a sampler heartbeat stall")
    }
    var terminationChronology: [[String: Any]] = []
    if !violations.isEmpty || waitStatus == nil {
        terminationChronology = terminateGroup(pgid: pgid, heartbeat: { watchdog.heartbeat() })
    }
    if waitStatus == nil {
        waitStatus = waitChildBlocking(childPID, timeout: 1.0)
    }
    let graceStart = monotonicSeconds()
    while monotonicSeconds() - graceStart < 1.0 {
        let graceSampleStart = monotonicSeconds()
        watchdog.heartbeat(graceSampleStart)
        probeController.beforeGraceProbe(
            sampleIndex: samples.count,
            elapsedSeconds: graceSampleStart - supervisionStarted
        )
        guard let frontmost = frontmostIdentity() else {
            noteViolation("NSWorkspace frontmost identity is nil during one-second grace")
            break
        }
        do {
            if try validatedIdentityIsTarget(frontmost, label: "grace frontmost") {
                noteViolation("target application became frontmost during one-second grace")
            }
        } catch {
            noteViolation(error.localizedDescription)
        }
        let graceEvents = recorder.snapshot()
        for event in graceEvents.activations {
            do {
                if try validatedIdentityIsTarget(event, label: "grace activation notification") {
                    noteViolation("target application activation notification observed during one-second grace")
                    break
                }
            } catch {
                noteViolation(error.localizedDescription)
                break
            }
        }
        if !graceEvents.sessions.isEmpty {
            noteViolation("session/sleep event observed during one-second grace")
        }
        let descendants: [pid_t]
        do {
            try cleanupLease.record(processGroupIdentitiesChecked(pgid))
            descendants = try descendantPIDsChecked(root: childPID)
            for descendant in descendants {
                if let path = pidPath(descendant) {
                    everSeenDescendantPaths[String(descendant)] = path
                    let identity = try stableProcessIdentityChecked(descendant)
                    try cleanupLease.record(identity)
                } else {
                    noteViolation("proc_pidpath failed for descendant pid \(descendant) during one-second grace")
                    break
                }
            }
            try cleanupLease.refreshTrackedIdentities()
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        let (windowFailures, rows) = sampleWindowViolation(
            childPID: childPID,
            descendants: descendants,
            target: target,
            allowedKnownTargetWindowOwnerPIDs: probeController.allowedKnownTargetWindowOwnerPIDs
        )
        targetWindows.append(contentsOf: rows)
        if !windowFailures.isEmpty {
            for failure in windowFailures { noteViolation(failure) }
        }
        focusTimeline.append(["event": "grace", "identity": frontmost, "at": wallStamp()])
        let graceLatency = monotonicSeconds() - graceSampleStart
        apiLatencies.append(graceLatency)
        if graceLatency > maxSampleGapSeconds {
            noteViolation("sentinel grace sampling latency exceeded 250 ms")
            break
        }
        RunLoop.current.run(mode: .default, before: Date())
        usleep(pollIntervalUsec)
    }
    let watchdogAfterGrace = watchdog.snapshot()
    if watchdogAfterGrace["fired"] as? Bool == true {
        noteViolation("independent watchdog observed a sampler heartbeat stall")
    }
    // Sampling and grace have ended; all remaining cleanup primitives are
    // independently bounded. Stop the watchdog so it cannot race the lease's
    // measured detached-identity cleanup.
    watchdog.stop()
    var finalGroupAbsent = false
    do {
        finalGroupAbsent = !(try processGroupHasMembersChecked(pgid))
    } catch {
        noteViolation(error.localizedDescription)
    }
    if !finalGroupAbsent {
        let termStart = monotonicSeconds()
        terminationChronology.append(contentsOf: terminateGroup(pgid: pgid))
        let termLatency = monotonicSeconds() - termStart
        if termLatency > maxTerminationLatencySeconds {
            noteViolation("termination latency exceeded maximum")
        }
        noteViolation("process group remained after child exit")
        do {
            finalGroupAbsent = try !processGroupHasMembersChecked(pgid)
        } catch {
            noteViolation(error.localizedDescription)
            finalGroupAbsent = false
        }
    }
    do {
        try cleanupLease.refreshTrackedIdentities()
        let liveTrackedDescendants = try cleanupLease.liveTrackedDescendantsChecked()
        if !liveTrackedDescendants.isEmpty {
            terminationChronology.append([
                "event": "tracked_descendants_live_before_identity_cleanup",
                "rows": liveTrackedDescendants,
                "at": wallStamp(),
            ])
            noteViolation("tracked descendant remained live after bounded process-group cleanup")
        }
    } catch {
        noteViolation("detached-descendant final ownership proof failed: \(error.localizedDescription)")
    }
    watchdog.stop()
    let cleanup = cleanupLease.finish()
    terminationChronology.append(contentsOf: cleanup.chronology)
    if !cleanup.identityFailures.isEmpty {
        for failure in cleanup.identityFailures { noteViolation(failure) }
    }
    finalGroupAbsent = finalGroupAbsent && cleanup.allTrackedProcessesAbsent
    for path in [stdoutPath, stderrPath] {
        do { try secureEvidenceRoot().synchronizeExistingFile(absolutePath: path) }
        catch { noteViolation(error.localizedDescription) }
    }
    var outputArtifactHashes: [[String: String]] = []
    do {
        outputArtifactHashes = try commandOutputArtifactHashes(command)
    } catch {
        noteViolation(error.localizedDescription)
    }
    let latency = firstViolationTime == nil ? 0.0 : max(0.0, monotonicSeconds() - (firstViolationTime ?? monotonicSeconds()))
    let events = recorder.snapshot()
    var descendantDeath: [[String: Any]] = []
    let detachedIdentityPIDs = cleanupLease.detachedIdentityPIDs()
    for identity in cleanupLease.snapshotIdentities().filter({ $0.pid != childPID }) {
        do {
            let current = try stableTrackedProcessIdentityIfAlive(identity.pid)
            descendantDeath.append([
                "pid": Int(identity.pid),
                "dead": current == nil,
                "identity_changed": current.map { !sameProcessInstance($0, identity) } ?? false,
                "observed_detached": detachedIdentityPIDs.contains(identity.pid),
                "path": identity.executablePath,
                "start_seconds": identity.startSeconds,
                "start_microseconds": identity.startMicroseconds,
            ])
        } catch {
            noteViolation(error.localizedDescription)
            descendantDeath.append([
                "pid": Int(identity.pid),
                "dead": false,
                "identity_changed": NSNull(),
                "observed_detached": detachedIdentityPIDs.contains(identity.pid),
                "path": identity.executablePath,
                "start_seconds": identity.startSeconds,
                "start_microseconds": identity.startMicroseconds,
                "identity_resolution_error": error.localizedDescription,
            ])
        }
    }
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "launcher": launcherName,
        "attempt_id": attemptID,
        "attempt_dir": attemptDir,
        "dag_hash": dagHash,
        "fixed_plan_sha256": fixedPlanHash,
        "production_launcher_source_sha256": try sha256File(productionSourcePath),
        "production_launcher_binary_sha256": try sha256File(productionBinaryPath),
        "static_audit_sha256": try sha256File(staticAuditPath),
        "frozen_proof_manifest_sha256": try sha256File(frozenProofManifestPath),
        "command_id": command.id,
        "command_index": command.index,
        "target": command.target,
        "argv": command.argv,
        "argv_sha256": sha256Data(try canonicalJSONData(command.argv)),
        "spawn_argv": effectiveArgv,
        "spawn_argv_sha256": sha256Data(try canonicalJSONData(effectiveArgv)),
        "process_policy_sha256": try fixedProcessPolicySHA256(),
        "stdout_path": stdoutPath,
        "stdout_sha256": try sha256File(stdoutPath),
        "stderr_path": stderrPath,
        "stderr_sha256": try sha256File(stderrPath),
        "output_artifact_hashes": outputArtifactHashes,
        "report_path": command.reportPath,
        "report_path_under_attempt_dir": command.reportPath.hasPrefix(attemptDir + "/"),
        "started_at": started,
        "completed_at": wallStamp(),
        "first_baseline_identity": baselineFirst,
        "baseline_identity": baseline,
        "non_target_baseline_transition": baselineTransitionEvidence,
        "final_identity": frontmostIdentity() ?? NSNull(),
        "focus_timeline": focusTimeline,
        "activation_events": events.activations,
        "session_events": events.sessions,
        "child_live": childLive,
        "child_exit_code": exitCode(waitStatus),
        "direct_child_pid_dead": !pidIsRunning(childPID),
        "ever_seen_descendant_paths": everSeenDescendantPaths,
        "descendant_pids_checked": everSeenDescendantPaths.keys.sorted().compactMap { Int($0) },
        "descendant_pid_death": descendantDeath,
        "unrelated_pid_survival_checked": NSNull(),
        "violations": violations,
        "samples": samples,
        "sample_count": samples.count,
        "api_latency_seconds": apiLatencies,
        "max_api_latency_seconds": apiLatencies.max() ?? 0,
        "target_windows": targetWindows,
        "termination_chronology": terminationChronology,
        "cleanup_identity_failures": cleanup.identityFailures,
        "watchdog": watchdog.snapshot(),
        "final_group_absent": finalGroupAbsent,
        "max_termination_latency_seconds": latency,
        "post_exit_grace_seconds_measured": monotonicSeconds() - graceStart,
        "outcome": violations.isEmpty && exitCode(waitStatus) == 0 && finalGroupAbsent ? "passed" : "failed",
    ]
    try writeExclusiveJSON(report, to: command.reportPath)
    try appendJSONLine(report, to: logPath)
    return report
}

func failureDiagnostic(_ label: String, _ operation: () throws -> String) -> [String: Any] {
    do {
        let value = try operation()
        return ["label": label, "status": "captured", "value": value]
    } catch {
        return ["label": label, "status": "capture_failed", "error": error.localizedDescription]
    }
}

func durableFailurePayload(primaryError: Error, targetInvocationStarted: Bool, phase: String) -> [String: Any] {
    [
        "schema_version": schemaVersion,
        "status": phase,
        "generated_at": wallStamp(),
        "error": primaryError.localizedDescription,
        "target_invocations_started": targetInvocationStarted,
        "diagnostics": [
            failureDiagnostic("git_head") { try gitHeadCommit() },
            failureDiagnostic("git_tree") { try gitHeadTree() },
            failureDiagnostic("production_launcher_source_sha256") { try sha256File(productionSourcePath) },
            failureDiagnostic("production_launcher_binary_sha256") { try sha256File(productionBinaryPath) },
            failureDiagnostic("static_audit_sha256") { try sha256File(staticAuditPath) },
            failureDiagnostic("frozen_proof_manifest_sha256") { try sha256File(frozenProofManifestPath) },
        ],
        "recovery_semantics": "Parent-owned recovery only; this durable failure record does not silently re-enable CAL02-A1.",
    ]
}

func productionMain(_ args: [String]) -> Int32 {
    var failurePath: String?
    var targetInvocationStarted = false
    do {
        try ensureNoForbiddenProductionEnvironment()
        let parsed = try parseProductionArguments(args)
        let attemptID = parsed.attemptID
        let outputRoot = parsed.outputRoot
        let plan = try buildPlan(attemptID: attemptID, outputRoot: outputRoot)
        let headCommit = try gitHeadCommit()
        let headTree = try gitHeadTree()
        let branchTip = try gitBranchTip()
        guard headCommit == branchTip else {
            throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "HEAD does not match the current branch's reviewed upstream tip"])
        }
        let reviewAuthorization = try validateReviewAuthorization(
            plan: plan,
            authorizationPath: parsed.authorizationPath,
            signaturePath: parsed.signaturePath,
            gitCommit: headCommit,
            gitTree: headTree,
            upstreamCommit: branchTip
        )
        guard let authorizedTargetBaseline = (reviewAuthorization["sealed_preflight"] as? [String: Any])?["target_process_baseline"] as? [[String: Any]],
              try targetProcessSnapshotMatches(authorizedTargetBaseline) else {
            throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "current exact target-process baseline differs from the signed sealed preflight immediately before execution"])
        }
        try validateStaticEvidenceManifest(plan: plan)
        try validateCleanReviewedInputs(plan: plan)
        let frozenProof = try validateFrozenProofBeforeIctool()
        // Metadata validation is target-free and must pass before CAL02-A1 is
        // consumed or an attempt directory is created.
        let pretargetEvidence = try validateToolchainMetadataBeforeTargets()
        let reviewedInputTree = try validateReviewedInputTree(plan)
        let roundLockPath = try acquireRoundConsumptionLock(plan: plan)
        try makeFreshAttemptDirectory(plan.attemptDir)
        failurePath = "\(plan.attemptDir)/failure-report.json"
        try secureEvidenceRoot().ensureDirectory(absolutePath: "\(plan.attemptDir)/logs")
        try createExclusiveEmptyFile(plan.logPath)
        let encodedCommands = try plan.commands.map { command in
            try JSONSerialization.jsonObject(with: canonicalJSONData(command))
        }
        try writeExclusiveJSON([
            "schema_version": schemaVersion,
            "attempt_id": attemptID,
            "attempt_dir": plan.attemptDir,
            "round_consumption_lock": roundLockPath,
            "git_head": headCommit,
            "git_tree": headTree,
            "origin_branch_tip": branchTip,
            "dag_hash": plan.dagHash,
            "fixed_plan_sha256": plan.fixedPlanHash,
            "row_sets": [
                "toolchain_validation_input": toolchainValidationInputIDs,
                "cp02_acceptance_input": cp02AcceptanceInputIDs,
                "final_manifest_validation": finalManifestValidationIDs,
            ],
            "commands": encodedCommands,
            "process_policy": fixedProcessPolicyObject(),
            "process_policy_sha256": try fixedProcessPolicySHA256(),
            "pretarget_toolchain_metadata": pretargetEvidence,
            "reviewed_input_tree": reviewedInputTree,
            "review_authorization": reviewAuthorization,
            "frozen_proof": frozenProof,
        ], to: "\(plan.attemptDir)/native-stage0-plan.json")
        var reports: [[String: Any]] = []
        for command in plan.commands {
            let checkpointHead = try gitHeadCommit()
            let checkpointTree = try gitHeadTree()
            guard checkpointHead == headCommit && checkpointTree == headTree else {
                throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "reviewed Git state changed mid-run before \(command.id)"])
            }
            try validateCleanReviewedInputs(plan: plan)
            try validateStaticEvidenceManifest(plan: plan)
            guard try validateReviewedInputTree(plan) == reviewedInputTree else {
                throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "reviewed input bytes/blob inventory changed mid-run before \(command.id)"])
            }
            guard try targetProcessSnapshotMatches(authorizedTargetBaseline) else {
                throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "exact target-process baseline changed before \(command.id)"])
            }
            _ = try validateToolchainMetadataBeforeTargets()
            if command.target == "Icon Composer" {
                _ = try validateFrozenProofBeforeIctool()
            }
            if command.id == "validate_toolchain_report" {
                try writeTargetResultsInput(plan: plan, reports: reports)
            }
            if command.id == "validate_cp02_full_report" {
                try writeAcceptanceInput(plan: plan, reports: reports)
            }
            targetInvocationStarted = true
            let report = try runSupervised(command, logPath: plan.logPath, dagHash: plan.dagHash, fixedPlanHash: plan.fixedPlanHash, attemptID: plan.attemptID, attemptDir: plan.attemptDir)
            reports.append(report)
            if report["outcome"] as? String != "passed" {
                throw NSError(domain: "cal02", code: 7, userInfo: [NSLocalizedDescriptionKey: "command \(command.id) failed; stopping fixed DAG"])
            }
            guard try targetProcessSnapshotMatches(authorizedTargetBaseline) else {
                throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "exact target-process baseline changed after \(command.id)"])
            }
        }
        let finalRows = try commandRowsForManifest(reports)
        let finalLogEvidence = try validateFinalManifestRows(plan: plan, reports: finalRows)
        try writeExclusiveJSON([
            "schema_version": schemaVersion,
            "row_set": "final-manifest-validation-v1",
            "expected_command_ids": finalManifestValidationIDs,
            "attempt_id": attemptID,
            "attempt_dir": plan.attemptDir,
            "round_consumption_lock": roundLockPath,
            "git_head": headCommit,
            "git_tree": headTree,
            "origin_branch_tip": branchTip,
            "status": "passed",
            "dag_hash": plan.dagHash,
            "fixed_plan_sha256": plan.fixedPlanHash,
            "native_log_evidence": finalLogEvidence,
            "reports": finalRows,
        ], to: "\(plan.attemptDir)/STAGE0_BACKGROUND_REPORT.json")
        let finalManifest = try jsonObject("\(plan.attemptDir)/STAGE0_BACKGROUND_REPORT.json")
        guard finalManifest["reports"] as? [[String: Any]] != nil,
              try sha256File("\(plan.attemptDir)/STAGE0_BACKGROUND_REPORT.json").count == 64 else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "final Stage 0 manifest could not be read back after durable exclusive write"])
        }
        return 0
    } catch {
        let primaryError = error
        let durablePath = failurePath ?? "\(roundLockRoot)/CAL02-A1.pre-attempt-failure.\(getpid()).json"
        let phase = failurePath == nil ? "failed_before_attempt_directory" : "failed"
        do {
            try writeExclusiveJSON(
                durableFailurePayload(primaryError: primaryError, targetInvocationStarted: targetInvocationStarted, phase: phase),
                to: durablePath
            )
            let message = "CAL02 native Stage 0 launcher failed before or during fixed DAG: \(primaryError.localizedDescription); durable failure record: \(durablePath)\n"
            FileHandle.standardError.write(Data(message.utf8))
            return 98
        } catch {
            let message = "CAL02 native Stage 0 launcher FAILED TO PERSIST ITS FAILURE: primary=\(primaryError.localizedDescription); reporting=\(error.localizedDescription); intended_path=\(durablePath)\n"
            FileHandle.standardError.write(Data(message.utf8))
            return 99
        }
    }
}

#if CAL02_SELFTEST
@_cdecl("cal02_selftest_entrypoint_marker")
public func cal02_selftest_entrypoint_marker() {}

func checkRow(_ passed: Bool, _ evidence: [String: Any] = [:]) -> [String: Any] {
    var row = evidence
    row["status"] = passed ? "passed" : "failed"
    row["measured"] = true
    return row
}

func selftestRunningTargetApplicationSnapshot() throws -> [[String: Any]] {
    var rows: [[String: Any]] = []
    for app in NSWorkspace.shared.runningApplications {
        let pid = app.processIdentifier
        let path = app.executableURL?.path ?? ""
        let bundleID = app.bundleIdentifier ?? ""
        let name = app.localizedName ?? URL(fileURLWithPath: path).lastPathComponent
        let isTargetCandidate = targetBundleIDs.contains(bundleID)
            || exactTargetExecutables.contains(path)
            || targetExecutableFragments.contains(where: { path.hasPrefix($0) })
            || targetProcessNames.contains(name)
        guard isTargetCandidate else { continue }
        guard pid > 0, !path.isEmpty, !bundleID.isEmpty else {
            throw NSError(domain: "cal02.selftest", code: 1, userInfo: [NSLocalizedDescriptionKey: "running target application identity is incomplete"])
        }
        let identity = try auditedMainExecutableIdentityChecked(pid)
        guard identity.executablePath == path else {
            throw NSError(domain: "cal02.selftest", code: 1, userInfo: [NSLocalizedDescriptionKey: "running target application path differs from proc identity for pid \(pid)"])
        }
        guard let observedBundleID = try executableBundleID(path), observedBundleID == bundleID else {
            throw NSError(domain: "cal02.selftest", code: 1, userInfo: [NSLocalizedDescriptionKey: "running target application bundle identity mismatch for pid \(pid)"])
        }
        var bsd = proc_bsdinfo()
        let observed = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &bsd, Int32(MemoryLayout<proc_bsdinfo>.size))
        guard observed == Int32(MemoryLayout<proc_bsdinfo>.size) else {
            throw NSError(domain: "cal02.selftest", code: 1, userInfo: [NSLocalizedDescriptionKey: "running target application parent identity failed for pid \(pid)"])
        }
        let pgid = getpgid(pid)
        guard pgid > 0 else {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "getpgid failed for running target application pid \(pid)"])
        }
        rows.append([
            "pid": Int(pid),
            "ppid": Int(bsd.pbi_ppid),
            "pgid": Int(pgid),
            "start_seconds": identity.startSeconds,
            "start_microseconds": identity.startMicroseconds,
            "pidversion": Int(identity.pidVersion),
            "identity_kind": "audit-token-bound-main-executable",
            "executable": identity.executablePath,
            "bundle_id": bundleID,
            "process_name": name,
        ])
    }
    return rows.sorted { ($0["pid"] as? Int ?? -1) < ($1["pid"] as? Int ?? -1) }
}

func deletedExecutableAuditFallbackSelftest(_ tmpRoot: String) throws -> [String: Any] {
    let fixtureRoot = "\(tmpRoot)/deleted-executable-audit"
    try FileManager.default.createDirectory(atPath: fixtureRoot, withIntermediateDirectories: true)
    let executablePath = "\(fixtureRoot)/neutral-sleep-fixture"
    try FileManager.default.copyItem(atPath: "/bin/sleep", toPath: executablePath)
    guard chmod(executablePath, 0o755) == 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "could not mark deleted-executable fixture executable"])
    }
    let child = try spawnCommand(
        [executablePath, "5"],
        stdoutPath: "\(fixtureRoot)/stdout.txt",
        stderrPath: "\(fixtureRoot)/stderr.txt"
    )
    defer {
        _ = kill(-child.pgid, SIGKILL)
        _ = kill(child.pid, SIGKILL)
        _ = waitChildBlocking(child.pid, timeout: 1.0)
    }
    usleep(100_000)
    guard unlink(executablePath) == 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "could not unlink the live neutral executable fixture"])
    }
    var procPIDPathFailedClosed = false
    do {
        _ = try stableProcessIdentityChecked(child.pid)
    } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(EIO) {
        procPIDPathFailedClosed = true
    }
    let audited = try auditedExecutableMappingsChecked(child.pid)
    let mappedFixture = audited.executableMappings.first { mapping in
        mapping.path == executablePath && mapping.linkCount == 0
    }
    let currentPrefixes = try liveTargetExecutablePrefixesChecked()
    let classifiedNonTarget = auditedMappingTargets(audited, acceptedPrefixes: currentPrefixes).isEmpty
    return [
        "pid": Int(child.pid),
        "pgid": Int(child.pgid),
        "proc_pidpath_failed_closed": procPIDPathFailedClosed,
        "audit_pidversion": audited.pidVersion,
        "regions_enumerated": audited.regionsEnumerated,
        "executable_mapping_count": audited.executableMappings.count,
        "executable_mappings": audited.executableMappings.map { mapping in
            [
                "path": mapping.path,
                "offset": mapping.offset,
                "device": mapping.device,
                "inode": mapping.inode,
                "generation": mapping.generation,
                "link_count": mapping.linkCount,
            ] as [String: Any]
        },
        "unlinked_regular_executable_mapping_observed": mappedFixture != nil,
        "unlinked_mapping": mappedFixture.map { mapping in
            [
                "path": mapping.path,
                "offset": mapping.offset,
                "device": mapping.device,
                "inode": mapping.inode,
                "generation": mapping.generation,
                "link_count": mapping.linkCount,
            ] as [String: Any]
        } ?? [:],
        "classified_non_target_without_pid_name_signer_or_path_exception": classifiedNonTarget,
        "passed": procPIDPathFailedClosed && mappedFixture != nil && classifiedNonTarget,
    ]
}

final class ClosureSupervisionFault: SupervisionFaultProvider {
    private let beforeBody: (Int, Double) -> Void
    private let beforeGraceBody: (Int, Double) -> Void
    private let frontmostUnavailableBody: (Int, Double) -> Bool
    private let activationBody: (Int, Double, pid_t) -> [[String: Any]]
    private let sessionBody: (Int, Double) -> [[String: Any]]
    private let windowBody: (Int, Double, pid_t) -> [[String: Any]]?

    init(
        beforeProbe: @escaping (Int, Double) -> Void = { _, _ in },
        beforeGraceProbe: @escaping (Int, Double) -> Void = { _, _ in },
        frontmostUnavailable: @escaping (Int, Double) -> Bool = { _, _ in false },
        activations: @escaping (Int, Double, pid_t) -> [[String: Any]] = { _, _, _ in [] },
        sessions: @escaping (Int, Double) -> [[String: Any]] = { _, _ in [] },
        windows: @escaping (Int, Double, pid_t) -> [[String: Any]]? = { _, _, _ in nil }
    ) {
        beforeBody = beforeProbe
        beforeGraceBody = beforeGraceProbe
        frontmostUnavailableBody = frontmostUnavailable
        activationBody = activations
        sessionBody = sessions
        windowBody = windows
    }

    func beforeProbe(sampleIndex: Int, elapsedSeconds: Double) { beforeBody(sampleIndex, elapsedSeconds) }
    func beforeGraceProbe(sampleIndex: Int, elapsedSeconds: Double) { beforeGraceBody(sampleIndex, elapsedSeconds) }
    func frontmostUnavailable(sampleIndex: Int, elapsedSeconds: Double) -> Bool { frontmostUnavailableBody(sampleIndex, elapsedSeconds) }
    func activationRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]] { activationBody(sampleIndex, elapsedSeconds, childPID) }
    func sessionRows(sampleIndex: Int, elapsedSeconds: Double) -> [[String: Any]] { sessionBody(sampleIndex, elapsedSeconds) }
    func windowRows(sampleIndex: Int, elapsedSeconds: Double, childPID: pid_t) -> [[String: Any]]? { windowBody(sampleIndex, elapsedSeconds, childPID) }
}

struct SelftestScenario {
    let name: String
    let script: String
    let exactArgv: [String]?
    let target: String
    let timeoutSeconds: Int
    let expectedViolationFragment: String
    let faultProvider: SupervisionFaultProvider?
    let detachedMarkerPath: String?
    let noForkMarkerPath: String?

    init(
        name: String,
        script: String = "",
        exactArgv: [String]? = nil,
        target: String = "NonTargetFixture",
        timeoutSeconds: Int,
        expectedViolationFragment: String,
        faultProvider: SupervisionFaultProvider?,
        detachedMarkerPath: String? = nil,
        noForkMarkerPath: String? = nil
    ) {
        self.name = name
        self.script = script
        self.exactArgv = exactArgv
        self.target = target
        self.timeoutSeconds = timeoutSeconds
        self.expectedViolationFragment = expectedViolationFragment
        self.faultProvider = faultProvider
        self.detachedMarkerPath = detachedMarkerPath
        self.noForkMarkerPath = noForkMarkerPath
    }
}

func runSharedSupervisionSelftest(
    _ scenario: SelftestScenario,
    index: Int,
    tmpRoot: String,
    logPath: String,
    allowedKnownTargetWindowOwnerPIDs: Set<pid_t>
) throws -> [String: Any] {
    let reportPath = "\(tmpRoot)/fixture-reports/\(scenario.name).json"
    let command = CommandSpec(
        index: index,
        id: scenario.name,
        target: scenario.target,
        argv: scenario.exactArgv ?? ["/bin/sh", "-c", scenario.script],
        timeoutSeconds: scenario.timeoutSeconds,
        reportPath: reportPath,
        dependsOn: [],
        expectedOutputs: []
    )
    let started = monotonicSeconds()
    let report = try runSupervised(
        command,
        logPath: logPath,
        dagHash: "selftest-shared-supervision-core-v1",
        fixedPlanHash: "selftest-fixed-plan-v1",
        attemptID: "CAL02-SELFTEST-\(getpid())",
        attemptDir: tmpRoot,
        probeController: SupervisionProbeController(
            faultProvider: scenario.faultProvider,
            allowedKnownTargetWindowOwnerPIDs: allowedKnownTargetWindowOwnerPIDs
        )
    )
    let elapsed = monotonicSeconds() - started
    let violations = report["violations"] as? [String] ?? []
    let descendantDeath = report["descendant_pid_death"] as? [[String: Any]] ?? []
    let terminationChronology = report["termination_chronology"] as? [[String: Any]] ?? []
    let childLive = report["child_live"] as? [String: Any]
    var detachedMarker: [String: Any] = [:]
    var detachedEvidencePassed = scenario.detachedMarkerPath == nil
    if let markerPath = scenario.detachedMarkerPath,
       let markerData = try? secureEvidenceRoot().readExistingFile(absolutePath: markerPath),
       let markerObject = try? JSONSerialization.jsonObject(with: markerData) as? [String: Any] {
        detachedMarker = markerObject
        let markerPID = markerObject["pid"] as? Int ?? -1
        let markerPGID = markerObject["pgid"] as? Int ?? -1
        let markerSessionID = markerObject["sid"] as? Int ?? -1
        let markerParentPID = markerObject["ppid"] as? Int ?? -1
        let deathProved = descendantDeath.contains { row in
            row["pid"] as? Int == markerPID
                && row["dead"] as? Bool == true
                && row["identity_changed"] as? Bool == false
                && row["observed_detached"] as? Bool == true
        }
        let liveDetachedDetected = terminationChronology.contains { row in
            guard row["event"] as? String == "tracked_descendants_live_before_identity_cleanup",
                  let liveRows = row["rows"] as? [[String: Any]] else { return false }
            return liveRows.contains { live in
                live["pid"] as? Int == markerPID
                    && live["detached_from_owned_group"] as? Bool == true
            }
        }
        detachedEvidencePassed = markerPID > 1
            && markerPGID == markerPID
            && markerSessionID == markerPID
            && markerParentPID == 1
            && deathProved
            && liveDetachedDetected
    }
    var noForkMarker: [String: Any] = [:]
    var noForkEvidencePassed = scenario.noForkMarkerPath == nil
    if let markerPath = scenario.noForkMarkerPath,
       let markerData = try? secureEvidenceRoot().readExistingFile(absolutePath: markerPath),
       let markerObject = try? JSONSerialization.jsonObject(with: markerData) as? [String: Any] {
        noForkMarker = markerObject
        let observedSpawnArgv = report["spawn_argv"] as? [String] ?? []
        let observedSpawnArgvSHA256 = try sha256Data(canonicalJSONData(observedSpawnArgv))
        let expectedProcessPolicySHA256 = try fixedProcessPolicySHA256()
        noForkEvidencePassed = markerObject["fork_denied"] as? Bool == true
            && [Int(EPERM), Int(EACCES)].contains(markerObject["errno"] as? Int ?? -1)
            && markerObject["detached_pid"] is NSNull
            && descendantDeath.isEmpty
            && observedSpawnArgv.prefix(4).elementsEqual([
                noForkSandboxExecutable, "-p", noForkSandboxProfile, "--",
            ])
            && report["spawn_argv_sha256"] as? String == observedSpawnArgvSHA256
            && report["process_policy_sha256"] as? String == expectedProcessPolicySHA256
    }
    let passed = report["outcome"] as? String == "failed"
        && (childLive?["pid"] as? Int ?? -1) > 0
        && !(childLive?["child_path"] as? String ?? "").isEmpty
        && report["final_group_absent"] as? Bool == true
        && report["direct_child_pid_dead"] as? Bool == true
        && descendantDeath.allSatisfy { $0["dead"] as? Bool == true && $0["identity_changed"] as? Bool == false }
        && violations.contains(where: { $0.contains(scenario.expectedViolationFragment) })
        && detachedEvidencePassed
        && noForkEvidencePassed
    return [
        "fixture": scenario.name,
        "executed_argv": command.argv,
        "expected_violation_fragment": scenario.expectedViolationFragment,
        "observed_violations": violations,
        "elapsed_seconds": elapsed,
        "sample_count": report["sample_count"] ?? 0,
        "child_exit_code": report["child_exit_code"] ?? -999,
        "max_api_latency_seconds": report["max_api_latency_seconds"] ?? 0,
        "child_live": childLive ?? [:],
        "watchdog": report["watchdog"] ?? [:],
        "termination_chronology": terminationChronology,
        "final_group_absent": report["final_group_absent"] ?? false,
        "direct_child_pid_dead": report["direct_child_pid_dead"] ?? false,
        "descendant_pid_death": descendantDeath,
        "detached_marker": detachedMarker,
        "detached_evidence_passed": detachedEvidencePassed,
        "no_fork_marker": noForkMarker,
        "no_fork_evidence_passed": noForkEvidencePassed,
        "passed": passed,
    ]
}

func nmSymbols(_ path: String) -> String {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/nm")
    process.arguments = ["-g", path]
    let out = Pipe()
    let err = Pipe()
    process.standardOutput = out
    process.standardError = err
    do {
        try process.run()
        process.waitUntilExit()
    } catch {
        return ""
    }
    return String(data: out.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
}

func testMain(_ args: [String]) -> Int32 {
    guard args.count == 2, args[0] == "--self-test" else {
        FileHandle.standardError.write("test binary accepts only --self-test <output-json>\n".data(using: .utf8)!)
        return 64
    }
    let out = args[1].hasPrefix("/")
        ? URL(fileURLWithPath: args[1]).standardizedFileURL.path
        : URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent(args[1]).standardizedFileURL.path
    let tmpRoot = "\(repoRoot)/.build/app-icon-calibration/02/logs/native-launcher-selftest-\(getpid())-\(UUID().uuidString.lowercased())"
    try? FileManager.default.createDirectory(atPath: tmpRoot, withIntermediateDirectories: true)
    var checks: [String: Any] = [:]
    var failures: [String] = []
    var executedArgv: [[String]] = []
    do {
        let bytes = try canonicalJSONData(["path": "/review/verdict.json"])
        let planBytes = try secureEvidenceRoot().readExistingFile(absolutePath: fixedDAGPath)
        let canonicalPlan = try JSONDecoder().decode(PythonCompatibleJSONValue.self, from: planBytes)
        let observedPlanHash = sha256Data(try canonicalJSONData(canonicalPlan))
        let contentManifest = try jsonObject(contentManifestPath)
        let expectedPlanHash = contentManifest["fixed_plan_sha256"] as? String
        checks["python_compatible_canonical_json_paths"] = checkRow(
            bytes == Data("{\"path\":\"/review/verdict.json\"}".utf8)
                && expectedPlanHash != nil
                && observedPlanHash == expectedPlanHash,
            [
                "canonical_utf8": String(decoding: bytes, as: UTF8.self),
                "observed_fixed_plan_sha256": observedPlanHash,
                "expected_fixed_plan_sha256": expectedPlanHash as Any,
            ]
        )
    } catch {
        checks["python_compatible_canonical_json_paths"] = checkRow(false, ["error": error.localizedDescription])
        failures.append("canonical JSON compatibility failed: \(error.localizedDescription)")
    }
    do {
        try FileManager.default.createDirectory(atPath: attemptRoot, withIntermediateDirectories: true)
        let plan = try buildPlan(attemptID: "CAL02-A1", outputRoot: tmpRoot)
        let mockAuthorization = "\(tmpRoot)/review-authorization.json"
        let mockSignature = "\(tmpRoot)/review-authorization.sig"
        try secureEvidenceRoot().createExclusiveFile(absolutePath: mockAuthorization, data: Data("{}\n".utf8))
        try secureEvidenceRoot().createExclusiveFile(absolutePath: mockSignature, data: Data("test-only-signature\n".utf8))
        let parse = try parseProductionArguments([
            "--attempt-id", "CAL02-A1",
            "--output-root", attemptRoot,
            "--review-authorization", mockAuthorization,
            "--review-signature", mockSignature,
        ])
        checks["positive_exact_production_plan_parses"] = checkRow(plan.commands.count == 34 && plan.commands.first?.id == "toolchain_blender_version" && plan.commands.last?.id == "validate_cp02_full_report", [
            "command_count": plan.commands.count,
            "first_command": plan.commands.first?.id ?? "",
            "last_command": plan.commands.last?.id ?? "",
            "frozen_dag_hash": plan.dagHash,
            "parsed_attempt_id": parse.0,
        ])
        checks["explicit_row_sets_prevent_self_reference"] = checkRow(
            toolchainValidationInputIDs.count == 4
                && cp02AcceptanceInputIDs.count == 33
                && finalManifestValidationIDs.count == 34
                && !cp02AcceptanceInputIDs.contains("validate_cp02_full_report")
                && finalManifestValidationIDs.last == "validate_cp02_full_report",
            [
                "toolchain_validation_count": toolchainValidationInputIDs.count,
                "cp02_acceptance_count": cp02AcceptanceInputIDs.count,
                "final_manifest_count": finalManifestValidationIDs.count,
                "cp02_acceptance_last": cp02AcceptanceInputIDs.last ?? "",
                "final_manifest_last": finalManifestValidationIDs.last ?? "",
            ]
        )
        checks["frozen_dag_hash"] = plan.dagHash
        checks["exact_protected_path_inventory_includes_palettes"] = checkRow(
            plan.protectedPaths == exactProtectedPaths
                && plan.protectedPaths.contains("Resources/AppIconConcepts/Palettes"),
            ["protected_paths": plan.protectedPaths]
        )
        var paletteOmissionRejected = false
        do {
            try validateProtectedPathContract(
                plan.protectedPaths.filter { $0 != "Resources/AppIconConcepts/Palettes" }
            )
        } catch {
            paletteOmissionRejected = true
        }
        checks["protected_palette_omission_rejected"] = checkRow(
            paletteOmissionRejected,
            ["omitted_path": "Resources/AppIconConcepts/Palettes"]
        )
        let processPolicy = fixedProcessPolicyObject()
        let sandboxEvidence = try validateNoForkSandboxExecutable()
        checks["fixed_process_policy_binds_exact_target_rows"] = checkRow(
            sha256Data(Data(noForkSandboxProfile.utf8)) == noForkSandboxProfileSHA256
                && processPolicy["sandbox_executable"] as? String == "/usr/bin/sandbox-exec"
                && processPolicy["sandbox_executable_sha256"] as? String == noForkSandboxExecutableSHA256
                && processPolicy["covered_command_ids"] as? [String] == noForkEnvelopeCommandIDs
                && processPolicy["fork_capable_validation_command_ids"] as? [String] == forkCapableValidationCommandIDs
                && plan.commands.filter({ noForkEnvelopeCommandIDs.contains($0.id) }).allSatisfy({ noForkEnvelopeTargets.contains($0.target) })
                && plan.commands.filter({ forkCapableValidationCommandIDs.contains($0.id) }).allSatisfy({ $0.target == "Validation" }),
            [
                "process_policy": processPolicy,
                "process_policy_sha256": try fixedProcessPolicySHA256(),
                "sandbox_executable_evidence": sandboxEvidence,
            ]
        )
        checks["production_parser_rejects_arbitrary_argv"] = checkRow((try? parseProductionArguments([
            "--attempt-id", "CAL02-A1", "--output-root", attemptRoot,
            "--review-authorization", mockAuthorization, "--review-signature", mockSignature,
            "--command-index", "0",
        ])) == nil)
        let fixtureProbeArg = "-" + "-probe"
        checks["production_parser_rejects_fixture_argv"] = checkRow((try? parseProductionArguments([fixtureProbeArg])) == nil)
    } catch {
        checks["positive_exact_production_plan_parses"] = checkRow(false, ["error": error.localizedDescription])
        failures.append("plan parse failed: \(error.localizedDescription)")
    }
    var initialTargetProcessSnapshot: [[String: Any]] = []
    do {
        initialTargetProcessSnapshot = try selftestRunningTargetApplicationSnapshot()
    } catch {
        failures.append("could not capture the pre-existing target-process baseline: \(error.localizedDescription)")
    }
    let allowedKnownTargetWindowOwnerPIDs = Set(initialTargetProcessSnapshot.compactMap { row -> pid_t? in
        guard let pid = row["pid"] as? Int, pid > 0 else { return nil }
        return pid_t(pid)
    })
    let unrelated = try? spawnCommand(["/bin/sleep", "5"], stdoutPath: "\(tmpRoot)/unrelated.stdout", stderrPath: "\(tmpRoot)/unrelated.stderr")
    let sharedLogPath = "\(tmpRoot)/shared-supervision-core.jsonl"
    try? createExclusiveEmptyFile(sharedLogPath)
    let detachedMarkerPath = "\(tmpRoot)/detached-descendant-marker.json"
    let noForkMarkerPath = "\(tmpRoot)/no-fork-envelope-marker.json"
    let detachedFixturePython = """
import json, os, sys, time
marker = sys.argv[1]
first = os.fork()
if first == 0:
    second = os.fork()
    if second > 0:
        os._exit(0)
    time.sleep(0.50)
    os.setsid()
    payload = json.dumps({"pid": os.getpid(), "ppid": os.getppid(), "pgid": os.getpgid(0), "sid": os.getsid(0)}, sort_keys=True).encode("utf-8") + b"\\n"
    fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, payload)
    os.fsync(fd)
    os.close(fd)
    time.sleep(10)
    os._exit(0)
os.waitpid(first, 0)
time.sleep(10)
"""
    let noForkFixturePython = """
import errno, json, os, sys, time
marker = sys.argv[1]
payload = {"fork_denied": False, "errno": None, "detached_pid": None}
try:
    pid = os.fork()
except OSError as exc:
    payload["fork_denied"] = True
    payload["errno"] = exc.errno
else:
    if pid == 0:
        try:
            os.setsid()
        except OSError:
            pass
        payload["detached_pid"] = os.getpid()
    else:
        payload["detached_pid"] = pid
fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.write(fd, (json.dumps(payload, sort_keys=True) + "\\n").encode("utf-8"))
os.fsync(fd)
os.close(fd)
time.sleep(10)
"""
    var gapInjected = false
    var stallInjected = false
    let scenarios = [
        SelftestScenario(
            name: "target_activation_fixture_fails_closed",
            script: "printf 'activation-fixture-ready\\n'; sleep 5 & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "activation notification identity is nil, incomplete, or malformed",
            faultProvider: ClosureSupervisionFault(activations: { sampleIndex, _, childPID in
                guard sampleIndex == 0 else { return [] }
                return [[
                    "event": "activation",
                    "at": wallStamp(),
                    "pid": Int(childPID),
                    "localized_name": "malformed-activation-fixture",
                ]]
            })
        ),
        SelftestScenario(
            name: "target_window_fixture_fails_closed",
            script: "printf 'window-fixture-ready\\n'; (sleep 5) & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "target-owned onscreen finite positive-area alpha-greater-than-zero window appeared",
            faultProvider: ClosureSupervisionFault(windows: { sampleIndex, _, childPID in
                guard sampleIndex == 0 else { return nil }
                return [[
                    kCGWindowOwnerPID as String: Int(childPID),
                    kCGWindowNumber as String: 1,
                    kCGWindowLayer as String: 0,
                    kCGWindowAlpha as String: 1.0,
                    kCGWindowBounds as String: ["Width": 64.0, "Height": 64.0],
                ]]
            })
        ),
        SelftestScenario(
            name: "session_sleep_fixture_fails_closed",
            script: "printf 'session-fixture-ready\\n' >&2; sleep 5 & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "session/sleep event observed during supervised target",
            faultProvider: ClosureSupervisionFault(sessions: { sampleIndex, _ in
                sampleIndex == 0 ? [["event": "will_sleep", "at": wallStamp()]] : []
            })
        ),
        SelftestScenario(
            name: "api_failure_fixture_fails_closed",
            script: "printf 'api-fixture-ready\\n' >/dev/null; (sleep 5; exit 0) & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "NSWorkspace frontmost identity is nil",
            faultProvider: ClosureSupervisionFault(frontmostUnavailable: { sampleIndex, _ in sampleIndex == 0 })
        ),
        SelftestScenario(
            name: "sample_gap_fixture_fails_on_first_resumed_sample",
            script: "printf 'gap-fixture-ready\\n'; sleep 0.25 & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "sentinel API sampling latency exceeded",
            faultProvider: ClosureSupervisionFault(beforeProbe: { sampleIndex, _ in
                if sampleIndex == 1 && !gapInjected {
                    gapInjected = true
                    usleep(275_000)
                }
            })
        ),
        SelftestScenario(
            name: "probe_stall_fixture_fails_closed",
            script: "printf 'stall-fixture-ready\\n'; sleep 0.15 & wait",
            timeoutSeconds: 5,
            expectedViolationFragment: "independent watchdog",
            faultProvider: ClosureSupervisionFault(beforeGraceProbe: { _, _ in
                if !stallInjected {
                    stallInjected = true
                    usleep(650_000)
                }
            })
        ),
        SelftestScenario(
            name: "timeout_fixture_reaps_group",
            script: "printf 'timeout-fixture-ready\\n'; sleep 5 & wait",
            timeoutSeconds: 1,
            expectedViolationFragment: "target timeout exceeded",
            faultProvider: nil
        ),
        SelftestScenario(
            name: "immediate_double_fork_denied_by_production_envelope",
            exactArgv: ["/usr/bin/python3", "-c", noForkFixturePython, noForkMarkerPath],
            target: "Blender",
            timeoutSeconds: 1,
            expectedViolationFragment: "target timeout exceeded",
            faultProvider: nil,
            noForkMarkerPath: noForkMarkerPath
        ),
        SelftestScenario(
            name: "detached_descendant_setsid_reparent_fails_and_reaps_identity",
            exactArgv: ["/usr/bin/python3", "-c", detachedFixturePython, detachedMarkerPath],
            timeoutSeconds: 2,
            expectedViolationFragment: "tracked descendant remained live after bounded process-group cleanup",
            faultProvider: nil,
            detachedMarkerPath: detachedMarkerPath
        ),
    ]
    for (index, scenario) in scenarios.enumerated() {
        do {
            let fixture = try runSharedSupervisionSelftest(
                scenario,
                index: index,
                tmpRoot: tmpRoot,
                logPath: sharedLogPath,
                allowedKnownTargetWindowOwnerPIDs: allowedKnownTargetWindowOwnerPIDs
            )
            executedArgv.append(fixture["executed_argv"] as? [String] ?? [])
            checks[scenario.name] = checkRow(fixture["passed"] as? Bool == true, fixture)
        } catch {
            checks[scenario.name] = checkRow(false, ["error": error.localizedDescription])
            failures.append("\(scenario.name) failed: \(error.localizedDescription)")
        }
    }
    let unrelatedAlive = unrelated.map { pidIsRunning($0.pid) } ?? false
    if let unrelated {
        kill(-unrelated.pgid, SIGTERM)
        _ = waitChildBlocking(unrelated.pid, timeout: 1.0)
    }
    checks["unrelated_pid_negative_test_survives_target_reaping"] = checkRow(unrelatedAlive, ["unrelated_pid": Int(unrelated?.pid ?? -1), "unrelated_pgid": Int(unrelated?.pgid ?? -1)])
    do {
        let finalTargetProcessSnapshot = try selftestRunningTargetApplicationSnapshot()
        let exactSnapshotStarted = monotonicSeconds()
        let exactProductionTargetSnapshot = try currentExactTargetProcessSnapshot()
        let exactSnapshotLatency = monotonicSeconds() - exactSnapshotStarted
        let deletedExecutableFallback = try deletedExecutableAuditFallbackSelftest(tmpRoot)
        let acceptedPrefixes = try liveTargetExecutablePrefixesChecked()
        let syntheticGenericHost = AuditedExecutableMappingSnapshot(
            pid: 4242,
            startSeconds: 1,
            startMicroseconds: 2,
            pidVersion: 3,
            regionsEnumerated: 2,
            executableMappings: [
                AuditedExecutableMapping(address: 0x1000, size: 0x1000, offset: 0, protection: UInt32(VM_PROT_EXECUTE), device: 1, inode: 2, generation: 3, linkCount: 1, path: "/usr/bin/python3"),
                AuditedExecutableMapping(address: 0x3000, size: 0x1000, offset: 0, protection: UInt32(VM_PROT_EXECUTE), device: 4, inode: 5, generation: 6, linkCount: 1, path: "/Applications/Blender.app/Contents/Helpers/random-name"),
            ]
        )
        let syntheticUnrelatedHost = AuditedExecutableMappingSnapshot(
            pid: 4243,
            startSeconds: 1,
            startMicroseconds: 2,
            pidVersion: 3,
            regionsEnumerated: 1,
            executableMappings: [
                AuditedExecutableMapping(address: 0x1000, size: 0x1000, offset: 0, protection: UInt32(VM_PROT_EXECUTE), device: 7, inode: 8, generation: 9, linkCount: 0, path: "/private/var/db/deleted-unrelated-helper"),
            ]
        )
        let genericHostTargetMappingDetected = !auditedMappingTargets(syntheticGenericHost, acceptedPrefixes: acceptedPrefixes).isEmpty
        let completeUnrelatedMappingSetSkipped = auditedMappingTargets(syntheticUnrelatedHost, acceptedPrefixes: acceptedPrefixes).isEmpty
        let initialBytes = try JSONSerialization.data(withJSONObject: initialTargetProcessSnapshot, options: [.sortedKeys, .withoutEscapingSlashes])
        let finalBytes = try JSONSerialization.data(withJSONObject: finalTargetProcessSnapshot, options: [.sortedKeys, .withoutEscapingSlashes])
        let exactProductionBytes = try JSONSerialization.data(withJSONObject: exactProductionTargetSnapshot, options: [.sortedKeys, .withoutEscapingSlashes])
        let unchanged = initialBytes == finalBytes && initialBytes == exactProductionBytes
        var initial = proc_bsdinfo()
        initial.pbi_start_tvsec = 100
        initial.pbi_start_tvusec = 200
        let same = initial
        var reused = initial
        reused.pbi_start_tvusec = 201
        let vanishedPIDIsAbsence = processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: 0,
            confirmation: same,
            existenceProbe: -1,
            existenceErrno: ESRCH
        )
        let reusedPIDIsAbsence = processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: Int32(MemoryLayout<proc_bsdinfo>.size),
            confirmation: reused,
            existenceProbe: 0,
            existenceErrno: 0
        )
        let unresolvedLivePIDFailsClosed = !processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: Int32(MemoryLayout<proc_bsdinfo>.size),
            confirmation: same,
            existenceProbe: 0,
            existenceErrno: 0
        )
        let zeroByteLivePIDFailsClosed = !processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: 0,
            confirmation: same,
            existenceProbe: 0,
            existenceErrno: 0
        )
        let confirmationAPIFailureFailsClosed = !processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: -1,
            confirmation: same,
            existenceProbe: 0,
            existenceErrno: 0
        )
        let partialConfirmationFailsClosed = !processIdentityPathFailureProvesAbsenceOrReuse(
            initial: initial,
            confirmationObserved: 1,
            confirmation: same,
            existenceProbe: 0,
            existenceErrno: 0
        )
        let auditTokenStableExecutionAccepted = auditedProcessExecutionStayedStable(
            beforeBSD: initial,
            afterBSD: same,
            beforePIDVersion: 77,
            afterPIDVersion: 77
        )
        let auditTokenExecTransitionRejected = !auditedProcessExecutionStayedStable(
            beforeBSD: initial,
            afterBSD: same,
            beforePIDVersion: 77,
            afterPIDVersion: 78
        )
        let pathRaceClassificationPassed = vanishedPIDIsAbsence
            && reusedPIDIsAbsence
            && unresolvedLivePIDFailsClosed
            && zeroByteLivePIDFailsClosed
            && confirmationAPIFailureFailsClosed
            && partialConfirmationFailsClosed
            && auditTokenStableExecutionAccepted
            && auditTokenExecTransitionRejected
            && genericHostTargetMappingDetected
            && completeUnrelatedMappingSetSkipped
            && exactSnapshotLatency <= maxSampleGapSeconds
            && deletedExecutableFallback["passed"] as? Bool == true
        checks["pre_existing_target_process_baseline_unchanged"] = checkRow(unchanged && pathRaceClassificationPassed, [
            "baseline_process_count": initialTargetProcessSnapshot.count,
            "baseline": initialTargetProcessSnapshot,
            "final": finalTargetProcessSnapshot,
            "exact_production_snapshot": exactProductionTargetSnapshot,
            "exact_production_snapshot_latency_seconds": exactSnapshotLatency,
            "audit_token_bound_deleted_executable_fixture": deletedExecutableFallback,
            "fallback_mapping_classifier_detects_target_bundle_mapping": genericHostTargetMappingDetected,
            "complete_unrelated_mapping_set_classified_non_target": completeUnrelatedMappingSetSkipped,
            "audit_token_stable_execution_accepted": auditTokenStableExecutionAccepted,
            "audit_token_exec_transition_rejected": auditTokenExecTransitionRejected,
            "vanished_unrelated_pid_classified_as_absent": vanishedPIDIsAbsence,
            "reused_pid_classified_as_absent": reusedPIDIsAbsence,
            "still_live_unresolved_pid_fails_closed": unresolvedLivePIDFailsClosed,
            "zero_byte_confirmation_live_pid_fails_closed": zeroByteLivePIDFailsClosed,
            "confirmation_api_failure_fails_closed": confirmationAPIFailureFailsClosed,
            "partial_confirmation_fails_closed": partialConfirmationFailsClosed,
            "policy": "exhaustive all-PID target baseline with audit-token-bound executable-region fallback; only the exact pre-existing target-process baseline may persist",
        ])
    } catch {
        checks["pre_existing_target_process_baseline_unchanged"] = checkRow(false, ["error": error.localizedDescription])
        failures.append("could not prove the pre-existing target-process baseline unchanged: \(error.localizedDescription)")
    }
    let frontA = frontmostIdentity()
    usleep(100_000)
    let frontB = frontmostIdentity()
    let frontAIsTarget = (try? validatedIdentityIsTarget(frontA, label: "self-test non-target baseline A")) ?? true
    let frontBIsTarget = (try? validatedIdentityIsTarget(frontB, label: "self-test non-target baseline B")) ?? true
    checks["non_target_focus_transition_allowed"] = checkRow(frontA != nil && frontB != nil && !frontAIsTarget && !frontBIsTarget, ["policy": "non-target foreground transitions are recorded and allowed", "before": frontA ?? NSNull(), "after": frontB ?? NSNull()])
    let uniqueArgvCount = Set(executedArgv.map { $0.joined(separator: "\u{1f}") }).count
    checks["unique_per_command_logs"] = checkRow(uniqueArgvCount >= 9 && executedArgv.count >= 9, ["fixture_count": executedArgv.count, "unique_fixture_argv_count": uniqueArgvCount, "exclusive_stdout_stderr": true])
    let fixtureProbeArg = "-" + "-probe"
    checks["direct_probe_unavailable_in_production_binary"] = checkRow((try? parseProductionArguments([fixtureProbeArg])) == nil)
    checks["arbitrary_argv_unavailable_in_production_plan"] = checkRow((try? parseProductionArguments(["--", "/bin/true"])) == nil)
    let productionBytes = (try? Data(contentsOf: URL(fileURLWithPath: productionBinaryPath))) ?? Data()
    let productionSymbols = nmSymbols(productionBinaryPath)
    let testSymbols = nmSymbols(testBinaryPath)
    let selftestOnlyBinaryMarkers = [
        "cal02_selftest_entrypoint_marker",
        "ClosureSupervisionFault",
        "malformed-activation-fixture",
        "target_activation_fixture_fails_closed",
    ]
    let productionMarkerHits = selftestOnlyBinaryMarkers.filter { marker in
        productionBytes.range(of: Data(marker.utf8)) != nil
    }
    checks["production_fixture_code_absent_from_release_binary"] = checkRow(
        !productionSymbols.contains("cal02_selftest_entrypoint_marker")
            && testSymbols.contains("cal02_selftest_entrypoint_marker")
            && productionMarkerHits.isEmpty,
        [
            "compile_mode": "CAL02_SELFTEST only",
            "method": "Mach-O global symbol table and self-test-only byte-marker inspection",
            "production_binary_bytes": productionBytes.count,
            "production_marker_present": productionSymbols.contains("cal02_selftest_entrypoint_marker"),
            "selftest_marker_present": testSymbols.contains("cal02_selftest_entrypoint_marker"),
            "production_selftest_marker_hits": productionMarkerHits,
        ]
    )
    let status = failures.isEmpty && checks.allSatisfy { key, value in
        if key == "frozen_dag_hash" { return value is String }
        guard let row = value as? [String: Any] else { return false }
        return row["status"] as? String == "passed"
    } ? "passed" : "failed"
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "generated_at": wallStamp(),
        "status": status,
        "binary_sha256": (try? sha256File(testBinaryPath)) ?? "",
        "production_binary_sha256": (try? sha256File(productionBinaryPath)) ?? "",
        "checks": checks,
        "failures": failures,
        "target_invocations_started": false,
        "executed_selftest_argv": executedArgv,
        "selftest_argv_policy": "target-free self-tests execute only harmless non-target fixture argv",
    ]
    try? writeAtomicJSON(report, to: out)
    print(out)
    return status == "passed" ? 0 : 1
}
#endif

@main
enum CAL02Stage0LauncherEntryPoint {
    static func main() {
#if CAL02_SELFTEST
        exit(testMain(Array(CommandLine.arguments.dropFirst())))
#else
        exit(productionMain(Array(CommandLine.arguments.dropFirst())))
#endif
    }
}
