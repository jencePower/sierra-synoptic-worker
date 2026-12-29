#!/usr/bin/env python3
"""Sierra Hotel - IFS SYNOPTIC worker (one complete ECMWF IFS run -> verified, atomically published front bundles).

  python3 run_pipeline.py --out site/ifs                  # newest complete 00/12 UTC run, steps 0-144 h by 3
  python3 run_pipeline.py --out site/ifs --grib-dir DIR    # offline: use already downloaded GRIBs (tests)

Reliability rules
  * a run is only published when EVERY step of EVERY region downloaded, decoded, validated and built;
    otherwise nothing changes and the previous complete run stays live (exit code != 0 -> CI marks it red)
  * each GRIB is checked: expected messages, one dataDate/time (= the run), the right step, 1440x721 grid
  * downloads retry with back-off; files are written to *.part and renamed only when complete
  * latest.json is written last (tmp + rename) by publish.js and lists bytes + sha256 for every file
  * retention: the newest KEEP complete runs are kept, older run folders are deleted
  * no fallback to any other model, run or resolution
"""
import os, sys, json, time, shutil, argparse, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = list(range(0, 145, 3)); REGIONS = ["NAT", "EU"]; KEEP = 2
PL = ["t", "q", "u", "v", "gh"]; SFC = ["msl", "sp"]; CONST = ["z", "lsm"]

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

def grib_check(path, want_params, run, step):
    import eccodes as ec
    seen = set()
    with open(path, "rb") as f:
        while True:
            h = ec.codes_grib_new_from_file(f)
            if h is None: break
            try:
                sn, d, t, st = ec.codes_get(h, "shortName"), ec.codes_get(h, "dataDate"), ec.codes_get(h, "dataTime"), ec.codes_get(h, "step")
                ni, nj = ec.codes_get(h, "Ni"), ec.codes_get(h, "Nj")
                if (ni, nj) != (1440, 721): raise ValueError("grid %sx%s" % (ni, nj))
                if run and (d != int(run.strftime("%Y%m%d")) or t != run.hour * 100): raise ValueError("message from another run: %s %s" % (d, t))
                if step is not None and st != step: raise ValueError("step %s != %s" % (st, step))
                ec.codes_get_values(h)  # decodes: fails on truncated / corrupt data
                seen.add(sn)
            finally:
                ec.codes_release(h)
    miss = set(want_params) - seen
    if miss: raise ValueError("missing %s in %s" % (sorted(miss), os.path.basename(path)))

def fetch(client, kw, target, want, run, step, tries=4):
    for a in range(tries):
        try:
            client.retrieve(**kw, target=target + ".part")
            grib_check(target + ".part", want, run, step)
            os.replace(target + ".part", target); return
        except Exception as e:
            log("retry", os.path.basename(target), a + 1, e); time.sleep(20 * (a + 1))
    raise SystemExit("download failed after %d tries: %s" % (tries, target))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--grib-dir"); ap.add_argument("--work", default="work")
    ap.add_argument("--source", default=os.environ.get("ECMWF_SOURCE", "ecmwf")); ap.add_argument("--steps", default=None)
    o = ap.parse_args(); os.makedirs(o.out, exist_ok=True); os.makedirs(o.work, exist_ok=True)
    steps = [int(s) for s in o.steps.split(",")] if o.steps else STEPS
    if o.grib_dir:
        run = None; gdir = o.grib_dir
    else:
        from ecmwf.opendata import Client
        c = Client(source=o.source, resol="0p25")
        run = c.latest(stream="oper", type="fc", step=max(steps), param="msl")   # newest run whose LAST step exists
        if run.hour not in (0, 12): raise SystemExit("latest complete run is %s - only 00/12 UTC are used" % run)
        runid = run.strftime("%Y%m%d%H")
        try:
            man = json.load(open(os.path.join(o.out, "latest.json")))
            if man.get("run", "").startswith(run.strftime("%Y-%m-%dT%H")): log("run", runid, "already published"); return
        except FileNotFoundError: pass
        gdir = os.path.join(o.work, runid); os.makedirs(gdir, exist_ok=True)
        kw = dict(date=run.strftime("%Y%m%d"), time=run.hour, stream="oper", type="fc")
        fetch(c, dict(kw, step=0, levtype="sfc", param=CONST), os.path.join(gdir, "const.grib2"), CONST, run, 0)
        for s in steps:
            fetch(c, dict(kw, step=s, levtype="pl", levelist=850, param=PL), os.path.join(gdir, "pl_f%03d.grib2" % s), PL, run, s)
            fetch(c, dict(kw, step=s, levtype="sfc", param=SFC), os.path.join(gdir, "sfc_f%03d.grib2" % s), SFC, run, s)
        log("downloaded", runid, sum(os.path.getsize(os.path.join(gdir, f)) for f in os.listdir(gdir)) // 1e6, "MB")
    stage = os.path.join(o.work, "stage"); shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    built_run = None
    for s in steps:
        pl, sf = os.path.join(gdir, "pl_f%03d.grib2" % s), os.path.join(gdir, "sfc_f%03d.grib2" % s)
        if not (os.path.exists(pl) and os.path.exists(sf)): raise SystemExit("step %d missing - run not published" % s)
        if o.grib_dir: grib_check(pl, PL, None, s); grib_check(sf, SFC, None, s)
        for R in REGIONS:
            prep = os.path.join(o.work, "prep_%s.json" % R)
            subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), pl, sf, os.path.join(gdir, "const.grib2"), R, prep], check=True, capture_output=True)
            r = subprocess.run(["node", os.path.join(HERE, "ifs_build.js"), prep, stage] + (["--frozen"] if o.grib_dir else []), check=True, capture_output=True, text=True)
            info = json.loads(r.stdout.strip().splitlines()[-1]); built_run = info["file"].split("/")[0]; log("built", info["file"], info["bytes"], "B", info["counts"])
    # move the complete run into the published tree, then publish the manifest atomically
    dst = os.path.join(o.out, built_run); tmp = dst + ".incoming"
    shutil.rmtree(tmp, ignore_errors=True); shutil.copytree(os.path.join(stage, built_run), tmp); shutil.rmtree(dst, ignore_errors=True); os.replace(tmp, dst)
    subprocess.run(["node", os.path.join(HERE, "publish.js"), o.out, built_run] + (["--frozen"] if o.grib_dir else []), check=True, capture_output=True)
    runs = sorted(d for d in os.listdir(o.out) if d.isdigit() and len(d) == 10)
    for old in runs[:-KEEP]: shutil.rmtree(os.path.join(o.out, old)); log("retention: removed", old)
    log("published", built_run, "steps", len(steps), "regions", REGIONS)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write("published=true\nrun=%s\n" % built_run)

if __name__ == "__main__": main()
