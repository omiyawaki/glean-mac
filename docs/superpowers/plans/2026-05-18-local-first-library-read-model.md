# Local-First Library Read Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the All Papers list render from a durable local snapshot before any server fetch.

**Architecture:** This slice adds cache hooks to `IntakeStore` and wires the library store to a JSON snapshot in Application Support. The server refresh remains in place, but cached data can populate the list immediately and survive server outages.

**Tech Stack:** Swift 6.2, SwiftUI Observation, XCTest, JSONEncoder/JSONDecoder, FileManager.

---

## Scope

This plan implements the first slice of `docs/superpowers/specs/2026-05-18-local-first-library-sync-design.md`: local durable library state and first-render performance. Offline add, offline PDF attach, and server sync protocol remain in scope for the overall feature, but they need separate plans because they introduce a durable operation log and server contract changes.

## File Structure

- Create `Sources/GleanMac/LibrarySnapshotCache.swift`.
  - Owns the Application Support cache path.
  - Loads and saves `LibraryResponse` as JSON.
  - Treats a missing file as an empty cache, not an error.
- Modify `Sources/GleanMac/IntakeStore.swift`.
  - Adds optional `loadCachedResponse` and `saveResponse` closures.
  - Applies cached data before network fetch on first load.
  - Keeps cached data visible if the network fetch fails.
  - Saves fresh server responses after successful fetches.
- Modify `Sources/GleanMac/Models.swift`.
  - Adds `Sendable` conformance to library response models if Swift requires it.
- Modify `Tests/GleanMacTests/IntakeStoreTests.swift`.
  - Verifies cached data appears when the first network fetch fails.
  - Verifies successful network fetches save the response.
- Create `Tests/GleanMacTests/LibrarySnapshotCacheTests.swift`.
  - Verifies save/load round trip.
  - Verifies a missing cache file returns nil.
  - Verifies corrupt cache data throws.

## Task 1: Add Cache Hooks To IntakeStore

**Files:**
- Modify: `Sources/GleanMac/IntakeStore.swift`
- Modify: `Tests/GleanMacTests/IntakeStoreTests.swift`

- [ ] **Step 1: Write the failing test for cached first load**

Add this test to `Tests/GleanMacTests/IntakeStoreTests.swift`:

```swift
@MainActor
func testInitialLoadUsesCachedResponseWhenNetworkFails() async {
    MockURLProtocol.requestHandler = { _ in
        let response = HTTPURLResponse(
            url: URL(string: "http://test.local/api/backlog")!,
            statusCode: 503,
            httpVersion: nil,
            headerFields: nil
        )!
        return (response, Data())
    }

    let cached = BacklogResponse(count: 1, entries: [
        BacklogEntry(
            citekey: "Cached2026Paper",
            doi: "10.1000/cached",
            title: "Cached paper",
            addedAt: Date(timeIntervalSince1970: 0),
            lastAttemptAt: nil,
            tried: []
        )
    ])
    let store = makeBacklogStore(loadCachedResponse: { cached })

    await store.load()

    XCTAssertTrue(store.hasLoadedOnce)
    XCTAssertEqual(store.count, 1)
    XCTAssertEqual(store.entries.map(\.citekey), ["Cached2026Paper"])
    XCTAssertEqual(store.lastError, "HTTP 503")
    XCTAssertFalse(store.isLoading)
}
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```bash
swift test --filter IntakeStoreTests/testInitialLoadUsesCachedResponseWhenNetworkFails
```

Expected result: compilation fails because `IntakeStore` and `makeBacklogStore`
do not accept `loadCachedResponse`.

- [ ] **Step 3: Write the failing test for saving successful responses**

Add this test to `Tests/GleanMacTests/IntakeStoreTests.swift`:

```swift
@MainActor
func testSuccessfulLoadSavesResponse() async {
    MockURLProtocol.requestHandler = { request in
        let body = """
        {"count":1,"entries":[{
          "added_at":"2026-04-25T08:00:00Z",
          "citekey":"Fresh2026Paper",
          "doi":"10.1000/fresh",
          "last_attempt_at":null,
          "title":"Fresh paper",
          "tried":[]
        }]}
        """
        return Self.ok(request: request, body: body)
    }

    var saved: BacklogResponse?
    let store = makeBacklogStore(saveResponse: { saved = $0 })

    await store.load()

    XCTAssertEqual(saved?.count, 1)
    XCTAssertEqual(saved?.entries.map(\.citekey), ["Fresh2026Paper"])
}
```

- [ ] **Step 4: Run the saving test to verify it fails**

Run:

```bash
swift test --filter IntakeStoreTests/testSuccessfulLoadSavesResponse
```

Expected result: compilation fails because `IntakeStore` and `makeBacklogStore`
do not accept `saveResponse`.

- [ ] **Step 5: Implement minimal cache hooks**

Update the `IntakeStore` initializer with optional closures:

```swift
private let loadCachedResponse: (() async throws -> Response?)?
private let saveResponse: ((Response) async throws -> Void)?

init(endpoint: URL,
     timeoutInterval: TimeInterval = 8,
     minSpinnerDuration: Duration = .milliseconds(700),
     loadCachedResponse: (() async throws -> Response?)? = nil,
     saveResponse: ((Response) async throws -> Void)? = nil,
     extract: @escaping (Response) -> (Int, [Entry])) {
    self.endpoint = endpoint
    self.timeoutInterval = timeoutInterval
    self.minSpinnerDuration = minSpinnerDuration
    self.loadCachedResponse = loadCachedResponse
    self.saveResponse = saveResponse
    self.extract = extract
}
```

Add a helper that applies decoded payloads:

```swift
private func apply(_ payload: Response, animated: Bool) {
    let (newCount, newEntries) = extract(payload)
    let filteredEntries = newEntries.filter {
        !optimisticallyRemovedIDs.contains($0.id)
    }
    let hiddenCount = newEntries.count - filteredEntries.count
    let update = {
        self.entries = filteredEntries
        self.count = max(0, newCount - hiddenCount)
        self.hasLoadedOnce = true
        self.lastRefreshedAt = Date()
    }
    if animated {
        withAnimation(.smooth) { update() }
    } else {
        update()
    }
}
```

At the start of `load(silent:)`, before `URLSession.shared.data(for:)`, load
cache only when `hasLoadedOnce` is false:

```swift
if !hasLoadedOnce, let loadCachedResponse {
    do {
        if let cached = try await loadCachedResponse() {
            apply(cached, animated: false)
        }
    } catch {
        log.warning("cache load failed url=\(self.endpoint.absoluteString, privacy: .public) error=\(error.localizedDescription, privacy: .public)")
    }
}
```

After decoding a successful network response, call `apply(payload, animated:
true)`, clear `lastError`, and save:

```swift
apply(payload, animated: true)
lastError = nil
try? await saveResponse?(payload)
```

- [ ] **Step 6: Update the test factory**

Change `makeBacklogStore` to accept closures:

```swift
@MainActor
private func makeBacklogStore(
    loadCachedResponse: (() async throws -> BacklogResponse?)? = nil,
    saveResponse: ((BacklogResponse) async throws -> Void)? = nil
) -> IntakeStore<BacklogEntry, BacklogResponse> {
    IntakeStore(
        endpoint: URL(string: "http://test.local/api/backlog")!,
        timeoutInterval: 2,
        minSpinnerDuration: .milliseconds(0),
        loadCachedResponse: loadCachedResponse,
        saveResponse: saveResponse,
        extract: { ($0.count, $0.entries) }
    )
}
```

- [ ] **Step 7: Run focused tests**

Run:

```bash
swift test --filter IntakeStoreTests
```

Expected result: all `IntakeStoreTests` pass.

- [ ] **Step 8: Commit**

Run:

```bash
git add Sources/GleanMac/IntakeStore.swift Tests/GleanMacTests/IntakeStoreTests.swift
git commit -m "add intake store cache hooks"
```

## Task 2: Add Library Snapshot Cache

**Files:**
- Create: `Sources/GleanMac/LibrarySnapshotCache.swift`
- Create: `Tests/GleanMacTests/LibrarySnapshotCacheTests.swift`
- Modify: `Sources/GleanMac/Models.swift`

- [ ] **Step 1: Write the failing cache round-trip test**

Create `Tests/GleanMacTests/LibrarySnapshotCacheTests.swift`:

```swift
import XCTest
@testable import GleanMac

final class LibrarySnapshotCacheTests: XCTestCase {
    func testSaveThenLoadRoundTripsLibraryResponse() async throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let cache = LibrarySnapshotCache(
            url: directory.appendingPathComponent("library.json")
        )
        let response = LibraryResponse(count: 1, entries: [
            LibraryEntry(
                citekey: "Abdi2026Hrrrcast",
                title: "HRRRCast",
                year: 2026,
                doi: "10.1175/test",
                authors: [LibraryAuthor(family: "Abdi", given: "Daniel")]
            )
        ])

        try await cache.save(response)
        let loaded = try await cache.load()

        XCTAssertEqual(loaded?.count, 1)
        XCTAssertEqual(loaded?.entries.first?.citekey, "Abdi2026Hrrrcast")
        XCTAssertEqual(loaded?.entries.first?.authors.first?.family, "Abdi")
    }
}
```

- [ ] **Step 2: Run the round-trip test to verify it fails**

Run:

```bash
swift test --filter LibrarySnapshotCacheTests/testSaveThenLoadRoundTripsLibraryResponse
```

Expected result: compilation fails because `LibrarySnapshotCache` does not
exist.

- [ ] **Step 3: Write missing and corrupt file tests**

Add these tests:

```swift
func testLoadMissingSnapshotReturnsNil() async throws {
    let url = FileManager.default.temporaryDirectory
        .appendingPathComponent(UUID().uuidString)
        .appendingPathComponent("missing.json")
    let cache = LibrarySnapshotCache(url: url)

    let loaded = try await cache.load()

    XCTAssertNil(loaded)
}

func testLoadCorruptSnapshotThrows() async throws {
    let directory = FileManager.default.temporaryDirectory
        .appendingPathComponent(UUID().uuidString, isDirectory: true)
    try FileManager.default.createDirectory(
        at: directory,
        withIntermediateDirectories: true
    )
    let url = directory.appendingPathComponent("library.json")
    try Data("not json".utf8).write(to: url)
    let cache = LibrarySnapshotCache(url: url)

    do {
        _ = try await cache.load()
        XCTFail("Expected corrupt snapshot load to throw")
    } catch {
        XCTAssertTrue(error is DecodingError)
    }
}
```

- [ ] **Step 4: Run the cache tests to verify they fail**

Run:

```bash
swift test --filter LibrarySnapshotCacheTests
```

Expected result: compilation fails because `LibrarySnapshotCache` does not
exist.

- [ ] **Step 5: Implement the snapshot cache**

Create `Sources/GleanMac/LibrarySnapshotCache.swift`:

```swift
import Foundation

struct LibrarySnapshotCache {
    let url: URL

    static var `default`: LibrarySnapshotCache {
        let base = FileManager.default.urls(
            for: .applicationSupportDirectory,
            in: .userDomainMask
        ).first ?? FileManager.default.homeDirectoryForCurrentUser
        return LibrarySnapshotCache(
            url: base
                .appendingPathComponent("Glean", isDirectory: true)
                .appendingPathComponent("LibrarySnapshot.json")
        )
    }

    func load() async throws -> LibraryResponse? {
        guard FileManager.default.fileExists(atPath: url.path) else { return nil }
        let data = try Data(contentsOf: url)
        return try JSONDecoder().decode(LibraryResponse.self, from: data)
    }

    func save(_ response: LibraryResponse) async throws {
        let directory = url.deletingLastPathComponent()
        try FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true
        )
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try encoder.encode(response)
        try data.write(to: url, options: [.atomic])
    }
}
```

- [ ] **Step 6: Add explicit Sendable conformance if needed**

If Swift concurrency reports missing conformance, change the library models in
`Sources/GleanMac/Models.swift`:

```swift
struct LibraryAuthor: Codable, Hashable, Sendable { ... }
struct LibraryEntry: Codable, Identifiable, Hashable, Sendable { ... }
struct LibraryResponse: Codable, Sendable { ... }
```

- [ ] **Step 7: Run cache tests**

Run:

```bash
swift test --filter LibrarySnapshotCacheTests
```

Expected result: all `LibrarySnapshotCacheTests` pass.

- [ ] **Step 8: Commit**

Run:

```bash
git add Sources/GleanMac/LibrarySnapshotCache.swift Tests/GleanMacTests/LibrarySnapshotCacheTests.swift Sources/GleanMac/Models.swift
git commit -m "add library snapshot cache"
```

## Task 3: Wire Library Store To Snapshot Cache

**Files:**
- Modify: `Sources/GleanMac/IntakeStore.swift`
- Modify: `Tests/GleanMacTests/IntakeStoreTests.swift`

- [ ] **Step 1: Write the failing factory test**

Add this test to `Tests/GleanMacTests/IntakeStoreTests.swift`:

```swift
@MainActor
func testLibraryFactoryLoadsCachedSnapshotBeforeNetworkFailure() async throws {
    MockURLProtocol.requestHandler = { request in
        let response = HTTPURLResponse(
            url: request.url!,
            statusCode: 503,
            httpVersion: nil,
            headerFields: nil
        )!
        return (response, Data())
    }
    let directory = FileManager.default.temporaryDirectory
        .appendingPathComponent(UUID().uuidString, isDirectory: true)
    let cache = LibrarySnapshotCache(
        url: directory.appendingPathComponent("library.json")
    )
    try await cache.save(LibraryResponse(count: 1, entries: [
        LibraryEntry(
            citekey: "Cached2026Library",
            title: "Cached library paper",
            year: 2026,
            doi: nil,
            authors: []
        )
    ]))

    let store = Stores.library(snapshotCache: cache)

    await store.load()

    XCTAssertTrue(store.hasLoadedOnce)
    XCTAssertEqual(store.entries.map(\.citekey), ["Cached2026Library"])
    XCTAssertEqual(store.lastError, "HTTP 503")
}
```

- [ ] **Step 2: Run the factory test to verify it fails**

Run:

```bash
swift test --filter IntakeStoreTests/testLibraryFactoryLoadsCachedSnapshotBeforeNetworkFailure
```

Expected result: compilation fails because `Stores.library(snapshotCache:)` does
not exist.

- [ ] **Step 3: Implement the factory overload**

Update `Stores.library`:

```swift
static func library(
    snapshotCache: LibrarySnapshotCache = .default
) -> IntakeStore<LibraryEntry, LibraryResponse> {
    IntakeStore(
        endpoint: libraryBase.appendingPathComponent("/api/papers"),
        timeoutInterval: 15,
        minSpinnerDuration: .milliseconds(0),
        loadCachedResponse: { try await snapshotCache.load() },
        saveResponse: { try await snapshotCache.save($0) },
        extract: { ($0.count, $0.entries) }
    )
}
```

- [ ] **Step 4: Run focused tests**

Run:

```bash
swift test --filter IntakeStoreTests/testLibraryFactoryLoadsCachedSnapshotBeforeNetworkFailure
swift test --filter IntakeStoreTests
```

Expected result: both commands pass.

- [ ] **Step 5: Commit**

Run:

```bash
git add Sources/GleanMac/IntakeStore.swift Tests/GleanMacTests/IntakeStoreTests.swift
git commit -m "load library from local snapshot"
```

## Task 4: Verify The Slice

**Files:**
- Modify only if verification exposes a defect.

- [ ] **Step 1: Run full tests**

Run:

```bash
swift test
```

Expected result: all tests pass.

- [ ] **Step 2: Build the installed app**

Run:

```bash
./build-app.sh
```

Expected result: `~/Applications/Glean.app` is rebuilt.

- [ ] **Step 3: Check git state**

Run:

```bash
git status --short --branch
```

Expected result: only intentional tracked changes or a clean tree.

- [ ] **Step 4: Commit any verification fixes**

If a verification fix was needed, commit only the intentional files:

```bash
git add <intentional-files>
git commit -m "fix local library snapshot verification"
```
