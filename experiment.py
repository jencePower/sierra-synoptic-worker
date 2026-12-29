#!/usr/bin/env python3
"""Sierra Hotel - Front Engine 3.0, controlled resolution experiment.

One model, one initialisation, one valid time. Runs the UNCHANGED production front engine (ofd_v31.js) on the
same underlying 0.25 deg data at 0.25, 0.5, 0.75, 1, 2 and 4 deg, with
  AA  = anti-aliased coarsening (block mean of k x k native cells), and
  PS  = sparse point sampling (every k-th native point, no pre-filter, like a point API),
plus APP = the current app pipeline (4 deg points, Catmull-Rom upsampling, v31 production parameters).

Scale rule (documented, identical for every configuration, nothing tuned per configuration):
  total Gaussian smoothing scale  sigma_phys = 1.55 deg  (= Sansom & Catto's ERA5 0.25 deg setting, n = 96 five-point passes)
  detector smoothing  sigma_det^2 = sigma_phys^2 - (pre-filter variance: AA box Delta^2/12, PS 0)
  n = round(sigma_det^2 / (0.4 Delta^2)) five-point passes;  thresholds fixed at the reference values
  K1 = -1.5e-11 K/m^2, K2 = 7.3e-6 K/m, K3 = 1.5 m/s, 250 km minimum length, 170 km join (front_id defaults).
  No upsampling (f = 1) except in APP. Below-ground 850 hPa: masked where surface pressure < 865 hPa.
  Humidity: real model specific humidity -> RH with front_id's formula (no fallback; the run refuses a missing field).
  Computed on a padded domain (80W-26E, 16-76N), statistics and maps cropped to 62W-8E, 28-64N.

usage:  python3 experiment.py ifs_pl850.grib2 ifs_sfc.grib2 [ifs_const.grib2]   (or a single GFS file)
        env FRONT_ID=/path/to/front_id (patched) runs the original R reference on the native grid as well.
needs:  python3 (numpy, matplotlib, cfgrib, eccodes, xarray, netCDF4), node >= 18;  optional: R + ncdf4, fields, optparse
"""
import sys, os, json, math, subprocess, datetime, numpy as np
import cfgrib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ref_port import compute_rh, compute_thetaw

PAD = (-80.0, 26.0, 16.0, 76.0)     # lon0, lon1, lat0, lat1 (compute domain)
BOX = (-62.0, 8.0, 28.0, 64.0)      # validation domain
SIG_PHYS, K1, K2, K3 = 1.55, -1.5e-11, 7.3e-6, 1.5
OUT = os.environ.get("OUT", os.path.join(os.getcwd(), "out")); os.makedirs(OUT, exist_ok=True)
G0, OMEGA, RE = 9.80665, 7.292115e-5, 6378.137

# ---------------------------------------------------------------- decoding
def load(paths):
    F, meta = {}, {}
    for p in paths:
        for ds in cfgrib.open_datasets(p, backend_kwargs={"indexpath": ""}):
            lvl = ds.coords.get("isobaricInhPa")
            for name, da in ds.data_vars.items():
                if lvl is not None and lvl.size > 1:
                    if 850 not in lvl.values: continue
                    da = da.sel(isobaricInhPa=850)
                elif lvl is not None and float(lvl.values) != 850:
                    continue
                key = {"t": "t", "q": "q", "r": "r", "u": "u", "v": "v", "gh": "gh"}.get(name) if lvl is not None else \
                      {"msl": "msl", "prmsl": "msl", "sp": "sp", "z": "zs", "orog": "orog", "lsm": "lsm"}.get(name)
                if key is None or key in F: continue
                F[key] = da; meta.setdefault("model", "%s (centre %s)" % (da.attrs.get("GRIB_centreDescription", "?"), da.attrs.get("GRIB_centre", "?")))
                if "time" in da.coords and key in ("t", "msl"):
                    meta["init"] = str(np.datetime_as_string(da.coords["time"].values, unit="m"))
                    meta["valid"] = str(np.datetime_as_string(da.coords["valid_time"].values, unit="m")) if "valid_time" in da.coords else None
                    meta["step_h"] = float(da.coords["step"].values / np.timedelta64(1, "h")) if "step" in da.coords else None
    need = ["t", "u", "v", "gh", "msl", "sp"]
    miss = [k for k in need if k not in F] + ([] if ("q" in F or "r" in F) else ["q|r"])
    if miss: raise SystemExit("missing fields: %s (found %s)" % (miss, sorted(F)))
    lat = F["t"].latitude.values.astype(float); lon = F["t"].longitude.values.astype(float)
    meta["native_dlat"] = float(abs(lat[1] - lat[0])); meta["native_dlon"] = float(abs(lon[1] - lon[0]))
    lon2 = np.where(lon > 180, lon - 360, lon); order = np.argsort(lon2); lon2 = lon2[order]
    li = np.where((lat >= PAD[2] - 1e-6) & (lat <= PAD[3] + 1e-6))[0]; li = li[np.argsort(-lat[li])]
    ci = np.where((lon2 >= PAD[0] - 1e-6) & (lon2 <= PAD[1] + 1e-6))[0]
    A = {}
    for k, da in F.items():
        a = np.asarray(da.values, dtype=float)[:, order]
        A[k] = a[np.ix_(li, ci)]
    A["lat"] = lat[li]; A["lon"] = lon2[ci]
    if "zs" in A: A["orog"] = A.pop("zs") / G0
    if A["msl"].max() > 2000: A["msl"] = A["msl"] / 100
    if A["sp"].max() > 2000: A["sp"] = A["sp"] / 100
    if "q" in A: A["RH"] = np.clip(compute_rh(A["t"], A["q"], 85000.0), 0, 100); meta["humidity"] = "specific humidity q -> RH (front_id formula)"
    else: A["RH"] = np.clip(A["r"], 0, 100); meta["humidity"] = "model relative humidity r"
    if "q" in A and "r" in A: meta["rh_check_median_abs_diff_pct"] = float(np.nanmedian(np.abs(A["RH"] - A["r"])))
    A["below"] = A["sp"] < 865.0
    return A, meta

# ---------------------------------------------------------------- grids
def block(a, k, mask=None):
    nR, nC = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    x = a[:nR, :nC].reshape(nR // k, k, nC // k, k)
    if mask is None: return x.mean(axis=(1, 3))
    m = mask[:nR, :nC].reshape(nR // k, k, nC // k, k)
    xv = np.where(m, np.nan, x); frac = m.mean(axis=(1, 3))
    with np.errstate(all="ignore"): out = np.nanmean(xv, axis=(1, 3))
    out[frac > 0.5] = np.nan; return out
def make_grid(A, mode, k):
    """returns lat, lon, T(degC, NaN=masked), RH, U, V, MSL on the configuration grid"""
    T = np.where(A["below"], np.nan, A["t"] - 273.15)
    if mode == "AA":
        lat = block(A["lat"][:, None] * np.ones_like(T), k)[:, 0]; lon = block(np.ones_like(T) * A["lon"][None, :], k)[0]
        g = lambda a: block(a, k, A["below"])
        return lat, lon, g(A["t"] - 273.15), g(A["RH"]), g(A["u"]), g(A["v"]), block(A["msl"], k)
    if mode == "PS":
        s = lambda a: a[::k, ::k]
        return A["lat"][::k], A["lon"][::k], s(T), s(A["RH"]), s(A["u"]), s(A["v"]), s(A["msl"])
    if mode == "APP":   # the app's North Atlantic request: 4 deg points from 64N / 62W, no padding
        la = np.arange(64, 28 - 1e-6, -4.0); lo = np.arange(-62, 8 + 1e-6, 4.0)
        ri = [int(np.argmin(abs(A["lat"] - x))) for x in la]; ci = [int(np.argmin(abs(A["lon"] - x))) for x in lo]
        s = lambda a: a[np.ix_(ri, ci)]
        return A["lat"][ri], A["lon"][ci], s(T), s(A["RH"]), s(A["u"]), s(A["v"]), s(A["msl"])
    raise ValueError(mode)
def geostrophic(A):
    lat = A["lat"]; lon = A["lon"]; Z = A["gh"]; f = 2 * OMEGA * np.sin(np.radians(lat))[:, None]
    dy = np.gradient(Z, np.radians(lat), axis=0) / (RE * 1000); dx = np.gradient(Z, np.radians(lon), axis=1) / (RE * 1000 * np.cos(np.radians(lat))[:, None])
    return -G0 / f * dy, G0 / f * dx

def J(a): return [[None if (v != v) else round(float(v), 3) for v in row] for row in a]

# ---------------------------------------------------------------- metrics (as in the v31 audit)
def gcd(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[0], b[1], b[0]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * RE * math.asin(min(1, math.sqrt(h)))
def inbox(p): return BOX[0] <= p[0] <= BOX[1] and BOX[2] <= p[1] <= BOX[3]
def clip(fr):
    out = []
    for L in fr:
        cur = []
        for p in L:
            if inbox(p): cur.append(p)
            elif cur: out.append(cur); cur = []
        if cur: out.append(cur)
    return [c for c in out if len(c) > 1]
def length(L): return sum(gcd(L[i], L[i + 1]) for i in range(len(L) - 1))
def resample(L, ds=25):
    o = [L[0]]
    for i in range(len(L) - 1):
        d = gcd(L[i], L[i + 1]); n = max(1, int(d // ds))
        for k in range(1, n + 1): o.append([L[i][0] + (L[i + 1][0] - L[i][0]) * k / n, L[i][1] + (L[i + 1][1] - L[i][1]) * k / n])
    return o
def bearing(a, b): return math.atan2(b[1] - a[1], (b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2)))
def turning(P):
    t = 0
    for i in range(1, len(P) - 1):
        d = bearing(P[i], P[i + 1]) - bearing(P[i - 1], P[i]); t += (d + math.pi) % (2 * math.pi) - math.pi
    return math.degrees(t)
def geometry(fr):
    fr = clip(fr); L = [length(x) for x in fr]
    res = dict(fronts=len(fr), total_km=round(sum(L)), median_km=round(float(np.median(L))) if L else 0, under_500km=sum(1 for x in L if x < 500))
    loops = hooks = 0
    for x, l in zip(fr, L):
        P = resample(x)
        if len(P) > 3 and gcd(P[0], P[-1]) < 100 and l < 2500: loops += 1; continue
        cl = any(gcd(P[i], P[j]) < 60 for i in range(0, len(P), 2) for j in range(i + 16, len(P), 2))
        if cl and l < 3000: loops += 1; continue
        for end in (P[:13], P[::-1][:13]):
            if len(end) > 4 and abs(turning(end)) > 120: hooks += 1
    S = [resample(x, 50) for x in fr]; dup = 0
    for a in range(len(S)):
        for b in range(a + 1, len(S)):
            run = best = 0
            for i in range(1, len(S[a])):
                p = S[a][i]; dm = min((gcd(p, q), j) for j, q in enumerate(S[b]))
                if 40 < dm[0] < 250 and 0 < dm[1] < len(S[b]) - 1:
                    d = abs((bearing(S[a][i - 1], p) - bearing(S[b][dm[1] - 1], S[b][dm[1] + 1]) + math.pi / 2) % math.pi - math.pi / 2)
                    run = run + 50 if d < math.radians(30) else 0
                else: run = 0
                best = max(best, run)
            if best >= 300: dup += 1
    res.update(small_loops=loops, end_hooks=hooks, parallel_pairs=dup,
               km_south_of_35N=round(sum(length(x) for x in clip([[p for p in L if p[1] < 35] for L in fr]))))
    return res
def pts(fr): return [p for L in clip(fr) for p in resample(L)]
def nearest(P, Q):
    if not Q: return np.full(len(P), np.inf)
    q = np.radians(np.array(Q)[:, :2]); out = []
    for p in P:
        la, lo = math.radians(p[1]), math.radians(p[0])
        h = np.sin((q[:, 1] - la) / 2) ** 2 + math.cos(la) * np.cos(q[:, 1]) * np.sin((q[:, 0] - lo) / 2) ** 2
        out.append(2 * RE * np.arcsin(np.sqrt(np.minimum(1, h))).min())
    return np.array(out)
def versus(base, fr):
    B, E = pts(base), pts(fr); dB, dE = nearest(B, E), nearest(E, B)
    r = {}
    for tol in (100, 200):
        pod = float((dB < tol).mean()) if len(B) else 0; sr = float((dE < tol).mean()) if len(E) else 0
        r["POD_%d" % tol] = round(pod, 3); r["SR_%d" % tol] = round(sr, 3); r["F1_%d" % tol] = round(2 * pod * sr / (pod + sr), 3) if pod + sr else 0
    m = dB[dB < 300]; r["median_offset_km"] = round(float(np.median(m)), 0) if len(m) else None
    pieces = []
    for L in clip(base):
        if length(L) < 500: continue
        P = resample(L); hit = set()
        for i, F in enumerate(clip(fr)):
            if (nearest(P, resample(F)) < 150).mean() > 0.1: hit.add(i)
        pieces.append(len(hit))
    r["pieces_per_baseline_front"] = round(float(np.mean(pieces)), 2) if pieces else None
    return r
def classes(F):  # per-vertex reference classification from the front speed
    return [("warm" if s > K3 else "cold" if s < -K3 else "stat") if s is not None else "uncl" for (_, _, s) in F]

# ---------------------------------------------------------------- main
def main():
    files = [f for f in sys.argv[1:] if os.path.exists(f)]
    if not files: raise SystemExit(__doc__)
    A, meta = load(files)
    meta.update(files=[os.path.basename(f) for f in files], pad_domain=PAD, box=BOX, sigma_phys_deg=SIG_PHYS, K1=K1, K2=K2, K3=K3,
                native_grid=list(A["t"].shape), below_ground_native_points=int(A["below"].sum()), engine="ofd_v31.js (Sierra Hotel v31.1, unchanged)")
    nat = meta["native_dlat"]
    print("decoded", meta)
    runs, cfg = [], []
    def add(name, mode, k, prm, U=None, V=None):
        lat, lon, T, RH, u, v, msl = make_grid(A, mode, k)
        if U is not None: u, v = U, V
        runs.append(dict(name=name, lat=[float(x) for x in lat], lon=[float(x) for x in lon], T=J(T), RH=J(RH), U=J(u), V=J(v), prm=prm, st=4))
        cfg.append(dict(name=name, mode=mode, k=k, dx=4.0 if mode == "APP" else round(nat * k, 3), lat=lat, lon=lon, T=T, RH=RH, msl=msl))
    for mode in ("AA", "PS"):
        for k in (1, 2, 3, 4, 8, 16):
            if mode == "PS" and k == 1: continue
            dx = nat * k; var0 = dx * dx / 12 if (mode == "AA" and k > 1) else 0
            sdet = math.sqrt(max(0.0, SIG_PHYS ** 2 - var0))
            add(("NATIVE %.2f" % dx) if k == 1 else "%s %.2f" % (mode, dx), mode, k,
                dict(st=dx, f=1, dA=dx, sigma=sdet, K1=K1, K2=K2, minLen=250, joinKm=170, clsThr=K3))
    add("APP 4.00 (v31 pipeline)", "APP", 0, "app")
    ug, vg = geostrophic(A)
    add("NATIVE 0.25 geostrophic", "AA", 1, dict(runs[0]["prm"]), ug, vg)
    # noise replicas (T 0.3 K, RH 3 %, wind 0.5 m/s) for every configuration
    rng = np.random.default_rng(42); base_runs = list(runs)
    for R in base_runs[:-1]:
        for rep in range(3):
            n = dict(R); n["name"] = R["name"] + " noise%d" % rep
            def pert(a, s): return [[None if x is None else x + s * rng.standard_normal() for x in row] for row in a]
            n["T"], n["RH"], n["U"], n["V"] = pert(R["T"], 0.3), pert(R["RH"], 3), pert(R["U"], 0.5), pert(R["V"], 0.5); runs.append(n)
    json.dump(dict(runs=runs), open(os.path.join(OUT, "engine_in.json"), "w"))
    subprocess.run(["node", os.path.join(HERE, "engine_run.js"), os.path.join(OUT, "engine_in.json"), os.path.join(OUT, "engine_out.json")], check=True)
    res = {r["name"]: r for r in json.load(open(os.path.join(OUT, "engine_out.json")))}
    base = [[p[:2] for p in F] for F in res[cfg[0]["name"]]["raw"]]
    table = []
    for c in cfg[:-1]:
        r = res[c["name"]]; fr = [[p[:2] for p in F] for F in r["raw"]]
        row = dict(config=c["name"], grid_deg=c["dx"], smoothing_passes=r["prm"]["nsm"], sigma_det=round(r["prm"]["sigma"], 2), **geometry(fr))
        if c is not cfg[0]: row.update(versus(base, fr))
        noisy = [[[p[:2] for p in F] for F in res[c["name"] + " noise%d" % i]["raw"]] for i in range(3)]
        row["noise_reproduced_within_50km"] = round(float(np.mean([(nearest(pts(fr), pts(nf)) < 50).mean() if pts(fr) else 0 for nf in noisy])), 3)
        row["noise_extra_fronts"] = round(float(np.mean([geometry(nf)["fronts"] for nf in noisy])) - row["fronts"], 1)
        row["noise_loops_hooks"] = round(float(np.mean([geometry(nf)["small_loops"] + geometry(nf)["end_hooks"] for nf in noisy])), 1)
        row["ms"] = r["ms"]; table.append(row)
    # actual vs geostrophic classification on the identical native geometry
    ra, rg = res[cfg[0]["name"]]["raw"], res["NATIVE 0.25 geostrophic"]["raw"]
    same_geom = len(ra) == len(rg) and all(len(a) == len(b) for a, b in zip(ra, rg))
    ca = [c for F in ra for c, p in zip(classes(F), F) if inbox(p)]; cg = [c for F in rg for c, p in zip(classes(F), F) if inbox(p)]
    cls = dict(identical_geometry=same_geom, vertices=len(ca), agreement=round(float(np.mean([a == b for a, b in zip(ca, cg)])), 3),
               warm_cold_swapped=round(float(np.mean([{a, b} == {"warm", "cold"} for a, b in zip(ca, cg)])), 3),
               actual=dict(zip(*np.unique(ca, return_counts=True))), geostrophic=dict(zip(*np.unique(cg, return_counts=True))))
    cls = json.loads(json.dumps(cls, default=int))
    # original R reference on the native grid (optional)
    rref = None
    if os.environ.get("FRONT_ID"):
        rref = run_R(A, base, nat)
    report(meta, table, cls, rref, cfg, res)
    maps(A, cfg, res, meta)

def run_R(A, base, nat):
    nsm = int(round(SIG_PHYS ** 2 / (0.4 * nat * nat)))  # same rule as the JS native run (96 at 0.25 deg)
    import netCDF4 as nc
    d = os.path.join(OUT, "R"); os.makedirs(d, exist_ok=True)
    def w(name, arr, units):
        o = nc.Dataset(os.path.join(d, name + ".nc"), "w"); o.createDimension("longitude", len(A["lon"])); o.createDimension("latitude", len(A["lat"])); o.createDimension("time", None)
        o.createVariable("longitude", "f8", ("longitude",))[:] = A["lon"]; o.createVariable("latitude", "f8", ("latitude",))[:] = A["lat"]
        t = o.createVariable("time", "f8", ("time",)); t[:] = [0]; t.units = "hours since 2000-01-01 00:00:00.0"; t.calendar = "gregorian"
        v = o.createVariable(name, "f8", ("time", "latitude", "longitude")); v[0] = arr; v.units = units; o.close()
    # identical masking to the JS runs: below-ground points removed
    w("t", np.where(A["below"], np.nan, A["t"]), "K"); w("q", np.where(A["below"], np.nan, A["q"]), "kg kg**-1"); w("u", A["u"], "m s**-1"); w("v", A["v"], "m s**-1")
    cmd = ["Rscript", "--vanilla", "identify_fronts.R", "-q", d + "/q.nc", "--qname", "q", "-t", d + "/t.nc", "--tname", "t", "-u", d + "/u.nc", "--uname", "u",
           "-v", d + "/v.nc", "--vname", "v", "--nsmooth", str(nsm), d + "/R_fronts.nc"]
    subprocess.run(cmd, cwd=os.environ["FRONT_ID"], check=True)
    D = nc.Dataset(d + "/R_fronts.nc"); npn = D["npoints"][:]; lo = D["longitude"][:]; la = D["latitude"][:]; fr = []; p = 0
    for m in npn: fr.append([[float(lo[p + i]), float(la[p + i])] for i in range(m)]); p += m
    return dict(nsmooth=nsm, R_fronts=len(clip(fr)), JS_fronts=len(clip(base)), **{("JS_vs_R_" + k): v for k, v in versus(fr, base).items()}, R_geometry=geometry(fr))

def report(meta, table, cls, rref, cfg, res):
    json.dump(dict(meta=meta, table=table, classification=cls, R=rref), open(os.path.join(OUT, "metrics.json"), "w"), indent=1, default=str)
    cols = ["config", "grid_deg", "smoothing_passes", "fronts", "total_km", "under_500km", "small_loops", "end_hooks", "parallel_pairs",
            "km_south_of_35N", "F1_100", "F1_200", "median_offset_km", "pieces_per_baseline_front", "noise_reproduced_within_50km", "noise_extra_fronts", "noise_loops_hooks"]
    L = ["# Front Engine 3.0 - resolution experiment", "", "Model: %s | init %s | valid %s | step %s h" % (meta.get("model"), meta.get("init"), meta.get("valid"), meta.get("step_h")),
         "Native grid %.3f deg; humidity: %s; below-ground native points masked: %d" % (meta["native_dlat"], meta["humidity"], meta["below_ground_native_points"]), "",
         "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in table: L.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    L += ["", "Actual vs geostrophic 850 hPa wind, identical native geometry: " + json.dumps(cls), "", "Original R reference on the native grid: " + json.dumps(rref)]
    open(os.path.join(OUT, "report.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))

def maps(A, cfg, res, meta):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    want = [("AA", 1), ("AA", 2), ("AA", 3), ("AA", 4), ("AA", 8), ("AA", 16), ("PS", 4), ("PS", 8), ("PS", 16), ("APP", 0)]
    show = [c for w in want for c in cfg[:-1] if (c["mode"], c["k"]) == w]
    fig, axs = plt.subplots(3, 4, figsize=(22, 13)); C = {"warm": "#e0392f", "cold": "#2b6fe0", "stat": "#a24de0", "uncl": "#888"}
    for ax in axs.flat: ax.set_axis_off()
    for ax, c in zip(axs.flat, show):
        ax.set_axis_on()
        with np.errstate(all="ignore"): tw = compute_thetaw(c["T"] + 273.15, c["RH"], 850.0) - 273.15
        ax.pcolormesh(c["lon"], c["lat"], tw, cmap="RdYlBu_r", vmin=-12, vmax=20, shading="nearest")
        ax.contour(A["lon"], A["lat"], A["msl"], levels=np.arange(940, 1060, 4), colors="k", linewidths=0.4)
        for F in res[c["name"]]["raw"]:
            cl = classes(F)
            for i in range(len(F) - 1): ax.plot([F[i][0], F[i + 1][0]], [F[i][1], F[i + 1][1]], color=C[cl[i]], lw=2.2)
        ax.set_xlim(BOX[0], BOX[1]); ax.set_ylim(BOX[2], BOX[3]); ax.set_aspect(1 / math.cos(math.radians(46)))
        ax.set_title("%s  (%d fronts)" % (c["name"], len(clip([[p[:2] for p in F] for F in res[c["name"]]["raw"]]))), fontsize=11)
    fig.suptitle("850 hPa theta-w (shaded), MSLP (black), raw objective fronts (warm red / cold blue / quasi-stationary purple)  |  %s  init %s  valid %s"
                 % (meta.get("model"), meta.get("init"), meta.get("valid")), fontsize=13)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "resolution_maps.png"), dpi=70)

if __name__ == "__main__": main()
