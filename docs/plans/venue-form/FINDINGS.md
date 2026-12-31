# Home and away form of players: findings

## Answer

1. **A player's own home/away split does not carry on.** For midfielders and forwards the slope of the later split on the earlier one is -0.07 (95% range -0.20 to +0.06) within a season, and -0.04 (-0.15 to +0.06) from one season to the next. A slope of 1 would mean a split repeats in full, 0 that it says nothing.
2. **Using the split does not improve forecasts.** Every share of it that we tried made the forecasts of midfielders and forwards slightly worse or left them the same, captain candidates included.
3. **Haaland is not poor away beyond the ordinary home effect.** He scores less away than at home, as most players do. After the league home effect and the opponent are taken out, his expected goals and assists are level: 0.89 per 90 at home, 0.92 away, over 130 starts.
4. **The skew idea does not hold.** His best two matches make up no more of his points than those of other premium attackers, and no opponent or group of weak opponents makes his total.

By the plan's reading rule the range includes 0, so nothing about a player's own split should drive a decision. The home effect that applies to everybody is real, and the model already has it.

## How it was measured

- Past seasons 2022/23 to 2025/26. In 2022/23 the files have no expected goals (xG) or starts before round 17, so the xG tests use rounds 17 to 38 of that season.
- xG plus xA (expected assists) per 90 minutes, in starts only. Each match is divided by the league home or away level of that season and by how much xG the opponent gives up.
- A player needs at least 4 starts at home and 4 away in each of the two periods compared.
- Splits are compared with the average split of the same position in the same season. A home effect shared by a position therefore does not count as a player's own.
- Ranges come from drawing whole players again. Drawing whole club seasons again gives nearly the same ranges.
- The minimum number of starts, the way ratings are fitted and the shares tested in question 2 were not in the plan. They were set in the scripts before the first results were seen.

## 1. Does the split carry on?

Slope for xG plus xA per 90:

| Position | First half of a season to the second | n | One season to the next | n |
|---|---|---|---|---|
| Defenders | -0.02 (-0.24 to +0.17) | 221 | +0.01 (-0.14 to +0.15) | 226 |
| Midfielders | +0.01 (-0.15 to +0.16) | 266 | -0.01 (-0.13 to +0.09) | 271 |
| Forwards | -0.25 (-0.50 to -0.00) | 64 | -0.12 (-0.34 to +0.08) | 54 |
| Midfielders and forwards | **-0.07 (-0.20 to +0.06)** | 330 | **-0.04 (-0.15 to +0.06)** | 325 |
| All three | -0.06 (-0.18 to +0.05) | 551 | -0.03 (-0.13 to +0.05) | 551 |

`n` counts pairs of splits. A player can give more than one.

- From two or three earlier seasons together to the next one: +0.03 (-0.17 to +0.17) for midfielders and forwards, 212 pairs. This is the test with the most matches behind each split.
- On points instead of xG plus xA, midfielders and forwards: +0.08 (-0.04 to +0.20) within a season, -0.03 (-0.14 to +0.09) between seasons.
- Goalkeepers on points: +0.03 (-0.25 to +0.35) within a season, -0.18 (-0.36 to +0.01) between seasons.
- The forwards' slope just below 0 rests on 44 players and is one of many figures here. With whole club seasons drawn again its range includes 0. We read nothing into it.

### How much of a split to believe

Midfielders and forwards. The best estimate, and in brackets the most the 95% range allows:

| Matches played | From the halves of a season | From one season to the next | From two or three seasons to the next |
|---|---|---|---|
| 10 | 0% (4%) | 0% (3%) | 1% (7%) |
| 15 | 0% (6%) | 0% (4%) | 1% (10%) |
| 20 | 0% (7%) | 0% (6%) | 2% (13%) |
| 38 | 0% (13%) | 0% (10%) | 4% (22%) |
| 76 | 0% (23%) | 0% (18%) | 7% (36%) |
| 150 | 0% (37%) | 0% (30%) | 13% (52%) |

### In points

One unit of xG plus xA goes with 5.6 points for a midfielder and 4.9 for a forward.

| Attacker whose earlier split is one standard deviation from average | Home less away | Against his own mean, each match |
|---|---|---|
| Within a season | -0.06 (-0.18 to +0.05) | -0.03 (-0.09 to +0.03) |
| One season to the next | -0.03 (-0.11 to +0.04) | -0.01 (-0.06 to +0.02) |

The plan's smallest effect that matters is 0.25 points a match. Both readings are well below it. If lasting splits exist at all, the top of the ranges puts their standard deviation at about 0.1 points a match either way.

**Haaland now.** His split this season is 0.31 per 90 in favour of home, over 15 starts. At most 10% of that may be believed: under 0.2 points between a home and an away match, or 0.1 either way. His split over all 130 starts is 0.03 in favour of away, which is worth less than 0.1 points even at the highest share the ranges allow. The adjustment to make for him is 0.

### Is the league home effect in the model right?

Club xG per match:

| Season | Home | Away | Home over away |
|---|---|---|---|
| 2022/23, from round 17 | 1.68 | 1.33 | 1.26 (1.12 to 1.41) |
| 2023/24 | 1.78 | 1.37 | 1.30 (1.19 to 1.43) |
| 2024/25 | 1.53 | 1.37 | 1.12 (1.02 to 1.23) |
| 2025/26 | 1.55 | 1.26 | 1.23 (1.13 to 1.34) |
| Four seasons | 1.63 | 1.33 | **1.22 (1.16 to 1.28)** |
| 2026/27, rounds 1 to 15 | 1.68 | 1.37 | 1.22 |
| The model | 1.54 | 1.33 | 1.16 |

The away figure is right. The home figure looks slightly low. The model's ratio lies just below the four-season range, and seasons differ a lot. A ratio of 1.22 would move a typical attacker by about 0.05 points a match and Haaland by about 0.1. This is a possible candidate for the model gate, not a finding to act on.

**By position there is no difference.** Home over away, with opponents taken out: defenders 1.22 (1.15 to 1.30), midfielders 1.22 (1.17 to 1.28), forwards 1.23 (1.15 to 1.32). One home effect for all positions is right.

## 2. Does the split improve forecasts?

Each start from 2022/23 to 2025/26 was forecast from earlier rounds only: 11,076 starts of midfielders and forwards. The plain forecast has the player's rate, the league home effect and the opponent. The other adds a share of his own split. Change in squared error of points; below 0 would be better:

| Share of the split used | Midfielders and forwards | Ten best forecasts of each round | Five best |
|---|---|---|---|
| None (check) | 0 exactly | 0 exactly | 0 exactly |
| 10% at 38 matches | +0.001 (-0.003 to +0.005) | +0.01 (-0.01 to +0.04) | +0.01 (-0.04 to +0.05) |
| 25% at 38 matches | +0.005 (-0.005 to +0.015) | +0.03 (-0.03 to +0.10) | +0.02 (-0.09 to +0.12) |
| 50% at 38 matches | +0.015 (-0.004 to +0.035) | +0.07 (-0.06 to +0.19) | +0.03 (-0.17 to +0.23) |
| All of it | **+0.091 (+0.043 to +0.140)** | +0.25 (-0.07 to +0.57) | +0.14 (-0.38 to +0.66) |
| Share learned on the other seasons | +0.009 (+0.001 to +0.016) | +0.03 (-0.01 to +0.07) | +0.03 (-0.05 to +0.11) |
| Squared error of the plain forecast | 10.34 | 19.56 | 21.07 |

- Trusting a split in full makes forecasts clearly worse.
- With defenders included, the 10% share reads -0.0004 (-0.0032 to +0.0024): no difference.
- A split from the current season only does no better.
- Choosing the captain with the split changed 4 to 37 of 114 rounds. The change in his points was between -0.30 and +0.04 a round, and every range includes 0. This part is exploratory and too small to show a modest gain or loss.

## 3. Haaland

### Matches

Every appearance counts, substitute appearances included. A blank is 2 points or fewer.

| Season | Venue | Matches | Mean | Median | 5+ | 10+ | Blanks | xG+xA per 90 |
|---|---|---|---|---|---|---|---|---|
| 2022/23 | Home | 18 | 8.9 | 6 | 13 (72%) | 7 | 3 | 1.09 |
| 2022/23 | Away | 17 | 6.5 | 6 | 12 (71%) | 4 | 5 | 0.87 |
| 2023/24 | Home | 16 | 7.3 | 6.5 | 10 (62%) | 4 | 6 | 1.10 |
| 2023/24 | Away | 15 | 6.7 | 5 | 9 (60%) | 4 | 5 | 1.14 |
| 2024/25 | Home | 14 | 6.8 | 5.5 | 9 (64%) | 4 | 5 | 0.86 |
| 2024/25 | Away | 17 | 5.1 | 5 | 9 (53%) | 1 | 8 | 0.73 |
| 2025/26 | Home | 17 | 7.1 | 6 | 10 (59%) | 6 | 6 | 0.91 |
| 2025/26 | Away | 18 | 6.6 | 7 | 11 (61%) | 4 | 7 | 0.82 |
| **Past four** | **Home** | 65 | 7.6 | 6 | **42 (65%)** | 21 (32%) | 20 (31%) | 0.98 |
| **Past four** | **Away** | 67 | 6.2 | 6 | **41 (61%)** | 13 (19%) | 25 (37%) | 0.88 |
| **2026/27, rounds 1-15** | **Home** | 8 | 6.0 | 6 | **5 (62%)** | 1 | 3 | 1.05 |
| **2026/27, rounds 1-15** | **Away** | 7 | 7.6 | 8 | **6 (86%)** | 1 | 1 | 0.60 |

xG for 2022/23 is from round 17 on. Points in 2025/26 and 2026/27 include defensive contributions, so they are not fully comparable with earlier seasons.

This season, match by match:

| Round | Opponent | Points | Goals | xG+xA |
|---|---|---|---|---|
| 1 | Bournemouth (H) | 2 | 0 | 0.76 |
| 2 | Crystal Palace (A) | 13 | 2 | 0.66 |
| 3 | Coventry City (H) | 9 | 1 | 1.54 |
| 4 | Man Utd (A) | 9 | 1 | 0.88 |
| 5 | Sunderland (H) | 6 | 1 | 1.11 |
| 6 | Liverpool (A) | 6 | 1 | 0.41 |
| 7 | Ipswich Town (H) | 13 | 2 | 1.10 |
| 8 | Aston Villa (A) | 8 | 1 | 0.40 |
| 9 | Brighton (H) | 2 | 0 | 0.55 |
| 10 | Nott'm Forest (A) | 2 | 0 | 0.52 |
| 11 | Fulham (H) | 2 | 0 | 1.08 |
| 12 | Arsenal (A) | 9 | 1 | 0.40 |
| 13 | Leeds (H) | 8 | 1 | 0.58 |
| 14 | Brentford (A) | 6 | 1 | 0.84 |
| 15 | Chelsea (H) | 6 | 1 | 1.71 |

### Is he poor away?

No. Over the past four seasons he scored 1.35 points a match more at home, with a range from -0.34 to +3.10. Shuffling his home and away labels gives a gap that large 15% of the time. The league home effect alone would give a player with his output a gap of about 0.9.

He reaches 5 points almost as often away as at home. What he has more of at home is matches of 10 or more. This season his points are better away and his xG plus xA is better at home. That is what small samples look like.

### Do one or two matches or opponents make his total?

| Season | Total | Best match | Best two, share | Mean | Mean without best | Mean without best two | Median |
|---|---|---|---|---|---|---|---|
| 2022/23 | 272 | 23 | 15% | 7.8 | 7.3 | 7.0 | 6 |
| 2023/24 | 217 | 21 | 19% | 7.0 | 6.5 | 6.1 | 6 |
| 2024/25 | 181 | 17 | 19% | 5.8 | 5.5 | 5.1 | 5 |
| 2025/26 | 239 | 16 | 13% | 6.8 | 6.6 | 6.3 | 6 |
| 2026/27, 15 matches | 101 | 13 | 26% | 6.7 | 6.3 | 5.8 | 6 |

The share is larger this season only because there are fewer matches.

The three attackers with the most points beside him over the four past seasons:

| Past four seasons | Mean | Best two of a season, share | Two best opponents, share of points | Same, by chance | Mean without those two opponents |
|---|---|---|---|---|---|
| Haaland | 6.9 | 13-19% | 16% (West Ham, Man Utd) | 16% | 6.6 |
| Salah | 6.8 | 11-16% | 15% | 16% | 6.5 |
| Watkins | 5.1 | 13-19% | 15% | 16% | 4.8 |
| Fernandes | 5.3 | 13-20% | 14% | 16% | 5.0 |

"By chance" shuffles a player's points over his own matches. Haaland's two best opponents took 11% of his matches.

Weak opponents do not drive his total either. Clubs are ranked by goals conceded that season, matches against his own club left out:

| Haaland, past four seasons | Matches | Mean | 5+ | Share of his points |
|---|---|---|---|---|
| Six weakest defences | 42 | 6.7 | 67% | 31% |
| Seven in the middle | 49 | 6.9 | 59% | 37% |
| Six best defences | 41 | 7.1 | 63% | 32% |

With about 40 matches in each group this cannot show that the opponent does not matter. It does show that his record is not built on weak sides.

## Checks

- No change reads exactly 0.
- Shuffled home and away labels: average slope -0.002 within a season, +0.010 between seasons, both within what chance gives.
- A planted lasting split of 0.25 points a match either way is found: slope +0.18 (+0.07 to +0.31) within a season, +0.30 (+0.19 to +0.39) between seasons. An effect of the size that matters would have shown.
- A second script with its own reading of the files, a simpler opponent adjustment and a formula for the range gives -0.06 (-0.19 to +0.08) and -0.02 (-0.13 to +0.08).
- Asking for 3, 6 or 8 starts at each venue never gives a slope clearly above 0.
- This season's points per player and round agree with the round results of `fpl/study.py`.

## Limits

- Only starts are tested, because starts are what we pick for. Nothing here says whether a player starts or plays fewer minutes away.
- The lasting split of one single player cannot be ruled out. The test says that such splits are rare or small across players, so one seen in a single player is most likely chance.
- The captain-only test has wide ranges. It rules out a large gain, not a small one. The conclusion for captains rests mainly on the slope.
- The forecasts in question 2 are a simple stand-in for our model, not the model itself.
- Penalties are part of xG and could not be separated.
- The match files are from a third party. Ten rows were exact duplicates and were dropped, as were the assistant managers of 2024/25. Each season has 380 fixtures with both sides present.
- Players are matched across seasons by name. Changed spellings were joined only when unique, so some players are missing from the season-to-season test.

## Recommendation

- No model setting, tie-break or printed reading for a player's own home/away form.
- Keep choosing captains on expected points, which already count venue and opponent.
- Optional: test a home base nearer 1.63 as a candidate for the model gate.

## Running it again

`<past>` holds `merged_gw_<season>.csv` and `teams_<season>.csv` for each past season.

```
uv run python docs/plans/venue-form/this_season.py <now>       # from the repository root
cd <another folder>
uv run --project <repo> python -I <repo>/docs/plans/venue-form/persistence.py <past>
uv run --project <repo> python -I <repo>/docs/plans/venue-form/forecast.py <past>
uv run --project <repo> python -I <repo>/docs/plans/venue-form/recheck.py <past>
uv run --project <repo> python -I <repo>/docs/plans/venue-form/haaland.py <past> <now>
```
