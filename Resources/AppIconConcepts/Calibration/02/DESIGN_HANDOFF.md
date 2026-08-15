# Calibration 02 hybrid stack — design-session handoff

Updated: 2026-08-15

This is the current operational entry point for using the Round 2 authoring
stack. `ICON_DESIGN_WORKFLOW.md` remains authoritative for aesthetic gates,
exclusions, and whether any Glean form or palette may be made.
`STATUS.md` is the historical calibration ledger; do not treat it as the
startup brief.

## What this lane was

Codex child work under parent/orchestrator
`019fe4e6-80ea-7d50-9371-97436a4b5492`, lane
`glean-icon-calibration-background-recovery`. Grok has no equivalent
child-thread/monitor handoff, so this file is the portable provenance.

The Grok continuation proved the authoring toolchain. It did **not** design a
Glean icon, consume `CAL02-A1`, or replace the shipping icon.

Latest Grok session id: `01a0030d-84df-75f3-b45a-94e47e5b94ae`.

## Where to work

- Worktree: `/Users/miyawaki/tools/glean-mac-worktrees/cal02-background-recovery`
- Branch: `codex/icon-calibration-background-recovery`
- Do not resume from `/Users/miyawaki/tools/glean-mac` on
  `codex/icon-calibration-round-2`. That checkout is a different dirty lane.

## What is proven

Vector authority is native Blender 5.2 2D curves. SVGs are derived. Icon
Composer stays downstream.

| Proof | Receipt |
| --- | --- |
| Create, audit, one-handle edit, unrelated-3D isolation, deterministic SVG | `control-path/hybrid-control-path.json` |
| 4× supersampled Blender/Inkscape alpha parity (IoU ≥ 0.999, boundary ≤ 1) | `control-path/hybrid-parity-ictool.json` |
| Headless gen-27 `ictool` of frozen `ArchivalPacket.icon` (Default/Dark/Clear/Tinted) | same |
| Icon Composer GUI AX of the frozen proof | `control-path/hybrid-ic-gui-checkpoint.json` |
| Window pixels of Default/Dark/Mono | `control-path/hybrid-ic-gui-pixels.json` |

Tracked control fixtures:

- `control-path/cp02-control.blend`
- `vector/cp02-review.svg`, `vector/Paper.svg`, `vector/Cover.svg`

Working copies and PNG pixels live untracked under
`.build/app-icon-calibration/02/hybrid-control-path/`.

## What is not done

- `CAL02-A1` is unconsumed. There is no Smithsonian four-flap or Smead
  fallback reconstruction yet. `construction-map.yaml` is still
  `pending_reference_freeze`.
- No Glean form, palette, or material treatment is approved.
- `ArchivalPacket.icon` remains a frozen technical proof, not a visual
  direction. Its petrol/teal + amber/gold palette is still prohibited.
- Shipping `Resources/AppIcon.icon` is unchanged.
- The native Stage 0 launcher, nonce/seal, two-reviewer, and signed-auth
  path is **not** the working path. Do not rebuild it to start design work.

## How to use the stack

Mechanical work is headless. Keep Terminal frontmost.

1. Author geometry in Blender `--background` with
   `--disable-autoexec --python-exit-code 1 --threads 2`.
2. Use the Calibration 02 helpers under `scripts/`: `create_cp02_blend.py`,
   `audit_cp02_blend.py`, `edit_cp02_blend.py`, `serialize_cp02_svg.py`,
   `render_cp02_blend_mask.py`, `calculate_cp02_parity.py`.
3. Bind solid fills with a Principled BSDF plus Material Output. Blender 5.2
   leaves `use_nodes=True`; `use_nodes=False` is a no-op.
4. Query and export with Inkscape CLI only. Do not use the disabled wrappers
   `run_blender_background.sh` / `run_inkscape_cli.sh` (they exit 98).
5. Render appearances with pinned
   `~/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool`,
   design generation 27.
6. Use cua-driver only for Icon Composer GUI. Launch by name
   `Icon Composer 2 Beta`, never by `bundle_id=com.apple.IconComposer`
   (that starts Xcode 27 beta's Icon Composer).

## Findings the design session needs

- Home-host Icon Composer 2 Beta 4 lives at
  `~/Applications/Icon Composer 2 Beta.app`. Executable SHA-256
  `85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91`.
  The first-window license sheet was accepted for this installed binary.
- The GUI appearance controls are Default, Dark, and Mono. Clear and Tinted
  exist only as `ictool` renditions.
- In Mono, Icon Composer reports that the background layer cannot be edited.
- cua-driver Accessibility is granted. Screen Recording TCC is still false,
  but window-scoped screenshots of Icon Composer succeeded. Do not run
  `cua-driver permissions grant` unattended; it can leave a fullscreen Cua
  Driver overlay that the driver refuses to target.
- Hidden Icon Composer pid 29333 may still be running from the pixel
  checkpoint. Quit it from the Dock if a new GUI session should start clean.
- `/Users/miyawaki/tools/apple-app-tools` is user-owned and read-only for
  this lane.
- The old target-owned-process observer fail-closes on Tailscale
  `tssentineld`. Do not use it as a gate for hybrid work.

## Next work

The authorized remaining calibration is one disposable non-Glean reference
reconstruction: Smithsonian four-flap only if two same-object views and
landmark coverage pass; otherwise the predetermined Smead 71109/71111
fallback. Restricted pixels stay untracked under `.build`.

That reconstruction is still not a Glean candidate. A later session may start
Round 2 form work only after this calibration object exists and the user
records an aesthetic decision in `ICON_DESIGN_WORKFLOW.md`.
