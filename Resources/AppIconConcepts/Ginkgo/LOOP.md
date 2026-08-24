# Ginkgo drawing loop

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

## Stop

A human aesthetic gate still owns “good enough.” The loop does not.
