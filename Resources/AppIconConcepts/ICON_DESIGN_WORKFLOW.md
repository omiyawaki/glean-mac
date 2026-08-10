---
workflow_version: 1
status: active
current_phase: reference_reset
gate_state: in_progress
next_allowed_action: build_reference_and_exclusion_boards
exploration_round: 1
unsuccessful_rounds: 0
locked_thesis: "A dense, overfilled packet of academic papers—gathered, kept, and repeatedly handled."
approved_form: null
approved_palette: null
frozen_proofs:
  - ArchivalPacket
prohibited_this_round:
  - petrol_or_teal_with_amber_or_gold
  - one_shot_generated_final_art
  - recursive_ai_self_critique_or_regeneration
  - ai_selection_of_its_own_candidates
decision_owner_for_aesthetic_gates: user
shipping_icon_status: unchanged
icon_composer_2_agreement: accepted
icon_composer_2_installation: pending
active_ictool_source: xcode_bundled
active_ictool_version: "1.6"
last_updated: 2026-08-10
---

# Persistent Glean app-icon design workflow

## Authority and purpose

This is the canonical resumption document for the Glean app-icon redesign. It
records the approved intent, current phase, advancement gates, exclusions, and
decision history so that a new session or compacted context cannot silently
return to unconstrained generation or revive a rejected direction.

The state block above is authoritative. A newer explicit user instruction
supersedes it only when that instruction is reconciled into the state block and
decision log. Subjective gates belong to the user; an agent may complete
mechanical checks but may not pass an aesthetic gate on the user's behalf.

Valid `gate_state` values are `not_started`, `in_progress`,
`awaiting_user_decision`, `approved`, and `rejected`. Setting a gate to
`approved` requires a decision-log entry naming the gate and reviewed artifact
IDs in the same change; generic consent such as "proceed," "continue," workflow
approval, silence, or permission to work autonomously does not count as an
aesthetic decision.

The shipping source at [`../AppIcon.icon`](../AppIcon.icon) remains unchanged
until the state records explicit final approval.

This workflow authorizes no runtime API, application logic, or UI-behavior
changes. Those require a separate user request and implementation scope.

Tooling state is deliberately split between agreement and installation. The
Icon Composer 2 beta 4 disk image has been downloaded and its agreement was
accepted, but no standalone version 2 installation is currently discoverable.
The callable Xcode-bundled `ictool` reports version 1.6 and successfully exports
the frozen proof. Standalone version 2 installation must be verified before the
material phase; it does not block reference or form work.

## Locked intent

### Object thesis

The icon depicts one coherent, dense packet of academic papers that has been
gathered, kept, and handled over time. The thesis is locked; the packet's exact
pose, binding, containment, construction, and palette remain open.

### Desired character

- Scholarly, curated, tactile, and visually substantial.
- Precise, distinctive, and calm rather than institutional or luxury branded.
- Warm enough to feel curated rather than mechanical.
- Recognizable at Dock and Finder sizes without explanatory copy.
- Meticulous beside current first-party macOS icons without imitating them.

### Critical misreadings

Any strong reading as a parcel, wallet, generic folder, closed book, boutique
stationery, interface glyph, generic PDF, or search tool is a veto.

### Active exclusions

- Petrol or teal paired with amber or gold is unavailable for this exploration
  round. It was a controlled comparison palette, not an approved identity.
- Do not rely on folded-corner badges, fake text lines, tiny citation nodes,
  floating glyphs, glowing rims, decorative glass, or generic premium-AI
  styling.
- Do not promote a generated raster, autotraced generated contour, or
  self-referential AI iteration into production artwork.
- Retain rejected work as anti-reference evidence. Do not silently revive it.

## Division of labor

AI assistance may research and annotate attributable references, construct a
morphological matrix, lay out comparison sheets, automate controlled recolors
and exports, record critique, and run mechanical checks.

AI assistance may not invent a final palette from adjectives such as
"scholarly" or "premium," produce one-shot final artwork, select its own
preferred candidate, or repeatedly describe and regenerate its own output.
Final contour, optical correction, vector geometry, and every aesthetic
advancement require deliberate authorship and an explicit user selection.

Icon Composer supplies platform material behavior only after form and palette
are approved. Refraction, specular response, translucency, and local shadow may
clarify established structure; they may not rescue weak geometry or become the
object's visual premise.

## Durable artifact index

- [`brief.md`](brief.md) — product promise, recognition priorities, and rejected
  early concept families.
- [`native-icon-study.md`](native-icon-study.md) — current Apple evidence and
  the craft bar established from it.
- [`object-study-notes.md`](object-study-notes.md) and
  [`object-study-board.svg`](object-study-board.svg) — the controlled physical
  object study that introduced the comparison palette.
- [`layered-packet-model.md`](layered-packet-model.md) — construction notes for
  the frozen Archival Packet technical proof.
- [`ArchivalPacket.icon`](ArchivalPacket.icon) — layered Icon Composer proof;
  neither its form nor its palette is approved.
- Archival Packet review sheets and renditions are reproduced from the `.icon`
  source through the shared tooling and live under `.build`; they are not
  source-of-truth artifacts.
- [`silhouette-board.svg`](silhouette-board.svg) and
  [`silhouette-board-02.svg`](silhouette-board-02.svg) — rejected glyph-based
  studies retained as anti-references.

New exploration artifacts use stable IDs:

- References: `REF-O##` for physical objects, `REF-A##` for Apple craft
  references, and `REF-X##` for anti-references.
- Achromatic studies: `F01` through `F30`.
- Refined vectors: `V01` through `V06`.
- Physical-source palettes: `P01` through `P08`.

Never overwrite a rejected candidate. Create a new version or ID and record the
relationship in the decision log.

## Phase and gate workflow

### 1. Reference reset — active

Deliver three separately annotated boards:

1. **Physical object evidence:** real scholarly and archival packets, offprints,
   pressboard report covers, carbon copies, cloth bindings, fasteners, swollen
   folders, and compressed paper edges. Every item needs source attribution and
   a note naming the single construction property being studied. Source imagery
   itself must be non-AI and independently verifiable back to an original
   museum, archive, library, manufacturer, publication, or photographer source.
2. **Apple craft evidence:** current first-party icons annotated for contour,
   mass hierarchy, overlap, pose, optical correction, color relationship, and
   small-size behavior. Do not borrow their subjects or palettes.
3. **Anti-references:** rejected Glean candidates and named category/model
   tropes, including petrol/amber, navy/gold prestige styling, cyan/orange or
   blue/purple generated gradients, folded-page glyphs, parcel ribbons, and
   decorative glass.

Gate: the boards distinguish construction principles being studied from visual
features that must not be copied, and the user confirms that their exclusions
and physical-material territory are correct. The next phase may not start
before that decision is recorded.

### 2. Achromatic divergence

- Create 30 low-detail grayscale studies across at least five independently
  varied constructions.
- Vary pose, containment, binding, thickness cue, top-sheet behavior, and
  asymmetry independently rather than producing serial mutations of one form.
- Preserve structural depth with two to four broad value masses; do not reduce
  the studies to black interface glyphs.
- Do not add color, glass, lighting, texture, or explanatory names during the
  first review.
- Show one complete coded review containing every study from `F01` through
  `F30`. AI assistance may not aesthetically preselect, omit, or replace studies
  before the user sees the full set.

Gate: reject studies that depend on microdetail or trigger a critical misread.
The user selects exactly six studies for vector refinement.

### 3. Form refinement

- Manually develop the six selected studies into editable vectors `V01`–`V06`.
- Present coded candidates together, without rationale, at 16, 32, 64, and
  128 px on matched backgrounds.
- Reveal construction rationale only after the first recognition review.

Gate: the user advances no more than three forms. A critical misread vetoes a
candidate regardless of its other scores.

### 4. Independent palette study

- Choose eight named, attributable, non-AI physical references from distinct
  material and hue territories; do not generate palettes from mood adjectives.
  Each source must be independently verifiable back to its original source.
- Reduce each source to three functional roles: dominant material, paper
  neutral, and optional accent. Record the exact sampled colors and provenance.
- Apply all eight palettes to the same approved forms without changing
  geometry, producing a coded `N × 8` matrix where `N` is the one-to-three forms
  explicitly advanced at the form gate.
- Inspect the matrix at 32 px, in grayscale, and on light and dark backgrounds
  before revealing palette provenance.

Gate: the user selects one form/palette combination and one backup. Petrol or
teal paired with amber or gold remains excluded for the entire round.

### 5. Final vector construction

- Refine the selected combination and backup with deliberate Bézier contours,
  optical centering, corrected repeated edges, and clear overlap.
- Use square, unmasked 1024-point SVG surfaces with no baked shadow, blur,
  translucency, glass, lighting, or full-canvas mask.
- The icon must collapse to two to four perceptual masses at 32 px. Additional
  physical SVG surfaces are allowed only when grouped into no more than four
  material groups.

Gate: both flat vector candidates pass the small-size and misreading review;
the user chooses one for material development.

### 6. Icon Composer material

- Import the approved flat layers into Icon Composer 2.
- Use native refraction, specular response, translucency, and local shadow only
  to clarify established physical planes.
- Review Default, Dark, Clear, and Tinted appearances against varied light and
  dark backgrounds and lighting positions.
- Keep Glean-specific artwork here. Reusable export or review-sheet improvements
  belong in `apple-app-tools` and the Apple app blueprint.

Gate: the user approves one material treatment after reviewing every appearance
at actual sizes.

### 7. Integration

- Replace `Resources/AppIcon.icon` only after final approval is recorded.
- Generate compatibility assets through the existing shared
  `icon-composer-build` workflow and `scripts/generate-icons.sh`.
- Run the Swift tests, packaged-app build, signing verification, and installed
  app inspection.
- Inspect Finder, Dock, Spotlight, app switcher, and in-app icon surfaces.

Gate: all mechanical checks pass and the installed icon matches the approved
review sheet. Git history remains the rollback mechanism for the previous icon.

## Review scorecard and acceptance

Record each candidate on a five-point scale for:

1. Immediate recognition as paper or a scholarly paper object.
2. Perceived thickness and accumulated-paper density.
3. Ownable contour and pose.
4. Survival at 16, 32, 64, and 128 px.
5. Separation from Books, Pages, Files, Freeform, and Journal.
6. Palette distinctiveness.
7. Absence of recognizable generated or premium-AI styling.

Scores inform comparison but never select a candidate automatically. Any
critical misread is a veto. A subjective gate passes only when the user's
decision is recorded in the log.

The final review sheet contains 16, 32, 64, 128, 256, 512, and 1024 px previews
on light and dark backgrounds. Final mechanical verification covers source
layer constraints, every supported Icon Composer appearance, `swift test`, the
packaged-app build, signing, and installed-app rendering.

An exploration round is unsuccessful when no candidate passes its form gate or
no form/palette combination passes its palette gate. After two unsuccessful
structured rounds, stop unconstrained iteration and present a focused
professional icon-designer pass as the next option. Do not contact anyone
without explicit authorization.

## Resumption protocol

Every future icon-design session must:

1. Read the repository instructions, `APPLE_APP_MAP.md`, this document, and the
   latest decision-log entry.
2. Inspect Git status and confirm that the active artifacts named here exist.
3. State the current phase, gate, approved decisions, prohibitions, and next
   allowed action before producing new design work.
4. Work only within that phase. Do not generate additional candidates while a
   user aesthetic decision is pending.
5. Update the state block and append a decision-log entry before ending
   meaningful work.
6. Treat a newer explicit user instruction as authoritative, then immediately
   reconcile it into this dossier.

## Decision log — append only

### 2026-08-10 — Persistent workflow adopted

- **Phase:** Reference reset.
- **Reviewed artifacts:** Existing brief, Apple study, two silhouette boards,
  physical object study, Archival Packet model, `.icon` proof, and small-size
  review.
- **Decision:** Preserve the dense academic-packet thesis. Freeze Archival
  Packet as a technical Icon Composer proof; approve neither its form nor its
  petrol/paper/amber palette.
- **Rationale:** The candidate demonstrates layered production, but the current
  object lacks sufficiently authored design taste. The controlled palette was
  accidentally carried forward without an independent palette study, and
  unconstrained LLM iteration has repeatedly converged on similar styling.
- **Rejected traits:** Petrol/teal with amber/gold, one-shot generated finals,
  recursive AI self-critique, generic document glyphs, and decorative material
  effects used to compensate for weak form.
- **Retained traits:** One coherent thick paper object, structural depth,
  separate physical layers, small-size testing, and Icon Composer as the final
  platform-material stage.
- **Next action:** Build the physical-object, Apple-craft, and anti-reference
  boards. Stop for user confirmation at the reference-reset gate.
