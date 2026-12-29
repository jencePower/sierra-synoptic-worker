# sierra-synoptic-worker

ECMWF front data for Sierra Hotel. The website itself is not deployed from here.

| Part | Files | Status |
|---|---|---|
| Live worker: one complete ECMWF run to checked front bundles on GitHub Pages | `run_pipeline.py`, `ifs_prepare.py`, `ifs_build.js`, `publish.js` | Schedule off until stage 1 |
| Front engine, identical to the website's | `ofd_v31.js` | Do not edit |
| Experimental display filter SYN-0.1 | `synfilter.js` | Thresholds not validated |
| Fixed case library, saved on the branch `case-library` | `cases.json`, `build_library.py`, `mirror.py` | Stage 0 |
| Scoring against forecasters' fronts | `wpc.js`, `score.js` | Stage 0 |
| Checks | `selftest.js` (known answers), `regress.js` + `baseline.json` (exact reproduction) | Stage 0 |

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

More detail: `docs/synoptic-engine-3.1.md`. Data © ECMWF, CC BY 4.0.
