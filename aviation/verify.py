#!/usr/bin/env python3
"""Forecast against METAR, without hindsight. All files are attachments of the release aviation-verification-YYYY-MM (outside the Git history), never replaced.

  fc_ifs_RUN.json.gz, fc_mosmix_ISSUE.json.gz   forecasts exactly as published, with the time of publication
  obs_DAY.json.gz                               METAR and SPECI of the airports as received from the Aviation Weather Center
  rec_DAY.csv.gz                                one line per forecast value set and valid hour: forecast, observation, lead time

  python3 aviation/verify.py keep SITE           stores the forecasts that are online and not stored yet (every publication)
  python3 aviation/verify.py day SITE [DAY]      after the day is over: observations, records, and the summary SITE/v1/validation.json
  python3 aviation/verify.py backfill WORK       once: recent forecasts from the public archives, marked origin=backfill

Only valid times AFTER the publication time count as forecasts. packing: 'after' means ECMWF's coarser storage since 20 Oct 2026 06 UTC (temperatures in 0.25 K steps)."""
import sys, os, re, csv, io, json, gzip, math, time, datetime, subprocess, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import feed as F, points as PT
from feed import iso, rd, H, utc
REPO = F.REPO; PRE = os.environ.get("VERIFY_TAG", "aviation-verification-"); CHANGE = datetime.datetime(2026, 10, 20, 6)
AWC = "https://aviationweather.gov/api/data/metar?ids=%s&format=json&hours=%d"; KT = .514444
def gh(*a): return subprocess.run(["gh", *a, "-R", REPO], check=True, capture_output=True, text=True).stdout
def tag(t): return PRE + t.strftime("%Y-%m")
_A = {}
def assets(t):
    if t not in _A:
        r = subprocess.run(["gh", "release", "view", t, "-R", REPO, "--json", "assets", "--jq", ".assets[].name"], capture_output=True, text=True)
        if r.returncode and "not found" not in r.stderr.lower(): raise RuntimeError(r.stderr[-300:])
        _A[t] = set(r.stdout.split()) if not r.returncode else None
    return _A[t]
def put(t, name, b):
    """adds a file, never replaces one"""
    if assets(t) is None:
        gh("release", "create", t, "--prerelease", "--latest=false", "--title", "Data: " + t, "--notes", "Aviation Feed: forecasts as issued, METAR observations and comparison records. Permanent data, not a software release. See aviation/README.md. Forecasts: ECMWF IFS open data (CC BY 4.0), Deutscher Wetterdienst MOSMIX-L (CC BY 4.0), modified. Observations: NOAA/NWS Aviation Weather Center."); _A[t] = set()
    if name in _A[t]: return False
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, name); open(p, "wb").write(b); gh("release", "upload", t, p)
    _A[t].add(name); print("stored", t, name, len(b), "bytes"); return True
def fetch(t, name):
    c = os.path.join(tempfile.gettempdir(), "avc_" + name)
    if not os.path.exists(c): b = F.web("https://github.com/%s/releases/download/%s/%s" % (REPO, t, name))[0]; open(c, "wb").write(b)
    return gzip.decompress(open(c, "rb").read())
pack = lambda x: gzip.compress(json.dumps(x, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0)

def keep(site):
    X = F.now_on(site); S = {}
    for a in PT.airports():
        D = json.load(open(os.path.join(site, "v1", "airports", a["icao"] + ".json")))
        for s, k, n in (("ecmwf_ifs", "run_utc", "fc_ifs_"), ("dwd_mosmix", "issued_utc", "fc_mosmix_")):
            b = D["sources"][s]
            if b["status"] != "unavailable": S.setdefault((s, n + re.sub(r"\D", "", b[k])[:10]), {})[a["icao"]] = {q: b[q] for q in ("run_utc", "issued_utc", "based_on", "time_utc", "data", "levels_hPa") if q in b}
    for (s, n), v in S.items():
        if s == "dwd_mosmix" and len(v) < len(PT.airports()): n += "_part-" + "-".join(sorted(v))      # a late station: the full file follows under its own name
        t = rd(next(iter(v.values()))["time_utc"][0]); put(tag(rd(re.sub(r"^.*_(\d{4})(\d\d)(\d\d)(\d\d).*$", r"\1-\2-\3T\4:00:00Z", n.replace("_part", " part").split(" ")[0]))), n + ".json.gz", pack(dict(schema=1, source=s, origin="issued", published_utc=X["published_utc"], feed_version=X["feed_version"], airports=v)))

# ---------- METAR ----------
def metar(m):
    """what the report itself says; None = not reported"""
    raw = re.split(r"\b(TEMPO|BECMG|NOSIG|RMK)\b", " " + m["rawOb"] + " ")[0]; o = dict(t=datetime.datetime.fromtimestamp(m["obsTime"], datetime.timezone.utc).replace(tzinfo=None), raw=m["rawOb"], ws=None, wd=None, g=None, vis=None, vis_open=False, tt=None, td=None, wx=None)
    w = re.search(r" (\d{3}|VRB)P?(\d\d)(?:GP?(\d\d))?(KT|MPS) ", raw)
    if w: k = KT if w[4] == "KT" else 1; o.update(ws=int(w[2]) * k, wd=None if w[1] == "VRB" or not int(w[2]) else int(w[1]) % 360, g=int(w[3]) * k if w[3] else None)
    if " CAVOK " in raw: o.update(vis=10000, vis_open=True)
    else:
        v = re.search(r"(?:KT|MPS|\d{3}V\d{3}|AUTO) (\d{4})(?:NDV)? ", raw)
        if v: o.update(vis=10000 if v[1] == "9999" else int(v[1]), vis_open=v[1] == "9999")
    x = re.search(r" (M?\d\d)/(M?\d\d) ", raw); c = lambda s: float(s.replace("M", "-"))
    if x: o.update(tt=c(x[1]), td=c(x[2]))
    if o["vis"] is not None: o["wx"] = [y for y in raw.split()[2:] if re.fullmatch(r"(\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|HZ|DU|SA){0,3}", y) and y.strip("+-") and not y.startswith("VC")]
    return o
wet = lambda o: any(re.search("DZ|RA|SN|SG|PL|GR|GS|UP", y) for y in o["wx"])
solid = lambda o: any(re.search("SN|SG|PL|GS", y) for y in o["wx"])
fog = lambda o: any(re.fullmatch(r"(FZ)?FG", y) for y in o["wx"])      # fog proper (visibility below 1,000 m); patches, shallow and partial fog do not count
def observe(day):
    """all reports of one day; complete = at least one report in 23 of 24 hours"""
    hrs = int((utc() - day).total_seconds() // 3600) + 2; O = {}
    for a in PT.airports():
        q = json.loads(F.web(AWC % (a["icao"], hrs))[0]); O[a["icao"]] = [dict(obsTime=m["obsTime"], receiptTime=m.get("receiptTime"), metarType=m.get("metarType"), rawOb=m["rawOb"]) for m in sorted(q, key=lambda m: m["obsTime"]) if day - H(3) <= datetime.datetime.fromtimestamp(m["obsTime"], datetime.timezone.utc).replace(tzinfo=None) < day + H(24.4)]
    return O
COL = "source origin issued published packing icao valid lead_h after_publication_h f_t o_t f_td o_td f_ws o_ws f_wd o_wd f_gust o_gust f_vis o_vis o_vis_open f_p_vis1000 o_vis1000 f_p_fog o_fog f_precip f_p_precip o_precip precip_hours f_snow f_p_solid o_solid".split()
def records(day, FC, O):
    R = []; M = {k: [metar(m) for m in v] for k, v in O.items()}; rr = lambda x, n=1: "" if x is None else round(x, n)
    for fc in FC:
        ifs = fc["source"] == "ecmwf_ifs"; pub = rd(fc["published_utc"]); span = 3 if ifs else 1
        for ic, b in fc["airports"].items():
            t0 = rd(b.get("run_utc") or b["issued_utc"]); d = b["data"]
            for i, ts in enumerate(b["time_utc"]):
                t = rd(ts)
                if not day <= t < day + H(24) or t <= pub: continue
                n = [o for o in M.get(ic, []) if abs((o["t"] - t).total_seconds()) <= 1200]; near = min(n, key=lambda o: abs((o["t"] - t).total_seconds())) if n else None
                w = lambda h: [o for o in M.get(ic, []) if t - H(h) < o["t"] <= t]; h1 = w(1); hs = w(span) ; g = lambda k: d.get(k, [None] * 999)[i]
                if not near: continue
                ok = [o for o in h1 if o["vis"] is not None]; okp = [o for o in hs if o["wx"] is not None]; full = len(okp) >= span
                R.append(dict(source="ifs" if ifs else "mosmix", origin=fc["origin"], issued=iso(t0), published=fc["published_utc"], packing="" if not ifs else "after" if t0 >= CHANGE else "before", icao=ic, valid=ts, lead_h=round((t - t0).total_seconds() / 3600), after_publication_h=round((t - pub).total_seconds() / 3600, 1),
                    f_t=g("temperature_2m"), o_t=near["tt"], f_td=g("dew_point_2m"), o_td=near["td"], f_ws=g("wind_speed_10m"), o_ws=rr(near["ws"]), f_wd=g("wind_direction_10m"), o_wd=near["wd"], f_gust=g("wind_gust_10m"), o_gust=rr(max([o["g"] for o in h1 if o["g"]], default=None)),
                    f_vis=g("visibility"), o_vis=near["vis"], o_vis_open=int(near["vis_open"]) if near["vis"] is not None else "", f_p_vis1000=g("probability_visibility_below_1000m"), o_vis1000=int(any(o["vis"] < 1000 for o in ok)) if ok else "", f_p_fog=g("probability_fog"), o_fog=int(any(fog(o) for o in ok)) if ok else "",
                    f_precip=g("precipitation"), f_p_precip=g("probability_precipitation"), o_precip=int(any(wet(o) for o in okp)) if full else "", precip_hours=span, f_snow=g("snowfall_water"), f_p_solid=g("probability_solid_precipitation"), o_solid=int(any(solid(o) for o in okp)) if full else ""))
    return R
def table(R):
    s = io.StringIO(newline=""); w = csv.DictWriter(s, COL, lineterminator="\n"); w.writeheader(); [w.writerow({k: "" if v is None else v for k, v in x.items()}) for x in R]; return gzip.compress(s.getvalue().encode(), 9, mtime=0)
def summary(R):
    """R: rows as text from the records"""
    f = lambda x: float(x) if x not in ("", None) else None; out = []; B = [(0, 12), (12, 24), (24, 36), (36, 48), (48, 78)]
    for src in ("ifs", "mosmix"):
        for origin in ("issued", "backfill"):
            for lo, hi in B:
                Q = [x for x in R if x["source"] == src and x["origin"] == origin and lo < float(x["after_publication_h"]) <= hi]
                if not Q: continue
                P = lambda a, b: [(f(x[a]), f(x[b])) for x in Q if f(x[a]) is not None and f(x[b]) is not None]; e = dict(source=src, origin=origin, hours_after_publication=[lo, hi], pairs=len(Q), valid_times=len({x["valid"] for x in Q}), forecasts=len({x["issued"] for x in Q}))
                def err(n, p, u):
                    if p: e[n] = dict(n=len(p), mean_error=round(sum(a - b for a, b in p) / len(p), 2), mean_absolute_error=round(sum(abs(a - b) for a, b in p) / len(p), 2), unit=u)
                err("temperature", P("f_t", "o_t"), "K"); err("dew_point", P("f_td", "o_td"), "K"); err("wind_speed", P("f_ws", "o_ws"), "m/s"); err("gust_where_reported", P("f_gust", "o_gust"), "m/s")
                v = [(float(x["f_ws"]), float(x["f_wd"]), float(x["o_ws"]), float(x["o_wd"])) for x in Q if all(x[k] not in ("", None) for k in ("f_ws", "f_wd", "o_ws", "o_wd"))]
                if v: e["wind_vector"] = dict(n=len(v), rms_error=round(math.sqrt(sum(a * a + c * c - 2 * a * c * math.cos(math.radians(b - d)) for a, b, c, d in v) / len(v)), 2), unit="m/s"); z = [abs((b - d + 180) % 360 - 180) for a, b, c, d in v if c >= 2.5]
                if v and z: e["wind_direction_above_5kt"] = dict(n=len(z), mean_absolute_error=round(sum(z) / len(z)), unit="deg")
                def event(n, p, yes):
                    if p: h = sum(yes(a) and b for a, b in p); m = sum(not yes(a) and b for a, b in p); fa = sum(yes(a) and not b for a, b in p); e[n] = dict(n=len(p), observed=int(h + m), hits=int(h), misses=int(m), false_alarms=int(fa))
                def brier(n, p):
                    if p: c = sum(b for _, b in p) / len(p); e[n] = dict(n=len(p), observed=int(sum(b for _, b in p)), mean_probability_pct=round(sum(a for a, _ in p) / len(p), 1), brier=round(sum((a / 100 - b) ** 2 for a, b in p) / len(p), 4), brier_of_observed_frequency=round(c * (1 - c), 4))
                event("precipitation_occurrence", P("f_precip", "o_precip"), lambda a: a >= (.3 if src == "ifs" else .1)); event("visibility_below_5000m", [(a, b < 5000) for a, b in P("f_vis", "o_vis")], lambda a: a < 5000); event("visibility_below_1000m", [(a, b < 1000) for a, b in P("f_vis", "o_vis")], lambda a: a < 1000)
                brier("probability_visibility_below_1000m", P("f_p_vis1000", "o_vis1000")); brier("probability_fog", P("f_p_fog", "o_fog")); brier("probability_precipitation", P("f_p_precip", "o_precip")); brier("probability_solid_precipitation", P("f_p_solid", "o_solid")); out.append(e)
    return out
def months(d): return sorted({tag(d), tag(d.replace(day=1) - H(24))})
def stored(d, back=96):
    """forecasts as issued that can reach into day d"""
    L = {}
    for t in months(d):
        for n in assets(t) or []:
            m = re.match(r"fc_(ifs|mosmix)_(\d{10})(_part-[A-Z-]+|_backfill)?\.json\.gz$", n)
            if m and d - H(back) <= datetime.datetime.strptime(m[2], "%Y%m%d%H") < d + H(24): L.setdefault((m[1], m[2]), []).append((t, n))
    for k in sorted(L):      # the complete file as issued, else its parts, else the one fetched later
        full = [x for x in L[k] if "_" not in x[1][len("fc_%s_%s" % k):]]; part = [x for x in L[k] if "_part-" in x[1]]; seen = set()
        for t, n in full or sorted(part, key=lambda x: len(x[1])) or L[k]:
            x = json.loads(fetch(t, n)); x["airports"] = {i: v for i, v in x["airports"].items() if i not in seen}; seen |= set(x["airports"]); yield x
def day(site, d):
    t = tag(d); s = d.strftime("%Y-%m-%d"); o = "obs_%s.json.gz" % s; A = assets(t) or set()
    if "rec_%s.csv.gz" % s in A: return False
    if o in A: O = json.loads(fetch(t, o))["reports"]
    else:
        O = observe(d); cov = {k: len({datetime.datetime.fromtimestamp(m["obsTime"], datetime.timezone.utc).hour for m in v}) for k, v in O.items()}; print(s, "hours with reports", cov)
        if min(cov.values()) < 23 and utc() < d + H(48): raise RuntimeError("observations of %s not complete yet: %s" % (s, cov))
        put(t, o, pack(dict(schema=1, day=s, source="NOAA/NWS Aviation Weather Center", fetched_utc=iso(utc()), hours_with_reports=cov, reports=O)))
    R = records(d, list(stored(d)), O); print(s, len(R), "records"); put(t, "rec_%s.csv.gz" % s, table(R)); return True
def report(site):
    R = []; D = []; now = utc()
    for t in months(now):
        for n in sorted(assets(t) or []):
            if n.startswith("rec_") and now - datetime.datetime.strptime(n[4:14], "%Y-%m-%d") <= datetime.timedelta(days=32): R += list(csv.DictReader(io.StringIO(fetch(t, n).decode()))); D.append(n[4:14])
    X = dict(schema="sierra-hotel/aviation-validation", schema_version="1.0.0", updated_utc=iso(now), days=D, phase="initial technical and meteorological validation; not proof of operational accuracy", packing="all IFS forecasts here are from after ECMWF's packing change of 20 October 2026 (temperatures in 0.25 K steps)" if not any(x["packing"] == "before" for x in R) else "mixed, see records",
      reading=["hours_after_publication counts from the time the feed put the forecast online, not from the model run", "origin issued: stored when published. origin backfill: the same public files, fetched later; publication time estimated", "METAR temperatures are whole degrees and winds whole knots: about 0.3 K and 0.15 m/s of every mean absolute error are rounding", "Gusts are in a METAR only when they clearly exceed the mean wind; compared where reported, and IFS only for the last hour before each step", "Visibility of 10 km or more counts as 10 km", "Fog is FG or FZFG in any report of the hour; patches, shallow and partial fog do not count", "Precipitation: any report of the period with precipitation; forecast yes from 0.3 mm (IFS, 3 h) and 0.1 mm (MOSMIX, 1 h)", "Overlapping forecasts of the same hours are not independent cases"],
      by_lead_time=summary(R), by_airport=[dict(icao=a["icao"], results=[x for x in summary([y for y in R if y["icao"] == a["icao"] and float(y["after_publication_h"]) <= 24])]) for a in PT.airports()] if R else [], records=["https://github.com/%s/releases/tag/%s" % (REPO, t) for t in months(now) if assets(t)])
    json.dump(X, open(os.path.join(site, "v1", "validation.json"), "w"), indent=1); return X
LIGHT = [("sfc", p, None) for p in ("2t", "2d", "10u", "10v", "10fg", "tp", "sf")]
def light(run):
    """surface values only, same points and rounding as the feed"""
    import mirror as MI, run_pipeline as RP, eccodes as ec, numpy as np
    from concurrent.futures import ThreadPoolExecutor
    S = list(range(0, PT.LAST + 1, 3)); r = F.r
    def one(s):
        W = [w for w in LIGHT if s or w[1] not in ("10fg", "tp", "sf")]; o = {}
        for w, m in zip(W, MI.messages(run, s, W)):
            h = ec.codes_new_from_message(m); RP.check_message(h, run, s); k = int(round(((ec.codes_get(h, "longitudeOfFirstGridPointInDegrees") + 180) % 360) / .25))
            if w[1] == "10fg" and ec.codes_get(h, "stepRange") != "%d-%d" % (s - 1, s): raise ValueError("gust period changed")
            o.update(PT.pick({w[1]: (None, np.roll(ec.codes_get_values(h).reshape(721, 1440), k, axis=1))})); ec.codes_release(h)
        return o
    with ThreadPoolExecutor(8) as X: V = list(X.map(one, S))
    out = {}
    for n, a in enumerate(PT.airports()):
        g = lambda i, k: V[i].get(k, [None] * 99)[n]; ac = lambda k: [None] + [r(max(0, g(i, k) - (g(i - 1, k) or 0)) * 1000, 2) for i in range(1, len(S))]; sp = [math.hypot(g(i, "10u"), g(i, "10v")) for i in range(len(S))]
        out[a["icao"]] = dict(run_utc=iso(run), time_utc=[iso(run + H(s)) for s in S], data=dict(temperature_2m=[r(g(i, "2t") - 273.15) for i in range(len(S))], dew_point_2m=[r(g(i, "2d") - 273.15) for i in range(len(S))], wind_speed_10m=[r(x) for x in sp], wind_direction_10m=[r(math.degrees(math.atan2(-g(i, "10u"), -g(i, "10v"))) % 360, 0) % 360 if sp[i] >= .5 else None for i in range(len(S))], wind_gust_10m=[r(g(i, "10fg")) for i in range(len(S))], precipitation=ac("tp"), snowfall_water=ac("sf")))
    return out
def backfill(work, days=8):
    """IFS files stay in ECMWF's public archive, MOSMIX-L files about two days: same files, fetched later"""
    end = F.latest(); run = end - H(12)
    while run >= end - H(24 * days):
        n = "fc_ifs_%s_backfill.json.gz" % run.strftime("%Y%m%d%H")
        if n not in (assets(tag(run)) or set()): D = light(run); put(tag(run), n, pack(dict(schema=1, source="ecmwf_ifs", origin="backfill", published_utc=iso(run + H(8)), published_note="estimated: run time + 8 h", airports=D)))
        run -= H(12)
    L = {}
    for a in PT.airports():
        sid = a["mosmix"]["id"]; p = F.web(F.DWD.rsplit("/", 1)[0] % sid + "/")[0].decode()
        for x in sorted(set(re.findall(r"MOSMIX_L_(\d{10})_%s\.kmz" % sid, p)))[:-1]: L.setdefault(x, {})[a["icao"]] = F.mosmix(F.kmz(F.web(F.DWD % (sid, x, sid))[0]), sid)
    for x, v in L.items():
        t = datetime.datetime.strptime(x, "%Y%m%d%H"); n = "fc_mosmix_%s_backfill.json.gz" % x
        if len(v) == len(PT.airports()) and n not in (assets(tag(t)) or set()): put(tag(t), n, pack(dict(schema=1, source="dwd_mosmix", origin="backfill", published_utc=iso(t + H(1.5)), published_note="estimated: issue time + 1.5 h", airports=v)))
if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2]
    if c == "keep": keep(a)
    elif c == "backfill": backfill(a)
    elif c == "report": report(a)
    elif c == "day":
        today = utc().replace(hour=0, minute=0, second=0); W = [datetime.datetime.strptime(sys.argv[3], "%Y-%m-%d")] if len(sys.argv) > 3 else [today - H(24 * k) for k in range(7, 0, -1)]; done = []
        first = datetime.datetime.strptime(os.environ.get("VERIFY_FIRST", "2026-12-26"), "%Y-%m-%d")
        for d in W:
            if d < first or utc() < d + H(26): continue
            try: done.append(day(a, d))
            except Exception as e: print("::warning::verification %s: %s" % (d.date(), str(e)[:300]))
        if any(done) or not os.path.exists(os.path.join(a, "v1", "validation.json")):
            X = report(a); print("summary:", X["days"])
            if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write("changed=true\n")
