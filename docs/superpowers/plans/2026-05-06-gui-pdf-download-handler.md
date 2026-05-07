# GUI PDF Download Handler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development when subagents are available, or use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax such as `- [ ]` for tracking.

**Goal:** Build the first GUI handler slice that lets the backlog WebView download PDFs and immediately pass completed files to the existing attach/upload flow.

**Architecture:** Keep WebKit-specific download lifecycle handling inside `WebViewer.Coordinator`, and keep deterministic filename/MIME rules in `WebPDFDownloadPolicy` so they can be unit-tested without launching WebKit. `BacklogDetailView` owns user-facing upload/failure feedback by passing callbacks into `WebViewer`.

**Tech Stack:** Swift 6.2, SwiftUI, AppKit, WebKit `WKWebView`/`WKDownloadDelegate`, XCTest.

---

### Task 1: Tighten Download Policy Tests

**Files:**
- Modify: `Tests/GleanMacTests/WebPDFDownloadPolicyTests.swift`
- Modify: `Sources/GleanMac/WebPDFDownloadPolicy.swift`

- [x] **Step 1: Add tests for filename fallback, extension, and collision behavior**

Add these tests below the existing destination tests:

```swift
func testDestinationAppendsPDFExtensionToSuggestedFilename() {
    let downloads = URL(filePath: "/tmp/Downloads", directoryHint: .isDirectory)

    let destination = WebPDFDownloadPolicy.destinationURL(
        suggestedFilename: "article",
        responseURL: URL(string: "https://example.com/download")!,
        downloadsDirectory: downloads,
        fileExists: { _ in false }
    )

    XCTAssertEqual(destination.path, "/tmp/Downloads/article.pdf")
}

func testDestinationFallsBackToDefaultFilenameWhenInputsAreEmpty() {
    let downloads = URL(filePath: "/tmp/Downloads", directoryHint: .isDirectory)

    let destination = WebPDFDownloadPolicy.destinationURL(
        suggestedFilename: "",
        responseURL: URL(string: "https://example.com/")!,
        downloadsDirectory: downloads,
        fileExists: { _ in false }
    )

    XCTAssertEqual(destination.path, "/tmp/Downloads/download.pdf")
}

func testDestinationFallsBackToDefaultFilenameWhenSuggestedFilenameIsWhitespace() {
    let downloads = URL(filePath: "/tmp/Downloads", directoryHint: .isDirectory)

    let destination = WebPDFDownloadPolicy.destinationURL(
        suggestedFilename: "   \n",
        responseURL: URL(string: "https://example.com/")!,
        downloadsDirectory: downloads,
        fileExists: { _ in false }
    )

    XCTAssertEqual(destination.path, "/tmp/Downloads/download.pdf")
}
```

- [x] **Step 2: Run policy tests and confirm expected state**

Run:

```bash
swift test --filter WebPDFDownloadPolicyTests
```

Expected: the existing implementation may pass both tests if fallback handling is already complete. If it fails, failures should point only at destination filename construction.

- [x] **Step 3: Implement the minimal policy fix if needed**

Keep `WebPDFDownloadPolicy.destinationURL(...)` responsible for:

```swift
let rawFilename = suggestedFilename?.nilIfEmpty
    ?? responseURL?.lastPathComponent.nilIfEmpty
    ?? "download.pdf"
let filename = rawFilename.lowercased().hasSuffix(".pdf")
    ? rawFilename
    : "\(rawFilename).pdf"
```

If whitespace-only names or root URL path components fail the new tests, change `nilIfEmpty` to trim whitespace and reject WebKit/Foundation's root path marker:

```swift
private extension String {
    var nilIfEmpty: String? {
        let trimmed = trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty || trimmed == "/" ? nil : trimmed
    }
}
```

- [x] **Step 4: Run policy tests again**

Run:

```bash
swift test --filter WebPDFDownloadPolicyTests
```

Expected: all `WebPDFDownloadPolicyTests` pass.

### Task 2: Implement WebKit PDF Download Lifecycle

**Files:**
- Modify: `Sources/GleanMac/WebViewer.swift`
- Test: compiler coverage through `swift test`

- [x] **Step 1: Add callbacks to `WebViewer`**

`WebViewer` should expose callbacks with defaults so existing call sites remain simple:

```swift
let url: URL?
var onPDFDownloaded: (URL) -> Void = { _ in }
var onDownloadFailed: (String) -> Void = { _ in }
```

- [x] **Step 2: Wire the coordinator as the navigation and download delegate**

`makeNSView(context:)` should assign:

```swift
let view = WKWebView(frame: .zero, configuration: config)
view.navigationDelegate = context.coordinator
```

`makeCoordinator()` should return:

```swift
func makeCoordinator() -> Coordinator {
    Coordinator(self)
}
```

`updateNSView(_:context:)` should keep the parent callbacks current:

```swift
context.coordinator.parent = self
```

- [x] **Step 3: Convert PDF navigations and responses into downloads**

Inside `Coordinator`, implement `WKNavigationDelegate` methods that call `.download` when WebKit marks an action as a download or when `WebPDFDownloadPolicy.isPDF(mimeType:url:)` sees a PDF response:

```swift
if navigationAction.shouldPerformDownload {
    decisionHandler(.download)
} else {
    decisionHandler(.allow)
}
```

```swift
let response = navigationResponse.response
if WebPDFDownloadPolicy.isPDF(mimeType: response.mimeType, url: response.url) {
    decisionHandler(.download)
} else {
    decisionHandler(.allow)
}
```

- [x] **Step 4: Track download destinations and report success/failure**

Store destinations by `ObjectIdentifier(download)`, choose a collision-safe destination through `WebPDFDownloadPolicy.destinationURL(...)`, and invoke:

```swift
parent.onPDFDownloaded(destination)
```

on success. On failure, remove the tracked destination and invoke:

```swift
parent.onDownloadFailed(error.localizedDescription)
```

- [x] **Step 5: Compile through tests**

Run:

```bash
swift test --filter WebPDFDownloadPolicyTests
```

Expected: compilation succeeds and policy tests pass. Any WebKit delegate signature mismatch must be fixed here.

### Task 3: Connect Downloads To Backlog Upload UI

**Files:**
- Modify: `Sources/GleanMac/BacklogDetailView.swift`
- Modify: `Sources/GleanMac/ContentView.swift`
- Existing dependency: `Sources/GleanMac/UploadStore.swift`

- [x] **Step 1: Inject `UploadStore` into backlog detail**

`BacklogDetailView` should accept:

```swift
let uploads: UploadStore
```

and `ContentView.detail` should pass the existing shared store:

```swift
BacklogDetailView(
    entry: selectedBacklogEntry,
    uploads: uploadStore,
    inspectorPresented: $inspectorPresented
)
```

- [x] **Step 2: Upload completed downloads**

For DOI-backed backlog entries, construct `WebViewer` with:

```swift
WebViewer(url: url) { downloadedURL in
    Task {
        do {
            try await uploads.upload(downloadedURL)
        } catch {
            actionError = error.localizedDescription
            showError = true
        }
    }
} onDownloadFailed: { message in
    actionError = message
    showError = true
}
```

- [x] **Step 3: Surface failures in a SwiftUI alert**

Add local state:

```swift
@State private var actionError: String?
@State private var showError = false
```

and attach:

```swift
.alert("PDF handling failed",
       isPresented: $showError,
       presenting: actionError) { _ in
    Button("OK", role: .cancel) { }
} message: { message in
    Text(message)
}
```

- [x] **Step 4: Compile through tests**

Run:

```bash
swift test
```

Expected: all tests pass. If Swift 6 actor isolation complains about updating `@State` from async callbacks, wrap the state update in `await MainActor.run { ... }` inside the `Task`.

### Task 4: Verify App Build

**Files:**
- No source changes expected unless the compiler finds macOS app-only issues.

- [x] **Step 1: Build the package**

Run:

```bash
swift build
```

Expected: `Build complete!`

- [x] **Step 2: Run the focused tests one last time**

Run:

```bash
swift test --filter WebPDFDownloadPolicyTests
```

Expected: all download policy tests pass.

- [x] **Step 3: Inspect the final diff**

Run:

```bash
git diff -- Sources/GleanMac/WebViewer.swift Sources/GleanMac/BacklogDetailView.swift Sources/GleanMac/ContentView.swift Sources/GleanMac/WebPDFDownloadPolicy.swift Tests/GleanMacTests/WebPDFDownloadPolicyTests.swift docs/superpowers/plans/2026-05-06-gui-pdf-download-handler.md
```

Expected: diff is limited to the GUI handler slice, policy tests, and the implementation plan.

## Self-Review

- Spec coverage: this plan implements the first GUI handler slice from the broader backlog PDF automation spec: WebKit download handling, predictable PDF destination policy, attach/upload handoff, user-visible failure reporting, and deterministic unit coverage. It does not implement the later worker, ledger, procedure catalog, or automation status UI.
- Placeholder scan: no placeholders remain.
- Type consistency: callback names, `UploadStore`, `WebPDFDownloadPolicy`, and test names match the current codebase.
