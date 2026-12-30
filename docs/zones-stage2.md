# Stage 2: frontal zones (ZONE-0.1)

**Note (stage 5.1): W Atlantic scores in this report used an area the bulletins only half cover and are too low. See multilevel-stage5.1.md.**

Experimental, developer mode only. The detector (`ofd_v31.js`) is unchanged; `zones.js` only interprets its output.

## Method
1. **Zones**: watershed of the smoothed |grad theta_w|. Cells above 0.5 K/100 km are grouped around gradient maxima; two maxima are one zone when the gradient between them stays above 75 % of the weaker. IDs persist through a run (`zonetrack.js`, 30 % overlap).
2. **Pairs**: a section from every point (~35 km) of a front to its neighbour: gradient minimum between the maxima, warm-side orientation, own theta_w step, TFP and ABZ, separate pressure trough or shear line.
3. **Rank**: gradient, own step, ABZ, TFP, trough, shear, length; a win needs 10 %. Equal: the warm edge. Nearly equal: the front that continues.
4. **Duplicate** only if all hold: same zone at >= 75 % of points, >= 60 % beside the primary, < 250 km without partner, warm sides agree, no own 2 K step with a relaxing gradient, no separate trough or shear line, primary itself stays.
5. **No trough / shear**: trough share and cyclonic-shear share both < 30 % (the value SYN-0.1 already used) and no supported stretch of 500 km. Left out of ZONE-AWARE, still shown in Front Lab.

ZONE-AWARE = detector output minus 4 and 5. The SYN-0.1 rules for length, loops, orography and geometric duplicates are not used: against forecasters' fronts they removed fronts of average or better quality (orography rule: 68 % of what it removed matched within 250 km; all fronts: 57 %).

## Scores against NOAA WPC analyses (tuning cases only; test cases untouched)
| | found 250 km | match 250 km | CSI 250 | CSI 100 | missing km | false km |
|---|---|---|---|---|---|---|
| N America, 24 cases: RAW | 0.693 | 0.569 | 0.455 | 0.214 | 46554 | 74891 |
| SYN-0.1 | 0.618 | 0.588 | 0.432 | 0.207 | 57927 | 61109 |
| **ZONE-0.1** | 0.670 | 0.630 | **0.480** | 0.225 | 50042 | 55345 |
| W Atlantic, 24 cases (not used for any decision): RAW | 0.802 | 0.346 | 0.319 | 0.176 | 8625 | 72840 |
| SYN-0.1 | 0.769 | 0.355 | 0.321 | 0.183 | 10062 | 65856 |
| **ZONE-0.1** | 0.785 | 0.383 | **0.347** | 0.197 | 9365 | 58750 |
| 30 Dec 2026 00-09 UTC, N America: SYN-0.1 / **ZONE-0.1** | 0.678 / 0.678 | 0.511 / 0.517 | 0.411 / **0.415** | 0.232 / 0.233 | 4062 / 4062 | 6970 / 6834 |
| 30 Dec 2026 00-09 UTC, W Atlantic: SYN-0.1 / **ZONE-0.1** | 0.926 / 0.861 | 0.465 / 0.575 | 0.448 / **0.526** | 0.232 / 0.280 | 655 / 1230 | 12729 / 7922 |

Wrongly left out (at least half within 100 km of a forecaster's front): 3 in 24 cases (gloom f18, m202411 f15, m202512 f20, all 300-480 km); none on 30 Dec.

## Known limits
- Confirmed duplicates are few. Most close parallel fronts fail at least one physical test and stay; more short pieces stay as well.
- 850 hPa only: a shallow surface front without an 850 hPa trough can be left out.
- No Europe score: needs traced charts. The benchmark steps +33 to +66 h can be scored once those times have passed.

## Benchmark: IFS 2026-12-30 00Z, North Atlantic, against SYN-0.1 (website v35.9)
```
== bench30_f033 NAT valid 2026-12-31T09:00Z  raw 31 | baseline 16 fronts 19133 km | ZONE-0.1 23 fronts 20651 km | isolated 1>7 | parallel 0>0 | displacement median 0 max 0 km | separate boundary pairs {"pairs":1,"both_kept_baseline":0,"both_kept_product":1}
  retained: f3 f7 f9 f10 f11 f15 f17 f18 f19 f20 f26 f27 f29 f30
  removed: f14 1257 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  removed: f21 410 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  added: f0 581 km - secondary to f10 in zone 14, trough 100 %, shear 0 % | baseline had left it out: weak cross-front contrast (NaN K < 2)
  added: f4 274 km - primary in zone 17, trough 100 %, shear 0 % | baseline had left it out: orographic / below-ground edge (56 % of points)
  added: f5 335 km - primary in zone 16, trough 100 %, shear 36 % | baseline had left it out: short (334 km < 400)
  added: f6 369 km - primary in zone 1, trough 100 %, shear 100 % | baseline had left it out: short (368 km < 400)
  added: f8 293 km - primary in zone 2, trough 55 %, shear 0 % | baseline had left it out: short (293 km < 400)
  added: f12 384 km - primary in zone 15, trough 87 %, shear 33 % | baseline had left it out: terminal hook kept: supported (146°, contrast 3.7 K); short (384 km < 400)
  added: f13 292 km - primary in zone 1, trough 100 %, shear 100 % | baseline had left it out: short (292 km < 400)
  added: f23 293 km - primary in zone 6, trough 100 %, shear 0 % | baseline had left it out: short (293 km < 400)
  added: f25 365 km - primary in zone 4, trough 82 %, shear 100 % | baseline had left it out: short (365 km < 400)

== bench30_f045 NAT valid 2026-12-31T21:00Z  raw 27 | baseline 16 fronts 19188 km | ZONE-0.1 21 fronts 21994 km | isolated 0>3 | parallel 0>1 | displacement median 0 max 0 km | separate boundary pairs {"pairs":2,"both_kept_baseline":0,"both_kept_product":2}
  retained: f1 f2 f3 f4 f5 f7 f10 f12 f13 f17 f18 f20 f22 f25 f26
  removed: f16 708 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  added: f6 272 km - primary in zone 12, trough 100 %, shear 0 % | baseline had left it out: orographic / below-ground edge (44 % of points)
  added: f8 338 km - primary in zone 7, trough 100 %, shear 100 % | baseline had left it out: short (338 km < 400)
  added: f11 445 km - secondary to f10 in zone 3, trough 0 %, shear 86 % | baseline had left it out: weak cross-front contrast (NaN K < 2)
  added: f14 1005 km - secondary to f13 in zone 1, trough 52 %, shear 48 % | baseline had left it out: parallel duplicate of a stronger front (66 % within 250 km)
  added: f21 353 km - primary in zone 3, trough 0 %, shear 100 % | baseline had left it out: short (353 km < 400)
  added: f24 1100 km - primary in zone 9, trough 82 %, shear 0 % | baseline had left it out: parallel duplicate of a stronger front (61 % within 250 km)

== bench30_f048 NAT valid 2027-01-01T00:00Z  raw 28 | baseline 19 fronts 23554 km | ZONE-0.1 20 fronts 23357 km | isolated 1>1 | parallel 0>1 | displacement median 0 max 234.4 km | separate boundary pairs {"pairs":1,"both_kept_baseline":1,"both_kept_product":1}
  retained: f0 f2 f4 f5 f9 f11 f15 f16 f18 f19 f20 f23 f24 f25 f26 f27
  removed: f8 569 km - no surface-front support: trough 0 %, cyclonic shear 11 %, longest supported stretch 72 km
  removed: f21 706 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  removed: f22 466 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  added: f1 280 km - secondary to f5 in zone 2, trough 0 %, shear 100 % | baseline had left it out: short (280 km < 400)
  added: f7 271 km - primary in zone 17, trough 100 %, shear 0 % | baseline had left it out: orographic / below-ground edge (56 % of points)
  added: f10 714 km - primary in zone 13, trough 100 %, shear 100 % | baseline had left it out: terminal hook kept: supported (135°, contrast 3.5 K); parallel duplicate of a stronger front (50 % within 250 km)
  added: f13 278 km - primary in zone 2, trough 100 %, shear 100 % | baseline had left it out: small closed loop (ends 95 km apart)

== bench30_f066 NAT valid 2027-01-01T18:00Z  raw 24 | baseline 14 fronts 21789 km | ZONE-0.1 19 fronts 22580 km | isolated 1>5 | parallel 0>0 | displacement median 0 max 246.3 km | separate boundary pairs {"pairs":2,"both_kept_baseline":0,"both_kept_product":2}
  retained: f1 f3 f4 f6 f9 f10 f11 f12 f13 f17 f21 f23
  removed: f8 422 km - no surface-front support: trough 0 %, cyclonic shear 0 %, longest supported stretch 0 km
  removed: f18 1487 km - no surface-front support: trough 5 %, cyclonic shear 0 %, longest supported stretch 69 km
  added: f0 264 km - primary in zone 15, trough 100 %, shear 100 % | baseline had left it out: short (264 km < 400)
  added: f2 456 km - primary in zone 5, trough 100 %, shear 100 % | baseline had left it out: weak cross-front contrast (1.93 K < 2)
  added: f7 291 km - primary in zone 16, trough 100 %, shear 100 % | baseline had left it out: short (291 km < 400)
  added: f14 279 km - primary in zone 2, trough 100 %, shear 89 % | baseline had left it out: short (279 km < 400)
  added: f15 394 km - primary in zone 10, trough 100 %, shear 100 % | baseline had left it out: short (394 km < 400)
  added: f19 630 km - primary in zone 4, trough 95 %, shear 21 % | baseline had left it out: parallel duplicate of a stronger front (100 % within 250 km)
  added: f22 386 km - primary in zone 12, trough 100 %, shear 0 % | baseline had left it out: short (386 km < 400)
```
