# Stage 6: cyclones, warm sectors, occlusions (SYS-0.1)

Developer only. Detector, all earlier products, surface estimate v36.4 and public engine unchanged (1,764 comparisons with the v36.4 feed identical; 1,491 baselines reproduce).

## 1. Corrected validation record
One area for every product and stage (score.js DOMAIN): North America 122-68W, 27-51N; Atlantic 60-30W, 38-62N west of a line from 38N 60W to 58N 30W. All 177 dates used in stages 2 to 5.1, CSI 50/100/150/250 km (validation-record.json has every set):

| Atlantic | corrected | old area |
|---|---|---|
| RAW | .138 .269 .370 .507 | .083 .158 .218 .301 |
| SYN-0.1 | .136 .267 .368 .499 | .084 .160 .221 .301 |
| ZONE-AWARE | .142 .277 .381 .522 | .088 .168 .233 .321 |
| CONTINUOUS | .144 .279 .380 .519 | |
| 925 hPa (110 dates) | .143 .286 .379 .521 | |
| surface v36.3 (110) | .149 .297 .393 .531 | |
| surface v36.4 (110) | .149 .294 .392 .528 | |

North America: RAW .441, SYN .409, ZONE .457, CONTINUOUS .456, surface v36.4 .488 at 250 km (last one 110 dates). The order of the products does not change. Bulletin positions are given to 0.1 degree, not coarsely as stage 5 said. Type scores of stages 3 and 3.1 count only fronts matched within 150 km and are hardly affected by the area; they were not recalculated.

## 2. What analysed occlusions look like in the fields (112 dates, 69,000 km)
Median theta_w contrast across them 2.4 to 2.8 K at 850 hPa (cold fronts 4.9 to 6.0 K), a weak warm ridge (0.4 to 0.9 K), vorticity 4.8 to 6.7e-5 /s (cold fronts 1.5 to 3.2), a pronounced pressure trough. Only about half lie within 150 km of any detected 850 hPa front. Recolouring fronts cannot find them.
Vorticity and trough carry nearly all the skill (AUC .85); thermal evidence alone .60 to .67. A gradient-boosted model was no better than the simple weighted sum, so the simple one is used.

## 3. Rules
* Lows: closed minimum of smoothed MSLP >= 0.5 hPa deep, vorticity >= 3e-5 /s.
* Front and low: at least 4 of 5 (same pressure basin 30 %, cyclonic wind 50 %, trough 50 %, shear 50 %, pressure rise between <= 1 hPa) and <= 700 km. Three of five: possible.
* Axes: up to three lines per low along vorticity maximum and warm tongue. 73 % of analysed occlusion length lies within 150 km of one.
* Occlusion: logistic sum of vorticity 925/700, trough, small contrast, warm ridge 925 and aloft; stretch must start within 250 km of the low, be >= 100 km long, have a warm ridge aloft on half of its length and a deep front within 300 km. One per low. Below the threshold: open. Failing a condition: rejected with the reason.
* Support 3 h before and after is a confidence level, not a condition.
* Warm sector: two fronts whose warm sides face each other across one air mass (theta_w falls <= 2 K between them), at least three rings of 50 km.
* Triple point: first place outside the occlusion where such fronts are <= 600 km apart. Never constructed when they are absent.
* Warm seclusion: closed warm core at the centre. Flagged for only 1 of 64 lows on the test dates; not validated.

Weights fitted on 177 development dates, frozen in 92c2fd9, then scored once on `fresh6` (33 dates, 32 with a usable bulletin).

## 4. Validation, reserved dates (development dates in brackets, 177, partly the fitted ones)

| | North America | Atlantic |
|---|---|---|
| analysed occlusions | 6,862 km | 14,795 km |
| diagnosed | 1,500 km, 4 stretches | 2,950 km, 14 stretches |
| precision 100 / 250 km | .40 / .87 (.42 / .62) | .54 / .75 (.53 / .80) |
| 90 % range at 250 km | .27 to 1.00 | .52 to .95 |
| recall 100 / 250 km | .06 / .11 (.06 / .10) | .13 / .26 (.13 / .27) |
| position, median | 95 km | 94 km |
| false stretches | 1 of 4 | 4 of 14 |
| lows without occlusion called occluded | 1 of 38 (3 of 200) | 0 of 6 (6 of 49) |
| occluded lows diagnosed | 1 of 7 (13 of 59) | 6 of 13 (40 of 88) |

False ones lay on analysed warm (2) and cold (1) fronts, or on no front (2).
For comparison, calling every surface line within 500 km of a low occluded: precision .15 / .47, recall .34 / .47 at 250 km.
With support at both neighbouring times, all dates together: precision at 100 km about .05 higher.
Open candidates: precision 0 / .50. Rejected: .68 / .72 at 250 km, .45 / .31 at 100 km: rejection is not proof of absence.

Life stage, reserved dates, both regions (occluded lows found; false): deepening 4 of 5; 1 of 7. Steady 2 of 8; 0 of 19. Filling 1 of 7; 0 of 18. Development dates: 26 of 52, 16 of 55, 11 of 40.

Triple points: 26 analysed, 6 candidates; 1 of 6 within 200 km, 2 of 6 within 300 km. 2 of 26 found within 300 km. Not usable as positions.

Association of fronts and lows (71 pairs): precision .87 / 1.00, recall .84 / .89. Nearest low within 500 km: .84 / 1.00 and .63 / .70. The reference itself joins fronts and lows by distance (200 km).

Warm sector, nearest analysed front on the rear side: cold .55 / .52. Forward side: warm .31 / .24, cold .40 / .33. The forward side is not reliably a warm front.

Whole chart, surface v36.4 and with occlusions: North America .105 .224 .341 .473 and .104 .226 .344 .474; Atlantic .174 .328 .455 .597 and .172 .332 .462 .602. Differences at 250 km +.001 [-.000, .003] and +.005 [-.005, .013]. Cold fronts found unchanged (.63, .75), warm .66 to .66, .85 to .86.

## 5. High-ground parallels
94 pairs on 177 dates in the scored areas.
* 50 pairs of a 925 hPa line and a high-ground line: 27 are a change of level (ends meet, theta_w differs by < 1.5 K, gradient does not relax between them), 12 are separated by a relaxed gradient, 11 undecided.
* 44 pairs of two high-ground lines: 4 in one gradient zone, 30 in between, 10 separated.
* Two different analysed fronts were present in 6 % of all pairs. But neither member of a pair is consistently the better one (.58 / .47 in the largest group), so nothing is removed.

## 6. Permanent benchmark, 30 Dec 00Z (benchmark-systems.json)
North Atlantic +33 h: none. +45 h: C4 (997 hPa, deepening) supported, 100 km. +48 h: C4 and C7 open. +66 h: C11 open. Truth follows on 2 January.

## 7. Limits
* Few cases: 18 stretches on the reserved dates. All ranges are wide.
* Recall is low by design and by nature: over North America 40 to 50 % of the analysed occluded lows are not a closed low in the smoothed model field, so they cannot be diagnosed at all.
* Bent-back fronts and seclusions have no reference in the bulletins; the separation rests on thermal contrast only.
* Europe unvalidated.
