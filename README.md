# glean-mac

A native macOS (SwiftUI) frontend for [glean](https://github.com/omiyawaki/glean),
a plain-text reference manager, and for the paper-intake pipeline that feeds
it. It is a local-first app: the library is readable and searchable offline,
and changes made while offline are queued and synced later.

## Why

I built it because the CLI and terminal UI are good for scripting but poor for
reading: I wanted to triage new papers, read PDFs and review the filter's
borderline decisions in one native window.

## What it does

- **Library.** Browse and search the whole reference library, with record
  details, citation relations, citation and BibTeX copy actions, and export.
- **Intake and review.** Shows papers the intake pipeline is considering and a
  "maybe" queue for borderline relevance decisions. Accept or reject with a
  keystroke.
- **PDF backlog.** A work list of papers that still need a PDF. Drop a PDF on
  an entry, or open the publisher page in the built-in web viewer and let the
  app capture the download and attach it.
- **Reader.** PDF viewer with a dark mode and a web viewer that injects
  [Dark Reader](https://darkreader.org/) (MIT) to theme publisher pages.
- **Local-first sync.** A local read-model of the library, a pending-operation
  store and a sync worker that replays queued actions when the backend is
  reachable.

## Architecture

```
SwiftUI views  ->  stores (Library*, Backlog*, Intake*, Review*)
                     |-- LocalLibraryIndexReader   read model of the library
                     |-- PendingOperationStore     durable queue of offline actions
                     '-- PendingOperationSyncWorker replays the queue
                  GleanBackendEndpoints  ->  HTTP + server-sent events to the
                                             glean / paper-intake backend
```

Sources are in `Sources/GleanMac`; tests are in `Tests/GleanMacTests`
(about 12,700 lines of app code and 6,700 lines of tests).

## Build and run

Requires macOS 26 and the Swift 6.2 toolchain.

```bash
swift test
swift run
./build-app.sh        # builds and wraps the binary as an .app bundle
```

Known limitations:

- `Package.swift` depends on a sibling checkout of `apple-app-tools`
  (shared design-system and updater code) at `../apple-app-tools`.
- `GleanBackendEndpoints.swift` points at the author's backend, which is
  only reachable on a private network. Change the base URLs to run against
  your own glean and paper-intake instances.

## Third-party code

`Sources/GleanMac/Resources/darkreader.js` is Dark Reader (MIT license). See
<https://github.com/darkreader/darkreader> for its license text.

## License

Suggested: MIT for the app code. Not yet applied; add a `LICENSE` file when
this is made public.
