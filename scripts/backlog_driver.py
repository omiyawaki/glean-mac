#!/usr/bin/env python3
"""Drive the Glean mac app through its PDF backlog automatically.

The mac app (DEBUG build only) exposes an HTTP introspection server on
127.0.0.1:17317 with state readouts and a few actions: `backlog.selectByID`,
`web.navigate`, `web.clickPDFLink`, `web.clickToken`. This script walks the
backlog from the intake backend, drives each entry through the same
"manual" GUI flow the user would use — select entry → navigate WKWebView →
click PDF — and lets the existing PDF-download → /attach pipeline do the
attach. The only thing computer-use would add is mouse clicks.

Usage:
  scripts/backlog_driver.py            # process every entry once
  scripts/backlog_driver.py 10         # cap at 10 entries (for testing)
  scripts/backlog_driver.py --tokens   # also auto-click Wiley "Use Token"

--tokens spends Union College Article Select Tokens, one per Wiley/AGU
paper that prompts. Toward the end of the calendar year the library can
exhaust its balance; if every Wiley attempt fails after enabling --tokens,
that's the most likely cause and isn't reproducible locally.
"""
import argparse, json, sys, time, urllib.request, urllib.parse

INTROSPECTION = "http://127.0.0.1:17317"
BACKEND = "http://home.tail5169ee.ts.net:8765"
WILEY_SUFFIX = "onlinelibrary.wiley.com"

# Each per-entry wait_drop budget. Wiley pages without tokens silently
# refuse, so we bail fast on those; pages that successfully navigate to a
# PDF response need a few extra seconds for the multipart upload.
SHORT_WAIT = 6
LONG_WAIT = 18
TOKEN_WAIT = 22  # token redemption + redirect + PDF download


def _http(method, url, body=None, timeout=15):
    data = json.dumps(body or {}).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def state(): return _http("GET", f"{INTROSPECTION}/state")
def fetch_backlog(): return _http("GET", f"{BACKEND}/api/backlog", timeout=30)
def select(doi): _http("POST", f"{INTROSPECTION}/action/backlog.selectByID", {"id": doi})
def navigate(url): _http("POST", f"{INTROSPECTION}/action/web.navigate", {"url": url})
def click_pdf(): _http("POST", f"{INTROSPECTION}/action/web.clickPDFLink")
def click_token(): _http("POST", f"{INTROSPECTION}/action/web.clickToken")


def wait_for_settled_url(deadline, *, ignore=("doi.org",)):
    """Wait for the WebView's URL to leave the DOI resolver / blank state."""
    while time.time() < deadline:
        url = state().get("web.url", "")
        if url and not any(part in url for part in ignore):
            return url
        time.sleep(0.4)
    return state().get("web.url", "")


def wait_for_count_drop(start, deadline):
    while time.time() < deadline:
        c = state().get("backlog.count", start)
        if c < start:
            return True, c
        time.sleep(0.6)
    return False, state().get("backlog.count", start)


def attempt(doi, before_count, *, use_tokens):
    """One pass: select the entry, push the WebView toward a PDF response,
    then watch for the /attach call to drop the backlog count. Returns
    (attached?, post_count)."""
    select(doi)
    time.sleep(1.5)
    url = wait_for_settled_url(time.time() + 10)
    host = urllib.parse.urlparse(url).netloc.lower()

    if host.endswith(WILEY_SUFFIX):
        pdf_url = f"https://{host}/doi/pdfdirect/{doi}"
        if use_tokens:
            # Article Select Tokens flow: visit /doi/epdf/<doi> directly
            # (programmatic navigations bypass the WKNavigationDelegate's
            # epdf -> pdfdirect rewrite, so we actually land on the Token
            # Access prompt page), click "Use Token" to spend one library
            # token, wait for the cookie to be set, then ask for pdfdirect
            # which now serves application/pdf.
            navigate(f"https://{host}/doi/epdf/{doi}")
            time.sleep(3)
            click_token()
            time.sleep(4)
            navigate(pdf_url)
            return wait_for_count_drop(before_count, time.time() + TOKEN_WAIT)
        navigate(pdf_url)
        return wait_for_count_drop(before_count, time.time() + SHORT_WAIT)

    if "nature.com" in host:
        if "/articles/" in url:
            navigate(url.rstrip("/").split("?")[0] + ".pdf")
            return wait_for_count_drop(before_count, time.time() + LONG_WAIT)
        click_pdf()
        return wait_for_count_drop(before_count, time.time() + SHORT_WAIT)

    if "pnas.org" in host:
        navigate(f"https://www.pnas.org/doi/pdf/{doi}")
        return wait_for_count_drop(before_count, time.time() + LONG_WAIT)

    if "science.org" in host:
        navigate(f"https://www.science.org/doi/pdf/{doi}")
        return wait_for_count_drop(before_count, time.time() + SHORT_WAIT)

    if "copernicus.org" in host:
        click_pdf()
        return wait_for_count_drop(before_count, time.time() + LONG_WAIT)

    if "tandfonline.com" in host or "annualreviews.org" in host:
        click_pdf()
        return wait_for_count_drop(before_count, time.time() + SHORT_WAIT)

    # Generic: trust the heuristic PDF-link clicker.
    click_pdf()
    return wait_for_count_drop(before_count, time.time() + LONG_WAIT)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("limit", nargs="?", type=int, default=None,
                   help="cap on entries (omit to process all)")
    p.add_argument("--tokens", action="store_true",
                   help="auto-click Wiley 'Use Token' (spends Union tokens)")
    args = p.parse_args()

    backlog = fetch_backlog()
    entries = [e for e in backlog["entries"] if e.get("doi")]
    skipped_no_doi = backlog["count"] - len(entries)
    if args.limit:
        entries = entries[:args.limit]

    print(f"backlog total {backlog['count']} "
          f"({skipped_no_doi} skipped: no DOI); processing {len(entries)} "
          f"(--tokens={args.tokens})", flush=True)

    attached = failed = 0
    for i, entry in enumerate(entries, 1):
        doi = entry["doi"]
        citekey = entry.get("citekey") or "<no-ck>"
        before = state().get("backlog.count", 0)
        print(f"[{i}/{len(entries)}] {citekey:32s} {doi}", flush=True)
        try:
            ok, after = attempt(doi, before, use_tokens=args.tokens)
        except Exception as ex:
            print(f"  exception: {ex}", flush=True)
            failed += 1
            continue
        if ok:
            attached += 1
            print(f"  ATTACHED ({before}->{after})", flush=True)
        else:
            failed += 1
            url = state().get("web.url", "")[:90]
            print(f"  no attach ({url})", flush=True)

    final = state().get("backlog.count", "?")
    print(f"\nsummary: attached={attached} failed={failed} "
          f"final_backlog={final}", flush=True)


if __name__ == "__main__":
    main()
