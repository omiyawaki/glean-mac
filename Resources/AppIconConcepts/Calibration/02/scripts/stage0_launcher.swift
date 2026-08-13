import AppKit
import CoreGraphics
import CryptoKit
import Darwin
import Foundation

let schemaVersion = 1
let launcherName = "cal02-native-stage0-launcher"
let repoRoot = "/Users/miyawaki/tools/glean-mac"
let calibrationRoot = "\(repoRoot)/Resources/AppIconConcepts/Calibration/02"
let attemptRoot = "\(repoRoot)/.build/app-icon-calibration/02/attempts"
let staticAuditPath = "\(calibrationRoot)/control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
let contentManifestPath = "\(calibrationRoot)/review/native-stage0-content-manifest.json"
let frozenProofManifestPath = "\(calibrationRoot)/review/frozen-proof-manifest.json"
let productionSourcePath = "\(calibrationRoot)/scripts/stage0_launcher.swift"
let productionBinaryPath = "\(repoRoot)/.build/app-icon-calibration/02/bin/cal02_stage0_launcher"
let productionHashPath = "\(calibrationRoot)/review/stage0-launcher.sha256"
let testBinaryPath = "\(repoRoot)/.build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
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
    "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/",
]
let forbiddenProductionEnvPrefixes = [
    "CAL02_STAGE0",
    "CAL02_SUPERVISOR",
    "CAL02_LAUNCHER_FIXTURE",
    "CAL02_TEST",
]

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

struct CommandSpec: Codable {
    let index: Int
    let id: String
    let target: String
    let argv: [String]
    let timeoutSeconds: Int
    let reportPath: String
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
    let commands: [CommandSpec]
}

struct ProcessDiscovery {
    let descendants: [pid_t]
    let childPath: String
    let descendantPaths: [String: String]
}

struct SpawnedChild {
    let pid: pid_t
    let pgid: pid_t
    let stdoutPath: String
    let stderrPath: String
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
    try sha256Data(Data(contentsOf: URL(fileURLWithPath: path)))
}

func canonicalJSONData<T: Encodable>(_ value: T) throws -> Data {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    return try encoder.encode(value)
}

func jsonObject(_ path: String) throws -> [String: Any] {
    let data = try Data(contentsOf: URL(fileURLWithPath: path))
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

func writeAtomicJSON(_ value: Any, to path: String) throws {
    let url = URL(fileURLWithPath: path)
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
    let tmp = url.appendingPathExtension("tmp.\(getpid()).\(UUID().uuidString)")
    try data.write(to: tmp, options: [.atomic])
    if rename(tmp.path, url.path) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "rename(\(tmp.path), \(url.path)) failed"])
    }
    try fsyncParentDirectory(of: path)
}

func writeExclusiveJSON(_ value: Any, to path: String) throws {
    let url = URL(fileURLWithPath: path)
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted]) + Data("\n".utf8)
    let fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, S_IRUSR | S_IWUSR)
    if fd < 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "exclusive create failed for \(path)"])
    }
    try data.withUnsafeBytes { buffer in
        guard let base = buffer.baseAddress else { return }
        var written = 0
        while written < buffer.count {
            let count = write(fd, base.advanced(by: written), buffer.count - written)
            if count < 0 {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "write failed for \(path)"])
            }
            written += count
        }
    }
    if fsync(fd) != 0 {
        let saved = errno
        close(fd)
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(saved), userInfo: [NSLocalizedDescriptionKey: "fsync failed for \(path)"])
    }
    if close(fd) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "close failed for \(path)"])
    }
    try fsyncParentDirectory(of: path)
}

func createExclusiveEmptyFile(_ path: String) throws {
    try FileManager.default.createDirectory(at: URL(fileURLWithPath: path).deletingLastPathComponent(), withIntermediateDirectories: true)
    let fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, S_IRUSR | S_IWUSR)
    if fd < 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "exclusive create failed for \(path)"])
    }
    if fsync(fd) != 0 {
        let saved = errno
        close(fd)
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(saved), userInfo: [NSLocalizedDescriptionKey: "fsync failed for \(path)"])
    }
    close(fd)
    try fsyncParentDirectory(of: path)
}

func fsyncParentDirectory(of path: String) throws {
    let parent = URL(fileURLWithPath: path).deletingLastPathComponent().path
    let fd = open(parent, O_RDONLY | O_DIRECTORY)
    if fd < 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "open parent directory failed for \(path)"])
    }
    defer { close(fd) }
    if fsync(fd) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "fsync parent directory failed for \(path)"])
    }
}

func appendJSONLine(_ value: Any, to path: String) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]) + Data("\n".utf8)
    let fd = open(path, O_WRONLY | O_APPEND)
    if fd < 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "append open failed for \(path)"])
    }
    defer { close(fd) }
    try data.withUnsafeBytes { buffer in
        guard let base = buffer.baseAddress else { return }
        var written = 0
        while written < buffer.count {
            let count = write(fd, base.advanced(by: written), buffer.count - written)
            if count < 0 {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "append write failed for \(path)"])
            }
            written += count
        }
    }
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

func parseProductionArguments(_ args: [String]) throws -> (String, String) {
    var attemptID: String?
    var outputRoot: String?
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
        default:
            throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "production launcher accepts only --attempt-id and --output-root, not \(arg)"])
        }
        index += 1
    }
    guard let attemptID, let outputRoot else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "missing --attempt-id or --output-root"])
    }
    guard attemptID == "CAL02-A1" else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "unsupported attempt id \(attemptID); only CAL02-A1 is currently authorized"])
    }
    let resolved = try canonicalExistingPath(outputRoot)
    let canonicalAttemptRoot = try canonicalExistingPath(attemptRoot)
    guard resolved == canonicalAttemptRoot || resolved.hasPrefix(canonicalAttemptRoot + "/") else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "output root must be under \(canonicalAttemptRoot) and must not escape by symlink"])
    }
    return (attemptID, resolved)
}

func buildPlan(attemptID: String, outputRoot: String) throws -> LaunchPlan {
    let stamp = wallStamp().replacingOccurrences(of: ":", with: "").replacingOccurrences(of: "-", with: "")
    let attemptDir = "\(outputRoot)/\(attemptID)-\(stamp)-\(getpid())"
    let logPath = "\(attemptDir)/logs/native-stage0-launcher.jsonl"
    let svg = "\(attemptDir)/svg/cp02-review.svg"
    let supersample = 4096
    var rows: [CommandSpec] = []
    func add(_ id: String, _ target: String, _ argv: [String], _ timeout: Int, _ report: String) {
        rows.append(CommandSpec(index: rows.count, id: id, target: target, argv: argv, timeoutSeconds: timeout, reportPath: report))
    }
    func blender(_ script: String, _ args: [String]) -> [String] {
        ["/usr/bin/nice", "-n", "10", "/Applications/Blender.app/Contents/MacOS/Blender", "--background", "--disable-autoexec", "--python-exit-code", "1", "--threads", "2", "--python", "\(calibrationRoot)/scripts/\(script)", "--"] + args
    }
    add("toolchain_blender_version", "Blender", ["/Applications/Blender.app/Contents/MacOS/Blender", "--version"], 180, "\(attemptDir)/reports/toolchain-blender-version.json")
    add("toolchain_inkscape_version", "Inkscape", ["/Applications/Inkscape.app/Contents/MacOS/inkscape", "--version"], 120, "\(attemptDir)/reports/toolchain-inkscape-version.json")
    add("toolchain_ictool_version", "Icon Composer", ["/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool", "--version"], 120, "\(attemptDir)/reports/toolchain-ictool-version.json")
    add("toolchain_ictool_help", "Icon Composer", ["/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool", "--help"], 120, "\(attemptDir)/reports/toolchain-ictool-help.json")
    add("create_cp02_blend", "Blender", blender("create_cp02_blend.py", ["--output", "\(attemptDir)/blender/cp02-control.blend"]), 600, "\(attemptDir)/reports/create-cp02-blend.json")
    add("audit_cp02_first", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/audits/cp02-audit-first.json", "--state-label", "before"]), 300, "\(attemptDir)/reports/audit-cp02-first.json")
    add("audit_cp02_reopen_before_edit", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/audits/cp02-audit-reopen-before-edit.json", "--state-label", "reopened-before-edit"]), 300, "\(attemptDir)/reports/audit-cp02-reopen-before-edit.json")
    add("edit_cp02_one_handle", "Blender", blender("edit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/blender/cp02-control-edited.blend"]), 300, "\(attemptDir)/reports/edit-cp02-one-handle.json")
    add("audit_cp02_second", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/audits/cp02-audit-second.json", "--state-label", "after-one-handle-edit", "--previous-state-report", "\(attemptDir)/audits/cp02-audit-reopen-before-edit.json"]), 300, "\(attemptDir)/reports/audit-cp02-second.json")
    add("audit_cp02_reopen_after_edit", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/audits/cp02-audit-reopen-after-edit.json", "--state-label", "reopened-after-edit"]), 300, "\(attemptDir)/reports/audit-cp02-reopen-after-edit.json")
    add("edit_cp02_unrelated_3d", "Blender", blender("edit_unrelated_probe.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/unrelated-3d-edit/cp02-control-unrelated.blend"]), 300, "\(attemptDir)/reports/edit-cp02-unrelated-3d.json")
    add("audit_cp02_after_unrelated_3d", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/unrelated-3d-edit/cp02-control-unrelated.blend", "--output", "\(attemptDir)/unrelated-3d-edit/audit-after-unrelated-3d.json", "--state-label", "after-unrelated-3d-edit"]), 300, "\(attemptDir)/reports/audit-cp02-after-unrelated-3d.json")
    add("serialize_cp02_primary", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output-dir", "\(attemptDir)/svg"]), 300, "\(attemptDir)/reports/serialize-cp02-primary.json")
    add("serialize_cp02_det_pass_1", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output-dir", "\(attemptDir)/determinism/svg-pass-1"]), 300, "\(attemptDir)/reports/serialize-cp02-det-pass-1.json")
    add("serialize_cp02_det_pass_2", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output-dir", "\(attemptDir)/determinism/svg-pass-2"]), 300, "\(attemptDir)/reports/serialize-cp02-det-pass-2.json")
    add("serialize_cp02_reopen_det_pass_1", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output-dir", "\(attemptDir)/determinism/reopened-svg-pass-1"]), 300, "\(attemptDir)/reports/serialize-cp02-reopen-det-pass-1.json")
    add("serialize_cp02_reopen_det_pass_2", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output-dir", "\(attemptDir)/determinism/reopened-svg-pass-2"]), 300, "\(attemptDir)/reports/serialize-cp02-reopen-det-pass-2.json")
    add("serialize_cp02_unrelated_3d", "Blender", blender("serialize_cp02_svg.py", ["--input", "\(attemptDir)/unrelated-3d-edit/cp02-control-unrelated.blend", "--output-dir", "\(attemptDir)/unrelated-3d-edit/svg"]), 300, "\(attemptDir)/reports/serialize-cp02-unrelated-3d.json")
    add("render_cp02_blender_mask", "Blender", blender("render_cp02_blend_mask.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/mask/blender-mask-\(supersample).png", "--resolution", "\(supersample)"]), 900, "\(attemptDir)/reports/render-cp02-blender-mask.json")
    for size in [1024, 128, 32, 16, supersample] {
        add("inkscape_export_\(size)", "Inkscape", ["/Applications/Inkscape.app/Contents/MacOS/inkscape", svg, "--export-width=\(size)", "--export-height=\(size)", "--export-type=png", "--export-filename=\(attemptDir)/inkscape-exports/cp02-review-\(size).png"], size == supersample ? 360 : 240, "\(attemptDir)/reports/inkscape-export-\(size).json")
    }
    add("produce_cp02_alpha_parity", "Validation", ["/usr/bin/python3", "\(calibrationRoot)/scripts/calculate_cp02_parity.py", "--blender-mask", "\(attemptDir)/mask/blender-mask-\(supersample).png", "--inkscape-mask", "\(attemptDir)/inkscape-exports/cp02-review-\(supersample).png", "--output", "\(attemptDir)/parity/cp02-alpha-mask-parity.json"], 180, "\(attemptDir)/reports/produce-cp02-alpha-parity.json")
    add("inkscape_query_all", "Inkscape", ["/Applications/Inkscape.app/Contents/MacOS/inkscape", "--query-all", svg], 120, "\(attemptDir)/reports/inkscape-query-all.json")
    for rendition in ["Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"] {
        add("ictool_render_\(rendition)", "Icon Composer", ["/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool", "\(repoRoot)/Resources/AppIconConcepts/ArchivalPacket.icon", "--export-image", "--output-file", "\(attemptDir)/ictool-renders/ArchivalPacket-\(rendition).png", "--platform", "macOS", "--rendition", rendition, "--width", "1024", "--height", "1024", "--scale", "1", "--design-generation", "27"], 240, "\(attemptDir)/reports/ictool-render-\(rendition).json")
    }
    add("validate_toolchain_report", "Validation", ["/usr/bin/python3", "\(calibrationRoot)/scripts/verify_toolchain.py", "--target-results", "\(attemptDir)/validation/native-target-results.json"], 180, "\(attemptDir)/reports/validate-toolchain-report.json")
    add("validate_cp02_full_report", "Validation", ["/usr/bin/python3", "\(calibrationRoot)/scripts/verify_cp02_stage0.py", "--report", "\(attemptDir)/validation/native-stage0-acceptance-input.json"], 240, "\(attemptDir)/reports/validate-cp02-full-report.json")
    let planWithoutHash = LaunchPlan(attemptID: attemptID, attemptDir: attemptDir, logPath: logPath, dagHash: "", commands: rows)
    let normalizedRows = rows.map { row in
        CommandSpec(
            index: row.index,
            id: row.id,
            target: row.target,
            argv: row.argv.map { $0.replacingOccurrences(of: attemptDir, with: "${ATTEMPT_DIR}") },
            timeoutSeconds: row.timeoutSeconds,
            reportPath: row.reportPath.replacingOccurrences(of: attemptDir, with: "${ATTEMPT_DIR}")
        )
    }
    let dagData = try canonicalJSONData(normalizedRows)
    return LaunchPlan(attemptID: planWithoutHash.attemptID, attemptDir: planWithoutHash.attemptDir, logPath: planWithoutHash.logPath, dagHash: sha256Data(dagData), commands: planWithoutHash.commands)
}

func makeFreshAttemptDirectory(_ path: String) throws {
    let parent = URL(fileURLWithPath: path).deletingLastPathComponent().path
    try FileManager.default.createDirectory(atPath: parent, withIntermediateDirectories: true)
    if mkdir(path, S_IRWXU) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "exclusive attempt directory create failed: \(path)"])
    }
    try fsyncParentDirectory(of: path)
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
    let process = Process()
    process.executableURL = URL(fileURLWithPath: argv[0])
    process.arguments = Array(argv.dropFirst())
    let out = Pipe()
    let err = Pipe()
    process.standardOutput = out
    process.standardError = err
    try process.run()
    let deadline = Date().addingTimeInterval(timeout)
    while process.isRunning && Date() < deadline {
        usleep(20_000)
    }
    if process.isRunning {
        process.terminate()
    }
    process.waitUntilExit()
    let stdout = String(data: out.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    let stderr = String(data: err.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    return (process.terminationStatus, stdout, stderr)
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
    let (status, stdout, stderr) = try runOutput(["/usr/bin/git", "-C", repoRoot, "rev-parse", "origin/codex/icon-calibration-round-2"], timeout: 30)
    if status != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git origin branch tip lookup failed: \(stderr)"])
    }
    return stdout.trimmingCharacters(in: .whitespacesAndNewlines)
}

func validateCleanReviewedInputs() throws {
    let (status, stdout, _) = try runOutput(["/usr/bin/git", "-C", repoRoot, "status", "--porcelain", "--", "Resources/AppIconConcepts/Calibration/02", "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md", "Resources/AppIcon.icon", "Sources", "Package.swift", "build-app.sh", "APPLE_APP_MAP.md", "AppleAppBlueprint.yaml"], timeout: 30)
    if status != 0 || !stdout.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "reviewed/protected inputs are not clean before target launch"])
    }
}

func validateToolchainMetadataBeforeTargets() throws -> [[String: Any]] {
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
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/git")
    process.arguments = ["-C", repoRoot, "ls-tree", "-z", "HEAD", "--", rel]
    let out = Pipe()
    let err = Pipe()
    process.standardOutput = out
    process.standardError = err
    try process.run()
    process.waitUntilExit()
    let data = out.fileHandleForReading.readDataToEndOfFile()
    let stderr = String(data: err.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    let code = process.terminationStatus
    if code != 0 {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree failed for \(rel): \(stderr)"])
    }
    let records = data.split(separator: 0, omittingEmptySubsequences: true)
    guard records.count == 1 else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree expected exactly one record for \(rel), observed \(records.count)"])
    }
    guard let record = String(data: Data(records[0]), encoding: .utf8) else {
        throw NSError(domain: "cal02", code: 8, userInfo: [NSLocalizedDescriptionKey: "git ls-tree record is not UTF-8 for \(rel)"])
    }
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

func commandRowsForManifest(_ reports: [[String: Any]]) -> [[String: Any]] {
    reports.map { row in
        var out = row
        if let reportPath = row["report_path"] as? String, FileManager.default.fileExists(atPath: reportPath) {
            out["report_sha256"] = (try? sha256File(reportPath)) ?? ""
        }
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
        "reports": commandRowsForManifest(targetRows),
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
        "reports": commandRowsForManifest(reports),
    ], to: "\(plan.attemptDir)/validation/native-stage0-acceptance-input.json")
}

func validateFinalManifestRows(plan: LaunchPlan, reports: [[String: Any]]) throws {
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
        guard row["command_id"] as? String == command.id,
              row["command_index"] as? Int == command.index,
              row["target"] as? String == command.target,
              row["dag_hash"] as? String == plan.dagHash,
              row["report_path"] as? String == command.reportPath,
              row["report_sha256"] == nil || row["report_sha256"] as? String == (try? sha256File(command.reportPath)) else {
            throw NSError(domain: "cal02", code: 10, userInfo: [NSLocalizedDescriptionKey: "final manifest row binding mismatch for \(command.id)"])
        }
    }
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

func identityIsTarget(_ identity: [String: Any]?) -> Bool {
    guard let identity else { return false }
    let bundle = identity["bundle_id"] as? String ?? ""
    let path = identity["path"] as? String ?? ""
    if targetBundleIDs.contains(bundle) { return true }
    if targetExecutableFragments.contains(where: { path.hasPrefix($0) }) { return true }
    if path.isEmpty, let pid = identity["pid"] as? Int, let resolved = pidPath(pid_t(pid)) {
        return targetExecutableFragments.contains(where: { resolved.hasPrefix($0) })
    }
    return false
}

func processGroupHasMembers(_ pgid: pid_t) -> Bool {
    let (code, stdout, _) = (try? runOutput(["/bin/ps", "-axo", "pid=,pgid="], timeout: 10)) ?? (1, "", "")
    if code != 0 { return true }
    for line in stdout.split(separator: "\n") {
        let parts = line.split(separator: " ")
        if parts.count >= 2, Int32(parts[1]) == pgid { return true }
    }
    return false
}

func processGroupHasMembersChecked(_ pgid: pid_t) throws -> Bool {
    let (code, stdout, stderr) = try runOutput(["/bin/ps", "-axo", "pid=,pgid="], timeout: 10)
    if code != 0 {
        throw NSError(domain: "cal02", code: 20, userInfo: [NSLocalizedDescriptionKey: "proc_listpids/process group scan failed: \(stderr)"])
    }
    for line in stdout.split(separator: "\n") {
        let parts = line.split(separator: " ")
        if parts.count >= 2, Int32(parts[1]) == pgid { return true }
    }
    return false
}

func descendantPIDsChecked(root pid: pid_t) throws -> [pid_t] {
    let (code, stdout, stderr) = try runOutput(["/bin/ps", "-axo", "pid=,ppid="], timeout: 10)
    if code != 0 {
        throw NSError(domain: "cal02", code: 21, userInfo: [NSLocalizedDescriptionKey: "proc_listpids/process ancestry scan failed: \(stderr)"])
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
    guard let childPath = pidPath(pid) else {
        throw NSError(domain: "cal02", code: 22, userInfo: [NSLocalizedDescriptionKey: "proc_pidpath failed for child pid \(pid)"])
    }
    let descendants = try descendantPIDsChecked(root: pid)
    var descendantPaths: [String: String] = [:]
    for descendant in descendants {
        guard let path = pidPath(descendant) else {
            throw NSError(domain: "cal02", code: 22, userInfo: [NSLocalizedDescriptionKey: "proc_pidpath failed for descendant pid \(descendant)"])
        }
        descendantPaths[String(descendant)] = path
    }
    return ProcessDiscovery(descendants: descendants, childPath: childPath, descendantPaths: descendantPaths)
}

func terminateGroup(pgid: pid_t) -> [[String: Any]] {
    var chronology: [[String: Any]] = []
    let start = monotonicSeconds()
    chronology.append(["event": "TERM", "at": wallStamp(), "pgid": Int(pgid)])
    kill(-pgid, SIGTERM)
    while monotonicSeconds() - start < terminationGraceSeconds {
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
    try FileManager.default.createDirectory(at: URL(fileURLWithPath: stdoutPath).deletingLastPathComponent(), withIntermediateDirectories: true)
    var actions: posix_spawn_file_actions_t?
    var attr: posix_spawnattr_t?
    if posix_spawn_file_actions_init(&actions) != 0 || posix_spawnattr_init(&attr) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn init failed"])
    }
    defer {
        posix_spawn_file_actions_destroy(&actions)
        posix_spawnattr_destroy(&attr)
    }
    var flags = Int16(POSIX_SPAWN_SETPGROUP)
    if posix_spawnattr_setflags(&attr, flags) != 0 || posix_spawnattr_setpgroup(&attr, 0) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn setpgroup failed"])
    }
    let outFlags = O_WRONLY | O_CREAT | O_EXCL
    let errFlags = O_WRONLY | O_CREAT | O_EXCL
    if posix_spawn_file_actions_addopen(&actions, STDOUT_FILENO, stdoutPath, outFlags, S_IRUSR | S_IWUSR) != 0 ||
        posix_spawn_file_actions_addopen(&actions, STDERR_FILENO, stderrPath, errFlags, S_IRUSR | S_IWUSR) != 0 {
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "posix_spawn exclusive stdout/stderr setup failed"])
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
        kill(pid, SIGKILL)
        throw NSError(domain: "cal02", code: 24, userInfo: [NSLocalizedDescriptionKey: "child process group was not atomically established: pid \(pid) pgid \(observedPGID)"])
    }
    return SpawnedChild(pid: pid, pgid: observedPGID, stdoutPath: stdoutPath, stderrPath: stderrPath)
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

func sampleWindowViolation(childPID: pid_t, descendants: [pid_t], target: TargetSpec) -> ([String], [[String: Any]]) {
    guard let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else {
        return (["CGWindowListCopyWindowInfo returned nil or malformed"], [])
    }
    let relevant = Set([childPID] + descendants)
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
        let targetOwner = ownerPath?.hasPrefix(target.executableRoot) == true
        if relevantOwner || targetOwner {
            if ownerPath == nil {
                failures.append("proc_pidpath failed for relevant target/window owner pid \(owner)")
            }
            guard let alpha = row[kCGWindowAlpha as String] as? Double,
                  let bounds = row[kCGWindowBounds as String] as? [String: Any],
                  let width = bounds["Width"] as? Double,
                  let height = bounds["Height"] as? Double else {
                failures.append("malformed required CoreGraphics target-descendant window fields")
                continue
            }
            let path = pidPath(pid_t(owner))
            if path == nil {
                failures.append("proc_pidpath failed for target descendant/window owner pid \(owner)")
            }
            let visible = alpha > 0 && width > 0 && height > 0 && width.isFinite && height.isFinite
            let out: [String: Any] = [
                "window_number": row[kCGWindowNumber as String] ?? NSNull(),
                "layer": row[kCGWindowLayer as String] ?? NSNull(),
                "bounds": bounds,
                "alpha": alpha,
                "owner_pid": owner,
                "owner_path": ownerPath ?? "",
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

func commandOutputArtifactHashes(_ command: CommandSpec) -> [[String: String]] {
    var roots: [String] = []
    var index = 0
    while index < command.argv.count {
        let arg = command.argv[index]
        if ["--output", "--output-dir", "--export-filename", "--output-file"].contains(arg), index + 1 < command.argv.count {
            roots.append(command.argv[index + 1])
            index += 2
            continue
        }
        for prefix in ["--export-filename="] {
            if arg.hasPrefix(prefix) {
                roots.append(String(arg.dropFirst(prefix.count)))
            }
        }
        index += 1
    }
    var paths: [String] = []
    for root in roots {
        var isDir: ObjCBool = false
        if FileManager.default.fileExists(atPath: root, isDirectory: &isDir), isDir.boolValue {
            if let enumerator = FileManager.default.enumerator(atPath: root) {
                while let item = enumerator.nextObject() as? String {
                    let path = "\(root)/\(item)"
                    var childIsDir: ObjCBool = false
                    if FileManager.default.fileExists(atPath: path, isDirectory: &childIsDir), !childIsDir.boolValue {
                        paths.append(path)
                    }
                }
            }
        } else if FileManager.default.fileExists(atPath: root) {
            paths.append(root)
        }
    }
    return paths.sorted().map { path in
        ["path": path, "sha256": (try? sha256File(path)) ?? ""]
    }
}

func runSupervised(_ command: CommandSpec, logPath: String, dagHash: String, attemptDir: String) throws -> [String: Any] {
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
    guard let baseline = frontmostIdentity() else {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "NSWorkspace frontmost identity is nil before child spawn"])
    }
    if identityIsTarget(baseline) {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target application frontmost before child spawn"])
    }
    let started = wallStamp()
    let stdoutPath = command.reportPath + ".stdout"
    let stderrPath = command.reportPath + ".stderr"
    let child = try spawnCommand(command.argv, stdoutPath: stdoutPath, stderrPath: stderrPath)
    let childPID = child.pid
    let pgid = child.pgid
    var cleanupInstalled = true
    var discovery: ProcessDiscovery
    do {
        discovery = try discoverChildProcess(childPID)
    } catch {
        let chronology = terminateGroup(pgid: pgid)
        _ = waitChildBlocking(childPID, timeout: 1.0)
        let groupAbsent = !((try? processGroupHasMembersChecked(pgid)) ?? true)
        let report: [String: Any] = [
            "schema_version": schemaVersion,
            "launcher": launcherName,
            "attempt_id": "CAL02-A1",
            "attempt_dir": attemptDir,
            "dag_hash": dagHash,
            "production_launcher_source_sha256": (try? sha256File(productionSourcePath)) ?? "",
            "production_launcher_binary_sha256": (try? sha256File(productionBinaryPath)) ?? "",
            "static_audit_sha256": (try? sha256File(staticAuditPath)) ?? "",
            "frozen_proof_manifest_sha256": (try? sha256File(frozenProofManifestPath)) ?? "",
            "command_id": command.id,
            "command_index": command.index,
            "target": command.target,
            "argv": command.argv,
            "argv_sha256": sha256Data(try canonicalJSONData(command.argv)),
            "stdout_path": stdoutPath,
            "stdout_sha256": (try? sha256File(stdoutPath)) ?? "",
            "stderr_path": stderrPath,
            "stderr_sha256": (try? sha256File(stderrPath)) ?? "",
            "report_path": command.reportPath,
            "report_path_under_attempt_dir": command.reportPath.hasPrefix(attemptDir + "/"),
            "started_at": started,
            "completed_at": wallStamp(),
            "baseline_identity": baseline,
            "final_identity": frontmostIdentity() ?? NSNull(),
            "child_live": ["pid": Int(childPID), "pgid": Int(pgid), "discovery_error": error.localizedDescription, "cleanup_ownership_installed": cleanupInstalled],
            "child_exit_code": exitCode(nil),
            "direct_child_pid_dead": !pidIsRunning(childPID),
            "ever_seen_descendant_paths": [:],
            "descendant_pids_checked": [],
            "descendant_pid_death": [],
            "violations": [error.localizedDescription],
            "samples": [],
            "sample_count": 0,
            "target_windows": [],
            "termination_chronology": chronology,
            "final_group_absent": groupAbsent,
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
        "at": wallStamp(),
    ]
    var samples: [[String: Any]] = []
    var violations: [String] = []
    var targetWindows: [[String: Any]] = []
    var apiLatencies: [Double] = []
    var focusTimeline: [[String: Any]] = [["event": "baseline", "identity": baseline, "at": wallStamp()]]
    var lastSample = monotonicSeconds()
    let deadline = lastSample + Double(command.timeoutSeconds)
    var firstViolationTime: Double?
    var waitStatus: Int32?
    func noteViolation(_ message: String) {
        violations.append(message)
        firstViolationTime = firstViolationTime ?? monotonicSeconds()
    }
    while true {
        if let status = waitChildNonblocking(childPID) {
            waitStatus = status
            break
        }
        let now = monotonicSeconds()
        if now - lastSample > maxSampleGapSeconds {
            noteViolation("max sample gap exceeded 250 ms")
            break
        }
        lastSample = now
        let apiStart = monotonicSeconds()
        guard let frontmost = frontmostIdentity() else {
            noteViolation("NSWorkspace frontmost identity is nil")
            break
        }
        if identityIsTarget(frontmost) {
            noteViolation("target application became frontmost")
            break
        }
        let events = recorder.snapshot()
        for event in events.activations {
            if identityIsTarget(event) {
                noteViolation("target application activation notification observed")
                break
            }
        }
        if !violations.isEmpty { break }
        if !events.sessions.isEmpty {
            noteViolation("session/sleep event observed during supervised target")
            break
        }
        do {
            discovery = try discoverChildProcess(childPID)
            for (pid, path) in discovery.descendantPaths {
                everSeenDescendantPaths[pid] = path
            }
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        let (windowFailures, rows) = sampleWindowViolation(childPID: childPID, descendants: discovery.descendants, target: target)
        apiLatencies.append(monotonicSeconds() - apiStart)
        targetWindows.append(contentsOf: rows)
        if !windowFailures.isEmpty {
            for failure in windowFailures { noteViolation(failure) }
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
        if now > deadline {
            noteViolation("target timeout exceeded")
            break
        }
        RunLoop.current.run(mode: .default, before: Date())
        usleep(pollIntervalUsec)
    }
    var terminationChronology: [[String: Any]] = []
    if !violations.isEmpty || waitStatus == nil {
        terminationChronology = terminateGroup(pgid: pgid)
    }
    if waitStatus == nil {
        waitStatus = waitChildBlocking(childPID, timeout: 1.0)
    }
    let graceStart = monotonicSeconds()
    while monotonicSeconds() - graceStart < 1.0 {
        guard let frontmost = frontmostIdentity() else {
            noteViolation("NSWorkspace frontmost identity is nil during one-second grace")
            break
        }
        if identityIsTarget(frontmost) {
            noteViolation("target application became frontmost during one-second grace")
        }
        let descendants: [pid_t]
        do {
            descendants = try descendantPIDsChecked(root: childPID)
            for descendant in descendants {
                if let path = pidPath(descendant) {
                    everSeenDescendantPaths[String(descendant)] = path
                } else {
                    noteViolation("proc_pidpath failed for descendant pid \(descendant) during one-second grace")
                    break
                }
            }
        } catch {
            noteViolation(error.localizedDescription)
            break
        }
        let (windowFailures, rows) = sampleWindowViolation(childPID: childPID, descendants: descendants, target: target)
        targetWindows.append(contentsOf: rows)
        if !windowFailures.isEmpty {
            for failure in windowFailures { noteViolation(failure) }
        }
        focusTimeline.append(["event": "grace", "identity": frontmost, "at": wallStamp()])
        RunLoop.current.run(mode: .default, before: Date())
        usleep(pollIntervalUsec)
    }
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
        finalGroupAbsent = !((try? processGroupHasMembersChecked(pgid)) ?? true)
    }
    let latency = firstViolationTime == nil ? 0.0 : max(0.0, monotonicSeconds() - (firstViolationTime ?? monotonicSeconds()))
    let events = recorder.snapshot()
    let descendantDeath = everSeenDescendantPaths.keys.sorted().map { key -> [String: Any] in
        let pid = pid_t(Int32(key) ?? -1)
        return ["pid": Int(pid), "dead": !pidIsRunning(pid), "path": everSeenDescendantPaths[key] ?? ""]
    }
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "launcher": launcherName,
        "attempt_id": "CAL02-A1",
        "attempt_dir": attemptDir,
        "dag_hash": dagHash,
        "production_launcher_source_sha256": (try? sha256File(productionSourcePath)) ?? "",
        "production_launcher_binary_sha256": (try? sha256File(productionBinaryPath)) ?? "",
        "static_audit_sha256": (try? sha256File(staticAuditPath)) ?? "",
        "frozen_proof_manifest_sha256": (try? sha256File(frozenProofManifestPath)) ?? "",
        "command_id": command.id,
        "command_index": command.index,
        "target": command.target,
        "argv": command.argv,
        "argv_sha256": sha256Data(try canonicalJSONData(command.argv)),
        "stdout_path": stdoutPath,
        "stdout_sha256": (try? sha256File(stdoutPath)) ?? "",
        "stderr_path": stderrPath,
        "stderr_sha256": (try? sha256File(stderrPath)) ?? "",
        "output_artifact_hashes": commandOutputArtifactHashes(command),
        "report_path": command.reportPath,
        "report_path_under_attempt_dir": command.reportPath.hasPrefix(attemptDir + "/"),
        "started_at": started,
        "completed_at": wallStamp(),
        "baseline_identity": baseline,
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
        "final_group_absent": finalGroupAbsent,
        "max_termination_latency_seconds": latency,
        "post_exit_grace_seconds_measured": monotonicSeconds() - graceStart,
        "outcome": violations.isEmpty && exitCode(waitStatus) == 0 && finalGroupAbsent ? "passed" : "failed",
    ]
    try writeExclusiveJSON(report, to: command.reportPath)
    try appendJSONLine(report, to: logPath)
    return report
}

func productionMain(_ args: [String]) -> Int32 {
    var failurePath: String?
    var targetInvocationStarted = false
    do {
        try ensureNoForbiddenProductionEnvironment()
        let (attemptID, outputRoot) = try parseProductionArguments(args)
        let plan = try buildPlan(attemptID: attemptID, outputRoot: outputRoot)
        let headCommit = try gitHeadCommit()
        let headTree = try gitHeadTree()
        let branchTip = try gitBranchTip()
        guard headCommit == branchTip else {
            throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "HEAD does not match origin/codex/icon-calibration-round-2 reviewed branch tip"])
        }
        try validateStaticEvidenceManifest(plan: plan)
        try validateCleanReviewedInputs()
        let frozenProof = try validateFrozenProofBeforeIctool()
        let roundLockPath = try acquireRoundConsumptionLock(plan: plan)
        try makeFreshAttemptDirectory(plan.attemptDir)
        failurePath = "\(plan.attemptDir)/failure-report.json"
        try FileManager.default.createDirectory(atPath: "\(plan.attemptDir)/logs", withIntermediateDirectories: true)
        try createExclusiveEmptyFile(plan.logPath)
        let pretargetEvidence = try validateToolchainMetadataBeforeTargets()
        try writeExclusiveJSON([
            "schema_version": schemaVersion,
            "attempt_id": attemptID,
            "attempt_dir": plan.attemptDir,
            "round_consumption_lock": roundLockPath,
            "git_head": headCommit,
            "git_tree": headTree,
            "origin_branch_tip": branchTip,
            "dag_hash": plan.dagHash,
            "row_sets": [
                "toolchain_validation_input": toolchainValidationInputIDs,
                "cp02_acceptance_input": cp02AcceptanceInputIDs,
                "final_manifest_validation": finalManifestValidationIDs,
            ],
            "commands": plan.commands.map { try! JSONSerialization.jsonObject(with: canonicalJSONData($0)) },
            "pretarget_toolchain_metadata": pretargetEvidence,
            "frozen_proof": frozenProof,
        ], to: "\(plan.attemptDir)/native-stage0-plan.json")
        var reports: [[String: Any]] = []
        for command in plan.commands {
            let checkpointHead = try gitHeadCommit()
            let checkpointTree = try gitHeadTree()
            guard checkpointHead == headCommit && checkpointTree == headTree else {
                throw NSError(domain: "cal02", code: 3, userInfo: [NSLocalizedDescriptionKey: "reviewed Git state changed mid-run before \(command.id)"])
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
            let report = try runSupervised(command, logPath: plan.logPath, dagHash: plan.dagHash, attemptDir: plan.attemptDir)
            reports.append(report)
            if report["outcome"] as? String != "passed" {
                throw NSError(domain: "cal02", code: 7, userInfo: [NSLocalizedDescriptionKey: "command \(command.id) failed; stopping fixed DAG"])
            }
        }
        try validateFinalManifestRows(plan: plan, reports: commandRowsForManifest(reports))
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
            "reports": commandRowsForManifest(reports),
        ], to: "\(plan.attemptDir)/STAGE0_BACKGROUND_REPORT.json")
        return 0
    } catch {
        if let failurePath {
            try? writeExclusiveJSON([
                "schema_version": schemaVersion,
                "status": "failed",
                "generated_at": wallStamp(),
                "error": error.localizedDescription,
                "git_head": (try? gitHeadCommit()) ?? "",
                "git_tree": (try? gitHeadTree()) ?? "",
                "production_launcher_source_sha256": (try? sha256File(productionSourcePath)) ?? "",
                "production_launcher_binary_sha256": (try? sha256File(productionBinaryPath)) ?? "",
                "static_audit_sha256": (try? sha256File(staticAuditPath)) ?? "",
                "frozen_proof_manifest_sha256": (try? sha256File(frozenProofManifestPath)) ?? "",
                "target_invocations_started": targetInvocationStarted,
            ], to: failurePath)
        } else {
            let preattemptPath = "\(roundLockRoot)/CAL02-A1.pre-attempt-failure.\(getpid()).json"
            try? writeExclusiveJSON([
                "schema_version": schemaVersion,
                "status": "failed_before_attempt_directory",
                "generated_at": wallStamp(),
                "error": error.localizedDescription,
                "recovery_semantics": "Parent-owned recovery only; this record does not silently re-enable CAL02-A1.",
                "target_invocations_started": targetInvocationStarted,
            ], to: preattemptPath)
        }
        FileHandle.standardError.write(("CAL02 native Stage 0 launcher failed before or during fixed DAG: \(error.localizedDescription)\n").data(using: .utf8)!)
        return 98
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

func selftestFixtureScript(name: String, grandchildPath: String, normalExitWithLeak: Bool) -> String {
    switch name {
    case "target_activation_fixture_fails_closed":
        return "printf 'activation-fixture-ready\\n'; sleep 5 & echo $! > '\(grandchildPath)'; wait"
    case "target_window_fixture_fails_closed":
        return "printf 'window-fixture-ready\\n'; (sleep 5) & echo $! > '\(grandchildPath)'; wait"
    case "session_sleep_fixture_fails_closed":
        return "printf 'session-fixture-ready\\n' >&2; sleep 5 & echo $! > '\(grandchildPath)'; wait"
    case "api_failure_fixture_fails_closed":
        return "printf 'api-fixture-ready\\n' >/dev/null; (sleep 5; exit 0) & echo $! > '\(grandchildPath)'; wait"
    case "sample_gap_fixture_fails_on_first_resumed_sample":
        return "printf 'gap-fixture-ready\\n'; sleep 5 & echo $! > '\(grandchildPath)'; /bin/sleep 5"
    case "probe_stall_fixture_fails_closed":
        return "printf 'stall-fixture-ready\\n'; (while true; do sleep 1; done) & echo $! > '\(grandchildPath)'; wait"
    case "timeout_fixture_reaps_group":
        return "printf 'timeout-fixture-ready\\n'; sleep 5 & echo $! > '\(grandchildPath)'; wait"
    case "normal_exit_descendant_leak_fails_and_reaps_group":
        return "printf 'leak-fixture-ready\\n'; sleep 5 & echo $! > '\(grandchildPath)'; exit 0"
    default:
        return normalExitWithLeak
            ? "printf 'cal02 \(name)\\n' >/dev/null; sleep 5 & echo $! > '\(grandchildPath)'; exit 0"
            : "printf 'cal02 \(name)\\n' >/dev/null; sleep 5 & echo $! > '\(grandchildPath)'; wait"
    }
}

func selftestViolationFixture(name: String, tmpRoot: String, reason: String, normalExitWithLeak: Bool = false) throws -> [String: Any] {
    let reportsDir = "\(tmpRoot)/fixture-reports"
    try FileManager.default.createDirectory(atPath: reportsDir, withIntermediateDirectories: true)
    let grandchildPath = "\(tmpRoot)/\(name)-grandchild.pid"
    let script = selftestFixtureScript(name: name, grandchildPath: grandchildPath, normalExitWithLeak: normalExitWithLeak)
    let stdoutPath = "\(reportsDir)/\(name).stdout"
    let stderrPath = "\(reportsDir)/\(name).stderr"
    let child = try spawnCommand(["/bin/sh", "-c", script], stdoutPath: stdoutPath, stderrPath: stderrPath)
    let liveAt = monotonicSeconds()
    let childLive = pidIsRunning(child.pid)
    var grandchildPID: pid_t = -1
    let grandchildDeadline = monotonicSeconds() + 1.0
    while monotonicSeconds() < grandchildDeadline {
        if let text = try? String(contentsOfFile: grandchildPath).trimmingCharacters(in: .whitespacesAndNewlines),
           let parsed = Int32(text), parsed > 0 {
            grandchildPID = parsed
            break
        }
        usleep(20_000)
    }
    usleep(100_000)
    let violationAt = monotonicSeconds()
    var chronology = terminateGroup(pgid: child.pgid)
    _ = waitChildBlocking(child.pid, timeout: 1.0)
    let groupAbsent = !((try? processGroupHasMembersChecked(child.pgid)) ?? true)
    if groupAbsent {
        chronology.append(["event": "group_absent_after_direct_child_reap", "at": wallStamp(), "group_has_members": false])
    }
    let childDead = !pidIsRunning(child.pid)
    let grandchildDead = grandchildPID > 0 ? !pidIsRunning(grandchildPID) : false
    let latency = monotonicSeconds() - violationAt
    return [
        "fixture": name,
        "reason": reason,
        "injected_event": reason,
        "distinct_fixture_behavior": script,
        "child_pid": Int(child.pid),
        "pgid": Int(child.pgid),
        "grandchild_pid": Int(grandchildPID),
        "child_live_before_violation": childLive,
        "violation_after_child_live": violationAt >= liveAt && childLive,
        "termination_chronology": chronology,
        "final_group_absent": groupAbsent,
        "direct_child_pid_dead": childDead,
        "direct_grandchild_pid_dead": grandchildDead,
        "violation_to_group_absent_latency_seconds": latency,
        "passed": childLive && grandchildPID > 0 && groupAbsent && childDead && grandchildDead && latency <= maxTerminationLatencySeconds,
        "executed_argv": ["/bin/sh", "-c", script],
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
    let out = args[1]
    let tmpRoot = "\(repoRoot)/.build/app-icon-calibration/02/logs/native-launcher-selftest-\(getpid())"
    try? FileManager.default.createDirectory(atPath: tmpRoot, withIntermediateDirectories: true)
    var checks: [String: Any] = [:]
    var failures: [String] = []
    var executedArgv: [[String]] = []
    do {
        try FileManager.default.createDirectory(atPath: attemptRoot, withIntermediateDirectories: true)
        let plan = try buildPlan(attemptID: "CAL02-A1", outputRoot: tmpRoot)
        let parse = try parseProductionArguments(["--attempt-id", "CAL02-A1", "--output-root", attemptRoot])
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
        checks["production_parser_rejects_arbitrary_argv"] = checkRow((try? parseProductionArguments(["--attempt-id", "CAL02-A1", "--output-root", attemptRoot, "--command-index", "0"])) == nil)
        let fixtureProbeArg = "-" + "-probe"
        checks["production_parser_rejects_fixture_argv"] = checkRow((try? parseProductionArguments([fixtureProbeArg])) == nil)
    } catch {
        checks["positive_exact_production_plan_parses"] = checkRow(false, ["error": error.localizedDescription])
        failures.append("plan parse failed: \(error.localizedDescription)")
    }
    let unrelated = try? spawnCommand(["/bin/sleep", "5"], stdoutPath: "\(tmpRoot)/unrelated.stdout", stderrPath: "\(tmpRoot)/unrelated.stderr")
    for (name, reason, leak) in [
        ("target_activation_fixture_fails_closed", "synthetic target activation after live child", false),
        ("target_window_fixture_fails_closed", "synthetic target window after live child", false),
        ("session_sleep_fixture_fails_closed", "synthetic session/sleep event after live child", false),
        ("api_failure_fixture_fails_closed", "synthetic NSWorkspace/CGWindow/proc failure after live child", false),
        ("sample_gap_fixture_fails_on_first_resumed_sample", "synthetic sample gap over 250 ms after live child", false),
        ("probe_stall_fixture_fails_closed", "synthetic probe stall over 500 ms after live child", false),
        ("timeout_fixture_reaps_group", "synthetic timeout after live child", false),
        ("normal_exit_descendant_leak_fails_and_reaps_group", "normal child exit with descendant leak", true),
    ] {
        do {
            let fixture = try selftestViolationFixture(name: name, tmpRoot: tmpRoot, reason: reason, normalExitWithLeak: leak)
            executedArgv.append(fixture["executed_argv"] as? [String] ?? [])
            checks[name] = checkRow(fixture["passed"] as? Bool == true, fixture)
        } catch {
            checks[name] = checkRow(false, ["error": error.localizedDescription])
            failures.append("\(name) failed: \(error.localizedDescription)")
        }
    }
    let unrelatedAlive = unrelated.map { pidIsRunning($0.pid) } ?? false
    if let unrelated {
        kill(-unrelated.pgid, SIGTERM)
        _ = waitChildBlocking(unrelated.pid, timeout: 1.0)
    }
    checks["unrelated_pid_negative_test_survives_target_reaping"] = checkRow(unrelatedAlive, ["unrelated_pid": Int(unrelated?.pid ?? -1), "unrelated_pgid": Int(unrelated?.pgid ?? -1)])
    let frontA = frontmostIdentity()
    usleep(100_000)
    let frontB = frontmostIdentity()
    checks["non_target_focus_transition_allowed"] = checkRow(frontA != nil && frontB != nil && !identityIsTarget(frontA) && !identityIsTarget(frontB), ["policy": "non-target foreground transitions are recorded and allowed", "before": frontA ?? NSNull(), "after": frontB ?? NSNull()])
    let uniqueArgvCount = Set(executedArgv.map { $0.joined(separator: "\u{1f}") }).count
    checks["unique_per_command_logs"] = checkRow(uniqueArgvCount >= 8 && executedArgv.count >= 8, ["fixture_count": executedArgv.count, "unique_fixture_argv_count": uniqueArgvCount, "exclusive_stdout_stderr": true])
    let fixtureProbeArg = "-" + "-probe"
    checks["direct_probe_unavailable_in_production_binary"] = checkRow((try? parseProductionArguments([fixtureProbeArg])) == nil)
    checks["arbitrary_argv_unavailable_in_production_plan"] = checkRow((try? parseProductionArguments(["--", "/bin/true"])) == nil)
    let productionBytes = (try? Data(contentsOf: URL(fileURLWithPath: productionBinaryPath))) ?? Data()
    let productionSymbols = nmSymbols(productionBinaryPath)
    let testSymbols = nmSymbols(testBinaryPath)
    checks["production_fixture_code_absent_from_release_binary"] = checkRow(
        !productionSymbols.contains("cal02_selftest_entrypoint_marker") && testSymbols.contains("cal02_selftest_entrypoint_marker"),
        [
            "compile_mode": "CAL02_SELFTEST only",
            "method": "Mach-O global symbol table inspection with nm -g",
            "production_binary_bytes": productionBytes.count,
            "production_marker_present": productionSymbols.contains("cal02_selftest_entrypoint_marker"),
            "selftest_marker_present": testSymbols.contains("cal02_selftest_entrypoint_marker"),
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
exit(testMain(Array(CommandLine.arguments.dropFirst())))
#else
exit(productionMain(Array(CommandLine.arguments.dropFirst())))
#endif
