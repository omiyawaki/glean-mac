# Ginkgo icon — reuse this, don’t repeat the vein loop

Shipped (2026-08-24): one warm-gold filled silhouette (blade + stem as a
single path), Icon Composer `glass: true`, system-light canvas fill.
No veins. Session log: `LOOP.md`. Locked photo:
`reference/locked-23.jpg` (`reference/locked.json`).

This page is the **next-time playbook**. `LOOP.md` is the diary of how
we got here, including failed interior tracing.

## What actually decided the icon

At **32 px nearest**, veins disappear. A flat gold leaf with a stem
reads as a ginkgo; a 179-path vein tracing does not. The user kept
**vector** so tint, clear, and Liquid Glass can recolor one fill.
Photographic interior (locked-23 cutout) would have kept the grooves at
1024 and broken tint.

Dock/Finder size is the product. Magnified 1024 is not.

## Do this from scratch (any Apple app icon)

1. **One object.** If it needs a caption, it is not an icon.
2. **Lock one visual target** if you are reconstructing (file + SHA-256).
   Do not chase generated variants.
3. **Draw the silhouette in cubics** (not a 200-point polyline, not an
   autotrace dump). Overlay on the target at **1024 and 32 px nearest**.
4. **Stop at 32 px and ask:** does this interior detail still exist?
   If no, do not reconstruct it. It is texture, not construction.
5. **One filled path** for parts that must look like one object (stem
   into blade is a Y, not two fills that meet at a corner).
6. **Keep source flat.** Specular, glass, and shadow live in Icon
   Composer. Do not paint metal, bevel, or drop shadow into the SVG.
7. **Review sheet** of default / dark / clear / tinted at several sizes.
   Human aesthetic gate. Then install.

Glean tools for steps 3 and 7:

```text
python3 Resources/AppIconConcepts/Ginkgo/loop_preview.py
./scripts/generate-icons.sh
open .build/icon-review/glean-icon-review.png
```

## What burned time here — skip unless 32 px shows the detail

- Even-spaced polar “vein” fans (looks programmatic).
- Tracing every groove on the photo (ridge filters, CLAHE, angular
  peaks, skeletonize of a flooded mask). The B/W gold map can look
  perfect at 1024 and still be invisible at 32.
- Using a photo cutout as the icon layer when appearances must retint.
- Overlaying only at 1024 until the silhouette already matched at 32.
- Two overlapping fills for stem and blade (sharp join).

`generate_ginkgo.py` is leftover polar scaffolding. Not the method.

## Layers

Icon Composer got **one** layer (`00-leaf.svg`). Extra layers are for
construction that still reads at Dock size, or for material that glass
should treat separately. Vein paths were extra layers of texture.

## Next Glean icon change

Read this file, `LOOP.md` (gates only), and
`../ICON_DESIGN_WORKFLOW.md` state. Do not revive the academic-packet
form or vein tracing without an explicit user request.
