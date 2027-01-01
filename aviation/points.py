"""Airport values out of fields the front build has in memory anyway. Called once per step by run_pipeline.py inside a try: it can never stop the front build."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); LAST = 72     # h; a run is up to 20 h old when read, so 72 h keeps 48 h ahead
def airports(): return json.load(open(os.path.join(HERE, "airports.json"), encoding="utf8"))["airports"]
def cell(a): i, j = (90 - a["grid"]["lat"]) * 4, (a["grid"]["lon"] + 180) * 4; assert i == int(i) and j == int(j); return int(i), int(j)
def pick(F): return {k: [float(a[cell(p)]) for p in airports()] for k, (_, a) in F.items()}     # F: ifs_levels.read(), native 0.25 deg, first column -180
def save(F, run, step, folder):
    if step > LAST: return
    os.makedirs(folder, exist_ok=True); json.dump(dict(run=run.strftime("%Y%m%d%H"), step=step, icao=[a["icao"] for a in airports()], v=pick(F)), open(os.path.join(folder, "f%03d.json" % step), "w"))
