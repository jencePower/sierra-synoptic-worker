# V38: combined evidence engine (FUSION-0.1)

Developer view only (Front Lab / FUSION, `fus` in the .vert files). Every older product, the detector and v36.6 are unchanged.

## How it works
1. **Pool.** Lines of the unchanged detector on theta_w at 850, 925, 700 hPa, 1 km above ground and 2 m, plus lines of highest 925 hPa vorticity. All are evaluated. Drawn from: 850 hPa + vorticity lines in Europe and the Atlantic, 2 m + vorticity lines in N America. The other levels count as evidence: drawing them too gave the same accuracy with more fragments.
2. **Evidence.** 32 values per point in 9 groups. An additive logistic model per region gives plus or minus points. All values are fitted jointly, so correlated ones share their weight. The parts add up exactly to the decision and are shown. A boosted-tree model was no better (cross-validated CSI 250 km .610 against .615).
3. **Selection.** 100 km above the first threshold, continued along the same line to a second one. Duplicates are the same boundary only if near, parallel and with warm air on the same side, so both sides of a narrow warm sector stay.
4. **Consolidation.** Following a line's own course to the one it ran beside, and direct connection of facing ends up to 300 km where the way carries evidence itself. Bridging weak stretches was tested and dropped (35 % near a front). No length rule, no smoothing.
5. **Types.** Second additive model on wind across the front, theta_w tendency, warm ridge, occlusion score, position to the low. Below 50 % the type stays open.

Development: Europe DWD March to August 2026 (72 charts), N America 240, W Atlantic 229 NOAA charts; cross-validation by whole months.

## Final test, once, on sealed dates (rules frozen in 12b12c2)
CSI 50/100/150/250 km. Full table with precision, recall, types, life stages: `fusion-v38-final-test.txt`.

| | FUSION | best older product at 250 km | difference 250 km | difference 100 km |
|---|---|---|---|---|
| Europe, DWD, 12 September dates | .222 .408 .521 .698 | CONTINUOUS .151 .301 .434 .559 | +.139 [.080 .204] | +.107 [.060 .162] |
| N America, NOAA, 32 dates | .176 .328 .452 .615 | SYSTEMS v36.6 .113 .229 .324 .456 | +.159 [.119 .205] | +.099 [.062 .132] |
| W Atlantic, NOAA, 32 dates | .172 .324 .434 .574 | SYSTEMS v36.6 .109 .237 .348 .481 | +.093 [.017 .161] | +.087 [.030 .147] |

Weak points of the final test:
- W Atlantic types: right for .39 of the located length (SYSTEMS .56); a third stays open. N America occlusions .09.
- N America is more broken up than before: longest line covers .77 of a front (SYSTEMS .84), 11.3 lines per chart against 8.0.
- W Atlantic: the model with dynamical evidence only was as good or better (.604, difference -.030 [-.082 .018]).
- Europe is one month only.

## What the evidence is worth
- Final test, full model minus thermal + vertical evidence only, CSI 250 km: Europe +.096 [.054 .152], N America +.119 [.082 .155], W Atlantic +.131 [.088 .180].
- Without vorticity lines as a source: +.047, +.061, +.071.
- Development, leaving one group out: each costs .00 to .02. Largest: thermal, convergence, time and vertical in Europe; thermal and ground height in N America. Group alone: thermal .52, vertical .52, vorticity .51, time .47, convergence .46, deformation .44, cyclone .25 (Europe, 250 km).
- 17, 12 or 8 values instead of all: .020 to .052 lower.

## Permanent benchmark, 30 Dec 00Z, +33 h against NOAA (`benchmark-fusion.json`)
CSI 100/250 km: N America SURFACE v36.4 .08/.13, FUSION .29/.55. W Atlantic .19/.70, FUSION .43/1.00. One chart. Forecasts of +45, +48, +66 h are stored and unscored.

## Status of the test sets
eu7, eu38 and fresh7 are used. V38 may not be tuned on them. A new independent set is needed for any change: DWD October to December (expected January) and new NOAA dates.
