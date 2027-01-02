# V38.4 — temporal continuity and operational refinement

Detection (FUSION-0.1) and types (FTYPE-0.1) are frozen. New: names and history beside the lines, a small file for the charts, symbols that travel with the front, three weights in OPERATIONAL.

## 1 Tracking (`fusetrack.js`, FTRACK-0.1)
Each point is first moved with the air: fronts travel with about 3/4 of the 925 hPa wind across them (r .8 in Europe and the Atlantic, .6–.65 in N America; measured on the 31 Dec 00Z run). The same boundary is there 3 h later if a front of similar direction (45°) lies within 90 km of that place and the way back leads to the same front. One name passes to the line that shares most length (at least 30 % of the smaller). No match, no continuity.
Chance test (run 31 Dec 00Z, steps 72 h apart): found again .63–.75, by chance .04–.08. Two 3 h links agree with the direct 6 h link in 99 %.
Names: `tid` front, `sid` system (fronts that touch within 60 km), `since`, `ev` (formed, entered, split, merged, back after one missing step), `move` km in 3 h, `per` share present 3 h before and after, `mk` place markers for the symbols. A missing step is never filled with a drawn line.

Three runs (31 Dec 00Z and 12Z, 1 Jan 00Z), full output `tracking-v38.4-runs.txt`:
| | found again after 3 h | keeps its name (of that) | same type | moved km/3 h, median / 95 % | life, by length |
|---|---|---|---|---|---|
| Europe | .69–.70 | .86–.88 | .87–.89 | 39–42 / 133–141 | 27 h |
| W Atlantic | .75–.77 | .84–.86 | .84–.85 | 38–41 / 138–151 | 39–57 h |
| N America | .62–.65 | .81–.83 | .84–.87 | 39–41 / 114–116 | 18–30 h |

Of the length not found again about 20 % is back after 6 h, 26–36 % still has an open candidate at the place (just under the limit), about half is gone. Single-step fronts are 7–10 % of the length. Names belong to one run: between two runs 12 h apart only 38–77 % of the pairs stay paired for 24 h.

Symbols: distance to the nearest symbol of the same front 3 h later, in spacings: .22–.23 before (chance is .25), .08–.10 now for a full region; alternating symbols keep their kind .57–.65 before, .75–.89 now.

## 2 OPERATIONAL
Weight from size and persistence, nothing hidden. Share of length within 150 km of an analysed front (development / later test charts): long, strong and lasting .73–.77 / .73–.76; one of both .52–.64 / .45–.64; small and missing in a neighbouring step .36–.48 / .35–.48. ALL FRONTS is unchanged.

## 3 Feed
New per region: `R_fronts.json` (fronts of all 49 steps, 124–205 KB compressed) and `R_base.json` (map fields only). The older `R_series.json` stays for apps already online. Charts need no step file any more; Front Lab still loads them for its diagnostics.
Phone test (4x slower processor, 9 Mbit/s, W Atlantic): first fronts 5.1 → 2.7 s, 2.54 → 1.33 MB; a step 0.67 → 0.25 s until the fronts stand; 24 steps 5.1 → 0 MB more.
FUSION missing or not loadable: a notice on the map, no fronts, SYN-0.1 only on request.

## 4 Publication record (30 Dec to 1 Jan)
| run | online | how |
|---|---|---|
| 30 Dec 12Z | 30 Dec 20:03 UTC | unattended (GitHub schedule) |
| 31 Dec 00Z | 31 Dec 11:16 | late, only with a push; GitHub schedule had not started. Led to ifs-clock |
| 31 Dec 12Z | 31 Dec 19:50 | unattended (clock) |
| 1 Jan 00Z | 1 Jan 10:19 | clock started in time 07:48, refused 7 times by the check (typing of closed fronts), fixed |
Clock since 31 Dec 12:38: every 30 min, no gap after the first hour.

## 5 Benchmark 30 Dec 00Z, CSI 50/100/150/250 km against NOAA
| | N America FUSION | best older product | W Atlantic FUSION | best older product |
|---|---|---|---|---|
| +33 h | .06 .29 .42 .55 | .04 .08 .10 .13 | .13 .43 .73 1.00 | .11 .19 .54 .70 |
| +45 h | .08 .15 .34 .54 | .06 .11 .27 .45 | .20 .63 .71 .97 | .08 .35 .93 1.00 (CONTINUOUS) |
| +48 h | .21 .37 .44 .55 | .04 .17 .27 .43 | .44 .55 .59 .66 | .12 .33 .85 .89 (RAW) |
Single charts of a forecast, so forecast error is included. FUSION is ahead in N America at every step; in the W Atlantic it is closer where it hits (50–100 km) but misses more at 150–250 km at +45 and +48 h. +66 h follows when NOAA's analysis of 1 Jan 18Z is there.

### +66 h (1 Jan 18Z, NOAA, scored 2 January 2027)
CSI within 50/100/150/250 km, forecast error included. N America: FUSION .14/.24/.40/.57, RAW .05/.10/.16/.30, SYN-0.1 .03/.06/.10/.21, CONTINUOUS .04/.09/.16/.28. W Atlantic west of 38W: FUSION .32/.57/.64/.79, RAW 0/0/.10/.46, SYN-0.1 0/0/.09/.46, CONTINUOUS 0/0/.08/.46. All four benchmark steps are now scored: FUSION is best in N America at every step and distance; in the W Atlantic at +33 and +66 h, mixed at +45 and +48 h. One weather situation, one model run.

### Against DWD charts (Atlantic and W Europe, added 1 January 2027, `benchmark-dwd-fusion.json`)
Four charts: 31 Dec 06, 12, 18Z and 1 Jan 00Z = +30, +36, +42, +48 h. Pooled CSI within 50/100/150/250 km, forecast error included:

| | 50 | 100 | 150 | 250 |
|---|---|---|---|---|
| RAW | .18 | .36 | .44 | .48 |
| SYN-0.1 | .20 | .39 | .49 | .51 |
| ZONE-AWARE | .21 | .42 | .53 | .56 |
| CONTINUOUS | .20 | .41 | .52 | .57 |
| FUSION | .19 | .37 | .49 | .57 |

FUSION at 250 km is ahead at +30, +36 and +42 h (.35, .62, .64) and behind at +48 h (.65 against .79 for CONTINUOUS). Together no clear winner; four charts of one situation decide nothing. With the newest run instead of the benchmark run FUSION is the most exact within 50 km (.26 against .16 for the next).

## 6 Winter validation, fixed on 1 January 2027 before DWD published the quarter
45 dates, every second day from 1 October to 29 December 2026, 00 and 12 UTC in turn: winterA (23) for one test of FUSION-0.1 and FTYPE-0.1 as they are, winterB (22) sealed for the next revision. The European models were made from March to September only. 9 dates are also clear of all NOAA cases (`atl_clean`), for statements about the Atlantic.

## 7 Hosting recommendation
**Postponed by Jens on 1 January 2027: GitHub and Netlify stay. See `storage.md` for what was done instead and when to look at this again.**

Now: GitHub Actions builds, branch `gh-pages` read through raw.githubusercontent.com. Good for development, not for the public: GitHub limits unauthenticated raw downloads; repository storage is 2.75 GB (corrected: nearly all of it validation archives, not publications; moved out since, see `storage.md`); the raw address caches for some minutes, so a rebuilt run can mix old manifest and new files.
Proposed:
1. Build stays on GitHub Actions.
2. Files go to object storage without traffic fees (Cloudflare R2: 10 GB storage, 1 million writes and 10 million reads a month free, no egress fees) under an own address such as feed.sierrahotel.app. The domain has to be managed as a zone in the same Cloudflare account; the r2.dev address is rate limited and for development only.
3. File names with their checksum, cached for ever; only `latest.json` is short-lived (1–2 minutes) and written last. No mixing, and repeat visits load nothing twice.
4. Files stored compressed (the storage does not do it by itself).
5. Keep four runs; the app falls back to the last complete one. A second copy of `latest.json` with the run before, for a one-step way back.
6. An alarm when the newest run is older than 15 hours, and one message per failed run instead of one per attempt.
7. The Netlify site stays as it is, deployed by hand. Only the feed address changes.
Traffic: about 1.3 MB per visitor and region. 1,000 visitors a day with 1.5 regions: about 60 GB a month. R2: no traffic cost, within the free amounts. The same through Netlify: 20 credits per GB, about 1,200 credits, roughly 8 dollars a month at the price of extra credits.
