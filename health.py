#!/usr/bin/env python3
"""Size, traffic and freshness of the feed against GitHub's limits. No extra service, no password.

  python3 health.py note FEEDDIR    after a build: adds one line to ifs/health.json (the newest 180 publications, travels with the feed)
  python3 health.py check           once a day: measures what is online, writes a summary, and fails (= GitHub sends its usual mail) when something needs attention

GitHub's documentation (read 1 Jan 2027): repository ideally under 1 GB, strongly recommended under 5 GB, at most 10 GB; one push at most 2 GB;
release files under 2 GB each, no limit on their total size or traffic. For raw.githubusercontent.com GitHub publishes no traffic number and no
counter: it slows down (HTTP 429) or limits what it finds excessive. So traffic is stated as MB per visitor, not as measured traffic."""
import sys, os, json, gzip, time, datetime, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import archive as A
WARN, LIMIT, FEED_MB, AGE_H, KEEP = 4000, 10000, 400, 22, 2     # MB, MB, MB, hours since the newest run's start time, runs
def repo_mb():
    try: return round(json.loads(A.web("https://api.github.com/repos/" + A.REPO))["size"] / 1024)
    except Exception as e: print("repository size not readable:", e); return None
def start_mb(read, M):
    """what one visitor loads, compressed as it travels: list of files, fronts and map fields of one region; and one time step"""
    z = lambda b: len(gzip.compress(b, 6)) / 1e6; m = z(read("latest.json")); out = {}
    for R, G in M["regions"].items():
        s = G["steps"][len(G["steps"]) // 2]; out[R] = dict(start=round(m + sum(z(read(G[k]["file"])) for k in ("fronts", "base") if k in G), 2), full_step=round(z(read(s["file"])) + (z(read(s["vert"]["file"])) if "vert" in s else 0), 2))
    return out
def note(feed):
    M = json.load(open(feed + "/latest.json")); p = feed + "/health.json"; H = json.load(open(p)) if os.path.exists(p) else dict(schema=1, about="one line per publication; sizes in MB", log=[])
    runs = sorted(d for d in os.listdir(feed) if os.path.isdir(os.path.join(feed, d)))
    e = dict(t=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), run=M["run"], by=os.environ.get("GITHUB_EVENT_NAME", "local"), runs=runs, repo_mb=repo_mb(), feed_mb=round(sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(feed) for f in fs) / 1e6),
             visitor_mb=start_mb(lambda f: open(os.path.join(feed, f), "rb").read(), M))
    H["log"] = (H["log"] + [e])[-180:]; json.dump(H, open(p, "w"), indent=0); print("health", e)
def check():
    raw = "https://raw.githubusercontent.com/%s/" % A.REPO; L, bad = [], []; say = lambda ok, t: (L.append(("✅ " if ok else "❌ ") + t), ok or bad.append(t))
    size = repo_mb()
    if size is not None: say(size < WARN, "Repository %.2f GB (warning at %.0f GB, GitHub's recommended maximum %.0f GB)" % (size / 1000, WARN / 1000, LIMIT / 1000))
    live = 0
    with tempfile.TemporaryDirectory() as t:
        u = "https://github.com/%s.git" % A.REPO
        for b in [x.split("refs/heads/")[1] for x in subprocess.run(["git", "ls-remote", "--heads", u], check=True, capture_output=True, text=True).stdout.splitlines()]:
            d = os.path.join(t, b); subprocess.run(["git", "clone", "-q", "--bare", "--single-branch", "--branch", b, u, d], check=True); n = sum(os.path.getsize(os.path.join(p, f)) for p, _, fs in os.walk(d) for f in fs) / 1e6; live += n
            c = int(subprocess.run(["git", "-C", d, "rev-list", "--count", "HEAD"], capture_output=True, text=True).stdout); say(n < 500 and (b in ("main", "aviation-dev") or c == 1), "Branch %s: %.0f MB, %d commit%s" % (b, n, c, "" if c == 1 else "s"))
            if b == "gh-pages":
                f = subprocess.run(["git", "-C", d, "ls-tree", "-r", "-l", "HEAD"], capture_output=True, text=True).stdout.splitlines(); runs = sorted({x.split("\t")[1].split("/")[1] for x in f if x.count("/") == 2}); mb = sum(int(x.split()[3]) for x in f) / 1e6
                say(len(runs) <= KEEP, "Feed holds %s" % " and ".join(runs)); say(mb < FEED_MB, "Feed %.0f MB unpacked" % mb)
    L.append("In use now %.2f GB; anything above that is old versions, which GitHub removes on its own schedule" % (live / 1000))
    try:
        M = json.loads(A.web(raw + "gh-pages/ifs/latest.json")); age = (time.time() - datetime.datetime.strptime(M["run"][:13], "%Y-%m-%dT%H").replace(tzinfo=datetime.timezone.utc).timestamp()) / 3600
        say(age < AGE_H, "Newest run %s, %.0f h old (normal: 8 to 20)" % (M["run"], age)); v = start_mb(lambda f: A.web(raw + "gh-pages/ifs/" + f), M); w = max(x["start"] for x in v.values())
        L.append("One visitor loads " + ", ".join("%s %.1f MB" % (k, x["start"]) for k, x in v.items()) + " at the start; a full step in Front Lab up to %.1f MB. 1,000 visitors a day on one region: about %.0f GB a month" % (max(x["full_step"] for x in v.values()), w * 30))
    except Exception as e: say(False, "Feed not readable: %s" % e)
    try:      # Aviation Feed: one mail a day at most, the feed itself ends quietly with warnings
        V = json.loads(A.web(raw + "aviation-feed/v1/index.json")); now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        for k, e in V["sources"].items(): t = e.get("run_utc") or e.get("issued_utc"); say(bool(t) and now < e["stale_after_utc"], "Aviation Feed, %s: %s" % (k, t or "no data"))
        W = json.loads(A.web(raw + "aviation-feed/v1/validation.json")); d = W["days"][-1] if W["days"] else "none"; say(d >= time.strftime("%Y-%m-%d", time.gmtime(time.time() - 3 * 86400)), "Aviation Feed, newest day compared with METAR: %s" % d)
    except Exception as e: say(False, "Aviation Feed not readable: %s" % e)
    for n in [x.strip() for x in open(os.path.join(HERE, "archives.txt")) if x.strip() and x[0] != "#"]:
        try: I = json.loads(A.web(raw + n + "/index.json")); m = A.missing(n, I); say(not m, "Archive %s: %d files, %.0f MB in %d bundles%s" % (n, len(I["files"]), sum(e["bytes"] for e in I["bundles"].values()) / 1e6, len(I["bundles"]), ", MISSING " + ", ".join(m) if m else ", all online with the right checksum"))
        except Exception as e: say(False, "Archive %s not readable: %s" % (n, e))
    print("\n".join(L))
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write("## Feed health\n\n" + "\n".join("- " + x for x in L) + "\n")
    for x in bad: print("::error::" + x)
    sys.exit(bool(bad))
if __name__ == "__main__": note(sys.argv[2]) if sys.argv[1] == "note" else check()
