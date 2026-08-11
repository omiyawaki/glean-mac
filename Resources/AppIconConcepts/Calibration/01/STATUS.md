# Calibration 01 Status

Updated: 2026-08-11T06:12:00Z

## Lane

- Dispatch: `td1:44d8ef62b6e3f0211e16b0afec4be4c019c0c711c16e58b663de0d2c6cd9c8db`
- Lane: `icon-calibration-round-2-home-fork`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-round-2`
- Worktree: `/Users/miyawaki/tools/glean-mac`
- Monitor ledger: `monitor-glean-icon-calibration`
- Monitor row: active; exact child/monitor readback succeeded at `2026-08-11T06:00:00Z`

## Current State

- Phase: `authoring_stack_setup`
- Gate state: `in_progress`
- Next allowed action: `verify_remote_authoring_stack`
- Active work interval: `2026-08-11T06:00:00Z` onward

## Evidence

- Host verified as `home`.
- Checkout verified at `/Users/miyawaki/tools/glean-mac`.
- Remote verified as `https://github.com/omiyawaki/glean-mac.git`.
- Base commit: `bdd5aff41903265027d35defbd1a24ff490d1bc1` (`origin/main`).
- Worktree was clean before branch creation.
- Repo instructions, app map, icon workflow, process reassessment, and required skills/policies were read before branch edits.
- Live Homebrew cask metadata matched pinned Blender 5.2.0 and Inkscape 1.4.4
  URLs and SHA-256 values before installation.
- Blender 5.2.0 LTS installed at `/Applications/Blender.app`; executable is
  arm64.
- Inkscape 1.4.4 installed at `/Applications/Inkscape.app`; executable is
  arm64.
- `main:/Users/miyawaki/Downloads/Icon_Composer_2_beta_4.dmg` transferred to
  `.build/app-icon-calibration/01/installers/`; SHA-256 matched
  `46d1ad52054d75269d42615975e0ff1581a6c45c8fb1d38f9aec8f8160679e06`.
- Icon Composer 2 Beta installed at
  `/Users/miyawaki/Applications/Icon Composer 2 Beta.app`; bundle id
  `com.apple.IconComposer`, version `2.0 (121)`, Team ID `59GAB85EFG`.
- Strict deep code-signature verification passed for Icon Composer. Gatekeeper
  returned the expected valid-signature-but-unclassified result:
  `rejected (the code is valid but does not seem to be an app)`.
- Standalone `ictool` reported `2.0 (121)` and rendered the frozen proof with
  design generations 26 and 27.
- Durable lock: `toolchain-lock.json`.

## Blockers

- None at Stage 0 start.

## Next Action

Commit/push the verified toolchain setup checkpoint, then execute the Blender,
Inkscape, and Icon Composer direct-manipulation control-path round trips.
