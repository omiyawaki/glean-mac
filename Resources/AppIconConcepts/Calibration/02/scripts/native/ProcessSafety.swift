import Darwin
import Foundation

struct BoundedCommandOutput {
    let exitCode: Int32
    let stdout: String
    let stderr: String
}

private final class BoundedPipeCapture {
    private let lock = NSLock()
    private let limit: Int
    private var data = Data()
    private(set) var overflow = false
    private(set) var readError: String?

    init(limit: Int) { self.limit = limit }

    func consume(fd: Int32) {
        defer { close(fd) }
        var buffer = [UInt8](repeating: 0, count: 16 * 1024)
        while true {
            let count = Darwin.read(fd, &buffer, buffer.count)
            if count < 0 {
                if errno == EINTR { continue }
                lock.lock()
                readError = "pipe read failed: \(String(cString: strerror(errno)))"
                lock.unlock()
                return
            }
            if count == 0 { return }
            lock.lock()
            let remaining = max(0, limit - data.count)
            if count > remaining { overflow = true }
            if remaining > 0 { data.append(contentsOf: buffer.prefix(min(count, remaining))) }
            lock.unlock()
        }
    }

    func result() -> (Data, Bool, String?) {
        lock.lock()
        defer { lock.unlock() }
        return (data, overflow, readError)
    }
}

private func commandGroupExists(_ pgid: pid_t) throws -> Bool {
    guard pgid > 0 else {
        throw NSError(domain: "cal02.process", code: 30, userInfo: [NSLocalizedDescriptionKey: "invalid command process group \(pgid)"])
    }
    if kill(-pgid, 0) == 0 { return true }
    if errno == ESRCH { return false }
    if errno == EPERM { return true }
    throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "process-group existence probe failed for \(pgid)"])
}

private func decodedWaitStatus(_ status: Int32) -> Int32 {
    if (status & 0x7f) == 0 { return (status >> 8) & 0xff }
    if (status & 0x7f) != 0x7f { return -(status & 0x7f) }
    return -998
}

/// Runs a non-target metadata/helper command in its own process group while
/// concurrently draining bounded stdout/stderr. Timeout, descendant leakage,
/// pipe overflow, reap failure, and residual group membership all fail closed.
func runBoundedCommand(
    _ argv: [String],
    timeout: TimeInterval,
    outputLimitBytes: Int = 64 * 1024 * 1024,
    standardInputPath: String? = nil
) throws -> BoundedCommandOutput {
    guard !argv.isEmpty, timeout > 0, outputLimitBytes > 0 else {
        throw NSError(domain: "cal02.process", code: 31, userInfo: [NSLocalizedDescriptionKey: "invalid bounded command arguments"])
    }
    var stdoutPipe: [Int32] = [0, 0]
    var stderrPipe: [Int32] = [0, 0]
    guard pipe(&stdoutPipe) == 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "stdout pipe creation failed"])
    }
    guard pipe(&stderrPipe) == 0 else {
        let saved = errno
        close(stdoutPipe[0]); close(stdoutPipe[1])
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(saved), userInfo: [NSLocalizedDescriptionKey: "stderr pipe creation failed"])
    }
    for fd in stdoutPipe + stderrPipe { _ = fcntl(fd, F_SETFD, FD_CLOEXEC) }

    var actions: posix_spawn_file_actions_t?
    var attributes: posix_spawnattr_t?
    guard posix_spawn_file_actions_init(&actions) == 0, posix_spawnattr_init(&attributes) == 0 else {
        stdoutPipe.forEach { close($0) }; stderrPipe.forEach { close($0) }
        throw NSError(domain: "cal02.process", code: 32, userInfo: [NSLocalizedDescriptionKey: "bounded command spawn initialization failed"])
    }
    defer {
        posix_spawn_file_actions_destroy(&actions)
        posix_spawnattr_destroy(&attributes)
    }
    let flags = Int16(POSIX_SPAWN_SETPGROUP)
    let inputPath = standardInputPath ?? "/dev/null"
    guard posix_spawnattr_setflags(&attributes, flags) == 0,
          posix_spawnattr_setpgroup(&attributes, 0) == 0,
          posix_spawn_file_actions_addopen(&actions, STDIN_FILENO, inputPath, O_RDONLY | O_NOFOLLOW, 0) == 0,
          posix_spawn_file_actions_adddup2(&actions, stdoutPipe[1], STDOUT_FILENO) == 0,
          posix_spawn_file_actions_adddup2(&actions, stderrPipe[1], STDERR_FILENO) == 0,
          posix_spawn_file_actions_addclose(&actions, stdoutPipe[0]) == 0,
          posix_spawn_file_actions_addclose(&actions, stderrPipe[0]) == 0 else {
        stdoutPipe.forEach { close($0) }; stderrPipe.forEach { close($0) }
        throw NSError(domain: "cal02.process", code: 32, userInfo: [NSLocalizedDescriptionKey: "bounded command spawn configuration failed"])
    }
    let environment = [
        "PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin",
        "HOME=\(NSHomeDirectory())",
        "TMPDIR=\(NSTemporaryDirectory())",
        "LC_ALL=C",
    ]
    var cargv = argv.map { strdup($0) } + [nil]
    var cenv = environment.map { strdup($0) } + [nil]
    defer {
        for value in cargv where value != nil { free(value) }
        for value in cenv where value != nil { free(value) }
    }
    var pid: pid_t = 0
    let spawnStatus = posix_spawn(&pid, argv[0], &actions, &attributes, &cargv, &cenv)
    close(stdoutPipe[1]); close(stderrPipe[1])
    guard spawnStatus == 0 else {
        close(stdoutPipe[0]); close(stderrPipe[0])
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(spawnStatus), userInfo: [NSLocalizedDescriptionKey: "bounded command posix_spawn failed for \(argv[0])"])
    }
    guard getpgid(pid) == pid else {
        _ = kill(pid, SIGKILL)
        var status: Int32 = 0
        while waitpid(pid, &status, 0) < 0 && errno == EINTR {}
        close(stdoutPipe[0]); close(stderrPipe[0])
        throw NSError(domain: "cal02.process", code: 33, userInfo: [NSLocalizedDescriptionKey: "bounded command did not receive an atomic private process group"])
    }

    let captures = [BoundedPipeCapture(limit: outputLimitBytes), BoundedPipeCapture(limit: outputLimitBytes)]
    let readerGroup = DispatchGroup()
    for (capture, fd) in zip(captures, [stdoutPipe[0], stderrPipe[0]]) {
        readerGroup.enter()
        DispatchQueue.global(qos: .utility).async {
            capture.consume(fd: fd)
            readerGroup.leave()
        }
    }

    var waitStatus: Int32 = 0
    var reaped = false
    let deadline = Date().addingTimeInterval(timeout)
    while Date() < deadline {
        let result = waitpid(pid, &waitStatus, WNOHANG)
        if result == pid { reaped = true; break }
        if result < 0, errno != EINTR {
            _ = kill(-pid, SIGKILL)
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "bounded command waitpid failed"])
        }
        usleep(10_000)
    }
    let timedOut = !reaped
    if timedOut {
        _ = kill(-pid, SIGTERM)
        let termDeadline = Date().addingTimeInterval(0.5)
        while Date() < termDeadline, !reaped {
            let result = waitpid(pid, &waitStatus, WNOHANG)
            if result == pid { reaped = true; break }
            if result < 0, errno != EINTR { break }
            usleep(10_000)
        }
    }
    if (try commandGroupExists(pid)) {
        _ = kill(-pid, SIGKILL)
    }
    if !reaped {
        let reapDeadline = Date().addingTimeInterval(0.75)
        while Date() < reapDeadline, !reaped {
            let result = waitpid(pid, &waitStatus, WNOHANG)
            if result == pid { reaped = true; break }
            if result < 0, errno != EINTR { break }
            usleep(10_000)
        }
    }
    let absenceDeadline = Date().addingTimeInterval(0.75)
    while Date() < absenceDeadline, (try commandGroupExists(pid)) { usleep(10_000) }
    let groupAbsent = try !commandGroupExists(pid)
    let readersFinished = readerGroup.wait(timeout: .now() + 1.0) == .success
    guard reaped, groupAbsent, readersFinished else {
        throw NSError(domain: "cal02.process", code: 34, userInfo: [NSLocalizedDescriptionKey: "bounded command cleanup proof failed (reaped=\(reaped), group_absent=\(groupAbsent), readers_finished=\(readersFinished))"])
    }
    let stdoutResult = captures[0].result()
    let stderrResult = captures[1].result()
    guard stdoutResult.2 == nil, stderrResult.2 == nil else {
        throw NSError(domain: "cal02.process", code: 35, userInfo: [NSLocalizedDescriptionKey: "bounded command pipe read failed: \(stdoutResult.2 ?? stderrResult.2 ?? "unknown")"])
    }
    guard !stdoutResult.1, !stderrResult.1 else {
        throw NSError(domain: "cal02.process", code: 35, userInfo: [NSLocalizedDescriptionKey: "bounded command output exceeded \(outputLimitBytes) bytes per stream"])
    }
    if timedOut {
        throw NSError(domain: "cal02.process", code: 36, userInfo: [NSLocalizedDescriptionKey: "bounded command timed out after \(timeout) seconds and its process group was reaped"])
    }
    return BoundedCommandOutput(
        exitCode: decodedWaitStatus(waitStatus),
        stdout: String(decoding: stdoutResult.0, as: UTF8.self),
        stderr: String(decoding: stderrResult.0, as: UTF8.self)
    )
}

struct StableProcessIdentity: Codable, Hashable {
    let pid: Int32
    let startSeconds: UInt64
    let startMicroseconds: UInt64
    let executablePath: String
}

struct ProcessTopology: Codable, Equatable {
    let parentPID: Int32
    let processGroupID: Int32
    let sessionID: Int32
}

/// PID plus kernel start time is the ownership identity. The executable path
/// is evidence and may legitimately change when the same owned process calls
/// exec(2); it must not be mistaken for PID reuse or exempted from cleanup.
func sameProcessInstance(_ left: StableProcessIdentity, _ right: StableProcessIdentity) -> Bool {
    left.pid == right.pid
        && left.startSeconds == right.startSeconds
        && left.startMicroseconds == right.startMicroseconds
}

/// `proc_listpids` is only a point-in-time enumeration. A short-lived,
/// unrelated process may disappear between the successful BSD-info read and
/// `proc_pidpath`; that is absence, not unresolved live identity. Treat the
/// failure as skippable only when a second kernel read proves the PID vanished
/// or now names a different process instance. A still-live same-instance PID
/// remains fail-closed.
func processIdentityPathFailureProvesAbsenceOrReuse(
    initial: proc_bsdinfo,
    confirmationObserved: Int32,
    confirmation: proc_bsdinfo,
    existenceProbe: Int32,
    existenceErrno: Int32
) -> Bool {
    let expected = Int32(MemoryLayout<proc_bsdinfo>.size)
    if confirmationObserved == 0 {
        return existenceProbe != 0 && existenceErrno == ESRCH
    }
    guard confirmationObserved == expected else { return false }
    return confirmation.pbi_start_tvsec != initial.pbi_start_tvsec
        || confirmation.pbi_start_tvusec != initial.pbi_start_tvusec
}

func stableProcessIdentityChecked(_ pid: pid_t) throws -> StableProcessIdentity {
    guard pid > 0 else {
        throw NSError(domain: "cal02.process", code: 1, userInfo: [NSLocalizedDescriptionKey: "invalid process id \(pid)"])
    }
    let info = try bsdProcessInfoChecked(pid, context: "before stable identity path resolution")
    let expected = Int32(MemoryLayout<proc_bsdinfo>.size)
    for attempt in 0..<3 {
        var buffer = [CChar](repeating: 0, count: Int(MAXPATHLEN) * 4)
        let pathCount = proc_pidpath(pid, &buffer, UInt32(buffer.count))
        if pathCount > 0 {
            return StableProcessIdentity(
                pid: pid,
                startSeconds: info.pbi_start_tvsec,
                startMicroseconds: UInt64(info.pbi_start_tvusec),
                executablePath: String(cString: buffer)
            )
        }
        var confirmation = proc_bsdinfo()
        let confirmationObserved = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &confirmation, expected)
        errno = 0
        let existenceProbe = kill(pid, 0)
        let existenceErrno = errno
        if processIdentityPathFailureProvesAbsenceOrReuse(
            initial: info,
            confirmationObserved: confirmationObserved,
            confirmation: confirmation,
            existenceProbe: existenceProbe,
            existenceErrno: existenceErrno
        ) {
            throw NSError(
                domain: NSPOSIXErrorDomain,
                code: Int(ESRCH),
                userInfo: [NSLocalizedDescriptionKey: "process exited or PID was reused during proc_pidpath identity resolution for pid \(pid)"]
            )
        }
        if attempt < 2 { usleep(1_000) }
    }
    throw NSError(
        domain: NSPOSIXErrorDomain,
        code: Int(EIO),
        userInfo: [NSLocalizedDescriptionKey: "proc_pidpath identity resolution failed for still-live pid \(pid) after bounded retries"]
    )
}

func stableProcessIdentityIfAlive(_ pid: pid_t) throws -> StableProcessIdentity? {
    if kill(pid, 0) != 0 {
        if errno == ESRCH { return nil }
        if errno != EPERM {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "kill(pid, 0) identity probe failed for pid \(pid)"])
        }
    }
    do {
        return try stableProcessIdentityChecked(pid)
    } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(ESRCH) {
        // The process exited between kill(0) and proc_pidinfo. That is absence,
        // not an ownership-resolution failure.
        return nil
    }
}

/// Cleanup-only liveness for an identity already proven to belong to this
/// launcher. libproc removes a reaped/zombie BSD row before kill(0) necessarily
/// reports ESRCH; accept a fresh zero/ESRCH BSD result here only. Discovery of
/// arbitrary processes continues to use the stricter global identity helper.
func stableTrackedProcessIdentityIfAlive(_ pid: pid_t) throws -> StableProcessIdentity? {
    do {
        return try stableProcessIdentityIfAlive(pid)
    } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(EIO) {
        var info = proc_bsdinfo()
        errno = 0
        let observed = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &info, Int32(MemoryLayout<proc_bsdinfo>.size))
        let code = errno
        if observed == 0 && code == ESRCH { return nil }
        throw error
    }
}

func processTopologyChecked(_ pid: pid_t) throws -> ProcessTopology {
    guard pid > 0 else {
        throw NSError(domain: "cal02.process", code: 1, userInfo: [NSLocalizedDescriptionKey: "invalid process id \(pid) for topology resolution"])
    }
    var info = proc_bsdinfo()
    let expected = Int32(MemoryLayout<proc_bsdinfo>.size)
    let observed = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &info, expected)
    guard observed == expected else {
        let code = observed < 0 ? errno : ESRCH
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(code), userInfo: [NSLocalizedDescriptionKey: "proc_pidinfo topology resolution failed for pid \(pid): observed \(observed), expected \(expected)"])
    }
    let kernelPGID = getpgid(pid)
    guard kernelPGID >= 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "getpgid topology resolution failed for pid \(pid)"])
    }
    let kernelSessionID = getsid(pid)
    guard kernelSessionID >= 0 else {
        throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "getsid topology resolution failed for pid \(pid)"])
    }
    guard kernelPGID == pid_t(info.pbi_pgid) else {
        throw NSError(domain: "cal02.process", code: 2, userInfo: [NSLocalizedDescriptionKey: "kernel process-group identity changed during topology resolution for pid \(pid)"])
    }
    return ProcessTopology(
        parentPID: Int32(info.pbi_ppid),
        processGroupID: Int32(kernelPGID),
        sessionID: Int32(kernelSessionID)
    )
}

/// Enumerate the kernel PID table without accepting a truncated buffer.
func allPIDsChecked() throws -> [pid_t] {
    let initialBytes = proc_listpids(UInt32(PROC_ALL_PIDS), 0, nil, 0)
    guard initialBytes > 0 else {
        throw NSError(domain: "cal02.process", code: 1, userInfo: [NSLocalizedDescriptionKey: "proc_listpids sizing failed"])
    }
    var capacityBytes = Int(initialBytes) + MemoryLayout<pid_t>.size * 128
    for _ in 0..<6 {
        var pids = [pid_t](repeating: 0, count: capacityBytes / MemoryLayout<pid_t>.size)
        let usedBytes = proc_listpids(UInt32(PROC_ALL_PIDS), 0, &pids, Int32(pids.count * MemoryLayout<pid_t>.size))
        guard usedBytes >= 0 else {
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "proc_listpids failed"])
        }
        if Int(usedBytes) < pids.count * MemoryLayout<pid_t>.size {
            return Array(Set(pids.prefix(Int(usedBytes) / MemoryLayout<pid_t>.size).filter { $0 > 0 })).sorted()
        }
        capacityBytes *= 2
    }
    throw NSError(domain: "cal02.process", code: 1, userInfo: [NSLocalizedDescriptionKey: "proc_listpids remained truncated after bounded retries"])
}

struct AuditedExecutableMapping: Codable, Hashable {
    let address: UInt64
    let size: UInt64
    let offset: UInt64
    let protection: UInt32
    let device: UInt32
    let inode: UInt64
    let generation: UInt32
    let linkCount: UInt16
    let path: String
}

struct AuditedExecutableMappingSnapshot: Codable {
    let pid: Int32
    let startSeconds: UInt64
    let startMicroseconds: UInt64
    let pidVersion: Int32
    let regionsEnumerated: Int
    let executableMappings: [AuditedExecutableMapping]
}

struct AuditedMainExecutableIdentity: Codable {
    let pid: Int32
    let startSeconds: UInt64
    let startMicroseconds: UInt64
    let pidVersion: Int32
    let executablePath: String
}

private struct AuditedExecutionToken {
    let token: audit_token_t
    let pidVersion: Int32
}

private let taskAuditTokenCount = mach_msg_type_number_t(
    MemoryLayout<audit_token_t>.size / MemoryLayout<natural_t>.size
)

private func processSafetyFailure(_ code: Int, _ message: String) -> NSError {
    NSError(domain: "cal02.process", code: code, userInfo: [NSLocalizedDescriptionKey: message])
}

private func bsdProcessInfoChecked(_ pid: pid_t, context: String) throws -> proc_bsdinfo {
    var info = proc_bsdinfo()
    let expected = Int32(MemoryLayout<proc_bsdinfo>.size)
    errno = 0
    let observed = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &info, expected)
    guard observed == expected else {
        let informationErrno = errno
        errno = 0
        let existenceProbe = kill(pid, 0)
        let existenceErrno = errno
        let provenAbsent = existenceProbe != 0 && existenceErrno == ESRCH
        let code: Int32
        if provenAbsent {
            code = ESRCH
        } else if informationErrno != 0 && informationErrno != ESRCH {
            code = informationErrno
        } else {
            code = EIO
        }
        throw NSError(
            domain: NSPOSIXErrorDomain,
            code: Int(code),
            userInfo: [NSLocalizedDescriptionKey: "proc_pidinfo \(context) failed for pid \(pid): observed \(observed), expected \(expected), proven_absent \(provenAbsent)"]
        )
    }
    guard info.pbi_pid == UInt32(pid) else {
        throw processSafetyFailure(40, "proc_pidinfo \(context) returned pid \(info.pbi_pid) for requested pid \(pid)")
    }
    return info
}

private func auditedMappingFailureProvesAbsenceOrReuse(_ pid: pid_t, initial: proc_bsdinfo) -> Bool {
    var confirmation = proc_bsdinfo()
    let expected = Int32(MemoryLayout<proc_bsdinfo>.size)
    let confirmationObserved = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &confirmation, expected)
    errno = 0
    let existenceProbe = kill(pid, 0)
    let existenceErrno = errno
    return processIdentityPathFailureProvesAbsenceOrReuse(
        initial: initial,
        confirmationObserved: confirmationObserved,
        confirmation: confirmation,
        existenceProbe: existenceProbe,
        existenceErrno: existenceErrno
    )
}

private func confirmedAuditedMappingAbsenceError(_ pid: pid_t, context: String) -> NSError {
    NSError(
        domain: NSPOSIXErrorDomain,
        code: Int(ESRCH),
        userInfo: [NSLocalizedDescriptionKey: "process exited or PID was reused \(context) for pid \(pid)"]
    )
}

private func throwAuditedMappingFailureOrConfirmedAbsence(
    _ error: Error,
    pid: pid_t,
    initial: proc_bsdinfo,
    context: String
) throws -> Never {
    if auditedMappingFailureProvesAbsenceOrReuse(pid, initial: initial) {
        throw confirmedAuditedMappingAbsenceError(pid, context: context)
    }
    throw error
}

func sameBSDProcessStart(_ left: proc_bsdinfo, _ right: proc_bsdinfo) -> Bool {
    left.pbi_pid == right.pbi_pid
        && left.pbi_start_tvsec == right.pbi_start_tvsec
        && left.pbi_start_tvusec == right.pbi_start_tvusec
}

func auditedProcessExecutionStayedStable(
    beforeBSD: proc_bsdinfo,
    afterBSD: proc_bsdinfo,
    beforePIDVersion: Int32,
    afterPIDVersion: Int32
) -> Bool {
    sameBSDProcessStart(beforeBSD, afterBSD)
        && beforePIDVersion == afterPIDVersion
}

private func auditedExecutionTokenChecked(_ task: mach_port_name_t, expectedPID: pid_t) throws -> AuditedExecutionToken {
    var token = audit_token_t()
    var count = taskAuditTokenCount
    let result = withUnsafeMutablePointer(to: &token) { pointer in
        pointer.withMemoryRebound(to: integer_t.self, capacity: Int(taskAuditTokenCount)) { integers in
            task_info(task, task_flavor_t(TASK_AUDIT_TOKEN), integers, &count)
        }
    }
    guard result == KERN_SUCCESS, count == taskAuditTokenCount else {
        throw processSafetyFailure(
            41,
            "TASK_AUDIT_TOKEN read failed for pid \(expectedPID): kern_return \(result), count \(count)"
        )
    }
    let tokenPID = audit_token_to_pid(token)
    guard tokenPID == expectedPID else {
        throw processSafetyFailure(41, "TASK_AUDIT_TOKEN named pid \(tokenPID) for requested pid \(expectedPID)")
    }
    return AuditedExecutionToken(token: token, pidVersion: Int32(audit_token_to_pidversion(token)))
}

/// Resolve one process's main executable path and bind it to the same kernel
/// execution using TASK_AUDIT_TOKEN pidversion before and after the read.
/// Start time alone is insufficient because it is stable across exec(2).
func auditedMainExecutableIdentityChecked(_ pid: pid_t) throws -> AuditedMainExecutableIdentity {
    guard pid > 0 else {
        throw processSafetyFailure(40, "invalid process id \(pid) for audited main-executable resolution")
    }
    var transitionEvidence: [String] = []
    for attempt in 0..<3 {
        let beforeBSD = try bsdProcessInfoChecked(pid, context: "before audited main-executable resolution")
        var task = mach_port_name_t()
        let taskResult = task_name_for_pid(mach_task_self_, pid, &task)
        defer {
            if task != mach_port_name_t(MACH_PORT_NULL) {
                mach_port_deallocate(mach_task_self_, task)
            }
        }
        if taskResult != KERN_SUCCESS || task == mach_port_name_t(MACH_PORT_NULL) {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                processSafetyFailure(41, "task_name_for_pid failed closed for pid \(pid): kern_return \(taskResult)"),
                pid: pid,
                initial: beforeBSD,
                context: "during audited main-executable task-port acquisition"
            )
        }
        let beforeToken: AuditedExecutionToken
        do {
            beforeToken = try auditedExecutionTokenChecked(task, expectedPID: pid)
        } catch {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                error,
                pid: pid,
                initial: beforeBSD,
                context: "during audited main-executable pre-read token"
            )
        }
        var token = beforeToken.token
        var buffer = [CChar](repeating: 0, count: Int(MAXPATHLEN) * 4)
        errno = 0
        let pathCount = proc_pidpath_audittoken(&token, &buffer, UInt32(buffer.count))
        let pathError = errno
        let afterToken: AuditedExecutionToken
        let afterBSD: proc_bsdinfo
        do {
            afterToken = try auditedExecutionTokenChecked(task, expectedPID: pid)
            afterBSD = try bsdProcessInfoChecked(pid, context: "after audited main-executable resolution")
        } catch {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                error,
                pid: pid,
                initial: beforeBSD,
                context: "during audited main-executable post-read identity"
            )
        }
        if !sameBSDProcessStart(beforeBSD, afterBSD) {
            throw confirmedAuditedMappingAbsenceError(pid, context: "during audited main-executable resolution")
        }
        guard beforeToken.pidVersion == afterToken.pidVersion else {
            transitionEvidence.append(
                "attempt \(attempt + 1): pidversion_before=\(beforeToken.pidVersion), pidversion_after=\(afterToken.pidVersion)"
            )
            continue
        }
        guard pathCount > 0 else {
            throw NSError(
                domain: NSPOSIXErrorDomain,
                code: Int(EIO),
                userInfo: [NSLocalizedDescriptionKey: "proc_pidpath_audittoken failed for stable live pid \(pid): errno \(pathError)"]
            )
        }
        let path = String(cString: buffer)
        guard path.hasPrefix("/") else {
            throw processSafetyFailure(41, "proc_pidpath_audittoken returned an invalid path for pid \(pid)")
        }
        return AuditedMainExecutableIdentity(
            pid: pid,
            startSeconds: beforeBSD.pbi_start_tvsec,
            startMicroseconds: UInt64(beforeBSD.pbi_start_tvusec),
            pidVersion: beforeToken.pidVersion,
            executablePath: path
        )
    }
    throw processSafetyFailure(
        43,
        "process execution changed during three audited main-executable reads for pid \(pid): \(transitionEvidence.joined(separator: "; "))"
    )
}

private func boundedVnodePathChecked(_ value: inout vnode_info_path, pid: pid_t) throws -> String {
    let path: String? = withUnsafePointer(to: &value.vip_path) { pointer in
        pointer.withMemoryRebound(to: CChar.self, capacity: Int(MAXPATHLEN)) { characters in
            guard strnlen(characters, Int(MAXPATHLEN)) < Int(MAXPATHLEN) else { return nil }
            return String(validatingUTF8: characters)
        }
    }
    guard let path else {
        throw processSafetyFailure(42, "executable vnode path is unterminated or non-UTF-8 for pid \(pid)")
    }
    return path
}

private func executableMappingsChecked(
    _ pid: pid_t,
    maximumRegionCount: Int = 65_536
) throws -> (mappings: [AuditedExecutableMapping], regionsEnumerated: Int) {
    guard maximumRegionCount > 0 else {
        throw processSafetyFailure(42, "invalid executable-region limit for pid \(pid)")
    }
    let expected = Int32(MemoryLayout<proc_regionwithpathinfo>.size)
    var nextAddress: UInt64 = 0
    var mappings: [AuditedExecutableMapping] = []
    var regionCount = 0
    var completed = false
    var zeroSizeRetries = 0

    for _ in 0..<maximumRegionCount {
        var row = proc_regionwithpathinfo()
        errno = 0
        let observed = proc_pidinfo(pid, PROC_PIDREGIONPATHINFO, nextAddress, &row, expected)
        if observed == 0 {
            guard errno == 0 || errno == EINVAL else {
                throw NSError(
                    domain: NSPOSIXErrorDomain,
                    code: Int(errno),
                    userInfo: [NSLocalizedDescriptionKey: "PROC_PIDREGIONPATHINFO terminated unexpectedly for pid \(pid) at address \(nextAddress)"]
                )
            }
            completed = true
            break
        }
        guard observed == expected else {
            let detail = observed < 0 ? String(cString: strerror(errno)) : "partial region record"
            throw processSafetyFailure(
                42,
                "PROC_PIDREGIONPATHINFO failed for pid \(pid) at address \(nextAddress): observed \(observed), expected \(expected), detail \(detail)"
            )
        }
        let info = row.prp_prinfo
        if info.pri_size == 0 {
            zeroSizeRetries += 1
            guard zeroSizeRetries <= 3 else {
                throw processSafetyFailure(42, "persistent zero-size executable-region record for pid \(pid) at address \(nextAddress)")
            }
            usleep(500)
            continue
        }
        zeroSizeRetries = 0
        regionCount += 1
        guard info.pri_address >= nextAddress,
              info.pri_address <= UInt64.max - info.pri_size else {
            throw processSafetyFailure(42, "non-advancing or overflowing executable-region walk for pid \(pid)")
        }
        let advancedAddress = info.pri_address + info.pri_size
        guard advancedAddress > nextAddress else {
            throw processSafetyFailure(42, "executable-region walk did not advance for pid \(pid)")
        }
        nextAddress = advancedAddress

        guard (info.pri_protection & UInt32(VM_PROT_EXECUTE)) != 0 else { continue }
        let vnode = row.prp_vip.vip_vi.vi_stat
        guard (vnode.vst_mode & UInt16(S_IFMT)) == UInt16(S_IFREG) else { continue }
        let path = try boundedVnodePathChecked(&row.prp_vip, pid: pid)
        guard !path.isEmpty else {
            throw processSafetyFailure(42, "regular executable vnode has an empty path for pid \(pid)")
        }
        mappings.append(AuditedExecutableMapping(
            address: info.pri_address,
            size: info.pri_size,
            offset: info.pri_offset,
            protection: info.pri_protection,
            device: vnode.vst_dev,
            inode: vnode.vst_ino,
            generation: vnode.vst_gen,
            linkCount: vnode.vst_nlink,
            path: path
        ))
    }

    guard completed else {
        throw processSafetyFailure(42, "executable-region walk exceeded \(maximumRegionCount) records for pid \(pid)")
    }
    guard regionCount > 0, !mappings.isEmpty else {
        throw processSafetyFailure(42, "complete region walk found no regular executable mapping for pid \(pid)")
    }
    return (mappings.sorted { $0.address < $1.address }, regionCount)
}

/// Resolves every regular executable mapping for one stable process execution.
/// This is a fail-closed fallback for a still-live PID whose `proc_pidpath`
/// cannot be resolved (for example, an unlinked executable). It intentionally
/// does not replace or weaken `stableProcessIdentityChecked`.
func auditedExecutableMappingsChecked(_ pid: pid_t) throws -> AuditedExecutableMappingSnapshot {
    guard pid > 0 else {
        throw processSafetyFailure(40, "invalid process id \(pid) for audited executable mapping scan")
    }
    var transitionEvidence: [String] = []
    for attempt in 0..<3 {
        let beforeBSD = try bsdProcessInfoChecked(pid, context: "before audited mapping scan")
        var task = mach_port_name_t()
        let taskResult = task_name_for_pid(mach_task_self_, pid, &task)
        // The loop body is a distinct Swift scope. This releases any returned
        // task port before every retry `continue`, successful `return`, or
        // thrown error, including a malformed failure that returned a port.
        defer {
            if task != mach_port_name_t(MACH_PORT_NULL) {
                mach_port_deallocate(mach_task_self_, task)
            }
        }
        if taskResult != KERN_SUCCESS || task == mach_port_name_t(MACH_PORT_NULL) {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                processSafetyFailure(41, "task_name_for_pid failed closed for pid \(pid): kern_return \(taskResult)"),
                pid: pid,
                initial: beforeBSD,
                context: "during task-port acquisition"
            )
        }

        let beforeToken: AuditedExecutionToken
        do {
            beforeToken = try auditedExecutionTokenChecked(task, expectedPID: pid)
        } catch {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                error,
                pid: pid,
                initial: beforeBSD,
                context: "during the pre-scan audit-token read"
            )
        }
        let observed: (mappings: [AuditedExecutableMapping], regionsEnumerated: Int)
        do {
            observed = try executableMappingsChecked(pid)
        } catch {
            if auditedMappingFailureProvesAbsenceOrReuse(pid, initial: beforeBSD) {
                throw confirmedAuditedMappingAbsenceError(pid, context: "during the executable-region walk")
            }
            // A concurrent exec can invalidate one region read. Only retry
            // when a post-read proves the execution identity actually changed;
            // a stable execution keeps the original scan error fail-closed.
            if let afterToken = try? auditedExecutionTokenChecked(task, expectedPID: pid),
               let afterBSD = try? bsdProcessInfoChecked(pid, context: "after failed audited mapping scan"),
               !auditedProcessExecutionStayedStable(
                   beforeBSD: beforeBSD,
                   afterBSD: afterBSD,
                   beforePIDVersion: beforeToken.pidVersion,
                   afterPIDVersion: afterToken.pidVersion
               ) {
                if !sameBSDProcessStart(beforeBSD, afterBSD) {
                    throw confirmedAuditedMappingAbsenceError(pid, context: "during the failed executable-region walk")
                }
                transitionEvidence.append(
                    "attempt \(attempt + 1): mapping scan raced with process execution change; scan_error=\(error.localizedDescription)"
                )
                if attempt < 2 { continue }
                throw processSafetyFailure(
                    43,
                    "process execution changed during three audited mapping scans for pid \(pid): \(transitionEvidence.joined(separator: "; "))"
                )
            }
            if auditedMappingFailureProvesAbsenceOrReuse(pid, initial: beforeBSD) {
                throw confirmedAuditedMappingAbsenceError(pid, context: "after the failed executable-region walk")
            }
            throw error
        }
        let afterToken: AuditedExecutionToken
        do {
            afterToken = try auditedExecutionTokenChecked(task, expectedPID: pid)
        } catch {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                error,
                pid: pid,
                initial: beforeBSD,
                context: "during the post-scan audit-token read"
            )
        }
        let afterBSD: proc_bsdinfo
        do {
            afterBSD = try bsdProcessInfoChecked(pid, context: "after audited mapping scan")
        } catch {
            try throwAuditedMappingFailureOrConfirmedAbsence(
                error,
                pid: pid,
                initial: beforeBSD,
                context: "during the post-scan BSD identity read"
            )
        }

        if !sameBSDProcessStart(beforeBSD, afterBSD) {
            throw confirmedAuditedMappingAbsenceError(pid, context: "during the completed executable-region walk")
        }
        if beforeToken.pidVersion == afterToken.pidVersion {
            return AuditedExecutableMappingSnapshot(
                pid: pid,
                startSeconds: beforeBSD.pbi_start_tvsec,
                startMicroseconds: UInt64(beforeBSD.pbi_start_tvusec),
                pidVersion: beforeToken.pidVersion,
                regionsEnumerated: observed.regionsEnumerated,
                executableMappings: observed.mappings
            )
        }
        transitionEvidence.append(
            "attempt \(attempt + 1): start_stable=\(sameBSDProcessStart(beforeBSD, afterBSD)), pidversion_before=\(beforeToken.pidVersion), pidversion_after=\(afterToken.pidVersion)"
        )
    }
    throw processSafetyFailure(
        43,
        "process execution changed during three audited mapping scans for pid \(pid): \(transitionEvidence.joined(separator: "; "))"
    )
}

func processGroupIdentitiesChecked(_ pgid: pid_t) throws -> [StableProcessIdentity] {
    guard pgid > 0 else {
        throw NSError(domain: "cal02.process", code: 1, userInfo: [NSLocalizedDescriptionKey: "invalid process group id \(pgid)"])
    }
    var identities: [StableProcessIdentity] = []
    for pid in try allPIDsChecked() {
        let observedPGID = getpgid(pid)
        if observedPGID < 0 {
            if errno == ESRCH { continue }
            throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno), userInfo: [NSLocalizedDescriptionKey: "getpgid failed while scanning process group \(pgid) for pid \(pid)"])
        }
        if observedPGID != pgid { continue }
        do {
            identities.append(try stableProcessIdentityChecked(pid))
        } catch let error as NSError where error.domain == NSPOSIXErrorDomain && error.code == Int(ESRCH) {
            continue
        }
    }
    return identities.sorted { $0.pid < $1.pid }
}

struct CleanupResult {
    let chronology: [[String: Any]]
    let allTrackedProcessesAbsent: Bool
    let identityFailures: [String]
}

/// Independent timer which can terminate the owned process group even while
/// the main sampler is blocked in an OS API. It owns no target-launch path.
final class IndependentProcessWatchdog {
    private let lock = NSLock()
    private let queue = DispatchQueue(label: "org.glean.cal02.stage0.watchdog", qos: .userInitiated)
    private let pgid: pid_t
    private let heartbeatLimit: Double
    private let emergencyCleanup: () -> Void
    private let refreshOwnership: () -> String?
    private var timer: DispatchSourceTimer?
    private var lastHeartbeat: Double
    private var firedAt: Double?
    private var observedGap: Double = 0
    private var stopped = false
    private var ownershipFailure: String?

    init(
        pgid: pid_t,
        heartbeatLimit: Double,
        now: Double = monotonicSeconds(),
        refreshOwnership: @escaping () -> String? = { nil },
        emergencyCleanup: @escaping () -> Void = {}
    ) {
        self.pgid = pgid
        self.heartbeatLimit = heartbeatLimit
        self.refreshOwnership = refreshOwnership
        self.emergencyCleanup = emergencyCleanup
        lastHeartbeat = now
    }

    func start() {
        lock.lock()
        guard timer == nil, !stopped else { lock.unlock(); return }
        let source = DispatchSource.makeTimerSource(queue: queue)
        source.schedule(deadline: .now() + .milliseconds(25), repeating: .milliseconds(25), leeway: .milliseconds(5))
        source.setEventHandler { [weak self] in self?.checkHeartbeat() }
        timer = source
        lock.unlock()
        source.resume()
    }

    func heartbeat(_ now: Double = monotonicSeconds()) {
        lock.lock()
        if !stopped { lastHeartbeat = now }
        lock.unlock()
    }

    func snapshot() -> [String: Any] {
        lock.lock()
        defer { lock.unlock() }
        return [
            "heartbeat_limit_seconds": heartbeatLimit,
            "fired": firedAt != nil,
            "fired_at_monotonic": firedAt ?? NSNull(),
            "observed_gap_seconds": observedGap,
            "ownership_failure": ownershipFailure ?? NSNull(),
        ]
    }

    func stop() {
        lock.lock()
        guard !stopped else { lock.unlock(); return }
        stopped = true
        let source = timer
        timer = nil
        lock.unlock()
        source?.cancel()
    }

    deinit { stop() }

    private func checkHeartbeat() {
        let now = monotonicSeconds()
        let refreshFailure = refreshOwnership()
        lock.lock()
        guard !stopped, firedAt == nil else { lock.unlock(); return }
        let gap = now - lastHeartbeat
        observedGap = max(observedGap, gap)
        if let refreshFailure {
            ownershipFailure = refreshFailure
            firedAt = now
            lock.unlock()
            _ = kill(-pgid, SIGTERM)
            queue.asyncAfter(deadline: .now() + .milliseconds(250)) { [pgid] in
                _ = kill(-pgid, SIGKILL)
                self.emergencyCleanup()
            }
            return
        }
        guard gap > heartbeatLimit else { lock.unlock(); return }
        firedAt = now
        lock.unlock()

        // The watchdog is deliberately independent from the main sampler.
        // TERM is immediate; KILL follows on the watchdog queue after a short
        // bounded grace even if the sampling thread never resumes.
        _ = kill(-pgid, SIGTERM)
        queue.asyncAfter(deadline: .now() + .milliseconds(250)) { [pgid] in
            _ = kill(-pgid, SIGKILL)
            self.emergencyCleanup()
        }
    }
}

/// RAII ownership for a spawned process group plus every descendant identity
/// observed while it was attached to the direct child. `deinit` performs a
/// best-effort emergency reap; the normal path must call `finish()` and record
/// its exact result in the command report.
final class ProcessGroupCleanupLease {
    let childPID: pid_t
    let pgid: pid_t
    private var identities: [pid_t: StableProcessIdentity] = [:]
    private var topologyByPID: [pid_t: ProcessTopology] = [:]
    private var detachedPIDs: Set<pid_t> = []
    private var finished = false
    private let lock = NSLock()

    init(childPID: pid_t, pgid: pid_t) throws {
        self.childPID = childPID
        self.pgid = pgid
        try record(stableProcessIdentityChecked(childPID))
    }

    func record(_ identity: StableProcessIdentity) throws {
        let topology = try processTopologyChecked(identity.pid)
        lock.lock()
        defer { lock.unlock() }
        if let previous = identities[identity.pid], !sameProcessInstance(previous, identity) {
            throw NSError(domain: "cal02.process", code: 2, userInfo: [NSLocalizedDescriptionKey: "pid \(identity.pid) changed identity during supervision"])
        }
        // Preserve the latest executable path after an owned exec transition.
        identities[identity.pid] = identity
        topologyByPID[identity.pid] = topology
        if identity.pid != childPID, topology.processGroupID != pgid {
            detachedPIDs.insert(identity.pid)
        }
    }

    func record(_ values: [StableProcessIdentity]) throws {
        for value in values { try record(value) }
    }

    func snapshotIdentities() -> [StableProcessIdentity] {
        lock.lock()
        defer { lock.unlock() }
        return identities.values.sorted { $0.pid < $1.pid }
    }

    /// Re-resolve every identity already proven to belong to this command.
    /// This closes the common setsid/reparent escape: once a descendant has
    /// been observed, watchdog and sampler refreshes retain it even after it
    /// leaves both the original process group and the direct-child ancestry.
    func refreshTrackedIdentities() throws {
        let snapshot = snapshotIdentities()
        for expected in snapshot {
            guard let current = try stableTrackedProcessIdentityIfAlive(expected.pid) else { continue }
            guard sameProcessInstance(current, expected) else {
                throw NSError(domain: "cal02.process", code: 2, userInfo: [NSLocalizedDescriptionKey: "pid \(expected.pid) changed identity during detached-descendant refresh"])
            }
            try record(current)
        }
    }

    func detachedIdentityPIDs() -> Set<pid_t> {
        lock.lock()
        defer { lock.unlock() }
        return detachedPIDs
    }

    func liveTrackedDescendantsChecked() throws -> [[String: Any]] {
        let snapshot = snapshotIdentities().filter { $0.pid != childPID }
        var rows: [[String: Any]] = []
        for expected in snapshot {
            guard let current = try stableTrackedProcessIdentityIfAlive(expected.pid) else { continue }
            guard sameProcessInstance(current, expected) else {
                throw NSError(domain: "cal02.process", code: 2, userInfo: [NSLocalizedDescriptionKey: "pid \(expected.pid) changed identity during live-descendant proof"])
            }
            let topology = try processTopologyChecked(expected.pid)
            rows.append([
                "pid": Int(expected.pid),
                "path": current.executablePath,
                "parent_pid": Int(topology.parentPID),
                "process_group_id": Int(topology.processGroupID),
                "session_id": Int(topology.sessionID),
                "detached_from_owned_group": topology.processGroupID != pgid,
            ])
        }
        return rows.sorted { ($0["pid"] as? Int ?? 0) < ($1["pid"] as? Int ?? 0) }
    }

    func finish() -> CleanupResult {
        lock.lock()
        guard !finished else {
            lock.unlock()
            return CleanupResult(chronology: [], allTrackedProcessesAbsent: true, identityFailures: [])
        }
        finished = true
        lock.unlock()
        return reapOwnedProcesses()
    }

    func emergencyTerminateTrackedIdentities() {
        for identity in snapshotIdentities() {
            guard let current = try? stableTrackedProcessIdentityIfAlive(identity.pid), sameProcessInstance(current, identity) else { continue }
            _ = kill(identity.pid, SIGKILL)
        }
    }

    deinit {
        lock.lock()
        let needsCleanup = !finished
        finished = true
        lock.unlock()
        if needsCleanup { _ = reapOwnedProcesses() }
    }

    private func reapOwnedProcesses() -> CleanupResult {
        var chronology = terminateGroup(pgid: pgid)
        var failures: [String] = []
        var remaining: [StableProcessIdentity] = []

        for identity in snapshotIdentities() {
            do {
                guard let current = try stableTrackedProcessIdentityIfAlive(identity.pid) else { continue }
                guard sameProcessInstance(current, identity) else {
                    failures.append("pid \(identity.pid) identity changed before detached-descendant cleanup")
                    continue
                }
                remaining.append(identity)
                _ = kill(identity.pid, SIGTERM)
                chronology.append(["event": "tracked_identity_TERM", "pid": Int(identity.pid), "path": identity.executablePath, "at": wallStamp()])
            } catch {
                failures.append(error.localizedDescription)
            }
        }
        let termDeadline = monotonicSeconds() + 0.25
        while monotonicSeconds() < termDeadline {
            if remaining.allSatisfy({ (try? stableTrackedProcessIdentityIfAlive($0.pid)) == nil }) { break }
            usleep(10_000)
        }
        for identity in remaining {
            do {
                guard let current = try stableTrackedProcessIdentityIfAlive(identity.pid) else { continue }
                guard sameProcessInstance(current, identity) else {
                    failures.append("pid \(identity.pid) identity changed before SIGKILL")
                    continue
                }
                _ = kill(identity.pid, SIGKILL)
                chronology.append(["event": "tracked_identity_KILL", "pid": Int(identity.pid), "path": identity.executablePath, "at": wallStamp()])
            } catch {
                failures.append(error.localizedDescription)
            }
        }
        let killDeadline = monotonicSeconds() + 0.35
        while monotonicSeconds() < killDeadline {
            if remaining.allSatisfy({ (try? stableTrackedProcessIdentityIfAlive($0.pid)) == nil }) { break }
            usleep(10_000)
        }
        var allAbsent = true
        for identity in snapshotIdentities() {
            do {
                if let current = try stableTrackedProcessIdentityIfAlive(identity.pid) {
                    allAbsent = false
                    if !sameProcessInstance(current, identity) { failures.append("pid \(identity.pid) was reused before final absence proof") }
                    else { failures.append("owned process identity \(identity.pid) remained alive after cleanup") }
                }
            } catch {
                allAbsent = false
                failures.append(error.localizedDescription)
            }
        }
        chronology.append(["event": "tracked_identity_final_absence", "all_absent": allAbsent, "at": wallStamp()])
        return CleanupResult(chronology: chronology, allTrackedProcessesAbsent: allAbsent, identityFailures: failures)
    }
}
