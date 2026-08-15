# Calibration 02 Status

Updated: 2026-08-15

## Lane

- Recovery owner: parent/orchestrator thread `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Lane: `glean-icon-calibration-background-recovery`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Repair mode: parent-owned integration with synchronous target-free sidecars
- Superseded foreground child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-background-recovery`
- Worktree: `/Users/miyawaki/tools/glean-mac-worktrees/cal02-background-recovery`
- Monitor ledger: `monitor-glean-icon-calibration`
- Lifecycle note: historical runtime registration rows are preserved as
  evidence but are not reconstructed or treated as current execution authority.

## Current State

- Phase: `hybrid_headless_control_path`
- Gate state: `hybrid_complete`
- Terminal status: `HYBRID_IC_GUI_PIXELS_PASSED`
- Next allowed action: `begin_hybrid_reference_reconstruction`
- Design-session brief: `DESIGN_HANDOFF.md`
- Active work interval: completed the optional Icon Composer appearance
  pixel checkpoint of frozen `ArchivalPacket.icon` without replacing any
  shipping icon. Operational findings are now in `DESIGN_HANDOFF.md` so a
  later design session does not have to reconstruct them from this ledger.
- Active substep: captured Default, Dark, and Mono window screenshots
  through cua-driver session `cal02-ic-pixels`, restored Default, and hid
  Icon Composer again. Clear and Tinted are not GUI controls; they exist
  only as `ictool` renditions. Terminal stayed frontmost. Screen Recording
  TCC is still false, but window-scoped screenshots succeeded.
- Attempt: none active; `CAL02-A1` remains unconsumed. Icon Composer pid
  29333 is still running hidden after Hide.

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
  and `/Users/miyawaki/.codex/policies/macos-app-building.md` are absent. The
  `apple-app-build` skill's documented matching `.grok/policies/` fallback was
  applied; the Codex GUI-testing policy is present. App/runtime owns repairing
  the missing Codex policy cache.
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
- Historical invalid harness preflight `CP02-HARNESS-PREFLIGHT-01` started at
  `2026-08-11T14:09:06Z` and was previously mis-recorded as `CAL02-A1`.
  Parent/orchestrator recovery decision reclassified it because it began while
  the independent static audit was FAIL and exercised defective test
  infrastructure. It does not consume `CAL02-A1` or the focused-remediation
  budget. Commits `828cc81` and `499efaf`, logs, and blocker checkpoints are
  preserved as invalid harness provenance.
- The first preflight audit process failed because Blender did not place the
  Calibration 02 scripts directory on `sys.path`, so `cp02_contract` could not
  import. The local correction added the script directory to `sys.path` in the
  Blender helper scripts that import the shared contract. This remains
  preserved as pre-attempt harness evidence, not as a CAL02 attempt or
  remediation.
- Static pre-attempt audit rerun passed at `2026-08-11T14:12:09Z` after the
  import-path remediation; `git diff --check` also passed.
- `CP02-HARNESS-PREFLIGHT-01` stopped at `2026-08-11T14:12:55Z`. The guarded
  audit rerun failed in `cp02_contract.py` because Blender 5.2 `Object` lacks
  `delta_rotation_axis_angle`; the exact traceback is preserved in
  `.build/app-icon-calibration/02/logs/stage0-supervisor-CAL02-A1.jsonl` run
  `1786457543394-75828`. That same supervisor report also recorded
  `max sample gap exceeded 250 ms` with max sample gap
  `0.34513699999661185`. Prior safety evidence is therefore limited to
  `no activation observed; absence not proven` because the sentinel coverage
  was defective. Generated CP02 outputs from this preflight are excluded from
  acceptance.
- Blocker checkpoint:
  `Resources/AppIconConcepts/Calibration/02/checkpoints/CAL02-A1-blocker-01.json`.
- Recovery update at `2026-08-11T14:42:54Z`: resume pre-attempt hardening only.
  Required fixes include explicit collection reset, vector-only mask isolation,
  exact fixture topology, fail-closed datablock/transform/material/custom
  property/visibility/animation checks, Blender-5.2-supported identity checks,
  exact per-group SVG/bounds/stale-output validation, static PASS hash binding
  to every operative script and the compiled Swift supervisor, and a Stage 0
  driver gate that refuses stale static evidence before target invocation.
- Pre-attempt harness hardening patch completed target-free. Python syntax
  checks passed for all Calibration 02 scripts, and `git diff --check` passed.
- Native Swift supervisor self-test was retried twice after recompilation. Both
  target-free runs failed closed because unrelated foreground activation changed
  the exact baseline identity during `/usr/bin/true` and `/bin/sleep` sampling;
  the latest self-test report is
  `.build/app-icon-calibration/02/logs/focus-supervisor-selftest.json`, binary
  SHA-256 `5fefb6554f48f56708604779a64dfaa804af0e35efc516762d06a84b8cde5f4b`.
- Static audit regenerated at `2026-08-11T14:45:43Z` and failed only on the
  failed native supervisor self-test gate. The audit artifact is
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`
  and binds SHA-256s for every operative script plus the compiled supervisor.
- Hook-owned monitor row readback at `2026-08-11T14:46:01Z` matched exactly one
  active owner for child `019ff0e9-910d-7fd0-ae73-b562cfc2ac25`,
  parent/monitor `019fe4e6-80ea-7d50-9371-97436a4b5492`, dispatch
  `td1:db2edbbeaafee811cf0dd31e2966f0c4104180fa682c5d136e6554ee1e0a5cd0`,
  and lane `glean-icon-calibration-background-round-2`; classification is now
  `PRECISELY_BLOCKED`.
- Parent consumed handoff
  `th1:f7ed61b6418d71cd4f88f081cff4656495212066e1be3d90e3f03bcdb513d23b`
  at parent thread `019fe4e6-80ea-7d50-9371-97436a4b5492` with
  action `needs-user`. The user has been asked whether to permit recorded
  non-target foreground transitions while still failing on any target
  activation/window, or instead schedule a stable foreground interval. This
  lane remains unarchived and idle until that decision.
- User-approved successor dispatch
  `td1:6e02eab5cc95619f54060ef00bdb74967246091aee5a598f3832dfadfbc7e6a0`
  permits recorded non-target foreground transitions, including Finder or OSRS,
  as non-failures. Every transition must remain recorded. Target isolation is
  unchanged and still fails closed on Blender, Inkscape, or Icon Composer
  becoming frontmost, any target-owned onscreen finite positive-area
  alpha-greater-than-zero window, nil or malformed NSWorkspace/CoreGraphics
  state, probe stall over 500 ms, sample gap over 250 ms, session resign/sleep,
  target timeout, or target process error.
- Native Swift supervisor revised target-free for the approved policy. It now
  records baseline/final frontmost identity, activation events, target
  classification, focus-transition timeline, target-window rows, API latency,
  max sample gap, one-second grace, and probe FINAL receipt. Non-target
  foreground transitions are evidence and not failures; target frontmost,
  target activation, and target-owned onscreen windows remain fail-closed.
- Target-free native supervisor self-test passed at `2026-08-11T23:33:35Z`.
  Binary SHA-256:
  `0a794a15d49f5f23935c1864c85f688f113aa38ba24b9cd5d45a3a4aec032f61`.
  Passed checks include true command execution, 200-policy-sample sleep
  sampling, non-target focus transition allowed, injected target-frontmost
  matching fail-closed, injected target-window matching fail-closed,
  timeout/reaping, probe stall, report schema, unique per-command logs, and
  binary hash.
- Static pre-attempt audit regenerated and passed at `2026-08-11T23:33:48Z`.
  Artifact:
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`.
  The PASS binds SHA-256s for all 15 operative scripts plus the compiled Swift
  supervisor above, and the Stage 0 driver gate refuses stale, mismatched, or
  failed audit evidence before any target invocation.
- Target-free verification passed: `python3 -m py_compile` over all
  Calibration 02 Python scripts, `python3 -m json.tool` over the static audit,
  explicit policy-check assertions, `git diff --check`, and protected-path diff
  proof. No Blender, Inkscape, `ictool`, or Icon Composer process was launched
  in this successor turn.
- Parent consumed `AUDIT_READY` handoff
  `th1:749ec3f30b63e06754b7f8d33cc63cfaa483fcd7ea1d0a4231f9e26ad04c509b`
  with action `review`. Two independent read-only reviews rejected pushed
  commit `493c3f0`; preserve that commit and all evidence as the first reviewed
  checkpoint. `CAL02-A1` and its focused-remediation budget remain unconsumed.
- Review repair dispatch
  `td1:718018f5f707f7c47d1d79e01436b46ec499c913c377a2f93b6e443bfb2aa6e4`
  requires one target-free harness pass that repairs the native sentinel and
  CP02 contract findings, commits and pushes a coherent checkpoint, and stops
  at a new `AUDIT_READY` handoff for another independent review. Blender,
  Inkscape, `ictool`, and Icon Composer must not launch in this repair turn.
- Target-free review repair completed at `2026-08-12T00:13:45Z`. No Blender,
  Inkscape, `ictool`, or Icon Composer process was launched. `CAL02-A1` and
  its focused-remediation budget remain unconsumed.
- Native Swift supervisor was recompiled only through the target-free preflight
  script. Reviewed binary SHA-256:
  `82bce4467fd28107d14985a0eec9d97d5c0fba08d6826d86207b7a6c7f6600d4`.
  The runtime wrapper now refuses missing or hash-mismatched reviewed binaries
  and never recompiles.
- Native supervisor self-test passed target-free and now covers fail-fast
  sampled violations, target-at-baseline, target activation, target windows,
  nil/malformed NSWorkspace and CoreGraphics fixtures, owner-resolution
  failure, session resign/sleep, sample gap, probe stall, command error,
  report-write failure, full process-group reaping including child-plus-
  grandchild, unrelated-PID survival, unique run/report logs, and binary hash.
  Raw self-test JSON SHA-256:
  `e167bea6effb693f0a644466196aa99c1f3bac68999cf966ee44364afb63b83a`;
  JSONL SHA-256:
  `f513a6a1c854eb3e4b2edd64330cd2b7d98b925b03fbfbfb21b7e196e042e3de`.
- Stage 0 authorization was revised to a single target-capable driver:
  `verify_cp02_stage0.py`. Direct wrappers and standalone `verify_toolchain.py`
  require a per-run random token, reviewed static-audit hash, Stage 0 driver
  source hash, and live process ancestry. Negative gate tests passed
  target-free; report SHA-256:
  `cbaab9e0aa4b4ff4934257a9985beabb20a297f72e8619dfd425d4d864b2bbdc`.
- CP02 contract validation was hardened for curve `resolution_u` and
  `render_resolution_u`, curve/material animation data, actual
  `Material.diffuse_color` versus declared sRGB metadata, collection and
  view-layer visibility/exclusion, unsupported datablock stores, and full
  canonical one-handle state-diff enforcement. Serializer and mask renderer
  both share the same `validate_scene()` gate.
- Static audit regenerated and passed at `2026-08-12T00:12:58Z` with zero
  failures:
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`.
  The committed repair manifest is
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`.
- Parent independently reviewed pushed commit `d32fc00` with native-sentinel
  and CP02-contract reviewers; both returned FAIL. Preserve `d32fc00` and its
  evidence as the second rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- Second review repair dispatch
  `td1:ddfb10f94bd62642570d1e15df51fc500177ec9b4c8b2307561602823295eaa2`
  requires one more target-free harness repair. The repair must make
  `verify_cp02_stage0.py` the sole target-capable driver for a fresh
  attempt-scoped `CAL02-A1` DAG, make Stage 0 authorization non-mintable
  outside the live reviewed driver, remove production fixture reach, prove
  direct wrappers/standalone toolchain/direct supervisor/forged authorization
  fail before targets, harden post-spawn fail-fast and process-group evidence,
  bind attempt-scoped sentinel logs, make target identity fail-closed, and
  complete exhaustive Blender unsupported-store reset/validation.
- Target-free second-review repair completed at `2026-08-12T00:50:16Z`. No
  Blender, Inkscape, `ictool`, or Icon Composer process was launched.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- `verify_cp02_stage0.py` now allocates fresh attempt-scoped outputs and is the
  sole target-capable driver for the complete `CAL02-A1` command DAG:
  toolchain verification, CP02 blend create/audit/reopen/edit/audit,
  unrelated-3D isolation, deterministic serialization, vector-only mask,
  Inkscape query/export, alpha parity, and frozen `ArchivalPacket.icon`
  headless `ictool` renditions.
- Stage 0 authorization is now non-mintable outside the live reviewed driver
  process and binds the attempt id, attempt directory, O_EXCL sentinel log,
  git head, driver PID/start identity, static audit hash, command DAG hash, and
  one-time command IDs. Direct wrapper, direct supervisor wrapper, standalone
  toolchain, env-only forgery, import-and-mint forgery, and production fixture
  variable negative fixtures passed target-free.
- Native Swift supervisor target-free self-test passed with binary SHA-256
  `e14f3b5f4fb37f74fb4c2309c0b9097791340e7db52f5e2352a0bc25b82bdc87`.
  Raw self-test JSON SHA-256:
  `18ccf0e9174753c8cba0579fb999af872645f0e21cfd3358bf2ab3f756d51be8`.
  Negative gate JSON SHA-256:
  `cf3577c00f5484764a460211211b5187378e4d080fa31b4ebd588ea418526fa3`.
- Static pre-attempt audit regenerated and passed with zero failures. Artifact
  SHA-256:
  `467dd6b676b55ed16c5d8d919b6af9365a2d4e082d00647f58d3bdcdeacf0e04`.
  Repair manifest SHA-256:
  `3ef48d0c2211d2e4406e9caea4b34ccc35812d26bff3a02af9dc8d7aa380a851`.
- Parent independently reviewed immutable commit `f9008ab` with
  native-sentinel and CP02-contract reviewers; both returned FAIL. Preserve
  `f9008ab` and its evidence as the third rejected static checkpoint.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- Third review repair requirements: remove duplicate Stage 0 target
  invocations outside the declared DAG, make the compiled supervisor binary
  independently reject unauthorized production supervision before spawn, make
  fixture capabilities unavailable to ordinary production supervise mode,
  replace spoofable mint checks with stronger launch binding and per-command
  proof, scrub authorization/fixture variables from target environments,
  compare every sentinel report to reviewed source/binary/DAG/argv hashes and
  attempt paths, make target identity discovery fully fail-closed, strengthen
  post-spawn termination and process-group evidence, and preserve all
  previously correct CP02 gates.
- Third-review target-free repair completed at `2026-08-12T01:17:42Z`. No
  Blender, Inkscape, `ictool`, or Icon Composer process was launched.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- `verify_cp02_stage0.py` no longer duplicates Inkscape export/query or
  `ArchivalPacket.icon` `ictool` render invocations after the declared DAG;
  the post-DAG verifier reads and validates the exact DAG command results.
- The compiled Swift supervisor now independently rejects production
  supervision before spawning unless the live Stage 0 attempt authorizes the
  exact command. It validates fixture-free production mode, reviewed binary
  hash, wrapper path/hash, supervised argv hash, and consumes the
  per-command authorization through the static gate. Direct binary invocation,
  direct wrapper invocation, env-only authorization forgery, import/mint
  forgery, standalone toolchain, and fixture-forgery negative tests all fail
  before target launch.
- Target processes are spawned with a scrubbed allowlisted environment that
  excludes `CAL02` authorization, token, and fixture variables. Supervisor
  reports record only non-secret hashes and identifiers.
- Native Swift supervisor target-free self-test passed with binary SHA-256
  `b62fee5dff02763e1fc1572ee8bf3acf245f8e03aef3904bd505f24bc3b517f6`.
  Raw self-test JSON SHA-256:
  `4487c31497d5a0bb15f132022c0d2cbdfa90304ed56df670125b32e996a4fc58`.
  Raw self-test JSONL SHA-256:
  `21f141ecaf5cf3a9857134e12de7b31a5d8aedf0e7c4ba20490c7596083b7f5a`.
  Negative gate JSON SHA-256:
  `8baab8e6868e0767914b99041120004818d629f0bb9859a097b3e8dbef34385e`.
- Static pre-attempt audit regenerated and passed with zero failures. Artifact
  SHA-256:
  `1a011792b37c5fe879b9bae93424aa1c746f2e28633585b9a374ff3a4585c203`.
  The PASS binds 19 operative script hashes, the compiled supervisor hash,
  the raw self-test evidence hash, and the negative-gate evidence hash.
- Parent independently reviewed immutable commit
  `495c8af4534ce28199366ca50068a697db821105`; two read-only reviewers
  returned `REVIEW_NEEDS_FIX`. Preserve `495c8af` and all prior rejected
  checkpoints as immutable history. `CAL02-A1` and its focused-remediation
  budget remain unconsumed.
- Fourth-review target-free repair completed at `2026-08-12T02:08:42Z`. No
  Blender, Inkscape, `ictool`, or Icon Composer process was launched, and no
  `CAL02-A1` attempt directory was created by this repair turn.
- Toolchain execution is now flattened. `verify_cp02_stage0.py` owns the exact
  target DAG, including Blender/Inkscape/`ictool` version/help rows;
  `verify_toolchain.py` is a pure validator of already collected supervised
  target outputs plus non-target plist/signature/cask/hash evidence.
- Target authority is no longer a mutable JSON file, environment token, or
  importer-mintable path. The sole production route is
  `verify_cp02_stage0.py -> focus_supervisor --auth-fd <fd> -> target`, with a
  one-shot per-command inherited-FD JSON capability consumed by the compiled
  supervisor before spawn. Direct wrappers are disabled tripwires.
- The probe fixture channel is closed to production. Direct `--probe` requires
  a private stdin-pipe `PROBE_AUTH` message from the supervisor, and ordinary
  production supervision rejects all fixture and old `CAL02_STAGE0_AUTH*` /
  `CAL02_STAGE0_COMMAND*` variables before spawn.
- Native supervisor self-test passed target-free with binary SHA-256
  `4914b9a9cbe3487aeb634bab1880be9091cec464d81e3e2a093b0ab2c1dd74bf`.
  Raw self-test JSON SHA-256:
  `86e9e36548fc5d006e040f2e268ff9a3e86898aa97adf485150d773f1ad1e9db`.
  Negative gate JSON SHA-256:
  `cf3767dda2224edf11866a7cbfd610bcf16c30c359c7372a098b465e889420d2`.
- Static pre-attempt audit regenerated and passed with zero failures. The
  final static-audit SHA-256 is bound in
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`
  and in the terminal handoff payload to avoid a circular STATUS/audit hash.
  The PASS binds the inherited-FD authorization graph, the pure toolchain
  validator, exact SVG semantic checks, the frozen
  `ArchivalPacket.icon` manifest, current operative script hashes, compiled
  supervisor hash, raw self-test evidence, and negative-gate evidence.
- Frozen proof manifest added at
  `Resources/AppIconConcepts/Calibration/02/review/frozen-proof-manifest.json`.
  Future Stage 0 must fail before any `ictool` launch if the
  `Resources/AppIconConcepts/ArchivalPacket.icon` package bytes, inventory, or
  expected hashes differ.
- Target-free process inventory proof is preserved at
  `.build/app-icon-calibration/02/logs/target-free-process-inventory.json`
  with status `passed`; no matching Blender, Inkscape, `ictool`, or Icon
  Composer target process rows were present after verification.
- Parent consumed handoff
  `th1:8dcf7b850f26652559a1ec83ddb35f09272e5c76bb61a70178d09b3c63f5c99d`
  with action `fix` after both independent reviewers rejected immutable commit
  `e81c445f866ad10786fa2cc634d258c405da3d81`. Preserve `e81c445` and all
  earlier rejected checkpoints as immutable provenance. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- Fifth-review target-free repair replaces the rejected Python/Swift
  capability architecture with one reviewed native production launcher:
  `.build/app-icon-calibration/02/bin/cal02_stage0_launcher`. The production
  binary accepts only `--attempt-id` and `--output-root`, owns the fixed
  `CAL02-A1` DAG internally, rejects fixture/authorization environment
  variables, and exposes no arbitrary target argv, probe mode, public
  authorization mint path, or caller-authored command rows.
- Test fixtures are compile-separated into
  `.build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest`; the
  production build refuses fixture variables and contains no production
  fixture entrypoint. Direct Blender/Inkscape/`ictool` wrappers are denial
  guards only, and `verify_cp02_stage0.py` / `verify_toolchain.py` are pure
  validators of future native-launcher reports.
- Native launcher source SHA-256:
  `4fac613c67d8b5c886b3d06a9ded8c3987f82a6421eba499eef4d5763042ae80`.
  Production binary SHA-256:
  `627f55906c0e518bdb5c5bb18f481a8cd2324834a01b0926e3918d1adf9b6d04`.
  Test binary SHA-256:
  `5ac3b57f9545a730d2d37b63d9a901e057eb204546b007a506bfe0b038fa9d9d`.
  Frozen normalized DAG SHA-256:
  `69d161f444e3f0396a44c6949eb576febdded3fac18b38873345f34f63254ded`.
- Target-free native self-test passed with JSON SHA-256
  `04a4b3078b3b41e2b03d75679e770e6861211280861f0117ed5a2333ed8b369e`.
  Static negative-test report passed with JSON SHA-256
  `9d72509aa0cc8320e15db4f5c1da4f6cd1018230ccf7f8166beede9a90679cc4`.
  Target-free process inventory passed with JSON SHA-256
  `51b94fe112438b7323a2e5362734a229169c08b286ac8c8171f1be352efcea7c`.
- Static audit and final review/content manifests are regenerated after this
  status entry so the native launcher can bind the current script, binary,
  frozen-proof, self-test, negative-test, process-inventory, workflow, and
  status hashes without relying on stale `e81c445` evidence.
- Parent consumed the fifth repair handoff with action `review`, then both
  independent read-only reviewers rejected immutable commit
  `e0a430d3e66b54a97bf3da3e6c054b31e0ab67bd`. Preserve `e0a430d` and all
  earlier rejected checkpoints as provenance. Record `REVIEW_NEEDS_FIX`;
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- Sixth-review target-free successor repair is bounded by dispatch
  `td1:8f40ad67dc7e0e0b9c82c6a3fd3752a7f907b80d5a8d9a71c4a41fd2e44b882a`
  and contract
  `890862803c706356d93a49b48466c6ba0c497937455ee2c48d0727cdc9513372`.
  The repair keeps production collapsed to one native Stage 0 launcher, moves
  strict target-free toolchain metadata and frozen-proof checks before every
  future target row, adds O_EXCL attempt/report/consumption-lock semantics,
  establishes child process groups with `posix_spawn` before exec, records
  activation/session observers and target-window/process discovery failures as
  immediate violations, and upgrades post-run validators to enforce CP02
  acceptance outputs rather than zero exit alone.
- Target-free compile, measured native self-tests, static negative fixtures,
  process inventory, static audit, static-gate readback, Python syntax checks,
  protected-path proof, and `swift test` passed for the sixth repair. No
  Blender, Inkscape, `ictool`, or Icon Composer process is launched in this
  successor turn. Final evidence hashes are bound in
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`
  and
  `Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json`.
- Parent consumed handoff
  `th1:f934f2762b0e8c7aad7e7344ebcf62f99bb90d230d3e1bb05c0f0b0dfd38badb`
  with action `review`, then both independent read-only reviewers rejected
  immutable commit `6cdd4bef566b6ac2d6d4f6c72d49a99a9cf137c7`. Preserve
  `6cdd4be` and all earlier rejected checkpoints as provenance. Record
  `REVIEW_NEEDS_FIX`; `CAL02-A1` and its focused-remediation budget remain
  unconsumed.
- Seventh-review target-free successor repair is bounded by dispatch
  `td1:5e8d33a7cdf9ae01f72cc658d557b2f0d8535d65d3f638931fd1fdaaa3caf3f6`
  and contract
  `4e2a676d7005209343071f1c1edd0d5564cc24195a3a130958d5825bea9b757f`.
  The repair makes post-run acceptance mandatory by adding fixed DAG rows for
  real parity production, pure toolchain validation, and full CP02 validation;
  replaces thin native audit reports with a shared canonical state/delta schema;
  validates review/Paper/Cover SVGs across all determinism, reopen, and
  unrelated-3D passes; uses a round-level O_EXCL `CAL02-A1` consumption lock
  outside timestamped attempt directories; and adds no-follow/fsynced evidence
  writes for attempt reports and locks.
- Target-free compile, measured native self-tests with distinct harmless
  fixture argv, static negative fixtures, continuous process inventory,
  static audit, Python syntax checks, and protected-path proof pass for this
  seventh repair. No Blender, Inkscape, `ictool`, or Icon Composer process is
  launched in this successor turn. Final evidence hashes are bound in
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`
  and
  `Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json`.
- Clean pushed checkpoint `a1d6a92` produced a fully passing nine-command
  target-free bundle under nonce `440362900b5a404e8792558890a19011`, with
  662 samples, maximum observed sample gap 0.199081 seconds, an unchanged
  two-process Icon Composer baseline, and an unchanged empty `CAL02-A1`
  namespace. The independent checker correctly rejected that bundle because
  its exact expected native-check inventory omitted the measured
  `pre_existing_target_process_baseline_unchanged` row. This is a static
  evidence-schema correction only; the bundle grants no authority and does
  not consume `CAL02-A1` or its remediation budget.
- Parent consumed handoff
  `th1:9d8f38636b232ceb065f19a0a54d612fcc7964a8999a86376ed4325271400dd0`
  with action `review`, then both independent read-only reviewers rejected
  immutable commit `ecd1e8a98ff55255988e6ec93d205ba56a998d79`. Preserve
  `ecd1e8a` and all earlier rejected checkpoints as provenance. Record
  `REVIEW_NEEDS_FIX`; `CAL02-A1` and its focused-remediation budget remain
  unconsumed.
- Eighth-review target-free successor repair is bounded by dispatch
  `td1:1bf7d23eecf004920868ddc4e940f2b495223e7897355d675ffe06bbf29b3a34`
  and contract
  `b50a4b5b0640f392e5e0234c1d8872b4b43cdf0753ff4dbe6c76ec90b9b2f0c4`.
  The repair removes the self-referential validator-row contradiction, fixes
  exact `git ls-tree -z` frozen-proof parsing, validates compound cubic SVG
  subpaths and cubic-extrema semantic bounds, recomputes parity metrics from
  source masks, recomputes canonical state deltas from state documents, records
  unrelated-3D probe mesh changes, revalidates immutable reviewed-state
  bindings during the future run, and tightens report/log/hash validation.
- Target-free compile, measured native self-tests with distinct harmless
  fixture argv, static negative fixtures for row sets, ls-tree parsing,
  compound SVG grammar, cubic bounds, parity, and canonical deltas, continuous
  process inventory, static audit, Python syntax checks, static-gate readback,
  protected-path proof, and `swift test` are regenerated for this eighth
  repair before handoff. No Blender, Inkscape, `ictool`, or Icon Composer
  process is launched in this successor turn. Final evidence hashes are bound
  in `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`
  and
  `Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json`.
- The clean checkpoint `4f67ee7144aa5f3d2fdd730b2149df47544ee812`
  and its nonce-bound sealed preflight were rejected by two fresh independent
  reviewers. The contract reviewer found the Blender version row lacked the
  required background-safe flags. The native reviewer found palette protection
  missing from runtime revalidation and a pre-observation double-fork/setsid
  escape not closed by polling alone. Preserve `4f67ee7` and the sealed bundle
  as rejected evidence; neither consumes `CAL02-A1` or its remediation budget.
- The successor repair remains strictly target-free. The fixed DAG enforces
  reduced-priority Blender `--background --disable-autoexec --python-exit-code
  1 --threads 2` on every Blender row. Runtime protection derives an exact
  untracked-aware inventory including `Resources/AppIconConcepts/Palettes`.
  Thirty-one external target rows execute inside the fixed Apple-signed
  `/usr/bin/sandbox-exec` profile `(deny process-fork)`; three pure Validation
  rows retain bounded tracked-descendant cleanup.
- Target-free native evidence now measures immediate fork denial plus an
  observed descendant that calls `setsid`, reparents to PID 1, and is then
  identified and reaped. The 24 measured checks plus frozen-DAG hash, nine
  distinct harmless scenarios, 50 negative fixtures, Python syntax/unit tests,
  `git diff --check`, and the 230-test Swift suite pass. The two pre-existing
  user-owned Icon Composer identities stayed unchanged, no target was launched,
  and protected shipping/app/palette/frozen-proof paths have no diff.
- Immutable checkpoint `5ce23915865d43b3fc8f6fc05a17a06db38f0120`
  and sealed target-free preflight
  `preflight-711c104efde848d283655aa1f8015533` passed both fresh independent
  contract and native reviews. The parent created and verified the signed
  one-use authorization, but the launcher rejected it before nonce
  consumption, round lock, attempt directory, or target launch because
  Foundation serialized the plan's `0.05` sample interval as
  `0.050000000000000003`. Python and Swift therefore disagreed only on the
  full-plan SHA while agreeing on the exact command-DAG SHA.
- Preserve `5ce2391`, its bundle/verdict/authorization evidence, and
  `.build/app-icon-calibration/02/locks/CAL02-A1.pre-attempt-failure.32257.json`
  as rejected pre-attempt provenance. This is not `CAL02-A1` and consumes
  neither the attempt nor its focused-remediation budget; the failure report
  records `target_invocations_started: false`, the attempt namespace stayed
  empty, and the exact two-process user-owned Icon Composer baseline was
  unchanged.
- The target-free successor canonicalizes the complete tracked plan and its
  command child through one recursive typed JSON tree before hashing. Native
  self-test, static audit, sealed-bundle checker, and negative-report parser now
  require the observed Swift full-plan SHA to equal the independently computed
  Python SHA. No target or production launcher is used to verify this repair.
- Immutable checkpoint `e80cac10b6c95fb8ac8e96a3c9ac549772bd8064`
  fixed that canonical hash and was pushed cleanly. Its first target-free seal,
  `preflight-8a59397a09244811bfb6cb3d2cd83b17`, then failed before the first
  preflight command because the empty-attempt check counted the preserved
  `CAL02-A1.pre-attempt-failure.32257.json` receipt as an active attempt lock.
  The exact target baseline stayed unchanged and no target or production
  launcher ran.
- Preserve that failed seal as harness evidence. The successor now defines the
  `CAL02-A1` namespace as actual `CAL02-A1*` attempt directories plus the exact
  round-consumption lock `CAL02-A1.consumed.lock.json`; historical pre-attempt
  failure receipts remain durable evidence but do not make the attempt look
  consumed. Pure fixtures prove both the exclusion and the real-lock gate.
- Immutable checkpoint `455b436b7f119c1a6cbf1ec49d06e6e434525d65`
  and target-free seal `preflight-2de65449eda2460294ddf86beec0ba28`
  passed both fresh independent reviews. The signed launch then failed closed
  before nonce consumption, round lock, attempt directory, or target launch
  when unrelated PID 1504 exited between the kernel PID-table read and
  `proc_pidpath`. Durable receipt
  `.build/app-icon-calibration/02/locks/CAL02-A1.pre-attempt-failure.87689.json`
  records `failed_before_attempt_directory` and
  `target_invocations_started: false`.
- Preserve `455b436`, its two seals, reviews, authorization, and failure receipt.
  This remains pre-attempt provenance and consumes neither `CAL02-A1` nor its
  focused-remediation budget. The successor retries `proc_pidpath` boundedly,
  skips only when a second kernel identity read proves exit or PID reuse, and
  continues to fail closed for any still-live unresolved process identity.
- The successor now binds successful target main-executable reads to one
  `TASK_AUDIT_TOKEN` pidversion, uses a complete executable-region walk only
  when that main path is unresolved or deleted, retries transient zero-size
  region markers boundedly, and treats short identity reads as absence only
  when a separate kernel probe proves exit or PID reuse. Python preflight and
  native launch-time observers enforce the same policy.
- The target identity contract is explicitly `target-owned-process-v1`: a
  stable execution whose main executable, bundle identity, or process identity
  belongs to Blender, Inkscape, Icon Composer, or `ictool`. An unrelated host
  that merely maps target-bundle code is not target-owned and is outside the
  sentinel target definition. A complete continuous VM-map ban cannot meet the
  250 ms sample budget with unprivileged libproc; `proc_listpidspath` was
  measured and rejected because it reports open references rather than mapped
  executable code. The fixed no-fork envelope continues to prevent launched
  targets from creating unowned descendants.
- Clean pushed checkpoint `82d7631acba14e7fdda0ce5ab5588426a68cac58`
  passed its source-level target-identity review. Fresh target-free seal
  `preflight-5f757af2ca8449edba90963e305242b0` then failed closed after
  four of nine preflight commands: transient completed-but-unreaped preflight
  children had no `PROC_PIDTBSDINFO` row even though `kill(pid, 0)` still
  succeeded. The observer conservatively reported them as unresolved live
  processes, and the seal stopped without running the production launcher or
  any target tool.
- Preserve that failed seal as evidence and never reuse its nonce. The narrow
  repair adds exact `KERN_PROC_PID` zombie confirmation bound to PID and start
  time. Absence is accepted only after two stable `SZOMB` rows, or after a
  zombie-to-reaped transition with a fresh `kill(pid, 0)` `ESRCH` result;
  live, reused, partial, malformed, or ambiguous identities still fail closed.
  The continuous observer now stops after the first identity, cadence, stall,
  or baseline failure; emits one finite-timing row; and appends every immutable
  checkpoint label at most once.
- Forty-seven target-free Python fixtures, a live neutral zombie/reap probe, a
  200-child observer churn probe, Python syntax checks, `git diff --check`, and
  one independent read-only re-audit pass. The exact user-owned Icon Composer
  baseline remains PIDs 20185 and 73740; protected paths remain unchanged;
  `CAL02-A1` and its remediation budget remain unconsumed.
- Immutable checkpoint `38496d5b3b25cbd93086e2d2f087643c6f1c201d`
  was pushed cleanly. Fresh target-free seal
  `preflight-d1b466b12a734e3b9e56c7716101969c` then failed closed after six
  of nine commands when one short-lived checkpoint child was sampled between
  libproc BSD-row removal and its kernel zombie/reap transition. The observer
  stopped at the first error; all six recorded commands passed, the maximum
  sample gap was 0.098085 seconds, and no production launcher or target ran.
- Preserve that failed seal and never reuse its nonce. The successor performs
  four bounded lifecycle probes after a zero BSD read, binding every kernel or
  recovered BSD row to the first exact PID/start identity. It accepts only a
  recovered full BSD row for normal classification, two identical same-start
  zombie rows, or a fresh kernel-confirmed reap; persistent live ambiguity and
  PID reuse remain fail-closed. Fifty target-free fixtures, including
  live-to-zombie, live-to-recovered-BSD, and live-to-reused-zombie cases, plus
  a 1,000-child continuous churn probe now pass.
- 2026-08-14 pickup: worktree
  `/Users/miyawaki/tools/glean-mac-worktrees/cal02-background-recovery` was
  recreated at immutable commit `d45eaf13` / tree `64fc859a`. The exact
  beta-4 DMG was hardlinked from the main checkout and SHA-verified
  `46d1ad52054d75269d42615975e0ff1581a6c45c8fb1d38f9aec8f8160679e06`. The
  prior `CAL02-A1.pre-attempt-failure.99245.json` receipt was not found.
  User-owned Icon Composer PIDs 20185 and 73740 were already gone. The
  target-owned-process observer still fail-closes on Tailscale helper PID
  827 (`io.tailscale.ipn.macsys.tssentineld`). User then authorized
  continuation without the old gates and a closed Icon Composer baseline.
- 2026-08-14 cua-driver probe (`session=cal02-framework-probe`,
  `capture_scope=window`, Accessibility granted, Screen Recording denied):
  Terminal pid 8480 stayed frontmost throughout. `launch_app` by
  `bundle_id=com.apple.IconComposer` started the wrong binary
  (`Xcode-27-beta.app/.../Icon Composer.app`). `launch_app` by name
  `Icon Composer 2 Beta` started the pinned
  `~/Applications/Icon Composer 2 Beta.app`. Both launches created a
  visible on-screen license sheet (572x436) without making Icon Composer
  frontmost. The AX tree is usable (Agree/Disagree and license text).
  Background `cmd+q` did not quit the license sheet; an AX press on
  Disagree returned `AXError -25204` but the process then exited. cua-driver
  documents no background path for Blender's OpenGL/GHOST viewport.
  Headless `ictool --version` (2.0 / 121), `blender --background --version`
  (5.2.0 LTS), and `inkscape --version` (1.4.4) succeeded with Terminal
  still frontmost. Probe receipt:
  `.build/app-icon-calibration/02/recovery/2026-08-14-cua-driver-framework-probe.json`.
- 2026-08-15 hybrid control path: Blender `--background` created
  `Resources/AppIconConcepts/Calibration/02/control-path/cp02-control.blend`
  (before-edit, SHA-256
  `7bc0ee6db3f0749b88dbe212087de9e9e5c05a15841c9844ad90d8ddae19b43f`).
  Audits passed for before, reopen-before, after-one-handle (exact declared
  handle delta), reopen-after, and after-unrelated-3D. Deterministic SVGs:
  `vector/cp02-review.svg`
  `1ea4f0c46acc7899ccac584575ad44ed86cc605aa999a9591f7259a9e522e03f`,
  `vector/Paper.svg`
  `d03d39dd88102b38346a6ff9cfd19961f2b7dbcd3fc0f3b724e5316e1fe9a4f2`,
  `vector/Cover.svg`
  `c9b450a71a347354281cfc8fa127ae05a401aaf7bfcb390a85fafc04274d0adc`.
  A second serialize from the unrelated-3D blend produced identical SVG
  hashes. Inkscape CLI queried the review SVG without leaving a process or
  changing frontmost. Working copies remain under
  `.build/app-icon-calibration/02/hybrid-control-path/`. No Icon Composer
  or `ictool` process ran.
- 2026-08-15 hybrid parity and `ictool`: Blender `--background` rendered a
  4096 RGBA vector-only mask; Inkscape CLI exported the review SVG at
  1024/128/32/16/4096. Producer parity passed with IoU
  `0.9997287728822196` and output-pixel boundary discrepancy `1`. An
  independent verifier recomputed the same metrics with zero failures.
  Pinned `ictool` (`4b50b1ad7e24d8547c2d3cafda88b2c5c1a77dae0d24451849f4dd69f86fe7af`)
  exported Default, Dark, ClearLight, ClearDark, TintedLight, and
  TintedDark generation-27 macOS 1024 px renditions of frozen
  `ArchivalPacket.icon`. Hashes live in
  `control-path/hybrid-parity-ictool.json`. PNG working copies remain
  untracked under `.build/app-icon-calibration/02/hybrid-control-path/`.
  Frontmost stayed Terminal; no leftover target process.
- 2026-08-15 cua-driver Icon Composer GUI checkpoint
  (`session=cal02-ic-gui-checkpoint`, `capture_scope=window`): launched
  `Icon Composer 2 Beta` by name as pid 29333
  (`~/Applications/Icon Composer 2 Beta.app`, executable SHA-256
  `85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91`).
  Clicked Agree on the license sheet, then opened
  `Resources/AppIconConcepts/ArchivalPacket.icon` via `launch_app` urls.
  AX outline listed Front Binding, Front Wrap, Dense Paper Mass, Top Leaf,
  Compressed Page Edges, Paper Block, Archival Folio, Lower Front Cover,
  Rear Folio Cover, Rear Binding, and Rear Wrap. Preview controls exposed
  iOS/macOS, Default/Dark/Mono, and Design Generation 26/27. Background
  AX press selected Dark, then Default was restored. Background `cmd+w`
  did not close the document. Hide via `Icon Composer > Hide Icon Composer`
  removed the on-screen window; the process remains hidden. Frozen icon
  git status stayed clean. Receipt:
  `control-path/hybrid-ic-gui-checkpoint.json`.
- 2026-08-15 cua-driver Icon Composer appearance pixels
  (`session=cal02-ic-pixels`, `capture_scope=window`): unhid the same
  pinned pid 29333 document window 152091 (`ArchivalPacket.icon`,
  998x400 at 730,650) without making Icon Composer frontmost. Window
  screenshots of Default, Dark, and Mono were written under
  `.build/app-icon-calibration/02/hybrid-control-path/gui-appearances/`.
  Hashes: Default/Default-restored
  `ff42190856df1a49420e5abf9bfaa7e6b1ee38c2f69cbfcc64712fb77b8777c8`,
  Dark
  `80ced3b4c8023fa195d077212c1fdacc1d8b05ebf097e0c8a94754d727a1c8d7`,
  Mono
  `7483a1d2a207719b9f510472c0dae93608d162106bc751ff821a479ffbb25310`.
  Default restored Selected with Fill System Light; GUI appearance
  controls are only Default/Dark/Mono. The document was not modified.
  Hide via `Icon Composer > Hide Icon Composer` left pid 29333 running
  with `visible=false` and no on-screen windows. Terminal stayed
  frontmost. Receipt:
  `control-path/hybrid-ic-gui-pixels.json`.

## Storage Disposition

- Cleanup manifest id: `cleanup-cal02-background-round-2`
- Cleanup owner: `parent-orchestrator-after-user-gate`
- Storage disposition: `preserve-active-calibration-evidence`
- Cleanup state: `cleanup_not_allowed_yet`
- Archive blocker: hybrid control-path, parity/`ictool`, AX, and
  appearance-pixel evidence is complete and must stay preserved. Do not
  clean `.build` receipts or the hidden Icon Composer process without a
  user gate.

## Blockers

- cua-driver Screen Recording TCC is still false. Window-scoped
  screenshots of Icon Composer succeeded anyway; official Screen
  Recording remains ungranted if later desktop-scope work needs it.
- A leftover Cua Driver fullscreen overlay (pid 53628, window 150919,
  1728x1084) is still listed on-screen. The driver refuses operations
  that target its own authorization process, so this lane cannot dismiss
  it. The user can hide or quit that overlay if it covers OSRS.
- `launch_app({bundle_id:"com.apple.IconComposer"})` is unsafe for this
  lane because LaunchServices can start Xcode's Icon Composer instead of
  pinned beta 4. Launch by the exact name `Icon Composer 2 Beta`.
- Icon Composer still presents a first-window license sheet. Do not click
  Agree unless the user wants that GUI session; `ictool` does not need it.
- The old target-owned-process observer still fail-closes on Tailscale
  `tssentineld`. Do not use that observer as a gate for the hybrid path.

## Next Action

Start the disposable Smithsonian-or-Smead reconstruction from
`DESIGN_HANDOFF.md` in this worktree. Optional cleanup: quit hidden Icon
Composer pid 29333 from the Dock, and dismiss the Cua Driver fullscreen
overlay if it is covering the desktop. `CAL02-A1` is still not required.
