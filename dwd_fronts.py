"""Reads the analysed fronts out of DWD's black-and-white surface charts (ana_bwkman_dwdna ... WV12SW).
Fronts are the only thick (7 px) long lines; their type is in the symbols: triangles cold, half discs warm, both on one side occluded.
Projection: polar stereographic, fitted to the coastlines of the chart. Source of the charts: Deutscher Wetterdienst (DWD)."""
import numpy as np, math, json, sys
from PIL import Image
from scipy import ndimage as N
from skimage.morphology import skeletonize, disk
from skimage.measure import regionprops, label
from skimage.draw import line as bline
X0, Y0, S, L0 = 2791.56, -619.0, 6621.07, 9.97
SIZE = (4389, 3114); BOX = (3114 - 140, 700); SIDE = (1870, 60)      # title box bottom left, strip at the left edge
def ll(x, y):
    dx, dy = (x - X0) / S, (y - Y0) / S
    return ((L0 + math.degrees(math.atan2(dx, dy)) + 180) % 360 - 180, 90 - 2 * math.degrees(math.atan(math.hypot(dx, dy))))
def px(lo, la):
    r = S * math.tan(math.radians(90 - la) / 2); a = math.radians(lo - L0); return X0 + r * math.sin(a), Y0 + r * math.cos(a)
def load(f):
    im = Image.open(f)
    if im.size != SIZE: raise ValueError("unexpected chart size %s" % (im.size,))
    im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); return np.array(Image.alpha_composite(bg, im).convert("L"))
def ball(m, r): return N.distance_transform_edt(~m) <= r
E8 = np.ones((3, 3), int)
def digitise(g, dbg=None):
    k = g < 110; k[BOX[0]:, :BOX[1]] = 0; k[SIDE[0]:, :SIDE[1]] = 0; k[:3] = k[-3:] = 0; k[:, :3] = k[:, -3:] = 0
    d = N.distance_transform_edt(k); thick = ball(d >= 2.9, 2.9) & k
    # letters and numbers: thick but short. Anything with a small extent goes, unless it is a front symbol
    core = d >= 8; sym = ball(core, 8.5) & k; sl, ns = N.label(sym, E8)
    line = thick & ~ball(sym, 2.0); L, n = N.label(line, E8); ob = N.find_objects(L)
    symnear = ball(sym, 9)
    for i, o in enumerate(ob):
        h, w = o[0].stop - o[0].start, o[1].stop - o[1].start; m = L[o] == i + 1; ext = math.hypot(h, w); a = m.sum()
        thin = a / max(ext, 1)                                     # mean width: 7 for a line, more for letters
        if ext < 14 or (ext < 62 and not (symnear[o] & m).any()) or (ext < 62 and thin > 11): line[o][m] = 0
    # symbols
    out = line.copy(); syms = []; L, n = N.label(line, E8)
    P = regionprops(sl)
    for p in P:
        if p.area < 350: continue
        cy, cx = p.centroid; y0, x0, y1, x1 = p.bbox; r = 14; Y, X = slice(max(0, y0 - r), y1 + r), slice(max(0, x0 - r), x1 + r)
        m = sl[Y, X] == p.label; near = N.distance_transform_edt(~m); lab = L[Y, X]; T = []
        for q in np.unique(lab[(near <= 7) & (lab > 0)]):
            yy, xx = np.where((lab == q) & (near <= 7)); c, nc = N.label((lab == q) & (near <= 7), E8)
            for j in range(1, nc + 1):
                yy, xx = np.where(c == j); w = near[yy, xx]; b = w <= w.min() + 1.5; T.append((yy[b].mean() + Y.start, xx[b].mean() + X.start))
        if not T: continue
        # outline including the corners the opening rounded off
        full = N.binary_opening(ball(sl[Y, X] == p.label, 7) & k[Y, X], disk(4)); fl, _ = N.label(full, E8); q = fl[min(max(int(cy) - Y.start, 0), fl.shape[0] - 1), min(max(int(cx) - X.start, 0), fl.shape[1] - 1)]
        s = dict(y=cy, x=cx, area=int(p.area), T=T, sol=0, fill=0)
        if len(T) >= 2:
            # the two contacts that are furthest apart carry the line through the symbol
            b = max(((math.dist(T[i], T[j]), i, j) for i in range(len(T)) for j in range(i)), default=None); a1, a2 = T[b[1]], T[b[2]]
            for u in range(len(T)):
                t = T[u]
                v = a1 if u == b[1] else a2 if u == b[2] else min((a1, a2), key=lambda z: math.dist(z, t))
                w = a2 if v is a1 and u == b[1] else a1 if v is a2 and u == b[2] else v
                rr, cc = bline(int(round(t[0])), int(round(t[1])), int(round(w[0])), int(round(w[1]))); out[rr, cc] = 1
            s["base"] = b[0]; dy, dx = a2[0] - a1[0], a2[1] - a1[1]; nn = math.hypot(dy, dx) or 1
            ys, xs = np.where(m); ys = ys + Y.start; xs = xs + X.start; h = ((ys - a1[0]) * dx - (xs - a1[1]) * dy) / nn; u = ((ys - a1[0]) * dy + (xs - a1[1]) * dx) / nn
            sg = 1 if h.mean() > 0 else -1; h = h * sg; H = h.max(); s["h"] = float(H); s["ny"], s["nx"] = sg * dx / nn, -sg * dy / nn
            f = lambda q: np.ptp(u[(h > q * H - 2) & (h < q * H + 2)]) if ((h > q * H - 2) & (h < q * H + 2)).any() else 0
            s["prof"] = [float(f(q)) for q in (.25, .5, .75)]
        else:
            t = T[0]; rr, cc = bline(int(round(t[0])), int(round(t[1])), int(cy), int(cx)); out[rr, cc] = 1; s["ny"], s["nx"] = 0, 0; s["base"] = 0
            q = regionprops(m.astype(int))[0]; s["ecc"] = q.solidity
        syms.append(s)
    out = N.binary_closing(np.pad(out, 6), disk(5))[6:-6, 6:-6]
    if dbg is not None: dbg.update(k=k, thick=thick, sym=sym, out=out, d=d)
    return out, syms
def trace(out, prune=22, least=90):
    """Mask -> polylines between ends and junctions (pixels, y x)."""
    sk = skeletonize(out)
    def graph(sk):
        P = set(zip(*map(lambda a: a.tolist(), np.where(sk))))
        nb = lambda p: [(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (p[0] + a, p[1] + b) in P]
        def nn(p):      # neighbours without the diagonal ones that are reached through a straight one
            q = nb(p); st = {z for z in q if z[0] == p[0] or z[1] == p[1]}; return [z for z in q if z in st or not ((z[0], p[1]) in st or (p[0], z[1]) in st)]
        A = {p: nn(p) for p in P}; node = {p for p in P if len(A[p]) != 2}; seen = set(); E = []
        for a in node:
            for b in A[a]:
                if (a, b) in seen: continue
                L = [a, b]
                while L[-1] not in node:
                    z = [q for q in A[L[-1]] if q != L[-2]]
                    if not z: break
                    L.append(z[0])
                seen.add((L[0], L[1])); seen.add((L[-1], L[-2])); E.append(L)
        used = {p for L in E for p in L}
        for p in P - used:                                          # closed rings
            if p in used: continue
            L = [p]; 
            while True:
                z = [q for q in A[L[-1]] if q not in L[-3:] and q not in used]
                if not z or z[0] == p: break
                L.append(z[0]); used.add(z[0])
            used.add(p); E.append(L)
        return A, node, E
    for _ in range(4):
        A, node, E = graph(sk); cut = [L for L in E if len(L) < prune and (len(A[L[0]]) == 1) != (len(A[L[-1]]) == 1)]
        if not cut: break
        for L in cut:
            for p in (L if len(A[L[0]]) == 1 else L[::-1])[:-1]: sk[p] = 0
        sk = skeletonize(sk)
    lab, n = N.label(sk, E8); size = np.bincount(lab.ravel()); A, node, E = graph(sk)
    return [np.array(L, float) for L in E if len(L) > 3 and size[lab[L[0]]] >= least], lab
def smooth(L, s=5):
    if len(L) < 8: return L
    M = N.gaussian_filter1d(L, s, axis=0, mode="nearest"); M[0], M[-1] = L[0], L[-1]; return M
def dense(L):
    d = np.r_[0, np.hypot(*np.diff(L, axis=0).T).cumsum()]; return d
def fronts(g):
    out, S = digitise(g); E, lab = trace(out); R = []
    E = [smooth(L) for L in E]; own = [[] for _ in E]; lone = 0
    for s in S:
        kind = "w" if s["area"] >= 1600 else "c"; b = None; my = np.mean([t[0] for t in s["T"]]); mx = np.mean([t[1] for t in s["T"]])
        for i, L in enumerate(E):
            q = np.hypot(L[:, 0] - my, L[:, 1] - mx); j = int(q.argmin())
            if q[j] < 40 and (b is None or q[j] < b[0]): b = (q[j], i, j)
        if b is None: lone += 1; continue
        L = E[b[1]]; j = b[2]; a, z = L[max(0, j - 12)], L[min(len(L) - 1, j + 12)]; dy, dx = z - a
        own[b[1]].append((j, kind, 1 if (s["y"] - L[j][0]) * dx - (s["x"] - L[j][1]) * dy > 0 else -1))
    # one line per type. Half discs and triangles next to each other on one side: occluded; on opposite sides: a cold and a warm part
    for L, o in zip(E, own):
        d = dense(L); o.sort(); K = []
        for i, (j, k, sd) in enumerate(o):
            nb = [o[u] for u in (i - 1, i + 1) if 0 <= u < len(o)]
            K.append("o" if any(q[1] != k and q[2] == sd for q in nb) else k)
        if not o: R.append(dict(t="u", L=L, n=0, link=(L[0], L[-1]))); continue
        a = 0
        for i in range(len(o)):
            if i + 1 < len(o) and K[i + 1] == K[i]: continue
            e = len(L) - 1 if i + 1 == len(o) else int(np.searchsorted(d, (d[o[i][0]] + d[o[i + 1][0]]) / 2))
            R.append(dict(t=K[i], L=L[a:e + 1], n=1 + i - next(u for u in range(len(o)) if o[u][0] >= a))); a = e
    # g, a guess only (right in about half the cases, never used for scores by type): a piece without a symbol takes the type of the piece it continues most directly
    for r in R:
        if r["t"] != "u": continue
        b = None
        for q in R:
            if q["t"] == "u": continue
            for e, i in ((r["L"], 1), (r["L"][::-1], 1)):
                for f in (q["L"], q["L"][::-1]):
                    if math.dist(e[0], f[0]) > 8: continue
                    m = min(25, len(e) - 1, len(f) - 1); u, v = e[m] - e[0], f[m] - f[0]; c = float((u * v).sum() / ((np.hypot(*u) * np.hypot(*v)) or 1))
                    if c < -.5 and (b is None or c < b[0]): b = (c, q["t"])
        r["g"] = b[1] if b else None
    return R, dict(symbols=len(S), lone=lone)
def lines(g, step=14):
    R, m = fronts(g); F = []
    for r in R:
        L = r["L"]; ix = sorted(set(list(range(0, len(L), step)) + [len(L) - 1])); F.append(dict(t=r["t"], g=r.get("g"), n=r["n"], p=[[round(v, 2) for v in ll(L[i][1], L[i][0])] for i in ix]))
    m["centres"] = [[n, *(round(v, 2) for v in ll(x, y))] for n, y, x in centres(g < 110)]; return F, m
def centres(k):
    """Bold T (Tief, low) and H (high), always the same glyph: every pixel of the letter black, its open parts mostly white."""
    from scipy.signal import fftconvolve as F
    T = np.zeros((41, 39), bool); T[:8] = 1; T[:, 14:25] = 1; Hh = np.zeros((41, 37), bool); Hh[:, :10] = 1; Hh[:, -10:] = 1; Hh[16:24] = 1; out = []
    for n, t in (("L", T), ("H", Hh)):
        a = N.binary_erosion(t, border_value=0) ; b = ~N.binary_dilation(t); f = lambda q: F(k.astype(np.float32), q[::-1, ::-1].astype(np.float32), mode="valid") / q.sum()
        m = (f(a) > .985) & (f(b) < .4); L, c = N.label(m, E8)
        for y, x in N.center_of_mass(m, L, range(1, c + 1)): out.append((n, y + 20, x + t.shape[1] / 2))
    return out
