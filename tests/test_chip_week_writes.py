"""`make-transfers` and `set-lineup` over every chip state my-team can show.

Without `--refuse-active-chip` each case must print, send, refuse and record
what tests/chip_week_writes.txt holds, whether the lineup comes from a
final.md or, as the executor runs them, from a plan.json: one line per case with the four exit
codes, the chip of every POST, and a digest of the whole transcript, less the
chip state that a chip week's audit record adds. After a
wanted change to any printed text, rewrite the file with
`python -m tests.test_chip_week_writes`.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import tempfile
from pathlib import Path

import pytest

from fpl.fake_server import FakeFplServer, seed_fake_server
from tests.factories import my_team_chip_payload, my_team_transfers_payload
from tests.test_write import SQUAD, current_my_team, squad_my_team_picks
from tests.test_write_cli import final_md, plan_file, run, seed_bootstrap, transfer_row

GOLDEN = Path(__file__).with_name("chip_week_writes.txt")
CHIPS = ("bboost", "3xc", "wildcard", "freehit")
STATUSES = ("available", "active", "played", "unavailable", None, "weird", "absent")
# (player 12 already bought, captain now); the plan wants 12 in and captain 13.
SQUADS = {"nothing sent": (False, 14), "transfers in": (True, 14), "all in place": (True, 13)}


ADDED = ("chips_after", "transfers_after")


def cases() -> dict[str, tuple]:
    states = chip_states()
    return {**{name: (*case, False) for name, case in states.items()},
            **{f"{name} | from plan": (*case, True) for name, case in states.items()}}


def chip_states() -> dict[str, tuple]:
    found = {}
    for plan in (None, *CHIPS):
        for watched in CHIPS if plan is None else (plan,):
            for status in STATUSES:
                chips = [(name, status if name == watched else "available")
                         for name in CHIPS if not (name == watched and status == "absent")]
                for squad in SQUADS:
                    found[f"{plan} | {watched}={status} | {squad}"] = (plan, chips, squad)
    for plan in CHIPS:
        for first in ("played", "unavailable", None):
            chips = [(name, first) for name in CHIPS] + [(name, "available") for name in CHIPS]
            found[f"{plan} | set 1 {first} | nothing sent"] = (plan, chips, "nothing sent")
        for other in CHIPS:
            if other != plan:
                chips = [(name, "active" if name == other else "available") for name in CHIPS]
                found[f"{plan} | other {other}=active | nothing sent"] = (
                    plan, chips, "nothing sent")
    return found


def transcript(root: Path, plan: str | None, chips, squad: str, from_plan: bool,
               *extra: str) -> dict:
    """Transfers then lineup, each as a dry run and an apply."""
    bought, captain = SQUADS[squad]
    seed_bootstrap(root)
    source = (["--from-plan", str(plan_file(root, chip=plan, transfers=[transfer_row(5.0)]))]
              if from_plan else
              ["--from-final", str(final_md(root)), *(["--chip", plan] if plan else [])])
    layout = SQUAD if bought else {20 if pid == 12 else pid: slot for pid, slot in SQUAD.items()}
    team = current_my_team(
        chips=[my_team_chip_payload(name=name, status_for_entry=status) for name, status in chips],
        transfers=my_team_transfers_payload(bank=500))
    team["picks"] = squad_my_team_picks(layout)
    for pick in team["picks"]:
        pick["is_captain"] = pick["element"] == captain
        pick["is_vice_captain"] = pick["element"] == (14 if captain == 13 else 13)
    server = root / "fake"
    seed_fake_server(server, team_id=42, my_team=team)
    options = ["--gw", "2", "--team-id", "42", *source, *extra]

    def command(name: str, *more: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run([name, *options, *more], root, FakeFplServer(server))
        return code, f"$ {name} {' '.join(more)}\nexit {code}\n{out.getvalue()}--\n{err.getvalue()}"

    dry = command("make-transfers")
    approved = re.search(r"transfer id: (\w+)", dry[1])
    runs = [dry, command("make-transfers", "--apply",
                         *(["--approve", approved[1]] if approved else [])),
            command("set-lineup"), command("set-lineup", "--apply")]
    log = server / "posts.jsonl"
    posts = [json.loads(line) for line in log.read_text().splitlines()] if log.is_file() else []
    records = [json.loads(path.read_text()) for path in sorted((root / "executor/gw2").glob("*.json"))]
    rows = [json.loads(line)
            for line in (root / "executor/gw2/runs.jsonl").read_text().splitlines()]
    as_sent = [{key: record[key] for key in record if key not in ADDED} for record in records]
    kept = json.dumps([posts, as_sent, rows], sort_keys=True)
    text = "".join(run[1] for run in runs) + kept
    text = text.replace(str(root), "<root>")
    text = re.sub(r"\d{8}T\d{6}_\d{6}Z|\d{4}-\d\d-\d\d[T ]\d\d:\d\d[:\d.]*(Z|\+00:00)?", "<at>", text)
    return {"exits": [run[0] for run in runs], "text": text, "records": records,
            "sent": [("T:" if "transfers" in p["payload"] else "L:") + str(p["payload"]["chip"])
                     for p in posts]}


def line(name: str, got: dict) -> str:
    digest = hashlib.sha256(got["text"].encode()).hexdigest()[:16]
    return (f"{name} | exits {' '.join(map(str, got['exits']))} | "
            f"sent {' '.join(got['sent']) or 'nothing'} | {digest}")


def test_every_case_is_as_recorded(tmp_path):
    recorded = GOLDEN.read_text(encoding="utf-8").splitlines()
    assert len(recorded) == len(cases())
    for (name, case), want in zip(cases().items(), recorded, strict=True):
        with tempfile.TemporaryDirectory(dir=tmp_path) as root:
            got = transcript(Path(root), *case)
        assert line(name, got) == want, got["text"]


@pytest.mark.parametrize(("name", "added"), [
    ("None | bboost=available | nothing sent", (False, False)),
    ("None | wildcard=active | nothing sent", (True, True)),
    ("wildcard | wildcard=available | nothing sent", (True, True)),
    ("bboost | bboost=available | nothing sent", (False, True)),
])
def test_the_chip_state_is_recorded_only_when_a_chip_is_played_or_active(tmp_path, name, added):
    """Transfers record, lineup record."""
    records = transcript(tmp_path, *cases()[name])["records"]
    assert [record["command"] for record in records] == ["make-transfers", "set-lineup"]
    assert [tuple(key in record for key in ADDED) for record in records] == [
        (kept, kept) for kept in added]


def test_the_recorded_state_is_the_one_read_back(tmp_path):
    case = cases()["wildcard | wildcard=available | nothing sent"]
    transfers, _ = transcript(tmp_path, *case)["records"]
    assert ["wildcard", "active"] in transfers["chips_after"]
    assert transfers["transfers_after"] == {"limit": 1, "made": 1, "cost": 4, "status": "cost"}


def settled(chips) -> bool:
    return not any(status in ("active", None) for _, status in chips)


@pytest.mark.parametrize("name", [name for name, case in cases().items() if settled(case[1])])
def test_the_option_changes_nothing_when_no_chip_is_active(tmp_path, name):
    plain, guarded = (transcript(tmp_path / kind, *cases()[name], *extra)
                      for kind, extra in (("plain", ()), ("guarded", ("--refuse-active-chip",))))
    assert guarded["text"] == plain["text"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as base:
        GOLDEN.write_text("".join(
            line(name, transcript(Path(tempfile.mkdtemp(dir=base)), *case)) + "\n"
            for name, case in cases().items()), encoding="utf-8")
