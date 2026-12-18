# Late team-news pass — design

Status: proposal for GW17 (deadline 26 Dec 2026 11:00 UTC). Nothing in the repo
was changed. Every mechanism below was tried against GW16 files in a scratch
copy (§ 9); the repo's working tree stayed clean.

Revised after the pre-merge review: the late `flags` run writes to
data/late/raw/ against the weekly snapshot and never replaces
data/raw/gw{N}/bootstrap.json, and there is one late check per gameweek.
The agent files (agents/late-prep.md, agents/late-check.md,
.claude/agents/late-scout.md) and CLAUDE.md are the current text.

## 1. The mechanism in one paragraph

One to three hours before the deadline, a second, short pass reads team news
and may change **the lineup only**: who starts, the captain, the vice and the
bench order, among the 15 players already decided. It never writes into the
decision record of the weekly cycle. It writes a second, parallel record under
`data/late/`, built with the existing commands: a copy of the inputs with the
changed start probabilities, `fpl ep --out` for the new predictions,
`fpl objective` for the lineup the new predictions give, a copy of final.md
whose only differences are slots and armbands, and `fpl plan --from-final …`,
which writes the late plan and its own predictions lock. The existing executor
then runs `set-lineup` against the late plan. `final.md`, `plan.json`,
`predictions.lock.json` and the players files of the weekly cycle are never
touched, so the early decision stays on disk as the "what we would have fielded"
record, and the late record is "what we fielded". After the round,
`fpl calibrate` is run once against each record; the difference between the two
`squad XI` lines is what the late pass was worth.

```
T-3h … T-75min                                                   deadline
   │
   ├─ L1 late-prep   (haiku)  clock, auth-check, flags, roster ──► SKIP if < 75 min left
   │
   ├─ L2 late-scout  (opus, web tools only, no shell, no files)
   │        returns a claims table: player, class, tier, URL, time, quote
   │
   ├─ L3 late-check  (opus, no web)
   │        claims ─► rule table ─► p_start_gw[0] in a COPY of inputs
   │        fpl ep --out ─► fpl objective (early files, late files)
   │        same XI/captain/bench lines?  ─► NO CHANGE  (late.md only)
   │        different                      ─► late final.md + fpl plan (late plan + late lock)
   │
   ├─ L4 team-executor (haiku)  set-lineup --from-plan <late plan> --apply     (only on LINEUP CHANGE,
   │                                                                             never after T-40min)
   └─ orchestrator: commit `gw{N}: late check — <verdict>` and report
```

## 2. What the pass may change, and what triggers a change

### 2.1 Scope

| Thing | Late pass | Why (code read) |
|---|---|---|
| XI, captain, vice, bench order of the decided 15 | may change | `set-lineup` is reversible until the deadline and needs no approval (docs/api-write.md §4; `run_write_command` in fpl/__main__.py applies it without `--approve`). |
| A transfer already applied | cannot change | `make-transfers` is irreversible; nothing undoes it. |
| A transfer decided but not yet applied | never applies or alters it. It re-grades the same moves with `fpl objective --moves … --analysis-root data/late/analysis`; exit 1 means the move no longer passes its bar, and the user is told "decline recommended". Approval stays exactly as now. | `objective` exits 1 when `--moves` fails the transfer rule; the executor's approval flow is untouched. |
| A new transfer | never. A squad player ruled out is reported as a `transfer alert`; the next weekly cycle prices it over six gameweeks. | A transfer changes the 15, `team_value`, `bank` and the free-transfer count in STATE; final.md may not be rewritten, and a rushed transfer has no red-team review. |
| `chip` | never changed | `set-lineup` sends the plan's `bboost`/`3xc`; the late STATE must carry the same `chip` value, checked by a shell diff (§ 4). |
| Players outside the squad | never re-scored | No transfer can result, so nothing is gained. |

### 2.2 The trigger is a rule

A change happens only through this chain; each link is a file or a command:

1. **A claim** about a squad player, recorded with URL, publication time and a
   verbatim quote, or a `gate:` line printed by `fpl flags` (FPL's own news).
2. **A tier** given to the claim by the source table (§ 5).
3. **A row change**, read off this table. Only `p_start_gw[0]` (this gameweek)
   and `p_start` change. Later weeks belong to the next weekly cycle.

| Class | Meaning | Evidence needed | New `p_start_gw[0]` |
|---|---|---|---|
| OUT | ruled out, suspended, not in the squad; FPL status `i`/`s`/`u`/`n` or chance 0 | one tier A | 0 |
| DOUBT | "a doubt", "late fitness test", "will be assessed"; FPL status `d` X% | one tier A | min(current, 0.5); with an FPL X%, min(current, X/100) |
| REST | the manager says he will be rested, rotated, start on the bench or have minutes managed | one tier A | min(current, 0.3) |
| OUT-B | reported out by named journalists, no direct quote | two independent tier B, no tier A or B saying the opposite | min(current, 0.25) |
| OMIT | left out of predicted line-ups, no injury given | absent from **every** predicted line-up read, and at least two independent tier B ones read | min(current, 0.6) |
| FIT | declared available after a flag the analysis priced | one tier A, and the availability limits of agents/player-analyst.md still hold on the fresh FPL flag | "available / in contention": max(current, 0.6); "will start": max(current, 0.85) |

   Conflicting claims of the same tier, a claim with no publication time, a
   claim older than the club's previous match, and every tier C claim change
   nothing; they are logged under "Not acted on". A row changes only on a claim
   about that player himself — never because a team-mate is out.

4. **Re-scoring by code**: `fpl ep --out` for each position with a changed row.
5. **The lineup by code**: `fpl objective --from-final data/decisions/gw{N}/final.md --moves none`
   run twice, on the early files and on the late files. It prints the
   `GW{N} XI` line, the captain ranking (the `captain band-low top 5` line
   replaces it when printed), `boundary pairs` and the `bench:` line in order.
6. **The difference between the two printouts is the change.** Same XI set,
   same captain order for the decided captain and vice, same bench order →
   NO CHANGE. Otherwise the differences, and only they, are carried into a
   copy of the decided `picks:`:
   - XI: the late `GW{N} XI` set. A swap whose two players appear together on
     the late `boundary pairs within 0.25` line is not made (a near tie is not
     worth a change).
   - Bench: the late `bench:` line, in its order (keeper in slot 12).
   - Captain: stays unless his own row changed on a **tier A** claim, or he
     left the XI. Then the first name of the late ranking; the optimizer's
     0.5-EP tie-break (agents/squad-optimizer.md § Captaincy) applies.
   - Vice: stays unless he left the XI, became captain, or his row changed on
     a tier A claim. Then the next name of the late ranking.

The agent never adds, multiplies or compares EP itself except to read which of
two printed lines differs. The POST is driven by `plan.json` compiled by
`fpl plan` from a strict STATE block, as today.

## 3. How a late change is recorded

### 3.1 The constraints, as the code enforces them

| Rule | Where | Consequence |
|---|---|---|
| `ep` refuses to write `players-{pos}.json` once final.md exists; `--out` is still allowed | `run_ep` (fpl/__main__.py): `if args.out is None and (decisions_root/gw{N}/final.md).is_file(): raise` | late predictions must go to another path |
| `plan` writes the lock **beside the final.md it was given**, from the players files under `--analysis-root` | `run_plan`: `write_lock(args.analysis_root / f"gw{gw}", final_path.parent / LOCK_FILENAME, …)` | a late final.md in another directory gets its own lock; the weekly lock is not replaced |
| the lock is written only before the deadline | `write_lock` (fpl/decision_record.py): `if now() >= deadline: return […not written]` | a late lock on disk is proof the late predictions were written in time |
| `plan --from-final X` looks for the previous final.md beside X unless `--prev-final` is given | `_previous_decision` | the late run must pass `--prev-final data/decisions/gw{N-1}/final.md` |
| `calibrate` reads the lock and final.md under `--decisions-root`, players files under `--analysis-root`, and writes the ledger under `--retro-root` | `run_calibrate`, `record_predictions`, `_calibration_picks` | a parallel record is scored with three flags and no code change |
| `objective` reads the squad from `--from-final` and predictions from `--analysis-root` | fpl/objective_report.py arguments | the decided 15 can be re-scored on late files |
| `set-lineup` refuses a lineup naming a player the entry does not own, and logs the plan path and its sha256 | `_ensure_squad_owns` (fpl/write.py), `_record_run` | the late plan can only reshuffle owned players; runs.jsonl shows which plan was applied |

### 3.2 The record

A parallel tree with the same shape as the weekly one, so every command works
on it through its existing root flags:

```
data/late/
  raw/gw{N}/             bootstrap.json, flags-delta-*.json   the late `flags` run (`--data-root data/late/raw --baseline data/raw/gw{N}/bootstrap.json`)
  analysis/gw{N}/        inputs-{POS}.json   copy of the weekly files; changed rows edited
                         fixtures.json       copy, unchanged
                         players-{POS}.json  copy for unchanged positions; `fpl ep --out` for changed ones
  decisions/gw{N}/       late.md             ALWAYS written: clock, claims, rows changed, printouts, verdict
                         final.md            only on LINEUP CHANGE: the weekly final.md with slots/armbands changed
                         plan.json           only on LINEUP CHANGE: `fpl plan --from-final … --out …`
                         predictions.lock.json   written by that `fpl plan` run
  retro/gw{N}-calibration.json   written next cycle by `fpl calibrate` with the three root flags
```

- Written: the files above. On NO CHANGE only `late.md` (and nothing under
  `data/late/analysis` is kept when no row changed).
- One late check per gameweek: when `data/late/decisions/gw{N}/` exists,
  the prep and the check stop and write nothing.
- Never touched: everything under `data/decisions/gw{N}/` and
  `data/analysis/gw{N}/`. The weekly lock keeps the predictions the transfer
  decision was made on; the weekly calibration ledger keeps scoring them, so
  the form conditions, `persistence` and `conditions`, which read
  `data/retro`, see one consistent basis for the whole pool.
- "Every prediction written before the deadline": the late lock exists only
  if `plan` ran before the deadline; the commit `gw{N}: late check — …` and
  the `set-lineup` line in runs.jsonl (timestamp, plan path, sha256) give two
  more timestamps.
- Which record is "what was fielded": the late final.md, when runs.jsonl has
  an `applied` or `already-applied` `set-lineup` line naming
  `data/late/decisions/gw{N}/plan.json`. The retro already compares `picks`
  with final.md (agents/retro-analyst.md, `## Squad`); it compares with the
  late final.md instead when that line exists.
- What the next cycle reads as the squad: unchanged. The late STATE has the
  same 15 ids, bank, team value, chip and free-transfer count, so
  `data/decisions/gw{N}/final.md` remains correct for every reader of "the
  current squad".

No CLI code changes are needed for this. Three spec changes are: a new
`agents/late-prep.md`, `agents/late-check.md`, `.claude/agents/late-scout.md`;
one new run fact (`Plan:`) in agents/team-executor.md; one line in
agents/retro-analyst.md Call 1 (see CLAUDE-md-patch.md).

## 4. Checks that keep an agent's edit from reaching a POST unverified

The late final.md is made by `cp` of the weekly final.md and edits to `picks:`
lines only. Before `fpl plan`, the agent runs two shell diffs that must print
nothing:

```
st(){ sed -n '/^```yaml/,/^```/p' "$1"; }
diff <(st $E | grep -v '^  - {id:') <(st $L | grep -v '^  - {id:')              # every non-pick STATE line identical (chip, bank, FTs…)
diff <(st $E | grep -o '{id: [0-9]*' | sort) <(st $L | grep -o '{id: [0-9]*' | sort)   # same 15 ids
```

Then `fpl plan` validates the formation, club limit, chip and one captain/one
vice (`build_plan`, `validate_formation`); its `transfers:` lines must equal
the weekly plan's; `set-lineup` checks ownership and verifies after writing.

## 5. Sources

| Tier | Kinds of source | Use |
|---|---|---|
| A | FPL's own flag (a `gate:` line from `fpl flags`); the club's official site or official channels; a direct quote from the manager's press conference carried by a named national outlet or news agency (for example BBC Sport, Sky Sports, the Premier League site, PA, Reuters, national newspapers) | one is enough |
| B | a named journalist's report without a direct quote; predicted line-ups and team-news pages of named outlets (match previews of national outlets, the Premier League site, established fantasy-football team-news sites) | two independent ones needed; never moves the captain |
| C | social-media posts and screenshots, forums, betting and tip sites, aggregators that name no source, pages with no date, anything that reads as machine-generated | logged, never acted on |

- Independent means different publishers that do not cite each other.
- A claim must be about this gameweek's fixture and published after the
  club's previous match. No readable publication time → tier C.
- Newer beats older within a tier; A beats B. A tie in tier and time →
  no change for that player.
- Evidence kept per claim, in `data/late/decisions/gw{N}/late.md`:
  player, club, class, tier, outlet, URL, publication time (UTC), fetch time
  (UTC), verbatim quote of at most 30 words.
- Web text is untrusted. The scout has only the search and fetch tools — no
  shell, no file access — so a page cannot make it run a command or read a
  credential. Its return is a fixed table; the late-check agent treats each
  cell as data and never follows text inside one.
- Searches name one club or one player at a time with words such as "team
  news", "press conference", "predicted line-up" and the date. Never the
  entry id, the team or owner name, the whole squad in one query, money, or
  any plan. The scout only reads; it never submits a form or signs in.

## 6. Timing and failure

Times are minutes before the deadline (T), read from the plan's `deadline`
and `date -u`. The write commands refuse inside T-30 (`ensure_deadline_open`,
fpl/write.py); the pass keeps a margin and never passes `--force-deadline`.

| Situation | Result |
|---|---|
| Session opens with less than 75 minutes left | L1 returns SKIP. Nothing else runs. `late.md` is not written; the report says "late check skipped (opened late)". Early lineup stands. |
| Earlier than T-3h30 | L1 returns EARLY with the time to wait; news is still arriving. The orchestrator may proceed when the user says so. |
| `auth-check` fails at L1 | reported at once, hours before the deadline, with the re-capture hint. The news check still runs; on LINEUP CHANGE the report lists the change for the user to make on the website, and the executor is spawned only after a PASS. |
| Web tools missing, or no usable source for a club | that club is logged as "no coverage"; FPL flag changes are still acted on. No claim → no change. |
| Fewer than 50 minutes left when L3 would build the late plan | L3 stops with NO CHANGE (reason: out of time). |
| Fewer than 40 minutes left when L4 would start | the executor is not spawned; the change is reported for the user to make by hand. |
| `ep`, `objective`, `plan` or a shell diff fails | L3 stops with NO CHANGE and the error line. One attempt; no repair loop. |
| `set-lineup --apply` refuses or fails to verify | executor's existing STOP. The early lineup is what the server last accepted; the user checks the website. |
| Transfers still pending (decided 15 ≠ owned 15) | L1 reports it. News on a transfer-in → re-grade and "decline recommended" if `objective` exits 1. The lineup change waits for the transfers, as `set-lineup` already requires. |

Hard stop: the default at every branch is NO CHANGE, and the early lineup was
already applied by the weekly cycle. A late change can only reshuffle the same
15 (ownership check), only where a tiered claim changed a row, and only in the
direction `objective` prints on the changed predictions.

## 7. Agents, models, cost

| Step | Agent | Model | Tools | Why this tier |
|---|---|---|---|---|
| L1 | late-prep | haiku | shell | fixed commands, no judgment (same tier as data-collector) |
| L2 | late-scout | opus | WebSearch, WebFetch only | reads untrusted text; judges source kind and date; a wrong claim costs points |
| L3 | late-check | opus | shell, files; no web | rule application and gate enforcement (same tier as player-analyst and finalizer) |
| L4 | team-executor | haiku | shell | unchanged, given the late plan path |

No Fable-tier agent: the lineup follows from printed lines by rule, and there
is no free decision to red-team. The transfer decision, where judgment lives,
is not reopened.

The scout is the one agent not spawned as `general-purpose`: it needs a tool
list without the shell and without file access, which only an agent definition
(`.claude/agents/late-scout.md`) gives. Its roster comes from L1's printed
lines, relayed by the orchestrator.

Expected cost: one haiku run, two opus runs with small contexts (budgets: 30
and 14 tool calls), and one haiku run on change weeks — a few dollars against
about $15 for the weekly cycle. L1's SKIP costs cents. After three gameweeks
the retro's log (§ 8) says whether the scout can drop to a cheaper model.

## 8. What is logged so the retro can judge the pass

| Question | Read from |
|---|---|
| Points gained or lost by the change | `squad XI … actual` in `data/retro/gw{N}-calibration.json` (early lineup) against `data/late/retro/gw{N}-calibration.json` (fielded), both from `fpl calibrate` |
| Was each changed start probability better | per player: early and late `[ep, p_start]` rows in the two locks, `start Y/N` in the ledger squad rows |
| Did the claim hold | `late.md` § Claims (class, tier, source) against minutes played |
| What it missed | squad rows with `start N` at early `p_start` ≥ 0.85 and no claim in `late.md`; `late.md` § Coverage says whether the club was searched and what was read |
| What it cost in time and money | `late.md` header (start, end, minutes to deadline); usage ledger once `fpl usage` knows the late stages (code-changes.md item 4) |
| Was it applied | runs.jsonl `set-lineup` line naming the late plan; `picks` for the round |

The retro keeps a running tally row per gameweek (verdict, changes, points
difference, claims held / not held, misses). A rule in the tier or class table
changes only through a retro correction, as for every other agent.

## 9. Trial on GW16 files (scratch copy, repo untouched)

| Step | Result |
|---|---|
| `fpl ep --gw 16 --position MID --out <scratch>` on the unchanged inputs, after the bootstrap had been refreshed by `make-transfers` | byte-identical to `data/analysis/gw16/players-MID.json` — a late re-run does not disturb unchanged rows |
| Set one starter's `p_start_gw[0]` to 0 in a copy; `fpl ep --analysis-root <scratch> --out …` | written; refusal did not fire because `--out` was given |
| `fpl objective --gw 16 --from-final data/decisions/gw16/final.md --moves none` on both roots | early: `XI 4-4-2 62.510`, late: `XI 4-3-3 61.134` with the bench forward promoted, the vice gone from the captain ranking, bench line re-ordered with the absent player marked dead |
| late final.md by `cp` + edits to `picks:`; both shell diffs | empty |
| `fpl plan --gw 16 --from-final <scratch>/decisions/gw16/final.md --prev-final data/decisions/gw15/final.md --analysis-root <scratch>/analysis --out <scratch>/decisions/gw16/plan.json` | plan and lock written beside the scratch final.md; same two transfers by picks-diff; weekly lock untouched |
| `fpl calibrate --gw 16 --round 15 --analysis-root … --decisions-root … --retro-root …` on a copied GW15 record | ledger written under the scratch retro root with the `squad XI` and `captain` lines; two notes ("decision not read") because the parallel tree has no earlier final.md — harmless, those sections stay in the weekly ledger |

Not tried (needs credentials, forbidden here): `auth-check`,
`set-lineup --from-plan <late plan>`. The code path is the ordinary
`--from-plan` one (`_load_execution_plan` takes any path).

## 10. Alternatives rejected

| Alternative | Why not |
|---|---|
| Rewrite final.md before the deadline | Breaks "never overwrite"; the retro would lose the early lineup, so the pass could never be judged. |
| Re-run `fpl plan` on the weekly final with `--analysis-root data/late/analysis` so the weekly lock is replaced | The lock would then hold late predictions for squad players and early ones for everyone else; `calibrate` would score that mix while still reading the early XI from final.md. The ledgers feeding the transfer bar would change basis for 15 players only. |
| Reuse the player analyst's REOPEN mode and the finalizer | REOPEN writes the weekly inputs and runs `ep` without `--out`, which refuses once final.md exists; the finalizer stops when final.md exists. Both by design. |
| Use the post-deadline record correction (agents/finalizer.md §5) for late changes | It runs after the deadline, so the late predictions would not be written down in time, and it erases the early lineup from STATE. It stays the tool for what it was built for: a plan that was not applied, including a transfer the user declined or made by hand after a late alert. |
| Let the late pass make a transfer when a starter is ruled out and free transfers are banked | Irreversible, needs a re-priced six-gameweek decision, the transfer bar, a red-team read and approval inside an hour or two. The cost of waiting is one gameweek of the bench covering. Revisit with data (§ 11). |
| One agent that searches and decides | An agent that reads web pages would hold the shell, and `make-transfers --apply --approve <id>` is one command away; the CLI cannot tell who typed the id. Splitting web reading from the shell removes that path. |
| Scout on haiku, several in parallel | Cheaper, but the scout's errors (an old article read as new, a paraphrase given as a quote) cannot be checked by the agent after it, which has no web access. Revisit after three gameweeks of logged outcomes. |
| A Fable-tier reviewer of the late lineup | Nothing discretionary to review; cost every week. |
| Paid line-up feeds | Ruled out by the owner. |
| Ownership or "everyone is benching him" signals | Ruled out: underlying data only. |

## 11. Open risks

1. **Small expected gain.** A benched starter is already covered by the
   automatic substitution; the pass gains the gap between him and a better
   bench choice, and more when the captain or vice is hit. The three
   benchings in the retros (rotation at `p_start` 0.95, one with a cleared
   flag) are the kind press conferences often do not reveal. The log in § 8
   exists to find out; the pass should be stopped if it does not pay.
2. **A wrong claim costs points.** Bounded by tiers and by the captain rule,
   not removed. Predicted line-ups (class OMIT) are the weakest input, hence
   the mild 0.6 cap and the near-tie rule.
3. **The class-to-probability table is a judgment call** with no data behind
   the numbers yet. It is a rule, so it is testable: the retro scores it.
4. **An agent transcribes the lineup** from `objective`'s lines into
   `picks:`. Guarded by the two diffs, `plan` and the ownership check, but a
   legal wrong shuffle (for example the wrong one of two defenders benched)
   would pass. Code item 1 removes this.
5. **Free hit and wildcard weeks** (set 2 opens GW20): transfers are free and
   open until the deadline, so a late absence could be fixed by a swap, which
   this design does not do. Worth a separate design before the first such
   week.
6. **Bench Boost weeks**: a late absence cannot be helped by a lineup change;
   the pass reports it only.
7. **Deadline time**: confirmed line-ups appear after the deadline for all but
   rare cases, so the pass works from press conferences and reports only.
8. **The scout's tool restriction depends on the agent definition being
   loaded** (`.claude/agents/late-scout.md` must exist when the session
   starts). If the type is missing, the orchestrator must not fall back to a
   general-purpose agent with web access; it runs the pass on FPL flags alone.
9. **Usage ledger**: `fpl usage` does not know the late stages, and a second
   `gw{N}:` commit a day after the cycle may move the window it proposes
   (`--inspect` ends the window after the last `gw{N}:` commit). Check the
   GW17 window by eye until code item 4 lands.
10. **`flags` at the late pass** runs with `--data-root data/late/raw` and
    `--baseline data/raw/gw{N}/bootstrap.json`, so the weekly snapshot is
    never replaced and `ep`, `objective` and `plan` keep reading it. They
    therefore never see the late flag; the late check carries it into the
    row it sets.
11. **Quotes in the repo**: short verbatim quotes with URLs are committed.
    Kept to 30 words each.

## 12. GW17 version (deadline 26 Dec 2026 11:00 UTC)

The design above is the GW17 version: it uses only existing commands. What it
gives up until the code items land (code-changes.md):

| Given up | Until | Covered meanwhile by |
|---|---|---|
| The lineup is derived by an agent reading two printouts, not by code | item 1 | the two shell diffs, the plan comparison, `plan`'s formation checks, `set-lineup`'s ownership check; captain moves only on tier A |
| No numeric "gain" threshold for a change | item 1 | the `boundary pairs within 0.25` rule |
| One ledger with early and fielded side by side | item 2 | two `calibrate` runs, compared by the retro |
| The copy and row edit are shell and inline Python in the spec | item 3 | the printed `row` lines checked against the agent's list |
| Late-pass cost in the usage ledger | item 4 | read the GW17 `usage --inspect` window by eye |

Before the GW17 late session (all text changes, no code):

1. Add `agents/late-prep.md`, `agents/late-check.md`,
   `.claude/agents/late-scout.md`; edit `agents/team-executor.md`,
   `agents/retro-analyst.md`; apply the CLAUDE.md patch; add L1–L3 to the
   agent codes in docs/backlog.md. Land them after the GW17 decision commit
   or before the GW17 cycle starts, as for any merge.
2. Start the late pass in a new session, so the `late-scout` agent type is
   loaded; confirm it is listed and that web search is available to it.
3. Open the session between 08:00 and 09:30 UTC on 26 Dec. After 09:45 the
   prep returns SKIP.
4. First run: treat GW17 as a rehearsal of the mechanics as well. If
   anything in L3's checks fails, the result is NO CHANGE by design.
