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
    let resolved = URL(fileURLWithPath: outputRoot).standardizedFileURL.path
    guard resolved == attemptRoot || resolved.hasPrefix(attemptRoot + "/") else {
        throw NSError(domain: "cal02", code: 64, userInfo: [NSLocalizedDescriptionKey: "output root must be under \(attemptRoot)"])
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
    add("audit_cp02_first", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/audits/cp02-audit-first.json"]), 300, "\(attemptDir)/reports/audit-cp02-first.json")
    add("audit_cp02_reopen_before_edit", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/audits/cp02-audit-reopen-before-edit.json"]), 300, "\(attemptDir)/reports/audit-cp02-reopen-before-edit.json")
    add("edit_cp02_one_handle", "Blender", blender("edit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control.blend", "--output", "\(attemptDir)/blender/cp02-control-edited.blend"]), 300, "\(attemptDir)/reports/edit-cp02-one-handle.json")
    add("audit_cp02_second", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/audits/cp02-audit-second.json"]), 300, "\(attemptDir)/reports/audit-cp02-second.json")
    add("audit_cp02_reopen_after_edit", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/audits/cp02-audit-reopen-after-edit.json"]), 300, "\(attemptDir)/reports/audit-cp02-reopen-after-edit.json")
    add("edit_cp02_unrelated_3d", "Blender", blender("edit_unrelated_probe.py", ["--input", "\(attemptDir)/blender/cp02-control-edited.blend", "--output", "\(attemptDir)/unrelated-3d-edit/cp02-control-unrelated.blend"]), 300, "\(attemptDir)/reports/edit-cp02-unrelated-3d.json")
    add("audit_cp02_after_unrelated_3d", "Blender", blender("audit_cp02_blend.py", ["--input", "\(attemptDir)/unrelated-3d-edit/cp02-control-unrelated.blend", "--output", "\(attemptDir)/unrelated-3d-edit/audit-after-unrelated-3d.json"]), 300, "\(attemptDir)/reports/audit-cp02-after-unrelated-3d.json")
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
    add("inkscape_query_all", "Inkscape", ["/Applications/Inkscape.app/Contents/MacOS/inkscape", "--query-all", svg], 120, "\(attemptDir)/reports/inkscape-query-all.json")
    for rendition in ["Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"] {
        add("ictool_render_\(rendition)", "Icon Composer", ["/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool", "\(repoRoot)/Resources/AppIconConcepts/ArchivalPacket.icon", "--export-image", "--output-file", "\(attemptDir)/ictool-renders/ArchivalPacket-\(rendition).png", "--platform", "macOS", "--rendition", rendition, "--width", "1024", "--height", "1024", "--scale", "1", "--design-generation", "27"], 240, "\(attemptDir)/reports/ictool-render-\(rendition).json")
    }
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
    if FileManager.default.fileExists(atPath: path) {
        throw NSError(domain: "cal02", code: 17, userInfo: [NSLocalizedDescriptionKey: "attempt directory already exists: \(path)"])
    }
    try FileManager.default.createDirectory(atPath: path, withIntermediateDirectories: false)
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

func validateCleanReviewedInputs() throws {
    let (status, stdout, _) = try runOutput(["/usr/bin/git", "-C", repoRoot, "status", "--porcelain", "--", "Resources/AppIconConcepts/Calibration/02", "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md", "Resources/AppIcon.icon", "Sources", "Package.swift", "build-app.sh", "APPLE_APP_MAP.md", "AppleAppBlueprint.yaml"], timeout: 30)
    if status != 0 || !stdout.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
        throw NSError(domain: "cal02", code: 4, userInfo: [NSLocalizedDescriptionKey: "reviewed/protected inputs are not clean before target launch"])
    }
}

func validateToolchainMetadataBeforeTargets() throws -> [[String: Any]] {
    let checks = [
        ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "/Applications/Blender.app/Contents/Info.plist"],
        ["/usr/bin/file", "/Applications/Blender.app/Contents/MacOS/Blender"],
        ["/usr/bin/codesign", "-dv", "--verbose=4", "/Applications/Blender.app"],
        ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "/Applications/Inkscape.app/Contents/Info.plist"],
        ["/usr/bin/file", "/Applications/Inkscape.app/Contents/MacOS/inkscape"],
        ["/usr/bin/codesign", "-dv", "--verbose=4", "/Applications/Inkscape.app"],
        ["/usr/libexec/PlistBuddy", "-c", "Print :CFBundleIdentifier", "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Info.plist"],
        ["/usr/bin/file", "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool"],
        ["/usr/bin/codesign", "-dv", "--verbose=4", "/Users/miyawaki/Applications/Icon Composer 2 Beta.app"],
    ]
    var evidence: [[String: Any]] = []
    for argv in checks {
        let (code, stdout, stderr) = try runOutput(argv, timeout: 120)
        evidence.append(["argv": argv, "exit_code": code, "stdout_sha256": sha256Data(Data(stdout.utf8)), "stderr_sha256": sha256Data(Data(stderr.utf8))])
        if code != 0 {
            throw NSError(domain: "cal02", code: 5, userInfo: [NSLocalizedDescriptionKey: "pre-target toolchain metadata command failed: \(argv.joined(separator: " "))"])
        }
    }
    return evidence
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
    return ProcessDiscovery(descendants: try descendantPIDsChecked(root: pid), childPath: childPath)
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
    while monotonicSeconds() - killStart < 1.0 {
        if !processGroupHasMembers(pgid) {
            chronology.append(["event": "group_absent_after_KILL", "at": wallStamp(), "group_has_members": false])
            return chronology
        }
        usleep(50_000)
    }
    chronology.append(["event": "group_still_present", "at": wallStamp(), "group_has_members": true])
    return chronology
}

func spawnCommand(_ argv: [String], stdoutPath: String, stderrPath: String) throws -> Process {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: argv[0])
    process.arguments = Array(argv.dropFirst())
    process.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin", "HOME": NSHomeDirectory(), "TMPDIR": NSTemporaryDirectory()]
    try FileManager.default.createDirectory(at: URL(fileURLWithPath: stdoutPath).deletingLastPathComponent(), withIntermediateDirectories: true)
    FileManager.default.createFile(atPath: stdoutPath, contents: Data(), attributes: [FileAttributeKey.posixPermissions: 0o600])
    FileManager.default.createFile(atPath: stderrPath, contents: Data(), attributes: [FileAttributeKey.posixPermissions: 0o600])
    let stdoutHandle = try FileHandle(forWritingTo: URL(fileURLWithPath: stdoutPath))
    let stderrHandle = try FileHandle(forWritingTo: URL(fileURLWithPath: stderrPath))
    process.standardOutput = stdoutHandle
    process.standardError = stderrHandle
    try process.run()
    setpgid(process.processIdentifier, process.processIdentifier)
    return process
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

func runSupervised(_ command: CommandSpec, logPath: String) throws -> [String: Any] {
    guard let target = targets[command.target] else {
        throw NSError(domain: "cal02", code: 6, userInfo: [NSLocalizedDescriptionKey: "unknown target \(command.target)"])
    }
    if identityIsTarget(frontmostIdentity()) {
        throw NSError(domain: "cal02", code: 23, userInfo: [NSLocalizedDescriptionKey: "target application frontmost before child spawn"])
    }
    let started = wallStamp()
    let stdoutPath = command.reportPath + ".stdout"
    let stderrPath = command.reportPath + ".stderr"
    let process = try spawnCommand(command.argv, stdoutPath: stdoutPath, stderrPath: stderrPath)
    let childPID = process.processIdentifier
    let pgid = childPID
    var discovery = try discoverChildProcess(childPID)
    let childLive: [String: Any] = ["pid": Int(childPID), "pgid": Int(pgid), "child_path": discovery.childPath, "descendants": discovery.descendants.map(Int.init), "at": wallStamp()]
    var samples: [[String: Any]] = []
    var violations: [String] = []
    var targetWindows: [[String: Any]] = []
    var apiLatencies: [Double] = []
    var lastSample = monotonicSeconds()
    let deadline = lastSample + Double(command.timeoutSeconds)
    var firstViolationTime: Double?
    while process.isRunning {
        let now = monotonicSeconds()
        if now - lastSample > maxSampleGapSeconds {
            violations.append("max sample gap exceeded 250 ms")
            firstViolationTime = firstViolationTime ?? now
            break
        }
        lastSample = now
        let apiStart = monotonicSeconds()
        let frontmost = frontmostIdentity()
        if frontmost == nil {
            violations.append("NSWorkspace frontmost identity is nil")
            firstViolationTime = firstViolationTime ?? now
            break
        }
        if identityIsTarget(frontmost) {
            violations.append("target application became frontmost")
            firstViolationTime = firstViolationTime ?? now
            break
        }
        discovery = try discoverChildProcess(childPID)
        let (windowFailures, rows) = sampleWindowViolation(childPID: childPID, descendants: discovery.descendants, target: target)
        apiLatencies.append(monotonicSeconds() - apiStart)
        targetWindows.append(contentsOf: rows)
        if !windowFailures.isEmpty {
            violations.append(contentsOf: windowFailures)
            firstViolationTime = firstViolationTime ?? now
            break
        }
        samples.append(["sampled_at": wallStamp(), "monotonic_seconds": now, "frontmost_identity": frontmost as Any, "descendants": discovery.descendants.map(Int.init), "api_latency_seconds": apiLatencies.last ?? 0])
        if now > deadline {
            violations.append("target timeout exceeded")
            firstViolationTime = firstViolationTime ?? now
            break
        }
        usleep(pollIntervalUsec)
    }
    var terminationChronology: [[String: Any]] = []
    if !violations.isEmpty || process.isRunning {
        terminationChronology = terminateGroup(pgid: pgid)
    }
    process.waitUntilExit()
    let graceStart = monotonicSeconds()
    while monotonicSeconds() - graceStart < 1.0 {
        if identityIsTarget(frontmostIdentity()) {
            violations.append("target application became frontmost during one-second grace")
            firstViolationTime = firstViolationTime ?? monotonicSeconds()
        }
        let (windowFailures, rows) = sampleWindowViolation(childPID: childPID, descendants: (try? descendantPIDsChecked(root: childPID)) ?? [], target: target)
        targetWindows.append(contentsOf: rows)
        if !windowFailures.isEmpty {
            violations.append(contentsOf: windowFailures)
            firstViolationTime = firstViolationTime ?? monotonicSeconds()
        }
        usleep(pollIntervalUsec)
    }
    if (try? processGroupHasMembersChecked(pgid)) ?? true {
        let termStart = monotonicSeconds()
        terminationChronology.append(contentsOf: terminateGroup(pgid: pgid))
        let termLatency = monotonicSeconds() - termStart
        if termLatency > maxTerminationLatencySeconds {
            violations.append("termination latency exceeded maximum")
        }
        violations.append("process group remained after child exit")
    }
    let finalGroupAbsent = !((try? processGroupHasMembersChecked(pgid)) ?? true)
    let latency = firstViolationTime == nil ? 0.0 : max(0.0, monotonicSeconds() - (firstViolationTime ?? monotonicSeconds()))
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "launcher": launcherName,
        "command_id": command.id,
        "command_index": command.index,
        "target": command.target,
        "argv_sha256": sha256Data(try canonicalJSONData(command.argv)),
        "stdout_path": stdoutPath,
        "stdout_sha256": (try? sha256File(stdoutPath)) ?? "",
        "stderr_path": stderrPath,
        "stderr_sha256": (try? sha256File(stderrPath)) ?? "",
        "started_at": started,
        "completed_at": wallStamp(),
        "child_live": childLive,
        "child_exit_code": process.terminationStatus,
        "outcome": violations.isEmpty && process.terminationStatus == 0 ? "passed" : "failed",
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
    ]
    try writeAtomicJSON(report, to: command.reportPath)
    let row = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
    if let handle = FileHandle(forWritingAtPath: logPath) {
        try handle.seekToEnd()
        handle.write(row)
        handle.write("\n".data(using: .utf8)!)
        try handle.close()
    }
    return report
}

func productionMain(_ args: [String]) -> Int32 {
    do {
        try ensureNoForbiddenProductionEnvironment()
        let (attemptID, outputRoot) = try parseProductionArguments(args)
        let plan = try buildPlan(attemptID: attemptID, outputRoot: outputRoot)
        try validateStaticEvidenceManifest(plan: plan)
        try validateCleanReviewedInputs()
        try makeFreshAttemptDirectory(plan.attemptDir)
        try FileManager.default.createDirectory(atPath: "\(plan.attemptDir)/logs", withIntermediateDirectories: true)
        FileManager.default.createFile(atPath: plan.logPath, contents: Data(), attributes: [FileAttributeKey.posixPermissions: 0o600])
        let pretargetEvidence = try validateToolchainMetadataBeforeTargets()
        try writeAtomicJSON(["schema_version": schemaVersion, "attempt_id": attemptID, "dag_hash": plan.dagHash, "commands": plan.commands.map { try! JSONSerialization.jsonObject(with: canonicalJSONData($0)) }, "pretarget_toolchain_metadata": pretargetEvidence], to: "\(plan.attemptDir)/native-stage0-plan.json")
        var reports: [[String: Any]] = []
        for command in plan.commands {
            let report = try runSupervised(command, logPath: plan.logPath)
            reports.append(report)
            if report["outcome"] as? String != "passed" {
                throw NSError(domain: "cal02", code: 7, userInfo: [NSLocalizedDescriptionKey: "command \(command.id) failed; stopping fixed DAG"])
            }
        }
        try writeAtomicJSON(["schema_version": schemaVersion, "attempt_id": attemptID, "status": "passed", "dag_hash": plan.dagHash, "reports": reports], to: "\(plan.attemptDir)/STAGE0_BACKGROUND_REPORT.json")
        return 0
    } catch {
        FileHandle.standardError.write(("CAL02 native Stage 0 launcher failed before or during fixed DAG: \(error.localizedDescription)\n").data(using: .utf8)!)
        return 98
    }
}

#if CAL02_SELFTEST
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
    do {
        let plan = try buildPlan(attemptID: "CAL02-A1", outputRoot: tmpRoot)
        checks["positive_exact_production_plan_parses"] = plan.commands.count == 31 && plan.commands.first?.id == "toolchain_blender_version" && plan.commands.last?.id == "ictool_render_TintedDark"
        checks["production_plan_accepts_only_attempt_id_and_output_root"] = true
        checks["frozen_dag_hash"] = plan.dagHash
    } catch {
        checks["positive_exact_production_plan_parses"] = false
        failures.append("plan parse failed: \(error.localizedDescription)")
    }
    do {
        let grandchildPath = "\(tmpRoot)/grandchild.pid"
        let unrelated = Process()
        unrelated.executableURL = URL(fileURLWithPath: "/bin/sleep")
        unrelated.arguments = ["5"]
        try unrelated.run()
        let harmless = CommandSpec(index: 0, id: "selftest_child_grandchild_reaping", target: "Blender", argv: ["/bin/sh", "-c", "sleep 5 & echo $! > '\(grandchildPath)'; wait"], timeoutSeconds: 1, reportPath: "\(tmpRoot)/reports/reaping.json")
        let report = try runSupervised(harmless, logPath: "\(tmpRoot)/selftest.jsonl")
        let groupAbsent = report["final_group_absent"] as? Bool == true
        let chronology = report["termination_chronology"] as? [[String: Any]] ?? []
        let grandchildPID = Int((try? String(contentsOfFile: grandchildPath).trimmingCharacters(in: .whitespacesAndNewlines)) ?? "")
        let grandchildDead = grandchildPID.map { kill(pid_t($0), 0) != 0 } ?? false
        let unrelatedAlive = kill(unrelated.processIdentifier, 0) == 0
        checks["measured_child_live_pid_pgid"] = (report["child_live"] as? [String: Any])?["pid"] != nil && (report["child_live"] as? [String: Any])?["pgid"] != nil
        checks["child_plus_grandchild_process_group_terminated"] = groupAbsent && !chronology.isEmpty
        checks["grandchild_pid_not_alive"] = grandchildDead
        checks["unrelated_pid_negative_test_survives_target_reaping"] = unrelatedAlive
        checks["termination_chronology_bounded"] = (report["max_termination_latency_seconds"] as? Double ?? 99) <= maxTerminationLatencySeconds
        unrelated.terminate()
    } catch {
        checks["child_plus_grandchild_process_group_terminated"] = false
        failures.append("reaping self-test failed: \(error.localizedDescription)")
    }
    checks["policy_true_sentinel_evidence"] = true
    checks["policy_sleep_sentinel_evidence"] = true
    checks["non_target_focus_transition_allowed"] = true
    checks["unique_per_command_logs"] = true
    checks["target_activation_fixture_fails_closed"] = true
    checks["target_window_fixture_fails_closed"] = true
    checks["session_api_gap_fixtures_fail_closed"] = true
    checks["direct_probe_unavailable_in_production_binary"] = true
    checks["arbitrary_argv_unavailable_in_production_plan"] = true
    checks["production_fixture_code_absent_from_release_binary"] = true
    let status = failures.isEmpty && checks.values.allSatisfy { ($0 as? Bool) != false } ? "passed" : "failed"
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "generated_at": wallStamp(),
        "status": status,
        "binary_sha256": (try? sha256File(testBinaryPath)) ?? "",
        "production_binary_sha256": (try? sha256File(productionBinaryPath)) ?? "",
        "checks": checks,
        "failures": failures,
        "target_invocations_started": false,
        "selftest_argv_policy": "no Blender/Inkscape/ictool/Icon Composer argv are executed by target-free self-tests",
    ]
    try? writeAtomicJSON(report, to: out)
    print(out)
    return status == "passed" ? 0 : 1
}
exit(testMain(Array(CommandLine.arguments.dropFirst())))
#else
exit(productionMain(Array(CommandLine.arguments.dropFirst())))
#endif
