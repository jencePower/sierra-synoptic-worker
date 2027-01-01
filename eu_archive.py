#!/usr/bin/env python3
"""European validation archive -> branch eu-archive. Files that exist are never replaced.
  dwd/YYYY-MM.json   fronts and pressure centres read from every DWD surface chart of the month (dwd_fronts.py), 00 and 12 UTC
  <case>/EAT.hN.json.gz, .lev.gz   ECMWF IFS fields of the dates in eu_cases.json, one run per date
Charts: Deutscher Wetterdienst, Europaeischer Wetterbericht, http://download.dwd.de/pub/EMB/ (last two or three quarters, one ZIP a month, each
downloaded once). Only the positions of the lines are kept, not the pictures. Source must be named: Deutscher Wetterdienst (DWD)."""
import sys, os, re, io, json, gzip, time, zipfile, shutil, tempfile, datetime, subprocess, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); UA = {"User-Agent": "sierra-synoptic-worker (research, github.com/jencePower)"}
BASE = "http://download.dwd.de/pub/EMB/"; MON = dict(Januar=1, Februar=2, Maerz=3, April=4, Mai=5, Juni=6, Juli=7, August=8, September=9, Oktober=10, November=11, Dezember=12)
def one(a):
    n, b = a; import dwd_fronts as D
    try: F, m = D.lines(D.load(io.BytesIO(b))); return n, dict(fronts=F, **m)
    except Exception as e: return n, dict(error=repr(e)[:200])
def charts(out, rep):
    html = urllib.request.urlopen(urllib.request.Request(BASE, headers=UA), timeout=60).read().decode("utf8", "replace"); os.makedirs(out + "/dwd", exist_ok=True)
    for f in re.findall(r'href="(EMB_[A-Za-z]+_\d{4}\.zip)"', html):
        _, mo, y = f[:-4].split("_"); k = "%s-%02d" % (y, MON[mo]); t = out + "/dwd/" + k + ".json"
        if os.path.exists(t): rep[k] = "kept"; continue
        with tempfile.TemporaryDirectory() as d:
            z = d + "/m.zip"
            with urllib.request.urlopen(urllib.request.Request(BASE + f, headers=UA), timeout=300) as a, open(z, "wb") as b: shutil.copyfileobj(a, b, 1 << 20)
            Z = zipfile.ZipFile(z); n = [x for x in Z.namelist() if re.search(r"surface_na.*\.zip$", x)]
            if not n: rep[k] = "no surface charts: " + str(Z.namelist())[:300]; continue
            Z.extract(n[0], d); Y = zipfile.ZipFile(d + "/" + n[0]); best = {}
            for x in Y.namelist():                              # latest edition of every valid time
                m = re.search(r"EDZW_(\d{14})_.*ana_bwkman_dwdna_.*_(\d{12})_WV12SW\.png$", x)
                if m and m[1] > best.get(m[2], ("",))[0]: best[m[2]] = (m[1], x)
            with ProcessPoolExecutor(4) as P: R = dict(P.map(one, ((v, Y.read(x)) for v, (_, x) in sorted(best.items()))))
        J = dict(source="Deutscher Wetterdienst (DWD), Europaeischer Wetterbericht, surface analysis North Atlantic/Europe; front lines digitised by dwd_fronts.py", month=k,
                 types="c cold, w warm, o occluded, u drawn without a symbol", charts={"%s-%s-%sT%s:00Z" % (v[:4], v[4:6], v[6:8], v[8:10]): dict(r, issued=best[v][0]) for v, r in R.items()})
        open(t, "w").write(json.dumps(J, separators=(",", ":"))); rep[k] = dict(charts=len(R), failed=[v for v, r in R.items() if "error" in r][:9], first_error=next((r["error"] for r in R.values() if "error" in r), None), members=len(Y.namelist())); print(k, rep[k], flush=True)
def live(out, rep):
    """charts of the last 48 h, every 6 h, from DWD open data (deleted there afterwards) -> dwd/live-YYYY-MM.json"""
    import urllib.parse
    U = "https://opendata.dwd.de/weather/charts/analysis/"; h = urllib.request.urlopen(urllib.request.Request(U, headers=UA), timeout=60).read().decode("utf8", "replace"); best = {}; new = 0
    for l in re.findall(r'href="([^"]+png)"', h):
        m = re.search(r"EDZW_(\d{14})_.*ana_bwkman_dwdna_.*_(\d{12})_WV12SW\.png$", urllib.parse.unquote(l))
        if m and m[1] > best.get(m[2], ("",))[0]: best[m[2]] = (m[1], l)
    os.makedirs(out + "/dwd", exist_ok=True)
    for v, (iss, l) in sorted(best.items()):
        k = "%s-%s" % (v[:4], v[4:6]); p = out + "/dwd/live-" + k + ".json"; J = json.load(open(p)) if os.path.exists(p) else dict(source="Deutscher Wetterdienst (DWD), opendata.dwd.de, surface analysis North Atlantic/Europe; front lines digitised by dwd_fronts.py", month=k, types="c cold, w warm, o occluded, u drawn without a symbol", charts={})
        t = "%s-%s-%sT%s:00Z" % (v[:4], v[4:6], v[6:8], v[8:10])
        if J["charts"].get(t, {}).get("issued", "") >= iss: continue
        _, r = one((v, urllib.request.urlopen(urllib.request.Request(U + l, headers=UA), timeout=120).read())); J["charts"][t] = dict(r, issued=iss); open(p, "w").write(json.dumps(J, separators=(",", ":"))); new += 1; time.sleep(1)
    rep["live"] = dict(listed=len(best), new=new)
def case(c, out, steps, reg):
    import run_pipeline as RP, mirror as MI, build_library as BL, ifs_levels as LV
    v = datetime.datetime.strptime(c["valid"], "%Y-%m-%dT%H:%MZ"); run = v - datetime.timedelta(hours=12); o = os.path.join(out, c["id"]); nm = lambda h, e: "%s/%s.h%d.%s.gz" % (o, reg, h, e)
    # finished files are stored in the release data-eu-archive (archive.py) and listed in index.json
    st = json.load(open(out + "/index.json"))["files"] if os.path.exists(out + "/index.json") else {}; has = lambda p: os.path.exists(p) or os.path.relpath(p, out) in st
    todo = [h for h in steps if not (has(nm(h, "json")) and has(nm(h, "lev")))]
    if not todo: return "kept"
    try:
        os.makedirs(o, exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
            f = lambda n: os.path.join(d, n); BL.const(run, f("const"))
            for h in todo:
                MI.fields(run, h, "sfc", RP.SFC, f("sfc")); RP.grib_check(f("sfc"), RP.SFC, run, h); MI.fields(run, h, "pl", RP.PL, f("pl"), 850); RP.grib_check(f("pl"), RP.PL, run, h); RP.get(run, h, RP.WLEV, f("lev"))
                p = subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), f("pl"), f("sfc"), f("const"), reg, f("prep")], capture_output=True, text=True)
                if p.returncode: raise RuntimeError(p.stderr[-300:])
                J = json.load(open(f("prep"))); J.pop("leg", None); J.pop("disp", None); LV.write(LV.read([f("sfc"), f("lev")]), reg, dict(kind="sierra-ifs-levels", run=run.strftime("%Y-%m-%dT%H:%MZ"), step_h=h), f("lv"))
                open(nm(h, "json"), "wb").write(gzip.compress(json.dumps(J, separators=(",", ":")).encode(), 9, mtime=0)); shutil.copy(f("lv"), nm(h, "lev"))
        return "ok"
    except Exception as e: return "FAILED " + repr(e)[:300]
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); rep = {}; t0 = time.time()
    try:
        if "--live-only" not in sys.argv: charts(out, rep)
    except Exception as e: rep["charts"] = "FAILED " + repr(e)[:300]
    try: live(out, rep)
    except Exception as e: rep["live"] = "FAILED " + repr(e)[:300]
    if "--live-only" in sys.argv: json.dump(rep, open(out + "/report-live.json", "w"), indent=1); print(rep["live"]); sys.exit()
    J = json.load(open(HERE + "/eu_cases.json"))
    with ThreadPoolExecutor(4) as X:
        for c, r in zip(J["cases"], X.map(lambda c: case(c, out, J["steps"], J["region"]) if time.time() - t0 < 4200 else "not started", J["cases"])): rep[c["id"]] = r; print(c["id"], r, flush=True)
    json.dump(rep, open(out + "/report.json", "w"), indent=1)
