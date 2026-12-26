"""Gate records: the written-once outcome of each backtest gate, the
manifest that orders them, and their renderings — the one-line summary
and the table kept between the markers in docs/ep-model.md."""

from __future__ import annotations

import argparse
import json
import os
import re
import tomllib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import fields, replace
from datetime import date as Date
from datetime import datetime, timezone
from pathlib import Path
from types import NoneType
from typing import Any, Literal, get_args, get_type_hints

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    ValidationError,
    field_validator,
    model_validator,
)

from fpl import gate_rules
from fpl.ep import ModelConfig, digest_off_values
from fpl.store import ARCHIVE_STAMP_FORMAT

SCHEMA_VERSION = 3
# Records written before the rules had a name: judged on absolute error.
OLD_RULES = "mae-5"
GATES_ROOT = Path("data/model/gates")
EP_MODEL_DOC = Path("docs/ep-model.md")
MANIFEST = "manifest.toml"
OVERRIDES = "overrides.toml"
COMBINED = "combined"
BASELINE = "baseline"
ARCHIVE_DIR = "archive"
BLOCK_BEGIN = "<!-- gates:begin -->"
BLOCK_END = "<!-- gates:end -->"
NAME_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]*$"
RESERVED_NAMES = frozenset({COMBINED, "manifest"})

Kind = Literal["model", "level", "info", "policy", "calibration", "persistence", "combined"]
EntryKind = Literal["model", "level", "info", "policy", "calibration"]
Basis = Literal[gate_rules.BASES]  # type: ignore[valid-type]


def signed(value: float, digits: int) -> str:
    """`value` to `digits` places with an explicit sign, minus as U+2212."""
    return f"{value:+.{digits}f}".replace("-", "−")


def value_text(value: float | bool | None) -> str:
    if value is None:
        return "none"
    if isinstance(value, bool):
        return str(value).lower()
    return f"{value:g}"


def overrides_text(overrides: Mapping[str, Any]) -> str:
    return ",".join(f"{key}={value_text(value)}" for key, value in overrides.items())


class GateRecord(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1, 2, 3]
    name: str = Field(pattern=NAME_PATTERN)
    kind: Kind
    argv: tuple[str, ...]
    rounds: tuple[int, ...]
    data: dict[str, Any]
    decision_commits: dict[str, str | None] | None
    code: dict[str, Any]
    baseline_config: dict[str, Any] | None
    grid: dict[str, list[Any]] | None
    picks: dict[str, dict[str, Any]] | None
    ship_value: dict[str, Any] | None
    comparison: dict[str, Any] | None
    verdict: Literal["PASS", "NOT SHOWN", "FAIL"] | None
    reasons: tuple[str, ...]
    recorded_at: str
    baseline: dict[str, Any] | None = None
    round_checks: dict[str, Any] | None = None
    slice_verdict: str | None = None
    hypothesis: str | None = None
    shipped_config: dict[str, Any] | None = None
    reverted: tuple[str, ...] | None = None
    significant: bool | None = None
    predictions_commits: dict[str, str | None] | None = None
    rules: dict[str, str] | None = None
    entry: str | None = None
    look: int | None = None
    level: float | None = None
    attempt: int | None = None
    basis: Basis | None = None
    scored_rounds: tuple[int, ...] | None = None
    fresh_rounds: tuple[int, ...] | None = None
    entries: dict[str, dict[str, Any]] | None = None

    @property
    def rules_version(self) -> str:
        return OLD_RULES if self.rules is None else self.rules["version"]

    @model_validator(mode="after")
    def _names_its_rules(self) -> GateRecord:
        """From version 3 a record names the rules and the look it was made
        under; an earlier one never does, which is how it is known to be old."""
        if self.schema_version < 3:
            if self.rules is not None:
                raise ValueError("a record before version 3 carries no rules")
            return self
        if self.kind == "persistence":
            return self
        if self.rules is None or set(self.rules) != {"version", "digest"}:
            raise ValueError("a version 3 record needs rules {version, digest}")
        if self.look is None:
            raise ValueError("a version 3 record needs the look it was made at")
        if self.kind in gate_rules.KINDS and self.verdict is not None:
            missing = [name for name in ("entry", "level", "attempt", "basis", "scored_rounds",
                                         "fresh_rounds") if getattr(self, name) is None]
            if missing:
                raise ValueError(f"a verdict needs {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def _fields_match_kind(self) -> GateRecord:
        """A persistence record reads ledgers, so it names each ledger's
        predictions commit and judges no config; every other kind judges a
        config on rounds with decision commits. A version 1 persistence
        record may name decision commits instead of predictions commits."""
        if self.kind == "persistence":
            if self.baseline_config is not None:
                raise ValueError("a persistence record judges no config, "
                                 "so baseline_config must be null")
            if self.schema_version == 1:
                return self
            if self.decision_commits is not None:
                raise ValueError("a persistence record has predictions_commits, "
                                 "not decision_commits")
            if self.predictions_commits is None:
                raise ValueError("a persistence record needs predictions_commits")
            return self
        if self.baseline_config is None:
            raise ValueError(f"a {self.kind} record needs baseline_config")
        if self.decision_commits is None:
            raise ValueError(f"a {self.kind} record needs decision_commits")
        if self.significant is not None:
            raise ValueError("significant belongs to a persistence record only")
        if self.predictions_commits is not None:
            raise ValueError("predictions_commits belong to a persistence record only")
        return self


class ManifestEntry(BaseModel):
    """One line of the manifest. A `model` or `level` entry is a candidate:
    one setting at a fixed value, how that value was chosen (`basis`), the
    first round it is scored on and the first whose outcomes nobody had used
    when it was committed. A `retired` entry gives the reason it is no longer
    run; its old records stay."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(pattern=NAME_PATTERN)
    kind: EntryKind
    argv: tuple[str, ...]
    basis: Basis | None = None
    scored_from: int | None = None
    fresh_from: int | None = None
    label: str | None = None
    retired: str | None = None

    @property
    def is_candidate(self) -> bool:
        return (self.retired is None and self.name != BASELINE
                and self.kind in gate_rules.KINDS)

    @model_validator(mode="after")
    def _fits_the_rules(self) -> ManifestEntry:
        if self.retired is not None:
            if not self.retired.strip():
                raise ValueError(f"{self.name}: a retired entry needs a reason")
            return self
        plan = (self.basis, self.scored_from, self.fresh_from)
        if not self.is_candidate:
            if self.kind == "policy":
                raise ValueError(f"{self.name}: the rules give no verdict to a policy test; "
                                 "mark it retired")
            if plan != (None, None, None):
                raise ValueError(f"{self.name}: only a candidate takes basis, scored_from and "
                                 "fresh_from")
            return self
        if None in plan:
            raise ValueError(f"{self.name}: a candidate needs basis, scored_from and fresh_from")
        rules = gate_rules.RULES
        starts = [last + 1 for last in (rules.spent_before_first_look, *rules.looks[:-1])]
        if self.fresh_from not in starts:
            raise ValueError(f"{self.name}: fresh_from {self.fresh_from} is not the first round "
                             f"after a look; expected one of {', '.join(map(str, starts))}")
        if self.kind == "level" and self.basis != "developed":
            raise ValueError(f"{self.name}: a level correction's size comes from past outcomes, "
                             "so its basis is developed")
        expected = self.fresh_from if self.basis == "developed" else rules.first_round
        if self.scored_from != expected:
            raise ValueError(f"{self.name}: a {self.basis} candidate is scored from round "
                             f"{expected}, not {self.scored_from}")
        return self


class _Manifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    gate: tuple[ManifestEntry, ...] = Field(min_length=1)


def check_name(name: str) -> str:
    if re.fullmatch(NAME_PATTERN, name) is None:
        raise ValueError(f"gate name {name!r}: use letters, digits, '_', '.' or '-'")
    if name in RESERVED_NAMES:
        raise ValueError(f"gate name {name!r} is reserved")
    return name


def look_name(entry: str, look: int) -> str:
    """A record's name: each look writes its own file, so none is replaced."""
    return f"{entry}-gw{look}"


def last_look(root: Path) -> int | None:
    """The last look taken under named rules. `combined` is written last, so a
    run that stopped halfway has not used the look up."""
    record = read_record(root, COMBINED)
    return None if record is None or record.rules is None else record.look


def record_path(root: Path, name: str) -> Path:
    return root / f"{name}.json"


def read_record(root: Path, name: str) -> GateRecord | None:
    path = record_path(root, name)
    return _load(path) if path.is_file() else None


def load_records(root: Path) -> list[GateRecord]:
    """Every record directly under `root`: manifest entries in manifest
    order, then records the manifest does not name by recording time, then
    `combined`. Ordering by time alone is ambiguous — stamps have one-second
    resolution and a whole manifest run can share one."""
    if not root.is_dir():
        return []
    records = [_load(path) for path in sorted(root.glob("*.json"))]
    manifest = root / MANIFEST
    order = ({entry.name: i for i, entry in enumerate(load_manifest(manifest))}
             if manifest.is_file() else {})
    return sorted(records, key=lambda record: (record.kind == "combined",
                                               order.get(record.entry or record.name, len(order)),
                                               record.recorded_at, record.name))


def _load(path: Path) -> GateRecord:
    try:
        return GateRecord.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from None
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ValueError(f"{path}: {first.get('loc')} {first.get('msg')}") from None


def write_record(root: Path, record: Mapping[str, Any], *, force: bool,
                 archive_unchanged: bool = True,
                 now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> Path:
    """Writes the record once. With `force`, an existing record is copied to
    archive/<name>.<UTC stamp>.json first — unless `archive_unchanged` is
    False and the two differ only in `code`, `recorded_at` and the file
    paths under `data`, when the old one is simply replaced."""
    parsed = GateRecord.model_validate(record)
    path = record_path(root, parsed.name)
    if path.exists():
        if not force:
            raise ValueError(f"{path} exists — gate records are written once; "
                             "pass --force to archive it and record again")
        if archive_unchanged or _content(_load(path)) != _content(parsed):
            _archive(path, now())
    document = parsed.model_dump(mode="json", exclude_unset=True)
    write_atomic(path, json.dumps(document, indent=1, ensure_ascii=False) + "\n")
    return path


def write_atomic(path: Path, text: str) -> None:
    """Replaces `path` in one step, so a run killed at any moment leaves the
    old file or the new one, never a part of either."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f".{path.name}.part")
    with part.open("w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(part, path)


def archive_record(root: Path, name: str) -> None:
    """Moves a record out of `root` into the archive."""
    path = record_path(root, name)
    _archive(path, datetime.now(timezone.utc))
    path.unlink()


def _archive(path: Path, moment: datetime) -> None:
    """Copies the record to the archive; the caller then replaces it. A copy
    a stopped run already made is not made twice."""
    text = path.read_text(encoding="utf-8")
    archive = path.parent / ARCHIVE_DIR
    if any(kept.read_text(encoding="utf-8") == text
           for kept in archive.glob(f"{path.stem}.*.json")):
        return
    write_atomic(archive / f"{path.stem}.{moment.strftime(ARCHIVE_STAMP_FORMAT)}.json", text)


def _content(record: GateRecord) -> dict[str, Any]:
    """The record minus what changes from one checkout to the next: the
    code state, the recording time, and the file paths under `data` (the
    snapshot hashes stay)."""
    content = record.model_dump(mode="json", exclude={"code", "recorded_at"})
    content["data"] = _without_paths(content["data"])
    return content


def _without_paths(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    return {key: _without_paths(item) for key, item in value.items()
            if key != "path" and not key.endswith("_root")}


def load_manifest(path: Path) -> list[ManifestEntry]:
    """The manifest's `[[gate]]` entries in order. The first is `baseline`
    with no arguments; names are unique and none is reserved."""
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read manifest {path}: {exc.strerror}") from None
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path} is not valid TOML: {exc}") from None
    try:
        entries = list(_Manifest.model_validate(document).gate)
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ValueError(f"{path}: {first.get('loc')} {first.get('msg')}") from None
    names = [entry.name for entry in entries]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ValueError(f"{path}: duplicate gate name(s) {', '.join(duplicates)}")
    for name in names:
        if name in RESERVED_NAMES:
            raise ValueError(f"{path}: gate name {name!r} is reserved")
    first = entries[0]
    if first.name != BASELINE or first.argv:
        raise ValueError(f"{path}: the first entry must be "
                         f'name = "{BASELINE}" with argv = []')
    return entries


class Override(BaseModel):
    """A ModelConfig value the user switched on without a passing gate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    field: str
    value: StrictBool | float | Literal["none"]
    date: Date
    reason: str

    @field_validator("reason")
    @classmethod
    def _reason_given(cls, reason: str) -> str:
        if not reason.strip():
            raise ValueError("an override needs a reason")
        return reason

    @model_validator(mode="after")
    def _value_fits_the_field(self) -> Override:
        hints = get_type_hints(ModelConfig)
        if self.field not in hints:
            valid = ", ".join(f.name for f in fields(ModelConfig))
            raise ValueError(f"{self.field!r} is not a ModelConfig field ({valid})")
        hint = hints[self.field]
        if self.value == "none":
            if NoneType not in get_args(hint):
                raise ValueError(f"{self.field} is not optional: 'none' is not a value for it")
        elif hint is bool:
            if not isinstance(self.value, bool):
                raise ValueError(f"{self.field} takes true or false, got {self.value!r}")
        elif isinstance(self.value, bool):
            raise ValueError(f"{self.field} takes a number, got {self.value!r}")
        return self

    @property
    def config_value(self) -> float | bool | None:
        return None if self.value == "none" else self.value


class _Overrides(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    override: tuple[Override, ...] = ()


def load_overrides(root: Path) -> tuple[Override, ...]:
    """The `[[override]]` entries of <root>/overrides.toml; none without the
    file. Each names one ModelConfig field, once, with a value that makes a
    valid config."""
    path = root / OVERRIDES
    if not path.is_file():
        return ()
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path} is not valid TOML: {exc}") from None
    try:
        overrides = _Overrides.model_validate(document).override
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ValueError(f"{path}: {first.get('loc')} {first.get('msg')}") from None
    names = [o.field for o in overrides]
    twice = sorted({name for name in names if names.count(name) > 1})
    if twice:
        raise ValueError(f"{path}: {', '.join(twice)} overridden twice")
    try:
        apply_overrides(ModelConfig(), overrides)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None
    return overrides


def apply_overrides(config: ModelConfig, overrides: Iterable[Override]) -> ModelConfig:
    return replace(config, **{o.field: o.config_value for o in overrides})


def production_config(combined: GateRecord, overrides: Sequence[Override]) -> ModelConfig:
    """The config production must run: the combined record's
    `shipped_config` with the user overrides applied. Refuses an override
    of a setting the gates now ship at another value — the gate result and
    the override disagree, and only the user can say which stands."""
    ship = combined.ship_value or {}
    if ship and combined.rules is None:
        raise ValueError(f"combined.json ships {overrides_text(ship)} on a verdict under the old "
                         f"rules ({OLD_RULES}), which switches nothing on")
    for o in overrides:
        if o.field in ship and ship[o.field] != o.config_value:
            raise ValueError(
                f"{OVERRIDES} sets {o.field}={value_text(o.config_value)} but combined.json "
                f"ships {o.field}={value_text(ship[o.field])}; remove the override or the gate "
                "result")
    shipped = {**digest_off_values(), **(combined.shipped_config or {})}
    return apply_overrides(ModelConfig(**shipped), overrides)


def summary_lines(records: Sequence[GateRecord],
                  overrides: Sequence[Override] = ()) -> list[str]:
    """Two lines per record: the result, then its status; then two per
    user override."""
    combined = next((r for r in records if r.kind == "combined"), None)
    reverted = set(combined.reverted or ()) if combined else set()
    out: list[str] = []
    for record in records:
        out.append(_headline(record))
        out.append(f"  {_status(record, reverted)}{_slice_suffix(record)}"
                   f"{_squared_suffix(record)}")
    for o in overrides:
        out.append(f"override {_override_text(o)} ({o.date.isoformat()}): {o.reason}")
        out.append("  shipped by user override, not by a gate")
    return out


def _override_text(override: Override) -> str:
    return overrides_text({override.field: override.config_value})


def _slice_suffix(record: GateRecord) -> str:
    suffix = ""
    if record.slice_verdict is not None:
        suffix += f" · {_slice_text(record)}"
    if record.hypothesis is not None:
        suffix += f" · hypothesis {record.hypothesis}"
    return suffix


def squared_text(squared: Mapping[str, Any]) -> str:
    lo, hi = squared["ci"]
    return (f"squared error (not a gate rule): Δ {signed(squared['delta'], 4)} "
            f"[CI {signed(lo, 3)}, {signed(hi, 3)}]")


def _squared_suffix(record: GateRecord) -> str:
    """Records written before the squared error was reported hold none."""
    squared = (record.comparison or {}).get("squared")
    return f" · {squared_text(squared)}" if squared else ""


def _slice_text(record: GateRecord) -> str:
    """The slice gate's verdict with its n, ΔMAE, CI and bias, baseline to
    variant; the verdict alone when the record holds no slice statistics."""
    g = (record.comparison or {}).get("slice_gate")
    if not g:
        return f"slice {record.slice_verdict}"
    text = f"slice {g['name']} {g['verdict']}: n {g['n']}"
    if g["delta_mae"] is None:
        return text
    lo, hi = g["ci"]
    return (f"{text}, ΔMAE {signed(g['delta_mae'], 4)} [CI {signed(lo, 3)}, {signed(hi, 3)}], "
            f"bias {signed(g['baseline_bias'], 3)}→{signed(g['variant_bias'], 3)}")


def _ship_cell(record: GateRecord) -> str:
    """A FAIL entry's sweep pick is not shipped, so only a PASS shows one."""
    ship = overrides_text(record.ship_value or {})
    if record.kind == "combined" and not ship:
        return ("ships baseline (no passing entries)" if not record.reverted
                else "ships baseline (passing entries reverted)")
    if record.verdict == "FAIL":
        return "—"
    return ship or "—"


def reading_text(c: Mapping[str, Any]) -> str:
    """The squared-error figures of a comparison under named rules."""
    reading = c["reading"]
    fresh = c.get("fresh")
    text = (f"ΔMSE {_stat_text(reading['all_players'], reading['level'])}, "
            f"top {gate_rules.RULES.top_n} {_optional_signed(reading['top']['mean'], 4)}")
    if fresh is not None:
        text += f", fresh rounds {_optional_signed(fresh['mean'], 4)}"
    return (f"{text}, level control {_stat_text(reading['control'], reading['level'])}, "
            f"level part {signed(reading['level_part'], 4)}")


def _stat_text(stat: Mapping[str, Any], level: float) -> str:
    if stat["upper"] is None:
        return f"{signed(stat['mean'], 4)} [no interval]"
    return f"{signed(stat['mean'], 4)} [upper {signed(stat['upper'], 4)} at {100 * level:g}%]"


def _new_headline(record: GateRecord) -> str:
    c = record.comparison
    setting = overrides_text(record.ship_value or {}) or "baseline"
    result = record.verdict or "information"
    if record.verdict == gate_rules.PASS and record.kind == "level":
        result = "PASS (level correction)"
    wins, rounds = c["round_wins"]
    return (f"{record.name}: {result} {setting} — {reading_text(c)}; ΔMAE "
            f"{signed(c['delta_mae'], 4)}, wins {wins}/{rounds} (absolute error, not judged)")


def _headline(record: GateRecord) -> str:
    if record.rules is not None and "reading" in (record.comparison or {}):
        return _new_headline(record)
    c = _gate_comparison(record)
    if record.kind == "calibration":
        return f"{record.name}: calibration — {_p4_text(record)}"
    if record.kind == "persistence":
        window = _persistence_windows(record)[0]
        return (f"{record.name}: {_significance(record)} — window {window['window']}, "
                f"min starts {window['min_starts']}: "
                f"{_window_text(window, ci_label='CI ', ci_suffix=' (cluster)')}")
    if c is None:
        if record.kind == "combined":
            return f"{record.name}: no passing entries — ships the baseline config"
        return f"{record.name}: reference — {_aggregate_text(record)}"
    if record.kind == "policy":
        result = "passed (a policy never ships)" if record.verdict == "PASS" else "FAIL policy"
    else:
        ship = overrides_text(record.ship_value or {}) or "baseline"
        word = "ship" if record.verdict == "PASS" else "tried"
        result = f"{record.verdict} {word} {ship}"
    wins, rounds = c["round_wins"]
    return (f"{record.name}: {result} — ΔMAE {signed(c['delta_mae'], 4)} "
            f"[CI {signed(c['ci'][0], 3)}, {signed(c['ci'][1], 3)}], "
            f"bias {_plain(c['baseline']['bias'], 2)}→{_plain(c['variant']['bias'], 2)}, "
            f"wins {wins}/{rounds}")


def _status(record: GateRecord, reverted: set[str]) -> str:
    if record.rules is None and record.verdict is not None:
        if record.verdict == gate_rules.PASS:
            return f"old rules ({OLD_RULES}): passed, which switches nothing on"
        return f"old rules ({OLD_RULES}): {_old_status(record, reverted)}"
    if record.kind == "info":
        return ": ".join(["for information, no verdict", *record.reasons])
    if record.verdict == gate_rules.NOT_SHOWN:
        return ("not switched on, not proved either way on these rounds: "
                + "; ".join(_reason_text(reason) for reason in record.reasons))
    return _old_status(record, reverted)


def _old_status(record: GateRecord, reverted: set[str]) -> str:
    if record.kind == "combined":
        shipped = overrides_text(record.ship_value or {}) or "baseline"
        return f"shipped_config {shipped}; reverted {', '.join(record.reverted or ()) or 'none'}"
    if record.kind == "calibration":
        return "calibration"
    if record.kind == "persistence":
        if record.significant:
            return "significant: the form term goes to its gate"
        return "no form term: " + "; ".join(_reason_text(reason) for reason in record.reasons)
    if record.verdict is None:
        return "reference"
    if record.verdict == "FAIL":
        return "rejected: " + "; ".join(_reason_text(reason) for reason in record.reasons)
    if record.kind == "policy":
        return "passed (a policy never ships)"
    if (record.entry or record.name) in reverted:
        return "reverted: dropped from combined"
    return "shipped"


def _gate_comparison(record: GateRecord) -> dict[str, Any] | None:
    """The record's gate statistics; None when it holds none, as for a
    combined record that ships the baseline and carries only its p4."""
    c = record.comparison
    return c if c is not None and "round_wins" in c else None


def _reason_text(reason: str) -> str:
    key, sep, text = reason.partition(": ")
    return f"{text} ({key})" if sep else reason


def _aggregate_text(record: GateRecord) -> str:
    aggregate = (record.baseline or {}).get("aggregate")
    if not aggregate:
        return "no aggregate recorded"
    return (f"n {aggregate['n']}, bias {signed(aggregate['bias'], 3)}, "
            f"MAE {aggregate['mae']:.3f}")


def _p4_text(record: GateRecord) -> str:
    p4 = (record.comparison or {}).get("p4")
    if not p4:
        return "no p4 recorded"
    return "p4 skill " + "; ".join(
        f"{pos} {_p4_scores(v)}" + _starters_suffix(v, lambda s: _p4_scores(s, 4))
        for pos, v in p4.items())


def _p4_scores(v: Mapping[str, Any], skill_digits: int = 3) -> str:
    return (f"n {v['n']} Brier {v['p4_brier']:.3f} v base {_optional(v['base_rate_brier'])} "
            f"skill {_optional_signed(v['skill'], skill_digits)}")


def _starters_suffix(v: Mapping[str, Any], text: Callable[[Mapping[str, Any]], str]) -> str:
    """Records written before the starter subset carry no `starters` key and
    print nothing for it; a recorded None means no line was a likely starter."""
    if "starters" not in v:
        return ""
    starters = v["starters"]
    return " (starters none)" if starters is None else f" (starters {text(starters)})"


def _p4_skills(record: GateRecord) -> str:
    """Starter skill to 4 places: it decides P4_CALIBRATED by its sign, and
    a value such as −0.0001 must not print as −0.000."""
    p4 = (record.comparison or {}).get("p4") or {}
    return "p4 skill " + (", ".join(
        f"{pos} {_optional_signed(v['skill'])}"
        + _starters_suffix(v, lambda s: _optional_signed(s["skill"], 4))
        for pos, v in p4.items()) or "none recorded")


def _optional(value: float | None) -> str:
    return "-" if value is None else f"{value:.3f}"


def _optional_signed(value: float | None, digits: int = 3) -> str:
    return "-" if value is None else signed(value, digits)


def _significance(record: GateRecord) -> str:
    return "significant" if record.significant else "not significant"


def _persistence_windows(record: GateRecord) -> list[dict[str, Any]]:
    """The recorded windows, the main window first."""
    return list((record.comparison or {}).get("windows") or [])


def _window_text(window: Mapping[str, Any], *, ci_label: str = "", ci_suffix: str = "") -> str:
    if window["slope"] is None or window["ci_cluster"] is None:
        slope = "slope n/a"
    else:
        lo, hi = window["ci_cluster"]
        slope = (f"slope {signed(window['slope'], 3)} "
                 f"[{ci_label}{signed(lo, 3)}, {signed(hi, 3)}]{ci_suffix}")
    r = "n/a" if window["r"] is None else signed(window["r"], 3)
    return f"n {window['n']}, {slope}, r {r}"


def _plain(value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace("-", "−")


RENDER_HEADER = ("Gate", "Kind", "Rounds", "Grid", "Ship value", "ΔMAE", "CI", "Bias", "Wins",
                 "Verdict", "Reasons")
NEW_HEADER = ("Gate", "Kind", "Basis", "Rounds", "Fresh", "Setting", "ΔMSE", "Top 50",
              "Fresh rounds", "Level control", "ΔMAE", "Verdict", "Reasons")
OVERRIDE_HEADER = ("Setting", "Date", "Reason")


def render(records: Sequence[GateRecord], overrides: Sequence[Override] = ()) -> str:
    """What stands between the gate markers: the records judged under the
    named rules, the older ones under a heading that says so, and the
    settings the user switched on. A part with no rows is left out."""
    old = [r for r in records if r.rules is None]
    new = [r for r in records if r.rules is not None]
    parts = []
    if new:
        versions = ", ".join(dict.fromkeys(r.rules_version for r in new))
        parts.append(f"Judged under the present rules (`{versions}`):\n\n"
                     + _markdown(NEW_HEADER, map(_new_row, new)))
    if old:
        parts.append("Not judged under the present rules. A verdict here was given under the old "
                     f"rules (`{OLD_RULES}`, absolute error) and switches no setting on:\n\n"
                     + _markdown(RENDER_HEADER, map(_render_row, old)))
    if overrides:
        parts.append("Switched on by the user, not by a gate:\n\n" + _markdown(
            OVERRIDE_HEADER,
            ((_override_text(o), o.date.isoformat(), o.reason) for o in overrides)))
    return "\n\n".join(parts)


def _markdown(header: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> str:
    table = [header, tuple("---" for _ in header), *rows]
    return "\n".join("| " + " | ".join(row) + " |" for row in table)


def _span(rounds: Sequence[int] | None) -> str:
    if not rounds:
        return "—"
    return str(rounds[0]) if len(rounds) == 1 else f"{rounds[0]}-{rounds[-1]}"


def _new_row(record: GateRecord) -> tuple[str, ...]:
    c = record.comparison or {}
    head = (record.name, record.kind, record.basis or "—",
            _span(record.scored_rounds or record.rounds), _span(record.fresh_rounds))
    setting = overrides_text(record.ship_value or {}) or "—"
    if record.kind == "combined":
        setting = _ship_cell(record)
    reasons = [_reason_text(reason) for reason in record.reasons]
    if record.kind == "combined" and record.reverted:
        reasons.append("reverted: " + ", ".join(record.reverted))
    if "reading" not in c:
        if record.kind == "calibration":
            reasons.append(_p4_skills(record))
        elif record.kind != "combined":
            reasons.append(f"reference: {_aggregate_text(record)}")
        return (*head, setting, "—", "—", "—", "—", "—", record.verdict or "—",
                "; ".join(reasons) or "—")
    reading, fresh = c["reading"], c.get("fresh") or {"mean": None}
    return (*head, setting, _stat_text(reading["all_players"], reading["level"]),
            _optional_signed(reading["top"]["mean"], 4), _optional_signed(fresh["mean"], 4),
            _stat_text(reading["control"], reading["level"]), signed(c["delta_mae"], 4),
            record.verdict or "no verdict", "; ".join([*reasons, *c.get("notes", ())]) or "—")


def _render_row(record: GateRecord) -> tuple[str, ...]:
    c = _gate_comparison(record)
    span = _span(record.rounds)
    grid = "; ".join(f"{key}=" + ",".join(value_text(v) for v in values)
                     for key, values in (record.grid or {}).items()) or "—"
    ship = _ship_cell(record)
    reasons = list(record.reasons)
    if record.kind == "combined" and record.reverted:
        reasons.append("reverted: " + ", ".join(record.reverted))
    if record.kind == "calibration":
        return (record.name, record.kind, span, grid, ship, "—", "—", "—", "—",
                record.verdict or "—", _p4_skills(record))
    if record.kind == "persistence":
        windows = "; ".join(f"window {w['window']}: {_window_text(w)}"
                            for w in _persistence_windows(record))
        return (record.name, record.kind, span, grid, ship, "—", "—", "—", "—",
                _significance(record), windows or "—")
    if c is None:
        if record.kind != "combined":
            reasons.append(f"reference: {_aggregate_text(record)}")
        return (record.name, record.kind, span, grid, ship, "—", "—", "—", "—",
                record.verdict or "—", "; ".join(reasons) or "—")
    wins, total = c["round_wins"]
    return (
        record.name, record.kind, span, grid, ship, signed(c["delta_mae"], 4),
        f"[{signed(c['ci'][0], 3)}, {signed(c['ci'][1], 3)}]",
        f"{signed(c['baseline']['bias'], 3)}→{signed(c['variant']['bias'], 3)}",
        f"{wins}/{total}", (record.verdict or "—") + _slice_suffix(record),
        "; ".join(reasons) or "—",
    )


def _markers(text: str) -> tuple[int, int]:
    begin = text.find(BLOCK_BEGIN)
    end = text.find(BLOCK_END)
    if begin < 0 or end < 0 or end < begin:
        raise ValueError(f"no {BLOCK_BEGIN} … {BLOCK_END} block in the document")
    return begin + len(BLOCK_BEGIN), end


def block(text: str) -> str:
    """The text between the gate markers."""
    start, end = _markers(text)
    return text[start:end]


def replace_block(text: str, rendered: str) -> str:
    start, end = _markers(text)
    return text[:start] + "\n" + (rendered + "\n" if rendered else "") + text[end:]


def register(add: Callable[..., argparse.ArgumentParser]) -> None:
    p = add("gates", "summarise the backtest gate records or render them into the docs",
            cached=False)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--render", action="store_true",
                      help="rewrite the table between the gate markers in --doc")
    mode.add_argument("--summary", action="store_true",
                      help="print each record's result and status")
    p.add_argument("--gates-root", type=Path, default=GATES_ROOT,
                   help="where the gate records live")
    p.add_argument("--doc", type=Path, default=EP_MODEL_DOC,
                   help="the document holding the gate markers")


def run(args: argparse.Namespace) -> int:
    records = load_records(args.gates_root)
    overrides = load_overrides(args.gates_root)
    if args.summary:
        if not records and not overrides:
            print(f"no gate records under {args.gates_root}")
            return 0
        for line in summary_lines(records, overrides):
            print(line)
        return 0
    try:
        text = args.doc.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read {args.doc}: {exc.strerror}") from None
    try:
        updated = replace_block(text, render(records, overrides))
    except ValueError as exc:
        raise ValueError(f"{args.doc}: {exc}") from None
    if updated == text:
        print(f"{args.doc}: gate table unchanged")
        return 0
    args.doc.write_text(updated, encoding="utf-8")
    print(f"wrote the gate table into {args.doc} ({len(records)} record(s))")
    return 0
