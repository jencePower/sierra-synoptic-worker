# Where the data lives (1 January 2027)

Jens's decision: no extra hosting for now. GitHub builds and holds the feed, Netlify carries the website by hand. The feed address is unchanged.

## What had made the repository large
The Git history was never the problem: every data branch is one commit. 2.75 GB were

| Branch | Size | What |
|---|---|---|
| case-library | 1,743 MB | fields of 359 validation cases |
| eu-archive | 679 MB | fields of 147 European cases |
| gh-pages | 249 MB | the two forecast runs, half of it level files that no chart reads |
| benchmark-2026123000 | 96 MB | 30 December run |

Every update sent its whole branch again: 680 MB twice a day for a few new DWD charts, 1.7 GB for a changed case list (GitHub refuses a push above 2 GB), 250 MB for a new run. The replaced versions stay on GitHub's disks until GitHub cleans up. (`operations-v38.4.md` first blamed the publications with 150 MB each. That was wrong.)

## Now
- **Forecast feed**, branch `gh-pages`: one commit, exactly the two newest complete runs, `latest.json`, `health.json`. An incomplete older run is left out; a third run or a stray file stops the publication. The level files are checked as before and then left out.
- **Permanent data**, releases `data-case-library`, `data-eu-archive`, `data-benchmark-2026123000`: attachments lie outside Git. Bundles carry their checksum in the name and are never replaced; changed contents under a known name are refused. The branches of the same names keep the index with every file's sha256 and the small files (bulletins, DWD fronts, reports).
- **Updates** send only files GitHub does not have (`push_branch.sh`), and nothing when nothing changed.

Read permanent data anywhere, without password: `python3 archive.py pull case-library DIR [case ...]`.
Freeze a new benchmark: put its files on a branch `benchmark-<name>`, add the name to `archives.txt`.

Check of the move: 6,346 files downloaded again from the releases and compared with the old branches: 6,343 identical, 3 updated by the same workflow (two reports and the current DWD chart list), none missing.

## Monitoring
- `ifs/health.json`: one line per publication (size of repository and feed, runs, MB per visitor, what started it), the newest 180.
- Workflow `repo-health`, daily: fails, and GitHub then sends its usual mail, when the repository passes 4 GB, a data branch has more than one commit or 500 MB, the feed has more than two runs or 400 MB, the newest run is older than 22 hours, or an archive bundle is missing or damaged.
- GitHub documents: repository under 1 GB ideal, under 5 GB strongly recommended, 10 GB maximum; push 2 GB; release files under 2 GB each, no limit on total size or traffic.
- Traffic from raw.githubusercontent.com cannot be measured: GitHub shows no counter and names no amount. It may slow down or limit what it finds excessive. Known is the size per visitor: 0.9 to 1.4 MB per region.

## When to look at hosting again
Any one of: HTTP 429 seen by real visitors; FUSION becomes part of the public website; repository above 4 GB although nothing new accumulates; more than two runs wanted.

## Limits
Old versions disappear only when GitHub cleans up; no date is promised and it cannot be started from outside. If the size does not fall, GitHub Support can do it on request.
Releases belong to the repository: deleting the repository deletes them.

## Aviation Feed (added 1 January 2027)
Branch `aviation-feed`: one commit, about 0.3 MB, only the current forecast. Forecasts as issued, METAR reports and comparison records lie in the releases `aviation-verification-YYYY-MM` (about 7 files a day, 60 KB), outside Git. GRIB and KMZ files are never written to the repository. Guide: `aviation/README.md`.
