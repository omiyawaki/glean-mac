#!/usr/bin/env python3
"""Drive the Glean mac app through its PDF backlog automatically.

The mac app (DEBUG build only) exposes an HTTP introspection server on
127.0.0.1:17317. This script drives the same "manual" GUI flow the user
would walk: select a backlog entry, click the publisher PDF link, and let
the WebViewer's existing PDF-download -> /attach pipeline finish the job.

Wiley papers are triaged dynamically. The WebViewer's didFinish handler
inspects each /doi/epdf/ page after it loads: if no "Use Token" banner is
present the WebView is auto-redirected to /doi/pdfdirect/ (which returns
application/pdf and triggers download); if the banner is present the page
is left alone so this script can call `web.clickToken` to spend one Union
College Article Select token, after which the same auto-redirect fires
on the reloaded page. Token redemption is the default. Pass --no-tokens
for a dry run that never spends.

Toward the end of the calendar year Union College can exhaust its Wiley
Article Select balance. When that happens the Use Token banner stops
appearing on token-eligible articles; `web.clickToken` becomes a no-op
and the publisher returns no PDF. We can't reproduce that here locally;
if every Wiley attempt suddenly stops attaching, that's the most likely
cause.
"""
import argparse, json, sys, time, urllib.request, urllib.parse

INTROSPECTION = "http://127.0.0.1:17317"
BACKEND = "http://home.tail5169ee.ts.net:8765"
WILEY_SUFFIX = "onlinelibrary.wiley.com"

SHORT_WAIT = 6   # paywalled / unsupported publishers: bail fast
LONG_WAIT = 18   # publishers where we expect the PDF response to land
WILEY_WAIT = 22  # extra slack for token redemption + redirect + download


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
def click_consent(): _http("POST", f"{INTROSPECTION}/action/web.clickConsent")


def token_was_clicked():
    """The clickToken action stashes its outcome in web.pdfProbe as
    JSON. Read it to learn whether a token was actually spent on the
    most recent call. Used for logging only."""
    raw = state().get("web.pdfProbe", "")
    try:
        return bool(json.loads(raw).get("clicked"))
    except (ValueError, AttributeError):
        return False


def wait_for_settled_url(deadline, *, ignore=("doi.org",)):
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


def attempt(doi, before_count, *, allow_tokens):
    """One pass: select the entry, push the WebView toward a PDF response,
    then watch for the /attach call to drop the backlog count. Returns
    (attached?, post_count, token_spent?)."""
    select(doi)
    time.sleep(1.5)
    url = wait_for_settled_url(time.time() + 10)
    # Dismiss any cookie / human-verification / GDPR consent banner before
    # we try to find the PDF link. Many publishers (tandfonline, ecosoc,
    # IOP, …) overlay a modal on first visit that blocks clicks until the
    # user accepts. The user has consented to auto-dismissal of these for
    # this supervised-automation session. Persistent cookies mean we only
    # have to do this once per domain. No-op if nothing matches.
    click_consent()
    time.sleep(1)
    host = urllib.parse.urlparse(url).netloc.lower()
    spent_token = False

    if host.endswith(WILEY_SUFFIX):
        # The WebViewer's didFinish handler auto-redirects /doi/epdf/ to
        # /doi/pdfdirect/ when no Use Token banner is visible, so all we
        # have to do on Wiley is land on epdf. The publisher's PDF link
        # gets us there.
        click_pdf()
        time.sleep(3)
        if allow_tokens:
            click_token()  # no-op if no banner; spends a token if there is one
            spent_token = token_was_clicked()
        ok, after = wait_for_count_drop(before_count, time.time() + WILEY_WAIT)
        return ok, after, spent_token

    if "nature.com" in host and "/articles/" in url:
        navigate(url.rstrip("/").split("?")[0] + ".pdf")
        ok, after = wait_for_count_drop(before_count, time.time() + LONG_WAIT)
        return ok, after, False

    if "pnas.org" in host:
        navigate(f"https://www.pnas.org/doi/pdf/{doi}")
        ok, after = wait_for_count_drop(before_count, time.time() + LONG_WAIT)
        return ok, after, False

    if "science.org" in host:
        navigate(f"https://www.science.org/doi/pdf/{doi}")
        ok, after = wait_for_count_drop(before_count, time.time() + SHORT_WAIT)
        return ok, after, False

    if "copernicus.org" in host:
        click_pdf()
        ok, after = wait_for_count_drop(before_count, time.time() + LONG_WAIT)
        return ok, after, False

    if "tandfonline.com" in host:
        # /doi/pdf/<doi> redirects to the in-page reader; the ?download=true
        # variant returns application/pdf directly, regardless of cookie
        # banners (which live in a third-party iframe out of reach of our
        # consent-click introspection).
        navigate(f"https://{host}/doi/pdf/{doi}?download=true")
        ok, after = wait_for_count_drop(before_count, time.time() + LONG_WAIT)
        return ok, after, False

    if "annualreviews.org" in host:
        click_pdf()
        ok, after = wait_for_count_drop(before_count, time.time() + SHORT_WAIT)
        return ok, after, False

    click_pdf()
    ok, after = wait_for_count_drop(before_count, time.time() + LONG_WAIT)
    return ok, after, False


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("limit", nargs="?", type=int, default=None,
                   help="cap on entries (omit to process all)")
    p.add_argument("--no-tokens", action="store_true",
                   help="don't redeem Article Select tokens (dry run)")
    args = p.parse_args()
    allow_tokens = not args.no_tokens

    backlog = fetch_backlog()
    entries = [e for e in backlog["entries"] if e.get("doi")]
    skipped_no_doi = backlog["count"] - len(entries)
    if args.limit:
        entries = entries[:args.limit]

    print(f"backlog total {backlog['count']} "
          f"({skipped_no_doi} skipped: no DOI); processing {len(entries)} "
          f"(redeem tokens={allow_tokens})", flush=True)

    attached = failed = tokens_spent = 0
    for i, entry in enumerate(entries, 1):
        doi = entry["doi"]
        citekey = entry.get("citekey") or "<no-ck>"
        before = state().get("backlog.count", 0)
        print(f"[{i}/{len(entries)}] {citekey:32s} {doi}", flush=True)
        try:
            ok, after, spent = attempt(doi, before, allow_tokens=allow_tokens)
        except Exception as ex:
            print(f"  exception: {ex}", flush=True)
            failed += 1
            continue
        if spent:
            tokens_spent += 1
        if ok:
            attached += 1
            note = " [token spent]" if spent else ""
            print(f"  ATTACHED ({before}->{after}){note}", flush=True)
        else:
            failed += 1
            note = " [token spent, no PDF]" if spent else ""
            url = state().get("web.url", "")[:90]
            print(f"  no attach ({url}){note}", flush=True)

    final = state().get("backlog.count", "?")
    print(f"\nsummary: attached={attached} failed={failed} "
          f"tokens_spent={tokens_spent} final_backlog={final}", flush=True)


if __name__ == "__main__":
    main()
