---
workflow_version: 1
status: active
current_phase: hybrid_authoring_stack_ready
gate_state: in_progress
next_allowed_action: begin_hybrid_reference_reconstruction
hybrid_stack_handoff: Calibration/02/DESIGN_HANDOFF.md
exploration_round: 1
calibration_round: 2
unsuccessful_rounds: 1
design_production_status: paused
vector_authority: blender_native_2d_curves
round_1_form_gate: rejected
proposed_round_2_method: spatial_calibration_then_flat_layer_reduction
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
icon_composer_2_installation: installed_verified
icon_composer_2_version: "2.0 (121)"
icon_composer_2_release: beta_4
icon_composer_2_executable_sha256: "85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91"
active_ictool_source: standalone_icon_composer_2
active_ictool_version: "2.0 (121)"
compatibility_ictool_source: xcode_bundled
compatibility_ictool_version: "1.6"
last_updated: 2026-08-15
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

Tooling state is deliberately split between agreement, installation, and the
active compatibility tool. The standalone Icon Composer 2 beta 4 release is
installed at `/Applications/Icon Composer 2 Beta.app`; its application reports
2.0 (121), passes Apple's strict deep-signature verification, and its executable
is byte-identical to the downloaded beta 4 disk image. Its bundled `ictool`
reports 2.0 (121), supports design generations 26 and 27, and successfully
renders the frozen proof. The Xcode-bundled `ictool` remains available at
version 1.6 for compatibility; Round 1 evidence rendering uses the verified
standalone version 2 tool.

Round 2 home-host calibration uses
`/Users/miyawaki/Applications/Icon Composer 2 Beta.app`. That does not
invalidate the prior `/Applications` path record. The first-window license
sheet for this exact beta-4 binary was accepted on 2026-08-15 during the
hybrid GUI checkpoint. Launch later GUI sessions by the app name
`Icon Composer 2 Beta`, never by `com.apple.IconComposer`.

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

- [`PROCESS_REASSESSMENT.md`](PROCESS_REASSESSMENT.md) — the forensic Round 1
  postmortem, tooling audit, researched spatial-authoring rationale, proposed
  Round 2 method, and falsifiable calibration gate.
- [`Calibration/02/DESIGN_HANDOFF.md`](Calibration/02/DESIGN_HANDOFF.md) —
  current operational truth for the proven hybrid authoring stack. A new
  design session should read this before touching Blender, Inkscape, `ictool`,
  or Icon Composer.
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
- [`Rounds/01/README.md`](Rounds/01/README.md) — Round 1 scope, verified Icon
  Composer 2 setup, artifact contract, and gate boundary.
- [`Rounds/01/reference-reset/reference-sources.json`](Rounds/01/reference-reset/reference-sources.json)
  and
  [`render_reference_boards.py`](Rounds/01/reference-reset/render_reference_boards.py)
  — attributable source register and deterministic renderer for the physical,
  Apple-craft, and anti-reference boards. Review PNGs remain under `.build`.
- [`Rounds/01/reference-reset/REFERENCE_GATE.md`](Rounds/01/reference-reset/REFERENCE_GATE.md)
  — the user-owned review questions and exact advancement condition.
- [`Rounds/01/achromatic-divergence/README.md`](Rounds/01/achromatic-divergence/README.md),
  [`study-register.json`](Rounds/01/achromatic-divergence/study-register.json),
  and [`studies`](Rounds/01/achromatic-divergence/studies) — the deliberate
  source model and all 30 editable grayscale `F` studies.
- [`Rounds/01/achromatic-divergence/ACHROMATIC_GATE.md`](Rounds/01/achromatic-divergence/ACHROMATIC_GATE.md)
  and [`review`](Rounds/01/achromatic-divergence/review) — the blind recognition
  protocol and promoted decision-bearing comparison boards.

New exploration artifacts use stable IDs:

- References: `REF-O##` for physical objects, `REF-A##` for Apple craft
  references, and `REF-X##` for anti-references.
- Achromatic studies: `F01` through `F30`.
- Refined vectors: `V01` through `V06`.
- Physical-source palettes: `P01` through `P08`.

Never overwrite a rejected candidate. Create a new version or ID and record the
relationship in the decision log.

## Phase and gate workflow

### 1. Reference reset — complete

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

### 2. Achromatic divergence — rejected and frozen

The requirements below describe the completed Round 1 experiment. The user
rejected its complete output on 2026-08-11. No `F` study may advance, and this
quantity-first/code-authored method may not be repeated.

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

### Process reassessment — method approved; hybrid stack ready

The completed research is recorded in
[`PROCESS_REASSESSMENT.md`](PROCESS_REASSESSMENT.md). Design production remains
paused. The user approved the calibration method on 2026-08-11. The hybrid
authoring stack is now proven; see
[`Calibration/02/DESIGN_HANDOFF.md`](Calibration/02/DESIGN_HANDOFF.md).

The remaining authorized calibration is one disposable non-Glean reference
reconstruction. Blender material renders do not become the icon. Icon Composer
remains downstream of form and palette. This still does not authorize a Round 2
Glean candidate.

Gate: reconstruct the disposable calibration object with the hybrid stack, then
stop for the user-owned review of that reconstruction.

### 3. Form refinement — cancelled Round 1 path

This section is retained as historical design intent only. Because no Round 1
form advanced, none of the instructions below are executable.

- Manually develop the six selected studies into editable vectors `V01`–`V06`.
- Present coded candidates together, without rationale, at 16, 32, 64, and
  128 px on matched backgrounds.
- Reveal construction rationale only after the first recognition review.

Gate: the user advances no more than three forms. A critical misread vetoes a
candidate regardless of its other scores.

### 4. Independent palette study — cancelled Round 1 path

This section is dormant until a future form passes the revised method and a
new user decision explicitly reauthorizes palette work.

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

### 5. Final vector construction — cancelled Round 1 path

This section is dormant; it cannot consume any `F` or hypothetical `V` study
from Round 1.

- Refine the selected combination and backup with deliberate Bézier contours,
  optical centering, corrected repeated edges, and clear overlap.
- Use square, unmasked 1024-point SVG surfaces with no baked shadow, blur,
  translucency, glass, lighting, or full-canvas mask.
- The icon must collapse to two to four perceptual masses at 32 px. Additional
  physical SVG surfaces are allowed only when grouped into no more than four
  Icon Composer groups.

Gate: both flat vector candidates pass the small-size and misreading review;
the user chooses one for material development.

### 6. Icon Composer material — cancelled Round 1 path

This section is dormant until a newly approved form and palette exist.

- Import the approved flat layers into Icon Composer 2.
- Use native refraction, specular response, translucency, and local shadow only
  to clarify established physical planes.
- Review Default, Dark, Clear, and Tinted appearances against varied light and
  dark backgrounds and lighting positions.
- Keep Glean-specific artwork here. Reusable export or review-sheet improvements
  belong in `apple-app-tools` and the Apple app blueprint.

Gate: the user approves one material treatment after reviewing every appearance
at actual sizes.

### 7. Integration — cancelled Round 1 path

This section is dormant. The shipping icon remains unchanged.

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

1. Read the repository instructions, `APPLE_APP_MAP.md`, this document, the
   latest decision-log entry, and
   [`Calibration/02/DESIGN_HANDOFF.md`](Calibration/02/DESIGN_HANDOFF.md)
   when resuming Round 2 calibration or later design work.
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

### 2026-08-11 — Round 1 reference-reset evidence assembled

- **Phase:** Reference reset; awaiting user decision.
- **Reviewed artifacts:** Verified Icon Composer 2.0 (121) installation;
  physical references `REF-O01`–`REF-O12`; Apple craft references
  `REF-A01`–`REF-A12` plus Books, Notes, Journal, Freeform, Finder, and Pages
  collision controls; anti-references `REF-X01`–`REF-X12`; source register,
  integrity report, and all three rendered boards.
- **Decision:** The mechanical checkpoint is complete, but no aesthetic gate is
  passed. No `F01`–`F30` candidate artwork has been created and the shipping
  icon remains unchanged.
- **Rationale:** An independent gate review replaced weak cover-only evidence
  with visibly dense, handled, filled, threaded, and stitched paper blocks, and
  relabeled two intentionally empty catalog cards as mechanism-only evidence
  without claims about filled behavior. The Apple board now anchors its
  generation claim in explicit OS 27 first-party imagery and current 2026 HIG
  examples, while separately pinning local macOS 26 geometry and every
  rendered/source hash. The result covers every approved physical construction
  family, separates transferable craft from copied imagery, and makes prior
  misreadings and model-default treatments explicit.
- **Rejected traits:** Folded-page and interface glyphs, abstract kernels,
  central parcel straps, wallet/pocket and closed-book constructions,
  petrol/amber and other model-default contrast pairs, all-surface glass, and
  duplicated rounded-primitives.
- **Retained traits:** Dominant exposed paper mass, mechanical evidence from
  one-point binding, gusseted swelling, overlapping protective flaps,
  offprint/fascicle page behavior, warped and staggered fore-edges, rigid-soft
  material junctions, controlled asymmetry, deliberate over-under order, and
  selective platform material.
- **Next action:** Present the three boards and await an explicit reference-reset
  gate decision. Do not draw `F01`–`F30` until that decision is recorded.

### 2026-08-11 — Reference-reset gate approved

- **Phase:** Reference reset complete; achromatic divergence authorized.
- **Reviewed artifacts:** Physical references `REF-O01`–`REF-O12`, Apple craft
  references `REF-A01`–`REF-A12` and six collision controls, and
  anti-references `REF-X01`–`REF-X12` on the three Round 1 reference boards.
- **Decision:** The user explicitly approved the reference-reset gate after it
  was clarified as approval of all five construction families and the recorded
  copying exclusions. No form, palette, material treatment, or shipping icon
  was approved.
- **Rationale:** The approved evidence territory is broad enough to explore
  treasury-tag dossiers, accordion expansion folders, four-flap archival
  chemises, sewn offprint fascicles, and pressboard compressor files without
  relying on one inherited object construction.
- **Rejected traits:** All previously recorded anti-reference readings and
  prohibited palette/material treatments remain active.
- **Retained traits:** Dominant accumulated-paper mass, irregular page-edge
  behavior, restrained asymmetry, varied containment and binding mechanics,
  and disciplined small-size construction.
- **Next action:** Draw and present the complete coded `F01`–`F30` achromatic
  study set without aesthetic preselection. Stop for the user to select exactly
  six studies for `V01`–`V06` refinement.

### 2026-08-11 — Round 1 achromatic study set assembled

- **Phase:** Achromatic divergence; awaiting user decision.
- **Reviewed artifacts:** Editable sources `F01`–`F30`, the controlled five-by-six
  study register, the blind 32 px recognition wall, the blind 16/32/64/128 px
  light-and-dark review board, and their deterministic hash manifest.
- **Decision:** Mechanical completion only. Every coded study is shown in the
  blind review; no agent-side aesthetic preselection, ranking, form approval,
  palette decision, material treatment, or shipping-icon replacement occurred.
- **Rationale:** The five approved physical constructions each receive the same
  frontal/three-quarter and compressed/overfilled/partially-revealed variants.
  The sources use only flat editable grayscale geometry and two-to-four broad
  value masses, with paper thickness and restrained asymmetry preserved at the
  study level. Promoted gate boards retain every ID in a fixed blind order and
  show exact small-size previews on matched backgrounds.
- **Rejected traits:** Color, glass, lighting, texture, fake text, folded-corner
  badges, central ribbons, generated raster contours, and hardware essential to
  recognition remain excluded. Any critical object misreading remains a veto.
- **Retained traits:** Dominant paper blocks, broad irregular fore-edge bands,
  staggered page lips, distinct containment mechanics, editable source vectors,
  stable IDs, and actual-size recognition testing.
- **Next action:** Record immediate readings without consulting the construction
  register, then await the user's exact selection of six IDs. Only those six may
  advance to `V01`–`V06` form refinement.

### 2026-08-11 — Achromatic gate evidence independently verified

- **Phase:** Achromatic divergence; awaiting user decision.
- **Reviewed artifacts:** The final promoted all-size board, 32 px recognition
  wall, current `F01`–`F30` SVGs, deterministic review manifest, external-output
  rebuild, safe-area measurements, and unchanged shipping icon.
- **Decision:** The evidence set is mechanically and visually fit for the blind
  user gate. This is not an aesthetic advancement and does not approve any ID.
- **Rationale:** An initial internal render was withheld after review found that
  shared blank-sheet geometry collapsed toward the vetoed generic-document
  reading. The complete set was rebuilt with neutral grayscale, connected
  paper extrusions, broad page crowns and lips, family-defining planes rather
  than hairline hardware, coherent attached lower planes, and an enforced
  80-point source safe area. A second independent review found no remaining
  systematic blocker to showing all 30 studies. Source and promoted-board hashes
  match a fresh external-directory rebuild, and no study touches the canvas at
  16, 32, 64, or 128 px.
- **Rejected traits:** The superseded internal render and its smooth-base,
  single-document collapse are not gate evidence and may not be revived.
- **Retained traits:** All 30 stable IDs, the five-by-six controlled matrix,
  broad accumulated-paper cues, matched light/dark review, and full user-owned
  selection remain intact.
- **Next action:** Show the blind boards and collect immediate misreadings plus
  exactly six selected IDs. Do not reveal the construction register first and
  do not begin `V01`–`V06` until the selection is recorded.

### 2026-08-11 — Round 1 form gate rejected; production paused

- **Phase:** Process reassessment; design production paused.
- **Reviewed artifacts:** The complete `F01`–`F30` blind review and the user's
  direct critique of their visible craft.
- **Decision:** The user rejected the Round 1 form set rather than selecting six
  candidates. This counts as the first unsuccessful structured exploration
  round. Every `F` study is frozen as failed process evidence; none may advance
  to `V01`–`V06` or be revived through incremental polishing.
- **Rationale:** The studies exhibit lazy, blob-like Bézier construction and do
  not show meticulous intent behind every contour and visual element. The
  batch-coded SVG authoring method produced compliance and consistency without
  professional visual intelligence. Its geometry was typed as path coordinates
  and assessed mainly after rendering, rather than authored through continuous
  direct manipulation, measured physical construction, or a constrained spatial
  model. Passing mechanical and internal review therefore did not establish the
  required craft bar.
- **Rejected traits:** Code-authored freehand curves, large serial matrices used
  as a substitute for drawing quality, post-render rationalization, and further
  refinement of Round 1 candidates.
- **Retained traits:** The locked dense academic-packet thesis, attributable
  physical references, Apple craft research, anti-reference discipline, small-
  size testing, layered Icon Composer delivery, and explicit user aesthetic
  gates.
- **Next action:** Research why visually strong agent work succeeds in spatial
  authoring tools such as Blender, audit locally available design/3D tooling,
  and present a revised Round 2 authoring method before producing any artwork.

### 2026-08-11 — Process reassessment completed; calibration method proposed

- **Phase:** Process reassessment; awaiting user method decision.
- **Reviewed artifacts:** The Round 1 generator and source contract, all
  authoring and gate mechanics, Apple HIG and WWDC icon guidance, Blender's
  official scene/camera/modifier/API documentation, a professional icon
  designer's documented 3D-to-vector practice, and the locally available
  authoring tools.
- **Decision:** No aesthetic decision was made. Research is complete and design
  production remains paused. A reference-reconstruction calibration is
  proposed as the prerequisite to any Round 2 Glean artwork.
- **Rationale:** Round 1's thirty outputs reduced to two shared packet bodies
  emitted as hard-coded SVG coordinates, with family identity added as
  accessory tokens. Its checks established determinism rather than curve
  quality or physical coherence. Spatial DCC work performs better when a
  persistent scene, one camera, measured object relationships, an external
  reference target, and immediate visual feedback constrain the result.
  Blender can provide that upstream construction discipline, but Apple advises
  that realistic 3D rendering can compete with system material; the final
  source must therefore return to simple flat layers for Icon Composer.
- **Rejected traits:** Raw generated path strings as authoritative geometry,
  reference boards without geometry registration, quantity before craft
  calibration, recognition-only boards without contour inspection, and glossy
  3D rendering as final art.
- **Retained traits:** The dense academic-packet thesis, attributable physical
  evidence, small-size recognition, explicit user gates, flat layered delivery,
  and native Icon Composer material remain valid.
- **Next action:** The user approves or rejects the calibration method in
  `PROCESS_REASSESSMENT.md`. Approval permits installation/verification of the
  spatial and vector authoring stack plus one non-Glean reference
  reconstruction; it does not permit candidate production.

### 2026-08-11 — Round 2 calibration execution started

- **Phase:** Authoring stack setup; in progress.
- **Reviewed artifacts:** User-approved calibration plan
  `.build/icon-calibration-round2-full.md`, repository instructions, app map,
  persistent icon workflow, process reassessment, and required local policies.
- **Decision:** Execute only the approved authoring-stack setup and one
  disposable non-Glean reference-reconstruction calibration. This does not
  approve a Glean icon form, palette, material treatment, or shipping icon
  replacement.
- **Rationale:** The user explicitly authorized proceeding with the calibration
  plan. The branch, host, remote, clean base, monitor ownership, and status
  artifact are established before toolchain or artwork work begins.
- **Rejected traits:** All prior Round 1 prohibitions and frozen failed-process
  evidence remain active.
- **Retained traits:** The dense academic-packet thesis, direct-manipulation
  authoring requirement, external reference reconstruction gate, flat vector
  reduction, and user-owned aesthetic gates remain authoritative.
- **Next action:** Verify pinned Blender and Inkscape cask metadata, then install
  or verify the exact authoring stack and continue through Stage 0 control paths.

### 2026-08-11 — Background-first Calibration 02 authorized

- **Phase:** Background authoring stack setup; in progress.
- **Reviewed artifacts:** Superseded Calibration 01 evidence, user correction
  dispatch
  `td1:db2edbbeaafee811cf0dd31e2966f0c4104180fa682c5d136e6554ee1e0a5cd0`,
  repository workflow, and current Apple primary app-icon guidance named in the
  approved plan.
- **Decision:** Replace the foreground GUI control-path lane with a
  background-only Calibration 02. The active child is
  `019ff0e9-910d-7fd0-ae73-b562cfc2ac25`; the stopped foreground child
  `019fef62-c249-7820-a477-4488817f02b0` remains historical evidence only.
- **Rationale:** OSRS work owns the visible desktop, so Blender, Inkscape, Icon
  Composer, and all other GUI apps may not be activated or controlled during
  this phase. The calibration shifts the vector-authority proof to native
  Blender 2D curves plus deterministic background serialization, with Inkscape
  and `ictool` used only headlessly until the user schedules the final Icon
  Composer GUI checkpoint.
- **Rejected traits:** Foreground GUI interaction during the background phase,
  raw SVG as authoritative geometry, aesthetic parameter sweeps, candidate
  matrices, and any Glean icon production remain prohibited.
- **Retained traits:** The dense academic-packet thesis, non-Glean reference
  reconstruction calibration, flat layered delivery, user-owned aesthetic gates,
  restricted-pixel handling, and unchanged shipping icon remain authoritative.
- **Next action:** Verify the background authoring stack and run the Stage 0
  background control proof under the focus/window sentinel.

### 2026-08-11 — Non-target foreground transitions approved for sentinel

- **Phase:** Background authoring stack setup; in progress.
- **Reviewed artifacts:** Parent consumption of handoff
  `th1:f7ed61b6418d71cd4f88f081cff4656495212066e1be3d90e3f03bcdb513d23b`,
  user successor approval dispatch
  `td1:6e02eab5cc95619f54060ef00bdb74967246091aee5a598f3832dfadfbc7e6a0`,
  and the target-free native supervisor/static audit harness.
- **Decision:** Permit recorded foreground transitions among non-target apps,
  including Finder or OSRS, during background-only calibration commands. These
  transitions are evidence, not failures. Strict target isolation remains
  unchanged for Blender, Inkscape, Icon Composer, and target-owned onscreen
  windows.
- **Rationale:** OSRS and other non-target desktop state can legitimately own or
  change the foreground while this lane is restricted to background operation.
  The safety property needed for Calibration 02 is absence of target foreground
  activation or visible target windows, plus fail-closed timing/session/API
  behavior, not immobility of unrelated desktop focus.
- **Rejected traits:** Treating unrelated non-target activation as proof of a
  target leak, weakening target app-root matching, suppressing focus-transition
  evidence, relaunching target tools before independent static review, or
  counting `CP02-HARNESS-PREFLIGHT-01` as `CAL02-A1`.
- **Retained traits:** `CP02-HARNESS-PREFLIGHT-01` remains invalid provenance
  with safety evidence limited to `no activation observed; absence not proven`.
  `CAL02-A1` and its focused-remediation budget remain unconsumed. No Glean icon
  candidate, palette, material treatment, shipping icon replacement, app source
  change, or Icon Composer GUI checkpoint is authorized.
- **Next action:** Revise the target-free native supervisor, self-tests,
  schema/static audit, and Stage 0 stale-audit gate, then stop at `AUDIT_READY`
  for parent independent read-only review before any target relaunch.

### 2026-08-11 — First Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Pushed commit `493c3f0`, `AUDIT_READY` handoff
  `th1:749ec3f30b63e06754b7f8d33cc63cfaa483fcd7ea1d0a4231f9e26ad04c509b`,
  and two independent read-only reviews of the native sentinel and CP02
  contract harness.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `493c3f0` is preserved as the
  first reviewed checkpoint, but it is rejected as a Stage 0 pre-attempt gate.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The review found that the supervisor still needed fail-fast
  target/process handling, end-to-end injected fixtures, stronger process-group
  termination evidence, audit-gated target entrypoints and wrappers, stronger
  sentinel-log coverage validation, committed evidence hashes, and expanded
  Blender contract checks before any target relaunch could be allowed.
- **Rejected traits:** Treating helper booleans as end-to-end sentinel evidence,
  compiling the supervisor from target wrappers, allowing ungated target wrapper
  paths, trusting summary timing fields without recomputation, silently skipping
  target PID/path discovery failures, or relying on partial/empty logs.
- **Retained traits:** The approved non-target foreground transition policy,
  exact target bundle/path matching, three-root Blender hierarchy, CDT and
  even-odd/topology contract, deterministic SVG and exact per-group checks,
  finite Inkscape bounds, supersampled parity method, strict toolchain pins,
  frozen `ArchivalPacket.icon`-only `ictool` plan, protected-path cleanliness,
  and unchanged shipping icon remain authoritative.
- **Next action:** Repair all review findings in one target-free harness pass,
  run only target-free compiled supervisor self-tests/negative fixtures and
  static/hash checks, then stop at a new `AUDIT_READY` for independent review.

### 2026-08-12 — Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Repaired native Swift supervisor, per-run Stage 0
  authorization gate, direct-wrapper/toolchain negative tests, hardened CP02
  Blender contract validator, static audit
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`,
  and repair manifest
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`.
- **Decision:** Record `AUDIT_READY` for another independent read-only review.
  The only target-capable entrypoint is `verify_cp02_stage0.py`; standalone
  toolchain verification and direct target wrappers must fail before any target
  executable unless descended from a hash-bound Stage 0 authorization.
- **Rationale:** The repaired harness now fails fast on sampled target
  violations, terminates and verifies the full spawned process group, binds the
  reviewed supervisor binary to tracked hashes, validates negative gate
  evidence without launching targets, and expands CP02 Blender validation for
  material, curve, visibility, animation, and datablock drift.
- **Retained traits:** `493c3f0` remains preserved as the first reviewed but
  rejected checkpoint. `CAL02-A1` and the focused-remediation budget remain
  unconsumed. No target tool, Icon Composer GUI, shipping icon, palette,
  application source, packaging, Apple app map, blueprint, or apple-app-tools
  path was touched in this repair turn.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-12 — Sixth Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit
  `e0a430d3e66b54a97bf3da3e6c054b31e0ab67bd`, its target-free
  `AUDIT_READY` handoff, and two independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `e0a430d` is preserved as
  the sixth reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The reviewers found that target-free toolchain metadata did
  not strictly validate before target rows, the native acceptance gate still
  treated zero exit as sufficient evidence, frozen `ArchivalPacket.icon`
  binding was incomplete before future `ictool` rows, attempt paths/reports
  were not fully exclusive and immutable, process containment/sentinel
  coverage still had fail-open edges, and self-tests/static audit contained
  asserted rather than measured evidence.
- **Next action:** Repair strictly target-free, launch zero target tools, and
  return a new `AUDIT_READY` checkpoint for independent review.

### 2026-08-12 — Sixth Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Native Stage 0 launcher, strict target-free
  toolchain metadata preflight, frozen `ArchivalPacket.icon` manifest gate,
  O_EXCL attempt/report/consumption-lock semantics, POSIX process-group
  launcher, measured compile-separated self-tests, post-run CP02 acceptance
  validators, denial wrappers, static audit, and target-free process
  inventory.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The production target-capable path remains exactly one native
  binary. Before any future target row it validates exact target-free
  toolchain metadata and the frozen proof package, creates a fresh
  attempt-scoped directory and lock, supervises children in their own process
  group, fails closed on target focus/window/API/session/process discovery
  violations, and records hashes for outputs that the Python validators must
  inspect after the run.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-13 — Seventh Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit
  `6cdd4bef566b6ac2d6d4f6c72d49a99a9cf137c7`, its target-free
  `AUDIT_READY` handoff
  `th1:f934f2762b0e8c7aad7e7344ebcf62f99bb90d230d3e1bb05c0f0b0dfd38badb`,
  and two independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `6cdd4be` is preserved as
  the seventh reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The reviewers found that the native launcher could still emit
  top-level pass before a satisfiable CP02 acceptance gate, native audit output
  lacked a shared canonical state/delta schema, parity lacked a real producer,
  SVG and Inkscape bounds acceptance was incomplete, the one-shot lock was
  attempt-local rather than round-global, evidence writes needed stronger
  durability/path guarantees, and target-free tests/static audit still needed
  measured scenario-specific proof.
- **Next action:** Repair strictly target-free, launch zero Blender, Inkscape,
  `ictool`, or Icon Composer processes, commit and push, then stop at
  `AUDIT_READY` for another independent read-only review.

### 2026-08-13 — Seventh Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Native Stage 0 launcher with mandatory post-run
  acceptance rows, shared CP02 canonical state/delta schema, real 4x alpha
  parity producer, full review/Paper/Cover SVG acceptance across determinism
  and unrelated-3D passes, round-level O_EXCL `CAL02-A1` lock semantics,
  no-follow/fsynced evidence writers, target-free native self-test, static
  negative tests, static audit, and continuous process inventory.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The future parent-approved target run now has a fixed DAG that
  produces every artifact the pure validators require, then runs the pure
  toolchain validator and full CP02 validator as supervised validation rows
  before top-level success. The audit reports compare canonical ICON_VECTOR
  state through before/reopen/edit/reopen/unrelated transitions and enforce the
  exact declared handle-coordinate delta. Parity, SVG, query, frozen-proof,
  and process-containment evidence are attempt-scoped and hash-bound.
- **Retained traits:** All prior rejected checkpoints remain preserved, the
  approved non-target foreground policy remains unchanged, no target process
  launched during this repair, protected shipping icon/application/palette/
  packaging/apple-app-tools paths remain untouched, and no Glean icon
  candidate, palette, material treatment, or shipping replacement is
  authorized.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-12 — Second Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Pushed commit `d32fc00`, its target-free
  `AUDIT_READY` handoff, and independent native-sentinel plus CP02-contract
  reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `d32fc00` is preserved as the
  second reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The review found remaining bypass and evidence-contract gaps:
  Stage 0 still needs one sole executable target-capable driver for the fresh
  `CAL02-A1` DAG, non-mintable live-driver authorization, inaccessible direct
  supervisor/wrapper/toolchain target paths, production fixture rejection,
  post-spawn fail-fast fixtures, attempt-scoped exact sentinel evidence,
  fail-closed target identity discovery, and exhaustive Blender unsupported
  datablock reset/validation.
- **Rejected traits:** Allowing any target executable to start outside
  `verify_cp02_stage0.py`, trusting forgeable environment strings, accepting
  reused preflight artifacts or sentinel logs, leaving fixture injection
  reachable from production supervision, or treating incomplete Blender store
  reset lists as sufficient.
- **Retained traits:** The approved non-target foreground transition policy,
  exact target bundle/path matching, reviewed-binary no-rebuild policy, strict
  three-root/CDT/even-odd/topology/material/visibility/animation contract,
  full-canonical one-handle diff, exact SVG/query/parity/toolchain/
  `ArchivalPacket.icon` rules, protected-path cleanliness, and unchanged
  shipping icon remain authoritative.
- **Next action:** Repair the remaining review findings in one strictly
  target-free harness pass, run only target-free compile/self-tests/negative
  fixtures/static audit, commit and push, then stop at a new `AUDIT_READY` for
  independent review.

### 2026-08-12 — Post-f9008ab Calibration 02 static repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Repaired `verify_cp02_stage0.py` command DAG,
  non-mintable Stage 0 authorization, runtime supervisor gate, native Swift
  supervisor, direct-wrapper/toolchain/supervisor/forgery negative fixtures,
  exhaustive Blender forbidden-store reset/validation, static audit
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`,
  and repair manifest
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`.
- **Decision:** Record `AUDIT_READY` for another independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The repaired harness now has one sole target-capable Stage 0
  driver that creates fresh attempt-scoped outputs and sentinel logs after
  static approval, mints authorization only from the live reviewed driver,
  binds command IDs one time to the declared DAG, rejects direct/forged target
  paths before launch, keeps fixture injection out of production supervision,
  records post-spawn fail-fast/process-group evidence, and validates exhaustive
  unsupported Blender `bpy.data` stores through parsed static audit checks.
- **Retained traits:** `493c3f0` and `d32fc00` remain preserved as rejected
  static checkpoints. The approved non-target foreground transition policy,
  exact target matching, reviewed-binary no-rebuild policy, CP02 vector
  contract, frozen `ArchivalPacket.icon` plan, protected-path cleanliness, and
  unchanged shipping icon remain authoritative.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-12 — Third Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit `f9008ab`, its target-free
  `AUDIT_READY` handoff, and independent native-sentinel plus CP02-contract
  reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `f9008ab` is preserved as
  the third reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The review found remaining execution-design and evidence
  gaps: duplicate post-DAG target wrapper calls, compiled-supervisor direct
  bypass, forgeable production fixture channel, spoofable launch-binding
  assumptions, target environment leakage, insufficient exact sentinel-ledger
  comparison, incomplete fail-closed target identity discovery, and weak
  process-group/grandchild termination proof.
- **Rejected traits:** Any target invocation outside the declared fresh Stage 0
  DAG, compiled supervisor production spawning without independently verified
  per-command authorization, fixture capability supplied by ordinary
  environment variables, leaked CAL02 authorization secrets into targets, or
  replayed/stale/mixed sentinel evidence.
- **Retained traits:** The approved non-target foreground transition policy,
  zero target launches during harness repair, the sole fresh Stage 0 driver
  intent, CP02 Blender vector contract, exact one-handle/state-diff rules,
  shared serializer/mask validation, deterministic SVG/query/parity/toolchain
  gates, frozen `ArchivalPacket.icon` generation-27-only rendering, protected
  paths, and unchanged shipping icon remain authoritative.
- **Next action:** Repair the remaining review findings in one strictly
  target-free harness pass, run only target-free syntax/static analysis,
  compiled native self-tests and negative fixtures, commit and push, then stop
  at `AUDIT_READY` for both reviewers.

### 2026-08-12 — Third Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Repaired Stage 0 verifier, non-mintable launch
  binding and per-command authorization, compiled Swift supervisor production
  gate, scrubbed target environment, direct-wrapper/direct-binary/forgery
  negative fixtures, static audit
  `Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json`,
  and reviewed supervisor hash
  `Resources/AppIconConcepts/Calibration/02/review/focus-supervisor.sha256`.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The verifier no longer re-invokes Inkscape or `ictool`
  outside the declared DAG; the compiled supervisor itself rejects production
  supervision before spawn unless the live Stage 0 attempt authorizes the exact
  command; fixture variables are rejected in ordinary production mode; target
  environments are scrubbed of CAL02 authorization/fixture secrets; and
  negative fixtures prove direct binary, direct wrapper, standalone toolchain,
  import/mint, env-only, and fixture-forgery paths fail before targets.
- **Evidence:** Native supervisor self-test passed target-free with binary
  SHA-256
  `b62fee5dff02763e1fc1572ee8bf3acf245f8e03aef3904bd505f24bc3b517f6`.
  Static audit passed with SHA-256
  `1a011792b37c5fe879b9bae93424aa1c746f2e28633585b9a374ff3a4585c203`.
- **Retained traits:** `493c3f0`, `d32fc00`, and `f9008ab` remain preserved as
  rejected static checkpoints. No Blender, Inkscape, `ictool`, or Icon
  Composer process was launched in this repair turn, and protected shipping
  icon/application/palette/packaging/apple-app-tools paths remain untouched.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-12 — Fourth Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit
  `495c8af4534ce28199366ca50068a697db821105`, its target-free
  `AUDIT_READY` handoff, and two independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `495c8af` is preserved as
  the fourth reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The review found one remaining authorization/evidence design
  gap: nested toolchain target execution, file/env/importer authority, direct
  compiled-supervisor and probe bypasses, insufficient exact attempt evidence,
  incomplete relevant process identity and termination evidence, incomplete SVG
  exactness, and missing frozen `ArchivalPacket.icon` prelaunch binding had to
  be repaired as one target-free design.
- **Next action:** Repair strictly target-free, launch zero target tools, and
  return a new `AUDIT_READY` checkpoint for independent review.

### 2026-08-12 — Fourth Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Flattened Stage 0 target DAG, pure
  `verify_toolchain.py` validator, inherited-FD per-command capability path,
  compiled Swift supervisor `--auth-fd` consumer, private probe pipe
  authorization, exact sentinel evidence validator, SVG semantic negative
  fixtures, frozen `ArchivalPacket.icon` manifest, static audit, and
  target-free process inventory.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The only production target route is now
  `verify_cp02_stage0.py -> focus_supervisor --auth-fd <fd> -> target`;
  mutable files, copied environment values, direct wrappers, direct binary
  invocation, direct probe mode, standalone toolchain verification, and forged
  importer/process-text paths fail before target spawn. Toolchain target
  probes are first-class supervised DAG rows and are not re-launched by the
  toolchain validator.
- **Evidence:** Native supervisor self-test passed target-free with binary
  SHA-256
  `4914b9a9cbe3487aeb634bab1880be9091cec464d81e3e2a093b0ab2c1dd74bf`.
  Static audit passed; the final SHA-256 is bound in
  `Resources/AppIconConcepts/Calibration/02/review/static-repair-manifest.json`
  and the terminal handoff payload to avoid a circular STATUS/audit hash.
  Negative-gate report passed with SHA-256
  `cf3767dda2224edf11866a7cbfd610bcf16c30c359c7372a098b465e889420d2`.
- **Retained traits:** `493c3f0`, `d32fc00`, `f9008ab`, and `495c8af`
  remain preserved as rejected static checkpoints. No Blender, Inkscape,
  `ictool`, or Icon Composer process was launched in this repair turn, and
  protected shipping icon/application/palette/packaging/apple-app-tools paths
  remain untouched.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-12 — Fifth Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit
  `e81c445f866ad10786fa2cc634d258c405da3d81`, its target-free
  `AUDIT_READY` handoff
  `th1:8dcf7b850f26652559a1ec83ddb35f09272e5c76bb61a70178d09b3c63f5c99d`,
  and two independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `e81c445` is preserved as
  the fifth reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The reviewers rejected the mixed Python/Swift JSON
  capability model, mutable authorization files/environment values,
  production-reachable probe/fixture bypasses, nested target-capable toolchain
  execution, and evidence that was not strongly bound to one immutable native
  launch graph.
- **Next action:** Collapse production execution into one native launcher that
  owns the exact fixed `CAL02-A1` DAG, run only target-free compile/self-test,
  negative fixtures, process inventory, and static audit, then return
  `AUDIT_READY` for both reviewers.

### 2026-08-12 — Fifth Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Native Stage 0 launcher
  `Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift`,
  production binary `.build/app-icon-calibration/02/bin/cal02_stage0_launcher`,
  compile-separated self-test binary
  `.build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest`, pure
  post-run validators, denial wrappers, static audit, and target-free process
  inventory.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The production target-capable path is now exactly one native
  binary that accepts only attempt ID and output root, recomputes the reviewed
  fixed DAG internally, performs non-target toolchain metadata validation
  before any future target version/help row, supervises every future child
  directly, and writes attempt-scoped reports. Python modules can validate
  future native evidence but cannot mint or consume target authority.
- **Evidence:** Production launcher SHA-256
  `627f55906c0e518bdb5c5bb18f481a8cd2324834a01b0926e3918d1adf9b6d04`;
  self-test launcher SHA-256
  `5ac3b57f9545a730d2d37b63d9a901e057eb204546b007a506bfe0b038fa9d9d`;
  normalized DAG SHA-256
  `69d161f444e3f0396a44c6949eb576febdded3fac18b38873345f34f63254ded`.
  Native self-test, static negative tests, and target-free process inventory
  passed without launching Blender, Inkscape, `ictool`, or Icon Composer.
- **Retained traits:** All prior rejected checkpoints remain preserved,
  protected shipping icon/application/palette/packaging/apple-app-tools paths
  remain untouched, and the first parent-approved target execution remains
  `CAL02-A1`.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-13 — Eighth Calibration 02 static review rejected

- **Phase:** Background authoring stack setup; review fix required.
- **Reviewed artifacts:** Immutable commit
  `ecd1e8a98ff55255988e6ec93d205ba56a998d79`, its target-free
  `AUDIT_READY` handoff
  `th1:9d8f38636b232ceb065f19a0a54d612fcc7964a8999a86376ed4325271400dd0`,
  and two independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX`. Commit `ecd1e8a` is preserved as
  the eighth reviewed but rejected static checkpoint. `CAL02-A1` and its
  focused-remediation budget remain unconsumed.
- **Rationale:** The reviewers found that the acceptance row sets still had a
  self-referential contradiction, frozen-proof Git parsing needed exact
  `ls-tree -z` grammar, compound SVG path parsing and Inkscape bounds needed
  real geometric validation, parity and one-handle state deltas had to be
  recomputed from source evidence, immutable runtime bindings needed mid-run
  revalidation, and report/path/process supervision evidence required tighter
  fail-closed validation.
- **Next action:** Repair strictly target-free, launch zero Blender, Inkscape,
  `ictool`, or Icon Composer processes, commit and push, then stop at
  `AUDIT_READY` for another independent read-only review.

### 2026-08-13 — Eighth Calibration 02 static review repair ready

- **Phase:** Background authoring stack setup; audit ready.
- **Reviewed artifacts:** Native Stage 0 launcher with explicit toolchain,
  CP02-acceptance, and final-manifest row sets; exact `git ls-tree -z`
  frozen-proof parser; compound cubic SVG grammar; cubic-extrema semantic
  bounds; source-mask parity recomputation; canonical state-delta
  recomputation; unrelated-3D probe proof; target-free native self-test;
  static negative tests; static audit; and continuous process inventory.
- **Decision:** Record `AUDIT_READY` for parent independent read-only review.
  `CAL02-A1` and its focused-remediation budget remain unconsumed.
- **Rationale:** The full CP02 validator now receives exactly the producer and
  target-command rows it can observe before execution, while the native
  launcher/final-manifest verifier validates the validator rows afterward.
  Frozen proof Git binding uses the real null-delimited tree-record grammar,
  SVG acceptance consumes all compound cubic subpaths, query bounds derive
  from authoritative cubic extrema, parity reloads and recomputes source-mask
  metrics, and state deltas are recomputed from canonical state documents.
- **Retained traits:** All prior rejected checkpoints remain preserved, the
  approved non-target foreground policy remains unchanged, no target process
  launched during this repair, protected shipping icon/application/palette/
  packaging/apple-app-tools paths remain untouched, and no Glean icon
  candidate, palette, material treatment, or shipping replacement is
  authorized.
- **Next action:** Parent independent read-only review. Do not launch Blender,
  Inkscape, `ictool`, or Icon Composer until the parent acknowledges an
  independent PASS and explicitly authorizes `CAL02-A1`.

### 2026-08-13 — Post-2d09dd4 target-free recovery

- **Phase:** Background authoring stack setup; mechanical repair in progress.
- **Reviewed artifacts:** Rejected immutable checkpoint
  `2d09dd4bdd2f9e99715368c2f6189466b8118f0d`, the two independent read-only
  review reports, and the isolated recovery worktree on branch
  `codex/icon-calibration-background-recovery`.
- **Decision:** Continue autonomously on minor implementation and orchestration
  choices. Reserve user interruption for material design review, source or
  licensing changes, legal agreements, tool replacement, shipping-icon changes,
  or the scheduled foreground Icon Composer checkpoint.
- **Rationale:** The rejected checkpoint still had mechanical contradictions in
  geometry-derived bounds, parity acceptance, immutable evidence binding,
  native sentinel coverage, and report validation. These are engineering gates,
  not aesthetic choices. The recovery therefore uses one pure geometry fixture,
  a language-neutral fixed DAG, an independently checked target-free sealed
  preflight, and a signed post-review authorization capsule before any target
  execution.
- **Safety:** No Blender, Inkscape, `ictool`, or Icon Composer target is launched
  during repair. Two pre-existing user-owned Icon Composer processes are treated
  as an exact frozen baseline and are not terminated. `CAL02-A1` and its focused
  remediation budget remain unconsumed.
- **Next action:** Complete and commit the target-free repair, push it, run a
  clean nonce-bound sealed preflight, then obtain two independent PASS verdicts
  on that exact commit before the parent authorizes `CAL02-A1`.

### 2026-08-13 — Post-4f67ee7 target-free containment repair

- **Phase:** Background authoring stack setup; immutable checkpoint preparation.
- **Reviewed artifacts:** Rejected commit
  `4f67ee7144aa5f3d2fdd730b2149df47544ee812`, its passed but non-authorizing
  sealed target-free preflight, and two fresh independent read-only reviews.
- **Decision:** Record `REVIEW_NEEDS_FIX` for `4f67ee7`, preserve it and its
  evidence, and repair the three mechanical findings without consuming
  `CAL02-A1` or its remediation budget.
- **Repair:** Every Blender row now carries the exact background-safe flags.
  Runtime protected-path checks include palettes and untracked drift. All 31
  target rows use a fixed, hash-bound, Apple-signed no-process-fork envelope;
  the three Validation rows remain fork-capable only under bounded tracked
  cleanup. Reports and both Python validators independently bind logical argv,
  actual spawn argv, and the exact process-policy hash.
- **Evidence:** Compile-separated native tests measure kernel denial of an
  immediate fork and bounded cleanup of an observed descendant after
  `setsid`/reparenting. The exact two-process user-owned Icon Composer baseline
  remains unchanged. No Blender, Inkscape, `ictool`, Icon Composer, or
  production Stage-0 launcher execution occurred during repair.
- **Next action:** Regenerate the acyclic tracked review artifacts, commit and
  push the clean repair, run one new nonce-bound target-free seal, and obtain
  two independent PASS verdicts on that exact immutable state.

### 2026-08-13 — Post-5ce2391 authorization canonicalization repair

- **Phase:** Background authoring stack setup; pre-attempt hash repair.
- **Reviewed artifacts:** Immutable commit
  `5ce23915865d43b3fc8f6fc05a17a06db38f0120`, target-free sealed preflight
  `preflight-711c104efde848d283655aa1f8015533`, two exact independent PASS
  verdicts, the signed one-use authorization, and durable pre-attempt failure
  `.build/app-icon-calibration/02/locks/CAL02-A1.pre-attempt-failure.32257.json`.
- **Decision:** Preserve the checkpoint and evidence, repair the language-level
  full-plan hash mismatch target-free, and keep `CAL02-A1` plus its focused
  remediation budget unconsumed.
- **Rationale:** Python canonical JSON encoded the reviewed sample interval as
  `0.05`, while Foundation `JSONSerialization` expanded the same value to
  `0.050000000000000003`. The command-DAG hash matched, but the full-plan hash
  failed closed before nonce consumption, round lock, attempt directory, or
  target launch. This is a pre-attempt authorization defect rather than a
  calibration execution.
- **Repair:** Decode the complete plan into a recursive typed Codable JSON tree
  and hash both the whole tree and its command child through JSONEncoder's
  sorted, unescaped canonical path. Extend the native self-test, static audit,
  sealed checker, and negative fixture parser to require exact Python/Swift
  full-plan SHA equality rather than a path-only canonical JSON smoke check.
- **Safety:** The pre-attempt failure records
  `target_invocations_started: false`; no attempt directory or consumption lock
  exists, and the exact two-process user-owned Icon Composer baseline remains
  unchanged. No target or production launcher will run during repair.
- **Next action:** Regenerate acyclic tracked evidence, commit and push, create
  a fresh target-free seal, and obtain two fresh independent PASS verdicts
  before issuing a new signed one-use authorization for `CAL02-A1`.

### 2026-08-13 — Post-e80cac1 preflight namespace repair

- **Phase:** Background authoring stack setup; target-free seal repair.
- **Reviewed artifacts:** Immutable commit
  `e80cac10b6c95fb8ac8e96a3c9ac549772bd8064` and failed target-free seal
  `preflight-8a59397a09244811bfb6cb3d2cd83b17`.
- **Decision:** Preserve the failed seal, narrow the A1 namespace definition,
  and rerun the target-free review flow without consuming `CAL02-A1` or its
  focused-remediation budget.
- **Rationale:** The seal correctly remained target-free but treated the
  preserved `CAL02-A1.pre-attempt-failure.32257.json` receipt as an active
  attempt/consumption lock. Historical pre-attempt receipts are required
  evidence and must coexist with an unconsumed round.
- **Repair:** Count actual `CAL02-A1*` attempt directories and only the exact
  `CAL02-A1.consumed.lock.json` round lock. Add pure fixtures proving a
  preserved pre-attempt receipt is ignored while a real consumption lock or
  attempt directory fails the empty-namespace gate.
- **Safety:** The failed seal executed zero preflight commands, observed the
  unchanged exact two-process target baseline, and did not invoke the
  production launcher or any target tool.
- **Next action:** Regenerate the acyclic tracked evidence, commit and push,
  then create a fresh clean seal and obtain two new independent PASS verdicts
  before issuing execution authority.

### 2026-08-13 — Post-455b436 process-identity race repair

- **Phase:** Background authoring stack setup; pre-attempt native identity
  repair.
- **Reviewed artifacts:** Immutable commit
  `455b436b7f119c1a6cbf1ec49d06e6e434525d65`, clean target-free seal
  `preflight-2de65449eda2460294ddf86beec0ba28`, both independent PASS
  verdicts, signed one-use authorization, and durable failure receipt
  `.build/app-icon-calibration/02/locks/CAL02-A1.pre-attempt-failure.87689.json`.
- **Decision:** Preserve the full checkpoint and repair the unrelated-process
  exit race target-free. `CAL02-A1` and its focused-remediation budget remain
  unconsumed.
- **Rationale:** PID 1504 disappeared between `proc_listpids`/BSD identity and
  `proc_pidpath`. The launcher treated an errno-less disappearing unrelated PID
  as unresolved live identity and failed before nonce consumption, round lock,
  attempt directory, or child spawn. The fail-closed outcome was safe but too
  conservative for a kernel-confirmed exit race.
- **Repair:** Retry `proc_pidpath` boundedly. After each failure, re-read the
  kernel start-time identity: exit or PID reuse maps to `ESRCH` and may be
  skipped by the all-process scan; a same-instance live PID that remains
  unresolved still fails closed. The existing exact-baseline native self-test
  now measures all three classifications.
- **Safety:** No target invocation started, the exact two-process target
  baseline remained unchanged, and no nonce/round lock or attempt directory
  exists.
- **Next action:** Regenerate the tracked evidence, commit and push, seal the
  exact clean checkpoint again, and obtain two fresh PASS verdicts before
  issuing a new authorization.

### 2026-08-13 — Target-owned process identity boundary

- **Phase:** Background authoring stack setup; target-free identity hardening.
- **Decision:** Define the sentinel target as a target-owned process: one stable
  PID/start execution whose main executable, enclosing bundle identity, or
  process identity is reviewed as Blender, Inkscape, Icon Composer, or
  `ictool`. An unrelated host that merely maps bytes from a target bundle is
  not target-owned and is not a sentinel target.
- **Rationale:** A complete `proc_listpidspath` inventory is neither a mapping
  proof nor compatible with the 250 ms sampling budget: it reports open file
  references, produces non-target candidates, misses deleted/translocated
  inventory, and took seconds for the complete bundle set. Continuous arbitrary
  mapping exclusion would require a privileged Endpoint Security event monitor
  or a relaxed sampling contract; neither is part of this calibration.
- **Repair:** Bind target main-executable reads to pre/post
  `TASK_AUDIT_TOKEN` pidversion. When the main path is unresolved or deleted,
  use a bounded complete executable-region walk under the same execution
  identity and fail closed on uncertainty. Retry transient zero-size region
  markers, but reject persistent non-advancing records. Treat exit/PID reuse as
  absence only with an independent kernel confirmation. Apply the same policy
  to the native launcher and target-free Python observer.
- **Safety:** The per-row no-fork sandbox remains the structural descendant
  boundary; non-target foreground transitions remain allowed, target-owned
  activation/windows remain violations, and no target runs during this repair.
- **Next action:** Regenerate current tracked evidence, commit and push, then
  produce a fresh clean sealed preflight and obtain two fresh independent PASS
  verdicts before issuing a new one-use `CAL02-A1` authorization.

### 2026-08-14 — Target-free zombie-lifecycle observer repair

- **Phase:** Background authoring stack setup; target-free preflight observer
  repair.
- **Reviewed artifacts:** Clean pushed commit
  `82d7631acba14e7fdda0ce5ab5588426a68cac58` and failed target-free seal
  `preflight-5f757af2ca8449edba90963e305242b0`.
- **Decision:** Preserve the failed seal and repair only the observer's
  completed-but-unreaped child classification. Keep `CAL02-A1` and its focused
  remediation budget unconsumed.
- **Rationale:** Darwin may remove an unreaped child's
  `PROC_PIDTBSDINFO` record while `kill(pid, 0)` still succeeds. The kernel
  `KERN_PROC_PID` row remains with the exact PID/start time and `p_stat=SZOMB`.
  The old observer correctly failed closed but repeated the same safe
  identity error and eventually accumulated misleading gap/checkpoint
  diagnostics.
- **Repair:** Require two stable PID/start-bound `SZOMB` rows, or a
  zombie-to-reaped transition plus fresh `kill(pid, 0)=ESRCH`, before treating
  the transient child as absent. All live, reused, partial, malformed, and
  ambiguous rows remain fail-closed. Stop continuous observation after the
  first identity/cadence/stall/baseline failure, record finite timing once,
  and append each immutable checkpoint label at most once.
- **Evidence:** Forty-seven pure target-free fixtures, a live neutral
  zombie/reap probe, a 200-child churn probe under continuous observation,
  Python syntax checks, `git diff --check`, and a fresh independent read-only
  re-audit pass. The exact two-process user-owned Icon Composer baseline stayed
  unchanged; no production launcher or target tool ran.
- **Next action:** Regenerate the acyclic tracked evidence, commit and push a
  new immutable checkpoint, create one fresh nonce-bound target-free seal, and
  obtain two fresh independent PASS verdicts before any `CAL02-A1`
  authorization.

### 2026-08-14 — Bounded live-to-zombie transition repair

- **Phase:** Background authoring stack setup; target-free preflight observer
  repair.
- **Reviewed artifacts:** Clean pushed commit
  `38496d5b3b25cbd93086e2d2f087643c6f1c201d` and failed target-free seal
  `preflight-d1b466b12a734e3b9e56c7716101969c`.
- **Decision:** Preserve the failed seal and add one bounded lifecycle state
  machine without weakening the arbitrary-live-PID fail-closed rule.
- **Rationale:** A short-lived checkpoint child can lose its libproc BSD row
  one sample before its exact kernel row becomes `SZOMB` or disappears. A
  single kernel read therefore remains conservatively unresolved even though
  the child is transitioning to a provable exit.
- **Repair:** After a zero BSD read, retry at most four times. Bind the first
  exact kernel PID/start identity across all later kernel and recovered BSD
  rows. A recovered full BSD row returns to ordinary target classification;
  two identical same-start zombie rows or a fresh proven reap count as absent.
  Any persistent live ambiguity, malformed/partial row, or PID/start reuse
  still fails closed.
- **Evidence:** Fifty target-free fixtures cover same-live recovery,
  live-to-zombie, live-to-reused-zombie rejection, persistent-live failure,
  reaping, and malformed identities. A continuous 1,000-child Git churn probe
  retained the exact two-process Icon Composer baseline with no observer
  failure. No production launcher or target tool ran.
- **Next action:** Regenerate current tracked evidence, commit and push, then
  produce a fresh nonce-bound target-free seal and obtain two fresh independent
  PASS verdicts before any `CAL02-A1` authorization.

### 2026-08-15 — Hybrid authoring stack proven; design handoff recorded

- **Phase:** Hybrid authoring stack ready. Design production remains paused.
- **Reviewed artifacts:** `Calibration/02/DESIGN_HANDOFF.md`;
  `control-path/hybrid-control-path.json`;
  `control-path/hybrid-parity-ictool.json`;
  `control-path/hybrid-ic-gui-checkpoint.json`;
  `control-path/hybrid-ic-gui-pixels.json`; frozen `ArchivalPacket.icon`.
- **Decision:** Treat the hybrid headless stack as the working authoring path
  for the remaining disposable calibration reconstruction. Do not resume the
  native Stage 0 seal/two-reviewer/signed-auth launcher as the main path.
  `CAL02-A1` stays unconsumed. No Glean form, palette, material treatment, or
  shipping-icon replacement is authorized. Codex parent
  `019fe4e6-80ea-7d50-9371-97436a4b5492` remains historical provenance; this
  Grok continuation has no child-thread monitor, so the design session must
  read the handoff file rather than a Codex sidebar child.
- **Rationale:** The original Codex child was tooling setup for later design
  work. Grok cannot return a terminal payload to that orchestrator. The
  portable record is therefore the workflow state plus
  `Calibration/02/DESIGN_HANDOFF.md`.
- **Rejected traits:** Launching Icon Composer by
  `bundle_id=com.apple.IconComposer`; treating `use_nodes=False` as a Blender
  5.2 solid-fill contract; using Clear/Tinted as GUI appearance tabs; treating
  Archival Packet as an approved visual direction; using the Tailscale-sensitive
  target-owned-process observer as a hybrid gate.
- **Retained traits:** Native Blender 2D curves as vector authority, Inkscape
  CLI parity, pinned beta-4 `ictool` for Clear/Tinted, user-owned aesthetic
  gates, and an unchanged shipping icon.
- **Next action:** In the worktree
  `/Users/miyawaki/tools/glean-mac-worktrees/cal02-background-recovery`, begin
  the disposable Smithsonian-or-Smead reference reconstruction with the hybrid
  stack. Stop for a user aesthetic decision before any Glean candidate.
