#!/usr/bin/env python3
"""Aviation Feed: one small JSON file per airport from ECMWF IFS, DWD MOSMIX-L and the Sierra Hotel fronts. Weather only, no operational verdicts.

  python3 aviation/feed.py check SITE            anything new? (standard library only; writes ifs=, mosmix=, need= for GitHub)
  python3 aviation/feed.py build SITE WORK       builds SITE/v1 anew from what is new plus what is still valid there

Sources never mix: each has its own block with run, times, units and expiry. What cannot be had is null, never filled from the other source.
Raw GRIB and KMZ files stay in memory. Nothing here is read by the front feed."""
import sys, os, json, io, re, math, time, zipfile, datetime, urllib.request, urllib.error, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT, HERE]
import points as PT
VERSION = "1.0.0"; REPO = os.environ.get("GITHUB_REPOSITORY", "jencePower/sierra-synoptic-worker"); BRANCH = os.environ.get("AVIATION_BRANCH", "aviation-feed")
RAW = "https://raw.githubusercontent.com/%s/" % REPO; BASE = RAW + BRANCH + "/v1/"; FRONTS = RAW + "gh-pages/ifs/"
DWD = "https://opendata.dwd.de/weather/local_forecasts/mos/MOSMIX_L/single_stations/%s/kml/MOSMIX_L_%s_%s.kmz"
UA = {"User-Agent": "sierra-hotel-aviation-feed (github.com/%s)" % REPO}; HOURS = 72
STALE = dict(ifs=22, mosmix=10)      # hours after run / issue time. Normal: IFS 8-20 h, MOSMIX 1.5-8 h
utc = lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ"); rd = lambda s: datetime.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S") if len(s) > 17 else datetime.datetime.strptime(s[:16], "%Y-%m-%dT%H:%M")
H = lambda n: datetime.timedelta(hours=n)
def web(u, method="GET", tries=3, head=None):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=dict(UA, **(head or {})), method=method), timeout=60) as r: return r.read(), dict(r.headers)
        except Exception as e:
            if a == tries - 1 or getattr(e, "code", 0) == 404: raise
            time.sleep(4 * (a + 1))
def r(x, n=1):
    if x is None or not math.isfinite(x): return None
    y = round(float(x), n); return 0.0 if y == 0 and n else (int(y) if n == 0 else y)

# ---------- variables: our name, unit, meaning of the time stamp, digits, text ----------
I = "instant"; A3 = "sum over the 3 h ending at the time stamp"; G1 = "maximum over the 1 h ending at the time stamp (NOT over the 3 h between steps)"
IFS = [("temperature_2m", "degC", I, "Air temperature at 2 m"), ("dew_point_2m", "degC", I, "Dew point at 2 m"), ("skin_temperature", "degC", I, "Temperature of the model's surface (average of the grid box, not a runway or aircraft surface)"),
  ("wind_speed_10m", "m/s", I, "Mean wind speed at 10 m"), ("wind_direction_10m", "deg", I, "Direction the wind comes from, true north; null when calm"), ("wind_gust_10m", "m/s", G1, "Maximum gust at 10 m"),
  ("pressure_msl", "hPa", I, "Mean sea level pressure"), ("pressure_surface", "hPa", I, "Pressure at model ground height"),
  ("precipitation", "mm", A3, "Total precipitation as water"), ("precipitation_convective", "mm", A3, "Convective part of the precipitation"), ("snowfall_water", "mm", A3, "Snowfall as melted water"),
  ("precipitation_type", "code", I, "0 none, 1 rain, 3 freezing rain, 5 snow, 6 wet snow, 7 rain and snow, 8 ice pellets, 12 freezing drizzle; the model may give a type with a negligible amount"),
  ("snow_depth_water", "mm", I, "Snow on the ground as melted water"), ("cloud_cover", "%", I, "Total cloud cover"), ("cloud_cover_low", "%", I, "Low cloud cover (model definition, no height given)"), ("cape", "J/kg", I, "CAPE of the most unstable parcel")]
LEV = [("temperature", "degC", "Temperature"), ("specific_humidity", "g/kg", "Specific humidity"), ("wind_speed", "m/s", "Wind speed"), ("wind_direction", "deg", "Wind direction, true north"), ("geopotential_height", "m", "Height of the level above sea level"), ("vertical_velocity", "Pa/s", "Vertical motion; negative is upward")]
E1 = "value for the 1 h ending at the time stamp"
MOS = [("TTT", "temperature_2m", "degC", I, 1, "Air temperature at 2 m"), ("E_TTT", "temperature_2m_error", "K", I, 1, "Expected error of temperature_2m, stated by DWD"), ("Td", "dew_point_2m", "degC", I, 1, "Dew point at 2 m"), ("E_Td", "dew_point_2m_error", "K", I, 1, "Expected error of dew_point_2m, stated by DWD"),
  ("T5cm", "temperature_5cm", "degC", I, 1, "Air temperature 5 cm above ground (German stations only)"), ("FF", "wind_speed_10m", "m/s", I, 1, "Mean wind speed"), ("E_FF", "wind_speed_10m_error", "m/s", I, 1, "Expected error of wind_speed_10m, stated by DWD"), ("DD", "wind_direction_10m", "deg", I, 0, "Direction the wind comes from, true north"),
  ("FX1", "wind_gust_10m", "m/s", "maximum over the 1 h ending at the time stamp", 1, "Maximum gust"), ("PPPP", "pressure_msl", "hPa", I, 1, "Pressure reduced to sea level"),
  ("VV", "visibility", "m", I, 0, "Horizontal visibility (not runway visual range)"), ("VV10", "probability_visibility_below_1000m", "%", E1, 0, "Probability of visibility below 1,000 m"), ("wwM", "probability_fog", "%", E1, 0, "Probability of fog"),
  ("N", "cloud_cover", "%", I, 0, "Total cloud cover"), ("Nl", "cloud_cover_low", "%", I, 0, "Cloud cover below 2 km"), ("N05", "cloud_cover_below_500ft", "%", I, 0, "Cloud cover below 500 ft"), ("ww", "weather_code", "code", E1, 0, "DWD significant weather, WMO table 4677"),
  ("RR1c", "precipitation", "mm", "sum over the 1 h ending at the time stamp", 1, "Total precipitation as water"), ("RRS1c", "snowfall_water", "mm", "sum over the 1 h ending at the time stamp", 1, "Snowfall as melted water"),
  ("wwP", "probability_precipitation", "%", E1, 0, "Probability of precipitation"), ("wwS", "probability_solid_precipitation", "%", E1, 0, "Probability of solid precipitation"), ("wwF", "probability_freezing_rain", "%", E1, 0, "Probability of freezing rain"), ("wwZ", "probability_drizzle", "%", E1, 0, "Probability of drizzle"),
  ("wwC", "probability_convective_precipitation", "%", E1, 0, "Probability of convective precipitation"), ("wwT", "probability_thunderstorm", "%", E1, 0, "Probability of thunderstorms (empty at all five airports when last checked)")]
EXTRA = [("sfc", p, None) for p in ("10fg", "tp", "cp", "sf", "ptype", "skt", "lcc", "tcc", "mucape", "sd")] + [("pl", "t", 1000), ("pl", "q", 1000)]
ACC = {"tp", "cp", "sf"}

# ---------- IFS ----------
def points(work, run):
    """airport values the front build left behind, by step; {} when there are none (then they are downloaded here)"""
    P = {}; d = os.path.join(work, "points"); ic = [a["icao"] for a in PT.airports()]
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            q = json.load(open(os.path.join(d, f)))
            if q["run"] == run.strftime("%Y%m%d%H") and q["icao"] == ic: P[q["step"]] = q["v"]
    return P
def ifs_step(run, s, have):
    import mirror as MI, run_pipeline as RP, eccodes as ec, numpy as np
    key = lambda w: w[1] + (str(w[2]) if w[2] else ""); base = RP.W850 + RP.WSFC + RP.WLEV; out = dict(have or {})
    want = [w for w in base if key(w) not in out] + [w for w in EXTRA if s or w[1] not in ACC | {"10fg"}]; ms = MI.messages(run, s, want); st = {}
    for w, m in zip(want, ms):
        h = ec.codes_new_from_message(m)
        try:
            c = RP.check_message(h, run, s)
            if (c["p"], c["lv"]) != (w[1], w[2]): raise ValueError("wanted %s, got %s" % (w, c))
            if w[1] == "10fg" and ec.codes_get(h, "stepRange") != "%d-%d" % (s - 1, s): raise ValueError("gust period changed: " + ec.codes_get(h, "stepRange"))
            a = ec.codes_get_values(h).reshape(721, 1440); k = int(round(((ec.codes_get(h, "longitudeOfFirstGridPointInDegrees") + 180) % 360) / .25))
            if ec.codes_get(h, "latitudeOfFirstGridPointInDegrees") != 90 or ec.codes_get(h, "jScansPositively") or ec.codes_get(h, "bitmapPresent"): raise ValueError("unexpected grid layout")
            out.update(PT.pick({key(w): (None, np.roll(a, k, axis=1))})); st[key(w)] = 2. ** ec.codes_get(h, "binaryScaleFactor") / 10 ** ec.codes_get(h, "decimalScaleFactor")
        finally: ec.codes_release(h)
    return s, out, sum(map(len, ms)), st
def ifs(run, work):
    P = points(work, run); S = list(range(0, PT.LAST + 1, 3)); V = {}; nb = 0; step = {}; reused = sum(s in P for s in S)
    with ThreadPoolExecutor(6) as X:
        for s, v, b, st in X.map(lambda s: ifs_step(run, s, P.get(s)), S): V[s] = v; nb += b; step.update(st)
    wind = lambda u, v: (r(math.hypot(u, v)), r(math.degrees(math.atan2(-u, -v)) % 360, 0) % 360 if math.hypot(u, v) >= .5 else None); out = {}
    for n, a in enumerate(PT.airports()):
        g = lambda s, k: V[s].get(k, [None] * 99)[n]; D = {x[0]: [] for x in IFS}; L = {str(l): {x[0]: [] for x in LEV} for l in (1000, 925, 850, 700)}
        for i, s in enumerate(S):
            acc = lambda k: None if not s else r(max(0, g(s, k) - (g(s - 3, k) or 0)) * 1000, 2); w = wind(g(s, "10u"), g(s, "10v")); c = lambda k: r(g(s, k) - 273.15)
            row = dict(temperature_2m=c("2t"), dew_point_2m=c("2d"), skin_temperature=c("skt"), wind_speed_10m=w[0], wind_direction_10m=w[1], wind_gust_10m=r(g(s, "10fg")), pressure_msl=r(g(s, "msl") / 100), pressure_surface=r(g(s, "sp") / 100), precipitation=acc("tp"), precipitation_convective=acc("cp"), snowfall_water=acc("sf"),
                precipitation_type=r(g(s, "ptype"), 0), snow_depth_water=r(g(s, "sd") * 1000, 0), cloud_cover=r(g(s, "tcc") * 100, 0), cloud_cover_low=r(g(s, "lcc") * 100, 0), cape=r(g(s, "mucape"), 0))
            for k in D: D[k].append(row[k])
            for l in L:
                above = g(s, "sp") >= int(l) * 100; has = lambda k: above and g(s, k + l) is not None; u = wind(g(s, "u" + l), g(s, "v" + l)) if has("u") else (None, None)
                q = dict(temperature=r(g(s, "t" + l) - 273.15) if has("t") else None, specific_humidity=r(max(0, g(s, "q" + l)) * 1000, 2) if has("q") else None, wind_speed=u[0], wind_direction=u[1], geopotential_height=r(g(s, "gh" + l), 0) if has("gh") else None, vertical_velocity=r(g(s, "w" + l), 3) if has("w") else None)
                for k in q: L[l][k].append(q[k])
        for k in ("wind_speed", "wind_direction", "geopotential_height", "vertical_velocity"): L["1000"].pop(k)     # not downloaded
        out[a["icao"]] = dict(run_utc=iso(run), time_utc=[iso(run + H(s)) for s in S], step_h=S, data=D, levels_hPa=L)
    print("IFS", run, "| %d of %d steps from the front build | downloaded here %.1f MB" % (reused, len(S), nb / 1e6)); return out, dict(downloaded_mb=round(nb / 1e6, 1), steps_reused=reused, steps=len(S), stored_step={k: float("%.3g" % v) for k, v in sorted(step.items())})

# ---------- MOSMIX-L ----------
def kmz(b):
    z = zipfile.ZipFile(io.BytesIO(b)); return z.read(z.namelist()[0]).decode("latin-1")
def mosmix(t, sid):
    """text of one KML file -> block"""
    if not re.search(r"<kml:name>\s*%s\s*<" % sid, t): raise ValueError("another station than " + sid)
    issue = rd(re.search(r"IssueTime>([^<]+)", t)[1]); T = [rd(x) for x in re.findall(r"<dwd:TimeStep>([^<]+)", t)]; E = {n: v.split() for n, v in re.findall(r'elementName="([^"]+)">\s*<dwd:value>([^<]*)', t)}
    keep = [i for i, x in enumerate(T) if x <= issue + H(HOURS + 6)]; D = {}
    if len(keep) < 48 or any(T[i + 1] - T[i] != H(1) for i in keep[:-1]): raise ValueError("unexpected time steps")
    for el, name, unit, _, nd, _ in MOS:
        v = E.get(el) or ["-"] * len(T)
        if len(v) != len(T): raise ValueError("%s has %d values for %d times" % (el, len(v), len(T)))
        f = (lambda x: x - 273.15) if unit == "degC" else (lambda x: x / 100) if unit == "hPa" else (lambda x: x); D[name] = [None if v[i] == "-" else r(f(float(v[i])), nd) for i in keep]
    return dict(issued_utc=iso(issue), based_on=[dict(model=n, run_utc=iso(rd(x))) for n, x in re.findall(r'dwd:Model dwd:name="([^"]+)" dwd:referenceTime="([^"]+)"', t)], time_utc=[iso(T[i]) for i in keep], data=D)

# ---------- fronts ----------
def fronts(run):
    """FUSION fronts of the same run from the published feed (Europe): what lies near each airport, and which fronts move across it"""
    rid = run.strftime("%Y%m%d%H"); F = json.loads(web(FRONTS + rid + "/EU_fronts.json")[0])
    if rd(F["run"]) != run or not F.get("complete"): raise ValueError("fronts of another run")
    N = dict(c="cold", w="warm", o="occluded", s="stationary", u="unclassified"); out = {}
    for a in PT.airports():
        la, lo = a["lat"], a["lon"]; cs = math.cos(math.radians(la)); T, near, tr = [], [], []
        for S in F["steps"]:
            if S["h"] > PT.LAST: continue
            T.append(iso(rd(S["valid"]))); q = []; W = {}
            if S.get("missing"): near.append(None); tr.append(None); continue
            for l in S["lines"]:
                P = [((p[0] - lo) * 111.2 * cs, (p[1] - la) * 111.2) for p in l["pts"]]; b = None; n = len(P)
                for i in range(1, n):
                    (x0, y0), (x1, y1) = P[i - 1], P[i]; dx, dy = x1 - x0, y1 - y0; u = max(0, min(1, -(x0 * dx + y0 * dy) / (dx * dx + dy * dy or 1))); x, y = x0 + u * dx, y0 + u * dy; d = math.hypot(x, y)
                    if b is None or d < b[0]: b = (d, x, y, i - 1 if u < .5 else i)
                if b is None: continue
                d, x, y, k = b; s = -1 if l.get("f2") and l["f2"][k] == "1" else 1; wx, wy = l["pts"][k][2] * s, l["pts"][k][3] * s      # towards the warm side
                c = (-x * wx - y * wy) / (d or 1); side = None if d > 1 and abs(c) < .5 else "warm" if c >= 0 else "cold"                    # beyond the end of a front there is no side
                e = dict(front_id=l.get("tid"), type=N.get((l.get("t2") or l["ty"])[k]), distance_km=r(d, 0), bearing_deg=r(math.degrees(math.atan2(x, y)) % 360, 0) % 360, airport_side=side, length_km=r(sum(math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) for i in range(1, n)), 0),
                    temperature_contrast_K=r(l.get("c")), persistence_pct=l.get("per"), moved_km_3h=l.get("move")); W[l.get("tid")] = (d if c >= 0 else -d, side, e)
                if d <= 500: q.append(e)
            near.append(sorted(q, key=lambda e: e["distance_km"])[:3]); tr.append(W)
        pas = []
        for i in range(1, len(T)):
            A, B = tr[i - 1], tr[i]
            if not A or not B: continue
            for t in A:
                if t is None or t not in B: continue
                (da, sa, ea), (db, sb, eb) = A[t], B[t]
                if sa and sb and sa != sb and abs(da) <= 300 and abs(db) <= 300:
                    f = abs(da) / (abs(da) + abs(db) or 1); e = ea if abs(da) < abs(db) else eb; t0 = rd(T[i - 1]); ty = e["type"]
                    pas.append(dict(front_id=t, type=ty, between_utc=[T[i - 1], T[i]], estimate_utc=iso(t0 + datetime.timedelta(minutes=round(180 * f / 30) * 30)), airport_moves_to=sb + "_side", fits_type={"cold": sb == "cold", "warm": sb == "warm"}.get(ty), temperature_contrast_K=e["temperature_contrast_K"], persistence_pct=e["persistence_pct"]))
        out[a["icao"]] = dict(run_utc=iso(run), time_utc=T, nearby=near, passages=pas)
    return out, F.get("version")

# ---------- publication ----------
CREDIT = [dict(source="ecmwf_ifs", licence="CC BY 4.0", licence_url="https://creativecommons.org/licenses/by/4.0/", text="Contains modified ECMWF open data (IFS), (c) ECMWF, CC BY 4.0"), dict(source="dwd_mosmix", licence="CC BY 4.0", licence_url="https://creativecommons.org/licenses/by/4.0/", text="Source: Deutscher Wetterdienst (MOSMIX-L), data extracted and converted"), dict(source="sierra_fronts", licence="CC BY 4.0 (derived from ECMWF open data)", licence_url="https://creativecommons.org/licenses/by/4.0/", text="Fronts: Sierra Hotel, derived from ECMWF open data")]
NOTE = "Weather data for information only. Not an official aviation weather product and not for flight planning or operational decisions."
META = dict(
  ecmwf_ifs=dict(name="ECMWF IFS high-resolution forecast, open data", kind="model grid point", grid="0.25 deg (about 28 km north-south); nearest mostly-land point, not interpolated, no height correction", time_step_h=3, updates="runs 00 and 12 UTC, online about 7 h 50 min after the run time", stale_after_h=STALE["ifs"],
    limits=["No visibility, cloud base, runway state or lightning in this source", "Since 20 October 2026 ECMWF stores temperatures in steps of 0.25 K: differences below 0.5 K (also temperature minus dew point) mean nothing", "Gusts cover only the last hour before each time stamp: two of every three hours are not covered", "Precipitation is stored in steps of up to 0.25 mm since the run start: 3 h amounts below about 0.3 mm are uncertain, snow on the ground comes in steps of 4 mm water", "The 1000 hPa level is null whenever surface pressure is below 1000 hPa"]),
  dwd_mosmix=dict(name="DWD MOSMIX-L station forecast", kind="statistical forecast for one weather station, built from ICON and ECMWF IFS", grid="station", time_step_h=1, updates="issued 03, 09, 15, 21 UTC, online about 1 h 20 min later", stale_after_h=STALE["mosmix"],
    limits=["Not independent of ecmwf_ifs: that model is one of its two inputs", "Visibility is not runway visual range; there is no cloud base", "probability_thunderstorm is empty at all five airports, temperature_5cm outside Germany"]),
  sierra_fronts=dict(name="Sierra Hotel fronts (FUSION-0.1, FTYPE-0.1, FTRACK-0.1)", kind="experimental objective fronts near 850-925 hPa, from the same IFS run", grid="0.5 deg analysis", time_step_h=3, updates="with ecmwf_ifs", stale_after_h=STALE["ifs"],
    limits=["Experimental. The European type model cannot say stationary; unclear fronts are unclassified", "Compared with DWD charts of 1 January 2027, 45 to 64 % agree within 100 km and 67 to 75 % within 250 km (CSI)", "Passage times have not been checked against observations and can move by several hours from one run to the next; a front can lose its identity between two steps, then no passage is reported", "front_id is valid within one run only"]))
def units():
    return dict(ecmwf_ifs={**{n: dict(unit=u, time=t, text=x) for n, u, t, x in IFS}, "levels_hPa": {n: dict(unit=u, time=I, text=x) for n, u, x in LEV}}, dwd_mosmix={n: dict(unit=u, time=t, text=x, dwd_element=e) for e, n, u, t, _, x in MOS},
      sierra_fronts=dict(distance_km=dict(unit="km", text="Shortest distance from the airport"), bearing_deg=dict(unit="deg", text="Direction from the airport to the nearest part of the front"), airport_side=dict(unit="text", text="Air mass the airport lies in: warm or cold; null beyond the end of a front"), temperature_contrast_K=dict(unit="K", text="Thermal contrast across the front over 500 km, weighted from 925, 850 and 700 hPa; below 3 K the type is often wrong"), persistence_pct=dict(unit="%", text="Share of the front found again 3 h before and 3 h after; above 50 both ways is the better half"), moved_km_3h=dict(unit="km", text="Movement in the last 3 h; positive towards the warm side"), fits_type=dict(unit="boolean", text="Cold front with change to the cold side, or warm front to the warm side; null for occluded and stationary"), estimate_utc=dict(unit="time", text="Straight-line estimate between two 3 h steps, rounded to 30 min")))
def state(src, b, now):
    if not b: return dict(status="unavailable", reason="no data could be obtained")
    t = rd(b["run_utc"] if "run_utc" in b else b["issued_utc"]); s = t + H(STALE["ifs" if src != "dwd_mosmix" else "mosmix"]); return dict(status="stale" if now > s else "ok", stale_after_utc=iso(s), valid_until_utc=b["time_utc"][-1])
def strip(b): return None if not b else {k: v for k, v in b.items() if k not in ("status", "stale_after_utc", "valid_until_utc", "reason", "missing", "station", "grid_point", "version")} or None
def block(src, b, a, now, ver=None):
    o = state(src, b, now)
    if b: o.update(b); o["missing"] = sorted(k for k, v in b.get("data", {}).items() if all(x is None for x in v))
    if src == "ecmwf_ifs": o["grid_point"] = a["grid"]
    if src == "dwd_mosmix": o["station"] = a["mosmix"]
    if src == "sierra_fronts" and ver: o["version"] = ver
    return o
def made_by():
    """fingerprint of programs, schemas and guide: a change publishes again, without new downloads of IFS"""
    import hashlib
    q = hashlib.sha256(); [q.update(f.encode() + open(os.path.join(HERE, f), "rb").read()) for f in sorted(os.listdir(HERE)) if f in ("feed.py", "points.py", "airports.json", "README.md", "airport.schema.json", "index.schema.json")]; return q.hexdigest()[:16]
def latest():
    """run of the published front feed"""
    return rd(json.loads(web(FRONTS + "latest.json?t=%d" % time.time())[0])["run"])
def now_on(site):
    p = os.path.join(site, "v1", "index.json"); return json.load(open(p)) if os.path.exists(p) else None
def old(site, icao):
    try: d = json.load(open(os.path.join(site, "v1", "airports", icao + ".json"))); return {k: (strip(v) if v.get("status") != "unavailable" else None) for k, v in d["sources"].items()}, (d["sources"]["sierra_fronts"] or {}).get("version")
    except Exception: return {}, None
def check(site):
    X = now_on(site); S = (X or {}).get("sources", {}); need = dict(ifs=False, mosmix=False, programs=bool(X) and X.get("made_by") != made_by())
    try: need["ifs"] = not X or X.get("feed_version") != VERSION or S["ecmwf_ifs"].get("run_utc") != iso(latest())
    except Exception as e: print("::warning::front feed not readable:", e)
    for a in PT.airports():
        try:
            m = web(DWD % (a["mosmix"]["id"], "LATEST", a["mosmix"]["id"]), "HEAD")[1]; lm = m.get("Last-Modified") or m.get("last-modified")
            if (S.get("dwd_mosmix", {}).get("file_times") or {}).get(a["icao"]) != lm: need["mosmix"] = True
        except Exception as e: print("::warning::MOSMIX %s: %s" % (a["icao"], e))
    print(need); return need
def build(site, work):
    now = utc(); X = now_on(site); A = PT.airports(); O = {a["icao"]: old(site, a["icao"]) for a in A}; warn = []; run = None; new = {}; ver = None; stats = (X or {}).get("cost", {}); ft = dict(((X or {}).get("sources", {}).get("dwd_mosmix") or {}).get("file_times") or {}); raw = {}
    try:
        run = latest(); have = [(O[a["icao"]][0].get("ecmwf_ifs") or {}).get("run_utc") for a in A]
        if any(h != iso(run) for h in have) or not X or X.get("feed_version") != VERSION: new["ecmwf_ifs"], c = ifs(run, work); stats = dict(stats, ifs=c)
    except Exception as e: warn.append("IFS: %s" % e)
    try:
        hv = [(O[a["icao"]][0].get("sierra_fronts") or {}).get("run_utc") for a in A]
        if run and (any(h != iso(run) for h in hv) or not X or X.get("feed_version") != VERSION): new["sierra_fronts"], ver = fronts(run)
    except Exception as e: warn.append("fronts: %s" % e)
    M = {}; mb = 0
    for a in A:
        try: b, h = web(DWD % (a["mosmix"]["id"], "LATEST", a["mosmix"]["id"])); M[a["icao"]] = mosmix(kmz(b), a["mosmix"]["id"]); mb += len(b); ft[a["icao"]] = h.get("Last-Modified") or h.get("last-modified")
        except Exception as e: warn.append("MOSMIX %s: %s" % (a["icao"], e))
    if M: new["dwd_mosmix"] = M; stats = dict(stats, mosmix=dict(downloaded_mb=round(mb / 1e6, 3), stations=len(M)))
    out = os.path.join(site, "v1"); tmp = out + ".new"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp + "/airports"); os.makedirs(tmp + "/schema"); idx = []; srcs = {}
    for a in A:
        o, ov = O[a["icao"]]; B = {s: block(s, new.get(s, {}).get(a["icao"]) or o.get(s), a, now, ver or ov) for s in ("ecmwf_ifs", "dwd_mosmix", "sierra_fronts")}
        d = dict(schema="sierra-hotel/aviation-airport", schema_version=VERSION, airport={k: a[k] for k in ("icao", "iata", "name", "lat", "lon", "elevation_m")}, published_utc=iso(now), sources=B, units=units(), attribution=CREDIT, notice=NOTE)
        json.dump(d, open(tmp + "/airports/%s.json" % a["icao"], "w"), separators=(",", ":"), ensure_ascii=False)
        idx.append(dict(icao=a["icao"], iata=a["iata"], name=a["name"], lat=a["lat"], lon=a["lon"], file="airports/%s.json" % a["icao"], url=BASE + "airports/%s.json" % a["icao"], bytes=os.path.getsize(tmp + "/airports/%s.json" % a["icao"]), sources={s: {k: b.get(k) for k in ("status", "run_utc", "issued_utc", "stale_after_utc", "valid_until_utc") if b.get(k)} for s, b in B.items()}))
        for s, b in B.items():
            e = srcs.setdefault(s, dict(META[s])); t = b.get("run_utc") or b.get("issued_utc"); k = "issued_utc" if s == "dwd_mosmix" else "run_utc"
            if t and t < e.get(k, "9"): e.update({k: t, "stale_after_utc": b["stale_after_utc"], "valid_until_utc": b["valid_until_utc"]})      # the oldest airport counts
            e["status"] = b["status"] if e.get("status") in (None, "ok") else e["status"]
    srcs["dwd_mosmix"]["file_times"] = ft
    json.dump(dict(schema="sierra-hotel/aviation-index", feed_version=VERSION, schema_version=VERSION, published_utc=iso(now), airports=idx, sources=srcs, schemas=dict(index="schema/index.schema.json", airport="schema/airport.schema.json"), documentation="README.md", validation="validation.json", units=units(), attribution=CREDIT, notice=NOTE, warnings=warn, cost=stats, made_by=made_by()), open(tmp + "/index.json", "w"), indent=1, ensure_ascii=False)
    for f in ("index", "airport"): shutil.copy(HERE + "/%s.schema.json" % f, tmp + "/schema/")
    shutil.copy(HERE + "/README.md", tmp)
    if os.path.exists(out + "/validation.json"): shutil.copy(out + "/validation.json", tmp)
    if not any(b["sources"][s]["status"] != "unavailable" for b in idx for s in b["sources"]): raise SystemExit("no source at all: nothing published")
    validate(tmp); bak = out + ".old"; shutil.rmtree(bak, ignore_errors=True)
    if os.path.exists(out): os.replace(out, bak)
    os.replace(tmp, out); shutil.rmtree(bak, ignore_errors=True)
    for w in warn: print("::warning::" + w.replace("\n", " ")[:400])
    print("feed", iso(now), {s: (e.get("run_utc") or e.get("issued_utc"), e["status"]) for s, e in srcs.items()}, "| bytes", [x["bytes"] for x in idx]); return list(new)
def validate(d):
    """against the published schemas, then what a schema cannot say: lengths, order, ranges"""
    import jsonschema
    J = lambda f: json.load(open(os.path.join(d, f), encoding="utf8")); jsonschema.Draft202012Validator(J("schema/index.schema.json")).validate(J("index.json")); S = jsonschema.Draft202012Validator(J("schema/airport.schema.json"))
    R = {"degC": (-60, 55), "K": (0, 30), "m/s": (0, 90), "deg": (0, 360), "hPa": (850, 1090), "%": (0, 100), "m": (0, 100000), "mm": (0, 5000), "J/kg": (0, 12000), "code": (0, 99)}
    for a in PT.airports():
        D = J("airports/%s.json" % a["icao"]); S.validate(D); assert D["airport"]["icao"] == a["icao"]
        for s, b in D["sources"].items():
            if b["status"] == "unavailable": continue
            T = [rd(t) for t in b["time_utc"]]; st = META[s]["time_step_h"]; assert all(y - x == H(st) for x, y in zip(T, T[1:])), (a["icao"], s, "times")
            for k, v in list(b.get("data", {}).items()) + [(l + k, v) for l, q in b.get("levels_hPa", {}).items() for k, v in q.items()] + [(k, b[k]) for k in ("nearby",) if k in b]:
                assert len(v) == len(T), (a["icao"], s, k, len(v), len(T))
            for k, v in b.get("data", {}).items():
                lo, hi = R[D["units"][s][k]["unit"]]; assert all(x is None or lo <= x <= hi for x in v), (a["icao"], s, k, "range")
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check":
        n = check(sys.argv[2])
        if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write("need=%s\nifs=%s\nmosmix=%s\n" % tuple(str(x).lower() for x in (any(n.values()), n["ifs"], n["mosmix"])))
    elif c == "build":
        n = build(sys.argv[2], sys.argv[3])
        if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write("built=true\n")
    elif c == "validate": validate(sys.argv[2]); print("valid")
