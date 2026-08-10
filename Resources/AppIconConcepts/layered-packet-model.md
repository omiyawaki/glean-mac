# Layered archival-packet model

The archival-packet direction is now represented by a separate Icon Composer
candidate at `ArchivalPacket.icon`. It does not replace the app's current
`AppIcon.icon`.

## Physical construction

The layer order follows the way a dense research packet is assembled:

1. **Rear Wrap** — the portion of the cloth band passing behind the packet.
2. **Rear Folio Cover** — a substantial petrol-colored archival cover and one
   broad index tab that establish the outer silhouette as a research folder.
3. **Paper Block** — the warm, bulging mass of accumulated papers.
4. **Compressed Page Edges** — the lower and right side surfaces where the
   packet's thickness and irregular paper strata are visible.
5. **Top Leaf** — one quiet front page that keeps the object identifiable as
   paper without fake text or a folded-corner badge.
6. **Lower Front Cover** — a low, bowed folio face beneath the paper block that
   leaves the thick fore-edge exposed rather than turning the object into a
   closed book or satchel.
7. **Front Wrap** — the taut, off-center foreground portion of the cloth band, including
   its turn around the lower edge.

This is intentionally more than an exploded raster. Each SVG contains only
one physical surface or part, remains square and unmasked at 1024 points, and
contains no baked drop shadow. The seven surfaces are arranged into four
material groups — front binding, dense paper mass, archival folio, and rear
binding — so Icon Composer can describe their interaction without making every
sheet an independent glass tile. Icon Composer owns inter-layer shadows,
specular response, translucency, masking, and generation-specific rendering.

## Small-size strategy

- At 32 px the object should read as three masses: dark folio, thick warm paper,
  and amber wrap.
- At 64–128 px the broad lower and right edge faces establish density.
- The individual strata are supporting evidence at larger sizes; recognition
  does not depend on counting them.

## Open questions for rendered review

- Whether all paper surfaces should use glass, or whether their glass response
  makes the packet feel too translucent and polished.
- Whether the page strata remain calm under generation-27 refraction.
- Whether the vertical wrap reads as archival cloth rather than parcel ribbon.
- Whether the current packet needs a slightly wider, more overloaded bulge to
  evoke a long-used academic folder.
