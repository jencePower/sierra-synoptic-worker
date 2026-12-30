# Stage 5.1: multi-level frontal objects (MLF-0.1)

Developer only. The detector, RAW, SYN-0.1, ZONE-AWARE, CONTINUOUS and the public engine are unchanged (1,176 step products identical to v36.3).

## Correction to earlier Atlantic scores
The coded bulletins end along a diagonal from about 38N 60W to 58N 30W. About half of the box used until now (60-38W, 30-62N) contains no forecaster fronts, so correct detections there counted as false. New area: lon <= -60 + 1.5 (lat - 38), drawn from bulletin coverage only. ZONE-AWARE on the Atlantic at 250 km: .29 before, about .51 now. All W Atlantic scores in the reports of stages 2 to 5 are too low, and comparisons made there are uncertain.
On the stage 5 dates the surface estimate is then not better than ZONE-AWARE at 250 km (.491 against .508) and slightly better at 100 km (.287 against .271).

## Rules
* Weak sections: the 925 hPa detector is run again with thresholds x 0.65. A section seen only there is used when an 850 hPa front is linked to at least half of it, trough or cyclonic shear is present at 70 % of points, median vorticity >= 1e-5 /s and median pressure Laplacian >= 0.1e-10 hPa/m2; gaps up to 600 km. A section on its own also needs a 700 hPa link over 70 %. Gaps that satisfy the stage 4 contour rule are joined as well. Geometry is always the 925 hPa contour. Marked j, e, w (s = a high-ground front followed over low ground).
* High ground: a front 1 km above terrain within 150 km of a 925 hPa line with the same warm side is the same boundary and is not drawn twice.
* Elevated: 850 hPa zone-aware fronts with no surface line below them within a slope of about 1:400. Never promoted.
* Objects: strongest links first; a link is refused when two fronts of one level that run side by side would share an id. New links need 50 % overlap, links of the previous step 10 %.

Chosen on 79 already used dates, frozen in 6ccb2e0, then scored once on 33 new dates (`fresh51`). `fresh6` is untouched.

## Validation, 33 new dates
CSI 50 / 100 / 150 / 250 km:

| | North America, low ground | N America, all | W Atlantic |
|---|---|---|---|
| ZONE-AWARE 850 | .107 .219 .318 .477 | .101 .204 .300 .451 | .134 .276 .383 .526 |
| CONTINUOUS 850 | .106 .220 .318 .473 | .099 .204 .299 .448 | .137 .284 .383 .521 |
| surface estimate v36.3 | .124 .250 .345 .468 | .110 .219 .310 .435 | .160 .323 .430 .603 |
| joins only | .124 .249 .342 .465 | .110 .218 .309 .434 | .160 .320 .430 .604 |
| **surface estimate MLF-0.1** | .128 .257 .354 .485 | .114 .225 .317 .447 | .157 .316 .428 .598 |
| MLF-0.1 + elevated | .132 .262 .364 .506 | .119 .232 .332 .473 | .149 .297 .404 .576 |

MLF - v36.3, 90 % ranges: NAM +.007 [.000, .015] at 100 km, +.017 [.004, .034] at 250 km; Atlantic -.007 [-.015, .002], -.005 [-.016, .005].
Recall / precision 250 km: NAM .59/.69 to .62/.69, Atlantic .77/.74 to .77/.73. Median offset NAM 79 to 78 km, Atlantic 71 to 70 km.
v36.3 surface estimate minus ZONE-AWARE, both independent sets (65 dates): NAM low ground +.048 [.025, .073] at 100 km, +.018 [-.015, .046] at 250 km; Atlantic +.032 [-.001, .065], +.029 [-.008, .062]. The gain is in position, not in finding more fronts.

Added sections, share with a forecaster's front within 100 / 250 km:

| | NAM km | | Atlantic km | |
|---|---|---|---|---|
| extensions | 4142 | .58 / .91 | 1907 | .08 / .37 |
| joined gaps | 1723 | .18 / .43 | 2007 | .22 / .83 |
| weak on its own | 527 | .13 / .40 | 0 | |
| followed from high ground | 516 | .14 / .27 | 103 | .00 / .00 |

Detected NAM lines overall: .44 / .69. So extensions helped over North America; joined gaps did not prove themselves.
Isolated pieces NAM 104 to 100, Atlantic 124 to 118. Parallel candidates 112 to 106 and 132 to 123. Of the remaining 229 parallels, 112 involve a high-ground front, 79 lie in the same gradient zone but failed the duplicate test, 2 are demonstrably distinct, 36 unclear.
Cold fronts found (250 km): NAM .63 to .65, Atlantic .83 to .83.

Warm fronts: ZONE-AWARE found 2,790 km that the v36.3 surface estimate missed (both regions). MLF recovers 427 km at the surface; another 1,343 km are in ELEVATED. Warm fronts found NAM .55 to .59, Atlantic .68 to .68.
Elevated fronts near a forecaster's front within 250 km: 850+700 hPa .54 / .36, 850 hPa only .40 / .39 (NAM / Atlantic). Adding them to the surface chart helps over North America (+.021 [.002, .039]) and hurts over the Atlantic (-.023 [-.044, -.004]), so they stay separate.

Objects, share of the 925 hPa line (elevated: 850 hPa line) near a forecaster's front within 250 km: deep .76 / .81, shallow .49 / .44, elevated .08 / .15. Not probabilities.

Significance (AUC, front mostly within 250 km of an analysed one): existing .677 / .728, with vertical coherence .688 / .764 (161 and 99 fronts). Higher on every set tried, by .01 to .04. Diagnostic only.

## Persistence (one forecast run, 30 Dec 00Z, 49 steps, three regions; not independent, the link memory was chosen on it)
* Share of 850 hPa points keeping their id over 3 h: single lines 92.3 / 93.6 / 92.6 % (NAT / EU / NAM), objects 90.8 / 87.4 / 88.6 %. Objects regroup.
* Length-weighted median life: single lines 45 / 42 / 42 h, objects 66 / 42 / 54 h.
* Seen at one step only: deep objects 14 / 14 / 5 %, all others 53 to 73 %. Deep objects are also longer, which helps.

## Permanent benchmark (NAT +33/45/48/66 h, benchmark-multilevel.json)
65 baseline fronts: 26 at the surface, 2 partly, 19 surface and elevated parts, 12 elevated only, 6 in neither. Lines / km: SYN-0.1 65 / 83,664; v36.3 77 / 64,095; MLF 76 / 68,972; elevated 78 / 40,429. Isolated pieces 3, 13, 12. Parallel candidates 0, 13, 13. No detected 925 hPa point moved.

## Limits
* Truth: North America and the western Atlantic only. Europe unvalidated.
* Few dates carry the added sections; single long pieces decide their scores.
* Fragmentation is hardly lower than in v36.3.
* Lines without a linked 850 hPa front have no type (grey).
