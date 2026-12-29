# Sierra Hotel: Synoptic Engine 3.1 (IFS SYNOPTIC / BETA)

Status: a developer-only beta, frozen data. It is **not publicly active**. The production front engine and every non-dev user are unchanged.

## 1. What runs now (v31.2)

**Switching it on**
1. Open the site once with `?dev`.
2. In the palette, under MODEL, set **SYNOPTIC SOURCE · DEV** to **IFS SYNOPTIC / BETA**.
3. Choose the **N Atlantic** or **Europe** view.

**What you see**
- The map fields come from one ECMWF IFS run: 850 hPa T, RH, wind and Z, plus MSLP. The fronts are the precomputed IFS front objects from that same run.
- The display grid is 1° and the fronts are computed at 0.5°.
- Charts that need fields not in the bundle (2 m temperature, precipitation, clouds, 500 hPa …) show empty. They are never filled from Open-Meteo.
- HERE, the probe and the sounding stay on Open-Meteo. The map badge says so.

**Map badge** (bottom left) shows:
- model, native and analysis resolution
- run time and its age
- valid time and step
- FROZEN, the active product and wind, and the ECMWF CC BY 4.0 attribution

**Front Lab** (open with ◎ Front lab, which appears in dev mode):
- products RAW OFD / SYNOPTIC / LEGACY (v31 on IFS 4° points)
- wind ACTUAL / GEOSTR.
- ✕ rejected (dashed purple line with the rejection reason), plus hook notes
- source resolution, run, valid time, counts, and how often actual and geostrophic wind agree

**When the data is broken**
- These all turn objective fronts OFF and say so on the map: a missing, truncated, checksum-failing, wrong-schema or mixed-run file, or a grid that doesn't match the view.
- There is never a fallback to coarse-grid fronts.
- Tested: truncated file, HTTP 404, manifest from another run.

**Other regions:** they behave exactly as before.

**Frozen demo data:** `synoptic/ifs/latest.json` plus `synoptic/ifs/2026121600/{NAT,EU}_f060.json`. This is run 00 UTC 16 Dec 2026, +60 h, valid 12 UTC 18 Dec. The two bundles are 236 KB and 134 KB.

**Pointing at a hosted feed later:** `localStorage.sh_ifs_base = "https://<user>.github.io/<repo>/ifs/"` (dev only).

## 2. Bundle (one region, one step)

`meta`:
- model, centre, init, valid, step
- native 0.25°, analysis 0.5° (2×2 block mean), display 1°
- level note: these are 850 hPa thermal fronts, not surface fronts
- engine and its parameters, filter and its parameters
- occlusions: not diagnosed (no vertical data)
- humidity source, counts, how often actual and geostrophic wind agree

`grid`: 1° fields in the same variable names as the app's data.

`products`:

| Product | Contents |
|---|---|
| `raw` | Detector output exactly as found |
| `syn` | Synoptic filter, actual wind |
| `synGeo` | Same geometry, geostrophic wind |
| `rej` | Rejected fronts, each with its reasons and measured values |
| `legacy` | v31 pipeline on IFS 4° points |

`latest.json` lists every file with its byte count and sha256, and is written last (temporary file, then rename).

## 3. Front engine and synoptic filter

**Engine:** the validated OFD (Sansom & Catto method) on the 0.5° anti-aliased grid. Settings: σ 1.543° (24 passes), K1 −1.5e-11, K2 7.3e-6, K3 1.5 m/s, 250 km minimum length, 170 km join. It is unchanged, so geometry is identical for both winds; the build refuses to compare them otherwise.

**SYN-0.1 filter** (`synfilter.js`). It only accepts, rejects or trims terminal hooks, and records why. It never joins, extends or creates fronts, and never adds occlusions. Criteria, all configurable and **not yet validated**:

| Criterion | Rule |
|---|---|
| Closed loops | Ends under 150 km apart and shorter than 2500 km, or self-crossing |
| Orography / mask edge | More than 40 % of points over 800 m terrain or within 75 km of below-ground 850 hPa |
| Terminal hooks | More than 120° turn in the last 300 km: trimmed only if the hook's contrast is below the rest of the front or under 2 K; otherwise "kept: supported" |
| Short | Under 400 km after trimming |
| Cross-front θw contrast | Warm side +100 km minus cold side −300 km, median under 2 K |
| Trough / cyclonic-shear support | Under 30 %, and only rejects when contrast is also under 3 K |
| Parallel duplicate | 50 % or more within 250 km and within 30° of a stronger front (higher median ABZ) |

**Result on the frozen case:**

| Region | Raw | Accepted | Rejected | Same type, actual vs geostrophic | Warm↔cold swaps |
|---|---|---|---|---|---|
| North Atlantic | 20 | 13 | 7 | 91 % | 0.5 % |
| Europe | 22 | 11 | 11 | 90 % | 0 % |

## 4. Validation plan

Production stays off until this is done.

- `worker/cases.json` lists 12 dated candidates plus 2 open slots:
  - deep Atlantic depressions (Éowyn, Darragh, Amy)
  - a mature occluded cyclone (Éowyn, later stage)
  - a frontal wave (Bert)
  - Arctic outbreaks (Nov 2024, Jan 2025)
  - a blocking anticyclone (Nov 2024 gloom)
  - Mediterranean lows (Boris, Valencia DANA)
  - summer thermal boundary and heat breakdown (Jul 2025)
  - 2 weak stationary fronts: dates to pick from charts
- The dates are recalled from memory, and each regime must be confirmed on the analysis chart.
- Data: ECMWF open data at analysis step 0 from the AWS mirror (0.25° since Feb 2024). The mirror keeps data longer; whether every date is still there is **not verified**. The script reports missing cases instead of faking them.
- `python3 get_cases.py` builds the same NAT/EU bundles and four-panel plots per case. Score each against the Met Office/DWD surface analysis at the same valid time. Keep 850 hPa and surface positions apart: surface cold fronts usually sit a little toward the cold air.

## 5. Automated ingestion (proposed, built, tested offline)

GitHub Actions plus GitHub Pages: no computer of yours has to stay on.

```
ECMWF open data (0.25°, selected GRIB messages)
  → validate every GRIB (message set, run date/time, step, 1440×721, full decode)
  → per region: pad 12°, 0.5° block mean, θw, below-ground mask, geostrophic wind
  → OFD (unchanged) → SYN filter → bundle JSON
  → stage the complete run → latest.json last (atomic) → keep the newest 2 runs
  → GitHub Pages (force-orphan branch, no history growth)
```

**Files** (`worker/`):
- `run_pipeline.py`
- `ifs_prepare.py`
- `ifs_build.js`
- `synfilter.js`
- `publish.js`
- `ofd_v31.js`
- `.github/workflows/ifs-synoptic.yml`

**Schedule:** hourly in 06–11 and 18–23 UTC. The worker publishes the newest run whose +144 h step exists, using `ecmwf-opendata`'s `latest()`. If that run is already live it is a no-op.

**Reliability:**

| Situation | What happens |
|---|---|
| Delayed run | Not complete yet, so the next hourly try picks it up |
| Interrupted download | Written to `.part`, retried 4× with back-off, renamed only after a full decode |
| Missing or corrupt step | Exit ≠ 0, nothing published, the previous complete run stays live, CI shows red |
| Mixed runs | `publish.js` and the client both refuse them |
| Stale data | The badge shows the run's age |

**Tested here, offline:**
- With real GRIB: one step, both regions, 5 s.
- With a truncated GRIB: the manifest stayed unchanged.

The live download path and the workflow still need their first real run.

## 6. Resources and monthly cost

**Data and storage**

| Item | Estimate |
|---|---|
| Download | About 3.4 MB per step (measured: 0.26–0.61 MB per field). 49 steps ≈ 170 MB per run, 2 runs/day ≈ 10 GB/month |
| Compute | About 2.5 s per step for both regions (measured), about 2 min per run, plus download and setup ≈ 6 min |
| Published size | About 370 KB per step for NAT + EU (all products) × 49 ≈ 18 MB per run; 2 runs kept ≈ 36 MB |

**CI minutes**

| Runs | Minutes |
|---|---|
| Full builds | 2 × ~6 min per day |
| No-op tries | ~10 × ~1 min per day |
| Total | ≈ 650–700 min/month |

**Cost**

| Setup | Cost |
|---|---|
| Public repo (recommended; ECMWF data is CC BY 4.0) | **€0**. Actions minutes are free for public repos and Pages is included. |
| Private repo | Free plan includes 2,000 Actions min/month, but Pages from a private repo needs a paid plan (GitHub Pro, about $4/month), or publish to Cloudflare R2 instead (free tier) |
| Alternative | A small VPS (about €4–6/month) with cron and the same scripts |

**Not suitable:** Netlify scheduled functions (30 s limit) and request functions. Large GRIB processing doesn't belong there.

**Client traffic:** the beta loads all steps of a region. At 49 steps that is about 11.6 MB raw, roughly 3 MB gzip. Before going live, load lazily per step and drop the `raw`/`legacy`/`rej` products from public bundles (Front Lab only).

## 7. Remaining limitations

- One frozen case; the filter thresholds are not validated.
- 850 hPa thermal fronts, not surface fronts.
- No occlusions: that needs a vertical structure check (700/925 hPa levels, about 2× download).
- Only N Atlantic and Europe; only 850 hPa and MSLP map fields in the bundle.
- The live ingestion still needs its first real run on GitHub.

## Diagnostic inputs (`diag`, added in app v33.0)
Each bundle also carries the detector's exact inputs on the analysis grid (`diag.vars`: T, RH, U, V, UG, VG as int16 little-endian base64; value = int / `diag.scale[var]`; −32768 = missing). The inputs are quantised **before** the analysis, so Front Lab can rebuild the detector's own arrays (θw, |∇θw|, TFP, TFL, ABZ, wind) bit for bit with `meta.engine_params`, and checks the raw and finished counts against `meta.counts`. On the frozen 2026-12-16 00Z case, vertices moved by at most 0.011° and all decisions are unchanged. Bundles grow by about 280–360 KB each.
