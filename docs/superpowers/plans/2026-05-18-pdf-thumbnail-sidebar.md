# PDF Thumbnail Sidebar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Preview-like, right-side PDF page thumbnail sidebar that is visible by default, toggleable, draggable, click-navigable, and matched to PDF dark mode.

**Architecture:** Keep the feature app-local in Glean's PDF reader. Replace the current single-`PDFView` representable internals with an AppKit split container that owns one `PDFView` and one paired `PDFThumbnailView`, while `LibraryDetailView` owns the toolbar toggle state.

**Tech Stack:** Swift 6.2, SwiftUI, AppKit, PDFKit, XCTest.

---

## File Structure

- Modify `Sources/GleanMac/PDFViewer.swift`.
  - Add `PDFThumbnailSidebarConfiguration`.
  - Add `PDFThumbnailSplitView`, an `NSView` that contains an `NSSplitView`, `PDFView`, and `PDFThumbnailView`.
  - Update `PDFViewer` so `makeNSView` returns `PDFThumbnailSplitView`.
- Modify `Sources/GleanMac/LibraryDetailView.swift`.
  - Add thumbnail visibility state.
  - Add the native toolbar toggle.
  - Pass thumbnail visibility into `PDFViewer`.
- Create `Tests/GleanMacTests/PDFViewerTests.swift`.
  - Cover the sidebar configuration defaults.
  - Cover the split container pairing, default visibility, min and max width policy, and hide/show behavior.
- Run visual QA against the installed app because thumbnail appearance and divider behavior are rendered by AppKit/PDFKit.

## Task 1: Add Sidebar Configuration

**Files:**
- Create: `Tests/GleanMacTests/PDFViewerTests.swift`
- Modify: `Sources/GleanMac/PDFViewer.swift`

- [ ] **Step 1: Write the failing configuration tests**

Add this file:

```swift
import AppKit
import XCTest
@testable import GleanMac

final class PDFViewerTests: XCTestCase {

    func testThumbnailSidebarConfigurationUsesPreviewLikeDefaults() {
        let configuration = PDFThumbnailSidebarConfiguration.previewLike

        XCTAssertEqual(configuration.defaultWidth, 160)
        XCTAssertEqual(configuration.minimumWidth, 120)
        XCTAssertEqual(configuration.maximumWidth, 260)
        XCTAssertEqual(configuration.thumbnailSize, CGSize(width: 96, height: 128))
    }
}
```

- [ ] **Step 2: Run the focused test to verify it fails**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSidebarConfigurationUsesPreviewLikeDefaults
```

Expected: The build fails because `PDFThumbnailSidebarConfiguration` is not in scope.

- [ ] **Step 3: Add the minimal configuration type**

Add this near the top of `Sources/GleanMac/PDFViewer.swift`, after the imports:

```swift
struct PDFThumbnailSidebarConfiguration: Equatable {
    var defaultWidth: CGFloat
    var minimumWidth: CGFloat
    var maximumWidth: CGFloat
    var thumbnailSize: CGSize

    static let previewLike = PDFThumbnailSidebarConfiguration(
        defaultWidth: 160,
        minimumWidth: 120,
        maximumWidth: 260,
        thumbnailSize: CGSize(width: 96, height: 128)
    )
}
```

- [ ] **Step 4: Run the focused test to verify it passes**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSidebarConfigurationUsesPreviewLikeDefaults
```

Expected: The test passes.

- [ ] **Step 5: Commit**

Run:

```bash
git add Sources/GleanMac/PDFViewer.swift Tests/GleanMacTests/PDFViewerTests.swift
git commit -m "test: define pdf thumbnail sidebar defaults"
```

## Task 2: Add The Native Thumbnail Split View

**Files:**
- Modify: `Tests/GleanMacTests/PDFViewerTests.swift`
- Modify: `Sources/GleanMac/PDFViewer.swift`

- [ ] **Step 1: Write failing split-view tests**

Append these tests inside `PDFViewerTests`:

```swift
@MainActor
func testThumbnailSplitViewPairsThumbnailViewToMainPDFView() {
    let view = PDFThumbnailSplitView(configuration: .previewLike)

    XCTAssertIdentical(view.thumbnailView.pdfView, view.pdfView)
    XCTAssertFalse(view.thumbnailView.allowsDragging)
    XCTAssertFalse(view.thumbnailView.allowsMultipleSelection)
    XCTAssertEqual(view.thumbnailView.maximumNumberOfColumns, 1)
    XCTAssertEqual(view.thumbnailView.thumbnailSize, CGSize(width: 96, height: 128))
}

@MainActor
func testThumbnailSplitViewShowsSidebarByDefaultAndCanToggleIt() {
    let view = PDFThumbnailSplitView(configuration: .previewLike)

    XCTAssertTrue(view.isThumbnailSidebarVisible)
    XCTAssertFalse(view.thumbnailPane.isHidden)

    view.setThumbnailSidebarVisible(false)

    XCTAssertFalse(view.isThumbnailSidebarVisible)
    XCTAssertTrue(view.thumbnailPane.isHidden)

    view.setThumbnailSidebarVisible(true)

    XCTAssertTrue(view.isThumbnailSidebarVisible)
    XCTAssertFalse(view.thumbnailPane.isHidden)
}

@MainActor
func testThumbnailSplitViewConstrainsDividerToConfiguredSidebarWidthRange() {
    let view = PDFThumbnailSplitView(configuration: .previewLike)
    view.frame = NSRect(x: 0, y: 0, width: 800, height: 600)
    view.layoutSubtreeIfNeeded()

    let minCoordinate = view.splitView(
        view.splitView,
        constrainMinCoordinate: 0,
        ofSubviewAt: 0
    )
    let maxCoordinate = view.splitView(
        view.splitView,
        constrainMaxCoordinate: 800,
        ofSubviewAt: 0
    )

    XCTAssertEqual(minCoordinate, 540)
    XCTAssertEqual(maxCoordinate, 680)
}
```

- [ ] **Step 2: Run the split-view tests to verify they fail**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSplitView
```

Expected: The build fails because `PDFThumbnailSplitView` is not in scope.

- [ ] **Step 3: Add the split view container**

Add this to `Sources/GleanMac/PDFViewer.swift` after `PDFViewer`:

```swift
@MainActor
final class PDFThumbnailSplitView: NSView, NSSplitViewDelegate {
    let pdfView: PDFView
    let thumbnailView: PDFThumbnailView
    let splitView = NSSplitView()
    let thumbnailPane = NSView()

    private let mainPane = NSView()
    private let configuration: PDFThumbnailSidebarConfiguration
    private var didApplyInitialThumbnailWidth = false

    private(set) var isThumbnailSidebarVisible = true

    init(
        pdfView: PDFView = PDFView(),
        thumbnailView: PDFThumbnailView = PDFThumbnailView(),
        configuration: PDFThumbnailSidebarConfiguration = .previewLike
    ) {
        self.pdfView = pdfView
        self.thumbnailView = thumbnailView
        self.configuration = configuration
        super.init(frame: .zero)
        configureViews()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override func layout() {
        super.layout()
        applyInitialThumbnailWidthIfNeeded()
    }

    func setThumbnailSidebarVisible(_ visible: Bool) {
        guard visible != isThumbnailSidebarVisible else { return }
        isThumbnailSidebarVisible = visible
        thumbnailPane.isHidden = !visible
        splitView.adjustSubviews()
        if visible {
            applyInitialThumbnailWidthIfNeeded()
        }
    }

    func splitView(
        _ splitView: NSSplitView,
        constrainMinCoordinate proposedMinimumPosition: CGFloat,
        ofSubviewAt dividerIndex: Int
    ) -> CGFloat {
        guard dividerIndex == 0 else { return proposedMinimumPosition }
        return max(proposedMinimumPosition, splitView.bounds.width - configuration.maximumWidth)
    }

    func splitView(
        _ splitView: NSSplitView,
        constrainMaxCoordinate proposedMaximumPosition: CGFloat,
        ofSubviewAt dividerIndex: Int
    ) -> CGFloat {
        guard dividerIndex == 0 else { return proposedMaximumPosition }
        return min(proposedMaximumPosition, splitView.bounds.width - configuration.minimumWidth)
    }

    private func configureViews() {
        splitView.translatesAutoresizingMaskIntoConstraints = false
        splitView.isVertical = true
        splitView.dividerStyle = .thin
        splitView.delegate = self

        mainPane.translatesAutoresizingMaskIntoConstraints = false
        thumbnailPane.translatesAutoresizingMaskIntoConstraints = false
        pdfView.translatesAutoresizingMaskIntoConstraints = false
        thumbnailView.translatesAutoresizingMaskIntoConstraints = false

        addSubview(splitView)
        splitView.addArrangedSubview(mainPane)
        splitView.addArrangedSubview(thumbnailPane)

        mainPane.addSubview(pdfView)
        thumbnailPane.addSubview(thumbnailView)

        thumbnailView.pdfView = pdfView
        thumbnailView.thumbnailSize = configuration.thumbnailSize
        thumbnailView.maximumNumberOfColumns = 1
        thumbnailView.allowsDragging = false
        thumbnailView.allowsMultipleSelection = false

        NSLayoutConstraint.activate([
            splitView.leadingAnchor.constraint(equalTo: leadingAnchor),
            splitView.trailingAnchor.constraint(equalTo: trailingAnchor),
            splitView.topAnchor.constraint(equalTo: topAnchor),
            splitView.bottomAnchor.constraint(equalTo: bottomAnchor),

            pdfView.leadingAnchor.constraint(equalTo: mainPane.leadingAnchor),
            pdfView.trailingAnchor.constraint(equalTo: mainPane.trailingAnchor),
            pdfView.topAnchor.constraint(equalTo: mainPane.topAnchor),
            pdfView.bottomAnchor.constraint(equalTo: mainPane.bottomAnchor),

            thumbnailView.leadingAnchor.constraint(equalTo: thumbnailPane.leadingAnchor),
            thumbnailView.trailingAnchor.constraint(equalTo: thumbnailPane.trailingAnchor),
            thumbnailView.topAnchor.constraint(equalTo: thumbnailPane.topAnchor),
            thumbnailView.bottomAnchor.constraint(equalTo: thumbnailPane.bottomAnchor)
        ])
    }

    private func applyInitialThumbnailWidthIfNeeded() {
        guard !didApplyInitialThumbnailWidth,
              splitView.bounds.width > configuration.defaultWidth
        else { return }
        didApplyInitialThumbnailWidth = true
        splitView.setPosition(
            splitView.bounds.width - configuration.defaultWidth,
            ofDividerAt: 0
        )
    }
}
```

- [ ] **Step 4: Run the split-view tests to verify they pass**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSplitView
```

Expected: The split-view tests pass.

- [ ] **Step 5: Run all PDF viewer tests**

Run:

```bash
swift test --filter PDFViewerTests
```

Expected: All `PDFViewerTests` pass.

- [ ] **Step 6: Commit**

Run:

```bash
git add Sources/GleanMac/PDFViewer.swift Tests/GleanMacTests/PDFViewerTests.swift
git commit -m "feat: add native pdf thumbnail split view"
```

## Task 3: Wire The Split View Into `PDFViewer`

**Files:**
- Modify: `Tests/GleanMacTests/PDFViewerTests.swift`
- Modify: `Sources/GleanMac/PDFViewer.swift`

- [ ] **Step 1: Write failing document and visibility behavior tests**

Append these tests inside `PDFViewerTests`:

```swift
@MainActor
func testThumbnailSplitViewSetsAndClearsDocumentOnMainView() {
    let view = PDFThumbnailSplitView(configuration: .previewLike)
    let document = PDFDocument()

    view.setDocument(document)

    XCTAssertIdentical(view.pdfView.document, document)
    XCTAssertIdentical(view.thumbnailView.pdfView, view.pdfView)

    view.setDocument(nil)

    XCTAssertNil(view.pdfView.document)
    XCTAssertIdentical(view.thumbnailView.pdfView, view.pdfView)
}

@MainActor
func testThumbnailSplitViewAppliesMatchingBackgroundToPDFAndThumbnails() {
    let view = PDFThumbnailSplitView(configuration: .previewLike)
    let color = NSColor(calibratedWhite: 0.2, alpha: 1.0)

    view.setPDFBackgroundColor(color)

    XCTAssertEqual(view.pdfView.backgroundColor, color)
    XCTAssertEqual(view.thumbnailView.backgroundColor, color)
}
```

- [ ] **Step 2: Run the focused behavior tests to verify they fail**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSplitViewSetsAndClearsDocumentOnMainView
swift test --filter PDFViewerTests/testThumbnailSplitViewAppliesMatchingBackgroundToPDFAndThumbnails
```

Expected: The build fails because `setDocument` and `setPDFBackgroundColor` are not in scope.

- [ ] **Step 3: Add document and background helpers**

Add these methods inside `PDFThumbnailSplitView`:

```swift
func setDocument(_ document: PDFDocument?) {
    pdfView.document = document
    thumbnailView.pdfView = pdfView
}

func setPDFBackgroundColor(_ color: NSColor) {
    pdfView.backgroundColor = color
    thumbnailView.backgroundColor = color
}
```

- [ ] **Step 4: Run the focused behavior tests to verify they pass**

Run:

```bash
swift test --filter PDFViewerTests/testThumbnailSplitViewSetsAndClearsDocumentOnMainView
swift test --filter PDFViewerTests/testThumbnailSplitViewAppliesMatchingBackgroundToPDFAndThumbnails
```

Expected: Both tests pass.

- [ ] **Step 5: Update the SwiftUI representable**

Replace the current `PDFViewer` implementation in `Sources/GleanMac/PDFViewer.swift` with this version:

```swift
struct PDFViewer: NSViewRepresentable {
    let url: URL?
    var darkMode: Bool = false
    var thumbnailSidebarVisible: Bool = true

    func makeNSView(context: Context) -> PDFThumbnailSplitView {
        let view = PDFThumbnailSplitView()
        view.pdfView.autoScales = true
        view.pdfView.displayMode = .singlePageContinuous
        view.pdfView.displayDirection = .vertical
        return view
    }

    func makeCoordinator() -> Coordinator {
        Coordinator()
    }

    func updateNSView(_ nsView: PDFThumbnailSplitView, context: Context) {
        let pdfView = nsView.pdfView
        let coord = context.coordinator
        let urlChanged = pdfView.document?.documentURL != url
        let modeChanged = coord.darkMode != darkMode
        coord.darkMode = darkMode

        nsView.setThumbnailSidebarVisible(thumbnailSidebarVisible)

        if urlChanged || modeChanged {
            let savedDest = pdfView.currentDestination
            if let url {
                let doc = PDFDocument(url: url)
                doc?.delegate = coord
                nsView.setDocument(doc)
            } else {
                nsView.setDocument(nil)
            }
            if modeChanged, !urlChanged, let dest = savedDest {
                pdfView.go(to: dest)
            }
        }

        nsView.setPDFBackgroundColor(
            darkMode ? PDFDarkModePalette.pageBackgroundColor : .clear
        )
    }

    final class Coordinator: NSObject, PDFDocumentDelegate {
        var darkMode = false

        func classForPage() -> AnyClass {
            darkMode ? InvertedPDFPage.self : PDFPage.self
        }
    }
}
```

- [ ] **Step 6: Run the PDF viewer tests**

Run:

```bash
swift test --filter PDFViewerTests
```

Expected: All `PDFViewerTests` pass.

- [ ] **Step 7: Run the full test suite**

Run:

```bash
swift test
```

Expected: The full suite passes.

- [ ] **Step 8: Commit**

Run:

```bash
git add Sources/GleanMac/PDFViewer.swift Tests/GleanMacTests/PDFViewerTests.swift
git commit -m "feat: wire pdf viewer to thumbnail split view"
```

## Task 4: Add The Library Detail Toolbar Toggle

**Files:**
- Modify: `Sources/GleanMac/LibraryDetailView.swift`

- [ ] **Step 1: Add thumbnail visibility state**

In `LibraryDetailView`, add this state next to `pdfDarkModeOverride`:

```swift
@State private var thumbnailSidebarVisible = true
```

- [ ] **Step 2: Pass the state into `PDFViewer`**

Update the loaded PDF branch in `pdfPane(for:)`:

```swift
PDFViewer(
    url: url,
    darkMode: pdfDarkMode,
    thumbnailSidebarVisible: thumbnailSidebarVisible
)
```

- [ ] **Step 3: Add the toolbar toggle**

Add this `ToolbarItem` in `LibraryDetailView.toolbar`, near the other PDF actions:

```swift
ToolbarItem(placement: .primaryAction) {
    Button {
        thumbnailSidebarVisible.toggle()
    } label: {
        Label(
            thumbnailSidebarVisible ? "Hide Thumbnails" : "Show Thumbnails",
            systemImage: "sidebar.right"
        )
    }
    .help(thumbnailSidebarVisible
          ? "Hide PDF page thumbnails"
          : "Show PDF page thumbnails")
    .disabled(openablePDFURL == nil)
}
```

- [ ] **Step 4: Run the full test suite**

Run:

```bash
swift test
```

Expected: The full suite passes.

- [ ] **Step 5: Build the app**

Run:

```bash
./build-app.sh
```

Expected: The script exits with code 0 and updates `~/Applications/Glean.app`.

- [ ] **Step 6: Commit**

Run:

```bash
git add Sources/GleanMac/LibraryDetailView.swift Sources/GleanMac/PDFViewer.swift Tests/GleanMacTests/PDFViewerTests.swift
git commit -m "feat: add pdf thumbnail sidebar toggle"
```

## Task 5: Visual QA And Final Verification

**Files:**
- Inspect: `~/Applications/Glean.app`
- Save screenshots under: `build/visual-qa/`

- [ ] **Step 1: Launch the installed app**

Run:

```bash
open -a ~/Applications/Glean.app
```

Expected: Glean launches from the installed app bundle.

- [ ] **Step 2: Capture a screenshot with the sidebar visible**

Open a library paper with a local PDF, then run:

```bash
mkdir -p build/visual-qa
screencapture -x build/visual-qa/pdf-thumbnails-visible.png
```

Expected: The screenshot shows the main PDF on the left and a right-side thumbnail sidebar.

- [ ] **Step 3: Capture a screenshot with the sidebar hidden**

Click the toolbar thumbnail toggle, then run:

```bash
screencapture -x build/visual-qa/pdf-thumbnails-hidden.png
```

Expected: The screenshot shows the PDF viewer without the right thumbnail sidebar.

- [ ] **Step 4: Manually verify PDFKit behaviors**

Check these behaviors in the installed app:

- The thumbnail sidebar is visible by default when opening a PDF.
- The toolbar toggle hides and restores the sidebar without reloading the record.
- The split divider drags horizontally and keeps the sidebar in a useful range.
- Clicking a thumbnail jumps the main PDF view to that page.
- Scrolling the main PDF updates the selected thumbnail.
- Scrolling the thumbnail sidebar by itself does not navigate the main PDF.
- Dark PDF mode changes the thumbnail rendering and sidebar background.
- Missing-PDF and iCloud-not-downloaded states show the existing unavailable views.

- [ ] **Step 5: Run final verification**

Run:

```bash
swift test
./build-app.sh
git status --short
```

Expected: Tests pass, the app packages successfully, and `git status --short` shows intentional visual QA screenshots if screenshots are being kept untracked.

- [ ] **Step 6: Commit kept visual QA artifacts or discard them**

If screenshots should be committed, run:

```bash
git add build/visual-qa/pdf-thumbnails-visible.png build/visual-qa/pdf-thumbnails-hidden.png
git commit -m "test: capture pdf thumbnail sidebar qa"
```

If screenshots should remain local evidence, leave them untracked and mention them in the final handoff.

## Self-Review

- Spec coverage: Tasks cover default right-side thumbnails, toolbar toggle, Preview-like `PDFThumbnailView`, click navigation through the paired `PDFView`, active-page selection through PDFKit, draggable width through `NSSplitView`, dark-mode mirroring through the same PDF document and background color, unchanged unavailable states, tests, build, and visual QA.
- Deferred-work scan: The plan contains no deferred implementation steps or unspecified tests.
- Type consistency: The plan uses `PDFThumbnailSidebarConfiguration`, `PDFThumbnailSplitView`, `PDFViewer.thumbnailSidebarVisible`, `PDFThumbnailSplitView.setDocument(_:)`, and `PDFThumbnailSplitView.setPDFBackgroundColor(_:)` consistently across tests and implementation steps.
