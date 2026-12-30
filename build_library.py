#!/usr/bin/env python3
"""Fixed case library: ECMWF IFS inputs for every case in cases.json, prepared once per region and never rebuilt.

  python3 build_library.py LIBDIR [--bulletins] [case ...]

LIBDIR/<case>/<region>.prep.json.gz   detector inputs (0.5 deg analysis grid, the app's 4 deg grid, 1 deg display grid)
LIBDIR/<case>/wpc.txt                 NOAA WPC high-resolution coded surface bulletin of the same time (--bulletins only)
LIBDIR/library.json                   sha256 of every file. A file that is already listed is never replaced.
A case that cannot be fetched is reported in report.json and left out: nothing is substituted."""
import sys, os, json, gzip, hashlib, subprocess, datetime, urllib.request, urllib.parse, time, tempfile, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
HERE = os.path.dirname(os.path.abspath(__file__)); REG = ["NAT", "EU", "NAM"]
sys.path.insert(0, HERE); import run_pipeline as RP, mirror as MI
BLOCK = threading.Lock()
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py"

def sha(b): return hashlib.sha256(b).hexdigest()
def bulletin(valid):
    """every CODSUS product issued in the 6 h after the analysis time; score.js picks the matching VALID line"""
    q = dict(pil="CODSUS", fmt="text", limit=99, sdate=valid.strftime("%Y-%m-%dT%H:%MZ"), edate=(valid + datetime.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%MZ"))
    for a in range(5):
        try:
            with urllib.request.urlopen(IEM + "?" + urllib.parse.urlencode(q), timeout=60) as r: return r.read()
        except Exception:
            if a == 4: raise
            time.sleep(5 * (a + 1))

TERRAIN = datetime.datetime(2025, 1, 24, 0)
def const(run, target):
    """terrain height and land mask of the run. ECMWF's archive has no surface geopotential before late 2024: then the height
    comes from the run of 24 Jan 2025 (same 0.25 deg grid; terrain is a fixed field, small differences between model versions possible)."""
    try: MI.fields(run, 0, "sfc", RP.CONST, target); return "own run"
    except ValueError as e:
        if "['z']" not in str(e): raise
    import eccodes as ec
    MI.fields(TERRAIN, 0, "sfc", ["z"], target + ".z"); MI.fields(run, 0, "sfc", [p for p in RP.CONST if p != "z"], target)
    with open(target + ".z", "rb") as i, open(target, "ab") as o:
        g = ec.codes_grib_new_from_file(i); ec.codes_set(g, "dataDate", int(run.strftime("%Y%m%d"))); ec.codes_set(g, "dataTime", run.hour * 100); ec.codes_write(g, o); ec.codes_release(g)
    return "run of 2025-01-24"

def build(c, L, want_b, lib):
    """one case -> (report line, {relative path: bytes})"""
    run = datetime.datetime.strptime(c["date"], "%Y%m%d").replace(hour=c["time"]); step = c.get("step", 0); valid = run + datetime.timedelta(hours=step); new = {}; t0 = time.time()
    fresh = c["kind"] == "fresh"; todo = [R for R in (REG[::2] if fresh else REG) if "%s/%s.prep.json.gz" % (c["id"], R) not in L["files"]]; r = dict(case=c["id"], fields="ok" if todo else "kept", bulletin="")
    if todo:
        try:
            with tempfile.TemporaryDirectory() as d:
                f = lambda n: os.path.join(d, n)
                MI.fields(run, step, "pl", RP.PL, f("pl"), 850); MI.fields(run, step, "sfc", RP.SFC, f("sfc")); r["terrain"] = const(run, f("const"))
                RP.grib_check(f("pl"), RP.PL, run, step); RP.grib_check(f("sfc"), RP.SFC, run, step); RP.grib_check(f("const"), RP.CONST, run, 0)
                r["download_s"] = round(time.time() - t0); got = {}
                for R in todo:
                    p = subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), f("pl"), f("sfc"), f("const"), R, f("prep")], capture_output=True, text=True)
                    if p.returncode: raise RuntimeError(p.stderr[-300:])
                    J = json.load(open(f("prep"))); J["meta"]["terrain_from"] = r["terrain"]
                    got["%s/%s.prep.json.gz" % (c["id"], R)] = gzip.compress(json.dumps(J, separators=(",", ":")).encode(), 9, mtime=0)
                new.update(got)
        except Exception as e: r["fields"] = "FAILED: " + str(e)[:300]
    # the two following 3-hour steps (front movement, theta_w tendency) and, where wanted, 925/700 hPa + surface fields of all three steps
    lvl = c["kind"] in ("named", "systematic", "frozen") or c.get("levels"); F_ = lambda R, h, e: "%s/%s.next%d.%s.gz" % (c["id"], R, h, e)
    ex = [(h, R) for h in (3, 6) for R in ("NAM", "NAT") if c["kind"] != "benchmark" and F_(R, h, "json") not in L["files"]]
    lv = [(h, R) for h in (0, 3, 6) for R in ("NAM", "NAT") if lvl and F_(R, h, "lev") not in L["files"]]
    if ex or lv:
        try:
            with tempfile.TemporaryDirectory() as d:
                f = lambda n: os.path.join(d, n); got = {}
                if ex: const(run, f("const"))
                for h in sorted({h for h, _ in ex + lv}):
                    st = step + h; MI.fields(run, st, "sfc", RP.SFC, f("sfc")); RP.grib_check(f("sfc"), RP.SFC, run, st)
                    if any(q[0] == h for q in lv):
                        import ifs_levels as LV
                        RP.get(run, st, RP.WLEV, f("lev")); F = LV.read([f("sfc"), f("lev")])
                        for R in [r2 for h2, r2 in lv if h2 == h]:
                            LV.write(F, R, dict(kind="sierra-ifs-levels", run=run.strftime("%Y-%m-%dT%H:%MZ"), step_h=st), f("lv")); got[F_(R, h, "lev")] = open(f("lv"), "rb").read()
                    if any(q[0] == h for q in ex):
                        MI.fields(run, st, "pl", RP.PL, f("pl"), 850); RP.grib_check(f("pl"), RP.PL, run, st)
                        for R in [r2 for h2, r2 in ex if h2 == h]:
                            p = subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), f("pl"), f("sfc"), f("const"), R, f("prep")], capture_output=True, text=True)
                            if p.returncode: raise RuntimeError(p.stderr[-300:])
                            J = json.load(open(f("prep"))); J.pop("leg"); J.pop("disp"); got[F_(R, h, "json")] = gzip.compress(json.dumps(J, separators=(",", ":")).encode(), 9, mtime=0)
                new.update(got); r["next"] = "ok"
        except Exception as e: r["next"] = "FAILED: " + str(e)[:300]
    rel = c["id"] + "/wpc.txt"
    if want_b:
        if rel in L["files"]: r["bulletin"] = "kept"
        else:
            try:
                with BLOCK:
                    b = bulletin(valid); time.sleep(1)   # one request at a time
                if b"VALID" not in b: raise ValueError("no bulletin in the archive for " + valid.isoformat())
                new[rel] = b; r["bulletin"] = "ok"
            except Exception as e: r["bulletin"] = "FAILED: " + str(e)[:200]
    r["total_s"] = round(time.time() - t0); return r, new

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; want_b = "--bulletins" in sys.argv; lib = args[0]; only = set(args[1:]); end = time.time() + 60 * float(os.environ.get("BUDGET_MIN", 60))
    os.makedirs(lib, exist_ok=True); idx = os.path.join(lib, "library.json"); L = json.load(open(idx)) if os.path.exists(idx) else {"files": {}}; rep = []
    cases = [c for c in json.load(open(os.path.join(HERE, "cases.json")))["cases"] if not only or c["id"] in only]
    late = lambda c: (dict(case=c["id"], fields="not started: time budget used, run again", bulletin=""), {})
    with ThreadPoolExecutor(4) as X:
        for fu in as_completed([X.submit(lambda c=c: build(c, L, want_b, lib) if time.time() < end else late(c)) for c in cases]):
            r, new = fu.result()
            for rel, body in new.items():
                p = os.path.join(lib, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(body); L["files"][rel] = dict(sha256=sha(body), bytes=len(body))
            rep.append(r); print(r, flush=True); json.dump(L, open(idx, "w"), indent=1, sort_keys=True); json.dump(sorted(rep, key=lambda r: r["case"]), open(os.path.join(lib, "report.json"), "w"), indent=1)
if __name__ == "__main__": main()
