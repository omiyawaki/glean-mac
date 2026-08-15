# App-icon process reassessment after Round 1

Status: **design production paused; calibration method approved; hybrid stack ready**
Date: 2026-08-11; stack handoff 2026-08-15

The user approved this method on 2026-08-11. The hybrid authoring stack is
now recorded in [`Calibration/02/DESIGN_HANDOFF.md`](Calibration/02/DESIGN_HANDOFF.md).
This document remains the rationale, not the operational brief.

This is the research record for the rejection of the Round 1 achromatic form
set. It diagnoses the failed authoring method and defines the proof required
before any Round 2 Glean artwork may be made. It does not approve a new form,
palette, or shipping icon.

## Bottom line

The immediate, demonstrable failure was the authoring representation and
feedback loop: the workflow confused reproducibility with visual intention.
Conceptual taste remains an additional untested bottleneck because execution
never cleared a basic craft floor.

Round 1 was not drawn in a visual editor or built as a spatial object. An
856-line Python program emitted SVG path strings from hard-coded coordinates.
The nominal thirty studies were mostly parameter changes around two generic
packet templates, with family identity added as accessory shapes. The process
could prove that every file was valid, grayscale, safely inset, and
deterministically rendered. It could not prove why a curve existed, whether a
fold was plausible, whether adjacent paths shared a tangent, or whether the
object obeyed one projection.

The resulting craft failure is therefore unsurprising: the code knew that a
path was valid, but it had no geometric or perceptual contract explaining why
each control point was where it was.

## What actually authored the Round 1 shapes

The source of authority was
[`Rounds/01/achromatic-divergence/build_studies.py`](Rounds/01/achromatic-divergence/build_studies.py),
not a visual-editor document.

- All fifteen frontal studies inherit the same five-shape `front_packet()`
  helper. Their main variables are bounds, thickness, swell, and lean.
- All fifteen shallow three-quarter studies inherit the same six-shape
  `perspective_packet()` helper. Its projected corners are independently
  guessed coordinate quadrilaterals rather than views of one object through
  one camera.
- Construction families are then signaled with tokens: two tag blobs,
  accordion zigzags, chemise trapezoids, a stitch strip, or pressboard bars.
- Broad paper waves come from arbitrary cubic control offsets. They are not
  consequences of paper stiffness, compression, gravity, a fastener, or an
  observed reference contour.
- Visual review happened mainly after batch generation. There was no tight
  node-level draw, inspect, and correct loop for each contour.

The matrix was consequently one generic packet body plus interchangeable
accessories, not thirty independently authored constructions. Serial breadth
made the exercise look rigorous while diluting the attention available to any
one form.

## Root-cause analysis

### 1. The representation was underconstrained

Raw SVG coordinates made arbitrary curvature cheap and careful construction
expensive. There was no scene camera, shared plane, solid thickness, occlusion
model, fold axis, radius family, or material behavior. Tangency and curvature
continuity were not enforced. Path order stood in for spatial depth.

Code itself is not the problem. The problem is what the code manipulated. A
strong DCC script manipulates semantic objects and relationships; this script
manipulated unconstrained two-dimensional points.

### 2. References informed prose, not geometry

The reference boards supplied names and visual themes, but no image was
registered to the working geometry. Warped fore-edges, load-bearing gussets,
rigid-soft junctions, and one-point compression became symbolic marks rather
than modeled causes. There was no overlay or landmark comparison capable of
showing that a drawing had drifted from its source.

### 3. Quantity preceded a craft floor

The workflow required thirty low-detail studies before the method had shown it
could make one deliberate form. “Low detail” was mistakenly treated as
permission for low intention. A spare icon can have few elements, but every
proportion, join, and edge still needs a reason.

### 4. The feedback loop arrived too late

The first meaningful craft judgment came after the set existed. Internal QA
found a generic-document collapse, but repaired the same generator rather than
challenging the representation. Review boards emphasized 16–128 px recognition
and did not show 512/1024 px contours, nodes, construction overlays, or direct
reference correspondence.

### 5. Mechanical gates displaced visual gates

The automated checks proved file count, palette values, safe area, allowed SVG
elements, and deterministic hashes. None tested coherent projection, curve
fairness, physical causality, optical balance, or likeness to a reference. The
agent therefore had many exact completion targets and one deferred subjective
target; it optimized what the workflow measured.

## Why strong Blender-agent examples can look more intelligent

The user's comparison is well founded, but it has two separable causes.

First, many impressive examples reproduce a known target. The target supplies
an external error signal: silhouette, proportion, camera, material, and light
can be compared rather than rationalized. As practitioner evidence,
professional icon designer Gavin Nelson similarly describes learning through
recreating icons, and says that a 3D reference improved the perspective and
lighting of the vector icons he ultimately drew in Sketch. See [his process
interview](https://www.sketch.com/blog/gavin-nelson-icon-design/).

Second, Blender stores a persistent scene of objects, meshes, materials,
cameras, and lights. Its Python API can edit the same scene data exposed in the
UI, while transforms, reference images, cameras, and non-destructive modifiers
turn intent into relationships. A page can have an explicitly chosen or
source-documented thickness; a cover can overhang a paper block by a defined
amount; a fastener can share one axis; one camera can project every plane
consistently. Blender also supports interactive viewport feedback and
reproducible background rendering. Relevant primary documentation includes the
[Python API quickstart](https://docs.blender.org/api/current/info_quickstart.html),
[reference-image empties](https://docs.blender.org/manual/en/latest/modeling/empties.html),
[camera model](https://docs.blender.org/manual/en/latest/render/cameras.html),
[Solidify](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/solidify.html),
[Bevel](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/bevel.html),
[Array](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/array.html),
and [Geometry Nodes](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/introduction.html).

This does not mean that Blender supplies taste. A coherent model can still be
a polished wrong idea, and an unconstrained procedural model can still become
generic 3D clip art. Blender reduces contradictions in construction; it does
not choose the metaphor, composition, or degree of abstraction for us.

## The Apple boundary: spatial construction, flat delivery

Blender should be an upstream form-construction and visual-reasoning tool, not
the final icon renderer.

Apple recommends beginning in a preferred design tool, separating source
artwork by Z depth and color, keeping source layers flat and simple, and adding
dynamic blur, shadow, translucency, and specular behavior in Icon Composer.
Apple also notes that realistic 3D objects can compete with the new material;
flatter, more frontal artwork often works better. See [Create icons with Icon
Composer](https://developer.apple.com/videos/play/wwdc2025/361/), [Say hello to
the new look of app icons](https://developer.apple.com/videos/play/wwdc2025/220/),
the [current Icon Composer group lab](https://developer.apple.com/videos/play/wwdc2026/8012/),
and the [App-icon HIG](https://developer.apple.com/design/human-interface-guidelines/app-icons/).
The 2026 guidance is especially relevant: begin with intent and a visual
metaphor, sketch before committing to software, then simplify into elegant
vectors. Tool calibration is therefore necessary but cannot approve an
original concept.

Our proposed transfer, consistent with Apple's guidance, is therefore:

1. Use 3D to establish a coherent object, projection, overlap, and thickness.
2. Use a locked frontal orthographic or deliberately chosen shallow
   three-quarter camera.
3. Derive flat masks or projected construction guides from named objects.
4. Simplify and optically correct those projections in a real vector canvas.
5. Import no more than four flat groups into Icon Composer.
6. Let Icon Composer, not the source art, supply glass and dynamic lighting.

## Current toolchain audit

- Icon Composer 2 beta 4 is installed, signed, and verified. It is an annotation
  and material tool, not a substitute for an authoring environment.
- No Blender installation was found in the audited standard locations:
  `/Applications`, the user's Applications folder, installed Homebrew casks,
  or the shell path. This does not exclude an unconventional location or
  external volume.
- No desktop Figma, Sketch, Illustrator, Affinity Designer, Inkscape, or
  Pixelmator Pro installation was found in those standard locations.
- The connected Figma service is authenticated, but the reported team seat is
  view-only; writable design-canvas access has not been established.

This is a concrete tooling gap. Apple explicitly describes Icon Composer as
pairing with an existing design tool; Round 1 instead used a source-code editor
as that design tool.

## Proposed Round 2 method: calibration before originality

No new Glean candidate is authorized by this document. The following method is
the proposed next workflow.

### Stage 0 — Establish the authoring stack

After explicit approval:

- Install and verify a pinned stable Blender release for Apple silicon.
- Establish one writable, direct-manipulation vector canvas. Prefer an Apple
  template-supported tool with an agent-visible canvas; verify write/export
  access before relying on it.
- Do not purchase or subscribe to a paid authoring tool without explicit user
  approval.
- Prove the exact agent control path before art begins: create, save, close,
  reopen, edit, render, and export one trivial Blender scene and one trivial
  vector document through the same mechanism the calibration will use.
- Record versions, signatures or hashes, source-file formats, and repeatable
  render/export commands in the dossier.

### Stage 1 — Reference-reconstruction calibration

Before originating a Glean icon, reconstruct one attributable archival packet
with sufficient construction evidence. This is a disposable skill and tooling
test, not a candidate.

- Select a reference with at least two independent views, or one view plus
  reliable physical dimensions and orthographic construction evidence. A
  single ambiguous photograph is not eligible for calibration.
- Model semantic parts: paper block, covers or flaps, binding, and fastener.
- Give every part a named physical function. Distinguish dimensions documented
  by the source from internally selected model dimensions and proportions.
- Record source provenance, license, permitted use, and whether the reference
  image may be tracked. Keep restricted calibration imagery out of Git.
- Register reference images in the scene and lock one camera.
- After each structural pass, make a locked-camera render, inspect it against
  the reference, retain the comparison snapshot, and correct before continuing.
  Scripting may establish dimensions and modifiers, but may not headlessly
  generate a batch of aesthetic alternatives.
- Produce a reference overlay, a neutral-clay primary view, and a second
  diagnostic view from the same model.
- Compare the diagnostic view against the second source view or construction
  evidence; rendering the same unverified model twice is not validation.
- Use fixed render conditions: one saved neutral-clay light rig with no
  textures, depth of field, or cosmetic post-processing, plus a separate flat
  object-ID, silhouette, and wireframe pass that lighting cannot beautify.
- Show at least eight reference landmarks and quantify their projected error,
  while documenting lens, scale, and camera uncertainty.
- Render the same object at 512, 128, and actual 32 px.
- Complete one disposable flat reduction in the chosen vector canvas, inspect
  its nodes and handles, export its layers, and prove that they import cleanly
  into Icon Composer. The calibration covers the full authoring stack, not only
  Blender modeling.
- Before the user gate, an independent craft reviewer checks the overlay,
  structural checklist, flat passes, and vector joins. Context-free recognition
  labels may supplement this review, but cannot replace the user's judgment or
  become a recursive generation loop.

If the method cannot make this reproduction visibly deliberate after two
focused attempts, it is not ready to invent a Glean icon. Test a different
authoring environment instead of generating a larger matrix.

Passing this calibration is necessary but not sufficient. It proves that the
toolchain can execute a known target; it does not prove original design taste.

### Stage 2 — User-owned concept and composition gate

Only after the calibration craft passes:

- Return to the locked thesis and formulate no more than three independently
  reasoned construction/composition sketches.
- Tie every sketch to physical function and an ownable contour, not to a
  decorative archival token.
- Show these as direct-manipulation sketches or primitive spatial blockouts,
  not generated finished images and not a parameter matrix.
- Record immediate readings and rationale only after the visual review.

Gate: the user selects one concept/composition to model. A successful
reconstruction cannot pass this aesthetic gate automatically.

### Stage 3 — One spatial Glean proof

Only after the user approves both calibration craft and one concept:

- Build one Glean-specific packet as a new model derived from physical
  construction rather than copied imagery.
- Produce only three outputs: frontal orthographic, a deliberately chosen
  shallow three-quarter view, and a flattened two-to-four-mass projection.
- Review physical coherence at 128/512 px and immediate paper recognition at
  32 px.

This single proof diagnoses the next bottleneck. If it is spatially coherent
but still semantically generic, concept and art direction—not tooling—remain
the limiting factor.

### Stage 4 — Controlled divergence

If the proof succeeds, Round 2 may expand to at most three independently
authored constructions and two purposeful poses each. Complete and review one
hero construction before starting the next. Do not create another factorial
matrix or parameter sweep.

### Stage 5 — Deliberate 2D reduction

- Derive flat object/group masks or use the locked projection as a guide.
- Inspect vector nodes and handles at high magnification.
- Require tangent continuity unless a physical crease or corner explains a
  discontinuity.
- Document every intentional optical correction relative to the 3D projection.
- Keep two to four perceptual masses and no more than four Icon Composer
  groups.

### Stage 6 — Icon Composer and system review

Only after form and palette gates pass, import the flat groups into Icon
Composer and review every platform appearance. No baked glass, shadow, bevel,
or lighting may be used to rescue the geometry.

## Falsifiable readiness gate

The calibration passes only when all of the following are true:

1. The authoritative reconstruction geometry is a native `.blend` scene with
   named semantic objects. The disposable flat reduction has a separate
   writable vector-editor document with named layers. Raw generated SVG path
   strings are not authoritative geometry in either stage.
2. At least eight reference landmarks are compared in the locked primary view.
   Before modeling, freeze the source bytes and crop, landmark IDs and
   coordinates, object-bounds normalization formula, camera assumptions, and
   thresholds. The project-local defaults are landmark RMS error at or below
   3%, maximum landmark error at or below 5%, and silhouette
   intersection-over-union at or above 0.90. If the reference cannot support
   those predeclared tests, it is not suitable for calibration. These are local
   heuristics, not Apple or Blender standards, and may not be loosened after
   seeing the result.
3. The primary and second diagnostic views come from the same model and remain
   structurally coherent: no unexplained interpenetration or floating planes;
   sheet and cover thicknesses remain consistent except at documented
   deformation; and binding axes, folds, hinges, and occlusion order remain
   physically compatible in both views.
4. Every major visible contour or plane maps to a named physical element,
   material behavior, force, or documented optical correction. Every
   silhouette or internal edge longer than 5% of the normalized object bound
   appears in the construction map.
5. The craft board shows the source reference, overlay, wireframe or object
   structure, retained structural-pass comparisons, 512/128 px views, and
   actual 32/16 px reductions.
6. The flat ID, silhouette, and wireframe passes expose no hidden dependency on
   favorable lighting. Vector inspection records each smooth join, intended
   corner/radius family, and any deliberate discontinuity; unintended cusps,
   flat spots, curvature reversals, and inconsistent radii are absent. Smooth
   joins use a predeclared tangent-angle tolerance (2 degrees by default), and
   every exception is annotated before review.
7. A disposable flat reduction has been optically corrected in the selected
   vector canvas and successfully imported as layers into Icon Composer.
8. The user explicitly agrees that the calibration demonstrates deliberate
   spatial and contour control. Automated scores cannot pass this gate.

## What remains frozen

- `F01`–`F30` are failed-process evidence, not candidates.
- No Round 1 form may be polished or promoted.
- No one-shot generated raster may become final artwork.
- A glossy Blender render may not become the icon or substitute for flat
  layered construction.
- Palette and Icon Composer material work remain blocked until form succeeds.

## Decision requested

Approve or reject the **reference-reconstruction calibration method** above.
Approval authorizes only authoring-stack setup and one non-Glean calibration
object. It does not approve a Round 2 icon, a palette, or any change to the
shipping `Resources/AppIcon.icon`.
