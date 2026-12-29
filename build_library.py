#!/usr/bin/env python3
"""Fixed case library: ECMWF IFS inputs for every case in cases.json, prepared once per region and never rebuilt.

  python3 build_library.py LIBDIR [--bulletins] [case ...]

LIBDIR/<case>/<region>.prep.json.gz   detector inputs (0.5 deg analysis grid, the app's 4 deg grid, 1 deg display grid)
LIBDIR/<case>/wpc.txt                 NOAA WPC high-resolution coded surface bulletin of the same time (--bulletins only)
LIBDIR/library.json                   sha256 of every file. A file that is already listed is never replaced.
A case that cannot be fetched is reported in report.json and left out: nothing is substituted."""
import sys, os, json, gzip, hashlib, subprocess, datetime, urllib.request, urllib.parse, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); REG = ["NAT", "EU", "NAM"]
sys.path.insert(0, HERE); import run_pipeline as RP
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py"

def sha(b): return hashlib.sha256(b).hexdigest()
def bulletin(valid):
    """every CODSUS product issued in the 6 h after the analysis time; score.js picks the matching VALID line"""
    q = dict(pil="CODSUS", fmt="text", limit=99, sdate=valid.strftime("%Y-%m-%dT%H:%MZ"), edate=(valid + datetime.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%MZ"))
    with urllib.request.urlopen(IEM + "?" + urllib.parse.urlencode(q), timeout=60) as r: return r.read()

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; want_b = "--bulletins" in sys.argv; lib = args[0]; only = set(args[1:])
    os.makedirs(lib, exist_ok=True); idx = os.path.join(lib, "library.json"); L = json.load(open(idx)) if os.path.exists(idx) else {"files": {}}; rep = []
    def add(rel, body):
        p = os.path.join(lib, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(body); L["files"][rel] = dict(sha256=sha(body), bytes=len(body))
    client = None
    for c in json.load(open(os.path.join(HERE, "cases.json")))["cases"]:
        if only and c["id"] not in only: continue
        run = datetime.datetime.strptime(c["date"], "%Y%m%d").replace(hour=c["time"]); step = c.get("step", 0); valid = run + datetime.timedelta(hours=step)
        todo = [R for R in REG if "%s/%s.prep.json.gz" % (c["id"], R) not in L["files"]]; r = dict(case=c["id"], fields="kept" if not todo else "", bulletin="")
        if todo:
            try:
                if client is None:
                    from ecmwf.opendata import Client
                    client = Client(source=os.environ.get("ECMWF_SOURCE", "aws"), resol="0p25")
                with tempfile.TemporaryDirectory() as d:
                    kw = dict(date=c["date"], time=c["time"], stream="oper", type="fc"); f = lambda n: os.path.join(d, n)
                    RP.fetch(client, dict(kw, step=step, levtype="pl", levelist=850, param=RP.PL), f("pl"), RP.PL, run, step, tries=2)
                    RP.fetch(client, dict(kw, step=step, levtype="sfc", param=RP.SFC), f("sfc"), RP.SFC, run, step, tries=2)
                    RP.fetch(client, dict(kw, step=0, levtype="sfc", param=RP.CONST), f("const"), RP.CONST, run, 0, tries=2)
                    for R in todo:
                        p = subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), f("pl"), f("sfc"), f("const"), R, f("prep")], capture_output=True, text=True)
                        if p.returncode: raise RuntimeError(p.stderr[-300:])
                        add("%s/%s.prep.json.gz" % (c["id"], R), gzip.compress(open(f("prep"), "rb").read(), 9, mtime=0))
                r["fields"] = "ok"
            except (Exception, SystemExit) as e: r["fields"] = "FAILED: " + str(e)[:300]
        rel = c["id"] + "/wpc.txt"
        if want_b and rel not in L["files"]:
            try:
                b = bulletin(valid)
                if b"VALID" not in b: raise ValueError("no bulletin in the archive for " + valid.isoformat())
                add(rel, b); r["bulletin"] = "ok"
            except Exception as e: r["bulletin"] = "FAILED: " + str(e)[:200]
            time.sleep(1)
        rep.append(r); print(r, flush=True); json.dump(L, open(idx, "w"), indent=1, sort_keys=True); json.dump(rep, open(os.path.join(lib, "report.json"), "w"), indent=1)
if __name__ == "__main__": main()
