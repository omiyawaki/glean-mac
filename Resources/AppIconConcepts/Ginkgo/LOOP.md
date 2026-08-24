# Ginkgo drawing loop

Reuse guide (not this diary): [PLAYBOOK.md](PLAYBOOK.md).

Locked reconstruction target: `reference/locked-23.jpg`
(SHA-256 in `reference/locked.json`).

Liquid Glass supplies depth, specular response, and translucency in
Icon Composer. Source layers stay **flat, opaque, unmasked 1024 SVG**.
Do not paint the metallic relief from 23 into the paths.

## Canvas

```text
open -a "Inkscape" Resources/AppIconConcepts/Ginkgo/drawing/workspace.svg
```

Layers: REFERENCE (locked, 40% opacity), STEM, BLADE, VEINS.
Draw only inside DRAWING. REFERENCE is not source geometry.

## One loop

1. Write one defect (example: “petiole waist is a V, should be two C-curves”).
2. Edit only that defect, with cubics, not a 200-point polyline.
3. Render and overlay:

   ```text
   python3 Resources/AppIconConcepts/Ginkgo/loop_preview.py
   ```

   Output: `.build/icon-design/ginkgo/loop-preview.png`
4. Compare overlay at 1024 and the 32 px row. Keep at most two findings.
5. Revert the edit if the overlay got worse.

First loop is **blade outline only**. Veins after the silhouette matches.
Stem last. Then export layers into `Resources/AppIcon.icon` and
`./scripts/generate-icons.sh`.

## Loop 1 — blade outline (2026-08-23)

Defect: no blade path.

Edit: flat gold `#C8994E` cubics on `layer-blade` (`#blade-outline`).
Fill only; no metallic relief. Stem and veins still empty.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.

Findings (at most two):

1. Upper-right bite is still a deeper notch than 23; at 32 px it reads
   as a step 23 does not have.
2. Petiole is a blunt U sitting on the stem crown. The two inner
   C-curves should meet as a Y, with the right inner a sliver lower.

Do not coarsen or add veins until the user accepts the 32 px silhouette.

## Loop 1 gate (2026-08-24)

User accepted the blade silhouette at 32 px. Loop-1 findings stand as
historical notes; do not reopen them.

## Loop 2 — veins (2026-08-24)

Defect: no vein paths.

Edit: 48 cubic rays on `layer-veins`, stroke `#8B5A24` / 3.2 px, round
caps, from the petiole through the fan. Flat paint only.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.

Findings (at most two):

1. Veins are sparser and more even than 23’s packed grooves.
2. Stroke is too dark/graphic versus 23’s shallow gold relief; the
   left ear is still under-veined.

Stem stays empty until the user accepts the vein layer.

## Loop 2 gate (2026-08-24)

User rejected the even 48-ray fan: not a faithful trace, looks
programmatic. Every groove on 23 must be ID’d. Some veins join
others and do not run outer-edge-to-stem.

## Loop 3 — per-groove cubics with joins (2026-08-24)

Defect: even spaced rays instead of 23’s veins.

Edit: 110 cubics on `layer-veins`. Each path is one distal groove
followed inward; a tributary stops where it stays coincident with a
parent. 93 join a parent; 17 continue stemward. Stroke `#8B5A24` /
2.0 px.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.

Findings (at most two):

1. Some cubics still wobble or hook at joins instead of sitting in
   23’s troughs (worse on the left).
2. Stroke is still a graphic line versus 23’s shallow relief; six
   shortest distal IDs were dropped.

Stem stays empty until the vein layer is accepted.

## Loop 4 — angular peaks of the gold scalar (2026-08-24)

User accepted polar-from-petiole, r starting at 0, ±2-bin peaks.

Edit: 179 cubics on `layer-veins` from CLAHE darker-gold angular
maxima, followed inward; 154 join a parent, 25 continue stemward.
`#blade-rim` is the blade outline in the same stroke. Hub hole closed.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.

Findings (at most two):

1. Packed left-of-center is denser but still wanders vs 23’s parallel
   grooves.
2. A few strokes leave the silhouette near the bite; the hanging right
   lobe has extra tracks along the inner C-curve.

Stem stays empty until the vein layer is accepted.

## Loop 4 gate (2026-08-24)

User dropped vein tracing. At icon size the interior is texture that
does not need to be drawn. Keep a vector silhouette (blade + stem)
for tint, clear, and glass.

## Loop 5 — stem cubics, veins removed (2026-08-24)

Defect: no stem; veins still in the drawing.

Edit: gold `#C8994E` stem cubics on `layer-stem`; `layer-veins` emptied.
Single Icon Composer layer `00-leaf.svg` with `glass: true`.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.
Composer review: `.build/icon-review/glean-icon-review.png`.

Findings (at most two):

1. Left petiole join is still a small step, not a smooth Y into the
   inner C-curve.
2. Stem sits a sliver right of locked-23’s shaft.

Do not install into `~/Applications/Glean.app` until the user accepts
the Icon Composer preview.

## Loop 6 — smooth left petiole join (2026-08-24)

Defect: left stem/blade join jutted as a sharp corner.

Edit: one continuous silhouette path; stem is a continuation of the
inner C-curves, not a second fill colliding with the blade.

Overlay: `.build/icon-design/ginkgo/loop-preview.png`.
Composer: `.build/icon-review/glean-icon-review.png`.

Findings: none new at 32 px. 1024 join is a Y.

## Loop 6 gate (2026-08-24)

User accepted the glass silhouette for install into Glean.app.

## Stop

A human aesthetic gate still owns “good enough.” The loop does not.
