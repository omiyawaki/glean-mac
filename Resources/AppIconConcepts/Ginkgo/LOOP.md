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

## Stop

A human aesthetic gate still owns “good enough.” The loop does not.
