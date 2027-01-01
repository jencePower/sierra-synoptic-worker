# sierra-synoptic-worker

ECMWF front data for Sierra Hotel. The website itself is not deployed from here.

| Part | Files | Status |
|---|---|---|
| Live worker: every complete 00 and 12 UTC ECMWF run to checked front bundles (branch `gh-pages`) | `run_pipeline.py`, `mirror.py`, `ifs_prepare.py`, `ifs_build.js`, `ifs_levels.py`, `publish.js` | Live (stage 1) |
| Independent check of the feed: one run, one valid time, fronts reproduced | `verify_feed.js` | Runs after every publication |
| Front engine, identical to the website's | `ofd_v31.js` | Do not edit |
| Experimental display filter SYN-0.1 | `synfilter.js` | Thresholds not validated |
| Zones: groups fronts into baroclinic zones, compares neighbours, ZONE-AWARE product (experimental) | `zones.js`, `zonetrack.js` | Stage 2, developer mode |
| Types: movement, tendency and wind diagnostics, combined type, front tracks, significance score (experimental) | `types.js`, `typing.js` | Stage 3, developer mode |
| Continuity along the detector's own line, smoothing for drawing (experimental) | `geometry.js` | Stage 4, developer mode |
| Comparison of every new product with the SYN-0.1 baseline | `compare.js` | Benchmark run 2026-12-30 00Z, branch `benchmark-2026123000` |
| Fixed case library: index on the branch `case-library`, fields in the release `data-case-library` (`docs/storage.md`) | `cases.json`, `build_library.py`, `mirror.py` | Stage 0 |
| Scoring against forecasters' fronts | `wpc.js`, `score.js` | Stage 0 |
| Checks | `selftest.js` (known answers), `regress.js` + `baseline.json` (exact reproduction) | Stage 0 |

## Live feed
`https://raw.githubusercontent.com/jencePower/sierra-synoptic-worker/gh-pages/ifs/latest.json`

- Lists the run, every step file with size and SHA-256, one series file per region (what the website loads first). The 925/700 hPa level files are checked before publication and not published.
- Steps 0-144 h by 3 h, regions NAT, EU and NAM. Exactly the two newest complete runs are kept.
- Native 0.25 deg fields, averaged 2x2 to 0.5 deg for the detector. No other model or resolution is ever used.
- A run is published only when every step is downloaded, checked and verified. Otherwise the last good forecast stays.
- GitHub's raw file host is fine for testing. Size and freshness are checked daily (`repo-health`); when to look at other hosting: `docs/storage.md`.

## Case library
**Actions → case-library → Run workflow** downloads every case in `cases.json` that is still missing, plus the matching NOAA WPC bulletins (US forecasters' fronts), and scores the `tune` cases. A push that changes the case list fetches the ECMWF fields only.

- `named` cases are notable events. `systematic` cases are one date a month, chosen by rule and not by weather.
- Tune thresholds on `tune` only. `test` is for final scores.
- Files in the library are never replaced.

## Scoring
`node score.js LIBDIR --split tune`

- LIVE is the website's method on its 4° points (single times: no tracking, no occlusions). RAW is the same engine on 0.5° IFS. SYN is RAW after the display filter.
- POD, SR and CSI are by front length, within 100 and 250 km.
- The engine finds 850 hPa fronts and forecasters draw surface fronts, so some offset is expected.
- European charts go in `<case>/chart_EU.json` or `chart_NAT.json`; the format is at the top of `score.js`.

More detail: `docs/synoptic-engine-3.1.md`, `docs/zones-stage2.md`, `docs/types-stage3.md`, `docs/types-stage3.1.md`, `docs/geometry-stage4.md`. Data © ECMWF, CC BY 4.0.
