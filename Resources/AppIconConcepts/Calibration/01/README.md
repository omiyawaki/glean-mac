# Round 2 Calibration 01

Disposable authoring-stack and reference-reconstruction calibration for the
Glean app-icon workflow.

## Current Gate

- Phase: `authoring_stack_setup`
- Gate state: `actionable_gap`
- Current substep: Inkscape recovery produced a GUI-authored vector round trip,
  but Stage 0 is stopped on an actionable page-size gap. Blender Stage 0 passed
  after the user-cleared recovery. The historical Inkscape timeout evidence
  remains preserved, and the later user-approved Inkscape successor confirms the
  app is launchable and positively scoped after Gatekeeper approval.
- Parent/orchestrator consumed the historical blocked handoff with disposition
  `needs-user`. The successor is now active under dispatch
  `td1:47eae775bee5956714cc1429ee1e7ed3b2654c366dd847c3af8706961851d29c`.
- Stage 0 is not passed. The reference-reconstruction phase may not begin until
  the Blender, Inkscape, and Icon Composer direct-manipulation round trips are
  complete, inspected, committed, pushed, and reviewed against the plan.
- Current Inkscape gap: `control-path/roundtrip.svg` contains the required
  visible-GUI Bezier path and `Paper`/`Cover` layers, but the root document
  remains `210mm x 297mm` instead of the required 1024-point square after the
  Document Properties spinboxes could not be set through Computer Use.

This directory contains only durable source, lock, metric, and review artifacts
for the calibration lane. Source reference pixels, intermediate screenshots,
and reproducible render outputs remain outside Git under
`.build/app-icon-calibration/01/`.

This work must not modify `Resources/AppIcon.icon`, app source, app behavior,
or shared app tooling.

## Reproducibility And Inspection

Run these commands from `/Users/miyawaki/tools/glean-mac`:

```bash
git status --short --branch
git log --oneline --decorate -5
jq empty Resources/AppIconConcepts/Calibration/01/toolchain-lock.json
jq '.repo, .versions, .signature_verification, .path_reconciliation, .checkpoint_provenance' Resources/AppIconConcepts/Calibration/01/toolchain-lock.json
brew info --cask --json=v2 blender inkscape
blender --version
inkscape --version
"/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool" --version
codesign --verify --strict --deep --verbose=4 /Applications/Blender.app
codesign --verify --strict --deep --verbose=4 /Applications/Inkscape.app
codesign --verify --strict --deep --verbose=4 "/Users/miyawaki/Applications/Icon Composer 2 Beta.app"
spctl -a -vv -t exec /Applications/Blender.app
spctl -a -vv -t exec /Applications/Inkscape.app
spctl -a -vv -t exec "/Users/miyawaki/Applications/Icon Composer 2 Beta.app"
git diff -- Resources/AppIcon.icon Sources/GleanMac Package.swift scripts
```

`toolchain-lock.json` records the exact commands, exit codes, and command output
for the signature checks. The expected `spctl` result for the home-host Icon
Composer beta is exit code `3` with Apple software-signing origin and the text
`rejected (the code is valid but does not seem to be an app)`.

The initial toolchain lock was published in commit `fe32e28`. A commit cannot
contain its own hash before it exists, so the provenance is recorded in the
follow-up lock field `checkpoint_provenance` and in `STATUS.md`.

## Host-Scoped Icon Composer Path

The canonical workflow previously recorded Icon Composer 2 Beta under
`/Applications/Icon Composer 2 Beta.app`. This home-host calibration installed
and verified the app at:

```text
/Users/miyawaki/Applications/Icon Composer 2 Beta.app
```

Future home-host work must use the host-scoped calibration path unless a later
dossier entry explicitly verifies another path on `home`. The prior workflow
agreement record does not authorize accepting a first-launch agreement on this
host. If the Icon Composer GUI presents an agreement prompt, stop with
`NEEDS_USER`.

## Licensing Disposition

The primary calibration target remains the Smithsonian Institution Archives
four-flap enclosure source named in the plan. Smithsonian source pixels,
reference crops, overlays, full comparison boards containing those pixels, and
other restricted or third-party reference imagery stay untracked under
`.build/app-icon-calibration/01/` according to source terms.

Only durable non-pixel metadata, measurements, construction notes, editable
native sources, scripts, and redacted review material may be tracked here. A
redacted craft board may be promoted only if it contains no restricted source
pixels and is accompanied by a manifest of hashes/provenance.
