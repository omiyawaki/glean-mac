# Round 1 reference-reset gate

## Status

- **Phase:** Reference reset.
- **Gate owner:** User.
- **Candidate artwork created:** None.
- **Shipping icon changed:** No.
- **Next action after board completion:** Await an explicit reference-reset
  decision; do not draw `F01`–`F30`.

## Review boards

Rendered boards live under the ignored build workspace:

- `.build/icon-design/round-01/reference-reset/physical-object-evidence.png`
- `.build/icon-design/round-01/reference-reset/apple-craft-evidence.png`
- `.build/icon-design/round-01/reference-reset/anti-reference-evidence.png`

The source and integrity report is
`.build/icon-design/round-01/reference-reset/reference-source-report.json`.
It records 12 physical references, 12 Apple craft references, six collision
controls, 12 anti-references, every remote hash, the pinned local macOS
source/render hashes used by the Apple board, and source/tool/output hashes for
the local anti-reference evidence.

## Questions for the gate

1. **Physical territory:** Do the five construction families contain the right
   physical evidence for a dense, repeatedly handled academic packet? In
   particular, inspect the visibly filled and handled evidence at `REF-O02`,
   `REF-O04`, `REF-O08`, `REF-O09`, and `REF-O11`. Any reference may be removed
   or constrained by its `REF-O##` ID.
2. **Craft/copy boundary:** Does the Apple board clearly separate transferable
   construction craft from first-party subject matter and palette that Glean
   must not copy, and local macOS 26 evidence from current official OS 27/HIG
   evidence?
3. **Exclusions:** Does the anti-reference board capture the rejected readings
   and model-default treatments strongly enough that none can re-enter through
   later form or material work?

Passing this gate approves the evidence territory and exclusions only. It does
not approve a form, palette, material treatment, or replacement icon.

## Decision recording

When the user decides, append the decision to
[`../../../ICON_DESIGN_WORKFLOW.md`](../../../ICON_DESIGN_WORKFLOW.md) with:

- the reviewed `REF-*` range and any named exceptions;
- observed misreadings or missing evidence;
- retained and rejected traits;
- exact next allowed action.

Only an explicit approval of this named gate may change the next action to
`draw_F01_through_F30`.
