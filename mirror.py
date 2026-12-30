"""Direct download of single GRIB fields from the public ECMWF open-data mirrors (same files on both), with short waits.
The ecmwf-opendata client waits 120 s after every busy reply (up to 500 times), which stalls archive downloads."""
import json, os, time, urllib.request, urllib.error
BASES = json.loads(os.environ["MIRRORS"]) if "MIRRORS" in os.environ else ["https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com", "https://storage.googleapis.com/ecmwf-open-data"]
WAIT = float(os.environ.get("MIRROR_WAIT", 3)); _idx = {}
def _get(path, rng=None, tries=8):
    err = None
    for a in range(tries):
        base = BASES[a % len(BASES)]
        try:
            q = urllib.request.Request(base + path, headers={"Range": "bytes=%d-%d" % rng} if rng else {})
            with urllib.request.urlopen(q, timeout=60) as r:
                if rng and r.status != 206: raise IOError("server ignored the byte range")
                b = r.read()
            if rng and len(b) != rng[1] - rng[0] + 1: raise IOError("short read")
            return b
        except Exception as e:
            err = "%s: %s" % (base.split("/")[2], e)
            if a >= len(BASES) - 1: time.sleep(min(20, WAIT * (a + 1)))
    raise IOError("%s failed after %d tries (%s)" % (path, tries, err))
def path(run, step): return "/%s/%02dz/ifs/0p25/oper/%s0000-%dh-oper-fc" % (run.strftime("%Y%m%d"), run.hour, run.strftime("%Y%m%d%H"), step)
def exists(run, step):
    """is the index of this step on any mirror?"""
    for b in BASES:
        try:
            with urllib.request.urlopen(urllib.request.Request(b + path(run, step) + ".index", method="HEAD"), timeout=30) as r:
                if r.status == 200: return True
        except Exception: pass
    return False
def messages(run, step, wants):
    """[(levtype, param, level or None)] -> list of GRIB messages (bytes), in that order; raises if one is not in the index"""
    p = path(run, step); ix = {}
    for l in _get(p + ".index").decode().splitlines():
        if l.strip(): m = json.loads(l); ix[(m.get("levtype"), m.get("param"), str(m["levelist"]) if m.get("levtype") == "pl" else None)] = m
    ks = [(a, b, None if c is None else str(c)) for a, b, c in wants]; miss = [k for k in ks if k not in ix]
    if miss: raise ValueError("not in the index of %s: %s" % (p, miss))
    return [_get(p + ".grib2", (ix[k]["_offset"], ix[k]["_offset"] + ix[k]["_length"] - 1)) for k in ks]
def fields(run, step, levtype, params, target, level=None):
    """write the wanted messages of one run/step to target; raises if any is missing from the index"""
    p = "/%s/%02dz/ifs/0p25/oper/%s0000-%dh-oper-fc" % (run.strftime("%Y%m%d"), run.hour, run.strftime("%Y%m%d%H"), step)
    if p not in _idx: _idx[p] = [json.loads(l) for l in _get(p + ".index").decode().splitlines() if l.strip()]
    hit = {}
    for m in _idx[p]:
        if m.get("levtype") == levtype and m.get("param") in params and (level is None or str(m.get("levelist")) == str(level)): hit[m["param"]] = m
    miss = [x for x in params if x not in hit]
    if miss: raise ValueError("not in the index of %s: %s" % (p, miss))
    with open(target, "wb") as f:
        for x in params: o, n = hit[x]["_offset"], hit[x]["_length"]; f.write(_get(p + ".grib2", (o, o + n - 1)))
