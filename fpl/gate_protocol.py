"""Which rounds the backtest may score a changed model on, and what each look
judges.

Rounds up to the last look are spent: anyone may use their results. Later
ones are released to a changed model only by the next look, whose date is
fixed. This module decides from the manifest and the records alone; it reads
no results.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fpl import gate_rules, gates
from fpl.gates import ManifestEntry

LOOKS_DIR = "looks"
_FROZEN = ("kind", "argv", "basis", "scored_from", "fresh_from")


@dataclass(frozen=True)
class Terms:
    """What a verdict is given on: see gate_rules.judge."""

    kind: str
    level: float
    scored_rounds: tuple[int, ...]
    fresh_rounds: tuple[int, ...]


@dataclass(frozen=True)
class Due:
    """A candidate to judge at this look: its `attempt`-th verdict."""

    entry: ManifestEntry
    terms: Terms
    attempt: int


def snapshot(entries: Sequence[ManifestEntry]) -> dict[str, dict[str, Any]]:
    """The candidates of a look as its combined record keeps them, so the
    next look can tell an entry that was already there from one added after
    the rounds were seen."""
    return {entry.name: _frozen(entry) for entry in entries if entry.is_candidate}


def _frozen(entry: ManifestEntry) -> dict[str, Any]:
    return entry.model_dump(mode="json", include=set(_FROZEN))


def look_for(rounds: Sequence[int], last_look: int | None) -> int:
    """The look a verdict run over `rounds` takes. Refuses any rounds but the
    next look's: a verdict run when the numbers look good is not a test."""
    look = gate_rules.next_look(last_look)
    if look is None:
        raise ValueError(f"the last look (after round {last_look}) is taken; "
                         f"{gate_rules.RULES.version} gives no more verdicts this season")
    expected = _span(gate_rules.RULES.first_round, look)
    if list(rounds) != list(expected):
        taken = "" if last_look is None else f"the look after round {last_look} is taken; "
        raise ValueError(f"{taken}the next verdict run is the look after round {look}, over "
                         f"--rounds {expected[0]}-{look}")
    return look


def unspent(rounds: Sequence[int], last_look: int | None) -> list[int]:
    return [r for r in rounds if r > gate_rules.spent_through(last_look)]


def due(entries: Sequence[ManifestEntry], root: Path, look: int, *,
        settings: Mapping[str, Mapping[str, Any]],
        baseline: Mapping[str, Any]) -> tuple[list[Due], list[str]]:
    """The candidates judged at `look`, in manifest order, and a line for
    each one that is not. `settings` gives each candidate's settings and
    `baseline` those of the model it would be judged against. Refuses an
    entry changed since an earlier look, a setting judged before or listed
    twice under another name (a setting the baseline already has makes no
    difference), an entry whose `fresh_from` claims rounds that
    were seen before it was added, and more candidates than a look may
    judge."""
    combined = gates.read_record(root, gates.COMBINED)
    last = gates.last_look(root)
    before = (combined.entries or {}) if last is not None else {}
    verdicts = _verdicts(root, look)
    owner = {key: name for name, records in verdicts.items() for _, record in records
             for key in _keys(record.ship_value or {}, record.baseline_config or {})}
    judged: list[Due] = []
    notes: list[str] = []
    for entry in entries:
        if not entry.is_candidate:
            continue
        name, own = entry.name, settings[entry.name]
        earlier = verdicts.get(name, [])
        if ((name in before and before[name] != _frozen(entry))
                or any(not _same_entry(record, entry) for _, record in earlier)):
            raise ValueError(f"manifest entry {name} changed since a look judged it (last look: "
                             f"round {last}); a changed value is a new candidate and needs a "
                             "new name")
        keys = _keys(own, baseline)
        taken = {owner[key] for key in keys if key in owner} - {name}
        if taken and not earlier:
            raise ValueError(f"manifest entry {name} has the settings of "
                             f"{', '.join(sorted(taken))}; a new name does not give a setting a "
                             "new first verdict")
        for key in keys:
            owner.setdefault(key, name)
        if (name not in before and not earlier
                and entry.fresh_from <= gate_rules.spent_through(last)):
            raise ValueError(f"manifest entry {name} was added after round {last}'s look, so "
                             f"its fresh_from must be {last + 1}, not {entry.fresh_from}")
        if all(baseline[key] == value for key, value in own.items()):
            notes.append(f"{name}: already part of the model production runs")
            continue
        if entry.fresh_from > look:
            notes.append(f"{name}: waits for a later look (fresh from round {entry.fresh_from})")
            continue
        attempt = len(earlier) + 1
        level = gate_rules.level_at(entry.basis, attempt)
        if level is None:
            notes.append(f"{name}: no verdict left this season")
            continue
        scored = _span(entry.scored_from, look)
        fresh = _span(earlier[-1][0] + 1 if earlier else entry.fresh_from, look)
        if (entry.basis == "developed"
                and len(scored) < gate_rules.RULES.min_developed_rounds):
            notes.append(f"{name}: waits for {gate_rules.RULES.min_developed_rounds} scored "
                         f"rounds, has {len(scored)}")
            continue
        judged.append(Due(entry, Terms(entry.kind, level, scored, fresh), attempt))
    most = gate_rules.RULES.max_candidates
    if len(judged) > most:
        raise ValueError(f"{len(judged)} candidates are due at the look after round {look} "
                         f"({', '.join(d.entry.name for d in judged)}); a look judges at most "
                         f"{most}")
    return judged, notes


def _verdicts(root: Path, before: int) -> dict[str, list[tuple[int, gates.GateRecord]]]:
    """Every verdict of the looks before `before`, by entry, oldest first."""
    found: dict[str, list[tuple[int, gates.GateRecord]]] = {}
    for look in gate_rules.RULES.looks:
        if look >= before:
            break
        for record in _records(root, look):
            if record.rules is not None and record.level is not None:
                found.setdefault(record.entry, []).append((look, record))
    return found


def _records(root: Path, look: int) -> list[gates.GateRecord]:
    """What a look wrote, its combined record apart. Other records may end in
    the same `-gw<round>`, so the record itself says which look it is of."""
    records = [gates.read_record(root, path.stem)
               for path in sorted(root.glob(f"*-gw{look}.json"))]
    return [record for record in records if record.look == look]


def _same_entry(record: gates.GateRecord, entry: ManifestEntry) -> bool:
    return ((record.kind, tuple(record.argv), record.basis)
            == (entry.kind, tuple(entry.argv), entry.basis))


def _keys(settings: Mapping[str, Any], baseline: Mapping[str, Any]) -> set[tuple]:
    """The settings as given, and those of them that differ from `baseline`."""
    moved = {k: v for k, v in settings.items() if k not in baseline or baseline[k] != v}
    return {tuple(sorted(each.items())) for each in (settings, moved) if each}


def opening_path(root: Path, look: int) -> Path:
    return root / LOOKS_DIR / f"gw{look}.json"


def opening(entries: Sequence[ManifestEntry], judged: Sequence[Due], look: int,
            **fixed: Any) -> dict[str, Any]:
    """What a look commits to before it scores its first candidate: the live
    entries in order, the terms of each verdict, the rules, and `fixed`, what
    else the verdicts depend on."""
    return json.loads(json.dumps({
        "look": look,
        "rules": gate_rules.identity(),
        "entries": [{"name": e.name, **_frozen(e)} for e in entries if e.retired is None],
        "verdicts": {d.entry.name: {"level": d.terms.level, "attempt": d.attempt,
                                    "scored_rounds": d.terms.scored_rounds,
                                    "fresh_rounds": d.terms.fresh_rounds} for d in judged},
        **fixed}))


def open_look(root: Path, document: Mapping[str, Any]) -> bool:
    """Writes the look's opening, or checks a stopped look's against it. A
    look that was stopped with a result written has shown it, so it goes on
    only as it was opened. One stopped before that is opened again as things
    stand now. True when it goes on. An open look is not a look taken."""
    look = document["look"]
    path = opening_path(root, look)
    records = _records(root, look)
    text = json.dumps(document, indent=1, ensure_ascii=False) + "\n"
    if not path.exists():
        if records:
            raise ValueError(f"{root} holds records of the look after round {look} "
                             f"({', '.join(r.name for r in records)}) but not {path}, which says "
                             "how it was opened; restore that file")
        gates.write_atomic(path, text)
        return False
    opened = _read_opening(path)
    changed = sorted(key for key in opened.keys() | document.keys()
                     if opened.get(key) != document.get(key))
    if changed and all(record.entry == gates.BASELINE for record in records):
        # The baseline's own figures are open to anyone, but they are of the
        # model and code before the change, so the look writes them again.
        for record in records:
            gates.archive_record(root, record.name)
        gates.write_atomic(path, text)
        return False
    if changed:
        raise ValueError(f"the look after round {look} was opened and stopped, and "
                         f"{', '.join(changed)} changed since; its results have been seen, so it "
                         f"goes on only as {path} says. Restore what changed")
    return True


def _read_opening(path: Path) -> dict[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read {path}: {exc}") from None
    if not isinstance(document, dict) or "entries" not in document:
        raise ValueError(f"{path} is not a look's opening")
    return document


def waiting_entries(root: Path, last_look: int | None) -> list[ManifestEntry]:
    """The entries of a look that was opened and not finished, which the
    manifest may no longer hold."""
    look = gate_rules.next_look(last_look)
    if look is None or not opening_path(root, look).exists():
        return []
    return [ManifestEntry.model_validate(e)
            for e in _read_opening(opening_path(root, look))["entries"]]


def combined_terms(passes: Collection[Due]) -> Terms:
    """The terms the passing candidates are judged together on: the rounds
    every one of them was scored on, at the ordinary level."""
    look = next(iter(passes)).terms.scored_rounds[-1]
    kinds = {d.terms.kind for d in passes}
    return Terms("level" if "level" in kinds else "model", gate_rules.RULES.level,
                 _span(max(d.terms.scored_rounds[0] for d in passes), look),
                 _span(max(min(d.terms.fresh_rounds[0] for d in passes),
                           max(d.terms.scored_rounds[0] for d in passes)), look))


def blind_settings(entries: Sequence[ManifestEntry], root: Path,
                   settings: Mapping[str, Collection[str]]) -> dict[str, str]:
    """The settings no one may score before their candidate's first verdict,
    with the candidate's name. A verdict counts once its look is closed.
    `settings` gives each entry's settings. A developed candidate is exempt:
    it is judged only on rounds after its commit, so its past results spoil
    nothing."""
    last = gates.last_look(root)
    judged = _verdicts(root, last + 1) if last is not None else {}
    return {setting: entry.name for entry in entries
            if entry.is_candidate and entry.basis != "developed" and entry.name not in judged
            for setting in settings[entry.name]}


def _span(first: int, last: int) -> tuple[int, ...]:
    return tuple(range(first, last + 1))
