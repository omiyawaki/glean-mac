# Calibration 02 Status

Updated: 2026-08-11T14:07:48Z

## Lane

- Dispatch: `td1:db2edbbeaafee811cf0dd31e2966f0c4104180fa682c5d136e6554ee1e0a5cd0`
- Contract SHA-256: `391b771061c807845373be7954cefbf322e37bb1d0a93f211a32087c7e043a0c`
- Lane: `glean-icon-calibration-background-round-2`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Active child thread: `019ff0e9-910d-7fd0-ae73-b562cfc2ac25`
- Superseded foreground child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-round-2`
- Worktree: `/Users/miyawaki/tools/glean-mac`
- Monitor ledger: `monitor-glean-icon-calibration`
- Monitor row: pending readback update for the authoritative Swift-supervisor
  recovery dispatch.

## Current State

- Phase: `background_authoring_stack_setup`
- Gate state: `in_progress`
- Terminal status: `RUNNING_WITH_RECENT_PROGRESS`
- Next allowed action: `start_declared_CAL02_A1_background_control_path`
- Active work interval: resumed at `2026-08-11T14:05:00Z`
- Active substep: replace the prior Python/System Events sentinel with a tracked
  Swift NSWorkspace/CoreGraphics/Darwin supervisor and rerun static audit before
  any Blender/Inkscape/ictool launch.
- Attempt: `CAL02-A1`

## Evidence

- Host verified as `home`.
- Checkout verified at `/Users/miyawaki/tools/glean-mac`.
- Branch verified as `codex/icon-calibration-round-2`.
- Pre-existing dirty-state gate passed before Phase A: only
  `Calibration/01/STATUS.md` and `Calibration/01/control-path/roundtrip.svg`
  were dirty.
- Phase A supersession checkpoint committed and pushed as `4ee4753`.
- Calibration 01 preserved the foreground page-size correction as square
  `270.93332mm` root dimensions/viewBox, equivalent to 1024 px at Inkscape's
  96 px/in unit conversion.
- The Calibration 01 black cubic path is recorded as control-path evidence only,
  not icon artwork or approved visual direction.
- The visible foreground lane was stopped by user instruction because OSRS work
  owns the visible desktop.
- Codex policy root gap: `/Users/miyawaki/.codex/policies/apple-app-icon-design.md`
  is absent. No other provider's policy copy is used or cited as operative
  Codex policy; the lane follows the repository workflow and current Apple
  primary guidance named in the approved plan.
- Pre-attempt hardening dispatch
  `td1:3b61df612e3d7f72cf9f6d84aa0441a84248538319384af66226e8563015b50b`
  requires the CP02 `.blend` contract, validator, serializer, sentinel, and
  signature provenance to be corrected before the first mechanical Stage 0
  attempt. This is not an aesthetic attempt and not the one allowed
  post-failure remediation.
- Final pre-attempt clarification dispatch
  `td1:702625223886a0bd8a39f542476f2a270ad362050631e6348f476f29dd3a29e2`
  requires exact-baseline focus preservation, scene-root collections
  `REFERENCE_3D`, `CAMERAS_AND_LANDMARKS`, and `ICON_VECTOR`, Blender `CDT`
  fill solver, no synthesized Icon Composer document, supersampled thresholded
  alpha parity, sentinel coverage for all target process invocations, and an
  independent static audit before the first declared mechanical run.
- Authoritative correction dispatch
  `td1:466a4f7245ac40a9957e928a9e007b4a457edd60d2419a4c00964779365b5d85`
  supersedes the malformed handwritten terminal-contract identity from the
  immediately preceding follow-up. The prose requirements from that follow-up
  remain valid, but only this helper-generated dispatch is operative
  provenance. The hook-owned row was updated/read back for active child
  `019ff0e9-910d-7fd0-ae73-b562cfc2ac25`, parent/monitor
  `019fe4e6-80ea-7d50-9371-97436a4b5492`, lane
  `glean-icon-calibration-background-round-2`, and contract
  `906754c6f057e56e166edf1dc11501289cd0811953c80831608afbdac9161803`.
- Swift-supervisor recovery dispatch
  `td1:db2edbbeaafee811cf0dd31e2966f0c4104180fa682c5d136e6554ee1e0a5cd0`
  supersedes the sentinel implementation path before any declared CP02
  mechanical attempt. The earlier target-tool preflight remains a pre-attempt
  probe and is not `CAL02-A1`.
- Additional independent static blockers require collection reset to remove the
  default `Collection`, Blender mask rendering to isolate `ICON_VECTOR`, exact
  Inkscape query/group-SVG assertions, canonical before/reopen/after state
  diffs, stricter toolchain platform/bundle/cask/ictool checks, and pre-compile
  Swift supervisor repairs. No target-tool launch is allowed until static audit
  passes again.
- Native Swift supervisor self-test passed at `2026-08-11T14:05:45Z` with
  binary hash
  `91a37188cfdc7ae666d732496ddc565e102b667089fd85f99961159995a9c1fe`.
  The passed checks cover true command execution, 200 stable sleep samples,
  timeout/reaping, injected target-window matching, probe stall, report schema,
  and binary hash. The static pre-attempt audit passed at
  `2026-08-11T14:05:21Z`. The failed earlier self-test/compile attempts are
  preserved as pre-attempt supervisor implementation evidence, not `CAL02-A1`.
- Toolchain validation passed at `2026-08-11T14:07:18Z` through the native
  Swift supervisor. The fresh supervisor log
  `.build/app-icon-calibration/02/logs/toolchain-supervisor-td1-db2.jsonl`
  contains four guarded target commands, zero violations, and max sample gaps
  within the 250 ms contract. `toolchain-lock.json` records Darwin/arm64,
  exact Blender/Inkscape cask metadata, bundle IDs, app/executable hashes,
  Blender Team ID `68UA947AUU`, Inkscape Team ID `SW3D6BB6A6`, Icon Composer
  Team ID `59GAB85EFG`, independent `ictool` architecture/signature checks, and
  design generation 27 support.

## Storage Disposition

- Cleanup manifest id: `cleanup-cal02-background-round-2`
- Cleanup owner: `parent-orchestrator-after-user-gate`
- Storage disposition: `preserve-active-calibration-evidence`
- Cleanup state: `cleanup_not_allowed_yet`
- Archive blocker: active user-owned calibration decision and successor gates
  remain pending; do not archive this task or delete evidence.

## Blockers

- None currently. The lane is still in pre-attempt hardening; earlier failed
  implementation probes are preserved in `.build` sentinel logs but are not
  treated as the declared CP02 mechanical attempt.

## Next Action

Commit and push the pre-attempt hardening/toolchain checkpoint, then start the
declared `CAL02-A1` background control-path run through the native supervisor.
