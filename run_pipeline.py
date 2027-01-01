#!/usr/bin/env python3
"""Sierra Hotel - live IFS worker: one complete ECMWF IFS run -> verified front bundles, published all at once.

  python3 run_pipeline.py --check --feed URL             # is there a newer complete 00/12 UTC run than the feed's? (writes need=true/false)
  python3 run_pipeline.py --out site/ifs                 # newest complete 00/12 UTC run, steps 0-144 h by 3
  python3 run_pipeline.py --out site/ifs --run 2026121600 --steps 60      # tests

Rules
  * native 0.25 deg fields only (1440x721), averaged 2x2 to 0.5 deg for the detector; no other model, run or resolution is ever used
  * every GRIB message is checked: same run, same step, same valid time, right level, decodes, plausible values
  * a run is published only when EVERY step of EVERY region is downloaded, checked, built and verified. Otherwise the program
    stops with an error, the output folder stays as it was and the previous run remains the published forecast
  * latest.json is written last (publish.js)
  * the feed holds the newest KEEP complete runs and nothing else; the level files are checked here and not published (no chart reads them)"""
import os, sys, json, time, shutil, argparse, subprocess, datetime, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
STEPS = list(range(0, 145, 3)); REGIONS = ["NAT", "EU", "NAM"]; KEEP = 2
PL = ["t", "q", "u", "v", "gh"]; SFC = ["msl", "sp"]; CONST = ["z", "lsm"]
W850 = [("pl", p, 850) for p in PL]; WSFC = [("sfc", p, None) for p in SFC]; WCONST = [("sfc", p, None) for p in CONST]
WLEV = [("pl", p, l) for l in (925, 700) for p in PL + ["w"]] + [("pl", "w", 850)] + [("sfc", p, None) for p in ("2t", "2d", "10u", "10v")]
SANE = {"t": (180, 330), "msl": (86000, 110000), "sp": (45000, 110000), "q": (-1e-3, .05), "u": (-150, 150), "v": (-150, 150), "gh": (-1500, 4000), "w": (-60, 60), "2t": (170, 340), "2d": (150, 320), "10u": (-100, 100), "10v": (-100, 100)}

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def output(**kw):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.writelines("%s=%s\n" % x for x in kw.items())

def grib_check(path, want_params, run, step):
    """used by build_library.py"""
    import eccodes as ec
    seen = set()
    with open(path, "rb") as f:
        while (h := ec.codes_grib_new_from_file(f)) is not None:
            seen.add(check_message(h, run, step)["p"]); ec.codes_release(h)
    miss = set(want_params) - seen
    if miss: raise ValueError("missing %s in %s" % (sorted(miss), os.path.basename(path)))

def check_message(h, run, step):
    import eccodes as ec
    g = lambda k: ec.codes_get(h, k); n = g("shortName"); d, t = g("dataDate"), g("dataTime")
    if (g("Ni"), g("Nj")) != (1440, 721): raise ValueError("not the native 0.25 deg grid: %sx%s" % (g("Ni"), g("Nj")))
    if g("centre") != "ecmf": raise ValueError("not from ECMWF: %s" % g("centre"))
    if d != int(run.strftime("%Y%m%d")) or t != run.hour * 100: raise ValueError("%s from another run: %s %04d" % (n, d, t))
    if int(g("step")) != step: raise ValueError("%s step %s != %s" % (n, g("step"), step))
    v = run + datetime.timedelta(hours=step)
    if g("validityDate") != int(v.strftime("%Y%m%d")) or g("validityTime") != v.hour * 100: raise ValueError("%s has another valid time" % n)
    a = ec.codes_get_values(h); lo, hi = SANE.get(n, (-1e9, 1e9))   # decoding fails on truncated data
    if not (a.min() >= lo and a.max() <= hi): raise ValueError("%s outside plausible range: %g..%g" % (n, a.min(), a.max()))
    return dict(p=n, lv=g("level") if g("typeOfLevel") == "isobaricInhPa" else None)

def get(run, step, wants, target):
    """download, check and write; returns what every message says about itself"""
    import eccodes as ec, mirror as MI
    for a in range(3):   # a bad message is fetched again; _get already retries network errors
        try:
            prov = []; ms = MI.messages(run, step, wants)
            for m, (lt, p, lv) in zip(ms, wants):
                h = ec.codes_new_from_message(m)
                try: c = check_message(h, run, step)
                finally: ec.codes_release(h)
                if (c["p"], c["lv"]) != (p, lv): raise ValueError("wanted %s %s, got %s" % (p, lv, c))
                prov.append(dict(field=p + (str(lv) if lv else ""), sha256=hashlib.sha256(m).hexdigest()[:16]))
            with open(target, "wb") as f: f.write(b"".join(ms))
            return prov, sum(map(len, ms))
        except Exception as e:
            if a == 2: raise
            log("again", os.path.basename(target), e); time.sleep(20)

def newest(now=None):
    """newest 00/12 UTC run whose LAST step is on a mirror"""
    import mirror as MI
    t = (now or datetime.datetime.now(datetime.timezone.utc)).replace(tzinfo=None, minute=0, second=0, microsecond=0); t = t.replace(hour=t.hour // 12 * 12)
    for k in range(5):
        r = t - datetime.timedelta(hours=12 * k)
        if MI.exists(r, STEPS[-1]): return r
    raise SystemExit("no complete 00/12 UTC run found on any mirror")
def published(text):
    try: return "".join(c for c in json.loads(text)["run"][:13] if c.isdigit())
    except Exception: return ""

def code():
    """fingerprint of everything that shapes the feed: the programs started here and all files they load. It is stored with the feed,
    so a rebuild that got lost in the queue is noticed and made up for by the next check"""
    import re, hashlib
    todo, seen = ["run_pipeline.py", "ifs_levels.py", "ifs_build.js", "vertbuild.js", "publish.js", "fusetrack.js", "frontfile.js", "fusebuild.js", "fusetype.js", "fusion_model.json", "ftype_model.json"], {"cases.json", "eu_cases.json"}   # the case lists belong to the tests
    while todo:
        f = todo.pop(); q = os.path.join(HERE, f)
        if f in seen or not os.path.exists(q): continue
        seen.add(f)
        if f.endswith(".js"):
            t = open(q, encoding="utf8").read(); todo += [m if m.endswith((".js", ".json")) else m + ".js" for m in re.findall(r"""require\(['"]\./([\w.-]+)['"]\)""", t)] + re.findall(r"""['"/]([\w.-]+\.json)['"]""", t)
    seen -= {"cases.json", "eu_cases.json"}; code.files = sorted(seen); h = hashlib.sha256()
    for f in sorted(seen): h.update(f.encode() + b"\0" + open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()[:16]
def built(text):
    try: return json.loads(text).get("stats", {}).get("code", "")
    except Exception: return ""

def whole(d):
    """a kept run must have every step of every region, readable"""
    try:
        for R in REGIONS:
            for s in STEPS:
                if os.path.getsize(os.path.join(d, "%s_f%03d.json" % (R, s))) < 1000: return False
            json.load(open(os.path.join(d, R + "_series.json")))
        return True
    except (OSError, ValueError): return False
def slim(feed):
    """level files (half of the feed) leave after the check: 925/700 hPa fields, used only while the fronts are built"""
    n = 0
    for p, _, fs in os.walk(feed):
        for f in fs:
            if f.endswith(".lev.gz"): n += os.path.getsize(os.path.join(p, f)); os.remove(os.path.join(p, f))
    q = os.path.join(feed, "latest.json"); M = json.load(open(q)); M["levels"] = "checked before publication, not published"
    for G in M["regions"].values():
        for e in G["steps"]: e.pop("levels", None)
    with open(q + ".tmp", "w") as f: json.dump(M, f, indent=1, ensure_ascii=False)
    os.replace(q + ".tmp", q); return n
def tidy(feed, rid):
    """exactly the newest KEEP runs, latest.json and health.json"""
    runs = sorted(d for d in os.listdir(feed) if os.path.isdir(os.path.join(feed, d))); other = [f for f in os.listdir(feed) if os.path.isfile(os.path.join(feed, f)) and f not in ("latest.json", "health.json")]
    if len(runs) > KEEP or rid not in runs or other: raise RuntimeError("feed folder holds %s %s" % (runs, other))
    return runs

def do_step(run, s, work, stage, constf):
    import ifs_levels as LV
    d = os.path.join(work, "s%03d" % s); os.makedirs(d, exist_ok=True); f = lambda n: os.path.join(d, n); t0 = time.time()
    p1, b1 = get(run, s, W850, f("pl.grib2")); p2, b2 = get(run, s, WSFC, f("sfc.grib2")); p3, b3 = get(run, s, WLEV, f("lev.grib2")); t1 = time.time()
    valid = run + datetime.timedelta(hours=s); iso = lambda t: t.strftime("%Y-%m-%dT%H:%MZ")
    prov = dict(centre="ecmf", run=iso(run), step_h=s, valid=iso(valid), native_grid="1440x721 (0.25 deg)", checked="every GRIB message carries this run, step and valid time", messages=p1 + p2)
    json.dump(prov, open(f("prov.json"), "w")); out = []; F = LV.read([f("pl.grib2"), f("sfc.grib2"), f("lev.grib2")])
    try:      # Aviation Feed: airport values from the fields in memory. It can never stop the front build; what is missing is downloaded later by aviation/feed.py
        from aviation import points; points.save(F, run, s, os.path.join(work, "points"))
    except Exception as e: print("::warning::airport values f%03d: %s" % (s, e), flush=True)
    for k in ("t850", "q850", "u850", "v850", "gh850"): F.pop(k)   # already in the bundle
    for R in REGIONS:
        r = subprocess.run([sys.executable, os.path.join(HERE, "ifs_prepare.py"), f("pl.grib2"), f("sfc.grib2"), constf, R, f("prep")], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("prepare %s f%03d: %s" % (R, s, r.stderr[-400:]))
        r = subprocess.run(["node", os.path.join(HERE, "ifs_build.js"), f("prep"), stage, "--prov", f("prov.json")], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("build %s f%03d: %s" % (R, s, r.stderr[-400:]))
        i = json.loads(r.stdout.strip().splitlines()[-1]); out.append((R, i["counts"]["accepted"]))
        LV.write(F, R, dict(kind="sierra-ifs-levels", run=iso(run), step_h=s, valid=iso(valid), source="ECMWF IFS open data, CC BY 4.0"), os.path.join(stage, os.path.dirname(i["file"]), "%s_f%03d.lev.gz" % (R, s)))
        # vertical structure is experimental: if it fails, the forecast is still published, without it
        b = os.path.join(stage, os.path.dirname(i["file"]), "%s_f%03d" % (R, s))
        r = subprocess.run(["node", os.path.join(HERE, "vertbuild.js"), f("prep"), b + ".lev.gz", b + ".vert"], capture_output=True, text=True)
        if r.returncode:
            if os.path.exists(b + ".vert"): os.remove(b + ".vert")
            print("::warning::vertical structure %s f%03d: %s" % (R, s, r.stderr[-300:].replace("\n", " ")), flush=True)
    shutil.rmtree(d); return s, b1 + b2 + b3, t1 - t0, time.time() - t1, out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--work", default="work"); ap.add_argument("--check", action="store_true"); ap.add_argument("--feed", default="")
    ap.add_argument("--run"); ap.add_argument("--steps"); ap.add_argument("--frozen", action="store_true"); ap.add_argument("--jobs", type=int, default=5); ap.add_argument("--force", action="store_true"); ap.add_argument("--wait", type=int, default=0)
    o = ap.parse_args(); t0 = time.time(); steps = [int(s) for s in o.steps.split(",")] if o.steps else STEPS
    run = datetime.datetime.strptime(o.run, "%Y%m%d%H") if o.run else newest(); rid = run.strftime("%Y%m%d%H")
    if o.check:
        try:
            with urllib.request.urlopen(o.feed + "?t=%d" % time.time(), timeout=30) as r: q = r.read(); have, by = published(q), built(q)
        except Exception as e: have = by = ""; log("feed not readable:", e)
        # GitHub starts scheduled jobs late or not at all. A start that comes before the next run is complete therefore waits for it instead of leaving.
        end = time.time() + 60 * o.wait; nx = datetime.datetime.strptime(rid, "%Y%m%d%H") + datetime.timedelta(hours=12)
        if not o.force and rid <= have and o.wait and datetime.datetime.utcnow() + datetime.timedelta(minutes=o.wait) > nx + datetime.timedelta(hours=7):
            log("published", have, "| waiting for", nx.strftime("%Y%m%d%H"), "until", datetime.datetime.utcfromtimestamp(end).strftime("%H:%M UTC"))
            while rid <= have and time.time() < end:
                time.sleep(600)
                try: rid = newest().strftime("%Y%m%d%H")
                except BaseException as e: log("source not readable:", e)
        other = rid == have and by != code(); need = o.force or rid > have or other; log("newest complete run", rid, "| published", have or "none", "| made by the present programs:", not other, "| build:", need); output(need=str(bool(need)).lower(), run=rid); return
    os.makedirs(o.out, exist_ok=True); shutil.rmtree(o.work, ignore_errors=True); stage = os.path.join(o.work, "stage"); os.makedirs(stage)
    lj = os.path.join(o.out, "latest.json"); q = open(lj).read() if os.path.exists(lj) else ""; have = published(q)
    if not o.force and (have > rid or have == rid and built(q) == code()): log("run", rid, "already published"); return
    log("run", rid, "steps", len(steps), "regions", REGIONS)
    constf = os.path.join(o.work, "const.grib2"); _, nb = get(run, 0, WCONST, constf); dl = bl = 0; X = ThreadPoolExecutor(o.jobs)
    try:
        for fu in as_completed([X.submit(do_step, run, s, o.work, stage, constf) for s in steps]):
            s, b, a, c, info = fu.result(); nb += b; dl += a; bl += c; log("f%03d ok" % s, "download %.0fs build %.0fs" % (a, c), info)
    except BaseException as e:
        X.shutdown(wait=False, cancel_futures=True); log("RUN NOT PUBLISHED:", e); print("::error::Run %s not published, %s stays online. %s: %s" % (rid, have or "nothing", type(e).__name__, str(e).replace("\n", " ")[-700:])); log("published forecast stays", have or "none"); sys.stdout.flush(); os._exit(1)
    t1 = time.time(); stats = dict(started=datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), download_build_s=round(t1 - t0), download_thread_s=round(dl), build_thread_s=round(bl), downloaded_bytes=nb, jobs=o.jobs, code=code())
    json.dump(stats, open(os.path.join(o.work, "stats.json"), "w")); fz = ["--frozen"] if o.frozen else []
    def chk(a):
        r = subprocess.run(["node"] + a, cwd=HERE, capture_output=True, text=True); print(r.stdout, end="", flush=True)
        if r.returncode: raise RuntimeError("%s: %s" % (a[0], (" | ".join([l for l in r.stdout.splitlines() if l.startswith("ERROR")][:6])[:500] + " " + r.stdout[-120:] + " " + "\n".join(l for l in r.stderr.splitlines() if "Error" in l)[:500]).strip()))
    # build the whole new publication next to the old one, verify it, then swap
    new = o.out.rstrip("/") + ".new"; shutil.rmtree(new, ignore_errors=True); os.makedirs(new)
    old = sorted(d for d in os.listdir(o.out) if d.isdigit() and len(d) == 10 and d != rid)
    good = [d for d in old if o.steps or whole(os.path.join(o.out, d))]
    if good != old: print("::warning::incomplete older runs left out: %s" % sorted(set(old) - set(good)))
    for d in good[max(0, len(good) - KEEP + 1):]: shutil.copytree(os.path.join(o.out, d), os.path.join(new, d), ignore=shutil.ignore_patterns("*.lev.gz"))
    if os.path.exists(os.path.join(o.out, "health.json")): shutil.copy(os.path.join(o.out, "health.json"), new)
    shutil.move(os.path.join(stage, rid), os.path.join(new, rid)); W = os.path.abspath
    chk(["publish.js", W(new), rid, "--stats", W(os.path.join(o.work, "stats.json")), "--expect", "%d" % len(steps), "--regions", ",".join(REGIONS)] + fz)
    chk(["verify_feed.js", W(new)] + (["--expect-run", rid]))
    cut = slim(new); log("runs in the feed", tidy(new, rid), "| level files left out: %.0f MB" % (cut / 1e6))
    bak = o.out.rstrip("/") + ".old"; shutil.rmtree(bak, ignore_errors=True); os.replace(o.out, bak); os.replace(new, o.out); shutil.rmtree(bak)
    size = sum(os.path.getsize(os.path.join(p, f)) for p, _, fs in os.walk(o.out) for f in fs)
    log("ready", rid, "| downloaded %.0f MB | feed folder %.0f MB | total %.0f s" % (nb / 1e6, size / 1e6, time.time() - t0)); output(published="true", run=rid)
if __name__ == "__main__":
    try: main()
    except (Exception, SystemExit) as e:
        if isinstance(e, SystemExit) and not e.code: raise
        print("::error::" + (type(e).__name__ + ": " + str(e)).replace("\n", " ")[-900:], flush=True); raise
