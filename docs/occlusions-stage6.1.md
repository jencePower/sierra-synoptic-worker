# Stage 6.1: finding occlusions (SYS-0.2, occlude.js)

Developer view only. `systems.js` (SYS-0.1, app v36.5) is unchanged and stays the reference; both versions are in the feed (`sys.occ`, `occ2`) and in Front Lab / SYSTEMS.

## Result, one-time validation on sealed dates (rules committed in 89cddce before they were opened)

Precision and recall by length at 50 / 100 / 150 / 250 km.

| Dates, forecasters | version | shown | precision | recall | false (per closed low) | median error |
|---|---|---|---|---|---|---|
| fresh61, NOAA WPC, N. America, 33 charts, 22 occlusions | v36.5 | 3 | .20 .40 .67 .93 | .02 .04 .05 .07 | 0 (.00) | 109 km |
| | 6.1 | 6 | .33 .52 .63 .81 | .07 .09 .11 .13 | 1 (.02) | 71 km |
| fresh61, NOAA WPC, W. Atlantic, 33 charts, 31 occlusions | v36.5 | 17 | .25 .46 .66 .80 | .06 .11 .17 .25 | 4 (.12) | 86 km |
| | 6.1 | 22 | .31 .48 .60 .74 | .12 .21 .31 .42 | 6 (.18) | 70 km |
| eu61, DWD, E. Atlantic and Europe, 18 charts, 49 occlusions | v36.5 | 13 | .06 .28 .38 .53 | .01 .04 .06 .10 | 5 (.07) | 98 km |
| | 6.1 | 22 | .13 .22 .33 .52 | .04 .05 .08 .14 | 10 (.13) | 124 km |

- Recall gain at 100 km: N. America +.05 [.01 .14], W. Atlantic +.09 [.02 .17], Europe +.01 [-.01 .05] (95 % range over dates).
- W. Atlantic: recall doubled at 100 km with about the same precision; precision at 250 km went from .80 to .74 (ranges overlap). N. America rests on 3 and 6 lines.
- **Europe is not validated.** In April, June and August half of what either version shows is not near an occlusion DWD analysed. On the development months (March, May, July) it was .75 at 250 km; that did not hold.
- Found (half the line within 250 km), v36.5 -> 6.1: with a closed low 10 -> 13 of 25 (Atlantic), 2 -> 3 of 10 (N. America), 5 -> 5 of 34 (Europe); without a closed low 0 -> 0 of 6, 0 -> 1 of 12, 1 -> 1 of 15. **Occlusions without a closed low are still almost never confirmed**, although they are now discovered.
- Life stage (all three regions), v36.5 -> 6.1: deepening 6 -> 6 of 18, steady 6 -> 12 of 53, filling 6 -> 5 of 31. The gain is in steady cyclones, not in filling ones.
- Supported lines without a closed low: 2 on the sealed dates (1 false). Too few for a statement.
- Ambiguous lines are less precise than supported ones over N. America and the Atlantic (.14 and .40 at 100 km), not over Europe (.30 against .22).
- Lows without an analysed occlusion that still got one: 0 of 45, 3 of 12, 9 of 47 (v36.5: 0, 3, 6).
- Warm and cold fronts within 100/250 km: unchanged to .02 in every region. All fronts, CSI 250 km, 6.1 minus v36.5: .000, +.017 [-.01 .06], +.008 [.00 .02].

## What was learned on the development dates

1. **Discovery was not the bottleneck.** The axes of SYS-0.1 already ran along 83 % / 94 % of the analysed occlusions. Closed low within 300 km of the low end: 68 / 78 %; minimum of the unsmoothed pressure 81 / 66 %; vorticity maximum 68 / 90 %. Smoothing hides some centres over N. America, but adding them did not bring more confirmed occlusions.
2. **Which structure lies along analysed occlusions** (97 dates each, share within 100 km, N. America / Atlantic; km of candidate line per chart): 925 hPa vorticity lines .52 / .65 (2200 / 2100), axes .64 / .63 (5000 / 2150), pressure troughs .81 / .55 (13700 / 2000), 850 hPa fronts .39 / .44, warm ridges 850 hPa .15 / .21, 700 hPa .11 / .18. Warm tongues alone are a poor guide to where forecasters draw the line.
3. **Two conditions of SYS-0.1 hardly confirmed anything.** Same evidence threshold on vorticity lines with and without "warm ridge aloft along half the line" and "deep front within 300 km": Atlantic precision .48 against .44 at 100 km, recall .16 against .27. They were replaced, not dropped: the trough and the vorticity line must confirm the same stretch independently, the evidence must hold 3 h before and after, and near a closed low its axis must agree. The threshold and weights are those of SYS-0.1.
4. **More features do not help.** With the same candidates, distance to centres, fronts, levels taken separately, time and line context, and also a gradient-boosted model, raised average precision by .01 to .05 (cross-validated by date). The fields contain little more about it than the score already uses.
5. **History.** 12 h of one run (18 European dates, 53 candidates): evidence 6 h and 12 h earlier along the moving centre AUC .50 and .46, pressure tendency .33 to .42 (range .18 to .57), 3 h before/after .65/.63. Only the 3 h check is used. Sample small.

## Why occlusions are missed (development dates, missed / found)

| | N. America (103/23) | W. Atlantic (108/65) | Europe (31/15) |
|---|---|---|---|
| no front at 925, 850 or 700 within 150 km | 40 / 4 % | 20 / 27 % | 35 / 13 % |
| contrast at 850 below 2 K | 63 / 34 % | 35 / 44 % | 54 / 53 % |
| vorticity below 4e-5 /s | 51 / 4 % | 23 / 3 % | 67 / 6 % |
| no closed low within 300 km | 40 / 4 % | 28 / 10 % | 64 / 13 % |
| front at 700 only | 13 / 0 % | 9 / 3 % | 12 / 13 % |
| warm ridge at 700 only | 11 / 13 % | 8 / 12 % | 3 / 6 % |
| one-sided contrast of 5 K or more (ordinary or bent-back front) | 4 / 4 % | 12 / 4 % | 3 / 6 % |
| filling cyclone | 31 / 34 % | 25 / 21 % | 12 / 33 % |
| evidence below the threshold | 92 % | 92 % | 100 % (missed) |

Mostly decaying occlusions with weak circulation and little thermal contrast left, which forecasters carry on from earlier charts, clouds and observations. Bent-back fronts are a small part. Vertical resolution: a signal only at 700 hPa in about one in ten; levels above 700 hPa were not tested.

## European archive (branch `eu-archive`)

- Source: DWD, Europaeischer Wetterbericht, http://download.dwd.de/pub/EMB/ (official download, the last two to three quarters). 428 surface charts North Atlantic/Europe, March to September 2026, 00 and 12 UTC, read without manual work; monthly job, new quarters are added, nothing is replaced. Only line positions are stored, not the pictures. Name the source: Deutscher Wetterdienst.
- `dwd_fronts.py`: fronts are the only thick long lines; type from the symbols; projection fitted to coastlines (94 % land/sea agreement). Checked on 8 charts that DWD also publishes in colour: 99 % of the line length found, 95 % with the right type. Pieces drawn without a symbol stay `u` (unknown) and never count as occlusions.
- 42 dates with ECMWF fields: every fifth day, whatever the weather. eutune (Mar, May, Jul) development, eu61 (Apr, Jun, Aug) now used once, eu7 (Sep) sealed.
- KNMI's chart service answered "rate limit exceeded" with the public key; FMI offers no front query; Met Office charts are not open for automatic collection. Not used.

## Permanent benchmark, 30 Dec 2026 00Z, North Atlantic (`benchmark-occlusions.json`)

| step | v36.5 | 6.1 supported | 6.1 ambiguous |
|---|---|---|---|
| +33 h | none | none | 2 |
| +45 h | 100 km | 450 km at 51 N 58 W | 2 |
| +48 h | none | 350 km at 51 N 57 W | 2 |
| +66 h | none | 150 km at 50 N 8 E, 250 km at 53 N 56 W, 150 km at 50 N 5 E | 2 |

Not yet compared with analyses: the valid times are 31 December to 1 January.

## Limits

- Recall stays low. The agreement between weather services on occlusions is itself limited (CSI at 150 km against the Met Office: .25 to .51, SATFRONT paper), so neither set is exact truth.
- fresh61 and eu61 are now development data. Next stage: fresh7, eu7 and the winter quarter DWD publishes in January.
- Triple points are not diagnosed by 6.1; those of SYS-0.1 stay experimental.
- South of about 35 N (subtropical lows) nothing was validated.
