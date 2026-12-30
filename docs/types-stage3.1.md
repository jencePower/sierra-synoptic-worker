# Stage 3.1: TRACK-LED types (TYPE-0.2)

**Note (stage 5.1): W Atlantic scores in this report used an area the bulletins only half cover and are too low. See multilevel-stage5.1.md.**

Rules frozen in commit 9db3721 before any new date was seen. Experimental, developer mode only.

## Method
Lead: speed of the detected line along its own normal toward the warmer air, centred over 6 h (signed; movement along the front does not count).
- Error of the track at each point: half the difference between the last and the next 3 hours, at least 0.8 m/s; 2 m/s when only one side matched.
- Support: mean of theta_w trend and geostrophic speed. It differs from well-determined tracks by 1.9 m/s (robust spread, development set).
- Both are weighted by 1/error^2. No track: support alone. Track and trend, or track and geostrophic wind, saying cold against warm: unclear.
- Splits and mergers get a large track error by themselves (the halves disagree), ambiguous matches are rejected, so the support takes over there.

## Windows (development set, 46 dates; share right / macro F1)
3 h 65.7 % / 0.632, 6 h 67.5 % / 0.647. The 6 h window is used.

## Frontogenesis and frontolysis (development set)
Types were least reliable where the front weakens slowly (F/G -0.15 to -0.05 per 3 h: 58-59 % right) and best where it strengthens (69-76 %). Used as evidence, no vote.

## Why fewer warm fronts are recognised
The existing method calls about half of forecasters' stationary fronts "warm" (52 % on the development set, 50 % on the new dates). That finds most warm fronts, but on the 68 new dates only 38 % of what it calls warm is warm.
1. Slow warm fronts: the line hardly moves while the wind blows strongly up over it. They fall inside the 5 kt band and become stationary.
2. All methods agree on "cold" near cyclone centres, where the nearest forecaster line may be another front. No rule on 850 hPa speeds can fix these.

## Validation on 68 completely new dates (12th and 27th of each month), N America and W Atlantic, +3 h
The 12th alone (34 dates, first look): EXISTING 62.1 %, COMBINED 64.9 %, tracked only 62.1 %, TRACK-LED 64.4 %. All 68:

| | classified | right of those | cold found | warm found | stationary found | "warm" is right | cold<->warm |
|---|---|---|---|---|---|---|---|
| EXISTING | 100 % | 58.9 % | 74 % | 82 % | 28 % | 38 % | 12.3 % |
| COMBINED | 98 % | 63.4 % | 71 % | 74 % | 44 % | 46 % | 9.9 % |
| Tracked only | 86 % | 61.8 % | 62 % | 62 % | 36 % | 49 % | 8.8 % |
| TRACK-LED | 97 % | 63.7 % | 70 % | 75 % | 44 % | 47 % | 9.5 % |

Confusion, km (rows: forecaster; columns cold / warm / stationary / unclear)
| | EXISTING | COMBINED | TRACK-LED |
|---|---|---|---|
| cold | 82369 / 12414 / 16830 / 0 | 79230 / 7542 / 21307 / 3534 | 78497 / 7924 / 22450 / 2742 |
| warm | 6374 / 33495 / 1103 / 0 | 7488 / 30213 / 2495 / 776 | 6552 / 30760 / 2600 / 1060 |
| stationary | 18876 / 41308 / 23220 / 0 | 17489 / 28308 / 36938 / 670 | 17374 / 26355 / 37014 / 2661 |

Differences in points, 90 % interval by date (unclear counts as wrong):
| | right | cold<->warm | cold found | warm found | stationary found | "warm" is right |
|---|---|---|---|---|---|---|
| COMBINED - EXISTING | +0.6 .. +5.7 | -4.4 .. -0.6 | -5.9 .. +0.3 | -11.1 .. -5.1 | +10.0 .. +23.2 | +4.3 .. +11.1 |
| TRACK-LED - EXISTING | +0.4 .. +5.7 | -4.6 .. -1.1 | -6.0 .. -0.8 | -10.1 .. -3.2 | +9.5 .. +23.1 | +5.9 .. +12.5 |
| TRACK-LED - COMBINED | -1.9 .. +1.9 | -1.2 .. +0.5 | -3.2 .. +1.8 | -1.0 .. +3.8 | -3.4 .. +3.9 | -0.5 .. +3.9 |

## Conclusion
- The advantage of tracking seen on the earlier 23 test dates did not repeat. TRACK-LED and COMBINED are equal; both beat EXISTING. Tracked only is worse than either.
- The per-point error predicted accuracy on the development set (74 % to 68 %) but not on new dates (62 %, 67 %, 62 %). It is shown as tracking error, not as certainty.
- Live run, 49 steps: cold<->warm jumps between steps 2.6 % EXISTING, 0.6 % COMBINED, 0.5 % TRACK-LED.
