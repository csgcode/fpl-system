# Benchmark: how other managers did

`fpl benchmark` keeps a record of how two groups of other managers played the
season, so that our results can be compared with theirs in retrospectives.

- **Top group**: the managers at overall positions 1–100 after a round.
- **Control group**: 100 managers centred on overall position 10,000
  (positions 9,951–10,050).

The top group is chosen by its results so far. Luck is part of those results,
so the top group shows the best that was achieved, not what good play
normally earns. The report says so in its header. The control group is the
fairer comparison for "a strong manager".

## What it is not for

The data is for monitoring and retrospectives only. Nothing that makes a
decision reads it: not the analysts, `ep`, `objective`, the squad optimizer,
the red-team reviewer, the finalizer or the late team-news pass. Players are
judged on how they actually perform, never on how many managers own, buy or
captain them. A test (tests/test_benchmark_isolation.py) fails if decision
code imports the benchmark modules or a decision agent's instructions mention
the benchmark.

## Privacy

The repository is public. The benchmark data stays on this machine: `.gitignore`
lists `data/**/benchmark/`, which covers a `benchmark/` folder beside any data
folder. `collect` and `import` refuse to write into a folder inside a git
working copy that git does not ignore. No manager name or team
name is ever written. Each response from the FPL API is checked against a
fixed list of fields, and only those fields are saved. Managers appear only as
entry ids, with their overall position, rank and points total.

## Commands

All three take `--round N`, a completed round (unlike most commands, whose
`--gw` is the gameweek being prepared). `--benchmark-root <folder>`, given
after the action like the other options, changes the folder (default:
`benchmark/` beside the `data/raw` folder, that is `data/benchmark/`).

| Command | What it does |
|---|---|
| `benchmark collect --round N [--top 100] [--control-rank 10000] [--control-size 100]` | Refuses unless the most recently fetched bootstrap in data/raw shows round N finished and data-checked. Reads the overall league standings pages it needs, records who is in each group after round N, then fetches each member's history and the picks of every round up to N not already stored. See "When a cohort can be recorded" below. |
| `benchmark import --round N --from <folder> [--collected-at <time>]` | Loads the one-off collection of 18 December 2026 (its `raw/standings`, `raw/entries` and `raw/manifest.json`) into the same layout, as the cohort after round N. The cohort's time is the `collected_at` the source records in `manifest.json` or `fetch_stats.json`; when it records none, `--collected-at` (ISO-8601 with a UTC offset) must give it, because a copied folder's file times are not the collection time. Refuses if the manifest's group lists differ from the groups chosen from the standings pages, or if a cohort for round N is already stored. |
| `benchmark report --round N [--format table\|json] [--entry-file <p>]` | Read-only tables for rounds 1 to N: see below. |

### How `collect` treats the FPL servers

- Only public endpoints, no login, the same plain User-Agent as the rest of
  the CLI.
- At most 2 requests a second.
- After a 429 (too many requests), a server error or a dropped connection it
  waits 5, 15, 45 and then 120 seconds before trying again, longer if the
  server's `Retry-After` header asks for it. After the fifth failure, or at
  the first 403 (forbidden), it stops and says so. Everything stored so far is
  kept.
- Running the same command again resumes: the cohort recorded for that round
  is reused, histories already fetched in this collection are not fetched
  again, and stored picks are never fetched again (picks of a finished,
  data-checked round no longer change).
- A later collection (a later round) fetches every member's history again,
  because it has gained rounds; the old copy is moved to `.archive/`.

In replay mode (`FPL_REPLAY_DIR`) a missing recording stops `collect` at
once, without waiting through the backoff.

### When a cohort can be recorded

The overall standings are a live table: they show the totals as they are when
the page is read. So `collect` records a new cohort for round N only when the
most recently fetched bootstrap shows round N as the current round and the
clock is before round N+1's deadline (round 38 has no next deadline). Otherwise
it refuses: a round already overtaken can no longer be recorded, and a
bootstrap that still shows round N after round N+1's deadline must be
refreshed, and the next round collected once it is data-checked.

Resuming a cohort already recorded for round N works at any time, because its
histories and picks are fetched entry by entry. A history fetched after round
N+1 has started also carries rows for later rounds. That is accepted: its
rows up to round N are final, only picks up to round N are fetched, and the
report reads rounds up to N only. A resume must use the same `--top`,
`--control-rank` and `--control-size` as the recorded cohort; other values
are refused, naming both.

## Where the data lives

```
data/benchmark/
  cohorts/round{N}/cohort.json      who was in each group after round N
  entries/<entry id>/history.json   points, rank, value, bank, transfers, hit
                                    cost and bench points for every round
  entries/<entry id>/picks-e{M}.json  the 15 picks of round M, the chip played
                                    and the automatic substitutions
```

Each file has a `.meta/` sidecar with its fetch time and source address, in
the same way as the snapshots in data/raw. Cohorts differ between rounds (the
top 100 changes), and every round's cohort is kept.

Files rather than a database: the existing snapshot code already gives safe
writes, a fetch time per file, a "final" mark and archiving of replaced
copies, and "is the file there" is all that resuming needs. A second SQLite
file would have needed its own schema and rebuild path and would still need
the files to resume from. A report reads a few thousand small files, which
takes about a second.

## The report

Group cells are the mean and the median. Totals count only managers with
every round from 1 to N.

- Points per round before hits, and the season totals before and after hits.
- Number of rounds with 60 or more points and with 90 or more.
- Captaincy per round: our captain and his points (after the vice-captain
  rule), each group's mean armband points and the player most often given the
  armband, with his share.
- Chips played in each round.
- Transfers made (the API's count per round, chip rounds included), hit
  points paid and rounds with a hit; points left on the bench (the API's
  figure, which is 0 in a Bench Boost round) and automatic substitutions.
- Spend by position and number of players costing £10m or more in the round
  N squads, priced from the gw N bootstrap in data/raw (the last copy before
  round N's deadline, so market prices, not what each manager paid).
- Team value and bank after round N, as the API reports them.
- A check that each manager's round points rebuilt from the picks and the
  players' points match the history. The 2026-12-18 import matched in every
  one of its 3,015 manager-rounds.

Our own figures come from our cached history and picks in data/raw; a round
data/raw lacks is read from the benchmark copy of our entry, which the import
stores outside the cohort. Players' points come from the final event-live
snapshots in data/raw.

Not in the report yet (see docs/backlog.md): which players explain the points
gap, how much each chip gained against not playing it, ownership comparisons,
which players were bought and sold, and formations.
