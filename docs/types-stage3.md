# Stage 3: front types (TYPE-0.1)

Experimental, developer mode only. Geometry comes unchanged from the detector; `types.js` only decides cold / warm / stationary / unclear.

## Sign and units
`c` = speed of the boundary along `n = grad(theta_w)/|grad(theta_w)|`, the direction of the warmer air, in m/s.
`c > 0` cold front, `c < 0` warm front, `|c| <= 2.57 m/s` (5 kt, the forecasters' convention) stationary. The detector's own front speed is `-c`.
Known-answer tests in `selftest.js` check sign and size of all methods for a front moving at 8 m/s both ways, also with the line's points reversed.

## Methods (G = |grad theta_w|, 850 hPa, smoothed like the detector)
| | Equation | Limits |
|---|---|---|
| Actual wind | `c = -V.grad(G)/|grad(G)|` | 850 hPa wind, not the front's own movement. Warm air sliding up over a standing front reads as "warm" |
| Geostrophic | same, wind from Z850 | no friction or ageostrophic flow; weak in strong curvature |
| Tracked | distance along n to the same front 3 h earlier and later / 6 h | speed of the detected line. It also moves when the gradient reorganises, so it is not always movement of air |
| theta_w trend | `c = -(d theta_w/dt)/G`, centred over 6 h | contains heating and vertical motion; shown against advection `-V.grad(theta_w)` |
| Frontogenesis | `-(tx^2 ux + ty^2 vy + tx ty (vx+uy))/G`, K/100 km per 3 h | horizontal wind only; evidence, no vote |

First and last forecast steps use one-sided differences.

## Correspondence in time
A point is matched along n to a front whose warm side points the same way (45 deg), at most 110 km/h away. A match is rejected when the line runs along the gradient, when a second candidate is nearly as close (120 km), when it does not point back, or when fewer than 3 neighbouring points agree. 81 % of points get a tracked speed. Fronts get a track ID; formed, split and merged are recorded.

## Combined type
The sequence of types along the front that contradicts tracked movement (weight 1), theta_w trend (1) and geostrophic wind (0.5) least; a change of type costs 150 km of clear evidence, so short flips vanish and long sections stay. "Unclear" wins where the methods contradict. The actual wind is shown but does not vote: on fronts that forecasters call stationary its median is 2.2 m/s toward the cold air (tuning cases).
Settings were chosen on the 23 tuning cases, where the result hardly depends on them.

## Validation against NOAA WPC, +3 h forecasts, points within 150 km of a forecaster's front, N America and W Atlantic
23 independent cases, used once after the rules were fixed:

| | right | cold as warm or reverse | stationary found | macro F1 |
|---|---|---|---|---|
| Existing (actual wind) | 63 % | 10.5 % | 28 % | 0.593 |
| Geostrophic | 63 % | 10.6 % | 26 % | 0.586 |
| Tracked alone | 69 % | 6.5 % | 48 % | 0.676 |
| theta_w trend alone | 61 % | 8.1 % | 39 % | 0.592 |
| **Combined** | 66 % | 6.8 % | 44 % | 0.648 |

- Gain in points right: 3.0 percentage points, 90 % interval -1.3 to +7.4. 10 cases better, 9 worse. Not certain yet.
- Warm fronts found: 84 % existing, 73 % combined.
- Tracked alone beat the combination on both sets. Giving it more weight is the obvious next revision; it needs new independent cases.
- Stated certainty is real: all methods agree 75 % right, partly 57 %, contradiction 28 %.
- Stability on the live run (3 regions, 49 steps): cold<->warm jumps between steps 2.6 % -> 0.6 % of matched points; any change 12.4 % -> 11.5 %.

Occluded fronts are excluded from the type scores.

## Positions (found / match / CSI)
| | 50 km | 100 km | 150 km | 250 km |
|---|---|---|---|---|
| Independent, N America: RAW | .20/.18/.10 | .38/.34/.22 | .50/.44/.31 | .65/.56/.43 |
| SYN-0.1 | .18/.20/.10 | .33/.35/.21 | .45/.46/.29 | .59/.57/.41 |
| ZONE-AWARE | .20/.19/.11 | .37/.36/.23 | .49/.48/.32 | .63/.60/.44 |
| Independent, W Atlantic: RAW | .28/.12/.09 | .53/.22/.18 | .67/.28/.25 | .81/.36/.33 |
| SYN-0.1 | .27/.13/.10 | .50/.24/.20 | .63/.30/.26 | .76/.38/.34 |
| ZONE-AWARE | .28/.13/.10 | .52/.24/.20 | .66/.30/.26 | .79/.38/.35 |

## Significance score
Mean of contrast, gradient, dynamic support and age, separate from detection confidence. It separates fronts that forecasters drew from the rest only weakly (AUC 0.66 tuning, 0.65 independent; detection confidence 0.62 / 0.60). Not good enough to hide anything. Length was tried and removed: on independent cases it said nothing (AUC 0.505).
