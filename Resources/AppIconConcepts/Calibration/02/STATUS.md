# Calibration 02 Status

Updated: 2026-08-11T14:12:55Z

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
- Monitor row:
  `/Users/miyawaki/.codex/state/terminal-handoffs/lane-registration-5117455b82f295d98cbf4ba23251601c8a1427e42d00bf5e2e37820522bd2b99.json`

## Current State

- Phase: `background_authoring_stack_setup`
- Gate state: `blocked`
- Terminal status: `BLOCKED`
- Next allowed action: `parent_recovery_decision_for_CAL02_A1_validator_blocker`
- Active work interval: closed at `2026-08-11T14:12:55Z`
- Active substep: stopped after the declared `CAL02-A1` audit rerun because the
  one allowed focused remediation had already been used and the validator hit a
  new Blender 5.2 API/contract failure.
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
- Pre-attempt hardening/toolchain checkpoint committed and pushed as `828cc81`.
- Declared `CAL02-A1` background control-path run started at
  `2026-08-11T14:09:06Z`.
- `CAL02-A1` focused remediation 1 used at `2026-08-11T14:09:49Z`: the first
  audit process failed because Blender did not place the Calibration 02 scripts
  directory on `sys.path`, so `cp02_contract` could not import. The correction
  is narrowly scoped to adding the script directory to `sys.path` in the
  Blender helper scripts that import the shared contract. No tool switch,
  geometry change, protected-path change, or GUI activation occurred.
- Static pre-attempt audit rerun passed at `2026-08-11T14:12:09Z` after the
  import-path remediation; `git diff --check` also passed.
- Declared `CAL02-A1` stopped at `2026-08-11T14:12:55Z`. The post-remediation
  audit rerun failed in `cp02_contract.py` because Blender 5.2 `Object` lacks
  `delta_rotation_axis_angle`; the exact traceback is preserved in
  `.build/app-icon-calibration/02/logs/stage0-supervisor-CAL02-A1.jsonl` run
  `1786457543394-75828`. That same supervisor report also recorded
  `max sample gap exceeded 250 ms` with max sample gap
  `0.34513699999661185`, so the native sentinel correctly failed closed. This
  is a second mechanical failure after the single allowed remediation, so no
  further patch was made in this attempt.
- Blocker checkpoint:
  `Resources/AppIconConcepts/Calibration/02/checkpoints/CAL02-A1-blocker-01.json`.

## Storage Disposition

- Cleanup manifest id: `cleanup-cal02-background-round-2`
- Cleanup owner: `parent-orchestrator-after-user-gate`
- Storage disposition: `preserve-active-calibration-evidence`
- Cleanup state: `cleanup_deferred_with_blocker`
- Archive blocker: parent recovery/successor decision is required for the
  blocked `CAL02-A1` validator/sentinel failure; do not archive this task or
  delete evidence.

## Blockers

- `CAL02-A1` cannot continue without parent-authorized recovery. The validator
  calls `obj.delta_rotation_axis_angle[0]` in
  `Resources/AppIconConcepts/Calibration/02/scripts/cp02_contract.py`, but
  Blender 5.2 objects do not expose that attribute. The failed guarded audit
  exited through the native Swift supervisor with exit code `98`, command exit
  code `1`, and an additional `max sample gap exceeded 250 ms` violation.

## Next Action

Parent/orchestrator must choose the recovery path for the blocked
`CAL02-A1` control-path validator/sentinel issue. This child must not apply a
second remediation or relaunch Blender/Inkscape/ictool until explicitly
resumed.
