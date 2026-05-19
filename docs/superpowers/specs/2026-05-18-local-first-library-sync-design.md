# Local-First Library Sync Design

## Context

Glean Mac currently treats the Glean HTTP services as the source of the app's
library metadata. The All Papers list first appears after the app fetches
`/api/papers` from `work.tail5169ee.ts.net:8766`, and paper details come from
`/api/papers/<citekey>`. The app can filter and group the loaded list in memory,
but a fresh launch has no durable local library model to show if the server is
slow or unreachable.

The current performance measurements show that the remote fetch dominates the
delay. The full `/api/papers` response is about 2.4 MB uncompressed and took
about 0.98 to 2.69 seconds in repeated tests. Swift decoding took about 28 ms,
empty filter plus grouping took about 1.2 ms, and filtered grouping took about
19 ms. A warm switch back to an already loaded All Papers view still took about
0.42 seconds, which points to SwiftUI list realization work after the data is
already local in memory.

The target architecture is local-first. Glean Mac should render and mutate the
library from a local read model and a local operation log. The server should
push and pull state when reachable, not block normal library browsing, reading,
adding papers, or attaching PDFs.

## Goals

- Show All Papers from local durable state on launch, without waiting for a
  remote server.
- Keep search, grouping, selection, details, and attached PDF reading available
  when the server is offline.
- Let users add papers while offline. The app should process each add locally as
  far as local data and network-independent tools allow, then sync the request
  when the server or required network service becomes available.
- Let users attach PDFs while offline. The app should store the PDF durably,
  associate it with the intended paper when possible, and queue any server-side
  work until connectivity returns.
- Include the direct local read model in this scope. The app should no longer
  depend on `/api/papers` as the first source for library browsing.
- Include the sync protocol in this scope. The server becomes a peer for
  exchanging snapshots, operation acknowledgements, and remote changes.
- Preserve the local-first workflow around `~/Documents/glean`, YAML records,
  attachments, and the existing Glean index.
- Make warm All Papers navigation feel instant. The target is under 100 ms, with
  a stretch target under 50 ms.
- Make first visible All Papers after launch use cached local data in under 150
  ms.
- Make background refresh under 500 ms median when data changed, and under 100
  ms when nothing changed.

## Non-Goals

- This spec does not replace the Glean YAML record format.
- This spec does not require a cloud sync service.
- This spec does not solve complex multi-user concurrent editing. If two peers
  make incompatible edits to the same paper, the app should surface a review
  state rather than guessing.
- This spec does not move app-specific Glean logic into `apple-app-tools`.

## Design

Glean Mac will get a local library layer with three responsibilities:

1. It reads a durable local snapshot for fast UI startup.
2. It owns a local operation log for offline adds, PDF attachments, skips,
   follows, and dismissals.
3. It runs a sync worker that pushes local operations and pulls remote changes
   when the server is reachable.

The UI should depend on this local layer instead of the current server-backed
`IntakeStore` for library data. The server remains useful, but it moves out of
the synchronous UI path.

The read model should be built from the Glean library on disk, preferably from
the local SQLite index and YAML records under `~/Documents/glean`. A compact
snapshot file can sit in Application Support as a fast startup cache, but it
should be treated as a derived file. If the cache is missing or stale, the app
can rebuild it from the local Glean index. If the local Glean index is missing,
the app can fall back to a local reindex operation rather than waiting for the
remote web service.

The operation log should be append-only and durable. Each queued operation gets
an idempotency key, creation time, status, payload, and any local artifact paths
it owns. This makes retries safe after app relaunch and prevents duplicate
server writes when a network request succeeds but the acknowledgement is lost.

The sync worker should run in the background. It pushes pending operations,
pulls server changes, refreshes the local read model, and publishes state changes
to the UI. Server sent events can remain as a hint that a refresh should run,
but they should not be required for correctness.

## Offline Add Paper Flow

Adding a paper should create local state first.

When the user adds a DOI, arXiv ID, URL, or dropped PDF, the app creates a local
operation with the original input and any files copied into durable local
staging. The app then processes the add as far as it can:

- If the identifier can be normalized locally, the normalized identifier is saved
  in the operation.
- If the PDF is available, the app extracts local signals such as title text,
  DOI candidates, and page metadata when the existing local tools can do so.
- If the paper already exists in the local index, the operation resolves to that
  record and becomes an attach or no-op as appropriate.
- If metadata is already available in the local cache, the app can create a local
  record and update the local index.
- If metadata requires Crossref, publisher access, or another remote service,
  the operation remains pending with a visible status such as waiting for
  metadata.

When connectivity returns, the sync worker sends the queued add to the server.
The server performs any metadata fetch, duplicate check, citekey assignment, PDF
fetch attempt, and backlog update it owns today. The response updates the local
record, operation status, and read model. If the server detects a duplicate DOI
or citekey conflict, the operation should merge into the existing local record
or move to a needs-review state with enough detail for the user to choose.

The app should not invent a final citekey when it lacks the metadata needed for
the normal Glean citekey policy. It can use a temporary local id for UI display
until the add resolves.

## Offline PDF Attach Flow

Attaching a PDF should also create local state first.

When the user drops a PDF on a known backlog row or paper, the app copies the PDF
into durable local staging before any network call. If the local record exists,
the app should attach the PDF locally using the same naming and validation rules
as `glean attach`, update the local index, and mark the sync operation as waiting
for server acknowledgement. The user's source PDF can move to Trash only after
the app has made a durable local copy or local attachment.

When the target paper is unknown, the app should copy the PDF to staging and
extract DOI candidates locally if possible. If a candidate matches the local
index, the app can attach locally. If no match is found, the operation remains in
a visible unmatched-PDF state until connectivity or user selection provides the
target.

When connectivity returns, the sync worker sends the attachment operation to the
server. The server can accept an already known citekey, run DOI extraction for
unmatched PDFs, update the central backlog state, and acknowledge the operation.
The local app updates the operation status and read model from that response.

## Server Role

The server should become a sync peer rather than the live UI model. It should
provide snapshot reads, detail reads, operation submission, acknowledgements,
and version metadata.

- Snapshot reads should return compact list data or deltas.
- Detail reads should return records that are missing locally.
- Operation submission should accept idempotency keys.
- Operation acknowledgements should name changed citekeys, attachment paths,
  backlog effects, and conflict states.
- Version metadata should expose an index generation, etag, or monotonic change
  id so the app can ask for only what changed.

The existing `/api/papers` endpoint can remain during migration, but the app
should stop blocking first render on it. Compression, conditional requests, and
delta responses are part of this scope because they reduce background refresh
cost.

## UI Behavior

All Papers should show cached local results immediately. If a background refresh
is running, the subtitle or refresh control can show activity without replacing
the list with a spinner.

Rows and detail panes should show pending local state. A newly added paper can
appear as pending metadata, pending sync, synced, or needs review. A PDF
attachment can show attached locally, waiting for sync, synced, unmatched, or
failed.

Failure states should preserve the user's work. A failed upload should keep the
staged file and offer retry, choose target paper, or remove. Removing a pending
operation should ask before deleting a staged file that is not attached
elsewhere.

## Performance Work

The first performance slice should remove server fetches from the first render
path. The app should load a local snapshot or local index result before it
starts network refresh.

The second slice should reduce warm navigation cost. The grouped list-ready
state should survive view switches, and the library list should avoid broad
animation or full rebuild work when the selection changes.

The third slice should make sync cheaper. `/api/papers` should support gzip or
another standard compression, conditional refresh, and delta responses. A 2.4 MB
uncompressed response is too large for a background poll path.

## Error Handling

The app should distinguish these states:

- The local snapshot is available and the server is offline.
- The local snapshot is missing and the local Glean library can be indexed.
- The local Glean library is missing or unreadable.
- A local operation is waiting for metadata.
- A local operation is waiting for server sync.
- A local operation needs user review because of duplicate or conflict.
- A local operation failed after retryable network or server errors.

The app should not discard staged PDFs, pending records, or pending operations
because the server is unreachable.

## Testing And Verification

- Unit tests should cover local snapshot load, stale snapshot rebuild, and
  missing snapshot behavior.
- Unit tests should cover operation-log persistence and idempotent retry.
- Unit tests should cover offline PDF attach with a known citekey.
- Unit tests should cover unmatched PDF staging and target selection after
  staging.
- Unit tests should cover offline add operations that have only a DOI, only a
  URL, and a PDF with extracted DOI candidates.
- Integration tests should use a stub sync server that returns success,
  duplicate, conflict, and transient failure responses.
- Performance tests should cover snapshot decode, grouping, and warm view
  switching at the current 5,638-paper library size and at a 10,000-paper
  fixture.
- Manual verification should confirm that All Papers opens from local data while
  the server is unreachable.
- Manual verification should confirm that add paper and attach PDF operations
  queue offline, survive app relaunch, and sync when the server returns.

## Migration Plan

The migration should keep the current server-backed flow available until the new
local layer is proven.

1. Add the local snapshot reader and use it for All Papers first render.
2. Add the operation log and route PDF attachments through it while still calling
   the current server when online.
3. Add offline attach semantics for known citekeys.
4. Add offline add semantics with pending metadata states.
5. Add sync endpoints with idempotency keys and acknowledgements.
6. Replace `/api/papers` first-render dependence with local index or snapshot
   rebuild.
7. Add delta or conditional sync and remove any remaining UI paths that require
   the server before showing local library data.
