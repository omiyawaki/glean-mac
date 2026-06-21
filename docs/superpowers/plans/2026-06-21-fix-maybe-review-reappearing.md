# Fix Maybe Review Rows Reappearing After Decision

## Summary

The observed symptom is that rows in the Maybe Review list can disappear
immediately after Add or Skip, then reappear on a later refresh. The current
state is not a permanently polluted queue: the live backend queue has 25
entries and none has an exact or canonical DOI match in `decisions.jsonl`.
The failure appears to be a contract and timing gap across the Mac app, the
web proxy, and the paper-intake backend.

## Evidence Gathered

- `main` is the reporting host. Its Glean introspection server is live on
  `127.0.0.1:17317`; the app is selected on `maybeReview` and reports
  `review.count = 25`.
- `main`'s Tailscale address is `100.70.211.24`. The work backend log shows
  review actions from that exact host on 2026-06-21:
  - 16:48:15 UTC `POST /api/review/add`
  - 16:48:17 UTC `POST /api/review/skip`
  - 16:48:26 UTC `POST /api/review/skip`
  - 16:48:42 UTC `POST /api/review/add`
  - 16:48:59 UTC `POST /api/review/add`
  - 16:49:18 UTC `POST /api/review/skip`
  - 16:49:28 UTC `POST /api/review/skip`
  - 16:50:16 UTC `POST /api/review/add`
  - 16:50:25 UTC `POST /api/review/add`
  - 16:50:33 UTC `POST /api/review/add`
- Those decisions are present in `decisions.jsonl` with `source` values
  `webui-add` and `webui-skip`, and those DOIs are no longer in the current
  review queue.
- The current server log records only HTTP status lines for review actions,
  not the response fields that matter: `removed_from_queue`,
  `decision_logged`, operation id, or terminal status. That prevents direct
  forensic proof of whether a specific POST returned `ok: true` while failing
  to retire the row.
- The log excerpt around the main-machine decisions does not show
  corresponding `GET /api/review-queue` requests from `100.70.211.24`
  immediately after the POSTs.
- `main` currently has an empty
  `~/Library/Application Support/Glean/PendingOperations.json`, so there is
  no stuck operation now.

## Prior Fixes

- Backend: paper-intake commit `a59f65e` (`fix: reconcile maybe review queue`,
  2026-05-17) added `review_queue.reconcile()` and runs it before serving
  `/api/review-queue`. It removes entries whose DOI is already in the Glean
  library, already in `decisions.jsonl`, or duplicated in the queue.
- Operation sync: paper-intake commit `eb33455` (`add operation id sync
  contract`, 2026-05-18) added `X-Glean-Operation-ID` ack/replay support.
- Mac offline sync: glean-mac commit `6528026` (`queue intake operations
  offline`, 2026-05-18) changed Maybe Review actions to enqueue pending
  operations and sync them.
- Mac sync hardening: glean-mac commit `f43d6aa` (`Harden pending review-add
  sync`, 2026-05-19) extended add timeouts and requeues stale running ops.
- Mac UI race fix: glean-mac commit `8227add` (`fix: prevent reappearance
  flash and stuck-hidden rows in Maybe Review / Author Proposals`,
  2026-05-28) added optimistic-removal filtering, a post-mutation load, and
  error-path release/reload.

## Why The Previous Fix Was Not Broad Enough

The May 28 Mac fix addressed a UI race where the optimistic guard was released
before a normal successful server mutation was visible in the next payload. It
did not make the backend decision action itself authoritative, and it assumed
`syncPendingOperations()` means the clicked operation has finished.

There are three uncovered cases:

1. Backend accepts weak success:
   `pdf_backlog_server.py` returns HTTP 200 and `ok: true` for review Add/Skip
   even when `removed_from_queue` is false. `IntakeActions.post()` only checks
   HTTP status and a false `ok`; it ignores `removed_from_queue` and
   `decision_logged`.

2. Mac action can release too early:
   `PendingOperationSyncWorker.syncPending()` returns immediately when another
   sync is already running, setting `needsFollowUpSync` for later. A
   `MaybeReviewView` action can therefore enqueue its operation, call
   `syncPendingOperations()`, reload too early, then call
   `releaseOptimisticRemoval(id:)` without a backend-confirmed removal.
   `IntakeStore.load()` can also return immediately when another load is in
   flight.

3. Ingestion can re-add after a decision:
   `routing.route_maybe()` blindly appends to `review_queue.md`. The read-time
   reconcile cleans many stale rows, but it does not prevent a subsequent poll
   from appending a DOI that was already decided or is already in the library.
   DOI normalization is also only `strip().lower()` in the queue utilities.

## Implementation Plan

### 1. Strengthen backend DOI identity and queue mutation

- Add one shared DOI canonicalizer in paper-intake and use it from:
  - `review_queue.reconcile()`
  - `review_queue.remove_by_doi()`
  - `pdf_backlog_server._entry_for_doi()`
  - `routing.route_maybe()`
- Canonicalization should handle case, leading/trailing whitespace, trailing
  punctuation, `https://doi.org/`, `http://dx.doi.org/`, angle brackets, and a
  trailing slash.
- Update `review_queue.remove_by_doi()` to return richer information, for
  example `{removed, matched_doi, already_decided, already_in_library}` or a
  typed status string.
- Add tests for mixed DOI forms in `test_review_queue.py`.

### 2. Make decisions authoritative at ingestion time

- Update `routing.route_maybe()` so it does not append when the canonical DOI:
  - already exists in the current queue,
  - already appears in `decisions.jsonl`, or
  - already exists in the Glean library.
- Log a clear `NOT QUEUED already-decided/already-library/already-queued`
  message so later forensic checks can distinguish a prevented re-add from a
  missing poll.
- Add route-level tests using a temporary queue and decision log.

### 3. Tighten review action endpoint semantics

- For `/api/review/add` and `/api/review/skip`, return a terminal status such
  as:
  - `removed`
  - `already_decided`
  - `already_removed`
  - `not_found`
  - `remove_failed`
- Treat `removed`, `already_decided`, and `already_removed` as idempotent
  success. Treat `not_found` without an existing decision and `remove_failed`
  as non-success, preferably 409/500 depending on cause.
- Always log one structured backend line for review actions with DOI,
  operation id, endpoint, terminal status, `removed_from_queue`, and
  `decision_logged`.
- Keep operation-id replay behavior, but cache/replay the stronger terminal
  response body.
- Add tests in `test_operation_sync_contract.py` or a new
  `test_review_action_contract.py`.

### 4. Fix Mac app action completion semantics

- Change `PendingOperationSyncWorker.syncPending()` so callers that arrive
  while a sync is already running wait for the current pass plus the requested
  follow-up pass, instead of returning immediately.
- Prefer an operation-specific API, for example
  `syncUntilTerminal(operationID:)`, so Maybe Review can await the exact
  operation it just queued.
- In `MaybeReviewView.perform`, keep the optimistic guard on success until the
  server payload no longer contains the row. Only call
  `releaseOptimisticRemoval(id:)` on explicit failure or needs-review status.
- Change `IntakeStore.loadAfterLocalMutation()` or `load()` to coalesce a
  requested post-mutation load when another load is in flight, instead of
  silently returning.
- Update Mac tests to cover:
  - concurrent `syncPending()` callers both wait for terminal sync,
  - Maybe Review does not mark an action succeeded until the operation has
    been submitted,
  - optimistic removal is not released merely because a pre-mutation payload
    was loaded,
  - backend `ok: true` with non-terminal review status is not treated as synced.

### 5. Bring the web proxy/UI to the same contract

- In `frontend.py`, require the stronger terminal review status before removing
  a Maybe Review card.
- Restore the card and show an error when the backend returns non-terminal
  success or failure.
- Keep author follow/dismiss behavior separate unless the same weak-success
  pattern is found there.

### 6. Verification

- Backend unit tests:
  - `python3 -m pytest test_review_queue.py test_operation_sync_contract.py`
    plus any new contract tests.
- Mac unit tests:
  - `swift test`
- Live non-focus checks:
  - Query `main` Glean state through `http://127.0.0.1:17317/state`.
  - Use temporary synthetic review entries on the backend rather than real
    papers. Exercise rapid Add/Skip from the app or introspection actions if
    available.
  - Confirm the backend logs a terminal review-action status for each click.
  - Confirm a decided DOI remains absent after a manual refresh and after the
    next poll/route pass.

## Rollout Notes

- Backend changes must land and restart on `work`, because both the Mac app
  and `main` proxy call `http://work.tail5169ee.ts.net:8765`.
- Then build and deploy Glean Mac to `~/Applications/Glean.app` on `main`.
- Do not rely on the current access log format for validation; add the
  structured review-action log first so the next report is provable from logs.
