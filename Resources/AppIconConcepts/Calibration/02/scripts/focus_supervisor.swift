import AppKit
import CoreGraphics
import Darwin

let schemaVersion = 1
let supervisorName = "swift-nsworkspace-cgwindow-supervisor"
let pollIntervalUsec: useconds_t = 50_000
let stableReadUsec: useconds_t = 100_000
let graceUsec: useconds_t = 1_000_000
let heartbeatLimitSeconds = 0.500
let maxSampleGapSeconds = 0.250
let initialHeartbeatLimitSeconds = 0.500
let darwinFIONREAD = UInt(1_074_030_207)
let pollIntervalSeconds = Double(pollIntervalUsec) / 1_000_000.0
let internalSelfTestActive = "CAL02_SUPERVISOR_INTERNAL_SELFTEST_ACTIVE"
let internalSelfTestToken = "CAL02_SUPERVISOR_INTERNAL_SELFTEST_TOKEN"
let repoRoot = "/Users/miyawaki/tools/glean-mac"
let supervisorSourcePath = "\(repoRoot)/Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"
let staticAuditPath = "\(repoRoot)/Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
let supervisorReviewHashPath = "\(repoRoot)/Resources/AppIconConcepts/Calibration/02/review/focus-supervisor.sha256"

struct ProductionAuthorization {
    let payload: [String: Any]
    let command: [String: Any]
    let payloadSHA256: String
}

struct Target {
    let name: String
    let bundleID: String
    let processNames: [String]
}

struct SpawnedTarget {
    let pid: pid_t
    let pgid: pid_t
    let stdoutFD: Int32
    let stderrFD: Int32
}

struct TargetPIDResolution {
    let pids: Set<Int32>
    let failures: [String]
}

struct TerminationResult {
    let chronology: [[String: Any]]
    let childExitCode: Int32?
    let groupRemaining: Bool
}

func usage() -> Never {
    fputs("""
    usage:
      focus_supervisor --log <jsonl> [--timeout-seconds n] --target name:bundle:process[,process] -- command...
      focus_supervisor --probe --run-dir <dir> --target name:bundle:process[,process]
      focus_supervisor --self-test --output <json>
    """, stderr)
    exit(64)
}

func monotonicSeconds() -> Double {
    var ts = timespec()
    clock_gettime(CLOCK_MONOTONIC, &ts)
    return Double(ts.tv_sec) + Double(ts.tv_nsec) / 1_000_000_000.0
}

func wallStamp() -> String {
    ISO8601DateFormatter().string(from: Date())
}

func parseTargets(_ values: [String]) -> [Target] {
    values.map { value in
        let parts = value.split(separator: ":", maxSplits: 2).map(String.init)
        if parts.count != 3 { usage() }
        return Target(name: parts[0], bundleID: parts[1], processNames: parts[2].split(separator: ",").map(String.init))
    }
}

func dictTarget(_ target: Target) -> [String: Any] {
    ["name": target.name, "bundle_id": target.bundleID, "process_names": target.processNames]
}

func fixtureAllowed() -> Bool {
    let env = ProcessInfo.processInfo.environment
    return env[internalSelfTestActive] == "1" && !(env[internalSelfTestToken] ?? "").isEmpty
}

func fixtureMode() -> String {
    guard fixtureAllowed() else { return "" }
    return ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_FIXTURE"] ?? ""
}

func fixtureChildLive() -> Bool {
    fixtureAllowed() && ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_FIXTURE_CHILD_LIVE"] == "1"
}

func fixtureTargetIdentity() -> [String: Any] {
    [
        "pid": Int(getpid()),
        "bundle_id": "org.blenderfoundation.blender",
        "localized_name": "Blender",
        "path": "/Applications/Blender.app/Contents/MacOS/Blender"
    ]
}

func fixtureNonTargetIdentity(_ name: String = "Finder") -> [String: Any] {
    [
        "pid": Int(getpid()),
        "bundle_id": name == "OSRS" ? "com.jagex.osrs" : "com.apple.finder",
        "localized_name": name,
        "path": name == "OSRS" ? "/Applications/OSRS.app/Contents/MacOS/OSRS" : "/System/Library/CoreServices/Finder.app/Contents/MacOS/Finder"
    ]
}

func frontmostIdentity() -> [String: Any]? {
    switch fixtureMode() {
    case "nil_frontmost" where fixtureChildLive():
        return nil
    case "malformed_frontmost" where fixtureChildLive():
        return ["pid": "not-an-int", "bundle_id": 17, "localized_name": NSNull(), "path": ""]
    case "target_baseline":
        return fixtureTargetIdentity()
    case "non_target_switch_after_ready":
        return fixtureNonTargetIdentity(ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_FIXTURE_SWITCHED"] == "1" ? "OSRS" : "Finder")
    default:
        break
    }
    guard let app = NSWorkspace.shared.frontmostApplication else {
        return nil
    }
    return [
        "pid": Int(app.processIdentifier),
        "bundle_id": app.bundleIdentifier ?? "",
        "localized_name": app.localizedName ?? "",
        "path": app.executableURL?.path ?? ""
    ]
}

func sameIdentity(_ left: [String: Any]?, _ right: [String: Any]?) -> Bool {
    guard let left, let right else { return false }
    for key in ["pid", "bundle_id", "localized_name", "path"] {
        if String(describing: left[key] ?? "") != String(describing: right[key] ?? "") {
            return false
        }
    }
    return true
}

func stringField(_ identity: [String: Any]?, _ key: String) -> String {
    guard let identity else { return "" }
    return String(describing: identity[key] ?? "")
}

func intField(_ identity: [String: Any]?, _ key: String) -> Int32? {
    guard let identity, let value = identity[key] else { return nil }
    if let number = value as? NSNumber {
        return number.int32Value
    }
    if let intValue = value as? Int {
        return Int32(intValue)
    }
    if let int32Value = value as? Int32 {
        return int32Value
    }
    return nil
}

func identityValidationFailures(_ identity: [String: Any]?, label: String) -> [String] {
    guard let identity else {
        return ["\(label) NSWorkspace identity is nil"]
    }
    var failures: [String] = []
    guard let pid = intField(identity, "pid") else {
        failures.append("\(label) NSWorkspace identity pid malformed")
        return failures
    }
    for key in ["bundle_id", "localized_name", "path"] {
        if identity[key] != nil && !(identity[key] is String) {
            failures.append("\(label) NSWorkspace identity \(key) malformed")
        }
    }
    let path = stringField(identity, "path")
    if path.isEmpty && pidPath(pid) == nil {
        failures.append("\(label) NSWorkspace/proc owner resolution failed for pid \(pid)")
    }
    return failures
}

func canonicalContentsRoots(_ target: Target) -> [String] {
    var roots: [String] = []
    switch target.bundleID {
    case "org.blenderfoundation.blender":
        roots.append("/Applications/Blender.app/Contents/")
    case "org.inkscape.Inkscape":
        roots.append("/Applications/Inkscape.app/Contents/")
    case "com.apple.IconComposer":
        roots.append("/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/")
    default:
        break
    }
    for app in NSWorkspace.shared.runningApplications where app.bundleIdentifier == target.bundleID {
        if let bundle = app.bundleURL?.path, bundle.hasSuffix(".app") {
            roots.append(bundle + "/Contents/")
        }
        if let executable = app.executableURL?.path, let range = executable.range(of: ".app/Contents/") {
            roots.append(String(executable[..<range.upperBound]))
        }
    }
    return Array(Set(roots)).sorted()
}

func pathMatchesCanonicalRoot(_ path: String, target: Target) -> Bool {
    canonicalContentsRoots(target).contains { path.hasPrefix($0) }
}

func identityIsTarget(_ identity: [String: Any]?, targets: [Target]) -> Bool {
    guard let identity else { return false }
    let bundleID = stringField(identity, "bundle_id")
    let path = stringField(identity, "path")
    let pid = intField(identity, "pid")
    for target in targets {
        if bundleID == target.bundleID {
            return true
        }
        if !path.isEmpty && pathMatchesCanonicalRoot(path, target: target) {
            return true
        }
        if path.isEmpty, let pid, let resolvedPath = pidPath(pid), pathMatchesCanonicalRoot(resolvedPath, target: target) {
            return true
        }
    }
    return false
}

func targetActivationEvents(_ events: [[String: Any]], targets: [Target]) -> [[String: Any]] {
    events.filter { identityIsTarget($0, targets: targets) }
}

func focusTransitionTimeline(_ samples: [[String: Any]]) -> [[String: Any]] {
    var timeline: [[String: Any]] = []
    var previous: [String: Any]? = nil
    for sample in samples {
        guard let current = sample["frontmost_identity"] as? [String: Any] else { continue }
        let changedFromPrevious = previous == nil || !sameIdentity(current, previous)
        if changedFromPrevious {
            timeline.append([
                "sampled_at": sample["sampled_at"] ?? "",
                "monotonic_seconds": sample["monotonic_seconds"] ?? 0.0,
                "frontmost_identity": current,
                "frontmost_is_target": sample["frontmost_is_target"] ?? false,
                "changed_from_baseline": sample["frontmost_changed_from_baseline"] ?? false
            ])
        }
        previous = current
    }
    return timeline
}

func runningApplicationPIDs(targets: [Target]) -> Set<Int32> {
    var pids = Set<Int32>()
    let rootsByBundle = Dictionary(uniqueKeysWithValues: targets.map { ($0.bundleID, canonicalContentsRoots($0)) })
    for app in NSWorkspace.shared.runningApplications {
        let bundleID = app.bundleIdentifier ?? ""
        let executable = app.executableURL?.path ?? ""
        for target in targets {
            let roots = rootsByBundle[target.bundleID] ?? []
            if bundleID == target.bundleID || roots.contains(where: { executable.hasPrefix($0) }) {
                pids.insert(app.processIdentifier)
            }
        }
    }
    return pids
}

func runningApplicationPIDResolution(targets: [Target]) -> TargetPIDResolution {
    var pids = Set<Int32>()
    var failures: [String] = []
    let rootsByBundle = Dictionary(uniqueKeysWithValues: targets.map { ($0.bundleID, canonicalContentsRoots($0)) })
    for app in NSWorkspace.shared.runningApplications {
        let bundleID = app.bundleIdentifier ?? ""
        let executable = app.executableURL?.path ?? ""
        for target in targets {
            let roots = rootsByBundle[target.bundleID] ?? []
            if bundleID == target.bundleID {
                if executable.isEmpty, pidPath(app.processIdentifier) == nil {
                    failures.append("NSRunningApplication target owner resolution failed for pid \(app.processIdentifier) bundle \(bundleID)")
                }
                pids.insert(app.processIdentifier)
            } else if !executable.isEmpty && roots.contains(where: { executable.hasPrefix($0) }) {
                pids.insert(app.processIdentifier)
            }
        }
    }
    return TargetPIDResolution(pids: pids, failures: failures)
}

func pidPath(_ pid: Int32) -> String? {
    var buffer = [CChar](repeating: 0, count: 4096)
    let count = proc_pidpath(pid, &buffer, UInt32(buffer.count))
    if count <= 0 {
        return nil
    }
    return String(cString: buffer)
}

func fallbackPIDResolution(targets: [Target]) -> TargetPIDResolution {
    let capacity = proc_listpids(UInt32(PROC_ALL_PIDS), 0, nil, 0)
    if capacity <= 0 {
        return TargetPIDResolution(pids: [], failures: ["proc_listpids target discovery failed before fallback scan"])
    }
    var raw = [pid_t](repeating: 0, count: Int(capacity) / MemoryLayout<pid_t>.stride)
    let rawByteCount = Int32(raw.count * MemoryLayout<pid_t>.stride)
    let bytes = raw.withUnsafeMutableBufferPointer { ptr in
        proc_listpids(UInt32(PROC_ALL_PIDS), 0, ptr.baseAddress, rawByteCount)
    }
    if bytes <= 0 {
        return TargetPIDResolution(pids: [], failures: ["proc_listpids target discovery returned no PID bytes"])
    }
    let count = Int(bytes) / MemoryLayout<pid_t>.stride
    var result = Set<Int32>()
    for pid in raw.prefix(count) where pid > 0 {
        guard let path = pidPath(pid) else { continue }
        for target in targets where pathMatchesCanonicalRoot(path, target: target) {
            result.insert(pid)
        }
    }
    return TargetPIDResolution(pids: result, failures: [])
}

func fallbackPIDs(targets: [Target]) -> Set<Int32> {
    fallbackPIDResolution(targets: targets).pids
}

func targetPIDs(targets: [Target]) -> Set<Int32> {
    runningApplicationPIDs(targets: targets).union(fallbackPIDs(targets: targets))
}

func targetPIDsFromWindowInfos(_ infos: [[String: Any]], targets: [Target]) -> TargetPIDResolution {
    let resolution = runningApplicationPIDResolution(targets: targets)
    var pids = resolution.pids
    var failures = resolution.failures
    if fixtureMode() == "proc_listpids_failure" && fixtureChildLive() {
        let fallback = fallbackPIDResolution(targets: targets)
        pids.formUnion(fallback.pids)
        failures.append(contentsOf: fallback.failures)
    }
    let rootsByBundle = Dictionary(uniqueKeysWithValues: targets.map { ($0.bundleID, canonicalContentsRoots($0)) })
    let windowPIDs = Set(
        infos.compactMap { info -> Int32? in
            (info[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value
        }
    )
    for info in infos {
        guard let number = info[kCGWindowOwnerPID as String] as? NSNumber else { continue }
        let pid = number.int32Value
        let ownerName = (info[kCGWindowOwnerName as String] as? String) ?? ""
        let ownerLooksRelevant = targets.contains { target in
            target.processNames.contains(ownerName) || ownerName == target.name
        }
        guard let path = pidPath(pid) else {
            if ownerLooksRelevant {
                failures.append("proc_pidpath target owner resolution failed for onscreen pid \(pid) owner \(ownerName)")
            }
            continue
        }
        for roots in rootsByBundle.values where roots.contains(where: { path.hasPrefix($0) }) {
            pids.insert(pid)
        }
    }
    if fixtureMode() == "proc_identity_failure" && fixtureChildLive() {
        failures.append("proc_pidpath target owner resolution failed for injected target-discovery fixture")
    }
    _ = windowPIDs
    return TargetPIDResolution(pids: pids, failures: failures)
}

func canonicalBounds(_ value: Any?) -> [String: Double]? {
    guard let dict = value as? [String: Any] else { return nil }
    let width = (dict["Width"] as? NSNumber)?.doubleValue ?? (dict["width"] as? NSNumber)?.doubleValue ?? .nan
    let height = (dict["Height"] as? NSNumber)?.doubleValue ?? (dict["height"] as? NSNumber)?.doubleValue ?? .nan
    let x = (dict["X"] as? NSNumber)?.doubleValue ?? (dict["x"] as? NSNumber)?.doubleValue ?? .nan
    let y = (dict["Y"] as? NSNumber)?.doubleValue ?? (dict["y"] as? NSNumber)?.doubleValue ?? .nan
    guard x.isFinite, y.isFinite, width.isFinite, height.isFinite else { return nil }
    return ["x": x, "y": y, "width": width, "height": height]
}

func finitePositiveBounds(_ value: Any?) -> Bool {
    guard let bounds = canonicalBounds(value) else { return false }
    return (bounds["width"] ?? 0) > 0 && (bounds["height"] ?? 0) > 0
}

func targetRowsFromWindowInfos(_ infos: [[String: Any]], targetPIDs: Set<Int32>) -> [[String: Any]] {
    var targetRows: [[String: Any]] = []
    for info in infos {
        let pid = (info[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value ?? (info["pid"] as? NSNumber)?.int32Value ?? -1
        let alpha = (info[kCGWindowAlpha as String] as? NSNumber)?.doubleValue ?? (info["alpha"] as? NSNumber)?.doubleValue ?? 0
        let bounds = info[kCGWindowBounds as String] ?? info["bounds"]
        if targetPIDs.contains(pid) && alpha.isFinite && alpha > 0 && finitePositiveBounds(bounds) {
            targetRows.append([
                "window_number": (info[kCGWindowNumber as String] as? NSNumber)?.intValue ?? (info["window_number"] as? NSNumber)?.intValue ?? -1,
                "pid": Int(pid),
                "owner_name": info[kCGWindowOwnerName as String] as? String ?? info["owner_name"] as? String ?? "",
                "window_name": info[kCGWindowName as String] as? String ?? info["window_name"] as? String ?? "",
                "layer": (info[kCGWindowLayer as String] as? NSNumber)?.intValue ?? (info["layer"] as? NSNumber)?.intValue ?? 0,
                "alpha": alpha,
                "bounds": canonicalBounds(bounds) ?? [:]
            ])
        }
    }
    return targetRows
}

func windowRows(targets: [Target]) -> ([[String: Any]], [[String: Any]], [String], Set<Int32>) {
    if fixtureMode() == "nil_cgwindow" && fixtureChildLive() {
        return ([], [], ["CGWindowListCopyWindowInfo returned nil"], [])
    }
    if fixtureMode() == "malformed_cgwindow" && fixtureChildLive() {
        return (
            [[
                "window_number": -1,
                "pid": -1,
                "owner_name": "MalformedFixture",
                "window_name": "MissingFields",
                "layer": 0,
                "alpha": NSNull(),
                "bounds": [:]
            ]],
            [],
            ["malformed required CoreGraphics window fields at row 0"],
            []
        )
    }
    if fixtureMode() == "target_window" || (fixtureMode() == "target_window_after_ready" && ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_FIXTURE_WINDOW_READY"] == "1") {
        let info: [String: Any] = [
            "pid": NSNumber(value: getpid()),
            "alpha": NSNumber(value: 1.0),
            "bounds": ["X": 1.0, "Y": 1.0, "Width": 10.0, "Height": 10.0],
            "owner_name": "Blender",
            "window_name": "InjectedTargetWindow",
            "window_number": NSNumber(value: 424242),
            "layer": NSNumber(value: 0)
        ]
        return ([info], targetRowsFromWindowInfos([info], targetPIDs: [getpid()]), [], [getpid()])
    }
    guard let infos = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else {
        return ([], [], ["CGWindowListCopyWindowInfo returned nil"], [])
    }
    var failures: [String] = []
    let resolution = targetPIDsFromWindowInfos(infos, targets: targets)
    let pids = resolution.pids
    failures.append(contentsOf: resolution.failures)
    let rows = infos.enumerated().map { index, info -> [String: Any] in
        let windowNumber = info[kCGWindowNumber as String] as? NSNumber
        let pid = info[kCGWindowOwnerPID as String] as? NSNumber
        let layer = info[kCGWindowLayer as String] as? NSNumber
        let alpha = info[kCGWindowAlpha as String] as? NSNumber
        let bounds = canonicalBounds(info[kCGWindowBounds as String])
        if windowNumber == nil || pid == nil || layer == nil || alpha == nil || bounds == nil || !(alpha?.doubleValue.isFinite ?? false) {
            failures.append("malformed required CoreGraphics window fields at row \(index)")
        }
        return [
            "window_number": windowNumber?.intValue ?? -1,
            "pid": pid?.intValue ?? -1,
            "owner_name": info[kCGWindowOwnerName as String] as? String ?? "",
            "window_name": info[kCGWindowName as String] as? String ?? "",
            "layer": layer?.intValue ?? 0,
            "alpha": alpha?.doubleValue as Any? ?? NSNull(),
            "bounds": bounds ?? [:]
        ]
    }
    return (rows, targetRowsFromWindowInfos(infos, targetPIDs: pids), failures, pids)
}

func sample(targets: [Target], baseline: [String: Any]?, activationEvents: [[String: Any]], sessionEvents: [[String: Any]]) -> [String: Any] {
    let now = monotonicSeconds()
    let apiStart = monotonicSeconds()
    var violations: [String] = []
    let frontmost = frontmostIdentity()
    let frontmostDone = monotonicSeconds()
    violations.append(contentsOf: identityValidationFailures(baseline, label: "baseline"))
    violations.append(contentsOf: identityValidationFailures(frontmost, label: "frontmost"))
    let baselineIsTarget = identityIsTarget(baseline, targets: targets)
    let frontmostIsTarget = identityIsTarget(frontmost, targets: targets)
    let targetActivations = targetActivationEvents(activationEvents, targets: targets)
    if frontmost == nil {
        violations.append("NSWorkspace frontmostApplication returned nil")
    }
    if baselineIsTarget {
        violations.append("baseline frontmost application is target-owned")
    }
    if frontmostIsTarget {
        violations.append("target application became frontmost")
    }
    if !targetActivations.isEmpty {
        violations.append("target activation notification observed")
    }
    if !sessionEvents.isEmpty {
        violations.append("session resign/sleep notification observed")
    }
    let (windows, targetWindows, windowFailures, pids) = windowRows(targets: targets)
    let windowsDone = monotonicSeconds()
    violations.append(contentsOf: windowFailures)
    if !targetWindows.isEmpty {
        violations.append("target-owned onscreen alpha-positive finite-bounds window row observed")
    }
    return [
        "sampled_at": wallStamp(),
        "monotonic_seconds": now,
        "baseline_frontmost_identity": baseline as Any,
        "baseline_is_target": baselineIsTarget,
        "frontmost_identity": frontmost as Any,
        "frontmost_is_target": frontmostIsTarget,
        "frontmost_changed_from_baseline": baseline != nil && !sameIdentity(frontmost, baseline),
        "target_pids": pids.sorted().map(Int.init),
        "target_window_rows": targetWindows,
        "window_rows": windows,
        "window_count": windows.count,
        "activation_events": activationEvents,
        "activation_event_count": activationEvents.count,
        "target_activation_events": targetActivations,
        "target_activation_event_count": targetActivations.count,
        "session_events": sessionEvents,
        "session_event_count": sessionEvents.count,
        "api_latency_seconds": [
            "frontmost": frontmostDone - apiStart,
            "cgwindow": windowsDone - frontmostDone,
            "total": windowsDone - apiStart
        ],
        "violations": violations
    ]
}

func writeAll(fd: Int32, data: Data) throws {
    try data.withUnsafeBytes { rawBuffer in
        guard let base = rawBuffer.baseAddress else { return }
        var sent = 0
        while sent < data.count {
            let written = Darwin.write(fd, base.advanced(by: sent), data.count - sent)
            if written < 0 {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "write failed"])
            }
            if written == 0 {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(EPIPE), userInfo: [NSLocalizedDescriptionKey: "zero-byte pipe write"])
            }
            sent += written
        }
    }
}

func writeAtomicJSON(_ object: Any, to path: String) throws {
    if fixtureAllowed() && ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_FIXTURE_REPORT_WRITE_FAIL"] == "1" && path.hasSuffix("/report.json") {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(EIO), userInfo: [NSLocalizedDescriptionKey: "injected report-write failure"])
    }
    let url = URL(fileURLWithPath: path)
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let data = try JSONSerialization.data(withJSONObject: object, options: [.prettyPrinted, .sortedKeys])
    let tmp = url.deletingLastPathComponent().appendingPathComponent(".\(url.lastPathComponent).tmp-\(getpid())-\(Int(monotonicSeconds() * 1_000_000))")
    try data.write(to: tmp)
    if rename(tmp.path, url.path) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "atomic rename failed"])
    }
}

func appendJSONLine(_ object: Any, to path: String) throws {
    let url = URL(fileURLWithPath: path)
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let data = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    if !FileManager.default.fileExists(atPath: path) {
        FileManager.default.createFile(atPath: path, contents: nil)
    }
    let handle = try FileHandle(forWritingTo: url)
    try handle.seekToEnd()
    try handle.write(contentsOf: data)
    try handle.write(contentsOf: Data("\n".utf8))
    try handle.close()
}

func emitPipeMessage(_ object: [String: Any]) throws {
    let data = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]) + Data("\n".utf8)
    try writeAll(fd: STDOUT_FILENO, data: data)
}

func readAvailableLines(fd: Int32, buffer: inout Data) -> [[String: Any]] {
    var messages: [[String: Any]] = []
    var tmp = [UInt8](repeating: 0, count: 8192)
    while true {
        var available: Int32 = 0
        if ioctl(fd, darwinFIONREAD, &available) != 0 || available <= 0 {
            break
        }
        let n = Darwin.read(fd, &tmp, min(tmp.count, Int(available)))
        if n > 0 {
            buffer.append(tmp, count: n)
            while let newline = buffer.firstIndex(of: 10) {
                let line = buffer.subdata(in: buffer.startIndex..<newline)
                buffer.removeSubrange(buffer.startIndex...newline)
                if let object = try? JSONSerialization.jsonObject(with: line) as? [String: Any] {
                    messages.append(object)
                }
            }
            continue
        }
        if n == 0 || errno == EAGAIN || errno == EWOULDBLOCK {
            break
        }
        break
    }
    return messages
}

func emitProbeFailure(_ runDir: String, _ message: String, first: [String: Any]? = nil, second: [String: Any]? = nil) -> Int32 {
    let report: [String: Any] = [
        "kind": "FINAL",
        "schema_version": schemaVersion,
        "status": "failed",
        "failure": message,
        "first": first as Any,
        "second": second as Any,
        "finished_at": wallStamp()
    ]
    do {
        try writeAtomicJSON(report, to: "\(runDir)/probe-final.json")
        try emitPipeMessage(report)
    } catch {
        fputs("probe failure reporting failed: \(error)\n", stderr)
    }
    return 97
}

func validateProbeAuthorization(stdinBuffer: inout Data) -> String? {
    let deadline = monotonicSeconds() + initialHeartbeatLimitSeconds
    var payload: [String: Any]? = nil
    while monotonicSeconds() < deadline && payload == nil {
        for message in readAvailableLines(fd: STDIN_FILENO, buffer: &stdinBuffer) {
            if stringValue(message, "kind") == "PROBE_AUTH" {
                payload = message
                break
            }
        }
        if payload == nil {
            usleep(25_000)
        }
    }
    guard let payload else {
        return "probe mode requires inherited private stdin pipe capability"
    }
    if stringValue(payload, "probe_kind") != "internal-supervisor-probe" {
        return "probe authorization kind mismatch"
    }
    if intValue(payload, "supervisor_pid") != Int(getppid()) {
        return "probe authorization parent lineage mismatch"
    }
    if let expires = doubleValue(payload, "expires_at_epoch") {
        if Date().timeIntervalSince1970 > expires {
            return "probe authorization expired"
        }
    } else {
        return "probe authorization expiry missing"
    }
    if stringValue(payload, "supervisor_binary_sha256") != shasum(CommandLine.arguments[0]) {
        return "probe authorization binary hash mismatch"
    }
    return nil
}

func runProbe(args: [String]) -> Int32 {
    _ = fcntl(STDIN_FILENO, F_SETFL, fcntl(STDIN_FILENO, F_GETFL, 0) | O_NONBLOCK)
    var runDir: String?
    var targetValues: [String] = []
    var index = 0
    while index < args.count {
        switch args[index] {
        case "--run-dir":
            index += 1
            if index >= args.count { usage() }
            runDir = args[index]
        case "--target":
            index += 1
            if index >= args.count { usage() }
            targetValues.append(args[index])
        default:
            usage()
        }
        index += 1
    }
    guard let runDir else { usage() }
    var stdinBuffer = Data()
    if let failure = validateProbeAuthorization(stdinBuffer: &stdinBuffer) {
        fputs("\(failure)\n", stderr)
        return 98
    }
    let targets = parseTargets(targetValues)
    var activationEvents: [[String: Any]] = []
    var sessionEvents: [[String: Any]] = []
    var samples: [[String: Any]] = []
    let center = NSWorkspace.shared.notificationCenter
    let activationToken = center.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: nil) { note in
        let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication
        activationEvents.append([
            "observed_at": wallStamp(),
            "pid": Int(app?.processIdentifier ?? -1),
            "bundle_id": app?.bundleIdentifier ?? "",
            "localized_name": app?.localizedName ?? "",
            "path": app?.executableURL?.path ?? ""
        ])
    }
    let sessionNames: [NSNotification.Name] = [
        NSWorkspace.sessionDidResignActiveNotification,
        NSWorkspace.willSleepNotification,
        NSWorkspace.screensDidSleepNotification
    ]
    var sessionTokens: [NSObjectProtocol] = []
    for name in sessionNames {
        sessionTokens.append(center.addObserver(forName: name, object: nil, queue: nil) { note in
            sessionEvents.append(["observed_at": wallStamp(), "name": note.name.rawValue])
        })
    }
    let first = frontmostIdentity()
    usleep(stableReadUsec)
    let second = frontmostIdentity()
    guard first != nil, sameIdentity(first, second) else {
        return emitProbeFailure(runDir, "frontmost baseline was nil or unstable across two 100 ms reads", first: first, second: second)
    }
    let baseline = second!
    let cleanBaselineSample = sample(targets: targets, baseline: baseline, activationEvents: activationEvents, sessionEvents: sessionEvents)
    samples.append(cleanBaselineSample)
    if let violations = cleanBaselineSample["violations"] as? [String], !violations.isEmpty {
        return emitProbeFailure(runDir, "clean target-window sample before READY failed: \(violations)")
    }
    do {
        try writeAtomicJSON(["status": "READY", "baseline": baseline, "ready_at": wallStamp()], to: "\(runDir)/READY.json")
        try emitPipeMessage(["kind": "READY", "schema_version": schemaVersion, "baseline": baseline, "ready_at": wallStamp()])
    } catch {
        return emitProbeFailure(runDir, "READY reporting failed: \(error)")
    }
    var nextSampleDeadline = monotonicSeconds()
    var lastSampleMonotonic = cleanBaselineSample["monotonic_seconds"] as? Double
    var injectedActivation = false
    var injectedSession = false
    var injectedGap = false
    var childLive = false
    var childPID: Int? = nil
    var childPGID: Int? = nil
    var stopRequested = false
    while true {
        RunLoop.current.run(mode: .default, before: Date(timeIntervalSinceNow: 0.001))
        for message in readAvailableLines(fd: STDIN_FILENO, buffer: &stdinBuffer) {
            let kind = message["kind"] as? String ?? ""
            if kind == "STOP" {
                stopRequested = true
                break
            }
            if kind == "CHILD_LIVE" {
                childLive = true
                childPID = intValue(message, "pid")
                childPGID = intValue(message, "pgid")
                if childPID == nil || childPGID == nil {
                    sessionEvents.append(["observed_at": wallStamp(), "name": "MalformedChildLive"])
                }
                setenv("CAL02_SUPERVISOR_FIXTURE_CHILD_LIVE", "1", 1)
            }
        }
        if stopRequested {
            break
        }
        if fixtureAllowed() && ProcessInfo.processInfo.environment["CAL02_SUPERVISOR_SELFTEST_STALL_AFTER_READY"] == "1" && childLive {
            sleep(5)
            return 99
        }
        switch fixtureMode() {
        case "target_activation" where childLive && !injectedActivation:
            activationEvents.append([
                "observed_at": wallStamp(),
                "pid": Int(getpid()),
                "bundle_id": "org.blenderfoundation.blender",
                "localized_name": "Blender",
                "path": "/Applications/Blender.app/Contents/MacOS/Blender"
            ])
            injectedActivation = true
        case "session_resign" where childLive && !injectedSession:
            sessionEvents.append(["observed_at": wallStamp(), "name": "InjectedSessionResign"])
            injectedSession = true
        case "target_window_after_ready" where childLive:
            setenv("CAL02_SUPERVISOR_FIXTURE_WINDOW_READY", "1", 1)
        case "sample_gap" where childLive && !injectedGap && samples.count > 1:
            usleep(350_000)
            injectedGap = true
        case "non_target_switch_after_ready" where childLive:
            setenv("CAL02_SUPERVISOR_FIXTURE_SWITCHED", "1", 1)
        default:
            break
        }
        var item = sample(targets: targets, baseline: baseline, activationEvents: activationEvents, sessionEvents: sessionEvents)
        item["child_live"] = [
            "observed": childLive,
            "pid": childPID as Any? ?? NSNull(),
            "pgid": childPGID as Any? ?? NSNull()
        ]
        if let current = item["monotonic_seconds"] as? Double, let previous = lastSampleMonotonic, current - previous > maxSampleGapSeconds {
            var itemViolations = (item["violations"] as? [String]) ?? []
            itemViolations.append("max sample gap exceeded 250 ms")
            item["violations"] = itemViolations
        }
        lastSampleMonotonic = item["monotonic_seconds"] as? Double
        samples.append(item)
        var heartbeatSample = item
        heartbeatSample["window_rows"] = []
        heartbeatSample["window_rows_omitted_from_pipe"] = true
        let heartbeat: [String: Any] = [
            "kind": "HEARTBEAT",
            "schema_version": schemaVersion,
            "heartbeat_at": wallStamp(),
            "monotonic_seconds": item["monotonic_seconds"] ?? monotonicSeconds(),
            "sample": heartbeatSample
        ]
        do {
            try emitPipeMessage(heartbeat)
        } catch {
            return emitProbeFailure(runDir, "heartbeat/reporting failed: \(error)")
        }
        nextSampleDeadline += pollIntervalSeconds
        let remaining = nextSampleDeadline - monotonicSeconds()
        if remaining > 0 {
            usleep(useconds_t(min(remaining, pollIntervalSeconds) * 1_000_000.0))
        } else if abs(remaining) > maxSampleGapSeconds {
            nextSampleDeadline = monotonicSeconds()
        }
    }
    let violations = samples.flatMap { ($0["violations"] as? [String]) ?? [] }
    let finalFrontmost = (samples.last?["frontmost_identity"] as? [String: Any]) ?? [:]
    let activationTimeline = (samples.last?["activation_events"] as? [[String: Any]]) ?? []
    let targetActivationTimeline = targetActivationEvents(activationTimeline, targets: targets)
    let report: [String: Any] = [
        "kind": "FINAL",
        "schema_version": schemaVersion,
        "status": violations.isEmpty ? "passed" : "failed",
        "baseline": baseline,
        "baseline_is_target": identityIsTarget(baseline, targets: targets),
        "final_frontmost_identity": finalFrontmost,
        "final_is_target": identityIsTarget(finalFrontmost, targets: targets),
        "sample_count": samples.count,
        "focus_transition_timeline": focusTransitionTimeline(samples),
        "activation_events": activationTimeline,
        "target_activation_events": targetActivationTimeline,
        "target_frontmost_sample_count": samples.filter { ($0["frontmost_is_target"] as? Bool) == true }.count,
        "target_window_sample_count": samples.filter { !(($0["target_window_rows"] as? [[String: Any]]) ?? []).isEmpty }.count,
        "violations": Array(Set(violations)).sorted(),
        "finished_at": wallStamp()
    ]
    do {
        try writeAtomicJSON(["schema_version": schemaVersion, "samples": samples], to: "\(runDir)/probe-samples.json")
        try writeAtomicJSON(report, to: "\(runDir)/probe-final.json")
        try emitPipeMessage(report)
    } catch {
        fputs("probe FINAL reporting failed: \(error)\n", stderr)
        return 97
    }
    center.removeObserver(activationToken)
    for token in sessionTokens {
        center.removeObserver(token)
    }
    return violations.isEmpty ? 0 : 98
}

func makeCStringArray(_ values: [String]) -> ([UnsafeMutablePointer<CChar>?], [UnsafeMutablePointer<CChar>]) {
    let allocated = values.map { strdup($0)! }
    var array = allocated.map { Optional($0) }
    array.append(nil)
    return (array, allocated)
}

func scrubbedTargetEnvironment() -> [String] {
    let env = ProcessInfo.processInfo.environment
    let allowedKeys: Set<String> = [
        "HOME",
        "LANG",
        "LC_ALL",
        "LOGNAME",
        "PATH",
        "SHELL",
        "SSH_AUTH_SOCK",
        "TMPDIR",
        "USER",
        "__CF_USER_TEXT_ENCODING"
    ]
    var result: [String] = []
    for key in allowedKeys.sorted() {
        if let value = env[key], !key.hasPrefix("CAL02") {
            result.append("\(key)=\(value)")
        }
    }
    for (key, value) in env where key.hasPrefix("LC_") && !key.hasPrefix("CAL02") && key != "LC_ALL" {
        result.append("\(key)=\(value)")
    }
    if !result.contains(where: { $0.hasPrefix("PATH=") }) {
        result.append("PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin")
    }
    return Array(Set(result)).sorted()
}

func spawnTarget(_ command: [String]) throws -> SpawnedTarget {
    var stdoutPipe = [Int32](repeating: 0, count: 2)
    var stderrPipe = [Int32](repeating: 0, count: 2)
    if pipe(&stdoutPipe) != 0 || pipe(&stderrPipe) != 0 {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "pipe failed"])
    }
    _ = fcntl(stdoutPipe[0], F_SETFL, fcntl(stdoutPipe[0], F_GETFL, 0) | O_NONBLOCK)
    _ = fcntl(stderrPipe[0], F_SETFL, fcntl(stderrPipe[0], F_GETFL, 0) | O_NONBLOCK)
    var actions: posix_spawn_file_actions_t?
    var attr: posix_spawnattr_t?
    posix_spawn_file_actions_init(&actions)
    posix_spawnattr_init(&attr)
    posix_spawn_file_actions_adddup2(&actions, stdoutPipe[1], STDOUT_FILENO)
    posix_spawn_file_actions_adddup2(&actions, stderrPipe[1], STDERR_FILENO)
    posix_spawn_file_actions_addclose(&actions, stdoutPipe[0])
    posix_spawn_file_actions_addclose(&actions, stderrPipe[0])
    let flags = Int16(POSIX_SPAWN_SETPGROUP)
    posix_spawnattr_setflags(&attr, flags)
    posix_spawnattr_setpgroup(&attr, 0)
    var pid = pid_t()
    let (argv, allocated) = makeCStringArray(command)
    let (envp, envAllocated) = makeCStringArray(scrubbedTargetEnvironment())
    let status = argv.withUnsafeBufferPointer { pointer -> Int32 in
        envp.withUnsafeBufferPointer { envPointer -> Int32 in
            posix_spawnp(&pid, pointer[0], &actions, &attr, UnsafeMutablePointer(mutating: pointer.baseAddress!), UnsafeMutablePointer(mutating: envPointer.baseAddress!))
        }
    }
    for ptr in allocated {
        free(ptr)
    }
    for ptr in envAllocated {
        free(ptr)
    }
    posix_spawn_file_actions_destroy(&actions)
    posix_spawnattr_destroy(&attr)
    close(stdoutPipe[1])
    close(stderrPipe[1])
    if status != 0 {
        close(stdoutPipe[0])
        close(stderrPipe[0])
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(status), userInfo: [NSLocalizedDescriptionKey: "posix_spawnp failed"])
    }
    return SpawnedTarget(pid: pid, pgid: pid, stdoutFD: stdoutPipe[0], stderrFD: stderrPipe[0])
}

func drain(_ fd: Int32) -> String {
    var output = Data()
    var buffer = [UInt8](repeating: 0, count: 8192)
    while true {
        let n = read(fd, &buffer, buffer.count)
        if n > 0 {
            output.append(buffer, count: n)
            continue
        }
        if n == 0 || errno == EAGAIN || errno == EWOULDBLOCK {
            break
        }
        break
    }
    return String(data: output, encoding: .utf8) ?? ""
}

func waitForPID(_ pid: pid_t, noHang: Bool) -> (Bool, Int32) {
    var status: Int32 = 0
    let result = waitpid(pid, &status, noHang ? WNOHANG : 0)
    if result == pid {
        let waitStatus = status & 0x7f
        if waitStatus == 0 {
            return (true, Int32((status >> 8) & 0xff))
        }
        if waitStatus != 0x7f {
            return (true, -Int32(waitStatus))
        }
        return (true, status)
    }
    return (false, 0)
}

func writeStopPipe(_ pipe: Pipe?) {
    writeControlPipe(pipe, ["kind": "STOP"])
}

func writeControlPipe(_ pipe: Pipe?, _ object: [String: Any]) {
    guard let pipe else { return }
    let message = try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]) + Data("\n".utf8)
    if let message {
        try? pipe.fileHandleForWriting.write(contentsOf: message)
    }
}

func writeControlPipeThrowing(_ pipe: Pipe, _ object: [String: Any]) throws {
    let message = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]) + Data("\n".utf8)
    try writeAll(fd: pipe.fileHandleForWriting.fileDescriptor, data: message)
}

func terminateProbe(_ probe: Process, violations: inout [String]) {
    if !probe.isRunning {
        return
    }
    probe.terminate()
    let deadline = Date().addingTimeInterval(1.0)
    while probe.isRunning && Date() < deadline {
        usleep(50_000)
    }
    if probe.isRunning {
        kill(probe.processIdentifier, SIGKILL)
        let killDeadline = Date().addingTimeInterval(1.0)
        while probe.isRunning && Date() < killDeadline {
            usleep(50_000)
        }
    }
    if probe.isRunning {
        violations.append("failed to terminate/reap stalled probe")
    }
}

func processGroupHasMembers(_ pgid: pid_t) -> Bool {
    if pgid <= 0 { return false }
    if kill(-pgid, 0) == 0 {
        return true
    }
    if errno == ESRCH {
        return false
    }
    return true
}

func chronologyEvent(_ event: String, _ details: [String: Any] = [:]) -> [String: Any] {
    var row: [String: Any] = [
        "event": event,
        "observed_at": wallStamp(),
        "monotonic_seconds": monotonicSeconds()
    ]
    for (key, value) in details {
        row[key] = value
    }
    return row
}

func terminateProcessGroup(_ spawned: SpawnedTarget, reason: String, violations: inout [String]) -> TerminationResult {
    var chronology: [[String: Any]] = []
    var childExit: Int32? = nil
    var directChildReaped = false
    chronology.append(chronologyEvent("terminate_process_group_begin", ["reason": reason, "pid": Int(spawned.pid), "pgid": Int(spawned.pgid)]))
    if kill(-spawned.pgid, SIGTERM) != 0 {
        let message = "failed to terminate target process group with SIGTERM errno=\(errno)"
        violations.append(message)
        chronology.append(chronologyEvent("sigterm_failed", ["errno": Int(errno)]))
    } else {
        chronology.append(chronologyEvent("sigterm_sent", ["signal": SIGTERM]))
    }
    let deadline = monotonicSeconds() + 2.0
    while monotonicSeconds() < deadline {
        let waited = waitForPID(spawned.pid, noHang: true)
        if waited.0 && !directChildReaped {
            directChildReaped = true
            childExit = waited.1
            chronology.append(chronologyEvent("direct_child_reaped_after_term", ["exit_code": Int(waited.1)]))
        }
        if !processGroupHasMembers(spawned.pgid) {
            chronology.append(chronologyEvent("kill_negative_pgid_zero_after_term", ["group_has_members": false]))
            return TerminationResult(chronology: chronology, childExitCode: childExit, groupRemaining: false)
        }
        usleep(50_000)
    }
    chronology.append(chronologyEvent("kill_negative_pgid_zero_after_term", ["group_has_members": true]))
    if kill(-spawned.pgid, SIGKILL) != 0 {
        let message = "failed to terminate target process group with SIGKILL errno=\(errno)"
        violations.append(message)
        chronology.append(chronologyEvent("sigkill_failed", ["errno": Int(errno)]))
    } else {
        chronology.append(chronologyEvent("sigkill_sent", ["signal": SIGKILL]))
    }
    let killDeadline = monotonicSeconds() + 1.0
    while monotonicSeconds() < killDeadline {
        let waited = waitForPID(spawned.pid, noHang: true)
        if waited.0 && !directChildReaped {
            directChildReaped = true
            childExit = waited.1
            chronology.append(chronologyEvent("direct_child_reaped_after_kill", ["exit_code": Int(waited.1)]))
        }
        if !processGroupHasMembers(spawned.pgid) {
            chronology.append(chronologyEvent("kill_negative_pgid_zero_after_kill", ["group_has_members": false]))
            return TerminationResult(chronology: chronology, childExitCode: childExit, groupRemaining: false)
        }
        usleep(50_000)
    }
    let remaining = processGroupHasMembers(spawned.pgid)
    if remaining {
        violations.append("target process group still had members after SIGKILL")
    }
    chronology.append(chronologyEvent("terminate_process_group_end", ["group_has_members": remaining, "direct_child_reaped": directChildReaped]))
    return TerminationResult(chronology: chronology, childExitCode: childExit, groupRemaining: remaining)
}

func processInventory(rootPID: pid_t, pgid: pid_t) -> [String: Any] {
    let proc = Process()
    let out = Pipe()
    let err = Pipe()
    proc.executableURL = URL(fileURLWithPath: "/bin/ps")
    proc.arguments = ["-axo", "pid=,ppid=,pgid=,comm="]
    proc.standardOutput = out
    proc.standardError = err
    do {
        try proc.run()
    } catch {
        return [
            "status": "failed",
            "failures": ["process inventory ps launch failed: \(error)"],
            "root_pid": Int(rootPID),
            "pgid": Int(pgid),
            "descendant_pids": []
        ]
    }
    let stdoutData = out.fileHandleForReading.readDataToEndOfFile()
    let stderrData = err.fileHandleForReading.readDataToEndOfFile()
    proc.waitUntilExit()
    let stderrText = String(data: stderrData, encoding: .utf8) ?? ""
    guard proc.terminationStatus == 0 else {
        return [
            "status": "failed",
            "failures": ["process inventory ps failed: \(stderrText)"],
            "root_pid": Int(rootPID),
            "pgid": Int(pgid),
            "descendant_pids": []
        ]
    }
    let text = String(data: stdoutData, encoding: .utf8) ?? ""
    var rows: [[String: Any]] = []
    var childrenByParent: [Int: [Int]] = [:]
    var failures: [String] = []
    for line in text.split(separator: "\n") {
        let parts = line.split(separator: " ", maxSplits: 3, omittingEmptySubsequences: true)
        if parts.count < 4 { continue }
        guard let pid = Int(parts[0]), let ppid = Int(parts[1]), let rowPGID = Int(parts[2]) else {
            failures.append("process inventory malformed ps row: \(line)")
            continue
        }
        let command = String(parts[3])
        rows.append(["pid": pid, "ppid": ppid, "pgid": rowPGID, "command": command])
        childrenByParent[ppid, default: []].append(pid)
    }
    var descendants = Set<Int>()
    var queue = [Int(rootPID)]
    while let next = queue.popLast() {
        for child in childrenByParent[next] ?? [] where !descendants.contains(child) {
            descendants.insert(child)
            queue.append(child)
        }
    }
    let groupRows = rows.filter { ($0["pgid"] as? Int) == Int(pgid) }
    if rootPID > 0 && !rows.contains(where: { ($0["pid"] as? Int) == Int(rootPID) }) {
        failures.append("child PID missing from process inventory")
    }
    let status = failures.isEmpty ? "passed" : "failed"
    return [
        "status": status,
        "failures": failures,
        "root_pid": Int(rootPID),
        "pgid": Int(pgid),
        "descendant_pids": descendants.sorted(),
        "group_pids": groupRows.compactMap { $0["pid"] as? Int }.sorted(),
        "group_rows": groupRows
    ]
}

func startProbe(runDir: String, targets: [Target], environment: [String: String]) throws -> (Process, Pipe, Pipe, Pipe, Int32) {
    let stdoutPipe = Pipe()
    let stderrPipe = Pipe()
    let stdinPipe = Pipe()
    let probePayload: [String: Any] = [
        "schema_version": schemaVersion,
        "kind": "PROBE_AUTH",
        "probe_kind": "internal-supervisor-probe",
        "supervisor_pid": Int(getpid()),
        "supervisor_binary_sha256": shasum(CommandLine.arguments[0]),
        "expires_at_epoch": Date().timeIntervalSince1970 + 30.0
    ]
    let probe = Process()
    probe.executableURL = URL(fileURLWithPath: CommandLine.arguments[0])
    probe.arguments = ["--probe", "--run-dir", runDir] + targets.flatMap { ["--target", "\($0.name):\($0.bundleID):\($0.processNames.joined(separator: ","))"] }
    var env = ProcessInfo.processInfo.environment
    for (key, value) in environment {
        env[key] = value
    }
    probe.environment = env
    probe.standardOutput = stdoutPipe
    probe.standardError = stderrPipe
    probe.standardInput = stdinPipe
    do {
        try probe.run()
    } catch {
        throw error
    }
    try writeControlPipeThrowing(stdinPipe, probePayload)
    let fd = stdoutPipe.fileHandleForReading.fileDescriptor
    _ = fcntl(fd, F_SETFL, fcntl(fd, F_GETFL, 0) | O_NONBLOCK)
    return (probe, stdinPipe, stdoutPipe, stderrPipe, fd)
}

func collectProbeMessages(fd: Int32, buffer: inout Data, samples: inout [[String: Any]], violations: inout [String], lastHeartbeat: inout Double?, ready: inout [String: Any]?, probeFinal: inout [String: Any]?) {
    for message in readAvailableLines(fd: fd, buffer: &buffer) {
        let kind = message["kind"] as? String ?? ""
        if kind == "READY" {
            ready = message
        } else if kind == "HEARTBEAT" {
            lastHeartbeat = monotonicSeconds()
            if let sample = message["sample"] as? [String: Any] {
                samples.append(sample)
                violations.append(contentsOf: (sample["violations"] as? [String]) ?? [])
            }
        } else if kind == "FINAL" {
            probeFinal = message
            violations.append(contentsOf: (message["violations"] as? [String]) ?? [])
        }
    }
}

func pythonJSONEscapedString(_ value: String) -> String {
    var out = "\""
    for scalar in value.unicodeScalars {
        switch scalar.value {
        case 0x22:
            out += "\\\""
        case 0x5c:
            out += "\\\\"
        case 0x08:
            out += "\\b"
        case 0x0c:
            out += "\\f"
        case 0x0a:
            out += "\\n"
        case 0x0d:
            out += "\\r"
        case 0x09:
            out += "\\t"
        case 0x00...0x1f:
            out += String(format: "\\u%04x", scalar.value)
        default:
            out.unicodeScalars.append(scalar)
        }
    }
    out += "\""
    return out
}

func pythonJSONArray(_ values: [String]) -> String {
    "[" + values.map(pythonJSONEscapedString).joined(separator: ",") + "]"
}

func sha256String(_ value: String) -> String {
    let proc = Process()
    let input = Pipe()
    let output = Pipe()
    proc.executableURL = URL(fileURLWithPath: "/usr/bin/shasum")
    proc.arguments = ["-a", "256"]
    proc.standardInput = input
    proc.standardOutput = output
    do {
        try proc.run()
        try input.fileHandleForWriting.write(contentsOf: Data(value.utf8))
        try input.fileHandleForWriting.close()
        proc.waitUntilExit()
    } catch {
        return ""
    }
    let data = output.fileHandleForReading.readDataToEndOfFile()
    let text = String(data: data, encoding: .utf8) ?? ""
    return text.split(separator: " ").first.map(String.init) ?? ""
}

func firstLine(_ path: String) -> String {
    guard let text = try? String(contentsOfFile: path, encoding: .utf8) else { return "" }
    return text.split(whereSeparator: { $0 == " " || $0 == "\n" || $0 == "\t" }).first.map(String.init) ?? ""
}

func readAllFromFD(_ fd: Int32) -> Data? {
    var output = Data()
    var buffer = [UInt8](repeating: 0, count: 8192)
    while true {
        let n = Darwin.read(fd, &buffer, buffer.count)
        if n > 0 {
            output.append(buffer, count: n)
            continue
        }
        if n == 0 {
            break
        }
        if errno == EINTR {
            continue
        }
        return nil
    }
    return output
}

func readJSONObjectFromFD(_ fd: Int32) -> [String: Any]? {
    guard let data = readAllFromFD(fd), !data.isEmpty else {
        return nil
    }
    return (try? JSONSerialization.jsonObject(with: data)) as? [String: Any]
}

func processStartIdentity(_ pid: Int32) -> String {
    let proc = Process()
    let stdoutPipe = Pipe()
    let stderrPipe = Pipe()
    proc.executableURL = URL(fileURLWithPath: "/bin/ps")
    proc.arguments = ["-o", "pid=,ppid=,lstart=,command=", "-p", "\(pid)"]
    proc.standardOutput = stdoutPipe
    proc.standardError = stderrPipe
    do {
        try proc.run()
        proc.waitUntilExit()
    } catch {
        return ""
    }
    _ = stderrPipe.fileHandleForReading.readDataToEndOfFile()
    guard proc.terminationStatus == 0 else { return "" }
    let text = String(data: stdoutPipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    return text.split(whereSeparator: { $0 == "\n" || $0 == "\t" || $0 == " " }).joined(separator: " ")
}

func gitHead() -> String {
    let proc = Process()
    let pipe = Pipe()
    proc.executableURL = URL(fileURLWithPath: "/usr/bin/git")
    proc.arguments = ["-C", repoRoot, "rev-parse", "HEAD"]
    proc.standardOutput = pipe
    do {
        try proc.run()
        proc.waitUntilExit()
    } catch {
        return ""
    }
    let text = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    return text.trimmingCharacters(in: .whitespacesAndNewlines)
}

func jsonSHA256(_ value: Any) -> String {
    guard JSONSerialization.isValidJSONObject(value),
          let data = try? JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]),
          let text = String(data: data, encoding: .utf8) else {
        return ""
    }
    return sha256String(text)
}

func stringValue(_ dict: [String: Any], _ key: String) -> String {
    return dict[key] as? String ?? ""
}

func intValue(_ dict: [String: Any], _ key: String) -> Int? {
    if let int = dict[key] as? Int { return int }
    if let number = dict[key] as? NSNumber { return number.intValue }
    return nil
}

func doubleValue(_ dict: [String: Any], _ key: String) -> Double? {
    if let value = dict[key] as? Double { return value }
    if let number = dict[key] as? NSNumber { return number.doubleValue }
    return nil
}

func validateProductionAuthorization(targets: [Target], command: [String], logPath: String, authFD: Int32?) -> (ProductionAuthorization?, [String]) {
    var failures: [String] = []
    let env = ProcessInfo.processInfo.environment
    let fixtureKeys = env.keys.filter {
        $0.hasPrefix("CAL02_SUPERVISOR_FIXTURE") ||
        $0.hasPrefix("CAL02_SUPERVISOR_SELFTEST") ||
        $0.hasPrefix("CAL02_STAGE0_AUTH") ||
        $0.hasPrefix("CAL02_STAGE0_COMMAND") ||
        $0.hasPrefix("CAL02_STAGE0_SUPERVISED") ||
        $0.hasPrefix("CAL02_STAGE0_WRAPPER") ||
        $0.hasPrefix(internalSelfTestActive) ||
        $0.hasPrefix(internalSelfTestToken)
    }.sorted()
    if !fixtureKeys.isEmpty {
        failures.append("production supervise rejects fixture variables: \(fixtureKeys.joined(separator: ","))")
    }
    guard targets.count == 1 else {
        failures.append("compiled supervisor authorization requires exactly one target context")
        return (nil, failures)
    }
    guard let authFD else {
        failures.append("missing inherited Stage 0 authorization FD")
        return (nil, failures)
    }
    guard let payload = readJSONObjectFromFD(authFD) else {
        failures.append("inherited Stage 0 authorization FD did not contain one JSON object")
        return (nil, failures)
    }
    if intValue(payload, "schema_version") != 3 {
        failures.append("Stage 0 inherited authorization schema mismatch")
    }
    if stringValue(payload, "authorization_kind") != "cp02-stage0-inherited-fd-command" {
        failures.append("Stage 0 inherited authorization kind mismatch")
    }
    if let expires = doubleValue(payload, "expires_at_epoch"), Date().timeIntervalSince1970 > expires {
        failures.append("Stage 0 inherited authorization expired")
    } else if doubleValue(payload, "expires_at_epoch") == nil {
        failures.append("Stage 0 inherited authorization missing expiry")
    }
    let commandPayload = payload["command"] as? [String: Any] ?? [:]
    let target = targets[0]
    if stringValue(commandPayload, "target") != target.name {
        failures.append("Stage 0 inherited authorization target mismatch")
    }
    if stringValue(payload, "sentinel_log") != logPath {
        failures.append("Stage 0 inherited authorization log path mismatch")
    }
    let attemptDir = stringValue(payload, "attempt_dir")
    if attemptDir.isEmpty || !logPath.hasPrefix(attemptDir + "/") {
        failures.append("Stage 0 inherited authorization log path is outside attempt directory")
    }
    let expectedSupervisedHash = stringValue(commandPayload, "supervised_argv_sha256")
    let actualSupervisedHash = sha256String(pythonJSONArray(command))
    if actualSupervisedHash.isEmpty || expectedSupervisedHash != actualSupervisedHash {
        failures.append("compiled supervisor supervised argv hash mismatch")
    }
    let supervisedArgv = commandPayload["supervised_argv"] as? [String] ?? []
    if supervisedArgv != command {
        failures.append("compiled supervisor supervised argv payload mismatch")
    }
    let dag = payload["command_dag"] as? [[String: Any]] ?? []
    if dag.isEmpty {
        failures.append("Stage 0 inherited authorization missing command DAG")
    } else if jsonSHA256(dag) != stringValue(payload, "command_dag_sha256") {
        failures.append("Stage 0 inherited authorization DAG hash mismatch")
    }
    let currentPayloadHash = jsonSHA256(payload.filter { $0.key != "payload_sha256" })
    if currentPayloadHash != stringValue(payload, "payload_sha256") {
        failures.append("Stage 0 inherited authorization payload hash mismatch")
    }
    if stringValue(payload, "git_head") != gitHead() {
        failures.append("Stage 0 inherited authorization git head mismatch")
    }
    if stringValue(payload, "stage0_driver_path") != "\(repoRoot)/Resources/AppIconConcepts/Calibration/02/scripts/verify_cp02_stage0.py" {
        failures.append("Stage 0 inherited authorization driver path mismatch")
    }
    if stringValue(payload, "stage0_driver_sha256") != shasum(stringValue(payload, "stage0_driver_path")) {
        failures.append("Stage 0 inherited authorization driver hash mismatch")
    }
    let driverPID = intValue(payload, "stage0_driver_pid") ?? -1
    if driverPID != Int(getppid()) {
        failures.append("compiled supervisor parent PID is not the authorized live Stage 0 driver")
    }
    let driverIdentity = processStartIdentity(Int32(driverPID))
    if driverIdentity.isEmpty || driverIdentity != stringValue(payload, "stage0_driver_start_identity") {
        failures.append("Stage 0 inherited authorization driver start identity mismatch")
    }
    if stringValue(payload, "static_audit_path") != staticAuditPath {
        failures.append("Stage 0 inherited authorization static audit path mismatch")
    } else if stringValue(payload, "static_audit_sha256") != shasum(staticAuditPath) {
        failures.append("Stage 0 inherited authorization static audit hash mismatch")
    }
    if stringValue(payload, "supervisor_source_path") != supervisorSourcePath {
        failures.append("compiled supervisor source path mismatch")
    } else if stringValue(payload, "supervisor_source_sha256") != shasum(supervisorSourcePath) {
        failures.append("compiled supervisor source hash mismatch")
    }
    let reviewedBinaryHash = firstLine(supervisorReviewHashPath)
    let currentBinaryHash = shasum(CommandLine.arguments[0])
    if reviewedBinaryHash.isEmpty {
        failures.append("compiled supervisor reviewed binary hash file missing or empty")
    } else if currentBinaryHash != reviewedBinaryHash || currentBinaryHash != stringValue(payload, "supervisor_binary_sha256") {
        failures.append("compiled supervisor binary hash does not match reviewed static artifact")
    }
    let minProof = payload["minimum_per_command_proof"] as? [String: Any] ?? [:]
    if stringValue(minProof, "command_id") != stringValue(commandPayload, "id") ||
        intValue(minProof, "command_index") != intValue(commandPayload, "index") ||
        stringValue(minProof, "target") != target.name ||
        stringValue(minProof, "supervised_argv_sha256") != expectedSupervisedHash {
        failures.append("Stage 0 inherited authorization minimum per-command proof mismatch")
    }
    if failures.isEmpty {
        return (ProductionAuthorization(payload: payload, command: commandPayload, payloadSHA256: stringValue(payload, "payload_sha256")), [])
    }
    return (nil, failures)
}

func supervise(logPath: String, targets: [Target], command: [String], timeout: Double, reportDir: String?, probeEnvironment: [String: String] = [:], requiresAuthorization: Bool = true, authFD: Int32? = nil) -> [String: Any] {
    let runID = "\(Int(Date().timeIntervalSince1970 * 1000))-\(getpid())"
    var productionAuthorization: ProductionAuthorization? = nil
    if requiresAuthorization {
        let authResult = validateProductionAuthorization(targets: targets, command: command, logPath: logPath, authFD: authFD)
        productionAuthorization = authResult.0
        let authFailures = authResult.1
        if !authFailures.isEmpty {
            return [
                "schema_version": schemaVersion,
                "supervisor": supervisorName,
                "run_id": runID,
                "violations": ["compiled supervisor authorization failed"] + authFailures,
                "exit_code": 98,
                "target_invocations_started": false
            ]
        }
    }
    let baseDir = reportDir ?? "\(URL(fileURLWithPath: logPath).deletingLastPathComponent().path)/focus-supervisor-runs"
    let runDir = "\(baseDir)/\(runID)"
    let reportPath = "\(runDir)/report.json"
    do {
        try FileManager.default.createDirectory(atPath: runDir, withIntermediateDirectories: true)
    } catch {
        return ["schema_version": schemaVersion, "supervisor": supervisorName, "exit_code": 98, "violations": ["could not create supervisor run directory: \(error)"]]
    }

    var violations: [String] = []
    var probeBuffer = Data()
    var samples: [[String: Any]] = []
    var ready: [String: Any]? = nil
    var probeFinal: [String: Any]? = nil
    var lastHeartbeat: Double? = nil
    let probeTuple: (Process, Pipe, Pipe, Pipe, Int32)
    do {
        probeTuple = try startProbe(runDir: runDir, targets: targets, environment: probeEnvironment)
    } catch {
        violations.append("failed to start native probe process: \(error)")
        let report: [String: Any] = ["schema_version": schemaVersion, "supervisor": supervisorName, "run_id": runID, "violations": violations, "exit_code": 98]
        return report
    }
    let probe = probeTuple.0
    let probeStdin = probeTuple.1
    let probeStdoutFD = probeTuple.4
    let readyDeadline = monotonicSeconds() + 5.0
    var readyObservedAt: Double? = nil
    while monotonicSeconds() < readyDeadline {
        collectProbeMessages(fd: probeStdoutFD, buffer: &probeBuffer, samples: &samples, violations: &violations, lastHeartbeat: &lastHeartbeat, ready: &ready, probeFinal: &probeFinal)
        if ready != nil && readyObservedAt == nil {
            readyObservedAt = monotonicSeconds()
        }
        if ready != nil {
            break
        }
        _ = readyObservedAt
        if !probe.isRunning && ready == nil {
            violations.append("probe exited before READY")
            break
        }
        usleep(25_000)
    }
    if ready == nil {
        violations.append("probe READY timeout")
    }

    var capturedStdout = ""
    var capturedStderr = ""
    var targetPID: pid_t = -1
    var targetPGID: pid_t = -1
    var commandExit: Int32? = nil
    var timeoutTriggered = false
    var terminationChronology: [[String: Any]] = []
    var targetProcessGroupRemaining: Bool? = nil
    var childLiveEvidence: [String: Any] = [:]
    var childProcessInventory: [String: Any] = [:]
    var finalGroupAbsence: [String: Any] = [:]
    var firstViolationMonotonic: Double? = nil
    var violationToGroupAbsenceSeconds: Double? = nil
    var childLiveMonotonic: Double? = nil
    var measuredGrace = 0.0
    let targetStartedAt = wallStamp()
    if violations.isEmpty {
        do {
            let spawned = try spawnTarget(command)
            targetPID = spawned.pid
            targetPGID = spawned.pgid
            childProcessInventory = processInventory(rootPID: spawned.pid, pgid: spawned.pgid)
            if childProcessInventory["status"] as? String != "passed" {
                violations.append(contentsOf: (childProcessInventory["failures"] as? [String]) ?? ["child process inventory failed"])
            }
            childLiveEvidence = [
                "kind": "CHILD_LIVE",
                "pid": Int(spawned.pid),
                "pgid": Int(spawned.pgid),
                "descendant_pids": childProcessInventory["descendant_pids"] ?? [],
                "process_inventory_status": childProcessInventory["status"] ?? "failed",
                "observed_at": wallStamp()
            ]
            writeControlPipe(probeStdin, childLiveEvidence)
            childLiveMonotonic = monotonicSeconds()
            let deadline = monotonicSeconds() + timeout
            while true {
                collectProbeMessages(fd: probeStdoutFD, buffer: &probeBuffer, samples: &samples, violations: &violations, lastHeartbeat: &lastHeartbeat, ready: &ready, probeFinal: &probeFinal)
                capturedStdout += drain(spawned.stdoutFD)
                capturedStderr += drain(spawned.stderrFD)
                if !violations.isEmpty {
                    firstViolationMonotonic = firstViolationMonotonic ?? monotonicSeconds()
                    violations.append("fail-fast supervisor violation during target lifetime")
                    let termination = terminateProcessGroup(spawned, reason: "sampled supervisor violation", violations: &violations)
                    terminationChronology.append(contentsOf: termination.chronology)
                    targetProcessGroupRemaining = termination.groupRemaining
                    if let firstViolationMonotonic,
                       let groupEmpty = termination.chronology.first(where: { ($0["group_has_members"] as? Bool) == false })?["monotonic_seconds"] as? Double {
                        violationToGroupAbsenceSeconds = groupEmpty - firstViolationMonotonic
                        if violationToGroupAbsenceSeconds! > 3.0 {
                            violations.append("violation-to-full-group-absence exceeded 3 seconds")
                        }
                    }
                    if commandExit == nil {
                        commandExit = termination.childExitCode
                    }
                    break
                }
                if lastHeartbeat == nil, let childLiveMonotonic, monotonicSeconds() - childLiveMonotonic > initialHeartbeatLimitSeconds {
                    firstViolationMonotonic = firstViolationMonotonic ?? monotonicSeconds()
                    violations.append("missing initial heartbeat")
                    terminateProbe(probe, violations: &violations)
                    let termination = terminateProcessGroup(spawned, reason: "missing initial heartbeat", violations: &violations)
                    terminationChronology.append(contentsOf: termination.chronology)
                    targetProcessGroupRemaining = termination.groupRemaining
                    if let firstViolationMonotonic,
                       let groupEmpty = termination.chronology.first(where: { ($0["group_has_members"] as? Bool) == false })?["monotonic_seconds"] as? Double {
                        violationToGroupAbsenceSeconds = groupEmpty - firstViolationMonotonic
                    }
                    commandExit = termination.childExitCode
                    break
                }
                let waited = waitForPID(spawned.pid, noHang: true)
                if waited.0 {
                    commandExit = waited.1
                    break
                }
                if monotonicSeconds() > deadline {
                    timeoutTriggered = true
                    firstViolationMonotonic = firstViolationMonotonic ?? monotonicSeconds()
                    violations.append("target command timeout")
                    let termination = terminateProcessGroup(spawned, reason: "target command timeout", violations: &violations)
                    terminationChronology.append(contentsOf: termination.chronology)
                    targetProcessGroupRemaining = termination.groupRemaining
                    if let firstViolationMonotonic,
                       let groupEmpty = termination.chronology.first(where: { ($0["group_has_members"] as? Bool) == false })?["monotonic_seconds"] as? Double {
                        violationToGroupAbsenceSeconds = groupEmpty - firstViolationMonotonic
                    }
                    commandExit = termination.childExitCode
                    break
                }
                if let heartbeat = lastHeartbeat, monotonicSeconds() - heartbeat > heartbeatLimitSeconds {
                    firstViolationMonotonic = firstViolationMonotonic ?? monotonicSeconds()
                    violations.append("probe heartbeat stall exceeded 500 ms")
                    terminateProbe(probe, violations: &violations)
                    let termination = terminateProcessGroup(spawned, reason: "probe heartbeat stall", violations: &violations)
                    terminationChronology.append(contentsOf: termination.chronology)
                    targetProcessGroupRemaining = termination.groupRemaining
                    if let firstViolationMonotonic,
                       let groupEmpty = termination.chronology.first(where: { ($0["group_has_members"] as? Bool) == false })?["monotonic_seconds"] as? Double {
                        violationToGroupAbsenceSeconds = groupEmpty - firstViolationMonotonic
                        if violationToGroupAbsenceSeconds! > 3.0 {
                            violations.append("violation-to-full-group-absence exceeded 3 seconds")
                        }
                    }
                    commandExit = termination.childExitCode
                    break
                }
                usleep(50_000)
            }
            let graceStart = monotonicSeconds()
            let graceEnd = monotonicSeconds() + Double(graceUsec) / 1_000_000.0
            while monotonicSeconds() < graceEnd {
                collectProbeMessages(fd: probeStdoutFD, buffer: &probeBuffer, samples: &samples, violations: &violations, lastHeartbeat: &lastHeartbeat, ready: &ready, probeFinal: &probeFinal)
                capturedStdout += drain(spawned.stdoutFD)
                capturedStderr += drain(spawned.stderrFD)
                if let heartbeat = lastHeartbeat, monotonicSeconds() - heartbeat > heartbeatLimitSeconds {
                    violations.append("probe heartbeat stall exceeded 500 ms during one-second grace")
                    break
                }
                usleep(50_000)
            }
            measuredGrace = monotonicSeconds() - graceStart
            capturedStdout += drain(spawned.stdoutFD)
            capturedStderr += drain(spawned.stderrFD)
            close(spawned.stdoutFD)
            close(spawned.stderrFD)
            finalGroupAbsence = [
                "pgid": Int(spawned.pgid),
                "group_has_members": processGroupHasMembers(spawned.pgid),
                "observed_at": wallStamp()
            ]
            if commandExit != 0 {
                violations.append("command exited \(commandExit ?? -9999)")
            }
        } catch {
            violations.append("target spawn failed: \(error)")
        }
    }
    writeStopPipe(probeStdin)
    let probeStopDeadline = Date().addingTimeInterval(2.0)
    while probe.isRunning && Date() < probeStopDeadline {
        collectProbeMessages(fd: probeStdoutFD, buffer: &probeBuffer, samples: &samples, violations: &violations, lastHeartbeat: &lastHeartbeat, ready: &ready, probeFinal: &probeFinal)
        usleep(50_000)
    }
    if probe.isRunning {
        terminateProbe(probe, violations: &violations)
    }
    let finalDrainDeadline = Date().addingTimeInterval(0.5)
    while Date() < finalDrainDeadline {
        collectProbeMessages(fd: probeStdoutFD, buffer: &probeBuffer, samples: &samples, violations: &violations, lastHeartbeat: &lastHeartbeat, ready: &ready, probeFinal: &probeFinal)
        if probeFinal != nil {
            break
        }
        usleep(25_000)
    }
    if probeFinal == nil {
        violations.append("probe FINAL message missing after drain")
    }
    var maxGap = 0.0
    var previous: Double?
    for item in samples {
        if let value = item["monotonic_seconds"] as? Double {
            if let previous {
                maxGap = max(maxGap, value - previous)
            }
            previous = value
        }
    }
    if maxGap > maxSampleGapSeconds {
        violations.append("max sample gap exceeded 250 ms")
    }
    let uniqueViolations = Array(Set(violations)).sorted()
    let finalFrontmost = (samples.last?["frontmost_identity"] as? [String: Any]) ?? [:]
    let baseline = ready?["baseline"] as? [String: Any]
    let activationTimeline = (samples.last?["activation_events"] as? [[String: Any]]) ?? []
    let targetActivationTimeline = targetActivationEvents(activationTimeline, targets: targets)
    let authorizedCommand = productionAuthorization?.command ?? [:]
    let authorizedPayload = productionAuthorization?.payload ?? [:]
    let supervisorSourcePath = stringValue(authorizedPayload, "supervisor_source_path")
    let supervisorBinaryPath = CommandLine.arguments[0]
    let stage0AttemptID = stringValue(authorizedPayload, "attempt_id")
    let stage0CommandID = stringValue(authorizedCommand, "id")
    let stage0CommandIndexValue: Any = intValue(authorizedCommand, "index").map { $0 as Any } ?? NSNull()
    let targetProcessGroupRemainingValue: Any = targetProcessGroupRemaining.map { $0 as Any } ?? NSNull()
    let outcome = uniqueViolations.isEmpty ? "passed" : "failed"
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "supervisor": supervisorName,
        "run_id": runID,
        "stage0_attempt_id": stage0AttemptID,
        "stage0_command_id": stage0CommandID,
        "stage0_command_index": stage0CommandIndexValue,
        "started_at": targetStartedAt,
        "finished_at": wallStamp(),
        "command": command,
        "targets": targets.map(dictTarget),
        "target_pid": Int(targetPID),
        "target_pgid": Int(targetPGID),
        "child_live": childLiveEvidence,
        "child_process_inventory": childProcessInventory,
        "supervisor_source_path": supervisorSourcePath,
        "supervisor_source_sha256": supervisorSourcePath.isEmpty ? "" : shasum(supervisorSourcePath),
        "supervisor_binary_path": supervisorBinaryPath,
        "supervisor_binary_sha256": shasum(supervisorBinaryPath),
        "authorization": [
            "authority_channel": productionAuthorization == nil ? "self-test-no-production-authority" : "inherited-fd-json-pipe",
            "mutable_file_is_authority": false,
            "secret_material_recorded": false,
            "capability_payload_sha256": productionAuthorization?.payloadSHA256 ?? "",
            "static_audit_sha256": stringValue(authorizedPayload, "static_audit_sha256"),
            "command_dag_sha256": stringValue(authorizedPayload, "command_dag_sha256"),
            "stage0_command_argv_sha256": stringValue(authorizedCommand, "argv_sha256"),
            "stage0_supervised_argv_sha256": stringValue(authorizedCommand, "supervised_argv_sha256"),
            "wrapper_path": NSNull(),
            "wrapper_sha256": NSNull()
        ],
        "target_environment_policy": [
            "mode": "scrubbed_allowlist",
            "allowed_keys": scrubbedTargetEnvironment().map { String($0.split(separator: "=", maxSplits: 1).first ?? "") },
            "excluded_prefixes": ["CAL02", "CAL02_SUPERVISOR"]
        ],
        "outcome": outcome,
        "baseline_frontmost_identity": baseline as Any? ?? NSNull(),
        "baseline_is_target": identityIsTarget(baseline, targets: targets),
        "final_frontmost_identity": finalFrontmost,
        "final_is_target": identityIsTarget(finalFrontmost, targets: targets),
        "samples": samples,
        "during_sample_count": samples.count,
        "focus_transition_timeline": focusTransitionTimeline(samples),
        "activation_events": activationTimeline,
        "target_activation_events": targetActivationTimeline,
        "target_frontmost_sample_count": samples.filter { ($0["frontmost_is_target"] as? Bool) == true }.count,
        "target_window_sample_count": samples.filter { !(($0["target_window_rows"] as? [[String: Any]]) ?? []).isEmpty }.count,
        "max_sample_gap_seconds": maxGap,
        "grace_seconds": Double(graceUsec) / 1_000_000.0,
        "post_exit_grace_seconds_measured": measuredGrace,
        "sample_timing_coverage": [
            "sample_count": samples.count,
            "max_sample_gap_seconds": maxGap,
            "max_allowed_sample_gap_seconds": maxSampleGapSeconds,
            "heartbeat_limit_seconds": heartbeatLimitSeconds,
            "post_exit_grace_seconds_measured": measuredGrace
        ],
        "termination_chronology": terminationChronology,
        "target_process_group_remaining": targetProcessGroupRemainingValue,
        "final_group_absence": finalGroupAbsence,
        "first_violation_monotonic_seconds": firstViolationMonotonic == nil ? NSNull() : firstViolationMonotonic!,
        "violation_to_full_group_absence_seconds": violationToGroupAbsenceSeconds == nil ? NSNull() : violationToGroupAbsenceSeconds!,
        "max_violation_to_full_group_absence_seconds": 3.0,
        "timeout_triggered": timeoutTriggered,
        "command_exit_code": commandExit == nil ? NSNull() : Int(commandExit!),
        "probe_final_received": probeFinal != nil,
        "probe_termination_status": probe.isRunning ? NSNull() : Int(probe.terminationStatus),
        "stdout": capturedStdout,
        "stderr": capturedStderr,
        "probe_final": probeFinal ?? [:],
        "report_path": reportPath,
        "violations": uniqueViolations,
        "exit_code": uniqueViolations.isEmpty ? 0 : 98
    ]
    do {
        try writeAtomicJSON(report, to: reportPath)
        try appendJSONLine(report, to: logPath)
    } catch {
        var failedReport = report
        failedReport["violations"] = uniqueViolations + ["report/log write failed: \(error)"]
        failedReport["exit_code"] = 98
        return failedReport
    }
    return report
}

func shasum(_ path: String) -> String {
    let proc = Process()
    let pipe = Pipe()
    proc.executableURL = URL(fileURLWithPath: "/usr/bin/shasum")
    proc.arguments = ["-a", "256", path]
    proc.standardOutput = pipe
    do {
        try proc.run()
        proc.waitUntilExit()
    } catch {
        return ""
    }
    let data = pipe.fileHandleForReading.readDataToEndOfFile()
    let text = String(data: data, encoding: .utf8) ?? ""
    return text.split(separator: " ").first.map(String.init) ?? ""
}

func selfTest(output: String) -> Int32 {
    let base = "\(URL(fileURLWithPath: output).deletingLastPathComponent().path)/focus-supervisor-selftest-\(getpid())"
    let log = "\(base)/selftest.jsonl"
    let selfTestToken = UUID().uuidString
    setenv(internalSelfTestActive, "1", 1)
    setenv(internalSelfTestToken, selfTestToken, 1)
    defer {
        unsetenv(internalSelfTestActive)
        unsetenv(internalSelfTestToken)
    }
    func fixtureEnv(_ mode: String, _ extra: [String: String] = [:]) -> [String: String] {
        var env = [
            internalSelfTestActive: "1",
            internalSelfTestToken: selfTestToken,
            "CAL02_SUPERVISOR_FIXTURE": mode
        ]
        for (key, value) in extra {
            env[key] = value
        }
        return env
    }
    func selfSupervise(logPath: String, targets: [Target], command: [String], timeout: Double, reportDir: String?, probeEnvironment: [String: String] = [:]) -> [String: Any] {
        supervise(logPath: logPath, targets: targets, command: command, timeout: timeout, reportDir: reportDir, probeEnvironment: probeEnvironment, requiresAuthorization: false)
    }
    let emptyTargets = [Target(name: "SelfTestNoTarget", bundleID: "invalid.selftest.no-target", processNames: ["no-such-process-\(getpid())"])]
    let trueReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/usr/bin/true"], timeout: 5.0, reportDir: "\(base)/reports")
    let sleepReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sleep", "14.0"], timeout: 20.0, reportDir: "\(base)/reports")
    let timeoutReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sleep", "2"], timeout: 0.20, reportDir: "\(base)/reports")
    let stallReport = selfSupervise(
        logPath: log,
        targets: emptyTargets,
        command: ["/bin/sleep", "2"],
        timeout: 5.0,
        reportDir: "\(base)/reports",
        probeEnvironment: fixtureEnv("", ["CAL02_SUPERVISOR_SELFTEST_STALL_AFTER_READY": "1"])
    )
    let targetFixture = [Target(name: "Blender", bundleID: "org.blenderfoundation.blender", processNames: ["Blender"])]
    let targetBaselineReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/usr/bin/true"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("target_baseline"))
    let targetActivationReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("target_activation"))
    let targetWindowReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("target_window_after_ready"))
    let nilFrontmostReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("nil_frontmost"))
    let malformedFrontmostReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("malformed_frontmost"))
    let nilCGWindowReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("nil_cgwindow"))
    let malformedCGWindowReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("malformed_cgwindow"))
    let procIdentityFailureReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("proc_identity_failure"))
    let sessionReport = selfSupervise(logPath: log, targets: targetFixture, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("session_resign"))
    let sampleGapReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sleep", "1"], timeout: 5.0, reportDir: "\(base)/reports", probeEnvironment: fixtureEnv("sample_gap"))
    let commandErrorReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sh", "-c", "exit 7"], timeout: 5.0, reportDir: "\(base)/reports")
    setenv("CAL02_SUPERVISOR_FIXTURE_REPORT_WRITE_FAIL", "1", 1)
    let reportWriteFailureReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/usr/bin/true"], timeout: 5.0, reportDir: "\(base)/reports")
    unsetenv("CAL02_SUPERVISOR_FIXTURE_REPORT_WRITE_FAIL")
    let grandchildPIDFile = "\(base)/grandchild.pid"
    let childGrandchildReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sh", "-c", "sleep 10 & echo $! > '\(grandchildPIDFile)'; sleep 10"], timeout: 0.20, reportDir: "\(base)/reports")
    let grandchildPIDText = (try? String(contentsOfFile: grandchildPIDFile, encoding: .utf8))?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
    let grandchildPID = Int32(grandchildPIDText) ?? -1
    let grandchildPIDNotAlive = grandchildPID > 0 && kill(grandchildPID, 0) != 0 && errno == ESRCH
    let unrelated = Process()
    unrelated.executableURL = URL(fileURLWithPath: "/bin/sleep")
    unrelated.arguments = ["3"]
    try? unrelated.run()
    let unrelatedPID = unrelated.processIdentifier
    let unrelatedNegativeReport = selfSupervise(logPath: log, targets: emptyTargets, command: ["/bin/sleep", "2"], timeout: 0.20, reportDir: "\(base)/reports")
    let unrelatedStillAlive = kill(unrelatedPID, 0) == 0
    if unrelated.isRunning {
        unrelated.terminate()
        unrelated.waitUntilExit()
    }
    let injectedTargetIdentity: [String: Any] = [
        "pid": -1,
        "bundle_id": "org.blenderfoundation.blender",
        "localized_name": "Blender",
        "path": "/Applications/Blender.app/Contents/MacOS/Blender"
    ]
    let injectedNonTargetBefore: [String: Any] = [
        "pid": -2,
        "bundle_id": "com.apple.finder",
        "localized_name": "Finder",
        "path": "/System/Library/CoreServices/Finder.app/Contents/MacOS/Finder"
    ]
    let injectedNonTargetAfter: [String: Any] = [
        "pid": -3,
        "bundle_id": "com.jagex.osrs",
        "localized_name": "OSRS",
        "path": "/Applications/OSRS.app/Contents/MacOS/OSRS"
    ]
    let reportSchema = ["schema_version", "supervisor", "run_id", "command", "samples", "violations", "exit_code"].allSatisfy { trueReport.keys.contains($0) }
    func hasPolicySentinelEvidence(_ report: [String: Any]) -> Bool {
        guard
            (report["schema_version"] as? Int) == schemaVersion,
            (report["exit_code"] as? Int) == 0,
            (report["command_exit_code"] as? Int) == 0,
            (report["timeout_triggered"] as? Bool) == false,
            abs((report["grace_seconds"] as? Double ?? 0.0) - 1.0) < 0.000001,
            (report["probe_final_received"] as? Bool) == true,
            let baseline = report["baseline_frontmost_identity"] as? [String: Any],
            let final = report["final_frontmost_identity"] as? [String: Any],
            identityIsTarget(baseline, targets: emptyTargets) == false,
            identityIsTarget(final, targets: emptyTargets) == false,
            (report["baseline_is_target"] as? Bool) == false,
            (report["final_is_target"] as? Bool) == false,
            (report["target_frontmost_sample_count"] as? Int) == 0,
            (report["target_window_sample_count"] as? Int) == 0,
            ((report["target_activation_events"] as? [[String: Any]]) ?? []).isEmpty,
            report["focus_transition_timeline"] as? [[String: Any]] != nil,
            let samples = report["samples"] as? [[String: Any]],
            !samples.isEmpty,
            (report["max_sample_gap_seconds"] as? Double ?? 999.0) <= maxSampleGapSeconds
        else {
            return false
        }
        for item in samples {
            if !sameIdentity(item["frontmost_identity"] as? [String: Any], baseline) {
                if (item["frontmost_is_target"] as? Bool) == true {
                    return false
                }
            }
            if (item["frontmost_is_target"] as? Bool) == true {
                return false
            }
            if (item["target_activation_event_count"] as? Int ?? -1) != 0 {
                return false
            }
            if (item["session_event_count"] as? Int ?? -1) != 0 {
                return false
            }
            if let rows = item["target_window_rows"] as? [[String: Any]], !rows.isEmpty {
                return false
            }
            guard
                let latency = item["api_latency_seconds"] as? [String: Any],
                let total = latency["total"] as? Double,
                total.isFinite,
                total <= maxSampleGapSeconds
            else {
                return false
            }
        }
        return true
    }
    func logHasUniqueRunReports(_ path: String) -> Bool {
        guard let text = try? String(contentsOfFile: path, encoding: .utf8) else { return false }
        var runIDs = Set<String>()
        var reportPaths = Set<String>()
        var count = 0
        for line in text.split(separator: "\n") {
            guard
                let data = String(line).data(using: .utf8),
                let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                let runID = object["run_id"] as? String,
                let reportPath = object["report_path"] as? String
            else {
                return false
            }
            count += 1
            if !runIDs.insert(runID).inserted || !reportPaths.insert(reportPath).inserted {
                return false
            }
        }
        return count >= 4
    }
    let binary = CommandLine.arguments[0]
    let binaryHash = shasum(binary)
    let checks: [String: Bool] = [
        "true_command_passes": (trueReport["exit_code"] as? Int) == 0,
        "sleep_sampling_collects_200_policy_samples": ((sleepReport["samples"] as? [[String: Any]])?.count ?? 0) >= 200 && (sleepReport["exit_code"] as? Int) == 0,
        "policy_true_sentinel_evidence": hasPolicySentinelEvidence(trueReport),
        "policy_sleep_sentinel_evidence": hasPolicySentinelEvidence(sleepReport),
        "timeout_reaping_fails_closed": (timeoutReport["timeout_triggered"] as? Bool) == true && (timeoutReport["exit_code"] as? Int) != 0,
        "non_target_focus_transition_allowed": !sameIdentity(injectedNonTargetBefore, injectedNonTargetAfter) && !identityIsTarget(injectedNonTargetBefore, targets: targetFixture) && !identityIsTarget(injectedNonTargetAfter, targets: targetFixture),
        "injected_target_frontmost_matching_fails_closed": identityIsTarget(injectedTargetIdentity, targets: targetFixture),
        "end_to_end_target_at_baseline_fails_closed": (targetBaselineReport["exit_code"] as? Int) != 0,
        "end_to_end_target_activation_fails_closed": ((targetActivationReport["violations"] as? [String]) ?? []).contains("target activation notification observed") && (targetActivationReport["exit_code"] as? Int) != 0,
        "end_to_end_target_window_fails_closed": ((targetWindowReport["violations"] as? [String]) ?? []).contains("target-owned onscreen alpha-positive finite-bounds window row observed") && (targetWindowReport["exit_code"] as? Int) != 0,
        "end_to_end_nil_nsworkspace_fails_closed": (nilFrontmostReport["exit_code"] as? Int) != 0,
        "end_to_end_malformed_nsworkspace_fails_closed": (malformedFrontmostReport["exit_code"] as? Int) != 0,
        "end_to_end_nil_cgwindow_fails_closed": (nilCGWindowReport["exit_code"] as? Int) != 0,
        "end_to_end_malformed_cgwindow_fails_closed": (malformedCGWindowReport["exit_code"] as? Int) != 0,
        "end_to_end_proc_identity_failure_fails_closed": (procIdentityFailureReport["exit_code"] as? Int) != 0,
        "end_to_end_session_resign_sleep_fails_closed": ((sessionReport["violations"] as? [String]) ?? []).contains("session resign/sleep notification observed") && (sessionReport["exit_code"] as? Int) != 0,
        "end_to_end_sample_gap_fails_closed": ((sampleGapReport["violations"] as? [String]) ?? []).contains("max sample gap exceeded 250 ms") && (sampleGapReport["exit_code"] as? Int) != 0,
        "end_to_end_command_error_fails_closed": ((commandErrorReport["violations"] as? [String]) ?? []).contains("command exited 7") && (commandErrorReport["exit_code"] as? Int) != 0,
        "end_to_end_report_write_failure_fails_closed": ((reportWriteFailureReport["violations"] as? [String]) ?? []).contains { $0.contains("report/log write failed") } && (reportWriteFailureReport["exit_code"] as? Int) != 0,
        "child_plus_grandchild_process_group_terminated": grandchildPIDNotAlive && (childGrandchildReport["target_process_group_remaining"] as? Bool) == false && ((childGrandchildReport["termination_chronology"] as? [[String: Any]]) ?? []).contains { (($0["event"] as? String) == "kill_negative_pgid_zero_after_kill" || ($0["event"] as? String) == "kill_negative_pgid_zero_after_term") && (($0["group_has_members"] as? Bool) == false) },
        "unrelated_pid_negative_test_survives_target_reaping": unrelatedStillAlive && (unrelatedNegativeReport["timeout_triggered"] as? Bool) == true,
        "probe_stall_fails_closed": ((stallReport["violations"] as? [String]) ?? []).contains("probe heartbeat stall exceeded 500 ms") || ((stallReport["violations"] as? [String]) ?? []).contains("probe heartbeat stall exceeded 500 ms during one-second grace"),
        "report_schema": reportSchema,
        "unique_per_command_logs": logHasUniqueRunReports(log),
        "binary_hash_present": !binaryHash.isEmpty
    ]
    let failures = checks.filter { !$0.value }.map { $0.key }.sorted()
    let report: [String: Any] = [
        "schema_version": schemaVersion,
        "supervisor": supervisorName,
        "generated_at": wallStamp(),
        "status": failures.isEmpty ? "passed" : "failed",
        "failures": failures,
        "checks": checks,
        "binary_path": binary,
        "binary_sha256": binaryHash,
        "log": log
    ]
    do {
        try writeAtomicJSON(report, to: output)
    } catch {
        fputs("self-test report write failed: \(error)\n", stderr)
        return 1
    }
    return failures.isEmpty ? 0 : 1
}

func main() -> Int32 {
    signal(SIGPIPE, SIG_IGN)
    let args = Array(CommandLine.arguments.dropFirst())
    let testOnlyKeys = ProcessInfo.processInfo.environment.keys.filter {
        $0.hasPrefix("CAL02_SUPERVISOR_FIXTURE") ||
        $0.hasPrefix("CAL02_SUPERVISOR_SELFTEST") ||
        $0.hasPrefix("CAL02_STAGE0_AUTH") ||
        $0.hasPrefix("CAL02_STAGE0_COMMAND") ||
        $0.hasPrefix("CAL02_STAGE0_SUPERVISED") ||
        $0.hasPrefix("CAL02_STAGE0_WRAPPER") ||
        $0.hasPrefix(internalSelfTestActive) ||
        $0.hasPrefix(internalSelfTestToken)
    }.sorted()
    if args.first != "--self-test" && args.first != "--probe" && !testOnlyKeys.isEmpty {
        let joinedTestOnlyKeys = testOnlyKeys.joined(separator: ",")
        fputs("production supervise rejects fixture variables: \(joinedTestOnlyKeys)\n", stderr)
        return 98
    }
    if args.first == "--probe" {
        return runProbe(args: Array(args.dropFirst()))
    }
    if args.first == "--self-test" {
        if args.count != 3 || args[1] != "--output" { usage() }
        return selfTest(output: args[2])
    }
    var logPath: String?
    var targetValues: [String] = []
    var timeout = 3600.0
    var command: [String] = []
    var authFD: Int32? = nil
    var index = 0
    while index < args.count {
        switch args[index] {
        case "--auth-fd":
            index += 1
            if index >= args.count || Int32(args[index]) == nil { usage() }
            authFD = Int32(args[index])
        case "--log":
            index += 1
            if index >= args.count { usage() }
            logPath = args[index]
        case "--target":
            index += 1
            if index >= args.count { usage() }
            targetValues.append(args[index])
        case "--timeout-seconds":
            index += 1
            if index >= args.count || Double(args[index]) == nil { usage() }
            timeout = Double(args[index])!
        case "--":
            command = Array(args[(index + 1)...])
            index = args.count
            continue
        default:
            usage()
        }
        index += 1
    }
    guard let logPath, !targetValues.isEmpty, !command.isEmpty else {
        usage()
    }
    let report = supervise(logPath: logPath, targets: parseTargets(targetValues), command: command, timeout: timeout, reportDir: nil, authFD: authFD)
    if let capturedOutput = report["stdout"] as? String, !capturedOutput.isEmpty {
        FileHandle.standardOutput.write(Data(capturedOutput.utf8))
    }
    if let capturedError = report["stderr"] as? String, !capturedError.isEmpty {
        FileHandle.standardError.write(Data(capturedError.utf8))
    }
    if (report["stderr"] as? String ?? "").isEmpty, let violations = report["violations"] as? [String], !violations.isEmpty {
        FileHandle.standardError.write(Data((violations.joined(separator: "\n") + "\n").utf8))
    }
    if let code = report["exit_code"] as? Int32 {
        return code
    }
    if let code = report["exit_code"] as? Int {
        return Int32(code)
    }
    return 98
}

exit(main())
