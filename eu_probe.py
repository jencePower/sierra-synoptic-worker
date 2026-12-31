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
    # one month, one download: which surface charts are inside, and in which format
    import zipfile, shutil, subprocess
    r = {}; u = "http://download.dwd.de/pub/EMB/EMB_September_2026.zip"
    q = urllib.request.Request(u, headers={"User-Agent": "sierra-synoptic-worker (research, one download)"})
    with urllib.request.urlopen(q, timeout=300) as a, open("/tmp/m.zip", "wb") as b: shutil.copyfileobj(a, b, 1 << 20)
    Z = zipfile.ZipFile("/tmp/m.zip"); r["outer"] = [(i.filename, i.file_size) for i in Z.infolist()]
    for k in ("surface_na", "surface_nh"):
        n = [x for x in Z.namelist() if k in x][0]; Z.extract(n, "/tmp"); Y = zipfile.ZipFile("/tmp/" + n); I = [i for i in Y.infolist() if i.file_size]
        r[k] = [len(I), sum(i.file_size for i in I)] + [(i.filename, i.file_size) for i in I[:24]]
        for i in I[5:7]: save("sample_" + k + "_" + os.path.basename(i.filename), Y.read(i))
    return r
def pairs():
    # the same chart in colour and in black and white: truth for the digitiser
    B = "https://opendata.dwd.de/weather/charts/analysis/"; r = []
    for h in re.findall(r'href="([^"]+png)"', get(B).decode()):
        l = urllib.parse.unquote(h); m = re.search(r"ana_bwkman_dwdna_O_000000_000000_(\d{12})_(WV12(?:SW)?)\.png", l)
        if m: save("pair_%s_%s.png" % (m[1][:10], "sw" if m[2].endswith("SW") else "col"), get(B + h, t=120)); r.append(l); time.sleep(.5)
    return r
step("pairs", pairs); save("report.json", json.dumps(rep, indent=1).encode()); print(json.dumps(rep, indent=1)[:3000])
