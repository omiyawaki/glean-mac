# Calibration 01 Status

Updated: 2026-08-11T07:18:45Z

## Lane

- Dispatch: `td1:3452e0740d07e05e05acba461a9f7d0488642ac21883b338fb1413e8cf8bc3e5`
- Lane: `icon-calibration-round-2-home-fork`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-round-2`
- Worktree: `/Users/miyawaki/tools/glean-mac`
- Monitor ledger: `monitor-glean-icon-calibration`
- Monitor row: active; exact child/monitor readback succeeded at `2026-08-11T07:03:28Z`

## Current State

- Phase: `authoring_stack_setup`
- Gate state: `in_progress`
- Terminal status: `BLOCKED`
- Next allowed action: `select_or_prepare_safe_direct_vector_authoring_path`
- Active work interval: `2026-08-11T07:03:28Z` onward
- Active substep: stopped during the Inkscape visible vector control path. Do
  not transition to Icon Composer or reference reconstruction until a safe,
  positively scoped direct vector-authoring path is selected or prepared.
- Parent consumption: acknowledged at `2026-08-11T07:18:45Z` with disposition
  `needs-user`. Successor is pending the user's choice of a direct
  vector-authoring recovery. Do not archive or resume autonomously.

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
- Recovery dispatch
  `td1:3452e0740d07e05e05acba461a9f7d0488642ac21883b338fb1413e8cf8bc3e5`
  supersedes the blocked terminal state only for continued execution. The
  blocked report, screenshot evidence, and terminal handoff payload remain
  preserved.
- User-cleared prompt: the user explicitly clicked "Don't Allow" on the
  confirmed Blender microphone prompt. A fresh Jump Desktop screenshot verified
  the permission prompt and stacked Blender-not-responding dialogs are gone.
- The live monitor row was updated in place and read back as exactly one active
  owner for child `019fef62-c249-7820-a477-4488817f02b0` and monitor
  `019fe4e6-80ea-7d50-9371-97436a4b5492` under contract
  `1761bd8ac338ecfeec210ee268a0ff6f4017853b25119f526eac623419a08e07`.
- Blender recovery pass:
  - Reopened
    `Resources/AppIconConcepts/Calibration/01/control-path/roundtrip.blend`
    visibly in a positively scoped Blender window.
  - Performed the required second direct GUI edit on the selected `Cover`
    object and saved through Blender.
  - Tracked `.blend` changed from
    `4a5f2b25253395473af8de856f50b4f7c4e5808e3b0bf8ea79b1e8ce02bc1b46`
    to
    `45111c5191364a59b2c4019110a87ddcf103c206a0b08833be496750450480b8`.
  - CLI inspection reported semantic-object survival for `PaperBlock`,
    `Cover`, `Camera_Icon`, and `Light`; details are in
    `control-path/CONTROL_PATH_REPORT.md`.
  - Rendered neutral clay, object-ID, silhouette, and wireframe passes under
    `.build/app-icon-calibration/01/control-path/blender-renders/`.
  - Blender's `roundtrip.blend1` backup was kept out of tracked source and
    moved to
    `.build/app-icon-calibration/01/control-path/blender-autosaves/roundtrip-after-second-edit.blend1`.
- Inkscape failure after one focused remediation:
  - Initial `sky.get_app_state` calls against `Inkscape` and
    `org.inkscape.Inkscape` timed out before a positively scoped document window
    could be identified.
  - Exact app-path targeting returned an AppleEvent timeout.
  - The one focused remediation terminated the stalled target Inkscape process
    and relaunched `/Applications/Inkscape.app`.
  - Post-remediation scoped read and a passive 20-second settle/read both still
    timed out.
  - No vector document was authored, and no scripted geometry was used to bypass
    the visible-GUI requirement.
  - Target Blender and Inkscape processes launched by this lane were closed
    after evidence was recorded.
- Canonical terminal handoff for the Inkscape blocker persisted before direct
  delivery: `terminal-handoff-inkscape-blocked.json`; handoff id
  `th1:2522e0525298913e8b76a6dce4bc0b4615f4e3a5e4f38a4ac1bdfd25cf7946a4`;
  canonical payload SHA-256
  `f5ac329b0bdea77b3a971e0c16330af04f9c984b5291c8019d8feb00fe224dbb`.
- Parent/orchestrator durable-consumption acknowledgement:
  handoff
  `th1:2522e0525298913e8b76a6dce4bc0b4615f4e3a5e4f38a4ac1bdfd25cf7946a4`
  was consumed in the parent thread with disposition `needs-user`. Branch
  `codex/icon-calibration-round-2` and all evidence must be preserved. Blender
  Stage 0 is independently audited as passed with nonblocking advisories.
  Successor remains pending the user's direct vector-authoring recovery choice;
  do not archive or resume autonomously.

## Blockers

- Inkscape does not currently provide a positively scoped app/window state to
  Computer Use on `home`. After the one focused remediation, the same app-scoped
  read failure repeated. Stage 0 cannot author the required vector round trip
  without violating the visible-GUI requirement.

## Next Action

Await the user's direct vector-authoring recovery choice. Preserve branch
`codex/icon-calibration-round-2` and all evidence. Do not archive, close the
monitor, or resume autonomously.
