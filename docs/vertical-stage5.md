# Stage 5: vertical frontal structure (VERT-0.1, SFC-0.1)

**Correction (stage 5.1): the W Atlantic scores below used an area that the bulletins only half cover and are too low. See multilevel-stage5.1.md.**

Developer only. The 850 hPa detector, all earlier products and the public engine are unchanged.

## Data
Every live step holds, from the same run and valid time (checked per GRIB message and again when the vertical file is built):

| | T | humidity | wind | height | vertical motion |
|---|---|---|---|---|---|
| surface | 2 m | 2 m dew point | 10 m | terrain, surface pressure, MSLP | - |
| 925, 700 hPa | yes | yes | yes | yes | yes |
| 850 hPa | yes | yes | yes | yes, in the display fields | yes |

* The 850 hPa height is not in the level file. It is interpolated between 925 and 700 hPa and used only for slopes and drawing.
* No level between 925 and 850 hPa, or between 850 and 700 hPa, so depth is known in steps of roughly 0.7 and 1.5 km only.
* Below ground: a level counts only where surface pressure exceeds it by 15 hPa. ECMWF's values below ground are never used.
* 2024 dates have no surface geopotential: terrain is taken from a 2025 run.

## Detection at other levels
The same engine is given theta_w of the other level (exact inverse to a saturated 850 hPa temperature). Through this route 850 hPa is reproduced to about 1 km; the published 850 hPa fronts are used as they are.
Factors on both thresholds (K1, K2), chosen on the 24 tuning dates: 925 hPa 1.2, 1 km above terrain 1.2, 700 hPa 0.75, 2 m 1.0. The 700 hPa factor gives the same exceedance frequency as at 850 hPa; 925 hPa and 2 m are the best mean CSI over both regions and all distances; 1 km above terrain uses the 925 hPa value (1.5 scored the same). K1 and K2 were not tuned separately.

## Association
From each lower front along its thermal normal: the upper front may lie 100 km (150 km for 850 to 700) toward the warm air up to a slope of 1:400 toward the cold air. Required: direction within 45 degrees, contrast across 300 km of at least 1 K at both levels and within a factor 3.3, mutual match, four neighbouring points, no second candidate within 100 km. Otherwise there is no link and the reason is kept.
Evidence (unweighted mean, not a probability): overlap, direction, contrast, zone present between the levels, trough and cyclonic shear, lean.
Classes at 850 hPa: deep (925 and 700 linked), low-level (925), elevated (700 but nothing below), 850 only, high ground (925 below ground), unclear.

## Surface estimate
925 hPa fronts after the unchanged zone rules; over high ground the fronts 1 km above the terrain. No extrapolation (see below). Solid where 850 hPa supports it, dashed elsewhere.

## Validation
Rules committed in b4e8826 before any validation date was scored. 32 new dates (`fresh5`), one 3-hourly WPC bulletin each. `fresh6` (33 dates) has not been looked at. Forecast fields are +3 h. Bulletin positions are coded coarsely, so 50 km scores are of limited value. Ranges: 90 %, resampling dates.

CSI at 50 / 100 / 150 / 250 km where 925 hPa is above ground:

| | North America | W Atlantic |
|---|---|---|
| 850 hPa | .100 .202 .293 .437 | .081 .146 .201 .274 |
| 925 hPa | .135 .265 .359 .483 | .087 .181 .235 .322 |
| 1 km above terrain | .106 .215 .300 .420 | .082 .188 .257 .331 |
| 2 m | .110 .235 .326 .453 | .039 .083 .120 .177 |
| ZONE-AWARE 850 | .105 .212 .308 .457 | .086 .156 .216 .294 |
| surface estimate | .140 .277 .376 .504 | .093 .189 .244 .334 |

Recall / precision at 250 km: ZONE-AWARE .66/.59 and .82/.32; surface estimate .61/.74 and .80/.36. Median offset of matched fronts: NAM 89 to 74 km, W Atlantic 62 to 68 km.
Surface estimate minus ZONE-AWARE: NAM +.065 [.033, .099] at 100 km, +.047 [.000, .096] at 250 km; W Atlantic +.033 [.008, .062], +.039 [.008, .072].
Including high ground (NAM): ZONE-AWARE .188 / .418, 925 hPa alone .199 / .365, surface estimate .238 / .451 at 100 / 250 km.

Share of detected 850 hPa front length with a forecaster's front within 250 km:

| | deep | low-level | elevated | 850 only | unclear | high ground |
|---|---|---|---|---|---|---|
| North America | .86 | .44 | .36 | .24 | .35-.60 | .44 |
| W Atlantic | .43 | .24 | .05 | .03 | .19-.23 | (.54, 366 km only) |

Extrapolating linked 925 hPa fronts down their measured slope (half / full): NAM CSI at 100 km .238 to .227 / .196, W Atlantic .193 to .164 / .136. At 250 km NAM +.01, W Atlantic -.01 / -.02.

Regimes (share of forecaster front found within 100 / 250 km, ZONE-AWARE then surface estimate):

| | dates | ZONE-AWARE | surface estimate |
|---|---|---|---|
| cold outbreak, NAM | 7 | .26 / .51 | .59 / .83 |
| warm fronts, NAM | 24 | .33 / .71 | .38 / .63 |
| warm fronts, W Atlantic | 12 | .72 / .95 | .59 / .92 |
| within 800 km of a low below 990 hPa, W Atlantic | 14 | .62 / .88 | .60 / .88 |
| high ground, NAM | 32 | .14 / .35 | .17 / .36 |

Fronts present near 925 but not 850 hPa: 8,005 km (NAM). Present near 850 but not 925 hPa: 13,233 km; the surface estimate loses nearly all of these.

Types on 850 hPa fronts, share correct where classified: EXISTING 49.9, COMBINED 63.5, with 925 hPa wind 63.7, stability 64.6, tilt 64.2, wind + stability 65.8 % (difference to COMBINED -0.8 to +5.2). No variant is reliably better on all three sets. Tilt separates warm from stationary fronts with AUC .41, .54, .70 on the three sets: not stable. COMBINED measured on the 925 hPa fronts: 64.0 %, cold and warm mixed up 5.7 % (850 hPa: 9.2 %, other fronts and points).

## Permanent benchmark, 30 Dec 00Z, North Atlantic +33/+45/+48/+66 h (benchmark-vertical.json)
Baseline 65 fronts, 83,664 km; surface estimate 77 lines, 64,095 km. 25 baseline fronts have a full counterpart, 22 a partial one, 18 none. Isolated pieces 3 to 13, parallel candidates 0 to 13. Reasons per front in the file. No truth yet: bulletins are fetched on 2 January.

## Limits
* Truth is North America and the western Atlantic. Europe is not validated.
* Forecasters' analyses are not exact and use surface data the model fields do not contain.
* The surface estimate is more broken up than 850 hPa fronts and misses elevated ones.
* "Deep" says the front is seen at three levels. It is not a statement about intensity or rain.
