# PDF Thumbnail Sidebar Design

## Context

Glean's library detail view renders attached papers with `PDFViewer`, a SwiftUI
wrapper around PDFKit's `PDFView`. The current viewer shows the document body
without page thumbnails, with a toolbar control for light/dark PDF rendering
and a separate button for opening the PDF in the system viewer.

The requested change is to add a Preview-like page thumbnail sidebar on the
right side of the PDF viewer.

## Goals

- Show page thumbnails by default when a local PDF is open.
- Keep the sidebar toggleable from the PDF detail toolbar.
- Place the thumbnail sidebar on the right side of the PDF viewer.
- Follow native Preview/PDFKit behavior as closely as practical.
- Let users drag the divider to resize the sidebar.
- Clicking a thumbnail jumps the main PDF view to that page.
- The selected thumbnail follows the active page while reading the main PDF.
- Scrolling the thumbnail sidebar alone does not navigate the main PDF.
- The sidebar thumbnails mirror the current PDF dark-mode rendering.

## Non-Goals

- Add a custom SwiftUI thumbnail renderer.
- Add a second app-local PDF navigation system.
- Change backlog web/PDF download behavior.
- Change missing-PDF or iCloud-not-downloaded empty states.
- Move this feature into `apple-app-tools`; this is specific to Glean's PDF
  reading surface.

## Design

The existing `PDFViewer` representable will become a native AppKit split
container around PDFKit:

- The main pane remains a `PDFView` configured for vertical
  single-page-continuous reading with autoscaling.
- The right pane uses PDFKit's `PDFThumbnailView`, paired to the same `PDFView`.
- The two panes live inside an `NSSplitView` or `NSSplitViewController` hosted by
  the existing SwiftUI representable.
- The thumbnail pane is visible by default, hidden when the user toggles it off,
  and restored without reloading the document.
- The divider is draggable. The default thumbnail width should start near
  Preview's narrow thumbnail rail, using about 160 points unless local visual QA
  shows a better native-feeling default. The sidebar should clamp to a
  practical range, roughly 120-260 points.

The toolbar toggle belongs in `LibraryDetailView`, next to the current PDF
actions. It should use an icon-only native toolbar button such as
`sidebar.right`, with help text that names the action. The toggle matters when
a PDF is loaded; the existing unavailable states stay unchanged.

## Data Flow

`LibraryDetailView` owns a view-local Boolean state for thumbnail visibility and
passes it into `PDFViewer`.

`PDFViewer` owns the AppKit PDF controls through its representable coordinator:

1. On document URL or dark-mode changes, load a `PDFDocument` as it does today.
2. Assign the document to the main `PDFView`.
3. Pair the `PDFThumbnailView` with that main `PDFView`.
4. Apply or remove the sidebar pane based on the bound visibility state.
5. Preserve scroll position when toggling dark mode, matching the existing
   behavior.

Dark mode continues to use the existing `PDFDocumentDelegate` and
`InvertedPDFPage` page class. Because the thumbnail view is paired to the same
document/PDF view, thumbnails should render with the same page class and mirror
the selected PDF rendering mode.

## Error Handling

If there is no URL, `PDFViewer` clears both the main document and thumbnail
document state. If a URL fails to produce a `PDFDocument`, the viewer should
show an empty PDFKit surface rather than crashing.

The existing higher-level states for missing PDFs, iCloud-only files, and no
attached PDF remain responsible for user-facing messages.

## Testing And Verification

- Run `swift test`.
- Run `swift run` or `./build-app.sh` to verify the app launches.
- Do visual QA in the installed app for:
  - thumbnail sidebar visible by default,
  - toolbar toggle hides and restores it,
  - divider can resize the right sidebar,
  - clicking thumbnails navigates the main PDF,
  - active thumbnail follows main PDF page changes,
  - dark PDF mode is mirrored in thumbnails,
  - no regressions to missing-PDF and iCloud-not-downloaded states.
