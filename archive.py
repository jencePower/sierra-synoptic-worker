#!/usr/bin/env python3
"""Permanent scientific data (validation cases, benchmarks), kept apart from the forecast feed.

Large files live as attachments of a GitHub release of this repository (tag data-<name>): outside the Git history, never rewritten.
The branch <name> keeps only what is small: index.json (every file with its sha256 and the bundle that holds it), bulletins, chart fronts, reports.

  python3 archive.py store NAME DIR          new large files of DIR -> one or more new bundles, uploaded and checked, then removed from DIR (GitHub Actions; needs GH_TOKEN, GITHUB_REPOSITORY)
  python3 archive.py pull NAME DIR [case..]  small files and bundles -> DIR, every file checked (works anywhere, no password)
  python3 archive.py check NAME              are all bundles of the index online, with the recorded checksum? (needs the GitHub address only)

Bundles are never replaced or deleted. A file that is in the index is never stored again with other contents: that is an error."""
import sys, os, io, json, tarfile, hashlib, subprocess, time, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
REPO = os.environ.get("GITHUB_REPOSITORY", "jencePower/sierra-synoptic-worker"); MAXB = 150_000_000
SMALL = (".json", ".txt", ".md")   # at the top of the branch; inside cases only bulletins stay
def sha(b): return hashlib.sha256(b).hexdigest()
def heavy(rel): return rel.endswith((".gz", ".vert", ".tar")) or ("/" in rel and rel.endswith(".json") and not rel.startswith("dwd/") and rel != "ifs/latest.json")
def files(d): return sorted(os.path.relpath(os.path.join(p, f), d).replace(os.sep, "/") for p, _, fs in os.walk(d) for f in fs if ".git/" not in os.path.join(p, f) + "/")
def index(d):
    p = os.path.join(d, "index.json"); return json.load(open(p)) if os.path.exists(p) else dict(schema=1, bundles={}, files={})
def web(url, tries=5):
    for a in range(tries):
        try:
            h = {"User-Agent": "sierra-synoptic-worker"}
            if os.environ.get("GH_TOKEN") and url.startswith("https://api.github.com/"): h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=300) as r: return r.read()
        except Exception as e:
            if a == tries - 1 or getattr(e, "code", 0) == 404: raise
            time.sleep(5 * (a + 1))
def gh(*a): return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout
def assets(name):
    """name -> (bytes, sha256) of everything attached to the release, as GitHub itself reports it"""
    rel = json.loads(web("https://api.github.com/repos/%s/releases/tags/data-%s" % (REPO, name))); out = {}
    for page in range(1, 11):
        q = json.loads(web("https://api.github.com/repos/%s/releases/%d/assets?per_page=100&page=%d" % (REPO, rel["id"], page)))
        out.update({x["name"]: (x["size"], (x.get("digest") or "").replace("sha256:", ""), x["state"]) for x in q})
        if len(q) < 100: break
    return out
def missing(name, I):
    A = assets(name); return [b for b, e in I["bundles"].items() if A.get(b) != (e["bytes"], e["sha256"], "uploaded")]
def plan(d, I, maxb=MAXB):
    """new large files in groups of at most maxb bytes; refuses changed contents"""
    groups, cur, n = [], [], 0
    for rel in files(d):
        if not heavy(rel): continue
        b = open(os.path.join(d, rel), "rb").read(); h = sha(b)
        if rel in I["files"]:
            if I["files"][rel][0] != h: raise SystemExit("already stored with other contents: " + rel)
            continue
        if cur and n + len(b) > maxb: groups.append(cur); cur, n = [], 0
        cur.append((rel, h, len(b))); n += len(b)
    return groups + ([cur] if cur else [])
def bundle(d, group, out):
    with tarfile.open(out, "w", format=tarfile.USTAR_FORMAT) as t:
        for rel, h, n in group:
            i = tarfile.TarInfo(rel); i.size = n; i.mode = 0o644
            with open(os.path.join(d, rel), "rb") as f: t.addfile(i, f)
    return sha(open(out, "rb").read())
def unpack(raw, want, I, d):
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for m in t:
            if m.name not in want: continue
            b = t.extractfile(m).read()
            if sha(b) != I["files"][m.name][0]: raise SystemExit("damaged: " + m.name)
            p = os.path.join(d, m.name)
            if os.path.isabs(m.name) or ".." in m.name.split("/"): raise SystemExit("bad name " + m.name)
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True); open(p, "wb").write(b)
def store(name, d):
    I = index(d); tag = "data-" + name; G = plan(d, I); total = 0
    if G and subprocess.run(["gh", "release", "view", tag, "-R", REPO], capture_output=True).returncode:
        gh("release", "create", tag, "-R", REPO, "--prerelease", "--latest=false", "--title", "Data: " + name, "--notes",
           "Permanent scientific data of Sierra Hotel, not a software release. Do not delete. The list of files with checksums is index.json on the branch `%s`; read with `archive.py pull %s DIR`.\n\nECMWF IFS open data, CC BY 4.0. Nothing here is rewritten." % (name, name))
    with tempfile.TemporaryDirectory() as tmp:
        for g in G:
            f = os.path.join(tmp, "x.tar"); h = bundle(d, g, f); b = "%s-%03d-%s.tar" % (name, len(I["bundles"]) + 1, h[:8]); p = os.path.join(tmp, b); os.rename(f, p); n = os.path.getsize(p)
            for a in range(4):
                try: gh("release", "upload", tag, p, "-R", REPO, "--clobber"); break      # the name contains the checksum: only an interrupted upload of the same bundle can be replaced
                except subprocess.CalledProcessError as e:
                    print("again", b, e.stderr[-200:])
                    if a == 3: raise
                    time.sleep(30 * (a + 1))
            I["bundles"][b] = dict(bytes=n, sha256=h, files=len(g)); I["files"].update({rel: [x, k, b] for rel, x, k in g}); total += n; os.remove(p); print("stored", b, len(g), "files", round(n / 1e6), "MB", flush=True)
    lib = os.path.join(d, "library.json")      # the library's own list must not name a file that would be lost
    if os.path.exists(lib):
        q = [k for k, e in json.load(open(lib))["files"].items() if heavy(k) and I["files"].get(k, [""])[0] != e["sha256"]]
        if q: raise SystemExit("in library.json but not stored: %d files, first %s" % (len(q), q[0]))
    if G:
        m = missing(name, I)
        if m: raise SystemExit("not online with the right checksum, nothing removed: " + ", ".join(m))
    for rel in files(d):
        if heavy(rel): os.remove(os.path.join(d, rel))
    json.dump(I, open(os.path.join(d, "index.json"), "w"), indent=0, sort_keys=True)
    print("%s: %d new bundles, %.0f MB | %d bundles, %d files, %.0f MB" % (name, len(G), total / 1e6, len(I["bundles"]), len(I["files"]), sum(e["bytes"] for e in I["bundles"].values()) / 1e6))
def pull(name, d, only=(), small=True):
    if small:
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", name, "https://github.com/%s.git" % REPO, t], check=True)
            for rel in files(t):
                if rel.startswith(".git/"): continue
                q = os.path.join(d, rel); os.makedirs(os.path.dirname(q) or ".", exist_ok=True); open(q, "wb").write(open(os.path.join(t, rel), "rb").read())
    I = index(d); need = {}
    for rel, (h, n, b) in I["files"].items():
        p = os.path.join(d, rel)
        if only and rel.split("/")[0] not in only or os.path.exists(p) and os.path.getsize(p) == n and sha(open(p, "rb").read()) == h: continue
        need.setdefault(b, set()).add(rel)
    def one(b):
        raw = web("https://github.com/%s/releases/download/data-%s/%s" % (REPO, name, b))
        if sha(raw) != I["bundles"][b]["sha256"]: raise SystemExit("damaged bundle " + b)
        unpack(raw, need[b], I, d)
    with ThreadPoolExecutor(3) as X: list(X.map(one, need))
    print("%s: %d files from %d bundles, all checksums right" % (name, sum(map(len, need.values())), len(need)))
if __name__ == "__main__":
    c, name = sys.argv[1:3]
    if c == "store": store(name, sys.argv[3])
    elif c == "pull": pull(name, sys.argv[3], set(sys.argv[4:]))
    elif c == "pull-large": pull(name, sys.argv[3], set(sys.argv[4:]), small=False)      # the small files are there already
    elif c == "check":
        I = json.loads(web("https://raw.githubusercontent.com/%s/%s/index.json" % (REPO, name))); m = missing(name, I); print(name, len(I["bundles"]), "bundles,", "MISSING " + str(m) if m else "all online"); sys.exit(bool(m))
