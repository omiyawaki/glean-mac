# Backlog PDF Automation Design

## Goal

Build a hybrid automation system that works through the PDF backlog at human scale, learns repeatable publisher and journal procedures, and attaches accessible PDFs without requiring an AI agent to actively orchestrate every click. Papers that are genuinely inaccessible remain in the backlog with a visible status such as paywall, blocked, or challenge required.

## Core Direction

The system should automate by procedure family, not by one-off paper. Journals from the same publisher often share site structure, URL patterns, reader components, and download flows, so a successful learned path should generalize across matching papers. The Hay/QJRMS path becomes the first concrete example for a `wiley-online-library` procedure family.

Computer Use remains part of the learning loop. For the first representative paper in a family, Codex can use Computer Use to explore the real GUI flow, observe the DOM/accessibility structure, and identify stable signals. The resulting procedure should then be encoded as deterministic browser logic that can run without ongoing AI orchestration.

## Architecture

Use a hybrid worker and app-broker design.

### Procedure Catalog

`ProcedureCatalog` owns reusable procedure families. Each procedure includes:

- Matchers based on DOI prefix, resolved host, URL patterns, publisher metadata, DOM signatures, accessibility labels, and known reader components.
- Deterministic browser steps, preferring URL and DOM signals over screen coordinates.
- Success criteria such as a completed PDF download, successful `/attach` response, and backlog removal.
- Failure classifiers for paywall, login required, challenge required, blocked, PDF not found, wrong PDF, timeout, and procedure drift.
- Evidence collection such as matched selectors, current URL, page title, candidate links, downloaded filename, attach response, and relevant logs.

Initial procedure families should include `wiley-online-library` first, then grow toward AGU/Wiley-like sites, IOP, Science.org, Nature, Copernicus/EGUsphere, and other common backlog clusters as examples are learned.

### Backlog Automation Worker

The worker owns queue execution, durability, retries, and status. It fetches backlog entries, chooses a procedure, executes attempts, uploads downloaded PDFs through the existing `/attach` endpoint, and records all outcomes in a local ledger.

The worker can start with selected-entry runs before whole-backlog batch runs. Batch mode should arrive after the first procedure family, status ledger, and UI reporting are reliable.

### GleanMac Browser Broker

The Mac app hosts the real WebKit surface when a procedure needs browser state. This reuses cookies, Cloudflare/session clearance, and the download handling already validated with the Hay paper.

The broker should extend the existing local debug introspection server with narrow browser automation capabilities:

- Select a backlog entry by DOI or id.
- Report selected entry, current URL, title, load state, and recent navigation events.
- Discover PDF/ePDF/download candidates from DOM and accessibility data.
- Navigate or click a procedure-selected candidate.
- Evaluate safe procedure-owned JavaScript queries.
- Report WebKit download lifecycle events.
- Trigger and observe the existing attach/upload flow.
- Support cancellation.

The worker should issue procedure-level browser commands and receive structured observations. It should not rely on arbitrary screen coordinates as a normal runtime path.

### Backlog UI

The backlog should surface automation state without turning the first version into a large workflow console.

Initial UI:

- A toolbar control to run or stop automation for the selected backlog entry.
- Row decorations for the latest status.
- A red lock indicator for paywall or inaccessible entries.
- Warning or blocked indicators for challenge, login, bot wall, or procedure failure.
- Inspector history for the selected entry with timestamps, procedure family, outcome, URL, error, and downloaded file when available.

The existing backlog remains the source of truth for papers still missing PDFs. The automation ledger decorates backlog rows and records attempts; successful attachments should still disappear through the existing reconcile path.

## Procedure Learning And Wiley First Pass

The first implemented procedure should be `wiley-online-library`, based on the validated Hay/QJRMS flow.

Learned flow:

1. Resolve DOI and load the article page.
2. Find a `PDF` or `ePDF` affordance.
3. If the site opens the reader, use reader structure to find the download menu or direct PDF link.
4. Prefer stable links such as `/doi/epdf/` and `/doi/pdfdirect/`.
5. Trigger the PDF download through WebKit.
6. Let the app download handler save the PDF.
7. Upload/attach through `/attach`.
8. Confirm the DOI leaves `/api/backlog`.

The procedure should avoid screen coordinates. It should use URL patterns, link text, DOM selectors, accessibility labels, MIME type, and WebKit download events.

## Outcomes

Every attempt records a durable outcome:

- `pending`: no attempt or no final outcome yet.
- `running`: currently being attempted.
- `attached`: PDF attached successfully.
- `paywall`: article requires paid or institutional access.
- `login_required`: credentials or entitlement are needed but access may be available after login.
- `challenge_required`: a CAPTCHA, checkbox, bot challenge, or similar gate needs attention.
- `blocked`: challenge loop, bot wall, access denied, or repeated inability to proceed.
- `no_pdf_found`: procedure ran but no PDF affordance was found.
- `procedure_failed`: expected selectors or URL patterns did not work.
- `wrong_pdf`: downloaded PDF DOI did not match the backlog entry.
- `timeout`: page, download, or attach did not finish in time.

Paywall and blocked entries remain in the backlog and receive visible UI indicators. Successful attachments leave the backlog through the existing reconcile behavior.

## Challenge Handling

Do not decide the CAPTCHA strategy prematurely. The automation should classify challenge pages and record evidence before choosing a response.

Initial behavior:

- Detect challenge pages, checkbox gates, bot walls, login prompts, and paywalls.
- Pause with `challenge_required`, `login_required`, `paywall`, or `blocked`.
- Bring the relevant WebView forward so the user can clear the challenge manually.
- Resume after the challenge clears and the browser session is usable.

Future exploration:

- If simple checkbox-style challenges appear, evaluate whether deterministic or user-approved automation can handle them safely.
- If complex challenges appear, inspect available public tooling and decide case by case whether it is reliable and worth integrating.
- Keep any challenge tooling optional, explicit, logged, and rate-limited.

## Data And Storage

Use a local SQLite ledger for automation attempts. The worker owns the ledger and exposes a small localhost status API for the app. Tests may read a temporary ledger directly, but the production app should talk to the worker API rather than opening the database itself.

Suggested tables:

- `procedure_families`: id, version, matcher description, enabled flag.
- `attempts`: id, DOI, citekey, procedure id, started_at, finished_at, outcome, error, current URL, title.
- `events`: attempt id, timestamp, kind, message, structured payload.
- `downloads`: attempt id, URL, destination, size, MIME type, extracted DOI.
- `annotations`: DOI, status, label, user note, updated_at.

The ledger should be append-friendly so we can audit what happened without overwriting useful evidence.

## Safety And Rate Limits

This is a curated, human-scale assistant for a personal backlog. It should still behave conservatively:

- Run selected-entry automation before batch mode.
- Limit concurrent browser sessions to one at first.
- Add delays and per-host rate limits.
- Stop after repeated failures for the same procedure family.
- Never delete backlog entries directly except through existing attach/reconcile success.
- Keep cancellation available from the app.

## Testing

Testing should cover deterministic pieces first:

- Unit tests for procedure matching by DOI, host, URL, and DOM signatures.
- Unit tests for outcome classification.
- Ledger tests for attempt/event/download/status persistence.
- Broker tests for JSON request/response shape and action registration.
- Integration tests for the WebKit download policy already introduced.

Live tests remain supervised:

- Computer Use learning pass for each new procedure family.
- Selected-entry run for a known representative paper.
- Verify downloaded PDF path, attach response, and backlog removal.
- Verify paywall/challenge annotations remain visible in the backlog.

## Initial Milestones

1. Define the worker package, ledger schema, and procedure catalog interfaces.
2. Extend GleanMac's broker enough to report selected backlog entry, current WebView state, PDF candidates, and download/attach events.
3. Add selected-entry automation UI and status row decorations.
4. Implement `wiley-online-library` for one selected entry.
5. Validate on several Wiley/QJRMS-like backlog papers.
6. Add paywall/challenge annotation display.
7. Add cautious batch mode for all entries matched by known procedures.

## Out Of Scope For The First Pass

- Solving complex CAPTCHA/image puzzle challenges automatically in the first pass.
- Running multiple publisher sessions in parallel.
- Fully headless browser automation detached from the Mac app.
- Automatically buying access or bypassing paywalls.
- Broad web crawling outside the current curated backlog.
