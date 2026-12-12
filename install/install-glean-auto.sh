#!/bin/bash
# Install the Glean background auto-driver LaunchAgent on the current
# user. Run on the canonical backend host, mini. The user-facing Glean.app
# coexists with the headless bundle on the same Mac because they have distinct
# CFBundleIdentifiers
# (com.miyawaki.glean-mac vs com.miyawaki.glean-mac.headless).
#
# Requires ~/Applications/Glean Headless.app to exist — build via
# `./build-app.sh --headless` first. The install script verifies and
# exits early if it's missing.
#
# Idempotent: re-run to update the plist or reload the agent.
set -euo pipefail

PLIST_SRC="$(cd "$(dirname "$0")" && pwd)/com.miyawaki.glean-auto.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.miyawaki.glean-auto.plist"
LABEL="com.miyawaki.glean-auto"
HOST="$(scutil --get LocalHostName 2>/dev/null || hostname -s)"

if [[ "$HOST" == "work" ]]; then
    launchctl bootout "gui/$UID/$LABEL" 2>/dev/null || true
    launchctl disable "gui/$UID/$LABEL" 2>/dev/null || true
    rm -f "$PLIST_DST"
    echo "Glean auto-driver migrated to mini; stale work job removed."
    exit 0
fi

if [[ "$HOST" != "mini" && "$HOST" != "fractus" ]]; then
    echo "Glean auto-driver has no role on host $HOST; expected mini." >&2
    exit 1
fi

if [[ ! -x "$HOME/Applications/Glean Headless.app/Contents/MacOS/GleanMac" ]]; then
    echo "Glean Headless.app not found at ~/Applications/Glean Headless.app." >&2
    echo "Build and install it first: ./build-app.sh --headless" >&2
    exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents"
mkdir -p "$HOME/Library/Logs"
cp "$PLIST_SRC" "$PLIST_DST"

# Reload: bootout first (tolerates not-loaded), then bootstrap.
launchctl bootout "gui/$UID/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$UID" "$PLIST_DST"
launchctl enable "gui/$UID/$LABEL"

echo "Installed and started $LABEL."
echo "Logs: ~/Library/Logs/glean-auto.{out,err}.log"
echo "Status: launchctl print gui/$UID/$LABEL | head"
