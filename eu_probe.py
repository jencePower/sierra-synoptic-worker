"""What do the official open-data interfaces of European weather services offer as analysed fronts? Writes a report, downloads a few samples.
KNMI Open Data API (weather_maps, CC BY 4.0; public anonymous key from KNMI's own documentation page), FMI WFS (CC BY 4.0), DWD open data (last days only)."""
import sys, os, re, json, time, urllib.request, urllib.parse, urllib.error
out = sys.argv[1]; os.makedirs(out, exist_ok=True); rep = {}
def get(u, h=None, t=60):
    with urllib.request.urlopen(urllib.request.Request(u, headers=dict({"User-Agent": "sierra-synoptic-worker (research, github.com/jencePower)"}, **(h or {}))), timeout=t) as r: return r.read()
def save(n, b): open(os.path.join(out, n), "wb").write(b)
def step(n, f):
    try: rep[n] = f()
    except urllib.error.HTTPError as e: rep[n] = "HTTP %d %s" % (e.code, e.read()[:300].decode("utf8", "replace"))
    except Exception as e: rep[n] = "FAILED " + repr(e)[:300]
def fmi():
    b = get("https://opendata.fmi.fi/wfs?service=WFS&version=2.0.0&request=describeStoredQueries").decode("utf8", "replace"); save("fmi_queries.xml", b.encode())
    q = re.findall(r'<StoredQueryDescription id="([^"]+)">(.*?)</StoredQueryDescription>', b, re.S); return dict(n=len(q), ids=[i for i, _ in q], maybe=[i for i, d in q if re.search(r"front|woml|weather object|analysis", i + d, re.I)])
def knmi():
    doc = get("https://developer.dataplatform.knmi.nl/open-data-api").decode("utf8", "replace"); keys = [k for k in re.findall(r"eyJ[A-Za-z0-9_\-=]{40,}(?:\.[A-Za-z0-9_\-=]+)*", doc)]
    if not keys: save("knmi_doc.html", doc.encode()); return "no key on the documentation page"
    B = "https://api.dataplatform.knmi.nl/open-data/v1/datasets/weather_maps/versions/1.0/files"; H = {"Authorization": keys[0]}; r = {}
    a = json.loads(get(B + "?maxKeys=100", H)); r["first"] = [(f["filename"], f["size"], f.get("lastModified")) for f in a["files"]][:12]; time.sleep(1)
    z = json.loads(get(B + "?maxKeys=300&sorting=desc&orderBy=lastModified", H)); r["last"] = [(f["filename"], f["size"], f.get("lastModified")) for f in z["files"]][:60]; time.sleep(1)
    for f in [f for f in z["files"] if re.search(r"AL", f["filename"])][:3]:
        u = json.loads(get(B + "/" + urllib.parse.quote(f["filename"]) + "/url", H))["temporaryDownloadUrl"]; save("knmi_" + f["filename"], get(u)); time.sleep(1)
    for y in ("2024-05-03", "2025-01-24", "2026-06-01"):
        try: r["since " + y] = [f["filename"] for f in json.loads(get(B + "?maxKeys=10&orderBy=lastModified&begin=" + y + "T00:00:00Z", H))["files"]]
        except urllib.error.HTTPError as e: r["since " + y] = "HTTP %d" % e.code
        time.sleep(1)
    return r
def dwd():
    r = {}
    for p in ("weather/charts/", "weather/charts/analysis/"):
        b = get("https://opendata.dwd.de/" + p).decode("utf8", "replace"); r[p] = re.findall(r'href="([^"?]+)"[^\n]*', b)[:80]
    c = [f for f in r["weather/charts/analysis/"] if re.search(r"\.(png|gif|svg|xml|tif)", f)]
    for f in c[:3]: save("dwd_" + os.path.basename(f), get("https://opendata.dwd.de/weather/charts/analysis/" + f))
    return r
def emb():
    r = {}; b = get("http://download.dwd.de/pub/EMB/", t=90).decode("utf8", "replace"); r["html"] = re.sub(r"<[^>]+>", " ", b)[:3000]; L = re.findall(r'href="([^"?/][^"?]*)"', b); r["links"] = L[:60]
    for l in L[:12]:
        if l.endswith("/"):
            time.sleep(1)
            try: r[l] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", get("http://download.dwd.de/pub/EMB/" + l, t=90).decode("utf8", "replace")))[:1500]
            except Exception as e: r[l] = repr(e)[:200]
    z = [l for l in L if l.lower().endswith(".zip")]
    if z:   # table of contents only: read the end of the last archive with a range request
        import zipfile, io
        class R(io.RawIOBase):
            def __init__(s, u): s.u = u; s.p = 0; q = urllib.request.Request(u, method="HEAD"); h = urllib.request.urlopen(q, timeout=60).headers; s.n = int(h["Content-Length"]); r["size"] = s.n; r["ranges"] = h.get("Accept-Ranges")
            def seekable(s): return True
            def readable(s): return True
            def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
            def tell(s): return s.p
            def readinto(s, b):
                if s.p >= s.n: return 0
                d = get(s.u, {"Range": "bytes=%d-%d" % (s.p, min(s.n, s.p + len(b)) - 1)}, 120); b[:len(d)] = d; s.p += len(d); return len(d)
        Z = zipfile.ZipFile(io.BufferedReader(R("http://download.dwd.de/pub/EMB/" + z[-1]), 1 << 20)); N = Z.infolist(); r["toc"] = [z[-1], len(N)] + [(i.filename, i.file_size) for i in N if re.search(r"bwk|boden|dwdna|ana", i.filename, re.I)][:40]; r["toc_any"] = [i.filename for i in N[:: max(1, len(N) // 40)]]
    return r
step("knmi", knmi); step("emb", emb); save("report.json", json.dumps(rep, indent=1).encode()); print(json.dumps(rep, indent=1)[:9000])
