# EP model — the arithmetic behind players-{pos}.json

`fpl ep` turns the player analyst's judgment into expected points. The analyst
decides *who plays and how much to trust each player's history*; the command
does every multiplication. Four positions share one formula and one constants
table, so a term can never be implemented differently for DEF than for MID.

```
inputs-{pos}.json  (analyst judgment)  ─┐
fixtures.json      (fixture analyst)   ─┼─►  fpl ep  ─►  players-{pos}.json
cached bootstrap + season store        ─┘              (schema calibrate reads)
```

Each player's match history comes from the season store by default: a local
SQLite file built from data/raw (§4). `--history-from summaries` reads gw N's
cached element summaries instead.

Local-only: cached snapshots and the season store, no network, no
credentials. Output is derived —
regenerating it from the same inputs is safe until the gameweek is decided
(§4).

## 1. Formula

For each player and each gameweek `g` in the 6-GW window `[N, N+5]`:

```
EP(g) = p_start(g) × Σ_fixtures_in_g  [ appearance + attack + clean_sheet
                                          + goals_conceded + defcon + saves
                                          + bonus + cards ]
```

A blank gameweek contributes 0, a double gameweek two fixture terms. Sub
appearances without a start are ignored (v1 simplification).

| Term | Expression | Positions |
|---|---|---|
| appearance | `1 + P60` | all |
| attack | `(xg90 × goal_pts + xa90 × assist_pts) × mps/90 × attack_mult(fixture)` | all |
| clean_sheet | `p_cs × cs_pts × P60` | GKP, DEF, MID |
| goals_conceded | `−E[floor(GC/2)]`, `GC ~ Poisson(λ_def × mps/90)` | GKP, DEF |
| defcon | `2 × P(hit) × defcon_minutes_factor(mps)` | DEF, MID, FWD |
| saves | `E[floor(S/3)] + pen_save_tail`, `S ~ Poisson(saves90 × mps/90 × saves_mult(fixture))` | GKP |
| bonus | `bonus_per_start × bonus_adjust[pos]` | all |
| cards | `−yellow90 × mps/90` | all |

Where:

- `attack_mult(fixture) = lambda_att / (base_mean × ATT_club) × attack_mult_override`.
  Dividing by the club's own attack index avoids double-counting it — the
  player's xG rate already embeds it.
- `saves_mult(fixture) = lambda_def / base_mean`. `λ_def` is the opponent's
  expected goals, `base × ATT_opp × DEFW_club` (§6), so it carries the
  keeper's own club's defence. His `saves90` carries it too: a keeper behind a
  leaky defence faces more shots and makes more saves. The club's DEFW is
  therefore counted twice, which `attack_mult` avoids on the attack side by
  dividing by ATT_club. See "Saves and the club's defence" below.
- `base_mean = (base_lambda.home + base_lambda.away) / 2` from fixtures.json.
- `P60 = P(≥ 60 minutes | start)`, interpolated from minutes-per-start:
  `(50, 0.25) (60, 0.50) (70, 0.80) (80, 0.95) (88, 1.00)`.
- `defcon_minutes_factor`: `(45, 0.0) (60, 0.65) (90, 1.0)`.
- Step functions (saves per 3, goals conceded per 2) are true Poisson
  expectations of the floor, never linearised.

### Saves and the club's defence

The setting `saves_club_normalise` divides the saves multiplier by the
keeper's own club's DEFW, as `attack_mult` divides by ATT_club:
`saves_mult(fixture) = lambda_def / (base_mean × DEFW_club)`. What is left is
the opponent's attack and the venue. DEFW_club is the current rating of the
club the keeper plays for now, from fixtures.json.

It does not correct a prior `saves90` earned at another club. Past seasons
in `history_past` do not say which club the player played for, and
fixtures.json rates only this season's clubs, so a keeper who moved keeps his
old club's defence in his prior and has his new club's DEFW divided out.
Trafford's prior from Burnley, applied at Leeds, is that case.

The normalisation is off (`SAVES_CLUB_NORMALISE = False`). The `saves-club`
gate (data/model/gates/saves-club.json) found it made goalkeeper predictions
slightly better, but the gain over all players was too small and too
uncertain to ship under the rules of the time (§8). The numbers are in the
gate table in §8.
While it is off, the `model` digest leaves the setting out, so players files
keep the digest they had before the setting existed.

### Scoring constants (2026/27)

| | GKP | DEF | MID | FWD |
|---|---|---|---|---|
| goal | 6 | 6 | 5 | 4 |
| assist | 3 | 3 | 3 | 3 |
| clean sheet | 4 | 4 | 1 | 0 |
| goals conceded, per 2 | −1 | −1 | 0 | 0 |
| saves, per 3 | 1 | 0 | 0 | 0 |
| DefCon threshold (2 pts) | none | CBIT ≥ 10 | CBIT+rec ≥ 12 | CBIT+rec ≥ 12 |
| bonus_adjust (BPS changes: GK save BPS up, CBI rate cut) | 1.10 | 0.90 | 1.00 | 1.00 |
| pen_save_tail per fixture | 0.10 | — | — | — |

`bonus_adjust` values are v1 ASSUMPTIONS for the 26/27 BPS changes; the retro
calibrates them.

## 2. Rates: prior, current, blend

Per player the command derives per-90 rates `xg90 xa90 dc90 saves90 yellow90`
plus `bonus_per_start` and `minutes_per_start` (mps). Pooled rows that record
no start (substitute-only spells, seasons predating the `starts` field) say
nothing about how long the player lasts once he starts, so mps then comes from
the league mean rather than from 90.

1. **Prior** — element-summary `history_past`, most recent PL seasons pooled
   until ≥ 900 minutes or two seasons, minutes-weighted. Shrunk toward the
   position league mean: `rate = (obs × M + league × K) / (M + K)` with
   `M` = prior minutes, `K = 450`. No PL history → `M = 0` → league mean,
   `prior_source = league_mean`.
2. **Current** — element-summary `history` rows with minutes > 0, this season.
   Recent matches weigh more: the latest played match weighs 1 and each
   older one 0.5^(age / 3), where age counts played matches, not rounds
   (`HALF_LIFE_MATCHES = 3`). A match three played matches back weighs 0.5,
   six back 0.25. An injured player's older matches keep their weight,
   because rounds he missed do not age them. The weights apply to xG, xA,
   DefCon, saves and yellow cards. Bonus per start, minutes per start and
   the minutes that set the blend weight (step 3) stay unweighted. No match
   is adjusted for its opponent.
   - The half-life is a user override, not a gate pass: under the
     old rules it failed its gate on effect size only (§8, `data/model/gates/overrides.toml`).
   - `recency` also tried dividing each match's xG and xA by how hard its
     opponent was to score against; that did not beat the plain rate.
   - `saves-adjust` tried the same opponent adjustment for a goalkeeper's
     saves; that did not beat it either.
   - `effective-minutes` sets the blend weight from the recency-weighted
     minutes rather than the raw ones. Its records could not test it: they
     ran with no half-life, so every match weighed 1, the weighted minutes
     equalled the raw minutes and the variant predicted exactly what the
     baseline did (ΔMAE 0 on every line). Now that a half-life ships it can
     be tested, and the first look of the gate judges it (§8).
   - The opponent ratings used to adjust a past match are round N's, from
     `fixtures.json`. By GW7 they already include that match at a weight of
     about 1/10: the match influences its own adjustment a little, but no
     later result leaks in.
   - For rounds 3–6 those ratings were written by the LLM fixture analyst,
     before `fpl fixtures-rate` existed, so the gate judged the adjustment on
     ratings that production no longer produces.
3. **Blend** — `w_prior = max(0.2, 600 / (600 + current_minutes))`:
   0 min → 1.00, 90 → 0.87, 180 → 0.77, 450 → 0.57, 900 → 0.40, floor 0.20.
   `rate = w_prior × prior + (1 − w_prior) × current`.
   K = 600 is the value the `prior-weight` gate kept: the backtest's sweep did
   not beat it by enough to ship (§8). Worked example:
   <!-- example: prior_weight minutes=180 -->
   a player with 180 current minutes gets `w_prior = 600 / 780 = 0.77`.
   The floor is untested until players pass about 700 current minutes.
   A setting that is off, `blend_k_history_low` (`BLEND_K_HISTORY_LOW = None`),
   would make K depend on how much Premier League history the prior pools:
   `K = K_low + (600 − K_low) × M / (M + 450)`, with `M` the prior minutes
   from step 1. A player with no history gets `K_low`; a player with one full
   season (3420 minutes) gets about 540 when `K_low` is 100. The floor still
   applies. It cannot be set together with `blend_k_no_history`, which also
   sets K for a player with no history. The first look of the gate judges it at 300 (§8).
4. **League mean** — pooled from the past seasons of the position's players
   whose history `ep` reads, counting those with ≥ 900 prior minutes (≥ 8
   players needed). From the season store those players are the ones
   shortlisted in the gw N bootstrap plus the inputs ids; with
   `--history-from summaries` they are the players with a cached summary in
   gw N. Otherwise the v1 fallback table below, with a warning that names the
   command to fetch more summaries. `bonus_per_start` is the exception: see Bonus below.

| fallback per-90 | GKP | DEF | MID | FWD |
|---|---|---|---|---|
| xg90 | 0.00 | 0.07 | 0.18 | 0.40 |
| xa90 | 0.00 | 0.08 | 0.15 | 0.12 |
| dc90 | 0.0 | 8.5 | 7.0 | 3.5 |
| saves90 | 3.0 | 0 | 0 | 0 |
| bonus_per_start | 0.25 | 0.30 | 0.30 | 0.55 |
| yellow90 | 0.05 | 0.15 | 0.15 | 0.12 |
| minutes_per_start | 90 | 85 | 80 | 78 |

### Promoted clubs and no-history players

A player with no Premier League history gets the position league mean as his
prior (step 1), and player analysts discount some of them with `attack_mult`.
The backtest tests both choices, each with its own gate record:

- `drop-promoted` (data/model/gates/drop-promoted.json) removes the analysts'
  `attack_mult` from players at promoted clubs only, and judges the result on
  those players. Analysts set `attack_mult` on many other players for other
  reasons; this gate leaves those rows as they are.
- `drop-no-history` (data/model/gates/drop-no-history.json) does the same for
  players with no PL history.
- `no-history-k` (data/model/gates/no-history-k.json) tries a separate blend K
  for players with no PL history.

None of them changed the model or the analyst instructions: removing the
discounts did not make those players' predictions better, and the separate K
did not beat the shared one. The numbers are in the gate table in §8.

### Finishing

Some players score more goals than their xG says, season after season. The
code can scale a player's blended `xg90` by his finishing record:
`(goals + k) / (xG + k)`, summed over every Premier League season since
2022/23, the first with xG recorded (`XG_RECORDED_FROM`, the same rule that
sets `xg_recorded` in the season store). `k` pseudo-goals on each side pull the
multiplier toward 1, so a short record barely moves it. An analyst's `xg90`
override is never scaled, and `rates.finishing_mult` then shows 1.0.

The multiplier is off (`FINISHING_K = None`, multiplier 1.0). The `finishing`
gate (data/model/gates/finishing.json) tried k = 20, 10, 5, 2 and 1. A fold
is one round held out and scored with the k that did best on the other
rounds (§8). Every fold picked the smallest k, but the gain was too small and too uncertain to
ship. The numbers are in the gate table in §8.

### DefCon rate (dc90)

The API reports `defensive_contribution` as 0 for every season before
2024/25, when the stat did not exist. Those zeros are missing data, so dc90
counts only the minutes that could have recorded DefCon: this season's rows
and `history_past` seasons from 2024/25 on (`DEFCON_FIRST_SEASON`; season
names compare as strings).

- Prior dc90 = DefCon ÷ those minutes × 90, shrunk toward the league mean
  with `M` = those minutes, not all prior minutes. A prior pool with none of
  them gives the league mean.
- The older seasons still feed every other rate; `prior_minutes` still
  reports all prior minutes.
- The league mean's dc90 is pooled the same way, so older seasons do not
  dilute it.
- A recorded 0 from 2024/25 on is a real 0 and stays in.

### Bonus

Bonus per start skips steps 1–3. It varies a lot from match to match and
little between players, so a player's own record is trusted only once it
covers many starts. All his bonus — the prior seasons from step 1 and this
season — is pooled and shrunk toward the position's league bonus mean:

```
bonus_per_start = (prior_bonus + current_bonus + k × league_bonus)
                / (prior_starts + current_starts + k)
```

| | GKP | DEF | MID | FWD |
|---|---|---|---|---|
| `k` (starts) | 30 | 60 | 20 | 15 |

- Starts are counted per row: a row's `starts`, or its minutes ÷ 90 when it
  records no start (a substitute-only spell, or a season from before the API
  recorded starts), so the bonus such a row earned still has a denominator.
- `league_bonus` is this season's total bonus divided by total starts over
  every bootstrap player of the position. It reads the bootstrap, not the
  players' match histories, so it covers the whole position, not just the
  players whose history `ep` reads. Before anyone has started (total
  starts 0) it is the fallback table value.
- `prior_weight` (computed, overridden, or forced by `--prior-weight`) does
  not touch bonus; an analyst who wants a different bonus rate overrides
  `bonus_per_start` directly, and that override wins.

### DefCon probability

`P_map` interpolates the v1 anchor table on `ratio = dc90_prior / threshold`:
`(0.0, 0.00) (0.4, 0.05) (0.7, 0.20) (0.85, 0.35) (1.0, 0.55) (1.1, 0.70)
(1.3, 0.85) (1.6, 0.93)`, clamped. Observed hit rate = hits / matches with
≥ 60 minutes this season. `P(hit) = w_prior × P_map + (1 − w_prior) × observed`
(`P_map` alone when nothing observed). Retro C1 applies: the mapping itself
is never re-fitted inside a gameweek.

## 3. Contracts

Both documents are LLM-written and validated at the boundary: unknown keys,
bad ranges and mismatched names refuse with the offending row.

### inputs-{pos}.json — written by the player analyst

```json
{
  "schema_version": 1,
  "gw": 3,
  "position": "MID",
  "players": [
    {
      "id": 426,
      "name": "B.Fernandes",
      "p_start": 0.92,
      "p_start_gw": [0.92, 0.92, 0.90, 0.90, 0.90, 0.90],
      "uncertainty": "LOW",
      "notes": "35 starts 25/26; pens; GW1 90'",
      "overrides": {"attack_mult": 0.9},
      "reason": "lost penalty duty to Cunha"
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | bootstrap element id; must be this position |
| `name` | no | if present must equal bootstrap `web_name`, ignoring accents and case — guards id typos; the output always carries `web_name` |
| `p_start` | yes | P(starts) for a window fixture; 0–1. With `p_start_gw` present it is unused: set it to `p_start_gw[0]`, or `ep` warns that it was ignored |
| `p_start_gw` | no | always six values, one per window gameweek (the surplus is ignored at the season's tail); overrides `p_start` per gameweek |
| `uncertainty` | yes | LOW / MED / HIGH — rate risk (agents/player-analyst.md); passed through, never used in the arithmetic |
| `notes` | no | analyst prose, copied to the output |
| `overrides` | no | any of `xg90 xa90 dc90 saves90 bonus_per_start yellow90 minutes_per_start prior_weight attack_mult` |
| `reason` | when `overrides` present | why the default rate is wrong |

Override ceilings (a decimal slip refuses instead of scoring): `xg90`, `xa90`
≤ 2; `dc90` ≤ 30; `saves90` ≤ 10; `bonus_per_start` ≤ 3; `yellow90` ≤ 1;
`minutes_per_start` in (0, 90]; `prior_weight` in [0, 1]; `attack_mult` in
[0.25, 4].

Coverage rule: every player of the position priced above £4.5m with status
`a` or `d` must appear; the command refuses otherwise and lists them. Players
at or below £4.5m, or unavailable, absent from the file are excluded and
counted. `--allow-missing-ids <ids>` exempts the listed players: they go
unscored and the run names them in a warning.

Availability rule: `ep` (and `ep --check --position`) refuses a row whose
gameweek-N start probability (`p_start_gw[0]`, else `p_start`) is above 0
when the gw N bootstrap gives the player status `i`, `s`, `u` or `n`, or a
`chance_of_playing_next_round` of 0, unless his `back_gw` reading is N or N*
or unreadable (`?`). The reading is the `players --kickoffs` column, from gw
N's cached fixtures. An injured player "Expected back" on the day of the
club's last gameweek-N kickoff reads `N=` and is refused: none of the injured
players in that position in GW1–15 started. A suspension that ends on a match
day does not cover that match and reads N. Later gameweeks are not checked. The refusal names each
row with its status, chance, `back_gw` and news. `backtest` and `objective`
do not apply it: they replay or re-score inputs already decided.
`--allow-ruled-out-ids <ids>` keeps the listed rows and names them in a
warning; it exists for replaying decided inputs (the squad-optimizer eval
harness) and a live cycle never passes it. Once gw N is decided, a run with
`--out` (the late pass) also keeps, with a `kept as decided` warning, a row of
a player outside the decided 15 whose value still equals the one in
data/decisions/gw{N}/predictions.lock.json: the weekly bootstrap can be
refreshed after the decision, and a flag on a player we do not own must not
stop the late pass. A changed value, and any of the 15, are still refused.

### fixtures.json — written by `fpl fixtures-rate`

```json
{
  "schema_version": 1,
  "gw": 3,
  "base_lambda": {"home": 1.54, "away": 1.33},
  "ratings": {"ARS": {"att": 1.22, "defw": 0.67}},
  "fixtures": [
    {"club": "ARS", "gw": 3, "opp": "CHE", "venue": "H", "fdr": 4,
     "lambda_att": 1.78, "lambda_def": 1.24, "p_cs": 0.29, "band": false}
  ]
}
```

`ratings` must hold every bootstrap club, each `att`/`defw` in [0.3, 3];
`base_lambda` values in [0.5, 5]; `lambda_att`/`lambda_def` in (0, 6]. A club
never plays itself and has at most two rows per gameweek, and a double
gameweek's two rows are different fixtures. Rows outside the
window are ignored; a club with no row for a window gameweek is a blank
(EP 0) and is reported. The model reads `base_lambda`, `att`, `lambda_att`,
`lambda_def` and `p_cs`; `defw`, `fdr` and `band` (the promoted-club ±15pp
uncertainty band) are for the analysts' own reads and are not emitted.

One optional key, `club_half_life_matches`, is written only when the club
half-life is on (§6); without it the ratings weigh every match alike. Every
command that scores from the file (`ep`, `ep --check` and `objective`)
refuses when the value differs from the model's own setting, and names
`fixtures-rate` as the command to run.

### players-{pos}.json — output

The documented prediction schema (`id name team price p_start p_start_gw
ep_gw ep_total6 ep_per_million uncertainty notes`) plus, per row:

- `p_start` is GW N's probability (`p_start_gw[0]`); `p_start_gw`, `ep_gw` and
  `fixtures` hold one entry per window gameweek — six, fewer at the season's tail
- `fixtures`: strings such as `"CHE(H)"`, `"AVL(A)+BHA(H)"`, `"-"`
- `terms`: window sums of the eight terms, weighted by `p_start_gw`, so they add up to `ep_total6`
- `rates`: the effective rates, `dc90_prior`, `prior_weight`, `prior_source`, `attack_mult`, prior and current minutes
- `rates.finishing_mult`: always present. The finishing multiplier applied to
  `xg90` (§2 Finishing): 1.0 while the multiplier is off, as it is now, and
  1.0 when an analyst's `xg90` override bypasses it
- `model`: the model version, the first 8 hex digits of a hash of the model
  constants (`ModelConfig.digest()`). `objective` refuses players files whose
  version differs from the code's
- `p4_gw` and `returns5`: the consistency columns (§9). They are not EP terms
- `share_flag`: the team-xG share check's finding for the row (§4), or null

There is no `terms.form`: the model has no form term (§10).

Rows sort by `ep_total6` descending. `calibrate` reads the documented fields
and ignores the rest.

## 4. Running it

```
uv run python -m fpl ep --gw 3 --position MID
```

Defaults: `data/analysis/gw3/inputs-MID.json` and `fixtures.json` in, `players-MID.json`
out; `--inputs`, `--fixtures`, `--out` override, `--format json` prints the
document. The output starts with a `model <digest>` line. The table shows the
top rows with their term breakdown and the `p4`, `ret5` and `share` columns,
the coverage line, and the ids with no history `ep` can read, together with
the command that fetches it.

Each player's history comes from the season store by default (`--store`
names another file). A store that is behind data/raw is synced first. For an
id with no history, the printed command is `summaries --gw N --missing-past`,
which fetches every player who has no summary in any gameweek; the next read
syncs the new summaries into the store. With `--history-from summaries`, `ep`
reads gw N's cached summaries instead, and the printed command is
`summaries --gw N --ids <ids>`.

Once `data/decisions/gw{N}/final.md` exists (`--decisions-root` moves it), the
gameweek is decided and its players files are the decision record: `ep`
refuses to write `players-{pos}.json` and only writes elsewhere with `--out`.

Team-xG share check: for each player with at least 3 counted starts, `ep`
compares the share of his club's xG and xA that his EP rates assume with the
share he has actually taken this season, and flags the row when the two
differ by more than 0.05 or 40% of the season share, whichever is larger
(`fpl/team_share.py`). Each flag has a direction:

- `xG EP>club` or `xA EP>club`: the EP rate assumes a bigger share than the
  player has taken this season, so the rate is too high.
- `xG EP<club` or `xA EP<club`: it assumes a smaller share, so the rate is
  too low.

`ep` prints one summary line naming each flagged id with its directions, in
id order, players separated by `, ` and one player's two flags by `; `, for
example `share check: 2 flagged (194 xG EP<club, 233 xG EP>club; xA EP<club)`.
With nothing flagged it prints `share check: 0 flagged`. `--share-detail`
adds one line per flagged row with both shares and the starts counted. The
flag is a reading aid for the analyst: a reason to look again at that
player's rates, never on its own a reason to override them. When the analyst
has overridden the rate, the direction says which way to move it. When the check cannot run (no
event-live snapshot to measure club xG from), `ep` prints a `share check
skipped` warning and still writes the file.

What-if view: `--prior-weight W` (W in [0, 1]) forces every row's
`prior_weight` to W, replacing any per-row `prior_weight` override; the other
overrides still apply. `--prior-weight 1.0` gives the prior-only view.
Because it is not the real prediction, it requires `--out`, so it never
overwrites `players-{pos}.json`, and it cannot be combined with `--check`.
A W outside [0, 1] is refused.

```
uv run python -m fpl ep --gw 3 --position MID --prior-weight 1.0 --out /tmp/players-MID-prior.json
```

## 5. Changing the model

A retro correction to the arithmetic (a coefficient, an anchor, a blend
constant) is a change to `fpl/ep.py` and this file, shipped with tests, not an
instruction to an analyst. The judgment inputs stay where they are.

A decided round's players-*.json is the decision record. `calibrate` scores the
predictions lock, or else the files in the commit that first added that round's
final.md, and warns when the working tree differs.

A model change is judged with `fpl backtest` (§8) and recorded under
data/model/gates/; a decided round is never regenerated to judge it. It gets
its verdict only at one of the season's fixed looks, and only `PASS` switches
it on. A change the user switches on without a `PASS` is recorded in
data/model/gates/overrides.toml (§8).

## 6. Fixture ratings

`uv run python -m fpl fixtures-rate --gw N` writes `fixtures.json` and
`fixtures-tables.md` from the cached snapshots plus
`data/analysis/club-priors.json`. Code: `fpl/fixture_ratings.py`. It reads no
network and no credentials.

Inputs:
- `data/raw/gw{N}/bootstrap.json` (club short names, each player's club) and
  `fixtures.json`.
- This season's match rows. By default they come from the season store,
  each row on the side of the club the player played for in that match. With
  `--history-from summaries`, they come from every cached player summary in
  `data/raw/gw{N}/players/` (steps 2 and 3).
- `event-live-e{r}.json` from `data/raw/gw{r+1}/` for every round r before N,
  on either path (the season store is built from these snapshots). The data
  collector's `event-live` step fetches the latest one. Without it the
  command refuses and names the command that fetches it,
  `event-live --gw r+1 --round r`.
- `club-priors.json`: one ATT and DEFW per club, fixed at GW1, never edited.
- `data/analysis/gw{N-1}/fixtures.json`, if present, only for the Δ columns.

Steps:
1. A played match is a fixture with an event before N that is finished.
2. A club's xG in a match is the sum of the `expected_goals` of every summary
   row for that fixture on that side (`was_home`). Rows follow the fixture,
   not the player's current club, so a transferred player's old matches stay
   with his old club.
3. A player who played in a match but has no summary row is recovered from
   that round's event-live snapshot and counted on his current club's side.
   In a double gameweek his xG is split across the two fixtures by minutes.
4. Each side's xG is rounded to 2 decimals. The match then gives each club an
   implied ATT = xG / (base for its venue × opponent's prior DEFW) and an
   implied DEFW = xG conceded / (base for the opponent's venue × opponent's
   prior ATT). Both are clipped to [0.55, 1.80] and the clips are counted.
5. Blend: (k × prior + Σ implied) / (k + matches played).

   | Rating | k | k, promoted club |
   |---|---|---|
   | ATT | 5.7 | 4.0 |
   | DEFW | 4.0 | 3.0 |

   The prior keeps at least 25% weight through GW10 (k / (k + 9)).

   A setting that is off, `club_half_life_matches`
   (`CLUB_HALF_LIFE_MATCHES = None`), makes recent matches count more: a
   club's latest match gets weight 1 and each older one 0.5^(age / half-life),
   the age counted in that club's own matches. The rating becomes
   (k × prior + Σ weight × implied) / (k + Σ weight), with the same k and the
   same weights for ATT and DEFW. With a half-life of 1 and three matches the
   weights are 0.25, 0.5 and 1. The two matches of a double gameweek are
   ordered by kickoff time. The weights add up to less than the number of
   matches, so the setting also gives the prior more say than it has today: at
   a half-life of 5 the weights never add up to more than about 7.7. It uses
   match xG only, never results. Off, `fixtures.json` and the `model` digest
   are the same as without the setting. On, `fixtures.json` names the
   half-life, and the players files carry a different `model` digest. It is
   tested with `fpl backtest --rerate-fixtures` (§8).
6. ATT and DEFW are each rescaled to a 20-club mean of 1.00, then rounded to
   2 decimals. At GW1, with no matches, the ratings are the priors rescaled.
7. Rows for GW N to N+5 (never past GW38): λ_att = base × ATT_club ×
   DEFW_opp from the rounded ratings, rounded to 2 decimals, with base 1.54 at
   home and 1.33 away. λ_def is the opponent's λ_att and P(CS) =
   e^(−λ_def), rounded to 2 decimals. `band` is true when either club is
   promoted. A double gameweek gives two rows; a blank gives none.

The command prints the rounds and matches used, how many player-rounds were
recovered from event-live, the clip count, the league's xG per match against
the 1.54 + 1.33 base, and the window's blanks and doubles. `fixtures-tables.md`
holds the ratings with their Δ and form reading, the implied ratings by round, the attack and
defence tickers, the swings, FDR against the model's ranks, the promoted-club
rows with P(CS) ≥ 0.30, and one detail table per window gameweek. Every rank
is printed in its own column: `ATT rating rank` and `DEFW rating rank` in the
ratings table (level clubs share a rank), `ATT rank` and `CS rank` in the
tickers and in the FDR table. The fixture analyst quotes these tables, ranks
included, and never recomputes them.

**The form reading.** Next to each season figure, `fixtures-tables.md` prints
what it would be if recent matches counted more: `ATT form` and `DEFW form` in
the ratings table, and `λ_att form` and `P(CS) form` in the detail tables,
beside FPL's own difficulty (FDR). It is there to be read. `fixtures.json`
never holds it, expected points do not use it, and it may not decide or break
a tie in a transfer, captain or lineup choice.

- A match's weight halves every 5 club matches (`FORM_HALF_LIFE_MATCHES`),
  aged as in step 5. This constant is separate from the club half-life, which
  is a model setting.
- Rating = (k × prior + n × weighted mean of implied) / (k + n), where n is
  the number of matches and k is as in step 5. It is then rescaled to a mean
  of 1.00 and rounded. A club with no matches keeps its prior.
- The prior keeps the share it has in an equal-weight average. The weights
  add up to less than n, so the club half-life's formula would also move each
  rating toward its GW1 prior. The gap between form and season would then mix
  recent matches with that move, while here it comes from recent matches
  alone.
- λ_att form = base × ATT form of the club × DEFW form of the opponent, and
  P(CS) form = e^(−the opponent's λ_att form).
- The season rating already counts the recent matches, and the player rates
  give them extra weight (§2). Acting on the gap would count the same matches
  twice. With the GW17 ratings and the rounds put in random order, about 95
  gaps in 100 were 0.09 or less, so a gap below 0.10 says nothing.

## 7. Squad objective (`fpl objective`)

The squad optimizer, the red-team and the eval score squads with one tested
function, `fpl/objective.py`. Scoring is code, and so is the search for the best
plans of up to three free transfers (`fpl/plan_search.py`, Plan search below).
The agent still searches for plans with a hit, a wildcard or a free hit, and
decides which plan to propose.

- **Objective:** the sum over GW N..N+5 of the best XI's EP plus the
  captain's EP, each gameweek times its week weight. The captain is the XI's
  highest `ep_gw[k]`, so it counts twice.
- **Week weights** (`fpl/week_weights.py`): how much each of the six gameweeks
  counts in a transfer reading. They are positive and must sum to 6, so a gain
  stays in points over six gameweeks and the 1.5 bar, the 6.0 gates and the tie
  margins keep their meaning. `objective` always prints a `week weights:` line
  under its first line, with the weights and where they come from. The JSON
  gives the source in `week_weights_from`, and the weights in `week_weights`
  when they are not all 1.
  - *Fit:* `fpl week-weights --gw N` compares our decided forecasts with what
    the players then scored. For each week ahead (GW d itself, d+1, … d+5) it
    pools every player of every decision d whose EP averages 2.5 or more over
    the six gameweeks (from GW34, over the gameweeks left), and takes the slope of actual points on forecast EP
    (least squares, with an intercept). A slope of 1 means that a forecast
    difference of one point came true in full. A player missing from the
    results scored 0, a negative slope counts as 0, and a week ahead with fewer
    than three rounds of results is not fitted.

    `weight = 0.5 + 0.5 × slope ÷ mean slope`, 1 for a week not fitted, then
    all six scaled to sum to 6

    Half of each weight is the equal weight, because the slopes are noisy. With
    fewer than two weeks fitted, or a mean slope of 0, the weights are equal.
  - *Rounds:* only decisions and results before GW N, and only rounds whose
    saved live stats are final (§8). A round without them is left out, and the
    command says so. The gate (§8) closes rounds to changed models; the fit may
    read them because it only compares the recorded predictions of the model in
    use with results, as `calibrate` does.
  - *Forecasts:* the decided ones. They are the players files on disk when
    their hashes match the predictions lock, else those of the decision commit.
    When a lock matches neither, the command refuses.
  - *Limit:* no weight moves more than 0.05 from the previous saved set. When
    one would, the whole step is shortened by one factor, so the sum stays 6.
    The previous set is the latest earlier gameweek's, else the seed, and never
    GW N's own file, so running the command again changes nothing.
  - *Which set GW N uses:* its own `data/analysis/gw{N}/week-weights.json`,
    else the latest earlier gameweek's, else the seed
    `data/model/week-weights-seed.json` from the gameweek named in it (18), else
    equal weights. The files are always read beside the raw data, also when
    `--analysis-root` points elsewhere, so the late check uses the weekly
    weights. A file that is not valid refuses.
  - *Switching off:* set `HORIZON_WEIGHTS` in `fpl/objective.py` to
    `EQUAL_WEIGHTS`. Every reader then counts the gameweeks equally. It is
    `None` while the saved weights are in use.
  - *Evidence:* weak. Random squads were carried forward through our recorded
    forecasts from each start in GW3 to GW10 up to round 15 (400 squads for
    each start), with transfers chosen on weights fitted on earlier rounds
    only. They scored 0.18 points a gameweek more than with equal weights (95% range +0.01 to +0.35 when only the luck
    of the rounds counts, −0.19 to +0.55 when the luck of the players counts
    too). The test was not blind: it was planned after other weights had been
    tried on the same rounds. The rule was not shown to beat a fixed 1.15 for
    the first three weeks and 0.85 for the last three. On our own squad the
    fitted weights scored 10 points more than equal weights in the replay from
    GW3, and the same in each of the twelve later starts. An earlier test, of
    how well the weights rank swaps, was planned before any result was seen and
    showed no clear gain. Using it is the user's
    decision.
  - *Weighed:* every sum over the six gameweeks, on both readings. That is the
    single moves, the marginals, the greedy reference, the blend margin that
    makes two of its moves a near tie, the band-low drop, the bank unlocks, the
    linked pairs, the plan search with its bench charge, the plan rule and the
    plan door. The bars themselves do not change.
  - *Not weighed:* every reading of one gameweek. That is the XI, the captain,
    the bench order, the near-tie XI↔bench pairs, a free hit plan (scored on GW N
    alone), and the `chip` and `chip-window` lines. The P(4+) and return rate
    that settle a near tie are not weighed either.
  - *Wildcard:* weighed. It is judged by its lead over the greedy plan, which
    was chosen and scored with the weights, so both sides must use the same
    ones. Its new players are also transfers, and rest on the same six
    forecasts as any other. The 6.0 gate stays, because the weights sum to 6.
  - *Near GW38:* when fewer than six gameweeks are left, the weights of those
    left keep their proportions and are scaled to sum to their number. At GW38
    the one gameweek left counts once.
  - *Search:* weighing a gameweek is the same as multiplying every player's EP
    in it by one number, so the plan search stays exact at any weights.
  - The worked examples in this section are at equal weights.
- **Best XI for GW k:** for each formation, in the order 3-4-3, 3-5-2, 4-3-3,
  4-4-2, 4-5-1, 5-2-3, 5-3-2, 5-4-1, take the top goalkeeper and the top
  players per position, sorted by EP then id. The best total wins; a tie goes
  to the earlier formation. This is exact: each position's top player is in
  every formation, so the squad's best player always starts and the captain
  term never changes which XI wins. The bench scores nothing.
- **Two readings:** blend is players-*.json as published. Prior-only is the
  same inputs-*.json with every row's prior weight forced to 1.0, scored in
  memory with `build_predictions` and rounded as `fpl ep` writes. Every
  figure is printed on both.
- **Squad:** the `picks:` of the latest final.md before GW N. When that
  final.md played `chip: freehit`, the squad, its bank and team_value come
  from the final.md before it, the squad the account owns again; the chips
  played and the free transfers stay the free hit week's. The first line
  names the final.md the squad came from (`squad_from` in json, beside
  `state_from`).
- **Pool:** players in both readings whose status is `a` or `d`.
- **Money:** integer tenths. A purchase costs `now_cost`. A player bought
  inside a plan sells at his `now_cost`. The `sell basis:` line names where
  the owned players' selling prices and the bank came from, and the whole
  budget (Σ sell + bank) they give:

  | Basis | Given by | Selling prices | Bank | Budget |
  |---|---|---|---|---|
  | `relayed` | `--sell-file data/executor/gw{N}/sell-prices.json` | as `auth-check` read them from `my-team` | the file's | Σ sell + bank, as `my-team` states it |
  | `relayed` | `--sell ID:£m,… --sell-basis relayed` | every price read from `my-team` | `--bank`, else the STATE bank | Σ sell + bank |
  | `reconstructed` | `--sell ID:£m,… --sell-basis reconstructed` | any worked out by hand (purchase prices and the half-rise rule) | `--bank`, else the STATE bank | Σ sell + bank |
  | `STATE team_value — unverified` | neither | `now_cost` | the bank, cut by max(0, Σ now_cost + bank − team_value) | min(team_value, Σ now_cost + bank) |

  The sell file also gives the free transfers `my-team` states, unless
  `--free-transfers` is passed. `objective` refuses a sell file read for
  another gameweek or another squad, and refuses `--sell`, `--sell-basis` or
  `--bank` beside it.

  On the team-value basis, team_value is the squad's final.md STATE's (its
  selling-price sum plus its bank); `--bank` replaces that bank inside it. A
  player's selling price is never above his `now_cost`, so selling at
  `now_cost` against the cut bank never overstates the money: every plan
  spends at most team_value − Σ `now_cost` of the players it keeps. The bank
  this basis prints is that headroom and can be negative; banking is still
  legal. GW8 example: selling at `now_cost` with the full bank gave a budget
  of 100.1; the STATE team_value was 99.1, so this basis cuts the bank by 1.0
  and the budget is 99.1.

  A legal squad is 2/5/5/3, at most 3 per club, and bank ≥ 0 after its
  moves.
- **Move marginal:** the plan's objective minus the objective of the plan
  with that one pair undone, less the move's band-low drop (below).
- **Band-low drop (C4/C12):** a promoted club's P(CS) carries a ±15pp band,
  marked `band: true` on its rows in fixtures.json. A player's band-low drop
  in gameweek N+k is the clean-sheet points he loses at the bottom of that
  band:

  `drop[k] = Σ over his club's banded rows in GW N+k of cs_pts × min(0.15, p_cs) × p_start_gw[k]`

  cs_pts is 4 for a goalkeeper or defender, 1 for a midfielder and 0 for a
  forward. A double gameweek has two rows and a blank none. `p_start_gw`
  comes from the player's players-{pos}.json row; the drop treats P60 as 1,
  so it never understates the loss.

  The drop is netted on both sides of a move: a move's drop is the bought
  player's drop minus the sold player's, summed over the window its gain is
  scored on (GW N..N+5 with the week weights, or GW N alone for a free hit
  plan). Selling a player
  with banded weeks therefore earns back what he would have lost. A plan's,
  a pair's or a reference's drop is the sum over its moves. The same figure
  comes off both readings, so the adjusted gains are raw gain − drop on
  blend and on prior-only.

  Every pass or fail reads the adjusted gains: each move's bar and gate,
  the free-move blend + prior-only ≥ 0 condition, the greedy reference and
  its tie-breaks, the plan's per-move marginals and verdict (including
  "further free move passes" with free transfers left, which counts only a
  move that breaks none of the plan's moves), the chip gates' comparison with
  the greedy plan, bank unlocks and linked pairs. A held player is never
  dropped: the band changes no XI, only the moves and the captaincy.

  Each move row prints the raw gains, the drop and the adjusted gains. The
  singles, linked-pair and bank-unlock tables add two cells after the raw
  blend and prior-only: `drop 0.042 | adj +1.525 / -0.771`. The plan's moves,
  the best single after the plan, the greedy reference's moves and the
  verdict read `+1.567 / -0.729, drop 0.042, adj +1.525 / -0.771`, and the
  plan and reference totals `blend … prior …; drop …, adj blend … prior …`.
  In the JSON each move, pair and unlock keeps `blend` and `prior` as the raw
  gains and adds `drop` and `adjusted` (`blend`, `prior`); `plan` adds `drop`
  and `adjusted` beside `gain`, and the document adds `reference_drop` and
  `reference_adjusted` beside `reference_gain`. Tie-break lines print the
  adjusted blend they were decided on.

  GW15 example: Van Hecke → Silva, +1.567 / −0.729 raw. Silva's one banded
  week drops 0.570, Van Hecke's 0.528, so the move's drop is 0.042 and it
  reads +1.525 / −0.771: it passes bar 1.5. Kinsky → Tzolakis drops 3.306
  for six banded Hull weeks less Kinsky's 0.570, and fails at −1.109 /
  −2.712.
- **Captain under the band:** besides the undiscounted ranking, `objective`
  ranks the XI on GW-N EP minus the GW-N band-low drop. When that order
  differs from the undiscounted one, it prints a `captain band-low top 5`
  line under the XI, each player with his drop, and that ranking replaces
  the undiscounted one. The JSON always carries it as `captain_band_low`
  (`differs`, and `ranking` with `ep`, `drop` and `score` per player).
- **Gates:** a free move needs a blend gain of at least its own bar, and its
  blend gain plus its prior-only gain must be at least 0
  (`FREE_COMBINED_FLOOR`). Earlier seasons can then block a free move only
  when the loss they show is bigger than this season's gain: +2.0 / −1.5
  passes, +2.0 / −3.0 fails as `fails (blend + prior −1.00 < 0)`. A hit
  needs blend ≥ 6.0 and prior-only > 0. When a plan takes hits, its lowest-gain moves are the
  paid ones. Each move is judged on its marginal: the plan's gain less the
  gain of the same plan with that move undone. With free transfers left, no
  further single move may pass its bar. A further move counts only if it
  breaks no move already in the plan: added to the plan, it must leave every
  one of the plan's moves passing. A move that passes alone but breaks one
  is printed on the `after plan, best single` line as `passes alone, breaks
  <move>` (in the JSON, `next_best.breaks`), and the verdict ignores it. The verdict, the greedy reference and
  this check all apply the same per-move test (`grade_moves`).
- **The free-transfer bar** (`fpl/transfer_bar.py`): each free move's bar is
  the base bar, 1.5 (`BASE_BAR`), plus the adjustment of every condition
  that holds for that move. The adjustments are small and add up; no single
  one is meant to justify a sale by itself. Every condition is read for
  every move and printed, including those whose adjustment is 0: those are
  tracked, so a later study can switch one on by giving it a number.

  | Condition | Holds when | Adjustment |
  |---|---|---|
  | `ft_held` | the free transfers held at this deadline are 3 or more | 0 (tracked) |
  | `sold_own_form` | the sold player's rate over the last 3 completed rounds is below 0.6 × his model rate | 0 (tracked) |
  | `sold_club_form` | the sold player's club's xG for − xG against per match over the last 3 completed rounds is −0.5 or lower | 0 (tracked) |
  | `sold_points_form` | the sold player's actual points − predicted EP, per round over the last 3 completed rounds, is −1.0 or lower | 0 (tracked) |
  | `bought_form` | the bought player's rate over the last 3 completed rounds is at least 1.5 × his model rate | 0 (tracked) |
  | `bought_club_form` | the bought player's club's xG difference per match over the last 3 completed rounds is +0.5 or higher | 0 (tracked) |
  | `bought_points_form` | the bought player's actual − predicted, per round over the last 3 completed rounds, is +1.0 or higher | 0 (tracked) |

  Each window, threshold and adjustment is one named setting at the top of
  `fpl/transfer_bar.py`. The readings use only the rounds before GW N:
  - *Rate:* xG + xA per 90 minutes for a midfielder or forward, DefCon per
    90 for a defender, summed over the window's rounds. A goalkeeper never
    holds. The player needs 45 minutes per round of the window (135 for
    3 rounds); with fewer the condition is not available. The model rate
    is the effective per-90 rate in players-{pos}.json `rates` (`xg90` +
    `xa90`, or `dc90`): the blend of the prior and this season that EP
    itself uses.
  - *Club xG difference:* every finished match of the window's rounds, a
    double gameweek counting twice, with each side's xG as the season
    store adds it up from the players who played for that side. Only the
    season store holds every club, so with `--history-from summaries` the
    club conditions are not available.
  - *Points:* the `error` (actual − predicted) of the player's row in each
    window round's calibration ledger (data/retro/gw{M}-calibration.json,
    `--retro-root`). A round with no ledger, or a ledger with no row for the
    player, makes the condition not available; it is never guessed.

  A condition that cannot be read is listed as `n/a` and moves nothing.
  Transfers, ownership and price never enter a condition.

  `objective` prints the base and each condition's adjustment on its
  `transfer bar:` line, then the evidence of any condition that holds for
  every move at this deadline (`ft_held`). Each move row shows its bar as
  `bar 1.5 (ft_held 0.0, sold_club_form 0.0)`: the value, then every
  condition that holds with its adjustment. Below the row, one indented line
  per move-specific condition that holds gives its evidence, and the row
  ends `n/a: …` naming the conditions that could not be read. The rows are
  the singles table, the plan's moves, the best single after the plan, the
  greedy reference, the linked pairs and the bank unlocks. A failed free
  move names the bar it missed, and `verdict: PASS` names the bar each free
  move was judged against. The JSON carries the same bar on each move:
  `value`, `held` (code, adjustment, evidence) and `unread` (code, why).
- **Tracking the conditions** (`fpl/condition_check.py`): every condition
  is 0 until the ledgers show it predicts something. `calibrate --round M`
  records the inputs in the calibration ledger:
  - each predicted player's row gets `conditions`: every move condition
    read on his own numbers before round M, as if he were both sold and
    bought, with `holds` (true, false, or null for n/a) and the `values`
    it was judged on (`observed`, `model`, `ratio`, `minutes` for the
    rates; `xg_diff`, `matches` for the clubs; `error` for the points).
    The model rate comes from gw{M}'s players-*.json on disk.
  - `decision`: the free transfers held at the GW M deadline (the latest
    earlier final.md's `free_transfers_banked`), the chip, the moves made
    (the picks diff against the owned squad, which after a free hit week is
    the squad before it; paired by position) with each side's error this round,
    and the deadline conditions (`ft_held`) read on it.
  - A missing input (no gw{M} bootstrap or players-*.json, a season store
    that cannot be read, no earlier final.md) skips that part with a
    `note:` on stderr and a `conditions:` line in the table; the
    calibration itself still runs.

  The calibrate table prints one line per condition after the
  `heavy selling:` line, then the decision:

  ```
  condition sold_points_form: flagged n 75, err -0.51 | rest n 367, err +0.37 | diff -0.88 | n/a 41
  decision: 3 free transfers held (ft_held holds); moves 1, in − out err -0.38
  ```

  `fpl conditions --gw N [--retro-root <p>] [--format table|json]` pools
  every ledger before GW N and prints, for each condition, the flagged and
  unflagged mean error, their difference, and its standard error clustered
  by club and, separately, by gameweek, with the number of clubs and
  gameweeks. A player condition is judged on every predicted player it was
  read on; `ft_held` is judged on the moves made outside a wildcard or free
  hit week, each move's error being the bought player's minus the sold
  player's, moves made holding 3 or more against the rest. It is read-only:
  a difference that holds up is a case for giving the condition a number
  in `fpl/transfer_bar.py`, which is a model change made by hand. Ledgers
  written before this change carry no conditions; re-running `calibrate`
  for a past round adds them.
- **Greedy reference:** repeatedly take the best legal single move
  (adjusted blend gain, then out id, then in id) that passes the gate for
  its slot (its own bar and blend + prior-only ≥ 0 while free transfers
  last, then the hit gate) and breaks no move already taken. A move breaks
  another when, with both in the plan, the other's marginal no longer
  passes its gate. Moves are only added, never dropped or swapped, so the
  reference is always a plan the verdict accepts. A near tie is decided
  only among moves that break nothing. A plan's blend gain may fall at most
  0.05 below the reference's.

  The reference depends on the order in which moves are taken, so it is a
  lower bound on the best plan the transfer rule allows, not the best plan
  itself. The plan search below is exact, but it applies the plan rule, not
  this one. GW16 example:
  Tavernier → Groß passes alone (+3.063 / −2.758). Van Hecke → Muharemović
  then passes alone too, but beside it Groß's marginal reads +2.684 /
  −2.711, below blend + prior-only ≥ 0, so the reference takes Van Hecke →
  Silva instead: +4.745 in all. Groß with Muharemović would score +5.550,
  but it fails the transfer rule on Groß's move.

  After building each reference, `objective` grades it with the same
  per-move test. A reference that fails it is named on a `reference check
  skipped:` line (in the JSON, `unplayable_references`), and no plan is
  compared with it: the 0.05 check is
  skipped, and so is the chip comparison when the blend-only reference
  fails. The line is a safeguard and is not expected to print.
- **Chips:** a wildcard or free hit must beat the greedy plan, net of its hit
  costs, by ≥ 6.0 on blend and ≥ 0 on prior-only. A free hit is scored on
  GW N alone. An expiring chip whose verdict is "play now" (below) must beat
  the greedy plan by more than 0 on blend and by at least 0 on prior-only.
  The greedy plan here is the blend-only reference, which keeps the transfer
  rule, so in a week where the best singles break each other the bar is
  lower than the sum of the best singles: at GW16 it is +4.745, not +5.550.
- **Chip table** (`fpl/chips.py`): one line for each Free Hit and Bench Boost
  window in the bootstrap `chips` array that is open, overlaps GW N..N+5,
  and has not been played. A chip counts as played in a window when the
  previous final.md's `chips_used` or `chip` names it in a gameweek of that
  window. For each gameweek the line gives the gain with the squad held
  still, on both readings:
  - Bench Boost: the EP of the four players left out of the best XI.
  - Free Hit: the best legal one-week squad, costing at most the budget of
    the sell basis (Money, above), minus the squad's own best XI and captain
    that week. The best squad comes from the blend reading. Prior-only scores
    that same squad, as `--chip freehit` grades it. The pool is the
    `objective` pool plus the squad. An owned player costs his selling
    price; any other player costs his `now_cost`. The search is exact: a
    dynamic programme over the XI, with the bench first charged at the
    cheapest prices per position. The 3-per-club limit is added club by club
    while the best answer breaks it. When that answer cannot be completed
    with a real bench within budget, a second programme picks the bench
    players as well.
- **Expiring-chip verdict:** a chip is expiring when its window ends inside
  GW N..N+5, so every gameweek it has left is scored. Only weeks with
  blend > 0 and prior-only ≥ 0 count. The chip is played in GW N when GW N
  has the largest blend gain among those weeks; a tie goes to GW N.
  Otherwise the verdict holds the chip and names its best week. In the
  chip's last usable gameweek, any week that counts is played. A window that
  ends later is not expiring: the 6.0 rule above applies to a wildcard or free
  hit, the chip-window verdict below to a Bench Boost or Triple Captain.
- **Chip window** (`fpl/chip_window.py`): the last block `objective` prints.
  It covers Triple Captain and Bench Boost over the whole chip window that is
  open, or else the next to open, read from the bootstrap `chips` array and cut
  at GW38. A chip already played in that window is left out.
  - *Squad:* the squad before any move; with `--moves`, the squad after them,
    a wildcard's included; with `--chip freehit`, the owned squad, because the
    free hit squad is gone the next week. The header says which.
  - *Readings:* Triple Captain is the EP of the best XI's captain. Its
    prior-only figure is that same player's prior-only EP. Bench Boost is the
    EP of the four players left out of the best XI; its prior-only figure is
    the bench left out of the best XI picked on prior-only. Weeks N..N+5 equal
    the figures printed above them.
  - *Far weeks,* past N+5: today's club ratings from fixtures.json applied to
    the saved fixture list, with player rates and the last judged start chance
    held as they are. They are printed to one decimal. A line names each squad
    player whose carried start chance is below 0.5, or whose last two judged
    start chances differ by 0.1 or more.
  - *Shrink:* the verdict reads a far week as
    `flat + 0.75 × (raw − flat)` (`FAR_SHRINK`), for every squad player and
    on both readings, and picks the XI and captain on those values. `flat` is
    the player's EP for one match against an average club (both ratings 1.00),
    the mean of home and away, at the start chance of that week, times his
    club's matches that week: two in a double, none in a blank. The table
    prints this figure in square brackets beside the raw one.
  - *Doubles, blanks and moved matches:* both matches of a double are added.
    A match with no gameweek is named, scored in no week, and changes no
    verdict. A match that fixtures.json and the fixture list place in
    different weeks is counted once, in its fixtures.json week, and its weeks
    are marked `!`. Both chips then get
    `no verdict — fixtures.json differs from the fixture list`, until
    `fpl fixtures-rate` and `fpl ep` are rerun. A chip that is not expiring
    also gets no verdict when some of its weeks could not be scored.
- **Chip-window verdict,** one line per chip:
  - *Gate.* An ordinary week is one in which every squad player has exactly
    one match. The gate on blend is the median ordinary week of the window
    plus 3.0 (`DOUBLE_PREMIUM`); on prior-only it is the best ordinary week.
    With no ordinary week the chip is held.
  - *Qualifying week.* It passes both gates, and the chip gains a second
    match: that week's captain has one for a Triple Captain, at least one
    squad player for a Bench Boost.
  - *Target.* The earliest qualifying week whose blend reading is within
    `LATER_LEAD` of the best one: 1.0 for Triple Captain, 2.0 for Bench Boost.
    A target of GW N reads `play now`, a later one `hold for GW<k>`. With no
    qualifying week the chip is held, whatever a single-match week reads. The
    line then names a fallback: the week the expiring rule would take among
    the window's last six on today's readings.
  - *Expiring.* Once the window ends inside N..N+5, the expiring-chip verdict
    above decides, for both chips.
  - *One chip per gameweek.* When two chips want the same week, the one that
    would lose more blend EP by moving keeps it, and a tie goes to Triple
    Captain. The other takes its next qualifying week while one is left. Only
    when none is does it fall back on the best of its last six weeks, or on
    nothing when it is expiring. An expiring Free Hit takes part with its
    `chip freehit` readings. With three chips the weeks are chosen to lose the
    least in total, and the line gives that total against the total with this
    chip in the week it wanted. When this replaces the verdict of a `chip …`
    line above, a `chip-window wins over` line says so and why.
  - *When the free hit fails.* An expiring Free Hit told to play now must still
    beat the greedy plan. The block therefore also prints both verdicts as they
    stand without it, on lines that start
    `chip-window if the free hit fails its gate,`.
  - *Same week as a Wildcard, or a Free Hit that is not expiring.* The block
    does not place these two. When one passes its 6.0 gate in a week the plan
    without a chip reads `play now`, the squad optimizer gives the week to the
    chip that loses more blend EP by moving; a tie goes to Triple Captain or
    Bench Boost. Their loss is the GW N reading less the highest later one. A
    Wildcard's is its GW N XI points less those of the plan without a chip,
    net of hits, because waiting a week costs about one week of its gain. A
    Free Hit's is its GW N figure less its highest other one. The gains
    themselves are not compared: a Wildcard's covers six weeks and the others'
    one. These losses are estimates, and a gap of under about 2 EP is noise.
    A `play now` that appears only in the Wildcard's own run does not count:
    the Wildcard is played. A Wildcard against an expiring Free Hit told to
    play now is settled the same way, and a tie goes to the Free Hit.
  - *Evidence.* This rule has not been replayed on past gameweeks. What was
    replayed on GW3–GW17 with today's model, before the rule existed, is the
    weekly readings and a simpler policy of holding a chip for a double. A far
    week agrees with the reading the same week gets later (rank correlation
    within a player 0.37, 95% interval 0.31 to 0.42). Part of that agreement is
    built in, because both use the same fixture list and ratings that move
    slowly: it shows the reading is stable, not that it is right. Its agreement with
    actual points cannot be told from zero (0.04, −0.04 to 0.12), so a far
    single-match week is advice and never decides. The measured shrink lies
    between 0.65 and 0.76. Set 1 had no double, no blank and no moved match,
    so the 3.0, 1.0 and 2.0 are judgement and no result supports them. The
    figures also count a player as equally likely to start both matches of a
    double, which overstates him if he is rested.
  - *What would change them.* The readings and actual points of doubles once
    some are played: whether they beat ordinary weeks by about as much as
    predicted, and how often players start both matches. If doubles pay less
    than predicted, 3.0 should rise. How early doubles appear in the fixture
    list bears on the two waiting margins.
- **Free transfers next GW:** min(5, free − used + 1) when used ≤ free,
  else 1. Each transfer beyond the free ones costs 4.
- **Reported, never priced in the objective:** near-tie XI↔bench pairs
  (formation-legal swaps within 0.25 GW-N EP, with each player's DefCon share
  of EP6) and dead bench slots (`p_start_gw[0]` < 0.5). The plan search does
  charge for a weaker bench (Bench charge below), and the plan door stays
  closed for a plan that adds a dead slot.
- **Moves the bank blocks (printed, never graded; not printed with a chip):**
  - *Bank unlock:* every single that is club-legal but costs more than the
    bank plus its sale, and that would pass its bar if it were
    affordable. Each row shows the extra money needed in £0.1m steps; the
    smallest are printed (`UNLOCK_TOP`). GW12 example: £1.3m more unlocks
    Barnes → Gibbs-White, +2.888 blend / +0.907 prior-only.
  - *Linked pairs:* two moves where the first (the upgrade) is unaffordable
    on its own and gains on blend on its own, and the second sale frees at
    least the money the upgrade lacks. The two together must be legal: bank
    ≥ 0 and at most 3 per club. Both are scored as one plan on both
    readings. There is one row per pair of players sold, holding its best
    buys (then the most bank left); the best by blend are printed
    (`LINKED_TOP`). Two moves that are each affordable alone, but legal
    together only because of the club limit, are not searched.
  - These lines change no gate. The transfer rule still judges each move on
    its own marginal, so the money-freeing move of a pair usually fails it.
    The plan search below judges such a pair as one plan.
  - *Search:* each upgrade and each money-freeing single is first scored
    alone. For each outgoing player, a single is left out of the pair search
    when three other singles with that outgoing player cost no more and each
    gains at least 0.5 more on its own (`LINK_DEPTH`, `LINK_SLACK`). A
    partner move can block one of those three by buying the same player or
    filling a club, so a cheaper, better single almost always remains. On
    GW4–7 and GW9–12 this search printed the same top ten as scoring every
    pair, in at most about half the time in the early weeks, when more
    upgrades gain.
- **Plan search** (`fpl/plan_search.py`; printed without a chip, after the
  lines above): the best plans of one, two and three free transfers, never
  more than the free transfers held. A plan is a set of sales and a set of
  buys, as many of each per position. Which buy replaces which sale makes no
  difference: it is the same squad, the same money and the same bars. For each
  number of transfers `objective` prints the best plan that passes the plan
  rule: its moves, its blend and prior-only gains over doing nothing after the
  band-low drop and the bench charge, the drop, the charge, the change in bench
  value, the summed bars, the net, the bank, the dead bench slots it creates
  and the free transfers next gameweek. `recommended plan:` then names one of
  them with its reason and its `--moves` text. The JSON carries all of it as
  `plan_search`.
  - *Plan rule:* a plan passes when it beats every smaller choice of its own
    sales and buys that is affordable and within the club limit, and beats
    doing nothing. To beat one, its blend gain must be higher by at least the
    bars of the extra transfers, and blend + prior-only of the difference must
    be at least 0. A sale that only frees money therefore counts together with
    the buy it pays for. If the buy is affordable without that sale, the
    smaller plan is compared too, and the sale has to earn its own bar.
    With `--moves`, a `plan rule:` line judges that plan. It must pass the
    rule, and its net must be within 0.5 of the best passing plan's. Plans
    with a hit are not judged.
  - *Ranking:* net is the blend gain less the summed bars. Among the passing
    plans within 0.5 net of the best (`RANK_BAND`), the recommended plan is the
    one with the fewest transfers, then the highest prior-only gain. A free
    transfer left over has no price in the ranking, because no value has been
    measured for it; the count is printed instead.
  - *The search is exact:* it finds the plans that scoring every plan would
    find. It fixes the sales, then adds buys one at a time. A player adds no
    more to a larger squad than he adds to a part of it, and the bench charge
    only lowers a score. So the squad so far, plus what each missing buy would
    add to it alone, is never below the finished plan's score. A branch is
    dropped only when that figure is too low to matter. The tests compare the
    search with scoring every plan on several hundred small random pools.
  - *A stopped search:* after 300,000 branches (`MAX_NODES`) the search stops
    and prints `STOPPED`. It then recommends nothing, and the plan door is
    closed.
- **Bench charge:** the objective gives the bench no points, so selling a
  playing substitute looks free. The plan search takes the lost bench value off
  a plan's gain, on each reading:

  `bench value = Σ over GW k and j = 1..3 of week weight_k × P(at least j starters play 0 minutes) × EP_k(j-th outfield substitute, best first)`

  `charge = max(0, bench value of the owned squad − bench value of the squad after the plan)`

  - The chances come from the outfield starters of the owned squad, each absent
    independently, and stay the same for every plan. So a plan pays for a
    weaker bench, never for selling or buying a doubtful starter. A better
    bench earns nothing. Goalkeepers are left out, and the formation limits on
    a substitution are ignored.
  - A nailed starter's chance of 0 minutes in GW N..N+5 is 0.01, 0.02, 0.04,
    0.06, 0.08 and 0.11 (`ABSENT_BY_WEEK`). It was measured on our own fielded
    outfielders of GW3–16, followed for five more weeks.
  - A lower start probability raises it to at least 0.10 below 0.85, 0.17 below
    0.70, 0.30 below 0.50, 0.50 below 0.25 and 0.80 below 0.05
    (`ABSENT_BY_START`), read from all players' calibration ledgers of GW3–16.
    A gameweek with 0 EP counts as certain absence.
  - The charge is part of the plan search, the plan rule and the plan door
    only. The verdict and every other gain are printed without it.
- **Plan door:** the `verdict:` line still judges each move on its own, so it
  refuses every plan with a sale that only frees money. The `plan door:` line
  is the one exception. It is about the recommended plan and does not depend on
  `--moves`. It is not used in a week that plays any chip: it is not printed
  with a wildcard or free hit, and in a Bench Boost or Triple Captain week the
  search counts neither the bench points nor the tripled captain:

  | Line | Meaning |
  |---|---|
  | `OPEN — --moves <X>; …` | exactly these moves may be proposed although the verdict fails them. With `--moves`, the line ends by saying whether the moves given are this plan; when they are, the exit code is 0 |
  | `CLOSED — <reason>; …` | only a plan with `verdict: PASS` may be proposed |
  | `not needed — …` | the recommended plan passes the verdict |

  It is open only when the search finished, the recommended plan fails the
  verdict, and all of these hold:
  1. The plan creates no dead bench slot.
  2. Its net is at least 1.5 (`DOOR_MARGIN`) above the default's. The default
     is the best net among doing nothing, the free moves of the greedy
     references, and the printed plans that pass the verdict. It can miss a
     better plan the verdict would accept, so it is a lower bound.
  3. With 10% (`DOOR_CUT`) taken off the EP of every player we do not own, on
     both readings, the plan still passes the plan rule and is still within 0.5
     net of the best plan of a second search on those figures. The EP of owned
     players and the band-low drops stay as they are.
  4. On those cut figures, its net is at least 1.5 above the best of the
     default's candidates.

  The line prints the net of the recommended plan and of the default, before
  and under the cut, and the free transfers next gameweek after each. The
  verdict line never changes. `PLAN_DOOR = False` removes the line and the
  exception; `PLAN_RULE_BINDING = True` makes the plan rule the verdict and
  removes the door.
- **What was measured for the plan rule and the door:** a replay of GW5–17 from
  the squad owned each week, on the predictions of that week.
  - Over the ten weeks without a wildcard or free hit, the recommended plans
    gained 6 squad points over doing nothing, the plans actually made 55 and
    the greedy reference 24. The recommended plans less the plans made is −49,
    with a 95% interval of −133 to +30. Every interval includes zero, so the
    replay does not say which is better.
  - Taking 10% off the EP of bought players changed 7 of the 8 recommended
    plans, and all 8 of the greedy reference's. That is why the plan rule is
    not the verdict, and why the door asks for the cut.
  - In the replay the door is open only at GW17, for Gabriel → Thiaw, E.Le Fée →
    B.Fernandes and Isak → Calvert-Lewin: net +11.24, and +3.03 under the cut,
    against +6.14 and −0.54 for the default. It stays open there up to an 11%
    cut and is closed from 12%.
  - With random noise of 10% on each player's EP, the door opens in 21% of
    draws at GW17 and in 1–9% at GW13, GW15 and GW16. The replay is not
    evidence for the door, because the door was designed after its results
    were seen, and no week in which it was open has a result yet.
  - Review it at the GW24 deadline and again at GW30, on the plans, defaults
    and points of the weeks in which the door was open or the recommended plan
    differed from the plan made. Set `PLAN_DOOR` to False if a door plan breaks
    a limit, or if three or more were made and together trail their defaults by
    more than 10 points. Set `PLAN_RULE_BINDING` to True only after eight weeks
    in which the two plans differed, with the whole 95% interval of the
    difference above zero.

## 8. Backtest

`fpl backtest` scores past rounds again under a changed model (a variant) and
compares it with the current model on the same player-rounds. It reads only
files already on disk: no network, no credentials.

A change is judged by the gate: fixed rules (`fpl/gate_rules.py`, version
`mse-1`) applied on fixed dates (`fpl/gate_protocol.py`). A change to a rule,
a threshold or a formula needs a new version name; a test pins the version
and a digest.

The digest covers the thresholds and the code of `fpl/gate_rules.py`, its
printed notes included and its comments left out. It does not cover the code
that applies the rules: which lines are compared and how they are grouped,
which level and rounds a candidate gets, and which verdict switches a setting
on. Tests hold that code instead (`tests/test_gate_protocol.py`,
`tests/test_backtest_look.py`), and each look keeps the hash of every module of
`fpl` that the backtest loads.

### The rules

Expected points are a mean, and the lowest squared error belongs to a
forecast of the mean. The lowest absolute error belongs to a forecast of the
median. Points are skewed, so their median is below their mean, and a test on
absolute error rewards any change that simply predicts less. The gate
therefore judges on squared error.

For one player in one round, a is his points, b the current model's
prediction and v the variant's. Then d = (a − v)² − (a − b)². Below 0 the
variant is better. ΔMSE is the mean of d.

| Rule | Condition | Applies to |
|---|---|---|
| all players | the upper bound of ΔMSE over all scored rounds is below 0 | every candidate |
| top 50 | ΔMSE over each round's 50 highest predictions of the current model is not above 0 (equal predictions: the lower id) | every candidate |
| fresh rounds | ΔMSE over the rounds nobody had used is not above 0; at least 3 such rounds | every candidate |
| level control | the variant also beats the current model moved to the variant's own average and spread, with the upper bound of that difference below 0 | kind `model`; for kind `level` it is only printed |

- The upper bound is one-sided: mean + t × standard error. The standard error
  allows for luck shared within a round and for luck a club carries all
  season. With M rounds and C clubs, and V summed over each group of lines,
  V = V_round × M/(M−1) + V_club × C/(C−1) − V_(round and club), and never
  less than the round part alone. t has min(M, C) − 1 degrees of freedom.
- "Moved to the variant's own average and spread" is the straight line in b
  that fits v best. It stops a change that moves or spreads every prediction
  in the same way from passing as new knowledge. It does not stop a change
  that moves only some of them (see What the gate cannot do).
- "Below 0" means below −1e-9 and "not above 0" means at most 1e-12, so
  rounding error decides nothing. The unchanged model fails.

| Verdict | Meaning |
|---|---|
| `PASS` | every rule holds; the setting is switched on |
| `NOT SHOWN` | every estimate favours the change, but an upper bound does not clear 0. Nothing is proved either way: the change may help, and it may do harm |
| `FAIL` | at least one estimate goes against the change |

Printed but never judged: ΔMAE and the rounds won on it, ΔMSE by position and
by round, the bias of both sides (with a note when it moves away from 0 by
more than 0.02), and how much of ΔMSE a change of average and spread alone
gives (`level part`). A `PASS` with a gain under 0.005, 0.1% of the squared
error, says `small`.

### When a verdict is given

There are three looks: after rounds 18, 26 and 34 are data-checked. A look is
one run of `--record-all`. It judges the candidates in the manifest over
rounds 3 up to the look's round and writes each record once. It cannot be run
earlier, on other rounds, or twice. It judges the manifest beside its records,
and only rounds whose inputs are known to be the decided ones: it refuses a
round outside git, with no decision commit, or with files that commit does not
hold.

Before its first verdict a look writes `data/model/gates/looks/gw<round>.json`:
the manifest entries, the level and rounds of each verdict, the current model
and the overrides, and hashes of the code and of the results. A look that was
stopped has already shown results, so it goes on only while all of this is
unchanged, and otherwise names what changed. A stopped look is not a look
taken: its rounds stay closed and its candidates still wait. A look that
stopped before it wrote any record but the current model's own has shown
nothing, so it may be opened again after a change. When a fault in the code
stops a look later than that, only the user can decide to open it again.

Rounds up to the last look are spent: anyone may use their results to develop
a change. Before the first look, rounds up to 15 are spent. Later rounds are
closed to every changed model until their look. On a closed round,
`fpl backtest` with a change does not open the results. It prints how many
predictions change, and by how much. `--set`, `--sweep`, `--inputs-policy`,
`--rerate-fixtures` and `--no-drift-check` all count as changes. The same
holds, on every round, for the setting of a `prior` or `grid` candidate that
waits for its first verdict, so that its value cannot be adjusted to what was
seen. The current model itself may be scored on any round, but on a closed
round only when the inputs are known to be the decided ones. A constant in
`DEFAULT_CONFIG` that differs from the model the records say production runs
counts as a change of that setting. The
records under `data/model/gates/` count even when `--gates-root` names another
folder. `fpl calibrate`, `conditions` and `persistence` read recorded
predictions and are not affected.

A candidate is a manifest entry: settings at fixed values, usually one
setting. Its `basis` says how the value was chosen:

| Basis | When | Scored rounds | First level |
|---|---|---|---|
| `prior` | the value was fixed without scoring any value of the setting | 3 to the look | 5% |
| `grid` | the value was picked from at most five, on spent rounds | 3 to the look | 2.5% |
| `developed` | the change was shaped on spent rounds in any other way | from `fresh_from` to the look, at least 8 | 5% |

A signal that `calibrate`, `conditions` or `persistence` has compared with
results counts as scored. A setting built on such a signal cannot be `prior`.
From the commit that enters a candidate until its look, the entry is withdrawn
only for a reason that does not come from the results of closed rounds, and
`retired` states that reason.

- `fresh_from` is the first closed round when the entry was committed: 16
  before the first look, 19 between the first and the second.
- A candidate that did not pass may be judged again at the next look, at half
  its last level, with the rounds since its last verdict as the fresh ones.
  Below 1.25% it gets no more verdicts this season.
- A look judges at most four candidates.
- An entry must not change after a look has judged it, and an entry added
  after a look cannot claim the rounds that look released. The run refuses
  both. A new value is a new candidate with a new name. The same settings
  under a new name are refused, also when a setting the current model already
  has is added or left out, so a new name never gives back a level already
  used.
- A candidate counts as switched on when the current model has its settings,
  not because it once passed. One that passed but was dropped from the
  combination is judged again like any other.
- A sweep gets no verdict. The value it suggests can enter as `grid`.

The run cannot check whether the stated `basis` is true. The person who adds
the entry answers for that.

### What the gate cannot do

- **It recognises only large gains.** With 16 rounds, a gain that differs from
  player to player passes about half the time when it is worth 0.022 of
  squared error. That is more than a quarter of everything the opponent and
  the venue are worth in the model (0.081). A real gain of 0.01 passes
  about 1 time in 4 when it differs by player, and 1 time in 10 when it
  differs by club. `NOT SHOWN` is the likely answer for a small improvement.
- **A useless change passes sometimes.** An equally wrong change passes the
  all-players rule at most about as often as its level says. With three
  useless candidates in a look, the chance that one passes is about 1 in 10.
- **A real gain can carry a wrong change through.** On rounds 3–15, adding 0.2
  points to players with a start chance between 0.05 and 0.6 is a real
  improvement. Together with cutting the DefCon chance to 0.6 of its value for
  everyone outside the top 50, which fails alone, it still passes. No rule on
  squared error can see this. The protection is one setting per candidate,
  with its value fixed before the look.
- **A flat rise for some players can pass.** The level control removes one
  straight line, so it sees only a change made to every prediction alike. On
  rounds 3–15, adding 0.1 or 0.2 points to every forward passes all the rules,
  and so does adding 0.1 or 0.2 to every prediction between 0.5 and 2. The
  current model predicts these players too low on average, so the gain is
  real, but it corrects an average and holds no knowledge of any player. When
  a candidate mostly raises one position or one range, the user hears so
  before it is switched on.
- **`NOT SHOWN` does not mean harmless.** Two of the deliberately wrong changes
  in the tests read `NOT SHOWN`, not `FAIL`: adding 0.19 to every prediction
  under 2, and raising every prediction under 2.5 by 15%.
- **The level control is blunt.** Adding 0.4 instead of 0.2 to those same
  players lowers the squared error more, but fails the level control. When a
  candidate fails on that rule alone, both figures go to the user.
- **It covers only this command.** A changed model whose predictions are
  written with `ep --out` and scored by hand, or by `calibrate` on another
  analysis folder, is not stopped. Doing that on closed rounds spoils them.
- **It cannot tell that the model's code was edited.** A changed constant in
  `DEFAULT_CONFIG` is noticed, but a changed formula in `fpl/ep.py` is scored
  as the current model. Every new formula goes behind a `ModelConfig` field
  that is off by default. A look that was stopped does notice any change to
  the modules of `fpl` that the backtest loads.
- **Marking a waiting candidate `retired` opens its setting.** The setting may
  then be scored on the spent rounds, and nothing stops the entry from being
  made live again before its look. Do not do that: such an entry has seen
  results, so its basis is no longer true. During a stopped look the setting
  stays hidden.
- **A killed look can leave a hidden verdict.** A process killed just before a
  record is saved can leave a file `.<entry>-gw<N>.json.part` in
  `data/model/gates/`, and that file may hold a verdict. Do not open it, and
  delete it before a look is opened again.
- **A setting can be refused without a verdict of its own.** A setting judged
  on top of another candidate that passed, and was then dropped from the
  combination, can be refused when it is entered alone later: the records
  count it as already judged.
- **It guards against mistakes, not intent.** Whoever deletes or edits the
  records can open any round. The records are in git, so it shows.

The tests hold the evidence. `tests/test_gate_placebos.py` applies
deliberately wrong changes to the predictions of rounds 3–15 and expects each
to break at least one rule. `uv run pytest -m slow tests/test_gate_false_pass.py -s` measures how
often an equally wrong change passes the interval, in about half a minute.

### Running a look

First check that every round loads, in time to find a missing file. Do this
before the look's last round is played, and again before the look itself:

```
uv run python -m fpl backtest --gw 18 --rounds 3-17 --rerate-fixtures
uv run python -m fpl backtest --gw 19 --rounds 3-18 --rerate-fixtures
```

While a round in the list is closed, this opens no results. It prints which
candidates the next look would judge, or why it would refuse the manifest. Then
it prints one line a round: whether its inputs match the decision commit and
its players have their history, and whether its results are saved and final. It
exits 1 when the manifest is wrong or a round does not load.
`--rerate-fixtures` belongs in it because the first look needs it too.

A look needs each round's files as they were decided. Transfers applied after
the decision commit refresh that week's bootstrap, so a round can differ from
its commit in an ordinary week. The check and the look then print, for each
such round, the command that brings the decided files back:

```
git checkout <decision commit> -- data/raw/gw<N>/bootstrap.json data/raw/gw<N>/.meta/bootstrap.json
```

First commit the refreshed files, or copy them somewhere else: the command
writes over them, and an uncommitted copy is lost. Then run it as printed, from
the top of the repository. When the look is closed, put
the later files back, from your copy or with `git checkout HEAD -- <the same
files>` if you committed them. A stopped look must be finished first.

Run the look once its last round is data-checked and the collector has saved its
event-live snapshot. When the snapshot is missing, the refusal names the
command that fetches it. For the first look:

```
uv run python -m fpl backtest --gw 19 --rounds 3-18 \
  --manifest data/model/gates/manifest.toml --record-all
uv run python -m fpl gates --gw 19 --summary
uv run python -m fpl gates --gw 19 --render
```

For the second, `--gw 27 --rounds 3-26`; for the third, `--gw 35 --rounds
3-34`. Then:

1. If `combined.json` ships a setting, change its constant in `fpl/ep.py`. A
   test fails until `DEFAULT_CONFIG` equals `combined.json`'s
   `shipped_config` with the user overrides applied. If `overrides.toml` sets
   the same field to another value, the user removes one of the two.
2. If the positions with a starter skill above 0 have changed, change
   `objective.P4_CALIBRATED` and §9.
3. Commit the records, the rendered table and the constants together, between
   two gameweek cycles.

A run that stops halfway goes on from the records it wrote when it is started
again with nothing changed. Until then, merge no change to a module of `fpl`
that the backtest loads. `combined.json` is written last and closes the
look. Commit `looks/` with the records.

Run `fpl conditions` over the pooled rounds only after the first look has
closed.

### Candidates for the first look

| Entry | Setting | Basis | Why this value |
|---|---|---|---|
| `club-half-life` | `club_half_life_matches=5`, fixtures rated again | `grid` | 5 was chosen after rounds 3–15 had been examined. Half-lives of 3 and 8, and a version that keeps the prior's share, were scored on the same rounds and not taken. |
| `history-k` | `blend_k_history_low=300` | `grid` | the mildest cut considered: half the present K for a player with no history. A few matches of xG are noisy, and a lower K for everyone made the squared error worse. For a player with no history this equals `blend_k_no_history=300`, one of three values in a sweep on rounds 3–11 under the old rules, so part of its effect had been scored and it is held to the stricter level. No other value of this setting was scored. |

`half-life-override` is printed for information: the user's half-life of 3
against none. It gets no verdict.

Two places are free. Another change, for example one for player form, may take
one of them on one of two conditions, both met by a commit made before the
first look runs:

- **Blind** (`basis = "prior"`, `scored_from = 3`, `fresh_from = 16`): one
  setting at one value, chosen by reasoning and from facts already published.
  No version of it has been scored on the results of any round. The code, off
  by default, and the entry are both committed. It is judged at the first
  look.
- **Developed** (`basis = "developed"`, `scored_from` and `fresh_from` both
  16): versions of it were tried on rounds up to 15. It is judged at the
  second look, on rounds 16–26. If it is committed after the first look, both
  fields are 19 and the rounds are 19–26.

A change that only corrects the average level of the predictions (kind
`level`) does not have to meet the level control. None is entered, because
the user has not agreed to that way in.

### What earlier tests found

Every test before `mse-1` was judged on absolute error, under rules that the
table at the end of this section calls `mae-5`. Those rules passed changes
that make the model worse, such as every prediction cut by 2.5%. The records
stay as they were written, and none of their verdicts switches a setting on.
Every change they judged failed, so `combined.json` ships the constants the
model ran before the backtest existed.

Production differs from those constants in one setting, which the user
switched on on 2 December 2026 although it failed its gate: recent matches
weigh more, with a half-life of 3 played matches (`HALF_LIFE_MATCHES = 3`,
§2). The user wants recent form to count more than older form, and the
evidence neither supports nor contradicts that. On rounds 3–12 (4,492
player-rounds) it was neutral to slightly better, ΔMAE −0.0007, and neutral
for started midfielders and forwards priced £6.5m or more. Players files up
to GW14 carry model `64ad9c9c`, which weighs every match equally; later ones
carry `818bf3ed`.

The code for each other tested change is kept, switched off. Each is a
`ModelConfig` field whose default is a constant in `fpl/ep.py`:

| Change | Setting (production value) | Gate records (rounds) |
|---|---|---|
| a different blend K | `BLEND_EQUIV_MINUTES` (stays 600) | `prior-weight` (3–7), `prior-weight-gw11` (3–11) |
| a separate blend K for players with no PL history | `blend_k_no_history` (None) | `no-history-k` (3–7), `no-history-k-gw11` (3–11) |
| weighting recent matches more | `HALF_LIFE_MATCHES` (3, user override) | `recency` (3–7), `recency-gw11` and `recency-halflife-gw11` (3–11) |
| adjusting xG and xA for the opponent | `OPPONENT_ADJUST` (False) | `recency` (3–7), `recency-gw11` (3–11) |
| adjusting saves for the opponent | `OPPONENT_ADJUST_SAVES` (False) | `saves-adjust` (3–7), `saves-adjust-gw11` (3–11) |
| blend weight from recency-weighted minutes (§2) | `BLEND_ON_EFFECTIVE_MINUTES` (False) | `effective-minutes` (3–7), `effective-minutes-gw11` (3–11), both run without a half-life; withdrawn before the first look: it had been scored on rounds 3–15 with the half-life on |
| finishing multiplier | `FINISHING_K` (None) | `finishing` (3–7), `finishing-gw11` (3–11) |
| dividing saves by the keeper's own club's defence | `SAVES_CLUB_NORMALISE` (False) | `saves-club` (3–7 only) |
| a blend K that grows with the player's prior minutes (§2) | `BLEND_K_HISTORY_LOW` (None) | none yet: to be judged at the first look, at 300 |
| weighting a club's recent matches more in its ratings (§6) | `CLUB_HALF_LIFE_MATCHES` (None) | none yet: to be judged at the first look, at 5 |

Each test was first recorded on rounds 3–7. A record whose name ends in
`-gw11` runs the same test on rounds 3–11. `recency-halflife-gw11` is an extra
test: recent matches weighted without the opponent adjustment, down to a
half-life of 1 match.

A replay of rounds 3–15 tried a club half-life of 5 matches (§6), with both
sides rated again. The mean squared error of the player predictions fell by
0.0090, about 0.15% of its size, with a 95% interval, allowing for shared
errors within a round and within a club, of [−0.022, +0.004]. About half of
the gain comes from round 15. The half-life did better than 98.5% of 400
trials in which each club's matches were put in a random order (93.5% with
round 15 left out), so the order of the matches does seem to matter. The gain
does not come from the extra weight the setting gives the prior: that weight
without the recency gave no gain. The same rounds had been examined before,
when the value 5 was chosen, so this is a reason to test it and not proof.

Two tests asked whether the analysts should stop discounting players at
promoted clubs (`drop-promoted`) and players with no PL history
(`drop-no-history`). Neither supported a change, so the analyst instructions
stay as they are (§2).

`fpl persistence` found no evidence that a player's recent prediction errors
carry over to his next round, so no form term was built (§10). The
`persistence-gw11` record repeats the test on the ledgers of rounds 1–11 and
agrees. The test could not rule out a small carry-over either: the interval
includes 0 (window 3: slope +0.036, CI [−0.047, +0.119]).

`p4_gw` breaks near ties in `objective` only for the positions where it beats
a plain base rate among likely starters. The `p4` calibration in
`combined.json` decides those positions (§9).

### Where the records live

- `data/model/gates/<name>.json`: one record per test, written once. The
  record of a look is named after its entry and the look, such as
  `history-k-gw18`. It holds the rules' version and digest, the level, and
  the scored and fresh rounds.
- `data/model/gates/manifest.toml`: the entries in the order they run. An
  entry marked `retired`, with a reason, is never run.
- `data/model/gates/combined.json`: every passing candidate together, and
  `shipped_config`, the full set of constants that must ship.
- `data/model/gates/overrides.toml`: settings the user switched on without a
  passing gate, one `[[override]]` each with `field`, `value` (`"none"` for
  None), `date` and `reason`. The file is written by hand, and the loader
  refuses an unknown field, a value of the wrong type or one the model
  rejects, a field named twice, and an empty reason.
- `data/model/gates/archive/`: records that were replaced, such as the
  `combined.json` of the look before.

The records are derived from files on disk, but they are committed: they are
the evidence for each model decision.

`fpl persistence --gw 8 --window 3 --min-starts 2 --record persistence` writes
a record of its own; `--force` archives the old one. It exits 3 when the
result is not significant.

### Trying a change on spent rounds

`uv run python -m fpl backtest --gw 16 --rounds 3-15 --set blend_floor=0.3`
prints the gate's figures without a verdict and writes nothing.

- `--sweep key=v1,v2,… --cv` tries several values, the current one first. For
  each round it picks the value with the lowest squared error on the other
  rounds and scores the held-out round with it. It then names the value
  picked most often, ties to the earlier one.
- `--inputs-policy` changes the analysts' inputs rather than the code, for
  example removing their `attack_mult` from players at promoted clubs.
- `--detail` adds the groups of players at promoted clubs and with no PL
  history; `--format json` and `--out` give the full document.
- `--analysis-root`, `--decisions-root` and `--retro-root` move the inputs.
  `--max-ledger-n-gap N` exits 1 when a round's line count differs from its
  calibration ledger's by more than N.
- The match history comes from the season store beside `--data-root`
  (`data/store/`), synced first when it is behind the raw tree; `--store`
  names another file.

### Which rounds, and what is read

A round r can be scored when it has analyst inputs under
`data/analysis/gw{r}/` and a final event-live snapshot at
`data/raw/gw{r+1}/event-live-e{r}.json`. Final means its `.meta` sidecar says
`final: true`, or a kept bootstrap of a later gameweek, fetched no later than
the snapshot, shows round r data-checked. An archived bootstrap under
`.archive/` never counts: git ignores it, so a proof resting on it could not
be checked from the committed files. This is the same rule the season store
uses (`fpl.store.live_final`), and each gate record names the file that
proved each round final, under `data.actuals.<round>.basis`. The gates use
rounds from 3 on: before
GW3 the analysts computed EP by hand, so there is no code prediction to
compare with.

Nothing from after a round's deadline may reach its prediction:

- every model input (the gw r `bootstrap.json` and `fixtures.json`) must
  have been fetched before round r's deadline, by its sidecar;
- this season's match rows come from the season store as of round r, so only
  from rounds before r, for the players `fpl ep` reads: those shortlisted in
  the gw r bootstrap plus the round's inputs ids. Their past seasons come from
  whichever summary the raw tree holds, as past seasons do not change during
  a season;
- with `--history-from summaries` they come instead from the gw r cached
  summaries, each fetched before the deadline and holding only rounds before
  r. This reading works for rounds 3–6 only: from round 7 the analysts
  judged players whose summaries were not cached that gameweek, and from GW9
  the collector keeps a summary only for players with no past seasons on file;
- the inputs on disk must equal those in the round's decision commit (the
  commit that first added its final.md); `--no-drift-check` skips this;
- the actual points come only from the final event-live snapshot.

A player the coverage rule (§3) requires but the analyst left out is not
scored, as in production, and the run names him in a warning instead of
refusing. A player the analyst did judge but who has no history in the
chosen source refuses the round, naming the round and how many players: he
would be scored on the league mean, and a backtest must not do that
silently.

The baseline is today's code run on the recorded inputs. It is not the
calibration ledger, which scores what was predicted at the time. The
per-round table prints the gap as `code drift`: the mean difference per
player between the two predictions. In `baseline.json` it is about 0.05
points for rounds 3–6 and 0.0005 for round 7. Round 7's small gap comes from
the season store: it gives 13 players the analysts judged a history that
the round-7 summaries did not hold, so they are no longer scored on the
league mean. In the `-gw11` records the gap is about 0.0005 for round 8 and
0 for rounds 9–11.

### Rating the fixtures again

A round is normally scored on its saved `fixtures.json`, which holds ratings
already worked out, so a change to the ratings would have no effect.
`--rerate-fixtures` rates every round again, as `fixtures-rate` would have
for that gameweek, for the baseline and the variant alike, each at its own
club half-life. The analysts' inputs stay as they were. The output's first
line then ends in `fixtures re-rated`.

- For round r it reads the gw r `bootstrap.json` and `fixtures.json`, both
  fetched before the deadline, the match rows of rounds before r, and
  `club-priors.json`. The drift check also covers `club-priors.json`, for
  every round whose decision commit holds that file.
- The match rows are limited by round number, not by fetch time: the
  event-live snapshots of rounds 2–5 were fetched again in October, so a late
  correction to one of those matches would be included. The players' own
  match history has the same limit.
- With no half-life, the re-rated file equals the saved one exactly from
  GW6 on (GW6 differs only by a final line break). In GW3–GW5, rated before
  `fixtures-rate` existed, no rating differs by more than 0.01 and no λ by
  more than 0.02.
- Without the flag, a config with a club half-life is refused.
- In a `--record-all` run, an entry asks for this with `--rerate-fixtures` in
  its arguments. A comparison also re-rates both sides whenever the saved
  `fixtures.json` of any of its rounds was rated at another club half-life
  than either of its configs. That happens to the later entries and to
  `combined.json` once a half-life passes. The two sides of a comparison are
  therefore always rated in the same way. Each record says which way under
  `data.fixtures`: `saved` or `re-rated`.

### How a look judges several candidates

Each candidate is judged against the model production runs, plus the
candidates that passed before it in the same look, so it must add something
to them. `combined.json` then judges all the passing ones together, by the
same rules at 5%, on the rounds they were all scored on. If that fails, the
last one is dropped and the rest judged again, until they pass or none is
left; dropped names go in `reverted`. This step can only take a pass away. A
setting that ships is part of the model later looks compare with. A
`calibration` entry (`p4`) records the `p4_gw` scores and has no verdict.

The tables between the markers below are generated from the records by
`fpl gates --render`; do not edit them by hand.

<!-- gates:begin -->
Not judged under the present rules. A verdict here was given under the old rules (`mae-5`, absolute error) and switches no setting on:

| Gate | Kind | Rounds | Grid | Ship value | ΔMAE | CI | Bias | Wins | Verdict | Reasons |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | model | 3-7 | — | — | — | — | — | — | — | reference: n 2127, bias +0.183, MAE 1.643 |
| effective-minutes | model | 3-7 | — | — | +0.0000 | [+0.000, +0.000] | +0.183→+0.183 | 0/5 | FAIL | ci: upper +0.000 ≥ 0; effect: ΔMAE +0.0000 > −0.01; rounds: won 0 of 5, need 4 |
| p4 | calibration | 3-7 | — | — | — | — | — | — | — | p4 skill GKP +0.160 (starters +0.0201), DEF +0.095 (starters −0.0001), MID +0.094 (starters −0.0027), FWD +0.156 (starters +0.0147) |
| prior-weight | model | 3-7 | blend_k=600,300,450,900,1200 | — | −0.0043 | [−0.008, −0.001] | +0.183→+0.192 | 5/5 | FAIL | effect: ΔMAE −0.0043 > −0.01 |
| drop-promoted | policy | 3-7 | — | — | +0.0021 | [−0.001, +0.005] | +0.183→+0.174 | 1/5 | FAIL · slice promoted FAIL: n 319, ΔMAE +0.0140 [CI −0.003, +0.031], bias +0.137→+0.077 · hypothesis not supported | ci: upper +0.005 ≥ 0; effect: ΔMAE +0.0021 > −0.01; rounds: won 1 of 5, need 4 |
| drop-no-history | policy | 3-7 | — | — | +0.0017 | [−0.001, +0.004] | +0.183→+0.173 | 1/5 | FAIL · slice no_history FAIL: n 462, ΔMAE +0.0080 [CI −0.004, +0.020], bias +0.345→+0.298 · hypothesis not supported | ci: upper +0.004 ≥ 0; effect: ΔMAE +0.0017 > −0.01; rounds: won 1 of 5, need 4 |
| no-history-k | model | 3-7 | blend_k_no_history=none,150,300 | — | +0.0002 | [−0.002, +0.003] | +0.183→+0.183 | 2/5 | FAIL · slice no_history FAIL: n 462, ΔMAE +0.0011 [CI −0.010, +0.012], bias +0.345→+0.343 · hypothesis not supported | ci: upper +0.003 ≥ 0; effect: ΔMAE +0.0002 > −0.01; rounds: won 2 of 5, need 4 |
| recency | model | 3-7 | half_life_matches=none,2,3,4,6; opponent_adjust=false,true | — | +0.0007 | [−0.001, +0.002] | +0.183→+0.185 | 3/5 | FAIL | ci: upper +0.002 ≥ 0; effect: ΔMAE +0.0007 > −0.01; rounds: won 3 of 5, need 4 |
| saves-adjust | model | 3-7 | — | — | +0.0001 | [−0.000, +0.000] | +0.183→+0.183 | 1/5 | FAIL | ci: upper +0.000 ≥ 0; effect: ΔMAE +0.0001 > −0.01; rounds: won 1 of 5, need 4 |
| finishing | model | 3-7 | finishing_k=none,20,10,5,2,1 | — | −0.0026 | [−0.008, +0.002] | +0.183→+0.192 | 4/5 | FAIL | ci: upper +0.002 ≥ 0; effect: ΔMAE −0.0026 > −0.01 |
| saves-club | model | 3-7 | — | — | −0.0003 | [−0.001, +0.001] | +0.183→+0.184 | 4/5 | FAIL | ci: upper +0.001 ≥ 0; effect: ΔMAE −0.0003 > −0.01 |
| persistence | persistence | 1-7 | — | — | — | — | — | — | not significant | window 3: n 711, slope +0.034 [−0.095, +0.162], r +0.020; window 1: n 1098, slope +0.007 [−0.046, +0.060], r +0.007; window 2: n 805, slope +0.018 [−0.083, +0.119], r +0.013 |
| persistence-gw11 | persistence | 1-11 | — | — | — | — | — | — | not significant | window 3: n 1390, slope +0.036 [−0.047, +0.119], r +0.022; window 1: n 1817, slope +0.026 [−0.015, +0.066], r +0.026; window 2: n 1417, slope +0.017 [−0.051, +0.085], r +0.012 |
| recency-gw11 | model | 3-11 | half_life_matches=none,2,3,4,6; opponent_adjust=false,true | — | −0.0016 | [−0.004, +0.001] | +0.195→+0.199 | 6/9 | FAIL | ci: upper +0.001 ≥ 0; effect: ΔMAE −0.0016 > −0.01; rounds: won 6 of 9, need 8 |
| recency-halflife-gw11 | model | 3-11 | half_life_matches=none,1,2,3,4,6 | — | −0.0010 | [−0.005, +0.003] | +0.195→+0.199 | 6/9 | FAIL | ci: upper +0.003 ≥ 0; effect: ΔMAE −0.0010 > −0.01; rounds: won 6 of 9, need 8 |
| prior-weight-gw11 | model | 3-11 | blend_k=600,300,450,900,1200 | — | −0.0040 | [−0.006, −0.002] | +0.195→+0.204 | 8/9 | FAIL | effect: ΔMAE −0.0040 > −0.01 |
| drop-promoted-gw11 | policy | 3-11 | — | — | +0.0020 | [+0.000, +0.004] | +0.195→+0.187 | 2/9 | FAIL · slice promoted FAIL: n 603, ΔMAE +0.0135 [CI +0.003, +0.024], bias +0.147→+0.093 · hypothesis not supported | ci: upper +0.004 ≥ 0; effect: ΔMAE +0.0020 > −0.01; rounds: won 2 of 9, need 8 |
| drop-no-history-gw11 | policy | 3-11 | — | — | +0.0023 | [+0.001, +0.004] | +0.195→+0.185 | 1/9 | FAIL · slice no_history FAIL: n 898, ΔMAE +0.0103 [CI +0.003, +0.018], bias +0.261→+0.216 · hypothesis not supported | ci: upper +0.004 ≥ 0; effect: ΔMAE +0.0023 > −0.01; rounds: won 1 of 9, need 8 |
| no-history-k-gw11 | model | 3-11 | blend_k_no_history=none,150,300 | — | −0.0015 | [−0.003, +0.000] | +0.195→+0.195 | 7/9 | FAIL · slice no_history FAIL: n 898, ΔMAE −0.0066 [CI −0.014, +0.001], bias +0.261→+0.264 · hypothesis not supported | ci: upper +0.000 ≥ 0; effect: ΔMAE −0.0015 > −0.01; rounds: won 7 of 9, need 8 |
| saves-adjust-gw11 | model | 3-11 | — | — | +0.0001 | [−0.000, +0.000] | +0.195→+0.195 | 2/9 | FAIL | ci: upper +0.000 ≥ 0; effect: ΔMAE +0.0001 > −0.01; rounds: won 2 of 9, need 8 |
| effective-minutes-gw11 | model | 3-11 | — | — | +0.0000 | [+0.000, +0.000] | +0.195→+0.195 | 0/9 | FAIL | ci: upper +0.000 ≥ 0; effect: ΔMAE +0.0000 > −0.01; rounds: won 0 of 9, need 8 |
| finishing-gw11 | model | 3-11 | finishing_k=none,20,10,5,2,1 | — | −0.0016 | [−0.005, +0.002] | +0.195→+0.203 | 6/9 | FAIL | ci: upper +0.002 ≥ 0; effect: ΔMAE −0.0016 > −0.01; rounds: won 6 of 9, need 8 |
| combined | combined | 3-7 | — | ships baseline (no passing entries) | — | — | — | — | — | — |

Switched on by the user, not by a gate:

| Setting | Date | Reason |
| --- | --- | --- |
| half_life_matches=3 | 2026-12-02 | user override: recent form should count more (last 3 > last 5 > season > last season); the evidence is neutral — fails the gate on effect size only, rounds 3–12 ΔMAE −0.0007, neutral on started MID/FWD £6.5m+ |
<!-- gates:end -->

## 9. Consistency columns

Two columns describe how steady a player is, not how many points he is
expected to score. Neither is an EP term: `ep_gw` and `ep_total6` never use
them. `objective` uses them only to break a near tie between two transfers.

### `p4_gw` — chance of 4 or more points

`p4_gw[g]` is the chance the player scores at least 4 points in GW g:
`p_start × P(points ≥ 4 | he starts)`. Given a start, `fpl/consistency.py`
builds the whole points distribution for each fixture from the same means the
EP formula uses (§1), adding these independent parts:

- appearance: 2 points with the chance of playing 60+ minutes, else 1;
- clean sheet: the position's clean-sheet points, in the 60+ branch only;
- goals: a Poisson count with the goal mean, times the position's goal points;
- assists: a Poisson count with the assist mean, times 3;
- DefCon: 2 points with the DefCon chance;
- saves: one point per 3 saves, the saves a Poisson count.

A double gameweek adds both fixtures; a blank gameweek gives 0. Some scoring
is left out, and each omission pushes the chance one way:

| Left out | Effect on `p4_gw` |
|---|---|
| bonus points | too low |
| substitute appearances (a non-start counts as 0) | too low for rotation players |
| goals conceded, and its link to the clean sheet | too high for GKP and DEF |
| cards, own goals, missed penalties | too high |
| penalty saves | slightly too low for GKP |

### `returns5` — returns over the last five rounds

`returns5` is `[k, n]`: of the rounds GW−5 to GW−1 in which the player had a
match row, n counts them and k counts those where his raw points totalled 4 or
more. A double gameweek's rows are added first; a round where he did not play
still counts in n, because being available is part of being steady.

### The tie-break in `objective`

When two single transfers share the same outgoing player and both pass the
transfer rule, neither breaking a move the reference has already taken, and
the second is within 0.5 EP6 of the best, `objective`'s greedy reference
picks the steadier incoming player:

1. the higher mean `p4_gw` over the next 3 GWs, when the gap is at least 0.03
   and the position is calibrated (below);
2. else the higher return rate k/n, when both players have at least 3 rounds
   and the gap is at least 0.2;
3. else the move ahead on EP6.

It applies to single transfers only, not to wildcard packages. Its
`tie-break move:` line names the winner, and a plan that takes the other move
fails the reference check.

### Which positions are calibrated

`p4_gw` decides a tie only for a position where it beats a plain base rate
among likely starters (`p_start` 0.5 or more), judged by Brier score with each
round's base rate taken from the other rounds. The tie-break only ever compares
two players expected to start, so the skill over all players, which mostly
rewards knowing who will play, is not the test.

The `p4` calibration record (data/model/gates/p4.json) and `combined.json`
hold the scores; the `p4` row of the gate table in §8 shows them. The
positions with a starter skill above 0 are `objective.P4_CALIBRATED`, and the
`ep` table shows `p4` only for those positions. The calibrated positions are
GKP and FWD. A test keeps the constant and this sentence equal to
`combined.json`.

## 10. Form

There is no form term. A form term would add a share of a player's recent
prediction errors to his next prediction, and it is worth adding only if those
errors carry over from one round to the next. `fpl persistence` measures that
on the calibration ledgers: for each player who started a round, it compares
his error in that round with his mean error over the rounds before it that he
started. The record is data/model/gates/persistence.json and its numbers are
in the gate table in §8: the slope is close to 0 and its interval includes 0
for every window tried (1, 2 and 3 rounds). So the ledgers give no evidence
that recent errors predict the next one, though the interval is too wide to
rule out a small effect.

Two cautions when reading the measurement:

- The GW1–2 ledgers score EP that the LLM analyst computed by hand, and the
  GW3 onward ledgers score EP that the code computed. The pooled errors mix
  the two.
- `objective`'s prior-only reading builds predictions at prior weight 1, so
  a form term would be 0 there by construction.

No setting for player form is ready for the first look of the gate (§8), and
none is entered. What exists is one printed reading for the player analyst.
The rest of this section holds plans that have no code.

### The `role` reading

`fpl players --role` prints two columns for the player analyst (`fpl/role.py`).
Both are empty for a player without a flag.
Take the matches the player's present club has played before GW N, in kickoff
order. A blank gameweek adds none and a double adds two.

- `role`: `3/3 · 1/7 before · 82'` means that he started all of the club's
  last three matches and one of the seven before them, and that his recent
  starts lasted 82 minutes on average (`-` when he started none of the last
  three). There is no reading until the club has played seven matches. A start for a
  former club does not count, so a signing's earlier matches read as not
  started.
- `role_flag`: set when his starts changed and last week's start chance for
  this gameweek did not follow. That chance is the second `p_start_gw` value
  in gw N−1's inputs, or `p_start` for a row without the array. A player with
  no row there gets no flag.

| `role_flag` | Last three matches | Matches before them | Last week's chance for GW N |
|---|---|---|---|
| `rise` | started all three | started at most 40% | below 0.70 |
| `dip` | started at most one | started at least 80% | 0.70 or more |

The flag is a question for the analyst, not a number. The limits in the table
are judgement and have not been compared with results. `ep`, `objective`, the
red team, the finalizer and the late check do not read it. It may become a
rule or a number only after a test on rounds whose results are released (§8).

### Planned, not built: `threat_share`

FPL's `threat` rises with a player's shots and touches near goal. It is the
closest thing to a shot count in the FPL data. The planned setting mixes it
into xG, to make the recent rate steadier. It would not make the model react
faster. The code does not have this setting. The formula and the value are
written here first, so that they are fixed before any test.

- `threat_share` is a number above 0 and at most 1, or none. The default is
  none. The value to be tested is 0.5.
- For GW N and a position, take the players of that position in the gw N
  bootstrap whose `penalties_order` is not 1, shortlisted or not. The ratio
  `c` is the sum of their xG divided by the sum of their threat, over all
  their match rows of rounds before N with minutes above 0 and a threat value.
- In each of those rows, `xG' = (1 − 0.5) × xG + 0.5 × c × threat` replaces xG
  before the recency weights, the opponent adjustment and the blend.
- The season store does not hold threat, so building this includes a new
  column there, read from the event-live files, and a new schema version. With
  `--history-from summaries` it comes from the element summaries.
- Club ratings (§6) are also built from players' xG. They keep the plain xG.
- Unchanged: a player whose `penalties_order` is 1, because threat counts a
  penalty as an ordinary shot and would lower his rate for a wrong reason; a
  row with no threat value; a position whose threat sums to 0; xA; past
  seasons; the league means; the prior-only reading; everything after the
  rate.
- When the season store has one threat figure for a double gameweek, it is
  split between the two matches by minutes, as xG is.

It may enter the gate under these conditions:

1. No version of it has ever been scored on the results of any round. That is
   what the basis `prior` requires (§8). The repository holds one table that
   shows threat near results: `data/analysis/gw12/research-bank-value.md`
   prints threat per 90 beside goals plus assists for two players over rounds
   6–11. It describes those players and scores no value of `threat_share`. If
   a value is ever scored, this candidate cannot be `prior`.
2. The code, switched off, and the manifest entry are committed together,
   after the first look has closed and between two gameweek cycles.
3. The entry has `basis = "prior"`, `scored_from = 3` and `fresh_from = 19`,
   so its first verdict comes at the second look, at the 5% level.
4. Nobody compares it with results before that look, by hand included, and
   its code does not change afterwards. A changed formula or value is a new
   candidate with `basis = "developed"`.

### Designed, not built: lower start chances for later weeks

Regulars who are not flagged are given nearly the same start chance for all
six gameweeks, but they start less often the further ahead the week is. On
rounds 1–15, those given 0.85 or more started 0.939, 0.906, 0.887, 0.896 and
0.874 times as often as predicted in GW N+1 to N+5. The gate cannot judge a
correction, because it scores GW N only and the correction leaves GW N alone.
So only the user can switch it on, and it waits for the user's answer.

The design:

- `start_decay` is five factors `m` for GW N+1 to N+5, or none. The default is
  none. The value is 0.94, 0.90, 0.89, 0.89, 0.87.
- It applies to a player with status `a` and no chance below 100 in the gw N
  bootstrap. His given chance `p` becomes `min(p, max(p, 0.85) × m)`. A chance
  of 0.85 or more is multiplied by `m`, and a lower one is capped at
  `0.85 × m`, so two unflagged players never change places. A flagged player
  keeps his chance, so he can move above an unflagged one. GW N does not
  change.
- It is refused together with week weights that are not equal (§7): both
  would lower the later weeks for the same reason. The fitted week weights in
  use are not equal, so it stays off while they are.
- The `chip` and `chip-window` lines use the chances without it, because the
  squad can be repaired before the week in which a chip is played.
- Its basis is `developed`: the factors come from rounds 1–15.

The reading that goes to the user. It is run once, when round 26 is
data-checked, and switches nothing on:

- Rows: decisions of GW11 to GW25, their weeks N+1 to N+5 that fall in rounds
  16 to 26, unflagged players, and only rows that the formula changes. Blank
  gameweeks are left out.
- For each row, `s` is 1 when the player started in that round, else 0, and
  `d = (s − new chance)² − (s − given chance)²`.
- The correction is supported when the mean of `d` plus `t` times its standard
  error is below 0 (one-sided 5%, by round and by club as in the gate), and
  the mean of `d` over players in our squad at the decision is not above 0.
- Also printed, not judged: the mean by week ahead, the same reading for rows
  given 0.60 to 0.85, the squared error of the points, and how many
  single-move verdicts of GW19 to GW25 would change.

### Do we notice a change in form early, and how often wrongly?

This definition is fixed before any run. No command computes it. The numbers
in it are judgement.

- **Level** of a player at GW N, from his row in the committed players file:
  `L = p_start × (2 + minutes_per_start ÷ 90 × (g × xg90 + 3 × xa90))`, with
  `g` = 10, 6, 5, 4 for GKP, DEF, MID, FWD.
- **Record** of one club match: 0 when he did not play. Otherwise 2 when he
  started and played 60 minutes, else 1, plus `g × xG + 3 × xA` of that match.
  DefCon is left out of both, because the players file does not hold the
  chance of the DefCon points.
- **Alarm** at GW N: `L` moved by 0.5 or more since GW N−3. Rises and dips are
  counted apart.
- **True alarm**: the mean record over his club's next four matches is on the
  alarm's side of the midpoint of `L(N−3)` and `L(N)`. Otherwise the alarm is
  false.
- **Lateness**: take a player's club matches in order, and a point between two
  of them. The record changed there when the mean record of the four matches
  after the point differs by 1.0 or more from that of the four before it, and
  the mean of the next four is still on the new side of the midpoint of the
  two. When neighbouring points qualify in the same direction, only the one
  with the largest difference counts, or the earliest of equals. Let S be the
  gameweek of the first match after the point. The count starts at S, whose
  `L(S)` has seen only matches before the change. The lateness is N − S for
  the first GW N, from S on, whose `L(N)` is on the new side of the midpoint.
  It is 0 when `L(S)` already is, and 8 when `L` has not crossed by GW S+8.
- **Comparing two models**: at the same number of alarms, by moving the 0.5
  line of one of them. Otherwise a restless model always looks early.
- **Chance level**: how many alarms come up when a player's matches have no
  order. This cannot be made exact. `L` contains `p_start`, which the analyst
  chose after seeing the matches in their real order, and nobody can say what
  he would have chosen after another order. So the chance level covers the
  rates only. In both orders, `p_start` and the analyst's overrides keep their
  GW N−3 values in `L(N−3)` and in `L(N)`. Shuffle which of the player's
  matches falls in which of his club's match slots, 200 times, each match
  keeping its own minutes, xG and xA. Rebuild `xg90`, `xa90` and
  `minutes_per_start` with the formula of §2 from the slots before each
  gameweek, and count the alarms. Compare that count with the alarms of the
  real order counted in the same way, not with the alarms above. There is no
  chance level for alarms that come from a changed `p_start`.
- Print rises, dips, the share of false alarms and the lateness, with
  intervals by player. There is no verdict.
- Run it only on rounds that a look of the gate has released: after the first
  look for the current model, and for a candidate only after its first
  verdict. A value chosen with its help is `developed`.

## 11. Do our transfers pay off? (`fpl calibrate`)

`calibrate --round R` ends with a `transfers` block (`fpl/payoff.py`, inputs
read by `fpl/payoff_inputs.py`). It is a reading for the retro. Nothing that
chooses a player, a transfer or a captain uses it.

**Moves made.** For each gameweek M up to R, the players bought and sold are
the difference between the account's picks snapshots of events M−1 and M.
FPL does not record which sale paid for which purchase, so no pairs are
claimed. The gain is the points of the players bought less the points of the
players sold, over rounds M to M+5 or to the last round of the season, on the
bench or not. The cost of extra
transfers is taken off afterwards. `k/6` says how many rounds have results.
The prediction is the same sum over the decision record's EP, for the same
rounds.

- A wildcard is labelled and shown over six rounds; a free hit is labelled and
  counts its own round only, and the next gameweek is compared with the squad
  owned before it.
- When a picks snapshot is missing, the squad is read from that gameweek's
  final.md, or worked out from the next plan.json, but only when the number of
  transfers agrees with FPL's own count. Otherwise the gameweek is left out.
  Both give a warning.

**Moves weighed and not made.** These come from the `legal single moves` list
that `objective` prints and the squad optimizer pastes in squad-proposal.md:
the first ten rows of the first list, with a gain above zero, except a player
who was bought that week. They are marked `[recorded]`. A proposal without such
a list is marked `[recomputed]`: the same list is worked out from the decision
record's EP, that gameweek's bootstrap prices and the previous final.md's money.
A recomputed list has no prior-only reading, no band-low drop and no true
selling prices. It takes the whole gap between the squad's market prices and
its selling prices off the money for every move, so it can miss a move the
decision could afford. In GW5 it misses Ndiaye → E.Le Fée, the move that was
decided that week but never sent to FPL. Wildcard and free hit weeks have no
list.

**Chance.** Each bought player is compared with every other player who could
have filled the same squad place: same position, status `a` or `d`, not in the
squad, not over three from a club, and affordable. The money is his price plus
the bank left after the gameweek's transfers; for a move not made, his price
plus the bank its row prints. Prices are those of the gameweek's own bootstrap.
`worse` is the share of those players who scored less over the same rounds,
with a tie counted as half, so a pick made at random averages 50%. Two groups
are printed:

1. all of those players. Most of them do not play, so almost any regular looks
   like a good pick here;
2. likely starters: only those the decision record gave a start chance of 0.5
   or more for that gameweek. This is the fair comparison.

The share judges the player bought, not the player sold: a good purchase paid
for by selling a better player still gets a high share. The gain in points
covers both.

**Season lines.** The mean share for the moves made, for the moves not made,
and the difference, first over complete windows and then over all windows so
far. Wildcard and free hit weeks are left out, and a player weighed for several
sales in one gameweek counts once. The lines say how many of the moves not made
come from recomputed lists. The 95% interval clusters by bought player
and by gameweek together, because the same player weighed in neighbouring weeks
is scored on overlapping rounds. It uses Student's t with one degree of freedom
fewer than the smaller number of clusters.

The difference between the two shares is not a reading of our own choice. It
mixes three things: how the model ranks moves, which gameweeks are counted (many
of the moves not made come from weeks without a transfer) and what we chose.

**Same week.** The fairer comparison takes only gameweeks that have both a
transfer and a list. For each it subtracts the share of the best-ranked move
not made from the mean share of the players bought, against likely starters. The
line prints the mean over gameweeks with a 95% interval, which treats gameweeks
as independent although their windows overlap. It is a reading only and does not
enter the verdict.

**Verdict.** It uses complete windows and likely starters only, and needs at
least 10 different bought players, 10 gameweeks and an interval that leaves out
50%. Until then the moves are `NOT told apart from chance`, and a few moves
prove nothing either way. After that it says the players bought did `better` or
`worse than a random likely starter`. That is a low bar, and it does not say
that we choose well among the moves the model offers.

**Squad total.** `squad XI … actual` and `bench stranded` score the lineup in
final.md under FPL's rules (`fpl/fielded.py`): a starter who did not play is
replaced by the first bench player who did and who keeps the formation legal,
the vice-captain takes over from a captain who did not play, Triple Captain
triples and Bench Boost counts all fifteen. The predicted total stays the
named XI with the captain doubled. The `auto-subs:` line compares both numbers
with the ones FPL recorded for the account.

`--no-transfers` leaves the block out; the late pass uses it, because its
record holds lineups only. Ledgers written without the block still load.
