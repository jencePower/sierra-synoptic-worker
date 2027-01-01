# V38.1 — front types for FUSION lines (FTYPE-0.1)

Developer only. The lines of FUSION-0.1 (V38) are frozen: `fusion.js` hands over three more fields (u700, v700, MSLP), no candidate, threshold, weight or join changed.
Proof: on all 132 sealed charts coordinates, evidence and V38 types are bit-identical to tag `v38-geometry` (`study/geometry_same.js`, 26,154 points, SHA-256 a90a102b…). CSI, precision and recall are therefore unchanged.

## Why V38 types were weak in the western Atlantic
1. Unclassified coverage was the largest loss: 24 % of the located length on development charts, about a third on the V38 test charts.
2. Not the origin of the line: about nine in ten points come from vorticity lines anyway, and mixed or thermal lines were no better.
3. Not mainly new fronts: on development charts they were typed as well as known ones (.68). On the V38 test charts they were worse (.26), a small sample.
4. Stationary fronts were the weakest type (.21 found).
5. The .56 against .39 reported with V38 compared different lengths: each product was scored on what it had located itself. At identical points SYSTEMS labels were right in .402 and FUSION in .401.
6. That test sample was a hard one (samples of 32 development charts spread .44 to .64).

## What decides a type now
Additive multinomial model per region (Europe, W Atlantic, N America; blended 40W–25W): thermal orientation from 925/850/700 hPa and its reliability, wind and advection across the line per level, tendency, tracked displacement 3 h before/after, wind shift, geostrophic speed, warm ridge and occlusion evidence, place in the low, dynamics, vertical structure. The older classifiers (COMBINED, TRACK-LED, EXISTING, SURFACE) enter as evidence only in the W Atlantic; elsewhere they added nothing.
- **Inheritance**: labels are never copied. A line reads an older label only where that front runs along the same boundary (within 150 km, warm air on the same side). The same boundary 3 h before and after adds half a voice each; after a split, merge or turn there is no match and no voice.
- **Unclear stays**: open below 35 % for the best type; cold and warm also stay open without a reliable thermal orientation (reliability below .5 or contrast below 1.5 K). On development dates such labels were right in only 28–43 %.
- **Stationary** is a class with its own evidence, not the leftover. DWD charts have no stationary fronts, so the European model cannot give that type.

## Sealed test (run once, rules frozen in commit 435b1b3)
Fresh8: 66 dates (15th and 25th of 33 months) against NOAA WPC; Eu39: 12 dates in September 2026 against DWD. Share of the correctly located length (150 km). 95 % ranges from resampling charts. Full output: `types-v38.1-final-test.txt`.

| | charts | type right V38 → V38.1 | change (95 %) | given a type | right when given | same type 3 h apart |
|---|---|---|---|---|---|---|
| Europe | 12 | .713 → .726 | +.013 (−.007 to +.033) | .91 → .95 | .781 → .762 | .81 → .88 |
| N America | 64 | .542 → .616 | +.074 (+.049 to +.098) | .84 → .92 | .648 → .670 | .72 → .83 |
| W Atlantic | 60 | .572 → .686 | +.113 (+.047 to +.182) | .76 → .95 | .751 → .719 | .72 → .86 |

SYSTEMS v36.6 labels at the same points: .446 / .293 / .481. Correctly typed share of everything drawn: .447 → .463, .329 → .366, .363 → .434.

| found (recall) V38 → V38.1 | cold | warm | occluded | stationary |
|---|---|---|---|---|
| Europe | .77 → .77 | .73 → .73 | .51 → .60 | – |
| N America | .66 → .72 | .26 → .32 | .10 → .31 | .55 → .63 |
| W Atlantic | .70 → .82 | .61 → .66 | .69 → .60 | .25 → .63 |

| right when named (precision) | cold | warm | occluded | stationary |
|---|---|---|---|---|
| Europe | .82 → .84 | .73 → .75 | .66 → .60 | – |
| N America | .67 → .69 | .70 → .59 | .64 → .48 | .65 → .70 |
| W Atlantic | .73 → .72 | .76 → .69 | .83 → .86 | .75 → .72 |

## Limits
- The gain is mostly coverage: more fronts get a type at about the same reliability. Right-when-given did not change measurably in any region except perhaps N America (+.022, range .000 to +.049).
- Europe: no proven gain (12 charts, one month). Cold/warm swaps unchanged everywhere (.137 / .053 / .063).
- N America: only a third of warm and of occluded fronts are named as such; warm fronts are mostly drawn stationary, occlusions named there are right in half the cases.
- W Atlantic: occlusions found less often (.69 → .60).
- Below 3 K contrast types are weak everywhere (.36 to .56). Shallow fronts (925 hPa only) in the W Atlantic got worse (.65 → .52, few points).
- DWD and NOAA agree on the type of the same front in 58 % of the length (49 development charts); the target itself is uncertain.
- fresh8 and eu39 are spent. The next independent set is DWD October–December 2026.

## In the feed and in Front Lab (app v38.1)
`v.fus.lines[]` keeps `ty`/`tp` (V38) and adds `t2` type, `b2` best guess, `s2` second, `p2` chances, `w2` evidence best against second per group, `x2` measured values, `n2` neighbouring steps used, `h2` no reliable warm side, `f2` warm side opposite to the stored normal. If the new types fail, the lines are still published.
FUSION opens first in Front Lab / IFS (developer switch). Types can be switched V38.1 / V38, DIFFERENT marks and lists stretches where they disagree, WHY THIS TYPE explains the selected point.
Live check on the 31 Dec 2026 00Z run: lines, evidence and V38 types identical in 147 of 147 files.

## Correction 1 January 2027
The 00Z run was refused by the feed check in every attempt from 07:48 UTC: three closed fronts (start and end at the same place) carried different types at the two ends, and `typing.js` looked vertices up by place only. Vertices are now settled by their neighbours along the line. In the 31 Dec 12Z run this changes the older-type evidence at the end of 17 closed fronts and nothing else; earlier runs passed because both ends happened to have the same type.
