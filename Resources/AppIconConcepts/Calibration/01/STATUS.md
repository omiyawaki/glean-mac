# Calibration 01 Status

Updated: 2026-08-11T06:37:12Z

## Lane

- Dispatch: `td1:6db254877eb03ce7e7b1e9e18513e76fac17eda26718a6cd945e7b4330d70505`
- Lane: `icon-calibration-round-2-home-fork`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-round-2`
- Worktree: `/Users/miyawaki/tools/glean-mac`
- Monitor ledger: `monitor-glean-icon-calibration`
- Monitor row: active; exact child/monitor readback succeeded at `2026-08-11T06:22:30Z`

## Current State

- Phase: `authoring_stack_setup`
- Gate state: `in_progress`
- Terminal status: `BLOCKED`
- Next allowed action: `recover_safe_gui_isolation_for_stage_0`
- Active work interval: `2026-08-11T06:00:00Z` onward
- Active substep: stopped during the Blender control-path quit/reopen gate.
  Do not transition to reference reconstruction until a safe isolated GUI
  session completes the Blender, Inkscape, and Icon Composer round trips.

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
- Pushed checkpoint `fe32e28` published the initial toolchain lock. The
  self-referential Git limitation is recorded in
  `toolchain-lock.json.checkpoint_provenance`.
- Correction dispatch
  `td1:dec6d93cc44fe9eaf6c2ce15b22cf4d53c35c17a1695edb8efd997a6c30bf176`
  superseded the initial GUI-isolation assumptions. The live monitor row was
  updated in place and read back as exactly one active owner for child
  `019fef62-c249-7820-a477-4488817f02b0` and monitor
  `019fe4e6-80ea-7d50-9371-97436a4b5492`.
- An unrelated iOS Simulator microphone permission prompt was identified as
  outside the Glean calibration lane. No further interaction with Simulator,
  CoreServicesUIAgent, TCC records, or global-coordinate clicking is permitted
  in this lane.
- Blender was positively scoped through Computer Use as `/Applications/Blender.app`,
  window `* Untitled - Blender 5.2.0 LTS`; capture:
  `.build/app-icon-calibration/01/control-path/gui-captures/blender-positive-scope-after-correction.png`.
- Blender GUI edit in progress: default cube was renamed to `PaperBlock` through
  the visible Blender UI.
- Independent read-only audit of `fe32e28` passed branch provenance,
  hashes/versions, JSON validity, workflow-state preservation, and confirmed no
  shipping icon or app-source diff.
- Dossier audit dispatch
  `td1:6db254877eb03ce7e7b1e9e18513e76fac17eda26718a6cd945e7b4330d70505`
  requires reconciliation before Stage 0 may transition.
- `toolchain-lock.json` now records structured signature verification commands,
  exit codes, and output for Blender, Inkscape, and the home-host Icon Composer
  beta.
- Icon Composer path reconciliation: the canonical workflow's prior
  `/Applications/Icon Composer 2 Beta.app` path must not be assumed on `home`;
  this calibration verifies
  `/Users/miyawaki/Applications/Icon Composer 2 Beta.app`. The home-host GUI
  first-launch agreement was not exercised; if the Icon Composer GUI prompts
  for agreement, stop with `NEEDS_USER`.
- README now records current gate, reproducibility/inspection commands, and the
  Smithsonian licensing disposition. Smithsonian source pixels, overlays, and
  comparison boards containing restricted pixels remain untracked under
  `.build/app-icon-calibration/01/`.
- Dossier reconciliation was committed and pushed as `7e84ed5`.
- Blender first visible control-path save produced
  `Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.blend`
  (99,485 bytes; SHA-256
  `4a5f2b25253395473af8de856f50b4f7c4e5808e3b0bf8ea79b1e8ce02bc1b46`).
- CLI inspection of the saved `.blend` reported required objects:
  `Camera_Icon`, `Cover`, `Light`, and `PaperBlock`; see
  `control-path/CONTROL_PATH_REPORT.md`.
- Reopening the exact `.blend` through Blender failed the strict GUI isolation
  requirement: the host again presented unrelated Simulator/microphone/system
  overlay state, Blender had no named accessible window for the reopened file,
  and Computer Use could not positively scope a safe Blender file window for
  the required second visible edit.
- Stop condition evidence:
  `.build/app-icon-calibration/01/control-path/gui-captures/blender-reopen-attempt.png`.
- Canonical terminal handoff persisted before direct delivery:
  `terminal-handoff-blocked.json`; handoff id
  `th1:4d0df8c177631d20257cfcb8b3419a09881dc3f0a05ded5b58050a396422dfcf`;
  canonical payload SHA-256
  `5fcb589b395875338b592bb6818c7bbac86f336edefa880fdc7e07667df576d1`.

## Blockers

- The home desktop is not GUI-isolated enough for the required Blender
  quit/reopen/second-visible-edit path while unrelated Simulator/microphone and
  system-overlay state is present. This lane must not interact with that
  unrelated UI and must not bypass the visible-GUI requirement with scripted
  geometry.

## Next Action

Parent recovery decision: resume Stage 0 in an isolated local desktop session
or alternate safe authoring host with no active Simulator/iPhone mirroring or
other task overlays. Reopen `control-path/roundtrip.blend`, perform the required
second visible Blender edit/save, then continue the Inkscape and Icon Composer
control paths.
