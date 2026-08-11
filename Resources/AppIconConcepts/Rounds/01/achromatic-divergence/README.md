# Round 1 achromatic divergence

This phase contains the complete `F01`–`F30` grayscale form study set. It is
authorized by the user-approved reference-reset gate recorded in
[`ICON_DESIGN_WORKFLOW.md`](../../../ICON_DESIGN_WORKFLOW.md).

## Source contract

- [`build_studies.py`](build_studies.py) is the deliberate geometry source for
  all 30 low-detail studies and their review sheets.
- [`study-register.json`](study-register.json) records the controlled family,
  pose, behavior, value-mass count, intended reading, and principal risk for
  every stable candidate ID.
- [`studies`](studies) contains square, unmasked, editable SVGs named only by
  candidate ID. These vectors contain flat grayscale geometry—no color,
  gradient, filter, mask, glass, lighting, texture, text, or baked shadow.
- Review PNGs and rasterized intermediates are reproducible and ignored under
  `.build/icon-design/round-01/achromatic-divergence`.
- [`review`](review) contains the two deliberately promoted, decision-bearing
  blind boards plus a hash manifest. A normal rebuild verifies these tracked
  boards against the current source model; only `--promote-review` replaces
  them.

The SVGs are intentionally low-detail studies rather than production artwork.
Their purpose is to compare pose, containment, binding, thickness cue,
top-sheet behavior, and asymmetry before optical refinement.

The renderer also enforces neutral equal-channel artwork values and an 80-point
minimum source safe area after the shared optical scale. Each packet uses a
connected fore-edge extrusion with staggered page lips; thin outlines and
hardware are not allowed to carry recognition at 32 px.

## Controlled matrix

The five approved construction families each receive the same six variants:

1. frontal, compressed;
2. frontal, overfilled;
3. frontal, partially revealed;
4. shallow three-quarter, compressed;
5. shallow three-quarter, overfilled;
6. shallow three-quarter, partially revealed.

The stable ranges are `F01`–`F06`, `F07`–`F12`, `F13`–`F18`, `F19`–`F24`,
and `F25`–`F30`. Family names and rationale stay off the blind review sheets.

## Rebuild and verification

Use the bundled workspace Python with Pillow; no project dependency is added:

```bash
/Users/miyawaki/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  Resources/AppIconConcepts/Rounds/01/achromatic-divergence/build_studies.py \
  --write-sources --promote-review
```

Subsequent checks omit `--write-sources`; the renderer then fails if a tracked
SVG or register differs from the deliberate source model.

Do not use `--promote-review` for incidental renderer runs. It is the explicit
artifact-promotion boundary for a user decision gate.

Generated review artifacts:

```text
.build/icon-design/round-01/achromatic-divergence/
  blind-review-all-sizes.png
  blind-32px-wall.png
  study-integrity-report.json
  rendered/F01.png ... rendered/F30.png
```

## Gate boundary

The first recognition review shows every candidate without rationale. The user
records immediate readings and selects exactly six IDs. No agent-side score or
preference may omit, reorder out of existence, or automatically advance a
study. Only those six IDs may become `V01`–`V06` after the decision is appended
to the canonical workflow.
