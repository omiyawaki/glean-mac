# Glean Icon Round 2 - Background-First Calibration

Calibration 02 supersedes Calibration 01 for execution. Calibration 01 remains
preserved foreground-control evidence; it is not deleted, rewritten, or treated
as failed craft. The current lane runs only background-safe commands because the
visible desktop is owned by OSRS work.

## Authority

- Recovery owner: parent/orchestrator thread `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Lane: `glean-icon-calibration-background-recovery`
- Parent/monitor thread: `019fe4e6-80ea-7d50-9371-97436a4b5492`
- Repair mode: parent-owned integration with synchronous target-free sidecars
- Superseded foreground child thread: `019fef62-c249-7820-a477-4488817f02b0`
- Branch: `codex/icon-calibration-background-recovery`
- Worktree: `/Users/miyawaki/tools/glean-mac-worktrees/cal02-background-recovery`
- Current gate: `background_authoring_stack_setup`
- Next allowed action: finish a clean, immutable, sealed target-free checkpoint;
  then obtain two independent read-only PASS verdicts
- Vector authority: `blender_native_2d_curves`

Earlier durable children and checkpoints remain historical evidence. They are
not the current execution authority and must not be resumed merely because a
sidebar session remains visible. The parent owns the active repair directly to
avoid further ambiguous session names and runtime-registration drift.

This calibration does not authorize a Glean icon candidate, palette work,
material treatment, shipping icon replacement, app source changes, packaging
changes, or changes to `/Users/miyawaki/tools/apple-app-tools`.

## Background-Only Invariants

- Do not activate, visibly launch, click, type into, or otherwise take foreground
  control of Blender, Inkscape, or Icon Composer. Non-target foreground changes
  are recorded and permitted.
- Blender must run only with `--background`, `--disable-autoexec`,
  `--python-exit-code 1`, reduced priority, and no more than two render threads.
- Inkscape is CLI-only.
- Icon Composer GUI is forbidden until the parent explicitly schedules the final
  checkpoint. The bundled `ictool` may run headlessly.
- Pre-existing user-owned Icon Composer processes are a frozen baseline. The
  target-free gate neither launches nor terminates them and fails if their exact
  process identities change.
- No paid tools, accounts, browser canvases, Penpot, Paper.js, SVGEdit,
  Graphite, Krita, Figma, Blender add-ons, MCP tools, autotrace, raw-SVG
  authoritative geometry, aesthetic parameter sweeps, or candidate matrices.
- Restricted reference pixels remain only under `.build/app-icon-calibration/02/`.

## Apple Guidance And Policy Gap

The advertised Codex policy path
`/Users/miyawaki/.codex/policies/apple-app-icon-design.md` is absent. This
cache/policy gap is recorded in `toolchain-lock.json`. The `apple-app-build`
skill's documented shared-provider fallback was applied from the matching
`.grok/policies/apple-app-icon-design.md` and
`.grok/policies/macos-app-building.md` copies; the Codex GUI testing policy was
available at its advertised path. App/runtime owns repairing the missing Codex
policy cache. Current Apple primary guidance was checked from Apple Developer
sources on 2026-08-11:

- https://developer.apple.com/design/human-interface-guidelines/app-icons
- https://developer.apple.com/videos/play/wwdc2025/361/
- https://developer.apple.com/videos/play/wwdc2026/8012/

The operative guidance for this lane is: begin from intent and a visual
metaphor, keep source artwork flat, opaque, simple, layered, and square on the
1024 canvas, use scalable SVGs where possible, avoid exporting masks or simple
background fills as artwork layers, preview across default/dark/clear/tinted
appearances, and keep Icon Composer downstream of deliberate vector/source art.

## Tracked Artifact Contract

Tracked artifacts live under `Resources/AppIconConcepts/Calibration/02/`:

- `README.md`, `STATUS.md`, `toolchain-lock.json`
- `cleanup-manifest.json`, `review-manifest.json`
- `control-path/` native control-path sources and reports
- `reference/reference.json`, `reference/landmarks.json`, `reference/render-spec.json`
- `construction-map.yaml`
- `checkpoints/` attempt reports and failure maps
- `vector/` flat-reduction sources and audits
- `review/` redacted craft-board metadata and independent-review notes
- `scripts/` deterministic background helpers

Untracked evidence lives under `.build/app-icon-calibration/02/`:

- target-command focus/window sentinel logs
- toolchain command transcripts
- restricted source pixels, crops, overlays, and comparison boards
- temporary renders, exports, masks, parity images, and Icon Composer renditions

## Stage 0 Definition

Stage 0 passes only when all of the following pass without GUI activation:

1. A focus/window sentinel records baseline, final identity, activation events,
   and the full foreground-transition timeline for each target command. Recorded
   transitions among non-target applications such as Finder or OSRS are
   permitted. It fails closed if Blender, Inkscape, or Icon Composer becomes
   frontmost; if any target-owned onscreen finite positive-area
   alpha-greater-than-zero window appears; if NSWorkspace/CoreGraphics state is
   nil or malformed; if the probe stalls over 500 ms; if any sample gap exceeds
   250 ms; on session resign or sleep; on target timeout; or on target process
   error.
   Here, a target process means a stable PID/start execution whose owned main
   executable path, enclosing bundle identity, or process identity is one of
   the reviewed Blender, Inkscape, Icon Composer, or `ictool` targets. A
   still-live process whose main path cannot be resolved is inspected through
   an audit-token/pidversion-bound complete executable VM-map walk and remains
   fail-closed on uncertainty. Merely mapping target-bundle code into an
   otherwise unrelated host does not make that host target-owned and is not a
   sentinel target. The reviewed no-fork envelope prevents each launched
   target row from creating unowned target descendants.
2. Blender background creates, saves, quits, reopens, edits, and resaves the
   native `CP02 - CONTROL PATH, NOT ARTWORK` `.blend` fixture.
3. The `.blend` contains literal scene-root collections `REFERENCE_3D`,
   `CAMERAS_AND_LANDMARKS`, and `ICON_VECTOR`. `REFERENCE_3D` contains one
   sanctioned unrelated 3D probe whose edit must not affect vector audit or SVG
   hashes. `ICON_VECTOR` contains ordered child material-group collections.
   Every layer and path has immutable semantic IDs, unique explicit order
   fields, validated solid sRGB fill metadata, and Blender 5.2 native
   `Curve.fill_rule` plus `CDT` `Curve.fill_solver` state.
4. The fail-closed audit rejects prohibited Blender state before serialization:
   nonidentity transforms, z values, missing or duplicate IDs/orders, noncyclic
   or non-Bezier splines, AUTO/unsupported handles, modifiers, shape keys,
   bevel, extrusion, offset, stroke, gradients, raster, text, masks, filters,
   multiple collection links, or out-of-canvas/nonfinite coordinates.
5. The deterministic serializer shares the same validation and emits one
   layered 1024 review SVG and one full-canvas SVG per material group. The SVG
   whitelist is exactly `svg`, `g`, and `path`.
6. Unsupported Blender state hard-fails.
7. Curve audits, two-process determinism, unrelated-3D-edit isolation, SVG
   whitelist validation, Inkscape CLI query/export at 1024/128/32/16,
   declared supersampled/thresholded Blender-Inkscape alpha-mask parity, and
   headless `ictool` generation-27 rendering of the frozen
   `Resources/AppIconConcepts/ArchivalPacket.icon` all pass.

## Reference And Attempt Policy

Attempt 1 is `CAL02-A1`. If it fails mechanically, freeze it and write a
failure map. Attempt 2 may correct only those failures with frozen source,
cameras, thresholds, and references. There is no third attempt.

The Smithsonian four-flap enclosure is eligible only if two same-object views
and landmark coverage pass before geometry begins. Otherwise use the
predetermined Smead 71109/71111 fallback and keep all restricted pixels
untracked.

## Cleanup And Storage Disposition

Cleanup manifest id: `cleanup-cal02-background-round-2`.

Storage disposition is explicit:

- tracked dossier/source files: preserve on branch until the user-owned
  calibration decision and any successor gates close.
- `.build/app-icon-calibration/02/` evidence: preserve locally; not cleanup-ready
  while the lane is active or pending user decision.
- restricted source pixels and comparison boards: local-only, untracked, and
  preserved until the user decision or parent cleanup lane explicitly disposes
  them.

Cleanup state is `cleanup_not_allowed_yet`.
