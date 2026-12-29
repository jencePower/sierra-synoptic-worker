#!/usr/bin/env python3
"""Validation cases: download step 0 (analysis) of each listed IFS run from the ECMWF open-data mirror, build the
same NAT/EU bundles as production and plot RAW / SYNOPTIC / GEOSTROPHIC / LEGACY side by side.
   pip install ecmwf-opendata eccodes cfgrib xarray numpy matplotlib netCDF4     (and node >= 18)
   python3 get_cases.py                 # all cases with a date, from the AWS mirror (ECMWF keeps only ~4 days)
   python3 get_cases.py eowyn gloom     # some cases
Send me the folder cases_out/ (zip). Cases whose data the mirror no longer holds are reported, not faked."""
import os, sys, json, subprocess, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); C = json.load(open(os.path.join(HERE, "cases.json")))["cases"]
want = set(sys.argv[1:]); out = os.path.join(os.getcwd(), "cases_out"); os.makedirs(out, exist_ok=True)
from ecmwf.opendata import Client
c = Client(source=os.environ.get("ECMWF_SOURCE", "aws"), resol="0p25"); report = []
for k in C:
    if not k["date"] or (want and k["id"] not in want): continue
    d = os.path.join(out, k["id"]); os.makedirs(d, exist_ok=True); step = k.get("step", 0)
    kw = dict(date=k["date"], time=k["time"], stream="oper", type="fc")
    try:
        for tgt, extra in (("pl.grib2", dict(step=step, levtype="pl", levelist=850, param=["t", "q", "u", "v", "gh"])),
                           ("sfc.grib2", dict(step=step, levtype="sfc", param=["msl", "sp"])), ("const.grib2", dict(step=0, levtype="sfc", param=["z", "lsm"]))):
            p = os.path.join(d, tgt)
            if not os.path.exists(p): c.retrieve(**kw, **extra, target=p)
        for R in ("NAT", "EU"):
            prep = os.path.join(d, "prep_%s.json" % R)
            subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), os.path.join(d, "pl.grib2"), os.path.join(d, "sfc.grib2"), os.path.join(d, "const.grib2"), R, prep], check=True, capture_output=True)
            r = subprocess.run(["node", os.path.join(HERE, "ifs_build.js"), prep, d], check=True, capture_output=True, text=True)
            info = json.loads(r.stdout.strip().splitlines()[-1])
            subprocess.run([sys.executable, os.path.join(HERE, "plotb.py"), os.path.join(d, info["file"]), os.path.join(d, "%s_%s.png" % (k["id"], R))], check=True)
            os.remove(prep); report.append(dict(case=k["id"], regime=k["regime"], region=R, **info))
        print("ok", k["id"])
    except Exception as e:
        report.append(dict(case=k["id"], regime=k["regime"], error=str(e)[:300])); print("FAILED", k["id"], str(e)[:200])
json.dump(report, open(os.path.join(out, "cases_report.json"), "w"), indent=1); print("report:", os.path.join(out, "cases_report.json"))
