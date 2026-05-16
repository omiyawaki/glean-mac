#!/bin/bash
# Install the Glean background auto-driver LaunchAgent on the current
# user. Run on the always-on backend host; the user-facing Macs should
# NOT install this since their interactive Glean.app already covers the
# reading workflow. As of the work migration the canonical backend is
# work.tail5169ee.ts.net, but the auto-driver itself is currently still
# pinned to home because LSOpen enforces single-instance per bundle ID
# and work runs a foreground Glean.app interactively.
#
# Idempotent: re-run to update the plist or reload the agent.
set -euo pipefail

PLIST_SRC="$(cd "$(dirname "$0")" && pwd)/com.miyawaki.glean-auto.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.miyawaki.glean-auto.plist"
LABEL="com.miyawaki.glean-auto"

if [[ ! -x "$HOME/Applications/Glean.app/Contents/MacOS/GleanMac" ]]; then
    echo "Glean.app not found at ~/Applications/Glean.app." >&2
    echo "Build and install it first: ./build-app.sh" >&2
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
