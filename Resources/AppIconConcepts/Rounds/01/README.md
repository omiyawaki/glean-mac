# Glean app-icon exploration — Round 1

> **Round status: rejected and closed.** The user rejected the complete form
> set on 2026-08-11 because the code-authored contours did not meet the required
> craft bar. No Round 1 study may advance. Design production is paused pending
> the authoring-method decision in
> [`PROCESS_REASSESSMENT.md`](../../PROCESS_REASSESSMENT.md).

Round 1 executes the structured form exploration approved in
[`ICON_DESIGN_WORKFLOW.md`](../../ICON_DESIGN_WORKFLOW.md). Its first checkpoint
is the reference reset. No `F01`–`F30` form study may be drawn until the user
passes that gate.

## Tooling checkpoint

The standalone Apple release at `/Applications/Icon Composer 2 Beta.app` was
verified on 2026-08-11 before reference work began:

- Icon Composer 2.0, build 121 (beta 4).
- Universal `arm64` and `x86_64` application binary.
- Valid Apple signing chain and strict deep-signature verification.
- The installed executable is byte-identical to the executable in
  `Icon_Composer_2_beta_4.dmg` (SHA-256
  `85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91`).
- The bundled standalone `ictool` reports 2.0 (121) and supports design
  generations 26 and 27.

The Xcode-bundled `ictool` remains available for compatibility. Round 1 uses
the standalone version 2 tool when it needs to render the frozen proof.

## Reference-reset artifacts

The durable source register and renderer live in
[`reference-reset`](reference-reset):

- [`reference-sources.json`](reference-reset/reference-sources.json) records
  source attribution, direct evidence assets, integrity hashes, the one
  property studied, and the corresponding copying caution.
- [`render_reference_boards.py`](reference-reset/render_reference_boards.py)
  lays out three deterministic boards without generating candidate art.
- [`REFERENCE_GATE.md`](reference-reset/REFERENCE_GATE.md) is the review and
  decision instrument for the user-owned gate.

The renderer creates only ignored review artifacts under:

```text
.build/icon-design/round-01/reference-reset/
  physical-object-evidence.png
  apple-craft-evidence.png
  anti-reference-evidence.png
  reference-source-report.json
```

Remote institutional and Apple-owned images are cached beside those renders
for internal design research. They are not committed, shipped, or treated as
production artwork. Existing Glean anti-references are rendered from their
tracked SVG or `.icon` sources.

The source register pins every remote byte stream, the exact local macOS build,
each local `.icns` source, and the PNG that `NSWorkspace` resolves for it. An OS
update therefore stops the renderer for review instead of silently changing
the Apple board while retaining an old label.

Tracked SVG crops and Icon Composer anti-reference renditions are regenerated
on every run. The integrity report records their source, tool, parameter, and
output hashes, as well as the renderer and manifest hashes, so a warm cache
cannot conceal a changed local source. Board PNGs are deterministic for a fixed
source/tool set; the JSON report intentionally changes its `generated_at`
timestamp on each complete render.

Run the renderer with a Python interpreter that provides Pillow. The bundled
Codex workspace interpreter is suitable; no project environment or dependency
is added:

```bash
/Users/miyawaki/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  Resources/AppIconConcepts/Rounds/01/reference-reset/render_reference_boards.py
```

Use `--offline` to prove that a warm cache is sufficient, or `--verify-only`
to validate the register, local evidence, cached remote hashes, and Icon
Composer availability without writing boards.

## Board contract

### Physical-object evidence

Twelve attributable, non-AI references cover all five planned constructions:
treasury-tag dossiers, accordion expansion folders, four-flap chemises, sewn
offprint fascicles, and pressboard compressor files. Dense handled bundles,
filled folders, threaded files, stitched section closeups, and a warped archival
liasse make the accumulated paper block visible. Two catalog references are
explicitly labeled **mechanism only**: they isolate empty accordion and
pressboard construction without claiming filled behavior. Each card separates
one visible mechanical property worth studying from visual features that cannot
be copied. Recurring archival and office finishes are explicitly not palette
authority.

### Apple craft evidence

Seven locally installed first-party icons are labeled **macOS 26 geometry
only**. They establish mass hierarchy, overlap, contour, and small-size craft;
they are not represented as macOS 27 assets. Five official current-generation
references include an explicit iOS 27/macOS 27 family sample, current 2026 HIG
Home and Podcasts examples, the HIG Photos appearance matrix, and WWDC26 layer
construction guidance. Books, Notes, Journal, Freeform, Finder, and Pages
appear only as collision controls.

### Anti-reference evidence

Twelve cards retain rejected Glean work and codify its failure modes: document
glyphs, abstract kernels, parcel straps, wallet and book readings, model-default
palette pairs, decorative glass, and assembled rounded-primitives. These cards
are constraints, not a menu of motifs to remix.

## Gate boundary

The first checkpoint ends when all three boards have been rendered, inspected,
and presented. The next allowed action is to await the user's reference-reset
decision. Aesthetic approval must name the gate or specific `REF-*` changes;
general permission to proceed does not authorize drawing `F01`–`F30`.
