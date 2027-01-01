# V38.2 — synoptic renderer (RENDER-0.1)

Developer only, app side only. FUSION-0.1 lines (V38.0) and FTYPE-0.1 types (V38.1) are frozen; the feed is unchanged. `render.js` (same text in the app and here) makes a second, drawn line from each scientific line. Taps, cross-sections, types and comparisons keep reading the scientific one; nothing reads the drawn one back.

## Curve
Resampled every ~10 km along the line, then the curve that stays closest while its curvature changes as little as possible (penalised least squares, third difference). Compared on development charts (1,463 lines, 1,018 sharp kinks), limit 25 km:

| method | kinks left | turning over 100 km kept | wave 400 km / 60 km kept |
|---|---|---|---|
| Gaussian, 220 km | 357 | .85 | .82 |
| second difference (cubic smoothing spline), 220 km | 287 | .90 | .91 |
| third difference, 220 km | 285 | .92 | .93 |
| third difference, 400 km | 176 | .81 | .70 |

Chosen: third difference, half response at 260 km (227 kinks left on the same lines). An interpolating spline through the points was not pursued: it keeps every kink. Agreement with NOAA or DWD was not used to choose.
Held: end points (0), points where another front ends (0), type changes (4 km). Limit 25 km per point. A point whose drawn place has under 80 % of the theta-w gradient at both 925 and 850 hPa is pulled back. No drawn line may cross itself or another front where the scientific one does not.
A kink = more than 30 degrees between the 20 km before and after. Those that remain are nearly all corners of the scientific line (over 50 degrees within 60 km); rounding them needs more than 25 km.

## Symbols
Side from the physical warm side (types V38.1: their own, `f2`) or the movement for occlusions, weighted over 75 km, never from the drawing direction. Spacing 46 px, even inside each type section, none on a type change; base on the curve; the least bent place nearby; stretches shared by two lines carry one set.
Found on the way: the app v38.1 ignored `f2` for triangles and semicircles, so 3 % of cold/warm symbols pointed the wrong way (253 of 8,198 on the 31 Dec run). Corrected in the plain drawing too.

## Weight and certainty
ALL FRONTS: one weight, plus open and rejected candidates. OPERATIONAL (experimental): quiet ground, isobars of the run, full weight for lines of 800 km and more with 5 K contrast, the rest thinner. Nothing is hidden. On development charts the heavy lines lay within 150 km of an analysed front in .71/.71/.73 of their length (Europe, W Atlantic, N America), the thin ones in .46/.48/.50, but the rule is about size and strength, not a score.
Certainty is a separate mark: black dots on stretches that were connected or followed, or whose evidence is under the starting limit. Type open: grey dash-dot, no symbols.

## Validation (`study/render_validate.js`, full output `render-v38.2-validation.txt`)
| | charts | shift median / 95 % / max km | kinks | CSI 250 km scientific → rendered |
|---|---|---|---|---|
| Europe, DWD | 12 | 0.8 / 4.1 / 22.9 | 156 → 73 | .708 → .711 |
| N America, NOAA | 64 | 1.0 / 4.0 / 25.0 | 554 → 181 | .577 → .579 |
| W Atlantic, NOAA | 60 | 0.6 / 3.8 / 20.5 | 194 → 76 | .675 → .677 |
| live run 31 Dec 00Z, 3 regions | 147 | 0.6–0.7 / 6.5 / 25.0 | 987 → 255 | – |
| benchmark 30 Dec 00Z | 30 | 0.6 / 5.6 / 25.0 | 177 → 63 | +33 h: .55 → .56, 1.00 → 1.00 |

End points moved: 0. Type changes: median about 1 km, max 4. Self-crossings 35 → 20, none added; real crossings between lines 24 → 17. Symbols against the stored orientation at the nearest point: 0.7–0.9 %, all at single points where the orientation flips within 75 km.
These charts were already spent for detection and types; here they only show that drawing changes nothing.

## Limits
- Hairpins and right-angle joins of the scientific lines stay visible.
- A 300 km wave loses 6–24 % of its height depending on its phase to the grid, a 400 km wave about 9 %, a 600 km wave 1–4 %.
- Short type sections at small scales have no room for a symbol; only the colour shows.
- Two lines may still share a stretch; both are drawn, on top of each other.

## App v38.3: one front product for all charts
Until v38.2 FUSION, SYSTEMS and MULTI-LEVEL counted as active only while Front Lab was open; other charts silently used SYN-0.1. The choice now belongs to the IFS mode: MSLP, 850 hPa temperature, 850 hPa theta-w, Composite, the satellite overlay, the low inspector and the WHY text read the same front objects, types and drawing settings. Checked in three regions on desktop and phone: coordinates, types and normals identical to Front Lab. The banner and the FRONTS panel name the product that is really drawn, including loading, missing file and runs without FUSION (then SYN-0.1, stated). MULTI-LEVEL shows its surface estimate outside Front Lab. No change to detection, types, feed or the public engine.
