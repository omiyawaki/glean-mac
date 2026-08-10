# Native Apple app-icon study

Date: 2026-08-10

## Scope and evidence

This study resets the Glean icon exploration against Apple's current app-icon
language rather than treating generic monochrome document glyphs as a plausible
final direction.

Primary references:

- [Apple Human Interface Guidelines: App icons](https://developer.apple.com/design/human-interface-guidelines/app-icons/), updated June 8, 2026.
- [Apple Design Resources](https://developer.apple.com/design/resources/), including the iOS, iPadOS, and macOS 27 kits and app-icon template.
- [WWDC26: Icon Composer for Beginners Group Lab](https://developer.apple.com/videos/play/wwdc2026/8012/).
- Current Apple-distributed App Store artwork for Books, Freeform, Pages,
  Journal, Developer, Podcasts, News, and Files, captured on 2026-08-10.

The local Mac currently runs macOS 26.6.1, so its installed system icons are
useful only as a previous-generation comparison. The App Store does not expose
an icon-format version number. Conclusions specific to generation 27 therefore
come from the 2026 HIG and WWDC26 guidance, while the contact sheet represents
current Apple-distributed default artwork.

## What makes the current icons feel authored

### One object, not a bundle of symbols

The icon usually presents one coherent object or emblem: an open book, a pen,
a folder, a broadcast target, or four journal leaves. Even when several pieces
are present, they assemble into a single visual object rather than a rebus.

### Familiar concept, bespoke construction

Apple often chooses an ordinary metaphor. The professionalism comes from the
specific contour, proportion, overlap, and material treatment, not from making
the metaphor obscure. The Books icon is unmistakably an open book, but its
page curvature, center seam, layered backing, and warm internal shading make it
specific rather than clip art.

### Depth is structural

Foreground shapes overlap in two to four broad layers. The depth relationship
is understandable before highlights or shadows are added. Liquid Glass then
reinforces those relationships with refraction, translucency, and specular
response; it does not rescue weak geometry.

### Surfaces have hierarchy

Primary faces are broad and calm. Secondary layers appear behind or beneath
them. Edge highlights trace a surface boundary instead of acting like a generic
outline. Shadows are short and local, describing separation rather than making
the object float theatrically.

### Color carries recognition

Each icon is organized around a small, memorable color relationship: warm white
paper on orange, cyan marks on deep blue, orange pen on red, blue folder on
white. At 32 px, fine detail disappears but the dominant hue, value pattern,
and object orientation remain recognizable.

### Optical correction beats geometric regularity

Objects are centered by visual weight. Curves, gaps, and highlights vary where
necessary; repeated pieces are not merely duplicated and rotated. Diagonal
objects are enlarged to retain presence, and negative spaces remain open at
small sizes.

### Generation 27 is sharper, not glassier

Apple's WWDC26 guidance says generation 27 applies updated rendering to an
existing Icon Composer document, with less translucency for sharper, more
legible icons. Designers are asked to review specular behavior, shadows, and
refraction on overlapping layers. The lesson is to use fewer, clearer layers
with better separation, not to add more glass effects.

## Why the first Glean rounds looked like clip art

1. They used the visual grammar of interface glyphs: flat black fills, generic
   folded corners, text-line slots, and uniform rounded rectangles.
2. They combined several labels for the idea — paper, gathering, selection,
   and sometimes a letter — rather than designing one memorable object.
3. Their contours came from assembled primitives rather than an observed or
   intentionally modeled form.
4. The monochrome gate was treated too much like a destination. Silhouette is
   still a useful test, but Apple-style app icons depend on color, overlapping
   surfaces, and controlled material depth.
5. The options were differentiated mainly by symbol arrangement, not by an
   ownable object, pose, or material identity.

## Revised bar for Glean

- Begin with one modeled object, not a black glyph.
- Make the object understandable without a folded-corner badge or fake text.
- Use two to four broad foreground layers whose overlap explains the depth.
- Give Glean an ownable pose and proportion before applying materials.
- Establish a distinctive two-color value relationship that survives at 32 px.
- Use Icon Composer for system material response; do not bake generic bevels,
  glass rims, or drop shadows into the source layers.
- Test every candidate in Default, Dark, Clear, and Tinted appearances, but keep
  the same core object in all six renditions.

## Design consequence

The existing Paper Kernel, Folded G, Folio Sheaf, and Folded Sheet drawings do
not advance as icon candidates. They remain useful as a record of rejected
glyph-based thinking. The next exploration should start from a small number of
physical-object studies — for example, a deliberately modeled research folio,
a bound sheaf with an ownable profile, or a paper form whose fold is the object
rather than a document badge — and only then reduce each study for small sizes.
