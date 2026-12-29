# Studies of past gameweeks

`fpl/study.py` holds ready-made blocks for a script that asks a question about past gameweeks. The script then holds only its own logic. Studies are never part of the weekly cycle, and never decide a model setting: that is for `fpl backtest --record-all`.

## Before you start

Write `docs/plans/<study>/PLAN.md` and commit it: the question, the comparison, the main measure, the smallest effect that would matter, and how each result will be read. Check that the open rounds could show an effect of that size. If they could not, do not run the study. Run it in its own worktree.

## The blocks

`study = open_study("docs/plans/<study>/PLAN.md")` refuses to open without a plan. Then:

| Call | Gives | Take care |
|---|---|---|
| `study.week(gw)` | a gameweek from GW3 on, from its decision commit: `blend` (player id to an `objective.Row` with `price`, `status`, `ep_gw`, `p_start_gw`), `scored` (ids with a forecast), `band`, `commit` | Prices are in tenths (55 is £5.5m). A player nobody forecast has EP 0 and status `unscored`. |
| `study.prior_only(gw)` | rows like `blend`, for the second reading of a transfer search | The first call takes several seconds. |
| `study.results(round)` | player id to `total_points`, `minutes`, `starts` and other stats | A player missing from it did not play. |
| `study.forecasts(first, last)` | one row per player, decision week and week ahead: `week`, `round`, `ahead`, `player`, `ep`, `p_start`, `points`, `minutes`, `starts` and more | `points` is None while a round is closed. `starts` is 2 when he started twice in a double gameweek. |
| `study.account(gw)` | `squad`, `paid`, and `market` with `sell`, `bank`, `free_transfers` | It is the squad owned before that week's transfers. In a free hit week it is the squad owned, not the fifteen fielded. |
| `study.field(week, squad, round=n)` | `score` (with `points`), `by_player`, `picks` | The lineup comes from the week you pass. `round` is a gameweek, not a number of weeks ahead. Budget and club limit are yours to check. |
| `study.history` | past matches, for functions that take a `History` | When it refuses a round it prints a fetch command. Do not run it: the round is closed. |
| `selling_price(paid, now)` | what a player sells for | |
| `estimate(units)`, `difference(a, b)` | `mean`, `low`, `high`, `n`: a mean, or the difference of two, with a 95% range | See "Ranges". |

- `prior_only` is today's model: it follows the code, not the date of the decision. It reads past matches from the season store, as `fpl objective` does by default. The week weights in the rows are the ones `objective` reads from the files of that decision, unless `HORIZON_WEIGHTS` in `fpl/objective.py` is set.
- The mappings are read-only and cannot be pickled. Copy one with `dict(...)` to change or save it.

## Example

It shows the calls, not a finding: our squad was chosen on the newer forecast, which favours that forecast.

```python
from fpl.study import Unit, estimate, open_study

study = open_study("docs/plans/my-study/PLAN.md")


def against_this_weeks_forecast(age):
    """Points of our squad when its lineup is picked from a forecast `age` weeks old."""
    units = []
    for gw in range(4, study.last_round + 1):
        squad = study.account(gw).squad
        fresh = study.field(study.week(gw), squad, round=gw).score.points
        older = study.field(study.week(gw - age), squad, round=gw).score.points
        units.append(Unit(share=older - fresh, player=gw, gw=gw))
    return estimate(units)


print("no change (must be 0):", against_this_weeks_forecast(0))
print("forecast one week old:", against_this_weeks_forecast(1))

errors = [Unit(share=row.points - row.ep, player=row.player, gw=row.round)
          for row in study.forecasts() if row.ahead == 3 and row.points is not None]
print("points less forecast, three weeks ahead:", estimate(errors))
```

A transfer search and a chip, continuing the script:

```python
from fpl.fielded import score_lineup
from fpl.plan_search import search_plans

week, account = study.week(3), study.account(3)

search = search_plans(account.squad, account.market, week.blend, study.prior_only(3),
                      band_low=week.band)
print("transfers:", search.recommended.moves if search.recommended else search.reason)

fielded = study.field(week, account.squad, round=3)
positions = {pid: week.blend[pid].position for pid in account.squad}
chip = score_lineup(fielded.picks, study.results(3), positions, chip="3xc")  # or "bboost"
print("points:", fielded.score.points, "with Triple Captain:", chip.points)
```

- Always pass `band_low=week.band`. Without it the search still runs, and in some weeks it gives another plan, with no error.
- This is the search with the plain bar: `fpl objective` adds the form conditions and the plan door.
- Take the positions from the rows. Plain numbers give a wrong score without an error.

## Ranges

A `Unit` is one value (`share`, in any unit), with the `player` and the `gw` whose luck it shares.

- `estimate` gives the mean per unit. For a figure per gameweek, add a gameweek's units up first and pass one unit per gameweek, with the gameweek as both `player` and `gw`.
- The same `player` number on every unit gives no range. With fewer than ten players or gameweeks, do not trust the range.
- Forecasts of one round made in several weeks share that round's luck: put the round in `gw`. To allow for luck shared by a club, pass the club as `player`.
- For swaps, never number the pair: the range comes out far too narrow. Reduce to one value per gameweek, or run it once by bought and once by sold player and report the wider range, saying that it is still somewhat narrow.

## Checks every study needs

- A change that does nothing must read exactly 0.
- A change known to be harmful must lose.
- Work out the key number a second time without this module, because every study shares its faults.

## Closed rounds

Results are open through `study.last_round`, the last round the model gate has released. Later results, and gameweeks decided with them in view, are refused, and no argument changes that. This stops slips, not intent:

- Do not open the raw files, the season store or the calibration ledgers of a closed round yourself.
- Do not rebuild forecasts under a model setting that still waits for its first verdict in `data/model/gates/manifest.toml`. Comparing them with results would spoil that verdict.
- Every study reuses the same open rounds, and nothing corrects for that.

## The log

The first result a study reads adds a line to `data/studies/opened.jsonl`: the plan, its fingerprint, whether git holds that text, and the last released round. A changed plan adds another line and prints a warning. Commit the line with the study, and when two branches both added lines, keep both; until they merge, neither sees the other's.
