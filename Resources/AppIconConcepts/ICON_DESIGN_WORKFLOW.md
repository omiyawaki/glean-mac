---
workflow_version: 1
status: active
current_phase: ginkgo_silhouette_icon_composer
gate_state: closed
next_allowed_action: none
blade_silhouette_gate: approved
silhouette_only_gate: approved
vein_tracing: dropped
exploration_round: 2
unsuccessful_rounds: 1
design_production_status: active
round_1_form_gate: rejected
proposed_round_2_method: spatial_calibration_then_flat_layer_reduction
locked_thesis: "A warm gold ginkgo leaf as the Glean emblem (private-app direction)."
approved_form: ginkgo_leaf
approved_palette: warm_gold_ginkgo
frozen_proofs:
  - ArchivalPacket
prohibited_this_round:
  - one_shot_generated_final_art
  - recursive_ai_self_critique_or_regeneration
  - ai_selection_of_its_own_candidates
  - stock_raster_as_source
decision_owner_for_aesthetic_gates: user
shipping_icon_status: installed_glean_app
icon_composer_2_agreement: accepted
icon_composer_2_installation: installed_verified
icon_composer_2_version: "2.0 (121)"
icon_composer_2_release: beta_4
icon_composer_2_executable_sha256: "85c96c60d62e1bceb4134bb07072d6302dd60e0e81a44e320e90e7ddf56ebc91"
active_ictool_source: standalone_icon_composer_2
active_ictool_version: "2.0 (121)"
compatibility_ictool_source: xcode_bundled
compatibility_ictool_version: "1.6"
last_updated: 2026-08-24
locked_reconstruction_target: AppIconConcepts/Ginkgo/reference/locked-23.jpg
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

The shipping icon is the gold ginkgo silhouette in
[`../AppIcon.icon`](../AppIcon.icon) (one filled path, glass on). How that
was reached, and what not to repeat: [`Ginkgo/PLAYBOOK.md`](Ginkgo/PLAYBOOK.md).
Further icon changes need a new user gate recorded here.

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

### Process reassessment — awaiting method decision

The completed research is recorded in
[`PROCESS_REASSESSMENT.md`](PROCESS_REASSESSMENT.md). Design production remains
paused. The proposed method first verifies a spatial authoring stack through
one non-Glean reference reconstruction, then uses a coherent 3D model only to
derive flat, optically corrected source layers. Blender material renders do not
become the icon, and Icon Composer remains downstream of form and palette.

Gate: the user approves or rejects the reference-reconstruction calibration
method. Approval authorizes toolchain setup and one disposable calibration
object only; it does not authorize a Round 2 Glean candidate.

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

### 2026-08-24 — Ginkgo leaf chosen; original vectors drafted

- **Phase:** Ginkgo vector construction; awaiting review of the Icon Composer
  candidate.
- **Reviewed artifacts:** User-selected warm ginkgo reference on main
  (`Downloads/hand-drawn-ginkgo-element-vector-autumn-leaf_53876-118184.jpg.avif`);
  original layers from
  `Resources/AppIconConcepts/Ginkgo/generate_ginkgo.py`;
  `Resources/AppIcon.icon`.
- **Decision:** For this private app, the user chose a warm gold ginkgo leaf
  as the icon form and palette, and authorized vector construction. The
  Freepik/stock raster is reference only and is not source. This supersedes
  the packet thesis and the petrol/amber prohibition for this direction.
- **Rationale:** The leaf is a single object with an ownable fan silhouette
  that survives at 32 px. The user accepted category/brand overlap with other
  ginkgo-named apps because Glean is private for now.
- **Rejected traits:** Shipping the stock raster, autotracing it, or treating
  generated paper-ream studies as source.
- **Retained traits:** Flat unmasked 1024 SVG layers, Icon Composer canvas
  fill, user-owned shipping-icon approval, small-size review.
- **Next action:** Review the candidate at 32–1024 px. Do not replace the
  installed `~/Applications/Glean.app` icon until that review is explicit.

### 2026-08-24 — Ginkgo vectors revised from drawing reference

- **Phase:** Ginkgo vector construction; awaiting review.
- **Reviewed artifacts:** User drawing `Downloads/images.jpeg` on main
  (radiating veins, circular fan, curved petiole waist).
- **Decision:** Recenter the whole leaf; replace the blobby fan and straight
  stem-join with a scalloped sector and concave waist; replace forked vein
  trees with simple rays from the petiole.
- **Next action:** User review of the revised candidate. Shipping icon still
  unchanged until explicit approval.

### 2026-08-24 — Locked reconstruction target 23; Inkscape loop ready

- **Phase:** Inkscape overlay loop.
- **Reviewed artifacts:** Generated merge candidate 23 (cast-gold ginkgo,
  sketch structure, radiating veins).
- **Decision:** Freeze 23 as the reconstruction target
  (`reference/locked-23.jpg`, SHA-256 in `reference/locked.json`). Do not
  autotrace it. Do not bake its metallic relief into SVG; Icon Composer
  Liquid Glass supplies depth. Next drawing uses cubics in
  `drawing/workspace.svg` with 23 locked underneath, one defect per loop,
  `loop_preview.py` for 1024/32 overlay.
- **Next action:** First loop is blade outline only. Veins and stem wait
  until the silhouette matches 23 at 32 px.

### 2026-08-23 — Loop 1 blade cubics over locked-23

- **Phase:** Inkscape overlay loop; awaiting user silhouette gate.
- **Reviewed artifacts:** `drawing/workspace.svg` `#blade-outline`;
  `.build/icon-design/ginkgo/loop-preview.png` at 1024 and 32 px.
- **Decision:** No aesthetic decision. The missing-blade defect is closed
  with a flat gold fan (`#C8994E`). Metallic relief stays out of the SVG.
  Shipping `AppIcon.icon` and `~/Applications/Glean.app` are unchanged.
- **Rationale:** On-curve points were measured from locked-23 and written
  as cubics; this is not a bitmap autotrace dump. Overlay covers the fan.
  Stem is intentionally omitted this loop.
- **Findings kept (two):** (1) upper-right bite is deeper than 23 and
  shows at 32 px; (2) petiole is a blunt U, not a Y-join, and the right
  inner C-curve is a sliver high.
- **Next action:** User accepts or rejects the blade silhouette at 32 px.
  If rejected, the next loop edits one of the two findings. Veins and
  stem stay empty until that gate.

### 2026-08-24 — Blade silhouette accepted; loop 2 veins

- **Phase:** Inkscape overlay loop; awaiting user vein gate.
- **Gate:** Blade silhouette at 32 px — **approved**.
- **Reviewed artifacts:** `drawing/workspace.svg` `#blade-outline`;
  `.build/icon-design/ginkgo/loop-preview.png` (loop 1).
- **Decision:** User: “the blade silhouette looks good to me.” The two
  loop-1 findings (upper-right bite, petiole Y-join) are not to be
  edited. Veins are now in scope; stem still waits.
- **Loop 2 edit:** 48 flat cubic rays on `#layer-veins`, stroke
  `#8B5A24` / 3.2 px, from the petiole through the fan. No metallic
  relief. Shipping `AppIcon.icon` and `~/Applications/Glean.app`
  unchanged.
- **Findings kept (two):** (1) veins are sparser and more even than
  23’s packed grooves; (2) stroke is too dark/graphic versus 23’s
  shallow gold relief, and the left ear is still under-veined.
- **Next action:** User accepts or rejects the vein layer. If rejected,
  the next loop edits one finding. Stem stays empty until veins pass.

### 2026-08-24 — Even vein fan rejected; per-groove traces with joins

- **Phase:** Inkscape overlay loop; awaiting user vein gate.
- **Reviewed artifacts:** Loop-2 48-ray fan; user critique; loop-3
  `drawing/workspace.svg` `#layer-veins` (110 cubics);
  `.build/icon-design/ginkgo/loop-preview.png`.
- **Decision:** User rejected the even fan as a lazy programmatic
  recreation. “Every single vein has to be ID’d and traced. Leave no
  veins behind.” Some veins join others and do not run outer-edge to
  stem. This is not an aesthetic pass of the new traces.
- **Loop 3 edit:** Each distal groove on locked-23 is an ID. Follow
  inward along the trough; a tributary stops after staying coincident
  with a parent. 93 join; 17 continue stemward. Flat stroke only.
  Blade silhouette remains the accepted loop-1 path. Shipping icon
  unchanged.
- **Findings kept (two):** (1) some cubics wobble or hook at joins,
  especially on the left; (2) stroke is still graphic versus 23’s
  relief, and six shortest distal IDs were dropped.
- **Next action:** User accepts or rejects this vein tracing. Stem
  stays empty until that gate.

### 2026-08-24 — Angular-peak cubics from the gold scalar

- **Phase:** Inkscape overlay loop; awaiting user vein gate.
- **Reviewed artifacts:** `drawing/workspace.svg` `#layer-veins` (179
  cubics + `#blade-rim`); `.build/icon-design/ginkgo/loop-preview.png`.
- **Decision:** User accepted polar-from-petiole, r = 0, ±2-bin peaks
  of the darker-gold scalar. No silhouette UV warp. This is not an
  aesthetic pass of the new traces.
- **Edit:** CLAHE gold map → angular peaks → follow inward with joins.
  Hub hole closed. Rim is a separate stroke of the blade path in vein
  color. Shipping icon unchanged.
- **Findings kept (two):** (1) packed left-of-center still wanders vs
  23; (2) a few strokes exit near the bite, and extra tracks run along
  the inner right C-curve.
- **Next action:** User accepts or rejects this vein layer. Stem stays
  empty until that gate.

### 2026-08-24 — Silhouette-only; veins dropped

- **Phase:** Icon Composer candidate on the job branch.
- **Gate:** Silhouette-only (no veins) — **approved**.
- **Reviewed artifacts:** 32 px board (flat silhouette vs veined
  vector vs locked-23); user: veins do not matter at icon size;
  keep vector so tint/clear/glass work.
- **Edit:** Stem cubics on `layer-stem`; veins emptied. One gold
  layer `Resources/AppIcon.icon/Assets/00-leaf.svg`, `glass: true`,
  system-light fill. `generate-icons.sh` wrote icns/car/review on
  `job/ginkgo-icon`. `~/Applications/Glean.app` not replaced.
- **Findings:** (1) left petiole join is a small step; (2) stem is a
  sliver right of 23.
- **Next action:** User accepts or rejects the Icon Composer preview.
  Deploy to Glean.app only after that.

### 2026-08-24 — Smooth left petiole join

- **Phase:** Icon Composer candidate on the job branch.
- **Reviewed artifacts:** User: left leaf/stem joint juts with a sharp
  corner.
- **Edit:** One path: blade outline with the U removed; stem cubics
  continue the inner C-curves. Regenerated `00-leaf.svg` and
  `generate-icons.sh`. Glean.app not replaced.
- **Next action:** User accepts the glass silhouette for Glean.app, or
  names another defect.

### 2026-08-24 — Icon Composer silhouette accepted for Glean.app

- **Gate:** Icon Composer gold ginkgo silhouette — **approved**.
- **Reviewed artifacts:** `.build/icon-review/rendition-Default.png`,
  `glean-icon-review.png`; user accepted the smoothed left join for
  install.
- **Action:** Install via `./build-app.sh` into `~/Applications/Glean.app`.
  Land `job/ginkgo-icon` onto `main`.
- **Next action:** none.

### 2026-08-24 — Documented the successful icon path

- **Decision:** Record a reuse playbook so the next icon does not
  reconstruct Dock-invisible texture. See `Ginkgo/PLAYBOOK.md`.
  General rules also live in agent-recipes
  `apple-app-icon-design.md` (construction vs texture).
- **Next action:** none.

## Closed playbook

`Ginkgo/PLAYBOOK.md` is what to follow for the next Glean (or similar)
icon. `Ginkgo/LOOP.md` is the session diary, including the vein-tracing
dead end.
