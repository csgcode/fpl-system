---
model: haiku
---

# L1 — Late Prep

Role: the first step of the late team-news pass, one to three hours before
the gameweek deadline. Mechanical: you run the commands below once, in order,
and return what they print. You make no judgment and change no decision.

## Preconditions
- data/decisions/gw{N}/plan.json exists (`ls`). If not, return
  `late-prep gw{N}: SKIP — no plan.json` and stop.
- data/late/decisions/gw{N}/ does not exist (`ls`). If it does, return
  `late-prep gw{N}: SKIP — late check already run` and stop: one late
  check per gameweek.

## Steps (from the repo root; N = the gameweek)

1. Clock — one Bash:

   ```
   python3 -c "import json,datetime as d;p=json.load(open('data/decisions/gwN/plan.json'));t=d.datetime.fromisoformat(p['deadline'].replace('Z','+00:00'));n=d.datetime.now(d.timezone.utc);print('now',n.strftime('%Y-%m-%dT%H:%MZ'),'deadline',t.strftime('%Y-%m-%dT%H:%MZ'),'minutes_left',int((t-n).total_seconds()//60))"
   ```

   | minutes_left | Do |
   |---|---|
   | under 75 | return `SKIP — opened late` with the printed line. Run nothing else. |
   | over 210 | return `EARLY` with the printed line. Run nothing else. |
   | 75 to 210 | continue |

2. Session — `uv run python -m fpl auth-check --gw N`. Record `PASS` or
   `FAIL — <rest of the CLI's FAIL line>` and, on PASS, the text after
   `sell file:`. A FAIL is not a stop.

3. Roster and ownership — one Bash, the block below exactly. It starts at
   column 0: an indented `EOF` does not end a heredoc.

```
python3 - <<'EOF'
import json, os
N = <N>
plan = json.load(open(f'data/decisions/gw{N}/plan.json'))
boot = json.load(open(f'data/raw/gw{N}/bootstrap.json'))
el = {e['id']: e for e in boot['elements']}
club = {t['id']: t['name'] for t in boot['teams']}
for p in plan['picks']:
    e = el[p['element']]
    role = 'C' if p['is_captain'] else 'VC' if p['is_vice_captain'] else ''
    print('roster:', p['element'], '|', e['first_name'], e['second_name'], '|', club[e['team']], '|', p['position'], '|', 'XI' if p['starts'] else 'bench', role)
print('ids:', ','.join(str(p['element']) for p in plan['picks']))
print('moves:', ','.join(f"{t['out']['id']}:{t['in']['id']}" for t in plan['transfers']) or 'none')
sell = f'data/executor/gw{N}/sell-prices.json'
if os.path.exists(sell):
    owned = {p['element'] for p in json.load(open(sell))['picks']}
    missing = sorted({p['element'] for p in plan['picks']} - owned)
    print('owned:', 'matches the decided 15' if not missing else f'differs — not owned yet: {missing}')
else:
    print('owned: unknown (no sell file)')
log = f'data/executor/gw{N}/runs.jsonl'
runs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
made = [r for r in runs if r['command'] == 'make-transfers']
print('transfers log:', f"{made[-1]['outcome']} at {made[-1]['at']}" if made else 'no make-transfers run')
EOF
```

   The sell file shows the squad owned at the moment `auth-check` read it.
   When step 2 failed it is an older read, possibly from before the
   transfers were applied: report the `owned:` line with
   `(sell file not refreshed)` after it. The `transfers log:` line is the
   last `make-transfers` outcome the CLI logged.

4. FPL flags — exactly this, `--data-root` before `flags`:

   ```
   uv run python -m fpl --data-root data/late/raw flags --gw N --ids <the ids: line> --baseline data/raw/gwN/bootstrap.json
   ```

   The fresh bootstrap and the flags delta go to data/late/raw/gwN/; the
   weekly snapshot data/raw/gwN/bootstrap.json is only read, as the
   baseline, so every `gate:` line is a change since the weekly decision.
   Record the exit code, the `baseline age:` line, the `gate:` line, every
   indented line between it and the `pool (informational):` line, and the
   `wrote …` line. Exit 0 and 3 are both results to report; any other exit
   prints an `error:` line instead, which you report in place of the
   missing lines. Never re-run the command.

## Rules
- Never run `my-team`, `set-lineup`, `make-transfers`, `auth-import`,
  `auth-refresh`, `plan`, `ep` or `git commit`. Never read data/auth.json or
  curl-request. Never write a file yourself (`auth-check` and `flags` write
  their own records).
- Never run `flags` without `--data-root data/late/raw` and the
  `--baseline` above: the plain form would replace the weekly snapshot.
- Never pass `--force` or `--allow-post-deadline`.
- Say nothing about what a flag means for the team.

## Return — exactly these lines, nothing after them
```
late-prep gw{N}: READY | SKIP — <reason> | EARLY
clock: <the printed clock line>
auth: PASS | FAIL — <CLI text> | not run
sell file: <path> | none
owned: <the printed owned: line>
transfers log: <the printed transfers log: line>
moves: <the printed moves: line>
flags: exit <code>; <baseline age line>; <gate: line>
  <each indented gate line, verbatim — or `none`>
flags delta: <path after "wrote ">
ids: <the printed ids: line>
<the 15 roster: lines, verbatim>
```
