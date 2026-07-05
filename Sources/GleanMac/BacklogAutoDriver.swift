import AppKit
import Foundation

/// Drives the WebView through each backlog entry automatically while the
/// app is running. Companion to the home-side `pdf_backlog_server`
/// backfill worker — the home worker handles cases headless Chromium
/// can fetch (open-access publisher direct + Unpaywall/OpenAlex/
/// EuropePMC publishedVersion fallbacks); this in-app driver covers
/// the cases that fail in headless because of Cloudflare bot
/// protection, Token Access redemption, or cookie-walled consent —
/// all of which the WKWebView passes naturally with its persistent
/// data store (cookies + Use Token cache survive across selections
/// and app launches).
///
/// Operates by invoking the same IntrospectionRegistry actions the
/// driver script does:
///   - `backlog.selectByID` → loads the article URL into the WebView
///   - `web.clickConsent`   → dismisses cookie / human-verification banners
///   - `web.clickPDFLink`   → triggers a publisher PDF navigation
///   - `web.clickToken`     → redeems an Article Select token if offered
///
/// Per-entry sequence is deliberately conservative (sleep budgets chosen
/// to absorb slow Wiley redirects on Tailscale RTTs); each entry takes
/// ~30 s in the worst case. Entries attempted once are remembered in an
/// in-memory `attemptedThisSession` set and not retried until the app
/// restarts. The work backend's own retry loop covers the longer
/// cooldown.
@MainActor
@Observable
final class BacklogAutoDriver {
    private var attemptLedger = BacklogAutoAttemptLedger(cooldown: 30 * 60)
    private var loopTask: Task<Void, Never>?
    private weak var backlogStore: BacklogStore?
    private var sidebarSelectionProvider: (() -> SidebarItem?)?

    /// Begin the background drive loop. Idempotent; calling twice
    /// keeps a single loop running. Returns immediately (without
    /// starting anything) when the user has opted out.
    func start(
        backlogStore: BacklogStore,
        sidebarSelection: @escaping () -> SidebarItem?
    ) {
        if loopTask != nil { return }
        guard Self.isEnabled else { return }
        self.backlogStore = backlogStore
        self.sidebarSelectionProvider = sidebarSelection
        loopTask = Task { [weak self] in await self?.loop() }
    }

    /// Two-step gate:
    ///   * `--background` (LaunchAgent invocation on home) → always on.
    ///   * Otherwise → opt-in via the `BacklogAutoDriverEnabled` user
    ///     default. Default false in interactive launches so a
    ///     user-facing Glean.app on someone's main Mac doesn't yank
    ///     the WebView's selection while they're reading.
    ///
    /// To opt in on an interactive machine:
    ///   `defaults write com.miyawaki.glean-mac BacklogAutoDriverEnabled -bool true`.
    static var isEnabled: Bool {
        isEnabled(
            isBackground: LaunchMode.isBackground,
            userDefaultEnabled: UserDefaults.standard.bool(forKey: "BacklogAutoDriverEnabled"),
            headlessSiblingIsRunning: GleanHeadlessSibling.isRunning
        )
    }

    nonisolated static func isEnabled(
        isBackground: Bool,
        userDefaultEnabled: Bool,
        headlessSiblingIsRunning: Bool
    ) -> Bool {
        if isBackground { return true }
        if headlessSiblingIsRunning { return false }
        return userDefaultEnabled
    }

    nonisolated static func shouldTick(
        isBackground: Bool,
        sidebarSelection: SidebarItem?,
        headlessSiblingIsRunning: Bool,
        appIsActive: Bool
    ) -> Bool {
        if isBackground { return true }
        guard sidebarSelection == .backlog else { return false }
        guard !headlessSiblingIsRunning else { return false }
        return !appIsActive
    }

    private func loop() async {
        // Give the rest of the app a few seconds to settle on launch:
        // the WebView's WKWebView isn't materialized until BacklogDetailView
        // appears, so any action we fire before that 404s. Sleeping here
        // also lets the initial backlog.load() complete.
        try? await Task.sleep(for: .seconds(6))

        while !Task.isCancelled {
            await tickOnce()
            try? await Task.sleep(for: .seconds(5))
        }
    }

    private func tickOnce() async {
        // In interactive mode, only drive when the user is on the
        // Backlog sidebar item — BacklogDetailView is the thing that
        // materializes the WebView, and we shouldn't yank the
        // sidebar selection or page content while they are actively
        // using the foreground app. In background mode the window is
        // hidden and there's no user; tick every cycle.
        guard Self.shouldTick(
            isBackground: LaunchMode.isBackground,
            sidebarSelection: sidebarSelectionProvider?(),
            headlessSiblingIsRunning: GleanHeadlessSibling.isRunning,
            appIsActive: NSApp.isActive
        ) else { return }

        let now = Date()
        guard let store = backlogStore,
              let entry = nextEntry(in: store, now: now)
        else { return }

        attemptLedger.markAttempted(entryID: entry.id, at: now)
        await attempt(entry)
    }

    private func nextEntry(in store: BacklogStore, now: Date) -> BacklogEntry? {
        store.entries.first { entry in
            !entry.doi.isEmpty &&
            attemptLedger.shouldAttempt(entryID: entry.id, now: now)
        }
    }

    private func attempt(_ entry: BacklogEntry) async {
        // Fire each registry action without awaiting it: evaluateJavaScript
        // is awaited inside the action's closure, and during a page
        // navigation that await can stretch out longer than we'd like
        // (sometimes never returns until the new page loads). We just
        // want to enqueue the JS evaluation and rely on the wall-clock
        // sleep budgets to pace the flow.
        let registry = IntrospectionRegistry.shared
        Task { _ = await registry.runAction(id: "backlog.selectByID",
                                            payload: ["id": entry.id]) }
        // Page settle: 5 s is enough for direct loads but not for the
        // doi.org redirect chain (doi.org -> publisher landing ->
        // Cloudflare check -> final article page), which on AGU
        // routinely takes 8-10 s. Empirically observed: with 5 s here
        // click_pdf fires before the article page has rendered any
        // <a href="/doi/pdf/...">, so the heuristic finds no match and
        // the entry is skipped. 10 s lets the page settle reliably.
        try? await Task.sleep(for: .seconds(10))

        Task { _ = await registry.runAction(id: "web.clickConsent") }
        try? await Task.sleep(for: .seconds(2))

        Task { _ = await registry.runAction(id: "web.clickPDFLink") }
        // After click_pdf the WebView navigates to /doi/pdf/<doi>,
        // didFinish fires, the pdfdirect auto-redirect kicks in, the
        // response is application/pdf, the download triggers, /attach
        // is POSTed. That chain takes 6-10 s on Wiley AGU over Tailscale.
        try? await Task.sleep(for: .seconds(10))

        Task { _ = await registry.runAction(id: "web.clickToken") }
        try? await Task.sleep(for: .seconds(12))
    }
}

enum GleanHeadlessSibling {
    static let bundleIdentifier = "com.miyawaki.glean-mac.headless"

    static var isRunning: Bool {
        !NSRunningApplication
            .runningApplications(withBundleIdentifier: bundleIdentifier)
            .isEmpty
    }
}

struct BacklogAutoAttemptLedger {
    let cooldown: TimeInterval
    private var attemptedAtByEntryID: [String: Date] = [:]

    init(cooldown: TimeInterval) {
        self.cooldown = cooldown
    }

    func shouldAttempt(entryID: String, now: Date) -> Bool {
        guard let attemptedAt = attemptedAtByEntryID[entryID] else {
            return true
        }
        return now.timeIntervalSince(attemptedAt) >= cooldown
    }

    mutating func markAttempted(entryID: String, at date: Date) {
        attemptedAtByEntryID[entryID] = date
    }
}
