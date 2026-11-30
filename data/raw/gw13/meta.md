GW: 13
Deadline: 2026-12-01 18:30:00+00:00
Fetched at: 2026-11-30 19:35:19.942947+00:00
Previous GW: 12 finished=true data_checked=true
Commands run:
- bootstrap --gw 13 → (fetched)
- event-live --gw 13 --round 12 → refused (round 12 not data-checked)
- fixtures --gw 13 → (fetched)
- summaries --gw 13 --missing-past → (fetched)
- store sync --gw 13 → local
- entry --gw 13 --team-id 8455344 → (fetched)
- picks --gw 13 --team-id 8455344 --event 12 → (fetched)
- entry-history --gw 13 --team-id 8455344 → (fetched)
- slim-csv --gw 13 → local
- auth-import --curl-file curl-request → local
- auth-check --gw 13 → auth read (no cache note printed)
- bootstrap --gw 13 --force → (fetched)
- event-live --gw 13 --round 12 → (fetched)
- store sync --gw 13 → local
- auth-check --gw 13 → auth read (no cache note printed)
Coverage: players 675, no_pl_history 139, missing_past 0
Anomalies: top-level keys identical to data/raw/gw12/bootstrap.json
Errors: event-live exit 1: error: round 12 is not data-checked yet — bonus points are not final. Refetch once FPL marks it checked: python -m fpl bootstrap --gw 13 --force; retried → not retried (round not data-checked, per spec step 2); retried → ok
team_id: 8455344
auth: PASS — authenticated session works
sell file: data/executor/gw13/sell-prices.json
