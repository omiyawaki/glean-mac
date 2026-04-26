# Testing notes

Working notes on the closed-loop dev-test cycle for `glean-mac`. Origin: 2026-04-25
session where Claude couldn't autonomously verify GUI behavior and we surveyed options.

## What we tried: computer-use MCP

Claude Code has an MCP-mediated computer-use server (`mcp__computer-use__*`) that
takes screenshots and drives mouse/keyboard. It does not route through TCC the same
way `screencapture`/`osascript` do. Anthropic's MCP server has its own approval flow,
and native non-browser/non-IDE apps run at "full" tier with no restrictions.

**This means the closed loop already works today**, contrary to what an earlier
session concluded. Verified by launching `glean.app`, taking screenshots, clicking
list rows, and watching the inspector populate.

### What works

- **Screenshots** are immediate, full-fidelity, no permission dance. Liquid Glass
  effects render correctly in capture.
- **Clicks land** at the requested pixel coords. Modifier keys work.
- **Visual state verification** is reliable for big-feature checks: row highlights,
  webview swapped from empty state, toolbar layout, glass effects.
- **`zoom` tool** is genuinely useful for reading 16px glyphs in toolbars.
- **`request_access`** prompts once per session per app set; "full" tier means
  no per-action confirmation.

### What's fragile (in increasing order of severity)

1. **Window stacking is a click hazard.** Granting `Finder` alongside `glean`
   meant Finder's window came forward at the same z-index and intercepted a click
   that was meant for glean's title-bar region (Finder extended past glean's frame).
   **Lesson: only grant access to the app under test.** Anything else granted is
   a click magnet.
2. **Pixel coords aren't stable across runs.** Window position depends on prior
   state (last-saved frame, screen resolution, sidebar widths). Hardcoding (383, 222)
   breaks if the user resizes. Workaround is to re-anchor every test against a fresh
   screenshot, but that costs a screenshot round-trip per step.
3. **No identity-based assertion.** I can see a row is highlighted but I'm reading
   pixels, not asserting `selectedPaperID == "Hay2025Impact"`. To verify which paper
   the inspector loaded, I'd OCR the visible URL or trust pixel match.
4. **Slow.** Each MCP tool call is ~1-2 seconds. A 10-step test is 20+ seconds plus
   reasoning latency. Fine interactively, painful for regression runs.
5. **Side-effecting.** Clicking a paper hit a live Wiley URL with a Cloudflare
   challenge. End-to-end tests want stubbable network; the live app doesn't offer it.

### Verdict against the three known regressions

| Regression | computer-use can catch? |
|---|---|
| Expanding-search button doesn't focus field | ✅ Click, screenshot, check for caret/highlight |
| Search bar overflows inspector column | ⚠️ Visible in screenshot but only if I know to look |
| Filter clear on 5000-record list beach-balls | ❌ Hung and slow look identical in screenshots |

## Debug HTTP introspection endpoint (built 2026-04-25)

Three new files implement a localhost HTTP server in DEBUG builds:
- `IntrospectionRegistry.swift`: singleton holding element snapshots, state
  providers, action closures, and current focus id. All `@MainActor`.
- `IntrospectionServer.swift`: `NWListener` HTTP/1.1 server bound to
  127.0.0.1:17317. Routes `/tree`, `/focus`, `/state`, `/action/{id}`.
- `GleanMacApp.init()` calls `IntrospectionServer.shared.start()` under
  `#if DEBUG`. ContentView's `.task` registers initial state and actions.

Verified end-to-end on 2026-04-25:
- `GET /` returns service info plus the 8 registered action ids.
- `GET /state` returns a 13-key snapshot (sidebar selection, all four store
  counts, both selections, query text, inspector flag, loading flags).
- `POST /action/select.libraryAll` flips sidebarSelection from `backlog` to
  `libraryAll`, triggers library load (count 0 -> 5421 in ~300 ms),
  visually confirmed via screenshot.
- `POST /action/inspector.toggle` flips `inspectorPresented` true/false.
- 404 on unknown actions and paths.
- 5 concurrent requests resolve in 1-2 ms each.

What works today:
- App-level navigation actions (sidebar selection, inspector toggle).
- State observation across the four `@Observable` stores plus `@State`
  bindings captured in ContentView's `.task`.

What's still missing:
- `/tree` is empty. No view has registered an `ElementSnapshot` yet. Need
  either direct `r.register(id:_:)` calls in subviews' `.onAppear`, or an
  `.introspect(id:kind:)` view modifier that handles registration and
  cleanup automatically.
- `/focus` always returns null. Need `.onChange(of: focused)` handlers in
  views that own `@FocusState` to update `IntrospectionRegistry.shared.focusedId`.
- Actions don't accept parameters. To exercise the search-bar overflow
  regression I would want `POST /action/library.setQuery {"query": "foo"}`.
  Easy add: parse JSON from request body when `Content-Length` is non-zero.
- No screenshot endpoint yet. `ImageRenderer` could render registered subviews
  to PNG in-process, no Screen Recording grant needed.

Why this beats the AX-API path: deterministic, since we control what's
exposed; no per-binary TCC grant needed because HTTP doesn't go through
Accessibility; scriptable from `curl` + `jq`; sub-millisecond latency.

## Recommended testing stack (current)

1. **Computer-use MCP** for interactive verification while iterating. Use today.
2. **Debug HTTP introspection** for repeatable identity-based tests. Build next.
3. **ViewInspector + swift-snapshot-testing** for component-level CI coverage.
   Add when the surface stabilizes.

Skipped:
- XCUITest. Not worth the SPM -> .xcodeproj migration at this project size.
- AppleScript. Worst permission story of the available options.
- cliclick. Known Tahoe issues with CLI binaries invoked over SSH.
