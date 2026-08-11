# Calibration 01 Status

Updated: 2026-08-11T06:22:30Z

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
- Next allowed action: `verify_remote_authoring_stack`
- Active work interval: `2026-08-11T06:00:00Z` onward
- Active substep: continue the three Stage 0 direct-manipulation round trips
  after this dossier-audit reconciliation is committed and pushed. Do not
  transition to reference reconstruction until all three Stage 0 GUI round
  trips pass and are inspected.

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

## Blockers

- None after the dossier-audit reconciliation is pushed. Stage 0 remains
  in-progress and cannot transition to reference reconstruction until all three
  direct-manipulation round trips pass.

## Next Action

Continue the three Stage 0 direct-manipulation round trips. Active GUI substep:
finish the Blender control-path round trip from the positively scoped
`/Applications/Blender.app` window by setting the selected `Cover` transform,
saving `control-path/roundtrip.blend`, reopening it, making a second visible
edit, and only then using CLI inspection/render evidence.
