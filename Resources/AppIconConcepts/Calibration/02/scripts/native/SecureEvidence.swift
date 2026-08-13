import Darwin
import Foundation

private let secureEvidenceErrorDomain = "cal02.secure-evidence"

private func securePOSIXError(_ operation: String, _ path: String, _ code: Int32 = errno) -> NSError {
    NSError(
        domain: NSPOSIXErrorDomain,
        code: Int(code),
        userInfo: [NSLocalizedDescriptionKey: "\(operation) failed for \(path): \(String(cString: strerror(code)))"]
    )
}

/// Descriptor-rooted, symlink-rejecting access to the repository evidence tree.
///
/// Every path component below `rootPath` is opened with `O_NOFOLLOW`; creation
/// uses `mkdirat`/`openat` and every durable mutation fsyncs both the file and
/// its containing directory. The caller cannot redirect an evidence write by
/// replacing a checked pathname with a symlink between validation and use.
final class SecureEvidenceRoot {
    let rootPath: String
    private let rootFD: Int32

    init(rootPath: String) throws {
        var resolved = [CChar](repeating: 0, count: Int(PATH_MAX))
        guard realpath(rootPath, &resolved) != nil else {
            throw securePOSIXError("realpath", rootPath)
        }
        self.rootPath = String(cString: resolved)
        rootFD = open(self.rootPath, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard rootFD >= 0 else { throw securePOSIXError("open root directory", self.rootPath) }
    }

    deinit { close(rootFD) }

    func relativePath(forAbsolutePath path: String) throws -> String {
        guard path.hasPrefix("/") else {
            throw NSError(domain: secureEvidenceErrorDomain, code: 1, userInfo: [NSLocalizedDescriptionKey: "evidence path is not absolute: \(path)"])
        }
        let standardized = URL(fileURLWithPath: path).standardizedFileURL.path
        guard standardized.hasPrefix(rootPath + "/") else {
            throw NSError(domain: secureEvidenceErrorDomain, code: 1, userInfo: [NSLocalizedDescriptionKey: "evidence path escapes reviewed root: \(path)"])
        }
        let relative = String(standardized.dropFirst(rootPath.count + 1))
        try validate(relative: relative)
        return relative
    }

    func ensureDirectory(absolutePath path: String) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let components = pathComponents(relative)
        var current = try duplicateRoot()
        defer { close(current) }
        for component in components {
            if mkdirat(current, component, S_IRWXU) != 0 && errno != EEXIST {
                throw securePOSIXError("mkdirat", component)
            }
            let next = openat(current, component, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
            guard next >= 0 else { throw securePOSIXError("openat directory", component) }
            if fsync(current) != 0 {
                let saved = errno
                close(next)
                throw securePOSIXError("fsync parent directory", component, saved)
            }
            close(current)
            current = next
        }
        if fsync(current) != 0 { throw securePOSIXError("fsync directory", path) }
    }

    func createExclusiveDirectory(absolutePath path: String) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: true)
        defer { close(parentFD) }
        guard mkdirat(parentFD, leaf, S_IRWXU) == 0 else {
            throw securePOSIXError("exclusive mkdirat", path)
        }
        let childFD = openat(parentFD, leaf, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard childFD >= 0 else { throw securePOSIXError("openat new directory", path) }
        defer { close(childFD) }
        if fsync(childFD) != 0 { throw securePOSIXError("fsync new directory", path) }
        if fsync(parentFD) != 0 { throw securePOSIXError("fsync parent directory", path) }
    }

    func createExclusiveFile(absolutePath path: String, data: Data = Data(), mode: mode_t = S_IRUSR | S_IWUSR) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: true)
        defer { close(parentFD) }
        let fd = openat(parentFD, leaf, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, mode)
        guard fd >= 0 else { throw securePOSIXError("exclusive openat", path) }
        var fileOpen = true
        do {
            try writeAll(data, to: fd, label: path)
            if fsync(fd) != 0 { throw securePOSIXError("fsync file", path) }
            if close(fd) != 0 { throw securePOSIXError("close file", path) }
            fileOpen = false
            if fsync(parentFD) != 0 { throw securePOSIXError("fsync parent directory", path) }
        } catch {
            if fileOpen { close(fd) }
            throw error
        }
    }

    /// Returns an O_EXCL descriptor opened relative to a no-follow directory
    /// chain. The caller owns and must close the descriptor.
    func createExclusiveWritableDescriptor(absolutePath path: String, mode: mode_t = S_IRUSR | S_IWUSR) throws -> Int32 {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: true)
        defer { close(parentFD) }
        let fd = openat(parentFD, leaf, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, mode)
        guard fd >= 0 else { throw securePOSIXError("exclusive descriptor openat", path) }
        if fsync(parentFD) != 0 {
            let saved = errno
            close(fd)
            throw securePOSIXError("fsync descriptor parent", path, saved)
        }
        return fd
    }

    func synchronizeExistingFile(absolutePath path: String) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: false)
        defer { close(parentFD) }
        let fd = openat(parentFD, leaf, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)
        guard fd >= 0 else { throw securePOSIXError("synchronize openat", path) }
        defer { close(fd) }
        if fsync(fd) != 0 { throw securePOSIXError("fsync existing file", path) }
        if fsync(parentFD) != 0 { throw securePOSIXError("fsync existing parent", path) }
    }

    func readExistingFile(absolutePath path: String, maximumBytes: Int = 512 * 1024 * 1024) throws -> Data {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: false)
        defer { close(parentFD) }
        let fd = openat(parentFD, leaf, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)
        guard fd >= 0 else { throw securePOSIXError("read openat", path) }
        defer { close(fd) }
        var statBuffer = stat()
        guard fstat(fd, &statBuffer) == 0 else { throw securePOSIXError("fstat", path) }
        guard (statBuffer.st_mode & S_IFMT) == S_IFREG else {
            throw NSError(domain: secureEvidenceErrorDomain, code: 3, userInfo: [NSLocalizedDescriptionKey: "evidence input is not a regular file: \(path)"])
        }
        guard statBuffer.st_size >= 0, statBuffer.st_size <= maximumBytes else {
            throw NSError(domain: secureEvidenceErrorDomain, code: 3, userInfo: [NSLocalizedDescriptionKey: "evidence input exceeds size limit: \(path)"])
        }
        var output = Data()
        output.reserveCapacity(Int(statBuffer.st_size))
        var buffer = [UInt8](repeating: 0, count: 64 * 1024)
        while true {
            let count = Darwin.read(fd, &buffer, buffer.count)
            if count < 0 {
                if errno == EINTR { continue }
                throw securePOSIXError("read", path)
            }
            if count == 0 { break }
            output.append(contentsOf: buffer.prefix(count))
            guard output.count <= maximumBytes else {
                throw NSError(domain: secureEvidenceErrorDomain, code: 3, userInfo: [NSLocalizedDescriptionKey: "evidence input grew beyond size limit: \(path)"])
            }
        }
        return output
    }

    func appendExistingFile(absolutePath path: String, data: Data) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: false)
        defer { close(parentFD) }
        let fd = openat(parentFD, leaf, O_WRONLY | O_APPEND | O_CLOEXEC | O_NOFOLLOW)
        guard fd >= 0 else { throw securePOSIXError("append openat", path) }
        defer { close(fd) }
        try writeAll(data, to: fd, label: path)
        if fsync(fd) != 0 { throw securePOSIXError("fsync appended file", path) }
        if fsync(parentFD) != 0 { throw securePOSIXError("fsync append parent", path) }
    }

    func replaceFileDurably(absolutePath path: String, data: Data, mode: mode_t = S_IRUSR | S_IWUSR) throws {
        let relative = try relativePath(forAbsolutePath: path)
        let (parentFD, leaf) = try openParent(relative: relative, createDirectories: true)
        defer { close(parentFD) }
        let temporary = ".\(leaf).tmp.\(getpid()).\(UUID().uuidString)"
        let fd = openat(parentFD, temporary, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, mode)
        guard fd >= 0 else { throw securePOSIXError("temporary openat", path) }
        var fileOpen = true
        do {
            try writeAll(data, to: fd, label: path)
            if fsync(fd) != 0 { throw securePOSIXError("fsync temporary file", path) }
            if close(fd) != 0 { throw securePOSIXError("close temporary file", path) }
            fileOpen = false
            guard renameat(parentFD, temporary, parentFD, leaf) == 0 else {
                throw securePOSIXError("renameat durable replacement", path)
            }
            if fsync(parentFD) != 0 { throw securePOSIXError("fsync replacement parent", path) }
        } catch {
            if fileOpen { close(fd) }
            unlinkat(parentFD, temporary, 0)
            throw error
        }
    }

    private func duplicateRoot() throws -> Int32 {
        let fd = fcntl(rootFD, F_DUPFD_CLOEXEC, 0)
        guard fd >= 0 else { throw securePOSIXError("duplicate root descriptor", rootPath) }
        return fd
    }

    private func validate(relative: String) throws {
        let components = pathComponents(relative)
        guard !components.isEmpty,
              !relative.hasPrefix("/"),
              !components.contains("."),
              !components.contains("..") else {
            throw NSError(domain: secureEvidenceErrorDomain, code: 1, userInfo: [NSLocalizedDescriptionKey: "invalid descriptor-rooted relative path: \(relative)"])
        }
    }

    private func pathComponents(_ relative: String) -> [String] {
        relative.split(separator: "/", omittingEmptySubsequences: true).map(String.init)
    }

    private func openParent(relative: String, createDirectories: Bool) throws -> (Int32, String) {
        try validate(relative: relative)
        var components = pathComponents(relative)
        let leaf = components.removeLast()
        var current = try duplicateRoot()
        do {
            for component in components {
                if createDirectories, mkdirat(current, component, S_IRWXU) != 0, errno != EEXIST {
                    throw securePOSIXError("mkdirat", component)
                }
                let next = openat(current, component, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
                guard next >= 0 else { throw securePOSIXError("openat parent component", component) }
                if createDirectories, fsync(current) != 0 {
                    let saved = errno
                    close(next)
                    throw securePOSIXError("fsync created parent component", component, saved)
                }
                close(current)
                current = next
            }
            return (current, leaf)
        } catch {
            close(current)
            throw error
        }
    }

    private func writeAll(_ data: Data, to fd: Int32, label: String) throws {
        try data.withUnsafeBytes { raw in
            guard let base = raw.baseAddress else { return }
            var offset = 0
            while offset < raw.count {
                let count = Darwin.write(fd, base.advanced(by: offset), raw.count - offset)
                if count < 0 {
                    if errno == EINTR { continue }
                    throw securePOSIXError("write", label)
                }
                guard count > 0 else {
                    throw NSError(domain: secureEvidenceErrorDomain, code: 2, userInfo: [NSLocalizedDescriptionKey: "zero-byte write for \(label)"])
                }
                offset += count
            }
        }
    }
}
