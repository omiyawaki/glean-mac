# Calibration 02 Checkpoint Layout

Attempt `CAL02-A1` has four reconstruction checkpoints:

1. `blockout`
2. `proportion-correction`
3. `contour-plane-correction`
4. `final`

Each checkpoint records:

- authoritative `.blend` hash
- render hashes for primary and diagnostic views
- source/render registration record
- landmark and silhouette measurements
- direct correction notes
- construction-map delta
- next action or blocker

If Attempt 1 fails, freeze all `CAL02-A1` files and create
`checkpoints/attempts/CAL02-A1-failure-map.md`. Attempt 2 may address only
listed failures with the same frozen references, crops, cameras, and thresholds.
