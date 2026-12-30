# Stage 4: geometry, continuity, tracking (GEOM-0.1)

**Note (stage 5.1): W Atlantic scores in this report used an area the bulletins only half cover and are too low. See multilevel-stage5.1.md.**

A separate product, CONTINUOUS. RAW, SYN-0.1 and ZONE-AWARE keep their geometry bit for bit. Rules frozen in commit c6c0b64 before validation.

## Continuity
Fronts are joined only along the detector's own line (zero contour of the front locator) that already connects them. In the gap: TFP keeps its sign, ABZ >= 70 % of the threshold, <= 600 km, pressure trough or cyclonic shear at >= 70 % of points, both fronts in ZONE-AWARE.
Why so strict (46 development dates, share of gap length with a forecaster's front within 100 / 250 km): all gaps 13 / 33 %; narrowly missed thresholds 26 / 46 %; without trough or shear 11 / 14 %; with it and both fronts kept 34 / 66 %.
Joined pieces are marked in the data and dashed in Front Lab. Their type is the nearer end's.

## Drawing geometry
1-2-1 smoothing of the 35 km points, never more than 25 km from the detection, ends fixed. Turning per 1000 km falls by about a quarter.

## Validation on 34 held-back dates
| | joined | on a forecaster front 100 / 250 km | CSI 50 / 100 / 150 / 250 km, ZONE-AWARE | CONTINUOUS |
|---|---|---|---|---|
| N America | 28 of 65 gaps | 30 / 61 % | .106 / .206 / .298 / .444 | .105 / .206 / .297 / .444 |
| W Atlantic | 30 of 88 gaps | 18 / 27 % | .105 / .208 / .279 / .364 | .106 / .207 / .278 / .363 |

Joining and smoothing cost no accuracy and gain none. Over the Atlantic the joined pieces are weaker than detected fronts (27 % against 41 %), so they must stay recognisable.

## Tracking, run 2026-12-30 00Z, 49 steps
| | N Atlantic | Europe | N America |
|---|---|---|---|
| gaps tested / joined | 126 / 41 | 91 / 26 | 128 / 36 |
| joined, or already one front, at a neighbouring step too | 39 | 21 | 33 |
| tracks | 299 | 271 | 275 |
| seen at one step only | 169 | 154 | 154 |
| median life of the others | 9 h | 9 h | 9 h |
| followed 24 h or longer | 30 | 27 | 35 |

More than half of the tracks exist at a single step: short pieces come and go around the thresholds. Nothing is hidden because of that.
