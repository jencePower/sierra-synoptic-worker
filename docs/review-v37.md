# V37 scientific review (31 Dec 2026)

All algorithms frozen at app v36.6. Nothing here is in the feed or the app. `study/review.js` measures, `study/v37/` evaluates (paths point to the working machine).
Europe: DWD, 36 development dates (eutune, eu61), 42 independent dates (eurev, added for this review). N. America and W. Atlantic: NOAA WPC, 65 dates (fresh6, fresh61).
Sealed and unopened: fresh7, eu7.

Precision / recall / CSI by length at 100 and 250 km on the independent dates:

| Product | Europe 100 km | Europe 250 km | N. America CSI 100/250 | W. Atlantic CSI 100/250 |
|---|---|---|---|---|
| RAW OFD | .356 .520 .268 | .588 .803 .514 | .178 .390 | .303 .575 |
| SYN-0.1 | .385 .468 .268 | .606 .740 .500 | .162 .358 | .309 .570 |
| ZONE-AWARE | .396 .488 .280 | .647 .759 .537 | .186 .412 | .321 .603 |
| CONTINUOUS | .400 .490 .282 | .649 .758 .537 | .188 .410 | .318 .600 |
| 925 hPa | .403 .347 .229 | .656 .600 .457 | .176 .331 | .317 .577 |
| SURFACE v36.3 | .407 .337 .226 | .661 .585 .450 | .213 .425 | .331 .612 |
| SURFACE v36.4 | .419 .380 .249 | .679 .643 .493 | .220 .437 | .335 .619 |
| SYSTEMS v36.5 | .422 .392 .255 | .682 .655 .502 | .221 .438 | .340 .632 |
| SYSTEMS v36.6 | .423 .396 .257 | .685 .665 .509 | .223 .439 | .341 .643 |

CONTINUOUS minus SYSTEMS v36.6, CSI 250 km: Europe +.028 [-.001 .060], N. America -.029 [-.061 .002], W. Atlantic -.043 [-.085 .003].

Offline experiment (not a product): pooled candidate lines (850, 925, 700 hPa, 925 hPa vorticity ridges), kept where a gradient-boosted model of all fields says so.
Trained and thresholded on development dates only. Europe independent CSI 100/250: .271/.517 -> .314/.627. N. America (65 train, 65 test dates): .179/.396 -> .256/.537.
Same with thermal evidence only: no gain (Europe 250 km -.016, N. America +.022 [-.009 .052]). Vorticity lines alone with all evidence, Europe .369/.624, W. Atlantic with DWD training .392/.664; N. America no gain at 250 km.
The set of sources was compared on the independent dates too, so the size of the gain needs the sealed dates for confirmation.
