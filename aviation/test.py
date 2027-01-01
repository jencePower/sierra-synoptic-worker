#!/usr/bin/env python3
"""Offline tests of the Aviation Feed: front passages, MOSMIX reading, missing and stale data, no hindsight."""
import sys, os, json, datetime, tempfile, shutil, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import feed as F, verify as V, points as PT
from feed import iso, H
n = 0
def ok(c, t):
    global n; n += 1; print(("ok   " if c else "FAIL ") + t)
    if not c: sys.exit(1)
run = datetime.datetime(2027, 1, 1, 12); A = PT.airports(); ham = next(a for a in A if a["icao"] == "EDDH")
# a cold front east-west, moving south with 20 km/h; warm air (normal) to the south; 130 km north of Hamburg at the start -> there after 6.5 h
def ff(flip=False, typ="c", v=20):
    S = []
    for h in range(0, 75, 3):
        la = ham["lat"] + (130 - v * h) / 111.2; sg = 1 if flip else -1
        S.append(dict(h=h, valid=(run + H(h)).strftime("%Y-%m-%dT%H:%MZ"), types=True, lines=[dict(id=0, tid=7, pts=[[lo, la, 0, sg, 1] for lo in range(4, 17)], ty=typ * 13, t2=typ * 13, f2=("1" if flip else "0") * 13, c=5.0, per=[90, 90], move=60)]))
    return dict(run="2027-01-01T12:00Z", complete=True, version={}, steps=S)
def fr(x): keep = F.web; F.web = lambda *a, **k: (json.dumps(x).encode(), {}); r = F.fronts(run)[0]; F.web = keep; return r["EDDH"]
for flip in (False, True):
    q = fr(ff(flip)); p = q["passages"]; ok(len(p) == 1 and p[0]["airport_moves_to"] == "cold_side" and p[0]["fits_type"] is True and p[0]["between_utc"] == ["2027-01-01T18:00:00Z", "2027-01-01T21:00:00Z"] and p[0]["estimate_utc"] == "2027-01-01T18:30:00Z", "cold front passes once, on time, to the cold side (normal flipped: %s)" % flip)
ok(q["nearby"][0][0]["airport_side"] == "warm" and q["nearby"][0][0]["bearing_deg"] in (0, 360) and q["nearby"][0][0]["distance_km"] == 130, "before: warm side, front 130 km to the north")
ok(fr(ff(typ="w"))["passages"][0]["fits_type"] is False, "a warm front that brings cold air is marked"); ok(fr(ff(v=0))["passages"] == [], "a resting front does not pass")
x = ff(); [l.update(pts=l["pts"][9:], t2="cccc", f2="0000") for s in x["steps"] for l in s["lines"]]; q = fr(x); ok(q["passages"] == [] and q["nearby"][2][0]["airport_side"] is None, "beyond the end of a front: no side, no passage")
x = ff(); x["steps"][2] = dict(h=6, valid=x["steps"][2]["valid"], missing=True, lines=[]); q = fr(x); ok(q["nearby"][2] is None and q["passages"] == [], "missing step: null, nothing invented")
# MOSMIX
def kml(i, sid="10147", T=90, over={}):
    t = datetime.datetime(2027, 1, 1, 15) + H(i); E = {"TTT": "275.15", "Td": "273.15", "FF": "5.00", "DD": "90.00", "PPPP": "98000.00", "VV": "800.00", "wwM": "40.00", **over}
    return '<dwd:IssueTime>%s.000Z</dwd:IssueTime><dwd:Model dwd:name="ICON" dwd:referenceTime="2027-01-01T12:00:00Z"/>' % t.strftime("%Y-%m-%dT%H:%M:%S") + "".join("<dwd:TimeStep>%s.000Z</dwd:TimeStep>" % (t + H(k + 1)).strftime("%Y-%m-%dT%H:%M:%S") for k in range(T)) + "<kml:name>%s</kml:name>" % sid + "".join('<dwd:Forecast dwd:elementName="%s"><dwd:value> %s</dwd:value>' % (k, " ".join(["-"] + [v] * (T - 1))) for k, v in E.items())
m = F.mosmix(kml(0), "10147"); ok(m["data"]["temperature_2m"][:2] == [None, 2.0] and m["data"]["pressure_msl"][1] == 980.0 and m["data"]["visibility"][1] == 800 and m["data"]["probability_thunderstorm"][5] is None and len(m["time_utc"]) == 78, "MOSMIX: units, gaps as null, 78 h")
for t, s in ((lambda: F.mosmix(kml(0), "10637"), "another station"), (lambda: F.mosmix(kml(0, T=20), "10147"), "too short")):
    try: t(); ok(False, s)
    except ValueError: ok(True, "MOSMIX refuses: " + s)
# a whole feed from made-up sources, then failures
T = [iso(run + H(3 * i)) for i in range(25)]; I = {a["icao"]: dict(run_utc=iso(run), time_utc=T, step_h=list(range(0, 73, 3)), data={x[0]: [None] + [1.0] * 24 for x in F.IFS}, levels_hPa={l: {x[0]: [1.0] * 25 for x in (F.LEV[:2] if l == "1000" else F.LEV)} for l in ("1000", "925", "850", "700")}) for a in A}
for a in I.values(): a["data"]["pressure_msl"] = a["data"]["pressure_surface"] = [1000.0] * 25
clock = [run + H(8)]; F.utc = lambda: clock[0]; F.latest = lambda: run; F.ifs = lambda r, w: (copy.deepcopy(I), dict(downloaded_mb=0)); fw = F.web
def web(u, method="GET", **k):
    if "EU_fronts" in u: return json.dumps(ff()).encode(), {}
    sid = u.split("single_stations/")[1].split("/")[0]; import io, zipfile; b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); z.writestr("x.kml", kml(0, sid)); z.close(); return b.getvalue(), {"Last-Modified": "A"}
F.web = web; d = tempfile.mkdtemp(); s = lambda ic="EDDH": json.load(open(d + "/v1/airports/%s.json" % ic))["sources"]
F.build(d, d); ok(all(b["status"] == "ok" for b in s().values()), "complete feed: valid against its schema, all sources ok"); first = s()
ok(not any(F.check(d).values()), "nothing new: nothing to do")
def dead(u, *a, **k): raise IOError("source down")
F.web = dead; clock[0] = run + H(14); F.build(d, d); q = s(); ok(q["dwd_mosmix"]["status"] == "stale" and q["dwd_mosmix"]["data"] == first["dwd_mosmix"]["data"] and q["ecmwf_ifs"]["status"] == "ok", "DWD down: last forecast stays, marked stale; IFS untouched")
d2 = tempfile.mkdtemp(); d, d1 = d2, d; F.build(d, d); q = s(); ok(q["dwd_mosmix"] == dict(status="unavailable", reason="no data could be obtained", station=ham["mosmix"]) and q["sierra_fronts"]["status"] == "unavailable" and q["ecmwf_ifs"]["status"] == "ok", "nothing ever received: unavailable, still valid")
F.web = web; bad = F.ifs
def boom(r, w): raise IOError("no GRIB")
F.ifs = boom; d = d1; F.latest = lambda: run + H(12); clock[0] = run + H(21); F.build(d, d); q = s(); ok(q["ecmwf_ifs"]["run_utc"] == iso(run) and q["ecmwf_ifs"]["status"] == "ok" and q["sierra_fronts"]["run_utc"] == iso(run), "new IFS run unreadable: previous run stays with its own time")
d = tempfile.mkdtemp(); F.web = dead
try: F.build(d, d); ok(False, "empty feed")
except SystemExit: ok(not os.path.exists(d + "/v1"), "no source at all: nothing is published")
F.web = fw
# no hindsight
day = datetime.datetime(2027, 1, 2); M = lambda h, mi, body: dict(obsTime=int((day + H(h) + datetime.timedelta(minutes=mi)).replace(tzinfo=datetime.timezone.utc).timestamp()), rawOb="METAR EDDH 010000Z " + body)
O = dict(EDDH=[M(h, 20 + 30 * k, "24010G25KT 0600 FG OVC001 02/02 Q0990" if h == 5 else "24010KT 9999 -RA BKN020 03/01 Q0990") for h in range(-3, 24) for k in (0, 1)])
fc = lambda pub: dict(source="dwd_mosmix", origin="issued", published_utc=iso(pub), airports=dict(EDDH=m)); R = V.records(day, [fc(day + H(3))], O); ok(R and min(r["valid"] for r in R) == iso(day + H(4)) and all(r["after_publication_h"] > 0 for r in R), "hours before the publication never count")
r5 = [r for r in R if r["valid"] == iso(day + H(6))][0]; ok(r5["o_fog"] == 1 and r5["o_vis1000"] == 1 and r5["o_gust"] == 12.9 and r5["f_p_fog"] == 40, "fog, visibility and gust of the hour are matched"); r6 = [r for r in R if r["valid"] == iso(day + H(8))][0]; ok(r6["o_fog"] == 0 and r6["o_precip"] == 1 and r6["o_gust"] == "", "rain hour: no fog, no gust reported")
import csv, io, gzip; S = V.summary(list(csv.DictReader(io.StringIO(gzip.decompress(V.table(R)).decode())))); ok(S[0]["temperature"]["mean_error"] == -1.0 or abs(S[0]["temperature"]["mean_error"] + .95) < .1, "summary reads the records")
print(n, "tests passed")
