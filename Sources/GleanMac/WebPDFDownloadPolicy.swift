import Foundation

enum WebPDFDownloadPolicy {
    static func isPDF(mimeType: String?, url: URL?) -> Bool {
        if let mimeType {
            let normalized = mimeType
                .split(separator: ";", maxSplits: 1)
                .first?
                .trimmingCharacters(in: .whitespacesAndNewlines)
                .lowercased()
            if normalized == "application/pdf" {
                return true
            }
        }

        return url?.pathExtension.lowercased() == "pdf"
    }

    /// JavaScript that returns `true` if the current page is showing an
    /// Article Select Tokens "Use Token" affordance. Matches the same button
    /// the `web.clickToken` introspection action targets so the two stay in
    /// sync. Used by WebViewer's didFinish handler to decide whether to
    /// auto-redirect a Wiley /doi/epdf/ page to /doi/pdfdirect/ (no token
    /// available -> just download) or leave it alone so the user/driver can
    /// redeem a token first.
    static let hasUseTokenJS = """
    (() => {
      const visible = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
      const norm = v => (v || "").replace(/\\s+/g, " ").trim();
      const candidates = Array.from(document.querySelectorAll(
        'button, a, input[type="submit"], input[type="button"], [role="button"]'
      ));
      return candidates.some(el => {
        if (!visible(el)) return false;
        const text = norm([
          el.innerText, el.value, el.textContent,
          el.getAttribute("aria-label"), el.getAttribute("title")
        ].filter(Boolean).join(" ")).toLowerCase();
        return text === "use token" || /^use token\\b/.test(text);
      });
    })()
    """

    /// Rewrite Wiley `/doi/pdf/...` or `/doi/epdf/...` URLs to
    /// `/doi/pdfdirect/...`. The pdfdirect endpoint returns application/pdf
    /// directly, so the WebView's response-download path can take over.
    /// Returns nil for URLs that aren't a Wiley epdf/pdf path.
    static func rewriteForDirectPDF(_ url: URL) -> URL? {
        guard let host = url.host?.lowercased(),
              host == "onlinelibrary.wiley.com" || host.hasSuffix(".onlinelibrary.wiley.com")
        else { return nil }
        let path = url.path
        for prefix in ["/doi/epdf/", "/doi/pdf/"] {
            guard path.hasPrefix(prefix) else { continue }
            let suffix = path.dropFirst(prefix.count)
            guard !suffix.isEmpty else { return nil }
            var components = URLComponents(url: url, resolvingAgainstBaseURL: false)
            components?.path = "/doi/pdfdirect/" + suffix
            return components?.url
        }
        return nil
    }

    static func destinationURL(
        suggestedFilename: String?,
        responseURL: URL?,
        downloadsDirectory: URL = WebPDFDownloadPolicy.defaultDestinationDirectory,
        fileExists: (URL) -> Bool = { FileManager.default.fileExists(atPath: $0.path) }
    ) -> URL {
        let rawFilename = suggestedFilename?.nilIfEmpty
            ?? responseURL?.lastPathComponent.nilIfEmpty
            ?? "download.pdf"
        let filename = rawFilename.lowercased().hasSuffix(".pdf")
            ? rawFilename
            : "\(rawFilename).pdf"
        let baseURL = downloadsDirectory.appendingPathComponent(filename)
        guard fileExists(baseURL) else { return baseURL }

        let extensionPart = baseURL.pathExtension
        let stem = baseURL.deletingPathExtension().lastPathComponent
        for index in 2... {
            let candidate = downloadsDirectory
                .appendingPathComponent("\(stem) \(index)")
                .appendingPathExtension(extensionPart)
            if !fileExists(candidate) {
                return candidate
            }
        }

        return baseURL
    }

    private static var defaultDestinationDirectory: URL {
        let caches = FileManager.default.urls(
            for: .cachesDirectory,
            in: .userDomainMask
        )[0]
        let directory = caches
            .appendingPathComponent("GleanMac", isDirectory: true)
            .appendingPathComponent("PDF Downloads", isDirectory: true)
        try? FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true
        )
        return directory
    }
}

private extension String {
    var nilIfEmpty: String? {
        let trimmed = trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty || trimmed == "/" ? nil : trimmed
    }
}
