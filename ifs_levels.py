#!/usr/bin/env python3
"""Vertical and surface fields of one step on the detector's 0.5 deg grid (2x2 block mean of native 0.25 deg, no masking: use sp).
Not read by the website yet: input for zone, type and occlusion work (stages 3, 4, 6, 7).
File: gzip( uint32le header length | header JSON | one plane per field ). Plane: int16, west-east differences, high bytes then low bytes.
Read with levels.js."""
import sys, json, gzip, struct, numpy as np, eccodes as ec
from ifs_prepare import REG
SC = {"t": (100, -273.15, "degC"), "q": (1e6, 0, "kg/kg"), "u": (100, 0, "m/s"), "v": (100, 0, "m/s"), "gh": (5, 0, "gpm"), "w": (1000, 0, "Pa/s"),
      "sp": (.2, 0, "Pa"), "msl": (.2, 0, "Pa"), "2t": (100, -273.15, "degC"), "2d": (100, -273.15, "degC"), "10u": (100, 0, "m/s"), "10v": (100, 0, "m/s")}
def read(paths):
    F = {}
    for p in paths:
        with open(p, "rb") as f:
            while (h := ec.codes_grib_new_from_file(f)) is not None:
                n = ec.codes_get(h, "shortName"); k = n + (str(ec.codes_get(h, "level")) if ec.codes_get(h, "typeOfLevel") == "isobaricInhPa" else "")
                a = ec.codes_get_values(h).reshape(721, 1440); la0, lo0 = ec.codes_get(h, "latitudeOfFirstGridPointInDegrees"), ec.codes_get(h, "longitudeOfFirstGridPointInDegrees")
                if la0 != 90 or ec.codes_get(h, "jScansPositively") or ec.codes_get(h, "bitmapPresent"): raise ValueError("unexpected grid layout in " + p)
                F[k] = (n, np.roll(a, int(round(((lo0 + 180) % 360) / .25)), axis=1)); ec.codes_release(h)   # first column = -180
    return F
def write(F, region, meta, out):
    lo0, lo1, la0, la1 = REG[region]; lo0, lo1, la0, la1 = lo0 - 12, lo1 + 12, max(-89, la0 - 12), min(89, la1 + 12)
    r0, r1, c0, c1 = round((90 - la1) * 4), round((90 - la0) * 4) + 1, round((lo0 + 180) * 4), round((lo1 + 180) * 4) + 1
    nR, nC = (r1 - r0) // 2, (c1 - c0) // 2; planes, hd = [], []
    for k in sorted(F):
        n, a = F[k]; s, off, unit = SC[n]; b = a[r0:r0 + 2 * nR, c0:c0 + 2 * nC].reshape(nR, 2, nC, 2).mean(axis=(1, 3)) + off; q = np.round(b * s)
        if not np.isfinite(q).all() or np.abs(q).max() > 32767: raise ValueError("%s out of range" % k)
        d = q.astype("<i2"); d = np.concatenate([d[:, :1], np.diff(d, axis=1).astype("<i2")], axis=1).astype("<u2")
        planes.append((d >> 8).astype(np.uint8).tobytes() + (d & 255).astype(np.uint8).tobytes()); hd.append(dict(name=k, scale=s, unit=unit))
    H = json.dumps(dict(meta, region=region, nLat=nR, nLon=nC, lat0=90 - r0 * .25 - .125, lon0=c0 * .25 - 180 + .125, d=.5, fields=hd), separators=(",", ":")).encode()
    body = gzip.compress(struct.pack("<I", len(H)) + H + b"".join(planes), 6, mtime=0); open(out, "wb").write(body); return len(body)
